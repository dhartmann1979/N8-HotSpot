/* N8-HotSpot 3.0 – live dashboard after the N8 Client:
 * stations left, the radio in the middle, events right (like the client's rooms · radio · chat),
 * 7 radio designs, 4 displays, 3 layouts and own views for tablet and phone.
 * Builds on app.js (S, api, esc, avatar, …) and hooks into its render functions. */
'use strict';

const DASH = {
    SKINS: [
        ['n8', 'N8 Night', 'Glass look of the N8 portals, cyan display'],
        ['amber', 'Amber LCD', 'Classic radio with an orange lit display and segment digits'],
        ['green', 'Green LCD', 'Handheld with a green backlit display – like in the 90s'],
        ['oled', 'OLED black', 'Modern digital radio: deep black display, razor-sharp text'],
        ['field', 'Field olive', 'Rugged field radio: olive housing, phosphor display with scan lines'],
        ['arctic', 'Arctic white', 'Light housing and blue-grey display'],
        ['nixie', 'Tube & wood', 'Nostalgia: walnut housing and orange glowing display'],
    ],
    VIZ: [
        ['ber', 'BER live', 'Bit error rate of the running RF call, second by second'],
        ['smeter', 'S-meter', 'Pointer instrument: signal strength (RSSI) and BER of the running RF call'],
        ['fall', 'Waterfall', 'Activity of both time slots over the last two minutes – RX (RF) magenta, TX (network) red'],
        ['scope', 'RSSI scope', 'Signal strength of the running RF call as an oscilloscope trace'],
    ],
    LAYOUTS: [
        ['std', 'Standard', 'Stations · radio · events – like the N8 Client'],
        ['cockpit', 'Cockpit', 'Only the radio, wide, with instruments and last heard'],
        ['desk', 'Control room', 'Wide station and event lists, radio without instruments'],
    ],
    KEY: 'n8hs.dash',
    pref: {},          // what this browser chose (localStorage) – wins over the default of the admin
    ev: [],            // events, newest first
    evUnread: 0,
    evFilter: 'all',
    stFilter: 'all',
    stTg: null,
    panel: 'radio',
    fall: [],          // waterfall rows, newest first: [{t, s1, s2}] s = null | {rf, v}
    peak: null,        // S-meter peak hold {v, t}
};

function dashLoadPref() {
    try { DASH.pref = JSON.parse(localStorage.getItem(DASH.KEY) || '{}') || {}; } catch (e) { DASH.pref = {}; }
}
function dashSavePref() { try { localStorage.setItem(DASH.KEY, JSON.stringify(DASH.pref)); } catch (e) { /* private mode */ } }
function dashDefault() { return (S.info && S.info.dash) || { skin: 'n8', viz: 'ber', layout: 'std' }; }
function dashGet(k) {
    const list = { skin: DASH.SKINS, viz: DASH.VIZ, layout: DASH.LAYOUTS }[k];
    const v = DASH.pref[k] || dashDefault()[k];
    return list.some(x => x[0] === v) ? v : list[0][0];
}
function dashSet(k, v) { DASH.pref[k] = v; dashSavePref(); dashApply(); }
function dashApply() {
    const r = $('radio'), d = $('dash');
    if (!r || !d) return;
    r.dataset.skin = dashGet('skin');
    d.dataset.layout = dashGet('layout');
    const viz = DASH.VIZ.find(x => x[0] === dashGet('viz'));
    $('vizPick').textContent = `${T(viz[1]).toUpperCase()} ▾`;
    $('vizPick').title = T(viz[2]);
    $('sigPanel').dataset.viz = viz[0];
    renderSigLive();
}

// ---------------------------------------------------------------- pop-up menus with previews (like the client's block menu)
function dashPop(anchor, html, bind) {
    dashPopClose();
    const p = document.createElement('div');
    p.className = 'dash-pop'; p.id = 'dashPop'; p.innerHTML = html;
    document.body.appendChild(p);
    const a = anchor.getBoundingClientRect(), w = p.offsetWidth, h = p.offsetHeight;
    const left = Math.max(8, Math.min(innerWidth - w - 8, a.left + a.width / 2 - w / 2));
    const top = a.bottom + h + 8 < innerHeight ? a.bottom + 6 : Math.max(8, a.top - h - 6);
    p.style.left = left + scrollX + 'px'; p.style.top = top + scrollY + 'px';
    p.addEventListener('click', e => { const b = e.target.closest('[data-v]'); if (b) { bind(b.dataset.v); dashPopClose(); } });
    setTimeout(() => document.addEventListener('click', dashPopOutside, true), 0);
    const first = p.querySelector('.active') || p.querySelector('[data-v]'); if (first) first.focus();
}
function dashPopOutside(e) { const p = $('dashPop'); if (p && !p.contains(e.target)) dashPopClose(); }
function dashPopClose() { const p = $('dashPop'); if (p) p.remove(); document.removeEventListener('click', dashPopOutside, true); }
addEventListener('keydown', e => { if (e.key === 'Escape') dashPopClose(); });

function skinPreview(id) {
    return `<span class="sk-prev" data-skin="${id}"><span class="sk-bar"><span class="radio-badge">N8</span><i></i><i></i><i></i></span>
        <span class="lcd sk-lcd"><b class="seg7">DL1ABC</b><em class="seg7">0:17</em><span class="sk-line"></span></span></span>`;
}
function layoutPreview(id) {
    const c = { std: '<i class="s"></i><i class="c"></i><i class="e"></i>', cockpit: '<i class="c w"></i>', desk: '<i class="s w"></i><i class="c n"></i><i class="e w"></i>' }[id];
    return `<span class="lo-prev lo-${id}">${c}</span>`;
}
function vizIcon(id) { return { ber: '📉', smeter: '🎚️', fall: '🌊', scope: '〰️' }[id]; }
function menuItems(list, cur, prev) {
    return list.map(([id, name, note]) => `<button type="button" class="dp-item ${id === cur ? 'active' : ''}" data-v="${id}">
        ${prev(id)}<span class="dp-txt"><b>${esc(T(name))}</b><small>${esc(T(note))}</small></span></button>`).join('');
}
$('skinPick').addEventListener('click', e => dashPop(e.currentTarget,
    `<div class="dp-h">🎨 ${esc(T('Design of the radio'))}</div><div class="dp-grid">${menuItems(DASH.SKINS, dashGet('skin'), skinPreview)}</div>
     <div class="dp-f">${esc(T('Saved in this browser. The admin sets the default under Admin → Appearance.'))}</div>`, v => dashSet('skin', v)));
$('layoutPick').addEventListener('click', e => dashPop(e.currentTarget,
    `<div class="dp-h">🧩 ${esc(T('Layout'))}</div><div class="dp-list">${menuItems(DASH.LAYOUTS, dashGet('layout'), layoutPreview)}</div>`, v => dashSet('layout', v)));
$('vizPick').addEventListener('click', e => dashPop(e.currentTarget,
    `<div class="dp-h">${esc(T('Display'))}</div><div class="dp-list">${menuItems(DASH.VIZ, dashGet('viz'), id => `<span class="vz-ic">${vizIcon(id)}</span>`)}</div>`, v => dashSet('viz', v)));

// ---------------------------------------------------------------- phone: one panel at a time (radio · stations · events)
$('dashMTabs').addEventListener('click', e => {
    const b = e.target.closest('button[data-p]'); if (!b) return;
    DASH.panel = b.dataset.p; $('dash').dataset.panel = DASH.panel;
    document.querySelectorAll('#dashMTabs button').forEach(x => x.classList.toggle('active', x === b));
    if (DASH.panel === 'events') { DASH.evUnread = 0; renderEvBadge(); }
    if (DASH.panel === 'radio') setTimeout(() => { if (S.sig.data) renderSignal(); }, 30);
});

// ---------------------------------------------------------------- stations (left) – like the client's station list
function stationRows() {
    const L = S.live || {}, by = new Map();
    for (const e of L.last_heard || []) {
        if (DASH.stFilter !== 'all' && e.source !== DASH.stFilter) continue;
        if (DASH.stTg != null && !(e.group && String(e.dst_id) === DASH.stTg)) continue;
        const s = by.get(e.src_id);
        if (s) { s.calls++; s.dur += e.duration || 0; continue; }
        by.set(e.src_id, { ...e, calls: 1, dur: e.duration || 0, last: e.ts + (e.duration || 0) });
    }
    const on = new Map(Object.values(L.slots || {}).filter(Boolean).map(c => [c.src_id, c]));
    for (const c of on.values()) {
        if (DASH.stFilter !== 'all' && c.source !== DASH.stFilter) continue;
        if (!by.has(c.src_id)) by.set(c.src_id, { ...c, ts: c.start, calls: 0, dur: 0, last: Date.now() / 1000 });
    }
    return [...by.values()].map(s => ({ ...s, live: on.get(s.src_id) || null })).sort((a, b) => (!!b.live - !!a.live) || b.last - a.last);
}
function renderStations() {
    const el = $('stList'); if (!el) return;
    const rows = stationRows();
    $('stCount').textContent = rows.length || '';
    $('dmStations').textContent = rows.length || '';
    // talkgroups heard recently as chips – tap one to see only its stations (like the client's room choice)
    const tgs = new Map();
    for (const e of (S.live && S.live.last_heard) || []) if (e.group) tgs.set(String(e.dst_id), (tgs.get(String(e.dst_id)) || 0) + 1);
    const top = [...tgs.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8);
    if (DASH.stTg != null && !tgs.has(DASH.stTg)) DASH.stTg = null;
    $('dTgs').innerHTML = top.length ? `<button type="button" class="tgc ${DASH.stTg == null ? 'active' : ''}" data-tg="">${esc(T('All'))}</button>` + top.map(([tg, n]) =>
        `<button type="button" class="tgc ${DASH.stTg === tg ? 'active' : ''}" data-tg="${esc(tg)}" title="${esc(tgName(tg) || 'TG ' + tg)}"><b>TG ${esc(tg)}</b>${tgName(tg) ? `<span>${esc(tgName(tg))}</span>` : ''}<em>${n}</em></button>`).join('') : '';
    if (!rows.length) { el.innerHTML = `<div class="empty">${esc(T('Nothing heard yet.'))}</div>`; return; }
    el.innerHTML = rows.map(s => {
        const rf = s.source === 'rf', c = s.live;
                const tg = c ? c : s;
        const tgTxt = tg.group ? `TG ${tg.dst_id}${tgName(tg.dst_id) ? ' ' + tgName(tg.dst_id) : ''}` : `→ ${tg.dst_id}`;
        return `<div class="st-row ${c ? 'on ' + (c.source === 'rf' ? 'rf' : 'net') : ''}" role="button" tabindex="0" onclick="openStation(${Number(s.src_id)})" onkeydown="if(event.key==='Enter')openStation(${Number(s.src_id)})">
            ${avatar(s.src_id, s.callsign, s.frid)}<span class="st-dot ${c ? 'live' : rf ? 'rf' : 'net'}"></span>
            <div class="st-main"><div class="st-l1"><b translate="no">${esc(s.callsign || s.src_id)}</b>${fridBadge(s.frid)}<small translate="no">${esc(s.name || '')}</small></div>
                <div class="st-l2" translate="no">${esc(tgTxt)}</div>
                ${s.city ? `<div class="st-l3" translate="no">${esc(s.city)}</div>` : ''}</div>
            <span class="st-r"><span class="st-ic" title="${rf ? 'RF' : 'Network'}">${c ? '<i class="eq"><i></i><i></i><i></i></i>' : rf ? '📻' : '🌐'}</span>
                <small>${c ? `<span class="st-live">${esc(T('on air'))}</span>` : esc(fmtTime(s.last).slice(0, 5))}</small>${s.calls > 1 ? `<small>${s.calls}×</small>` : ''}</span></div>`;
    }).join('');
}
$('dTgs').addEventListener('click', e => { const b = e.target.closest('[data-tg]'); if (!b) return; DASH.stTg = b.dataset.tg || null; renderStations(); });
$('stFilter').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    DASH.stFilter = b.dataset.v; document.querySelectorAll('#stFilter button').forEach(x => x.classList.toggle('active', x === b)); renderStations();
});

// ---------------------------------------------------------------- events (right) – like the client's chat: one bubble per call, system notes in between
function evKey(slot, start) { return `${slot}:${Math.round(start)}`; }
function evAdd(e) {
    e.id = e.id || `${Date.now()}-${Math.random()}`;
    DASH.ev.unshift(e);
    if (DASH.ev.length > 120) DASH.ev.length = 120;
    if (!e.seed && DASH.panel !== 'events' && matchMedia('(max-width: 760px)').matches) { DASH.evUnread++; renderEvBadge(); }
    renderEvents();
}
function evSys(text, level) { evAdd({ kind: 'sys', ts: Date.now() / 1000, text, level: level || 'info' }); }
function renderEvBadge() { $('dmEvents').textContent = DASH.evUnread ? DASH.evUnread : ''; $('evNew').textContent = ''; }
function evCallHtml(e) {
    const rf = e.source === 'rf';
    const tg = e.group ? `TG ${esc(e.dst_id)}${tgName(e.dst_id) ? ` <span>${esc(tgName(e.dst_id))}</span>` : ''}` : `→ ${esc(e.dst_id)}`;
    let q = '';
    if (e.live) q = `<span class="ev-live">● ${esc(T('on air'))}</span>`;
    else {
        const parts = [`${Number(e.duration || 0).toFixed(1)} s`];
        if (rf && e.ber != null) parts.push(`<span class="pill ${berClass(e.ber).replace('good', 'ok').replace('mid', 'warn')}">BER ${Number(e.ber).toFixed(1)} %</span>`);
        if (!rf && e.loss != null) parts.push(`${Number(e.loss).toFixed(0)} % ${esc(T('loss'))}`);
        if (rf && e.rssi != null) parts.push(`${e.rssi} dBm`);
        q = parts.map(x => `<span>${x}</span>`).join('');
    }
    return `<div class="ev ev-call ${rf ? 'rf' : 'net'} ${e.live ? 'live' : ''}" onclick="openStation(${Number(e.src_id)})">
        <div class="ev-h"><b translate="no">${esc(e.callsign || e.src_id)}</b>${e.name ? `<small translate="no">${esc(e.name)}</small>` : ''}
            <span class="ev-src"><span>${rf ? '📻 RF' : '🌐 Network'}</span> · TS${e.slot}</span><time>${fmtTime(e.ts).slice(0, 5)}</time></div>
        <div class="ev-b" translate="no">${tg}${e.talker_alias ? ` · 💬 ${esc(e.talker_alias)}` : ''}</div>
        <div class="ev-q">${q}</div></div>`;
}
function renderEvents() {
    const el = $('evList'); if (!el) return;
    const rows = DASH.ev.filter(e => DASH.evFilter === 'all' || (DASH.evFilter === 'sys' ? e.kind === 'sys' : e.kind === 'call' && (DASH.evFilter === 'rf') === (e.source === 'rf')));
    if (!rows.length) { el.innerHTML = `<div class="empty">${esc(T('No events yet.'))}</div>`; return; }
    el.innerHTML = rows.slice(0, 80).map(e => {
        if (e.kind === 'call') return evCallHtml(e);
        if (e.kind === 'pos') return `<div class="ev ev-pos ${e.source === 'rf' ? 'rf' : 'net'}"><div class="ev-h"><b translate="no">${esc(e.callsign || e.src_id)}</b><span class="ev-src">📍 <span>${esc(T('Position'))}</span></span><time>${fmtTime(e.ts).slice(0, 5)}</time></div>
            <div class="ev-b"><a href="https://www.openstreetmap.org/?mlat=${Number(e.lat)}&mlon=${Number(e.lon)}#map=13/${Number(e.lat)}/${Number(e.lon)}" target="_blank" rel="noopener noreferrer">${Number(e.lat).toFixed(4)}, ${Number(e.lon).toFixed(4)}</a></div></div>`;
        return `<div class="ev ev-sys ${esc(e.level)}"><span>${esc(T(e.text))}${e.detail ? ` <b translate="no">${esc(e.detail)}</b>` : ''}</span><time>${fmtTime(e.ts).slice(0, 5)}</time></div>`;
    }).join('');
}
$('evFilter').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    DASH.evFilter = b.dataset.v; document.querySelectorAll('#evFilter button').forEach(x => x.classList.toggle('active', x === b)); renderEvents();
});
$('evClear').addEventListener('click', () => { DASH.ev = []; DASH.evUnread = 0; renderEvBadge(); renderEvents(); });

function evSeed() {
    if (DASH.seeded || !S.live) return;
    DASH.seeded = true;
    const rows = (S.live.last_heard || []).slice(0, 25).reverse();
    for (const e of rows) DASH.ev.unshift({ ...e, kind: 'call', seed: true, key: evKey(e.slot, e.ts) });
    for (const c of Object.values(S.live.slots || {}).filter(Boolean)) DASH.ev.unshift({ ...c, kind: 'call', live: true, ts: c.start, key: evKey(c.slot, c.start) });
    renderEvents();
}
// a call starts: a live bubble; it ends (“heard”): the same bubble gets duration and quality
function evSlot(slot, call) {
    if (!call) return;
    const k = evKey(slot, call.start);
    const have = DASH.ev.find(e => e.key === k);
    if (have) {      // RSSI/BER updates come several times a second – draw again only when something visible changed
        if (have.callsign === call.callsign && have.name === call.name && have.talker_alias === call.talker_alias) return;
        Object.assign(have, { callsign: call.callsign, name: call.name, talker_alias: call.talker_alias }); renderEvents(); return;
    }
    evAdd({ ...call, kind: 'call', live: true, ts: call.start, slot, key: k });
}
function evHeard(entry) {
    const live = DASH.ev.find(e => e.kind === 'call' && e.live && e.src_id === entry.src_id && e.slot === entry.slot);
    if (live) { Object.assign(live, entry, { live: false, kind: 'call', ts: live.ts }); renderEvents(); return; }
    evAdd({ ...entry, kind: 'call', key: evKey(entry.slot, entry.ts) });
}
// state changes of link, modem and mode become system notes
function evStatus(prev, now) {
    if (!prev || !now) return;
    const pl = (prev.link || {}).state, nl = (now.link || {}).state, net = S.info && S.info.network;
    if (net && pl !== nl && nl) {
        if (nl === 'connected') evSys('Connected to the DMR server', 'ok');
        else if (nl === 'failed') evAdd({ kind: 'sys', ts: Date.now() / 1000, text: 'Connection to the DMR server failed', level: 'bad', detail: (now.link || {}).reason || '' });
        else if (pl === 'connected') evSys('Connection to the DMR server lost – reconnecting', 'warn');
    }
    const pm = (prev.modem || {}).open, nm = (now.modem || {}).open;
    if (pm !== nm && nm === true && pm === false) evSys('Modem found again', 'ok');
    if (pm !== nm && nm === false) evSys('Modem not found', 'bad');
    if (prev.mode !== now.mode && ['Lockout', 'Error'].includes(now.mode)) evSys(now.mode === 'Lockout' ? 'Modem in lockout' : 'Modem error', 'bad');
}

// ---------------------------------------------------------------- displays in the right LCD
function liveCall() { const cur = S.sig.cur; return Object.values(cur).find(c => c.rf) || Object.values(cur)[0] || null; }
function vizCaption(c, act) { return c ? `<div class="sig-cap">${esc(c.callsign)} · TS${c.slot} · ${esc(T(act ? 'now' : 'last RF call'))}</div>` : ''; }

// S-meter: S1 … S9 (−121 … −73 dBm, 6 dB per S unit), then +10 … +40 dB; the needle follows the RSSI of the running RF call
function renderSmeter(el) {
    const act = liveCall(), c = act || S.sig.last;
    const p = c && [...c.pts].reverse().find(x => x.rssi != null);
    const rssi = act && act.rf && p ? Number(p.rssi) : null;
    const ber = c && [...c.pts].reverse().find(x => x.ber != null);
    const now = Date.now() / 1000;
    if (rssi != null && (!DASH.peak || rssi > DASH.peak.v || now - DASH.peak.t > 3)) DASH.peak = { v: rssi, t: now };
    const [W, H] = boxSize(el, 150);
    const cx = W / 2, cy = H - 16, r = Math.max(40, Math.min(W * 0.44, (H - 30) / 1.0));
    const frac = v => v <= -73 ? Math.max(0, (v + 121) / 48) * 0.62 : 0.62 + Math.min(1, (v + 73) / 40) * 0.38;
    const ang = f => Math.PI * (5 / 6 - f * 2 / 3);           // from 150° (left) to 30° (right)
    const pt = (f, rr) => [cx + Math.cos(ang(f)) * rr, cy - Math.sin(ang(f)) * rr];
    let ticks = '';
    [['1', -121], ['3', -109], ['5', -97], ['7', -85], ['9', -73], ['+20', -53], ['+40', -33]].forEach(([l, v]) => {
        const f = frac(v), [x1, y1] = pt(f, r), [x2, y2] = pt(f, r * 0.88), [tx, ty] = pt(f, r * 0.76);
        ticks += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" class="sm-tick ${v > -73 ? 'plus' : ''}"/>
            <text x="${tx.toFixed(1)}" y="${(ty + 4).toFixed(1)}" class="sm-lbl ${v > -73 ? 'plus' : ''}">${l}</text>`;
    });
    for (let v = -121; v <= -33; v += 6) { const [x1, y1] = pt(frac(v), r), [x2, y2] = pt(frac(v), r * 0.94); ticks += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" class="sm-tick sm"/>`; }
    const arc = (f0, f1, cls) => { const [x0, y0] = pt(f0, r), [x1, y1] = pt(f1, r); return `<path d="M${x0.toFixed(1)},${y0.toFixed(1)} A${r.toFixed(1)},${r.toFixed(1)} 0 0 1 ${x1.toFixed(1)},${y1.toFixed(1)}" class="sm-arc ${cls}"/>`; };
    const f = rssi == null ? 0 : frac(rssi), [nx, ny] = pt(f, r * 0.97);
    const pk = DASH.peak && now - DASH.peak.t < 3 && rssi != null ? (() => { const [px, py] = pt(frac(DASH.peak.v), r); return `<circle cx="${px.toFixed(1)}" cy="${py.toFixed(1)}" r="3.5" class="sm-peak"/>`; })() : '';
    el.innerHTML = svgEl(W, H, `${arc(0, 0.62, 'base')}${arc(0.62, 1, 'plus')}${ticks}${pk}
        <line x1="${cx}" y1="${cy}" x2="${nx.toFixed(1)}" y2="${ny.toFixed(1)}" class="sm-needle ${rssi == null ? 'rest' : ''}"/><circle cx="${cx}" cy="${cy}" r="7" class="sm-hub"/>
`)
        + `<div class="sm-read ${rssi == null ? 'idle' : ''}"><b class="seg7">${rssi != null ? `${rssi} dBm` : ''}</b>${rssi == null ? `<small>${esc(T(act && !act.rf ? 'Network call – RSSI is measured on RF only' : 'Waiting for an RF call …'))}</small>` : ''}</div>`
        + (act ? vizCaption(c, true) : '');
    $('sigBerNow').innerHTML = ber && act ? `<span class="pill ${berClass(ber.ber).replace('good', 'ok').replace('mid', 'warn')}">BER ${ber.ber.toFixed(1)} %</span>` : rssi != null ? `${rssi} dBm` : '–';
}
// RSSI scope: phosphor trace of the RSSI of the running (or last) RF call
function renderScope(el) {
    const act = liveCall(), c = act || S.sig.last;
    const [W, H] = boxSize(el, 150);
    const y = v => H - (Math.max(-125, Math.min(-35, v)) + 125) / 90 * H;
    let grid = '';
    for (let k = 1; k < 8; k++) grid += `<line x1="${(k * W / 8).toFixed(1)}" x2="${(k * W / 8).toFixed(1)}" y1="0" y2="${H}" class="sc-grid"/>`;
    [-110, -90, -70, -50].forEach(v => { grid += `<line x1="0" x2="${W}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}" class="sc-grid"/><text x="4" y="${(y(v) - 3).toFixed(1)}" class="ax">${v}</text>`; });
    const pts = c ? c.pts.filter(p => p.rssi != null) : [];
    if (!pts.length) {
        el.innerHTML = svgEl(W, H, grid) + `<div class="sig-empty">${esc(T(act && !act.rf ? 'Network call – RSSI is measured on RF only' : 'Waiting for an RF call …'))}</div>`;
        $('sigBerNow').textContent = act ? (act.rf ? '…' : '🌐') : '–'; return;
    }
    const tMax = Math.max(10, ...pts.map(p => p.t)), x = t => t / tMax * W;
    const line = pts.map((p, k) => `${k ? 'L' : 'M'}${x(p.t).toFixed(1)},${y(p.rssi).toFixed(1)}`).join(' ');
    const last = pts[pts.length - 1];
    el.innerHTML = svgEl(W, H, `${grid}<path d="${line}" class="sc-glow"/><path d="${line}" class="sc-line"/><circle cx="${x(last.t).toFixed(1)}" cy="${y(last.rssi).toFixed(1)}" r="4" class="sc-dot"/>`) + vizCaption(c, !!act);
    $('sigBerNow').textContent = `${last.rssi} dBm`;
}
// waterfall: one row every half second, TS1 left, TS2 right; RF magenta (brighter = stronger), network red (like the LEDs)
function fallTick() {
    const L = S.live || {}, row = { t: Date.now() / 1000 };
    for (const n of [1, 2]) {
        const c = L.slots && L.slots[String(n)];
        row['s' + n] = c ? { rf: c.source === 'rf', v: c.source === 'rf' && c.rssi_live != null ? Math.max(0.25, Math.min(1, (Number(c.rssi_live) + 120) / 60)) : 0.75 } : null;
    }
    DASH.fall.unshift(row);
    if (DASH.fall.length > 240) DASH.fall.length = 240;
    if (dashGet('viz') === 'fall' && !document.hidden) renderFall($('chBerLive'));
}
function renderFall(el) {
    if (!el) return;
    let cv = el.querySelector('canvas.fall');
    if (!cv) { el.innerHTML = `<canvas class="fall"></canvas><div class="fall-lbl"><span>TS1</span><span>TS2</span></div><div class="fall-t">${esc(T('2 min'))}</div>`; cv = el.querySelector('canvas.fall'); }
    const dpr = Math.min(2, devicePixelRatio || 1), W = Math.max(200, el.clientWidth), H = Math.max(60, el.clientHeight);
    if (cv.width !== Math.round(W * dpr) || cv.height !== Math.round(H * dpr)) { cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); }
    const g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    const cs = getComputedStyle($('radio')), rx = cs.getPropertyValue('--rx').trim() || '#ff2dd1', nx = cs.getPropertyValue('--tx').trim() || '#ff453a';
    const rowH = H / 240, half = W / 2;
    DASH.fall.forEach((r, k) => {
        for (const n of [1, 2]) {
            const s = r['s' + n]; if (!s) continue;
            const x0 = (n - 1) * half;
            const grad = g.createLinearGradient(x0, 0, x0 + half, 0);
            const col = s.rf ? rx : nx;
            grad.addColorStop(0, 'transparent'); grad.addColorStop(0.5, col); grad.addColorStop(1, 'transparent');
            g.globalAlpha = s.v * (1 - k / 300); g.fillStyle = grad;
            const w = half * (0.35 + 0.6 * s.v);
            g.fillRect(x0 + (half - w) / 2, k * rowH, w, rowH + 0.6);
        }
    });
    g.globalAlpha = 1;
    g.strokeStyle = cs.getPropertyValue('--lcd-line').trim() || 'rgba(90,200,250,.25)'; g.setLineDash([3, 4]);
    g.beginPath(); g.moveTo(half, 0); g.lineTo(half, H); g.stroke(); g.setLineDash([]);
    const act = liveCall();
    $('sigBerNow').textContent = act ? (act.rf ? '▼ RX' : '▲ TX') : '–';
}
setInterval(fallTick, 500);

// ---------------------------------------------------------------- hooks into app.js
(function hook() {
    const _sigLive = renderSigLive;
    renderSigLive = function () {
        const v = dashGet('viz'), el = $('chBerLive'); if (!el) return;
        if (v !== 'fall' && el.querySelector('canvas.fall')) el.innerHTML = '';
        if (v === 'smeter') return renderSmeter(el);
        if (v === 'scope') return renderScope(el);
        if (v === 'fall') return renderFall(el);
        return _sigLive();
    };
    const _lh = renderLH;
    renderLH = function (newId) { _lh(newId); renderStations(); renderLastLine(); };
    const _slots = renderSlots;
    renderSlots = function () {
        _slots();
        const sig = Object.values((S.live && S.live.slots) || {}).filter(Boolean).map(c => `${c.src_id}@${c.start}:${c.callsign}`).join('|');
        if (sig !== DASH.slotSig) { DASH.slotSig = sig; renderStations(); }        // not on every RSSI/BER update
    };
    const _chips = renderChips;
    renderChips = function () {
        const was = DASH.wsOk; _chips();
        if (was !== undefined && was !== S.wsOk) evSys(S.wsOk ? 'Live data connected again' : 'Live data offline – reconnecting', S.wsOk ? 'ok' : 'warn');
        DASH.wsOk = S.wsOk;
    };
    const _ev = onEvent;
    onEvent = function (ev) {
        const prev = S.live ? { link: { ...(S.live.link || {}) }, modem: { ...(S.live.modem || {}) }, mode: S.live.mode } : null;
        _ev(ev);
        try {
            if (ev.type === 'hello') { evSeed(); renderStations(); }
            else if (ev.type === 'status') evStatus(prev, S.live);
            else if (ev.type === 'slot') evSlot(ev.slot, ev.call);
            else if (ev.type === 'heard') evHeard(ev.entry);
            else if (ev.type === 'position') evAdd({ kind: 'pos', ...ev.position });
            else if (ev.type === 'update') evSys('A new version is available', 'info');
            else if (ev.type === 'ui' || ev.type === 'info') dashApply();
        } catch (e) { console.error(e); }
    };
    const _sig = renderSignal;
    renderSignal = function () {
        _sig();
        const d = S.sig.data && S.sig.data.today; if (!d) return;
        $('sQ').innerHTML = (d.ber_good || d.ber_mid || d.ber_bad) ? `<i class="q good"></i>${d.ber_good}<i class="q mid"></i>${d.ber_mid}<i class="q bad"></i>${d.ber_bad}` : '';
        $('sQ').title = T('RF calls today: clean / audible / bad');
    };
    const _all = renderAll;
    renderAll = function () { _all(); dashApply(); renderStations(); renderLastLine(); };
})();

// last calls as one line in the display (like the client: “LAST 16:29 DG9ABC 0:38 · …”)
function renderLastLine() {
    const el = $('lcdLast'); if (!el) return;
    const rows = ((S.live && S.live.last_heard) || []).slice(0, 4);
    el.innerHTML = rows.length ? `<b>${esc(T('LAST'))}</b>` + rows.map(e => `<span><time>${fmtTime(e.ts + e.duration).slice(0, 5)}</time> <em translate="no">${esc(e.callsign || e.src_id)}</em> ${fmtClock(e.duration)}</span>`).join('') : '';
}

dashLoadPref();
dashApply();
