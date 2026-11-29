# SPDX-License-Identifier: GPL-3.0-or-later
"""
Local interface of the radio service: a Unix socket with one JSON object per line.

client -> service   {"cmd": "subscribe"}                         live events from now on
                    {"id": 7, "cmd": "status", "args": {...}}   request, answered with the same id
service -> client   {"topic": "mmdvm/json", "payload": {...}}   event (MMDVMHost compatible topics)
                    {"id": 7, "ok": true, "result": ...}        answer

The socket is created with mode 0660 so only the service user and its group (the web interface)
can use it. Lines are limited to 64 KiB, clients to 16; a client that does not read is dropped.
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set

log = logging.getLogger("n8radio.ipc")

MAX_LINE = 65536
MAX_CLIENTS = 16
MAX_BUFFER = 1 << 20

Handler = Callable[[Dict[str, Any]], Awaitable[Any]]


class _Client:
    def __init__(self, writer: asyncio.StreamWriter):
        self.writer = writer
        self.subscribed = False

    def send(self, obj: Dict[str, Any]) -> bool:
        if self.writer.is_closing():
            return False
        t = self.writer.transport
        if t is not None and t.get_write_buffer_size() > MAX_BUFFER:
            self.writer.close()
            return False
        self.writer.write((json.dumps(obj, separators=(",", ":"), default=str) + "\n").encode("utf-8"))
        return True


class IPCServer:
    def __init__(self, path: str):
        self.path = path
        self.clients: Set[_Client] = set()
        self.handlers: Dict[str, Handler] = {}
        self.retained: Dict[str, Dict[str, Any]] = {}
        self.server: Optional[asyncio.AbstractServer] = None

    def handle(self, cmd: str, fn: Handler) -> None:
        self.handlers[cmd] = fn

    async def start(self) -> None:
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass
        old = os.umask(0o117)
        try:
            self.server = await asyncio.start_unix_server(self._client, path=self.path, limit=MAX_LINE)
        finally:
            os.umask(old)
        os.chmod(self.path, 0o660)

    async def stop(self) -> None:
        if self.server:
            self.server.close()
        for c in list(self.clients):
            c.writer.close()
        if self.server:
            try:
                await asyncio.wait_for(self.server.wait_closed(), 2)
            except asyncio.TimeoutError:
                pass
        try:
            os.unlink(self.path)
        except FileNotFoundError:
            pass

    def publish(self, topic: str, payload: Dict[str, Any], retain_key: Optional[str] = None) -> None:
        msg = {"topic": topic, "payload": payload}
        if retain_key:
            self.retained[retain_key] = msg
        for c in list(self.clients):
            if c.subscribed and not c.send(msg):
                self.clients.discard(c)

    async def _client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        if len(self.clients) >= MAX_CLIENTS:
            writer.close()
            return
        c = _Client(writer)
        self.clients.add(c)
        try:
            while True:
                try:
                    line = await reader.readline()
                except (asyncio.LimitOverrunError, ValueError, OSError):      # too long, or the client went away
                    break
                if not line:
                    break
                try:
                    req = json.loads(line)
                except ValueError:
                    c.send({"ok": False, "error": "bad JSON"})
                    continue
                if not isinstance(req, dict):
                    continue
                cmd = str(req.get("cmd", ""))
                if cmd == "subscribe":
                    c.subscribed = True
                    for msg in list(self.retained.values()):
                        c.send(msg)
                    continue
                rid = req.get("id")
                fn = self.handlers.get(cmd)
                if fn is None:
                    c.send({"id": rid, "ok": False, "error": f"unknown command {cmd}"})
                    continue
                args = req.get("args") if isinstance(req.get("args"), dict) else {}
                try:
                    result = await fn(args)
                    c.send({"id": rid, "ok": True, "result": result})
                except Exception as e:
                    if not isinstance(e, (ValueError, RuntimeError)):
                        log.exception(f"command {cmd} failed")
                    c.send({"id": rid, "ok": False, "error": str(e) or e.__class__.__name__})
                try:
                    await writer.drain()
                except ConnectionError:
                    break
        finally:
            self.clients.discard(c)
            writer.close()


class IPCClient:
    """Used by the web interface: one connection for events, short connections for requests."""

    def __init__(self, path: str):
        self.path = path

    async def request(self, cmd: str, args: Optional[Dict[str, Any]] = None, timeout: float = 10.0) -> Any:
        reader, writer = await asyncio.wait_for(asyncio.open_unix_connection(self.path, limit=MAX_LINE * 16), 3)
        try:
            writer.write((json.dumps({"id": 1, "cmd": cmd, "args": args or {}}) + "\n").encode())
            await writer.drain()
            while True:
                line = await asyncio.wait_for(reader.readline(), timeout)
                if not line:
                    raise ConnectionError("radio service closed the connection")
                msg = json.loads(line)
                if msg.get("id") == 1:
                    if not msg.get("ok"):
                        raise RuntimeError(msg.get("error") or "request failed")
                    return msg.get("result")
        finally:
            writer.close()

    async def events(self, on_event: Callable[[str, Any], None], on_state: Callable[[bool], None]) -> None:
        """Runs forever: reconnects, subscribes and passes every event on."""
        while True:
            try:
                reader, writer = await asyncio.open_unix_connection(self.path, limit=MAX_LINE * 16)
            except (OSError, ConnectionError):
                on_state(False)
                await asyncio.sleep(2)
                continue
            try:
                writer.write(b'{"cmd":"subscribe"}\n')
                await writer.drain()
                on_state(True)
                while True:
                    line = await reader.readline()
                    if not line:
                        break
                    try:
                        msg = json.loads(line)
                    except ValueError:
                        continue
                    if "topic" in msg:
                        on_event(msg["topic"], msg.get("payload"))
            except (OSError, ConnectionError, asyncio.LimitOverrunError, ValueError):
                pass
            finally:
                writer.close()
                on_state(False)
            await asyncio.sleep(1)
