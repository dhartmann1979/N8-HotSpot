/* N8-Hotspot web interface. No build step, no external libraries. */
'use strict';

const $ = id => document.getElementById(id);
const S = { info: null, me: null, live: null, ws: null, wsOk: false, lhFilter: 'all', today: null,
            stats: { range: 'today', metric: 'duration', by: 'tg', data: null, slots: {} },
            admin: { tab: 'settings', settings: null, cal: null, logs: [], logFilter: 'all' }, tab: 'live' };

// ---------------------------------------------------------------- helpers
function esc(v) { return String(v ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])); }

// 🛡️ 3.5: no inline event handlers – the Content-Security-Policy allows scripts only from this server ('unsafe-inline' is gone).
// Markup names a global function and its arguments: data-click / data-change / data-submit = function name, plus data-args (JSON,
// written with ACT(...)). "@this" = the element, "@event" = the event, "@checked" = its checked state. data-stop stops a parent's
// data-click, data-err="remove|fb" replaces onerror on images. Arguments are JSON in an escaped attribute – a quote in a value
// can no longer break out of the handler.
function ACT(...a) { return `data-args="${esc(JSON.stringify(a))}"`; }
function actRun(el, name, ev) {
    const fn = name && window[name];
    if (typeof fn !== 'function') return;
    let a = [];
    try { a = el.dataset.args ? JSON.parse(el.dataset.args) : []; } catch (e) { return; }
    return fn(...a.map(x => x === '@this' ? el : x === '@event' ? ev : x === '@checked' ? el.checked : x));
}
document.addEventListener('click', ev => {
    const el = ev.target.closest('[data-click],[data-stop]');
    if (el && el.dataset.click !== undefined && !el.disabled) actRun(el, el.dataset.click, ev);
});
document.addEventListener('keydown', ev => {          // role="button" rows: Enter like a click (real buttons do that themselves)
    if (ev.key !== 'Enter') return;
    const el = ev.target.closest('[data-click][role=button]');
    if (el && el === ev.target && !/^(BUTTON|A|INPUT|SELECT|TEXTAREA)$/.test(el.tagName)) actRun(el, el.dataset.click, ev);
});
document.addEventListener('change', ev => { const el = ev.target.closest('[data-change]'); if (el) actRun(el, el.dataset.change, ev); });
document.addEventListener('submit', ev => {
    const f = ev.target.closest('[data-submit]');
    if (!f) return;
    ev.preventDefault();
    actRun(f, f.dataset.submit, ev);
});
document.addEventListener('error', ev => {            // error does not bubble – caught on the way down
    const el = ev.target;
    if (!el || !el.dataset || !el.dataset.err) return;
    if (el.dataset.err === 'fb') el.replaceWith(document.createTextNode(el.dataset.fb || ''));
    else el.remove();
}, true);
function pwToggle(btn, clearMask) {
    const i = btn.previousElementSibling;
    i.type = i.type === 'password' ? 'text' : 'password';
    if (clearMask && i.value === '••••••••') i.value = '';
}
function uncheckOther(el, id) { if (el.checked && $(id)) $(id).checked = false; }
async function api(method, url, body) {
    const opt = { method, credentials: 'same-origin', headers: { 'X-N8': '1' } };
    if (body !== undefined) { opt.headers['Content-Type'] = 'application/json'; opt.body = JSON.stringify(body); }
    const r = await fetch(url, opt);
    let j = {};
    try { j = await r.json(); } catch (e) {}
    if (!r.ok) { const err = new Error(j.error || r.statusText); err.status = r.status; throw err; }
    return j;
}
function fmtDur(s, short) {
    s = Math.round(s || 0);
    if (s < 60) return `${s} s`;
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), sec = s % 60;
    if (h) return short ? `${h} h${m ? ' ' + m + ' m' : ''}` : `${h} h ${m} m`;
    return short || !sec ? `${m} m` : `${m} m ${sec} s`;
}
function fmtClock(sec) { sec = Math.max(0, Math.floor(sec)); return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`; }
function fmtFreq(hz) { if (!hz) return '–'; return (hz / 1e6).toFixed(hz % 100 ? 5 : 4) + ' MHz'; }
function fmtFreqLong(hz) { const s = String(hz).padStart(9, '0'); return `${s.slice(0, 3)}.${s.slice(3, 6)} ${s.slice(6)} MHz`; }
function fmtTime(ts) { return new Date(ts * 1000).toLocaleTimeString(N8Kit.locale(), { hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
function fmtDate(ts) { return ts ? new Date(ts * 1000).toLocaleString(N8Kit.locale(), { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : '–'; }
function ago(ts) {
    const d = Date.now() / 1000 - ts;
    if (d < 60) return 'just now'; if (d < 3600) return `${Math.floor(d / 60)} min ago`;
    if (d < 86400) return `${Math.floor(d / 3600)} h ago`; return fmtDate(ts);
}
function fmtBytes(b) { if (b == null) return '–'; const u = ['B', 'KB', 'MB', 'GB', 'TB']; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return `${b.toFixed(b < 10 && i ? 1 : 0)} ${u[i]}`; }
function initials(c) { return esc((c || '?').replace(/[^A-Za-z0-9]/g, '').slice(0, 2).toUpperCase() || '?'); }
function avatarColor(id) { const h = (Number(id) * 47) % 360; return `linear-gradient(135deg, hsl(${h} 70% 50%), hsl(${(h + 40) % 360} 75% 42%))`; }
function avatar(id, call, frid, cls) {
    const img = frid && S.info && S.info.avatars && id ? `<img src="/api/avatar/${id}" alt="" loading="lazy" data-err="remove">` : '';
    return `<span class="avatar ${cls || ''}" style="background:${avatarColor(id)}">${initials(call)}${img}</span>`;
}
function fridBadge(on) { return on ? '<span class="frid" title="Registered at FreeRadioID.net">FRID</span>' : ''; }
function tgName(tg) { return (S.info && S.info.tg_names && S.info.tg_names[tg]) || ''; }
function target(e) {
    if (!e.group) return `👤 ${esc(e.dst_id)}`;
    const n = tgName(e.dst_id);
    return `<span class="pill tg">TG ${esc(e.dst_id)}${n ? ` <span class="dim" style="font-weight:500">${esc(n)}</span>` : ''}</span>`;
}
function toast(msg, bad) {
    const t = document.createElement('div');
    t.className = 'chip ' + (bad ? 'bad' : 'ok');
    t.style.cssText = 'position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:4000;box-shadow:0 10px 30px rgba(0,0,0,.4)';
    t.textContent = msg; document.body.appendChild(t); setTimeout(() => t.remove(), 3200);
}
function isAdmin() { return S.me && S.me.role === 'admin'; }

// ---------------------------------------------------------------- boot
async function boot() {
    try {
        const info = await api('GET', '/api/info');
        S.info = info; S.me = info.user || null;
        applyUI(info);
        if (info.login_required && !S.me) { renderHeader(); openLogin(true); return; }
        renderAll();
        connectWS();
        loadToday();
        loadSignal();
        checkUpdateQuiet();
        const h = location.hash.replace('#', '');
        // 🚀 fresh hotspot: after the own password, the setup assistant asks for the few things the hotspot needs
        if (info.setup_needed && isAdmin() && !S.me.default_pw && !sessionStorage.getItem('n8hs.setupLater')) setTimeout(openSetup, 400);
        if (h) { const [t, a] = h.split('/'); if (t === 'stats' || t === 'tgs') showTab(t); else if (t === 'admin' && isAdmin()) showTab('admin', a); }
    } catch (e) { console.error(e); setTimeout(boot, 3000); }
}
function renderAll() { renderHeader(); renderUser(); renderInfo(); renderSlots(); renderLH(); renderFooter(S.info.build); }

function renderHeader() {
    const i = S.info || {};
    $('title').textContent = i.title || 'N8 Hotspot';
    document.title = i.title || 'N8 Hotspot';
    if (i.callsign) $('subtitle').textContent = `${i.callsign} · ${i.hotspot_id} · ${fmtFreq(i.rx_freq)} · CC${i.color_code}${i.demo ? ' · Demo' : ''}`;
    $('tabAdminBtn').classList.toggle('hidden', !isAdmin());
    $('defaultBanner').classList.toggle('hidden', !(isAdmin() && S.me.default_pw));
}
// Abstürze (N8 Kit): Hinweisfenster nach der Anmeldung (und beim Laden als Admin), bis die Befunde als gelesen markiert sind
async function checkCrashes(force) {
    if (!isAdmin()) return;
    const d = await N8Kit.sys.crashPopup({ req: api, force, open: () => showTab('admin', 'sys-crashes'),
        onAck: () => { S.crashNew = 0; if (S.tab === 'admin') showAdmin(S.admin.tab); } });
    const n = d ? d.unacked || 0 : 0;
    if (n !== (S.crashNew || 0)) { S.crashNew = n; if (S.tab === 'admin') showAdmin(S.admin.tab); }
}
function renderUser() {
    const el = $('userArea');
    if (isAdmin() && !S.crashChecked) { S.crashChecked = true; setTimeout(() => checkCrashes(), 900); setTimeout(() => checkLegal(), 1300); }
    if (!isAdmin() && $('legalBanner')) $('legalBanner').hidden = true;
    if (!S.me) S.crashChecked = false;
    // N8 Kit 1.6: 🔐 Login – or avatar + name ▾ (my account, admin, log out), the same in every N8 system
    const ROLE = { superadmin: 'Superadmin', admin: 'Admin', user: 'User' };
    N8Kit.userMenu(el, S.me && { name: S.me.display_name || S.me.username, role: S.me.role, sub: S.me.display_name ? S.me.username : '' }, {
        btnClass: S.me ? 'btn' : 'btn primary', loginLabel: 'Log in', logoutLabel: 'Log out', roleLabel: S.me && (ROLE[S.me.role] || S.me.role),
        onLogin: () => openLogin(), onLogout: logout,
        items: [
            { icon: '🔑', label: 'My account', onClick: () => openAccount() },
            { icon: '⚙️', label: 'Admin', onClick: () => showTab('admin'), hidden: !isAdmin(), sep: true },
        ],
    });
}

// ---------------------------------------------------------------- modals
function modal(html, locked) {
    $('modalRoot').innerHTML = `<div class="overlay" id="ov"><div class="modal">${html}</div></div>`;
    if (!locked) $('ov').addEventListener('click', e => { if (e.target.id === 'ov') closeModal(); });
}
function closeModal() { $('modalRoot').innerHTML = ''; }
document.addEventListener('keydown', e => { if (e.key === 'Escape' && !$('ov')?.dataset.locked) closeModal(); });

function openLogin(locked) {
    N8Kit.login.open({
        logo: '/static/n8schicht-icon.svg', title: (S.info && S.info.title) || 'N8 Hotspot',
        subtitle: locked ? 'This hotspot is private. Please log in.' : 'Log in to change settings.',
        remember: 'Stay logged in (30 days)', closable: !locked,
        submit: async v => {
            const r = await api('POST', '/api/auth/login', { username: v.username, password: v.password, remember: v.remember });
            S.me = r.user; closeModal();
            if (S.ws) { try { S.ws.close(); } catch (e) {} }
            setTimeout(async () => { await boot(); if (r.default_login) openAccount(true); }, 0);
        },
    });
    factoryHint();
}
// 🔑 fresh hotspot: the factory login is shown in the login window until an own password is set
function factoryHint() {
    const f = document.querySelector('.n8-login-ov .n8-login');
    if (!f || !(S.info && S.info.factory_login) || f.querySelector('.n8-login-factory')) return;
    const d = document.createElement('div');
    d.className = 'n8-login-factory';
    d.innerHTML = `<b>🔑 ${esc(T('First login'))}</b><span>${esc(T('User'))}: <code>n8schicht</code></span><span>${esc(T('Password'))}: <code>n8schicht</code></span>
        <small>${esc(T('Then set your own password – the factory login stops working.'))}</small>`;
    d.title = T('Fill in');
    d.addEventListener('click', () => { f.username.value = 'n8schicht'; f.password.value = 'n8schicht'; f.querySelector('.n8-login-go').focus(); });
    const sub = f.querySelector('.n8-login-sub') || f.querySelector('h2');
    sub.after(d);
}
async function logout() { await api('POST', '/api/auth/logout', {}); location.hash = ''; location.reload(); }
function openAccount(force) {
    modal(`<h2>🔑 My account</h2>
        ${force ? '<p class="dim" style="margin:4px 0 10px">You are using the factory login. Choose your own username and password – the factory login stops working then.</p>' : ''}
        <form data-submit="saveAccount" ${ACT("@this")}>
            <div class="row"><label>Username</label><input type="text" name="username" value="${esc(S.me.username)}" autocomplete="username"></div>
            <div class="row"><label>Current password</label><input type="password" name="old" required autocomplete="current-password"></div>
            <div class="row"><label>New password (min. 8)</label><input type="password" name="new" required minlength="8" autocomplete="new-password"></div>
            <div class="row"><label>Repeat</label><input type="password" name="rep" required minlength="8" autocomplete="new-password"></div>
            <div class="err" id="accErr"></div>
            <div class="actions"><button type="button" class="btn" data-click="closeModal">Later</button><button class="btn primary">Save</button></div>
        </form>`);
}
async function saveAccount(f) {
    if (f.new.value !== f.rep.value) { $('accErr').textContent = 'The new passwords differ.'; return; }
    try {
        const r = await api('POST', '/api/auth/password', { old: f.old.value, new: f.new.value, username: f.username.value.trim() });
        closeModal(); toast('Saved. Please log in again.');
        setTimeout(() => location.reload(), 1200);
    } catch (e) { $('accErr').textContent = e.message; }
}
// ---------------------------------------------------------------- 🚀 setup assistant (3.5.1)
// The image sets itself up without any question; everything the hotspot needs is asked here, in the browser.
async function openSetup() {
    let d;
    try { d = await api('GET', '/api/admin/settings'); } catch (e) { return; }
    const v = {}; d.sections.forEach(sec => sec.fields.forEach(f => { v[f.key] = f.value; }));
    const presets = d.modem_presets || {}, masters = d.master_presets || {};
    const mhz = hz => (Number(hz || 0) / 1e6).toFixed(4);
    S.setupPresets = presets;
    modal(`<h2>🚀 ${esc(T('Set up the hotspot'))}</h2>
        <p class="dim" style="margin:2px 0 12px">${esc(T('Everything else is installed. Enter what your hotspot needs – all of it can be changed later under Admin → Settings.'))}</p>
        <form id="setupForm" class="setup-form" data-submit="saveSetup" ${ACT("@this")}>
          <fieldset><legend>📻 ${esc(T('Station'))}</legend>
            <label>${esc(T('Callsign'))}<input name="station.callsign" required pattern="[A-Za-z0-9]{3,8}" autocapitalize="characters" placeholder="DL1ABC" value="${esc(String(v['station.callsign']).toUpperCase() === 'N0CALL' ? '' : v['station.callsign'])}"></label>
            <label>${esc(T('DMR ID'))}<input name="station.dmr_id" required inputmode="numeric" pattern="[0-9]{7}" placeholder="2621234" value="${esc(String(v['station.dmr_id']) === '1234567' ? '' : v['station.dmr_id'])}"></label>
            <label>${esc(T('Hotspot suffix'))}<input name="station.suffix" inputmode="numeric" pattern="([0-9]{2})?" value="${esc(v['station.suffix'] || '')}"></label>
            <label>${esc(T('Location'))}<input name="station.location" placeholder="${esc(T('City or locator, shown to the server'))}" value="${esc(v['station.location'] || '')}"></label>
          </fieldset>
          <fieldset><legend>📡 ${esc(T('Modem'))}</legend>
            <label class="wide">${esc(T('Modem board'))}<select name="modem.preset" data-change="setupPreset" ${ACT("@this")}>${Object.entries(presets).map(([k, p]) => `<option value="${esc(k)}"${k === v['modem.preset'] ? ' selected' : ''}>${esc(T(p.label))}</option>`).join('')}</select></label>
            <label>${esc(T('Serial port'))}<span class="setup-port"><input name="modem.port" value="${esc(v['modem.port'] || '')}"><button type="button" class="btn" data-click="setupScan" ${ACT("@this")}>🔍 ${esc(T('Find'))}</button></span></label>
            <label>${esc(T('RX frequency (MHz)'))}<input name="modem.rx_freq" required inputmode="decimal" value="${mhz(v['modem.rx_freq'])}"></label>
            <label>${esc(T('TX frequency (MHz)'))}<input name="modem.tx_freq" required inputmode="decimal" value="${mhz(v['modem.tx_freq'])}"></label>
            <label class="chk"><input type="checkbox" name="modem.duplex"${v['modem.duplex'] ? ' checked' : ''}> ${esc(T('Duplex (two time slots)'))}</label>
            <div class="setup-msg dim" id="setupScanMsg"></div>
          </fieldset>
          <fieldset><legend>🌐 ${esc(T('DMR network'))}</legend>
            <label>${esc(T('Server'))}<select name="network.preset">${Object.entries(masters).map(([k, p]) => `<option value="${esc(k)}"${k === v['network.preset'] ? ' selected' : ''}>${esc(T(p.label))}</option>`).join('')}</select></label>
            <label>${esc(T('Password'))}<input name="network.password" type="password" autocomplete="new-password" placeholder="${esc(v['network.password'] ? T('unchanged') : '')}"></label>
            <div class="setup-msg dim">${esc(T('At the N8schicht: your FreeRadioID.net password (full access) or the guest password'))}</div>
          </fieldset>
          <div class="err" id="setupErr" style="color:var(--bad,#ff453a);min-height:1.2em"></div>
          <div class="actions"><button type="button" class="btn" data-click="setupLater">${esc(T('Later'))}</button>
            <button class="btn primary" id="setupGo">${esc(T('Save and start'))}</button></div>
        </form>`, true);
    $('ov').querySelector('.modal').classList.add('wide');
}
function setupPreset(sel) {
    const f = sel.form, q = (S.setupPresets || {})[sel.value];
    if (!q || sel.value === 'custom') return;
    if (q.port) f['modem.port'].value = q.port;
    f['modem.duplex'].checked = !!q.duplex;
}
async function setupScan(btn) {
    const f = btn.form, msg = $('setupScanMsg');
    btn.disabled = true; msg.textContent = '⏳ ' + T('Scanning …');
    try {
        const d = await api('POST', '/api/admin/serial/scan', { stop_mmdvmhost: true });
        const m = d.ports.find(p => p.modem);
        if (m) { f['modem.port'].value = m.port; msg.textContent = '✓ ' + T('Modem found on') + ' ' + m.port + ' – ' + (m.modem.description || ''); }
        else msg.textContent = T('No modem answered. Is the board plugged in? On a GPIO hat: reboot once after the installation.');
    } catch (e) { msg.textContent = e.message; }
    btn.disabled = false;
}
function setupLater() { sessionStorage.setItem('n8hs.setupLater', '1'); closeModal(); }
async function saveSetup(f) {
    const err = $('setupErr'), go = $('setupGo');
    err.textContent = '';
    const changes = {};
    for (const k of ['station.callsign', 'station.dmr_id', 'station.suffix', 'station.location', 'modem.preset', 'modem.port', 'modem.rx_freq', 'modem.tx_freq', 'network.preset']) changes[k] = f[k].value.trim();
    changes['station.callsign'] = changes['station.callsign'].toUpperCase();
    changes['modem.duplex'] = f['modem.duplex'].checked;
    changes['dmr.slot1'] = f['modem.duplex'].checked;
    if (!changes['modem.duplex']) changes['modem.tx_freq'] = changes['modem.rx_freq'];
    if (f['network.password'].value) changes['network.password'] = f['network.password'].value;
    go.disabled = true;
    try {
        await api('POST', '/api/admin/settings', { changes });
        try { await api('POST', '/api/admin/apply', {}); setRestart(false); } catch (e) { /* the banner offers it again */ }
        closeModal(); toast(T('Hotspot set up – the radio service runs with your settings'));
        S.info = await api('GET', '/api/info'); renderAll();
    } catch (e) { err.textContent = e.message; }
    go.disabled = false;
}

function confirmBox(text, okLabel, cls) {
    return new Promise(res => {
        modal(`<h2>${esc(text.title)}</h2><p class="dim">${text.body}</p>
            <div class="actions"><button class="btn" id="cNo">Cancel</button><button class="btn ${cls || 'primary'}" id="cYes">${esc(okLabel)}</button></div>`);
        $('cNo').onclick = () => { closeModal(); res(false); };
        $('cYes').onclick = () => { closeModal(); res(true); };
    });
}

// ---------------------------------------------------------------- station view
async function openStation(id) {
    if (!id) return;
    modal('<div class="empty">Loading …</div>');
    $('ov').querySelector('.modal').classList.add('wide');
    let d;
    try { d = await api('GET', `/api/station/${id}`); } catch (e) { $('ov').querySelector('.modal').innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
    const p = d.profile || {}, h = d.heard;
    const place = [p.city, p.state, p.country].filter(Boolean).join(', ');
    const big = `<span class="avatar xl" style="background:${avatarColor(id)}">${initials(d.callsign)}${d.avatar ? `<img src="${d.avatar}" alt="" data-err="remove">` : ''}</span>`;
    const recent = d.recent.map(r => `<tr><td>${fmtDate(r.ts)}</td><td><span class="pill ${r.source === 'rf' ? 'rf' : 'net'}">${r.source === 'rf' ? '📻 RF' : '🌐 Net'}</span></td>
        <td>${r.group ? 'TG ' + esc(r.dst_id) + (tgName(r.dst_id) ? ` <span class="dim">${esc(tgName(r.dst_id))}</span>` : '') : '👤 ' + esc(r.dst_id)}</td><td class="num">${r.duration.toFixed(1)} s</td>
        <td class="num hide-sm">${r.source === 'rf' && r.ber != null ? r.ber.toFixed(1) + ' %' : r.loss != null ? r.loss.toFixed(0) + ' % loss' : '–'}</td></tr>`).join('');
    $('ov').querySelector('.modal').innerHTML = `
        <div class="st-head">${big}<div style="min-width:0">
            <div class="st-call">${esc(d.callsign || id)} ${fridBadge(d.frid)}</div>
            <div class="dim">${esc(p.name || '')}${p.name && place ? ' · ' : ''}${esc(place)}</div>
            <div class="dim mono" style="font-size:12.5px;margin-top:2px">DMR ID ${esc(id)}</div></div>
            <button class="btn small" style="margin-left:auto;align-self:flex-start" data-click="closeModal">✕</button></div>
        ${d.frid ? `<div class="banner" style="margin:12px 0 0;background:linear-gradient(135deg,rgba(48,209,88,.2),rgba(48,209,88,.05));border:1px solid rgba(48,209,88,.4)">
            <span>🛡️ <b>Registered at FreeRadioID.net</b>${p.remarks ? ' · ' + esc(p.remarks) : ''}</span>
            <a class="btn small" target="_blank" rel="noopener" href="https://freeradioid.net/api/dmr/user/?id=${encodeURIComponent(id)}">freeradioid.net ↗</a></div>` : ''}
        <div class="kpis" style="margin:14px 0 10px">
            <div class="kpi"><div class="k">📞 Calls (30 d)</div><div class="v">${h.calls}</div></div>
            <div class="kpi"><div class="k">⏱️ Airtime</div><div class="v">${fmtDur(h.duration, true)}</div></div>
            <div class="kpi"><div class="k">📻 Via RF</div><div class="v">${h.rf_calls}</div></div>
            <div class="kpi"><div class="k">🕑 Last heard</div><div class="v" style="font-size:15px">${h.last ? ago(h.last) : '–'}</div></div></div>
        ${d.talkgroups.length ? `<div class="dim" style="font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;margin:6px 0">Talkgroups</div>
            <div style="display:flex;flex-wrap:wrap;gap:6px">${d.talkgroups.map(t => `<span class="pill tg">TG ${t.tg}${t.name ? ` <span class="dim" style="font-weight:500">${esc(t.name)}</span>` : ''} · ${fmtDur(t.duration, true)}</span>`).join('')}</div>` : ''}
        ${recent ? `<div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th>Time</th><th>Source</th><th>Target</th><th class="num">Duration</th><th class="num hide-sm">BER / Loss</th></tr></thead><tbody>${recent}</tbody></table></div>`
                 : '<div class="empty">Not heard on this hotspot yet.</div>'}`;
}

// ---------------------------------------------------------------- tabs
function showTab(tab, sub) {
    S.tab = tab;
    document.querySelectorAll('#mainTabs button').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
    ['live', 'stats', 'tgs', 'admin'].forEach(t => $('tab-' + t).classList.toggle('hidden', t !== tab));
    if (tab === 'stats') loadStats();
    if (tab === 'tgs') loadTalkgroups();
    if (tab === 'admin') showAdmin(sub || S.admin.tab);
    history.replaceState(null, '', tab === 'live' ? location.pathname : '#' + tab + (tab === 'admin' ? '/' + (sub || S.admin.tab) : ''));
    hideTip();
}
$('mainTabs').addEventListener('click', e => { const b = e.target.closest('button[data-tab]'); if (b) showTab(b.dataset.tab); });

// ---------------------------------------------------------------- websocket
function connectWS() {
    const ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
    S.ws = ws;
    ws.onopen = () => { S.wsOk = true; renderChips(); };
    ws.onclose = () => { S.wsOk = false; renderChips(); setTimeout(() => { if (S.ws === ws) connectWS(); }, 3000); };
    ws.onmessage = m => { try { onEvent(JSON.parse(m.data)); } catch (e) { console.error(e); } };
}
let todayTimer = null;
function onEvent(ev) {
    switch (ev.type) {
        case 'hello': case 'status': S.live = ev.status; renderChips(); renderSlots(); renderInfo(); if (ev.type === 'hello') renderLH(); break;
        case 'slot': if (S.live) { S.live.slots[String(ev.slot)] = ev.call; renderSlots(); renderLeds(); sigSample(ev.slot, ev.call); } break;
        case 'heard':
            if (S.live) { S.live.last_heard.unshift(ev.entry); S.live.last_heard.length = Math.min(S.live.last_heard.length, 40); renderLH(ev.entry.id); }
            clearTimeout(todayTimer); todayTimer = setTimeout(() => { loadToday(); loadSignal(); if (S.tab === 'stats') loadStats(); }, 1500);
            break;
        case 'info': S.info = { ...S.info, ...ev.info }; renderHeader(); renderInfo(); break;
        case 'ui': S.info = { ...S.info, theme: ev.theme, links: ev.links, build: ev.build, dash: ev.dash || (S.info && S.info.dash) };
            if (!(S.tab === 'admin' && S.admin.tab === 'appearance')) applyUI(S.info); else { renderLinks(ev.links); renderFooter(ev.build); } break;
        case 'update': checkUpdateQuiet(); break;
        case 'log': S.admin.logs.push(ev.entry); if (S.admin.logs.length > 600) S.admin.logs.shift(); appendLog(ev.entry); break;
        case 'radiocal': S.admin.cal = ev.cal; renderCalState(); break;
        case 'flash': renderFlashJob(ev.job); break;
        case 'position': if (S.live) { S.live.positions = [ev.position, ...(S.live.positions || [])].slice(0, 50); } break;
    }
}

// ---------------------------------------------------------------- live
function renderChips() {
    const L = S.live || {};
    // status strip under the menu: a coloured dot says it, the text stays short
    const set = (id, cls, text) => { const e = $(id); e.className = 'n8-ss ' + cls; e.textContent = text; e.title = text; };
    set('chipLive', S.wsOk ? 'ok' : 'bad', S.wsOk ? 'Live data' : 'Live data offline');
    const svc = L.services || {};
    if (svc.n8radio && svc.n8radio !== 'active' && !(svc.mmdvmhost === 'active')) set('chipModem', 'bad', 'Radio service stopped');
    else if (L.modem && L.modem.open === true) set('chipModem', 'ok', 'Modem');
    else if (L.modem && L.modem.open === false) set('chipModem', 'bad', 'Modem not found');
    else set('chipModem', 'warn', 'Modem');
    const ln = L.link || {};
    const net = S.info && S.info.network;
    if (!net) set('chipNet', 'idle', 'No network');
    else if (svc.n8radio && svc.n8radio !== 'active' && !(svc.dmrgateway === 'active')) set('chipNet', 'bad', `${net} (radio service stopped)`);
    else if (ln.state === 'connected') set('chipNet', 'ok', net);
    else if (ln.state === 'failed') set('chipNet', 'bad', `${net}${ln.reason === 'auth' ? ': password wrong' : ln.reason ? ': ' + ln.reason : ''}`);
    else set('chipNet', 'warn', `${net} connecting`);
    const mode = svc.mmdvmhost && svc.mmdvmhost !== 'active' ? 'Stopped' : (L.mode || 'Idle');
    set('chipMode', mode === 'Idle' ? 'plain' : ['Lockout', 'Error', 'Stopped'].includes(mode) ? 'bad' : 'info', mode === 'Idle' ? '💤 Idle' : mode === 'Stopped' ? '⏸ Stopped' : `📡 ${mode}`);
    renderLeds();
}
// LEDs of the radio: RX = a radio transmits to the hotspot, TX = the hotspot transmits (network → RF), mode, network, modem
function renderLeds() {
    const L = S.live || {}, svc = L.services || {}, act = Object.values(L.slots || {}).filter(Boolean);
    const led = (id, cls, label) => { const e = $(id); if (!e) return; e.className = 'led ' + cls; if (label != null) { const b = e.querySelector('b'); if (b) b.textContent = label; } };
    led('ledRx', act.some(c => c.source === 'rf') ? 'on m pulse' : '');      // N8-LEDs: RX Magenta · TX Rot · Dienst ok Grün
    led('ledTx', act.some(c => c.source !== 'rf') ? 'on r' : '');
    const mode = svc.mmdvmhost && svc.mmdvmhost !== 'active' ? 'Stopped' : (L.mode || 'Idle');
    led('ledMode', mode === 'DMR' ? 'on g' : mode === 'Lockout' ? 'on a blink' : ['Error', 'Stopped'].includes(mode) ? 'on r' : 'dim', mode === 'Idle' ? 'IDLE' : mode.toUpperCase());
    const ln = L.link || {}, net = S.info && S.info.network;
    led('ledNet', !net ? '' : svc.dmrgateway && svc.dmrgateway !== 'active' ? 'on r' : ln.state === 'connected' ? 'on g' : ln.state === 'failed' ? 'on r' : 'on a blink');
    led('ledModem', svc.mmdvmhost && svc.mmdvmhost !== 'active' ? 'on r' : L.modem && L.modem.open === true ? 'on g' : L.modem && L.modem.open === false ? 'on r' : 'on a blink');
}
function renderInfo() {
    const i = S.info; if (!i) return;
    const L = S.live || {}, ln = L.link || {};
    $('lcdCall').textContent = i.callsign || '–';
    $('lcdFreq').textContent = i.duplex ? `RX ${fmtFreq(i.rx_freq)} · TX ${fmtFreq(i.tx_freq)}` : fmtFreq(i.rx_freq);
    $('lcdCc').textContent = `CC${i.color_code ?? '?'}`;
    $('lcdNet').innerHTML = !i.network ? 'no network'
        : `${esc(i.network)} <span class="lcd-st ${ln.state === 'connected' ? 'ok' : ln.state === 'failed' ? 'bad' : 'warn'}">${ln.state === 'connected' ? 'connected' : ln.state === 'failed' ? 'failed' + (ln.reason ? ' · ' + esc(ln.reason) : '') : 'connecting'}</span>`;
    $('lcdNet').title = i.network_host || '';
    const modem = ((L.modem && L.modem.description) || i.modem || '').split(' ')[0];
    $('lcdBot').innerHTML = [`ID ${esc(i.hotspot_id)}`, i.duplex ? 'Duplex' : 'Simplex', modem ? esc(modem) : '', i.location ? esc(i.location) : '']
        .filter(Boolean).map(x => `<span>${x}</span>`).join('');
    $('rdModel').textContent = `Hotspot · ${i.duplex ? 'DMR Duplex' : 'DMR Simplex'}`;
}
setInterval(() => { const c = $('lcdClock'); if (c) c.textContent = new Date().toLocaleTimeString(N8Kit.locale()); }, 1000);
// S-meter: 9 bars from -121 dBm (S1) in 6 dB steps, the last bars for S9+ (MMDVM reports dBm)
function smeter(rssi) {
    const n = rssi == null ? 0 : Math.max(0, Math.min(12, Math.round((rssi + 127) / 6)));
    return `<span class="smeter" title="${rssi == null ? 'no RSSI' : rssi + ' dBm'}">${Array.from({ length: 12 }, (_, k) => `<i class="${k < n ? 'on' : ''} ${k >= 9 ? 'plus' : ''}"></i>`).join('')}</span>`;
}
function berMeter(ber) {
    if (ber == null) return '<span class="bermeter none"><span class="trk"><i style="width:0"></i></span><em>BER –</em></span>';
    const w = Math.min(100, ber / 5 * 100);   // full bar = 5 %
    return `<span class="bermeter ${berClass(ber)}" title="Bit error rate – below 1 % clean, above 3 % the vocoder struggles"><span class="trk"><i style="width:${w}%"></i></span><em>BER ${Number(ber).toFixed(1)} %</em></span>`;
}
function renderSlots() {
    const i = S.info || {}, L = S.live || { slots: {} };
    $('slots').innerHTML = [1, 2].map(n => {
        const c = L.slots && L.slots[String(n)];
        if (!i.duplex && n === 1) return `<div class="lcd-slot unused"><div class="ts">TS1</div><div class="lcd-idle"><b>Not used</b><span>Simplex hotspot – only TS2</span></div></div>`;
        if (!c) {
            const last = (L.last_heard || []).find(e => e.slot === n);
            return `<div class="lcd-slot idle"><div class="ts">TS${n}</div><div class="lcd-idle"><b>Idle</b>${last ? `<span>Last: <b>${esc(last.callsign || last.src_id)}</b> → ${last.group ? 'TG ' : ''}${esc(last.dst_id)} · ${ago(last.ts + last.duration)}</span>` : '<span>Nothing heard yet</span>'}</div></div>`;
        }
        const rf = c.source === 'rf';
        const tn = c.group ? tgName(c.dst_id) : '';
        return `<div class="lcd-slot on ${rf ? 'rf' : 'net'}">
            <div class="ts">TS${n}<span class="dir">${rf ? '▼ RX' : '▲ TX'}</span></div>
            <div class="lcd-who station-link" data-click="openStation" ${ACT(c.src_id)}>${avatar(c.src_id, c.callsign, c.frid)}
                <div class="lcd-id"><div class="lcd-callsign">${esc(c.callsign || c.src_id)} ${fridBadge(c.frid)}</div>
                <div class="lcd-name">${esc([c.name, c.city].filter(Boolean).join(' · ') || ('ID ' + c.src_id))}</div>
                ${c.talker_alias || c.gps ? `<div class="lcd-extra">${c.talker_alias ? `<span title="Talker alias">💬 ${esc(c.talker_alias)}</span>` : ''}${c.gps ? `<a href="https://www.openstreetmap.org/?mlat=${c.gps.lat}&mlon=${c.gps.lon}#map=13/${c.gps.lat}/${c.gps.lon}" target="_blank" rel="noopener noreferrer" data-stop title="GPS position">📍 ${c.gps.lat.toFixed(4)}, ${c.gps.lon.toFixed(4)}</a>` : ''}</div>` : ''}</div></div>
            <div class="lcd-tg"><b>${c.group ? 'TG ' : '→ '}${esc(c.dst_id)}</b>${tn ? `<span>${esc(tn)}</span>` : ''}${c.is_data ? '<span>📟 Data</span>' : ''}</div>
            <div class="lcd-sig">${rf ? `${smeter(c.rssi_live)}${berMeter(c.ber_live)}` : `<span class="lcd-src">${rf ? '📻 RF' : '🌐 Network'}</span>`}</div>
            <div class="timer" data-start="${c.start}">${fmtClock(Date.now() / 1000 - c.start)}</div>
        </div>`;
    }).join('');
}
setInterval(() => document.querySelectorAll('.timer[data-start]').forEach(t => t.textContent = fmtClock(Date.now() / 1000 - Number(t.dataset.start))), 1000);

function renderLH(newId) {
    const L = S.live; if (!L) return;
    let rows = L.last_heard || [];
    if (S.lhFilter !== 'all') rows = rows.filter(e => e.source === S.lhFilter);
    const total = rows.length;
    rows = rows.slice(0, S.lhAll ? 40 : 12);
    $('lhMore').classList.toggle('hidden', S.lhAll || total <= 12);
    if (!rows.length) { $('lhBody').innerHTML = '<tr><td colspan="7" class="empty">Nothing heard yet.</td></tr>'; return; }
    $('lhBody').innerHTML = rows.map(e => {
        const rf = e.source === 'rf';
        const q = rf ? (e.ber != null ? `${Number(e.ber).toFixed(1)} %` : '–') : (e.loss != null ? `${Number(e.loss).toFixed(0)} % loss` : '–');
        const berCls = rf && e.ber != null ? berClass(e.ber).replace('good', 'ok').replace('mid', 'warn') : '';
        return `<tr class="${e.id === newId ? 'new' : ''}"><td class="mono t">${fmtTime(e.ts)}</td>
            <td><span class="who station-link" data-click="openStation" ${ACT(e.src_id)}>${avatar(e.src_id, e.callsign, e.frid, 'sm')}<span class="src ${rf ? 'rf' : 'net'}" title="${rf ? 'RF' : 'Network'}">${rf ? '📻' : '🌐'}</span><b>${esc(e.callsign || e.src_id)}</b>${fridBadge(e.frid)}<small class="hide-sm">${esc(e.name || '')}</small></span></td>
            <td class="hide-sm">TS${e.slot}</td><td>${target(e)}${e.is_data ? ' <span class="pill">📟</span>' : ''}</td>
            <td class="num">${e.duration.toFixed(1)} s</td><td class="num hide-sm">${berCls ? `<span class="pill ${berCls}">${q}</span>` : `<span class="dim">${q}</span>`}</td>
            <td class="num hide-sm">${e.rssi != null ? e.rssi + ' dBm' : '<span class="dim">–</span>'}</td></tr>`;
    }).join('');
}
$('lhMore').addEventListener('click', () => { S.lhAll = true; renderLH(); });
$('lhFilter').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    S.lhFilter = b.dataset.v; document.querySelectorAll('#lhFilter button').forEach(x => x.classList.toggle('active', x === b)); renderLH();
});
async function loadToday() {
    try {
        const d = await api('GET', '/api/stats?range=today');
        const T = d.totals;
        $('sCalls').textContent = T.calls.toLocaleString(N8Kit.locale());
        $('sAir').textContent = fmtDur(T.duration, true);
        $('sRf').innerHTML = `${T.rf_calls}<small>${fmtDur(T.rf_duration, true)}</small>`;
        $('sNet').innerHTML = `${T.net_calls}<small>${fmtDur(T.net_duration, true)}</small>`;
        $('sBer').textContent = T.rf_ber != null ? T.rf_ber.toFixed(2) + ' %' : '–';
    } catch (e) {}
}

// ---------------------------------------------------------------- vocoder & signal (live view)
// BER of the running RF call second by second, quality of the last calls, RSSI and today's voice frames.
S.sig = { cur: {}, last: null, data: null };
function sigSample(slot, call) {
    const cur = S.sig.cur;
    if (!call) {
        if (cur[slot] && cur[slot].pts.length) S.sig.last = cur[slot];
        delete cur[slot]; renderSigLive(); return;
    }
    let c = cur[slot];
    if (!c || c.start !== call.start) c = cur[slot] = { start: call.start, slot, callsign: call.callsign || String(call.src_id), rf: call.source === 'rf', pts: [] };
    if (call.ber_live != null || call.rssi_live != null) {
        const t = Date.now() / 1000 - call.start, last = c.pts[c.pts.length - 1];
        if (!last || t - last.t > 0.2) c.pts.push({ t, ber: call.ber_live != null ? Number(call.ber_live) : null, rssi: call.rssi_live });
        if (c.pts.length > 600) c.pts.shift();
    }
    renderSigLive();
}
const svgNS = 'http://www.w3.org/2000/svg';
function svgEl(w, h, inner) { return `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" class="sig-svg" role="img">${inner}</svg>`; }
function boxSize(el, h) { return [Math.max(200, Math.round(el.clientWidth || 600)), Math.max(40, Math.round(el.clientHeight || h))]; }
if (window.ResizeObserver) new ResizeObserver(() => { clearTimeout(S.sigRo); S.sigRo = setTimeout(() => { if (S.sig.data) renderSignal(); }, 120); })
    .observe(document.getElementById('radio'));
window.addEventListener('resize', () => { clearTimeout(S.sigRz); S.sigRz = setTimeout(() => { if (S.sig.data) renderSignal(); }, 200); });
function zoneBands(W, H, max) {   // green < 1 %, amber 1–3 %, red above (BER)
    const y = v => H - Math.min(v, max) / max * H;
    return `<rect x="0" y="${y(max)}" width="${W}" height="${y(3) - y(max)}" class="z bad"/><rect x="0" y="${y(3)}" width="${W}" height="${y(1) - y(3)}" class="z mid"/>
        <rect x="0" y="${y(1)}" width="${W}" height="${H - y(1)}" class="z good"/>
        ${[1, 3].map(v => `<line x1="0" x2="${W}" y1="${y(v)}" y2="${y(v)}" class="grid"/><text x="4" y="${y(v) - 3}" class="ax">${v} %</text>`).join('')}`;
}
function renderSigLive() {
    const el = $('chBerLive'); if (!el) return;
    const act = Object.values(S.sig.cur).find(c => c.rf) || Object.values(S.sig.cur)[0];
    const c = act || S.sig.last;
    const [W, H] = boxSize(el, 150), max = 5;
    if (!c || !c.pts.length) {
        el.innerHTML = svgEl(W, H, zoneBands(W, H, max)) + `<div class="sig-empty">${act && !act.rf ? 'Network call – BER is measured on RF only' : 'Waiting for an RF call …'}</div>`;
        $('sigBerNow').textContent = act ? (act.rf ? '…' : '🌐') : '–'; return;
    }
    const pts = c.pts.filter(p => p.ber != null);
    const tMax = Math.max(10, ...pts.map(p => p.t));
    const x = t => t / tMax * W, y = v => H - Math.min(v, max) / max * H;
    const line = pts.map((p, k) => `${k ? 'L' : 'M'}${x(p.t).toFixed(1)},${y(p.ber).toFixed(1)}`).join(' ');
    const area = pts.length ? `${line} L${x(pts[pts.length - 1].t).toFixed(1)},${H} L${x(pts[0].t).toFixed(1)},${H} Z` : '';
    const last = pts[pts.length - 1];
    el.innerHTML = svgEl(W, H, `${zoneBands(W, H, max)}<path d="${area}" class="area"/><path d="${line}" class="line"/>
        ${last ? `<circle cx="${x(last.t)}" cy="${y(last.ber)}" r="4" class="dot ${berClass(last.ber)}"/>` : ''}`)
        + `<div class="sig-cap">${esc(c.callsign)} · TS${c.slot} · ${act ? 'now' : 'last RF call'} · ${Math.round(tMax)} s</div>`;
    $('sigBerNow').innerHTML = last ? `<span class="pill ${berClass(last.ber).replace('good', 'ok').replace('mid', 'warn')}">${last.ber.toFixed(1)} %</span>` : '–';
}
async function loadSignal() {
    try { S.sig.data = await api('GET', '/api/signal'); } catch (e) { return; }
    renderSignal();
}
function renderSignal() {
    const d = S.sig.data; if (!d || !$('chRecent')) return;
    const T = d.today, rec = d.recent || [];
    // last calls: BER (RF, up) and packet loss (network) as bars
    const [W, H] = boxSize($('chRecent'), 150), n = Math.max(rec.length, 1), bw = W / n, max = 5;
    const y = v => H - Math.min(v, max) / max * H;
    const bars = rec.map((r, k) => {
        const rf = r.source === 'rf', v = rf ? r.ber : r.loss;
        if (v == null) return '';
        const cls = rf ? 'rf ' + berClass(v) : 'net';
        const h = Math.max(2, H - y(v));
        return `<rect x="${(k * bw + 1).toFixed(1)}" y="${(H - h).toFixed(1)}" width="${Math.max(1, bw - 2).toFixed(1)}" height="${h.toFixed(1)}" class="b ${cls}">
            <title>${fmtTime(r.ts)} · ${esc(r.callsign || r.src_id)} · ${rf ? 'BER ' + Number(v).toFixed(1) + ' %' : 'loss ' + Number(v).toFixed(0) + ' %'}</title></rect>`;
    }).join('');
    $('chRecent').innerHTML = rec.length ? svgEl(W, H, `${[1, 3].map(v => `<line x1="0" x2="${W}" y1="${y(v)}" y2="${y(v)}" class="grid"/><text x="4" y="${y(v) - 3}" class="ax">${v} %</text>`).join('')}${bars}`)
        : '<div class="sig-empty">No calls yet.</div>';
    // RSSI of the last RF calls (-120 … -40 dBm)
    const rs = rec.filter(r => r.source === 'rf' && r.rssi != null);
    const [RW, RH] = boxSize($('chRssi'), 92), ry = v => RH - (Math.max(-120, Math.min(-40, v)) + 120) / 80 * RH;
    const rl = rs.map((r, k) => `${k ? 'L' : 'M'}${(rs.length > 1 ? 6 + k / (rs.length - 1) * (RW - 12) : RW / 2).toFixed(1)},${ry(r.rssi).toFixed(1)}`).join(' ');
    $('chRssi').innerHTML = rs.length ? svgEl(RW, RH, `${[-100, -80, -60].map(v => `<line x1="0" x2="${RW}" y1="${ry(v)}" y2="${ry(v)}" class="grid"/><text x="4" y="${ry(v) - 3}" class="ax">${v}</text>`).join('')}
        <path d="${rl}" class="line rssi"/>${rs.map((r, k) => `<circle cx="${(rs.length > 1 ? 6 + k / (rs.length - 1) * (RW - 12) : RW / 2).toFixed(1)}" cy="${ry(r.rssi).toFixed(1)}" r="3" class="dot rssi"><title>${fmtTime(r.ts)} · ${r.rssi} dBm</title></circle>`).join('')}`)
        : '<div class="sig-empty">No RF call today.</div>';
    $('sigRssi').textContent = T.rssi_avg != null ? `Ø ${T.rssi_avg} dBm` : '–';
    // voice quality today: share of clean / audible / bad RF calls, frames
    const q = [T.ber_good, T.ber_mid, T.ber_bad], qs = q.reduce((a, b) => a + b, 0);
    $('qBar').innerHTML = qs ? [['good', 'clean < 1 %'], ['mid', 'audible 1–3 %'], ['bad', 'bad > 3 %']].map(([c, l], k) => q[k]
        ? `<i class="${c}" style="flex:${q[k]}" title="${l}: ${q[k]}"><span>${q[k]}</span></i>` : '').join('') : '<i class="none" style="flex:1"><span>no RF call today</span></i>';
    const de = v => Number(v || 0).toLocaleString(N8Kit.locale());
    $('sigKv').innerHTML = `<div><small>Ø BER (RF)</small><b>${T.ber_avg != null ? T.ber_avg.toFixed(2) + ' %' : '–'}</b></div>
        <div><small>max. BER</small><b>${T.ber_max != null ? T.ber_max.toFixed(1) + ' %' : '–'}</b></div>
        <div><small>Ø loss (network)</small><b>${T.loss_avg != null ? T.loss_avg.toFixed(1) + ' %' : '–'}</b></div>
        <div><small>Voice frames (AMBE+2)</small><b>${de(T.frames_rf + T.frames_net)}</b></div>
        <div><small>via RF / network</small><b>${de(T.frames_rf)} / ${de(T.frames_net)}</b></div>
        <div><small>lost on the network</small><b>≈ ${de(T.frames_lost)}</b></div>`;
    $('sigNote').textContent = `today · ${T.rf_calls} RF / ${T.net_calls} network`;
    renderSigLive();
}

// ---------------------------------------------------------------- statistics (same charts as the N8schicht dashboard)
const COLORS = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'];   // validated for the dark surface
const OTHER = '#6b7385';
const SRC_COLORS = { rf: '#d95926', net: '#3987e5' };
function tgColor(tg) { const st = S.stats.slots; return tg != null && st[tg] != null ? COLORS[st[tg]] : OTHER; }
function assignColors(series) {
    const keep = {}, used = new Set(), old = S.stats.slots;
    series.forEach(s => { if (s.tg != null && old[s.tg] != null && !used.has(old[s.tg])) { keep[s.tg] = old[s.tg]; used.add(keep[s.tg]); } });
    series.forEach(s => { if (s.tg == null || keep[s.tg] != null) return; const f = COLORS.findIndex((_, i) => !used.has(i)); keep[s.tg] = f; used.add(f); });
    S.stats.slots = keep;
}
async function loadStats() {
    try { S.stats.data = await api('GET', `/api/stats?range=${S.stats.range}`); renderStats(); } catch (e) { console.warn(e); }
}
function bindSeg(id, fn) {
    $(id).addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; document.querySelectorAll(`#${id} button`).forEach(x => x.classList.toggle('active', x === b)); fn(b.dataset.v); });
}
bindSeg('stRange', v => { S.stats.range = v; loadStats(); });
bindSeg('stMetric', v => { S.stats.metric = v; renderStats(); });
bindSeg('stBy', v => { S.stats.by = v; renderStats(); });
function sFmt(v) { return S.stats.metric === 'calls' ? Math.round(v).toLocaleString(N8Kit.locale()) : fmtDur(v, true); }
function renderStats() {
    const d = S.stats.data; if (!d) return;
    assignColors(d.series || []);
    const T = d.totals;
    $('kCalls').textContent = T.calls.toLocaleString(N8Kit.locale());
    $('kAir').textContent = fmtDur(T.duration, true);
    $('kRf').textContent = T.duration ? Math.round(T.rf_duration / T.duration * 100) + ' %' : '–';
    $('kSt').textContent = T.stations;
    renderBars(d); renderTime(d); renderStatTables(d);
}
function empty(el) { el.innerHTML = '<div class="empty">No calls in this period yet.</div>'; }
function renderBars(d) {
    const el = $('stBars'), m = S.stats.metric;
    const rows = [...(d.talkgroups || [])].sort((a, b) => b[m] - a[m] || b.duration - a.duration).slice(0, 10);
    $('stTopNote').textContent = m === 'calls' ? 'by calls' : 'by airtime';
    if (!rows.length) return empty(el);
    const W = Math.max(280, el.clientWidth || 420), rowH = 30, barH = 14, labelW = Math.min(150, Math.max(92, W * 0.32)), valW = 64;
    const max = Math.max(...rows.map(r => r[m])) || 1, plotW = W - labelW - valW;
    let svg = `<svg viewBox="0 0 ${W} ${rows.length * rowH}" role="img" aria-label="Top talkgroups">`;
    rows.forEach((r, i) => {
        const y = i * rowH + (rowH - barH) / 2, w = Math.max(3, (r[m] / max) * plotW), rr = Math.min(4, w / 2);
        const room = Math.floor((labelW - 16 - String(r.tg).length * 8.4) / 7.2);
        const name = r.name && room >= 3 ? esc(r.name.length > room ? r.name.slice(0, room - 1) + '…' : r.name) : '';
        svg += `<g class="hit" data-i="${i}"><rect x="0" y="${i * rowH}" width="${W}" height="${rowH}" fill="transparent"/>
            <text x="0" y="${i * rowH + rowH / 2 + 1}" dominant-baseline="middle" font-size="12.5" font-weight="700" fill="#f5f7fb">${r.tg}${name ? `<tspan font-weight="500" fill="rgba(235,240,250,0.62)" dx="6">${name}</tspan>` : ''}</text>
            <path d="M${labelW},${y} h${w - rr} a${rr},${rr} 0 0 1 ${rr},${rr} v${barH - 2 * rr} a${rr},${rr} 0 0 1 -${rr},${rr} h-${w - rr} z" fill="${tgColor(r.tg)}"/>
            <text x="${labelW + w + 8}" y="${i * rowH + rowH / 2 + 1}" dominant-baseline="middle" font-size="12" fill="rgba(235,240,250,0.8)">${sFmt(r[m])}</text></g>`;
    });
    el.innerHTML = svg + '</svg>';
    el.querySelectorAll('.hit').forEach(g => {
        const r = rows[+g.dataset.i];
        g.addEventListener('mousemove', ev => tip(ev, `<b>TG ${r.tg}${r.name ? ' · ' + esc(r.name) : ''}</b>` + tipRow(null, 'Airtime', fmtDur(r.duration)) +
            tipRow(null, 'Calls', r.calls) + tipRow(null, 'Stations', r.users) + tipRow(null, 'Share', Math.round(r.share * 100) + ' %')));
        g.addEventListener('mouseleave', hideTip);
    });
}
function bucketLabel(d, i, long) {
    const t = new Date(d.buckets[i] * 1000);
    if (d.bucket === 'hour') { const h = String(t.getHours()).padStart(2, '0'); return long ? `${t.toLocaleDateString(N8Kit.locale(), { weekday: 'short', day: '2-digit', month: '2-digit' })} ${h}:00–${String((t.getHours() + 1) % 24).padStart(2, '0')}:00` : h; }
    return long ? t.toLocaleDateString(N8Kit.locale(), { weekday: 'long', day: '2-digit', month: '2-digit' }) : t.toLocaleDateString(N8Kit.locale(), { day: '2-digit', month: '2-digit' }).replace(/\.$/, '');
}
function niceMax(v) {
    if (S.stats.metric === 'duration') { for (const s of [60, 120, 300, 600, 900, 1200, 1800, 3600, 7200, 10800, 18000, 36000, 72000]) if (s * 4 >= v) return s * 4; return Math.ceil(v / 4 / 3600) * 3600 * 4; }
    const p = Math.pow(10, Math.floor(Math.log10(Math.max(1, v / 4))));
    for (const k of [1, 2, 2.5, 5, 10]) if (k * p * 4 >= v) return Math.max(4, k * p * 4);
    return v;
}
function renderTime(d) {
    const el = $('stTime'), lg = $('stLegend'), m = S.stats.metric, n = d.buckets.length;
    const bySrc = S.stats.by === 'src';
    const series = bySrc ? d.sources : d.series;
    const color = s => bySrc ? SRC_COLORS[s.tg] : tgColor(s.tg);
    const label = s => bySrc ? s.name : (s.tg == null ? s.name : `TG ${s.tg}${s.name ? ' ' + s.name : ''}`);
    if (!series.length || !d.totals.calls) { lg.innerHTML = ''; return empty(el); }
    lg.innerHTML = series.map(s => `<span><i style="background:${color(s)}"></i>${esc(label(s))}</span>`).join('');
    const totals = Array.from({ length: n }, (_, i) => series.reduce((a, s) => a + (s[m][i] || 0), 0));
    const yMax = niceMax(Math.max(...totals) || 1);
    const W = Math.max(300, el.clientWidth || 600), H = 210, L = 44, R = 6, T = 6, B = 22, pw = W - L - R, ph = H - T - B;
    const cw = pw / n, bw = Math.max(3, Math.min(26, cw * 0.68)), y = v => T + ph - (v / yMax) * ph;
    let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Activity">`;
    for (let k = 0; k <= 4; k++) { const v = yMax * k / 4, yy = y(v);
        svg += `<line x1="${L}" x2="${W - R}" y1="${yy}" y2="${yy}" stroke="rgba(255,255,255,${k ? 0.07 : 0.18})"/><text x="${L - 6}" y="${yy}" text-anchor="end" dominant-baseline="middle" font-size="10.5" fill="rgba(235,240,250,0.55)">${k ? sFmt(v) : '0'}</text>`; }
    const every = n <= 8 ? 1 : n <= 24 ? 3 : 5;
    for (let i = 0; i < n; i++) {
        const cx = L + cw * i + cw / 2;
        if (i % every === 0 || (n > 24 && i === n - 1)) svg += `<text x="${cx}" y="${H - 6}" text-anchor="middle" font-size="10.5" fill="rgba(235,240,250,0.55)">${bucketLabel(d, i)}</text>`;
        let acc = 0;
        const segs = series.map(s => ({ s, v: s[m][i] || 0 })).filter(x => x.v > 0);
        segs.forEach((x, j) => {
            const y1 = y(acc); acc += x.v; const top = j === segs.length - 1;
            let h = y1 - y(acc) - (top ? 0 : 2); if (h < 1) h = 1;
            const xx = cx - bw / 2, r = top ? Math.min(4, bw / 2, h) : 0;
            svg += `<path class="col c${i}" d="M${xx},${y1} v-${h - r} a${r},${r} 0 0 1 ${r},-${r} h${bw - 2 * r} a${r},${r} 0 0 1 ${r},${r} v${h - r} z" fill="${color(x.s)}"/>`;
        });
        svg += `<rect class="hc" data-i="${i}" x="${L + cw * i}" y="${T}" width="${cw}" height="${ph}" fill="transparent"/>`;
    }
    el.innerHTML = svg + '</svg>';
    const cols = el.querySelectorAll('.col');
    el.querySelectorAll('.hc').forEach(h => {
        const i = +h.dataset.i;
        h.addEventListener('mousemove', ev => {
            cols.forEach(c => c.style.opacity = c.classList.contains('c' + i) ? '1' : '0.35');
            let html = `<b>${bucketLabel(d, i, true)}</b>`;
            series.forEach(s => { if (s[m][i]) html += tipRow(color(s), label(s), sFmt(s[m][i])); });
            html += totals[i] ? tipRow(null, 'Total', sFmt(totals[i])) : '<div class="r"><span>no calls</span></div>';
            tip(ev, html);
        });
        h.addEventListener('mouseleave', () => { cols.forEach(c => c.style.opacity = ''); hideTip(); });
    });
}
function renderStatTables(d) {
    const rows = d.talkgroups.slice(0, 12), maxS = Math.max(...d.talkgroups.map(r => r.share), 0) || 1;
    $('stTgTable').innerHTML = rows.length ? rows.map(r => `<tr><td><b>${r.tg}</b> <span class="dim">${esc(r.name)}</span></td><td class="num">${r.calls}</td><td class="num">${fmtDur(r.duration, true)}</td>
        <td class="hide-sm"><span class="share"><span class="bar"><div style="width:${r.share / maxS * 100}%;background:${tgColor(r.tg)}"></div></span>${Math.round(r.share * 100)} %</span></td></tr>`).join('')
        : '<tr><td colspan="4" class="empty">–</td></tr>';
    $('stStTable').innerHTML = d.stations.length ? d.stations.map(s => `<tr><td><span class="who station-link" data-click="openStation" ${ACT(s.id)}>${avatar(s.id, s.callsign, s.frid, 'sm')}<span><b>${esc(s.callsign || s.id)}</b> ${fridBadge(s.frid)}<small>${esc(s.name || s.id)}</small></span></span></td>
        <td class="num">${s.calls}</td><td class="num">${fmtDur(s.duration, true)}</td><td class="hide-sm">${fmtDate(s.last)}</td></tr>`).join('')
        : '<tr><td colspan="4" class="empty">–</td></tr>';
}
function tipRow(c, l, v) { return `<div class="r"><span>${c ? `<i style="background:${c}"></i>` : ''}${esc(String(l))}</span><span>${v}</span></div>`; }
function tip(ev, html) {
    const t = $('tip'); t.innerHTML = html; t.style.display = 'block';
    let x = ev.clientX + 14, y = ev.clientY + 14;
    if (x + t.offsetWidth > innerWidth - 8) x = ev.clientX - t.offsetWidth - 14;
    if (y + t.offsetHeight > innerHeight - 8) y = ev.clientY - t.offsetHeight - 14;
    t.style.left = Math.max(8, x) + 'px'; t.style.top = Math.max(8, y) + 'px';
}
function hideTip() { $('tip').style.display = 'none'; }
let rsT = null; addEventListener('resize', () => { clearTimeout(rsT); rsT = setTimeout(() => { if (S.tab === 'stats') renderStats(); }, 150); });

// ---------------------------------------------------------------- talkgroup directory
const TGV = { data: null, filter: 'all', limit: 150 };
async function loadTalkgroups() {
    try { TGV.data = await api('GET', '/api/talkgroups'); } catch (e) { toast(e.message, true); return; }
    S.info.tg_names = TGV.data.names;
    renderTalkgroups();
}
function renderTalkgroups() {
    const d = TGV.data; if (!d) return;
    const q = $('tgSearch').value.trim().toLowerCase();
    const own = new Set(d.own);
    const all = new Set([...Object.keys(d.names), ...Object.keys(d.activity)]);
    let rows = [...all].map(tg => ({ tg, name: d.names[tg] || '', a: d.activity[tg], own: own.has(tg) }));
    if (TGV.filter === 'heard') rows = rows.filter(r => r.a);
    if (TGV.filter === 'own') rows = rows.filter(r => r.own);
    if (q) rows = rows.filter(r => r.tg.startsWith(q) || r.name.toLowerCase().includes(q));
    rows.sort((x, y) => TGV.filter === 'heard' ? (y.a.duration - x.a.duration) : (Number(x.tg) - Number(y.tg)));
    $('tgCount').textContent = rows.length.toLocaleString(N8Kit.locale());
    const shown = rows.slice(0, TGV.limit);
    $('tgBody').innerHTML = shown.length ? shown.map(r => `<tr><td><b class="mono">${esc(r.tg)}</b></td>
        <td style="white-space:normal">${esc(r.name) || '<span class="dim">–</span>'} ${r.own ? '<span class="pill" style="font-size:10.5px;padding:1px 7px">own</span>' : ''}</td>
        <td class="num">${r.a ? r.a.calls : '<span class="dim">–</span>'}</td><td class="num hide-sm">${r.a ? fmtDur(r.a.duration, true) : ''}</td>
        <td class="hide-sm">${r.a ? ago(r.a.last) : ''}</td></tr>`).join('') : '<tr><td colspan="5" class="empty">No talkgroup found.</td></tr>';
    $('tgMore').classList.toggle('hidden', rows.length <= TGV.limit);
    $('tgMore').textContent = `Show all ${rows.length.toLocaleString(N8Kit.locale())}`;
    $('tgSource').innerHTML = d.list.enabled ? `List of the N8schicht: ${d.list.count.toLocaleString(N8Kit.locale())} names${d.list.updated ? ', updated ' + fmtDate(d.list.updated) : ''} · <a href="https://github.com/dhartmann1979/n8schicht/blob/main/talkgroup_ids.json" target="_blank" rel="noopener">talkgroup_ids.json</a>` : 'Talkgroup list switched off (Admin → Settings → Dashboard)';
}
let tgT = null;
$('tgSearch').addEventListener('input', () => { clearTimeout(tgT); tgT = setTimeout(() => { TGV.limit = 150; renderTalkgroups(); }, 120); });
$('tgMore').addEventListener('click', () => { TGV.limit = 100000; renderTalkgroups(); });
bindSeg('tgFilter', v => { TGV.filter = v; TGV.limit = 150; renderTalkgroups(); });

// ---------------------------------------------------------------- admin
// Admin menu: the same tree in every N8 system (N8 Kit) – Betrieb · Benutzer & Zugang · Darstellung · System
const ADMIN_PANES = ['settings', 'cps', 'cal', 'firmware', 'users', 'appearance', 'links', 'system', 'logs', 'files', 'audit', 'sys', 'legal', 'tls', 'wifi', 'emergency'];
const ADMIN_OLD = { updates: 'sys-update' };
function adminGroups() {
    const G = N8Kit.nav.GROUPS;
    return [
        { id: 'betrieb', label: G.betrieb, items: [{ id: 'settings', label: '⚙️ Settings',
            children: ((S.admin.settings || {}).sections || []).map(sec => ({ id: 'settings:' + sec.id, label: sec.title })) }, { id: 'cps', label: '📟 CPS & operating mode' }, { id: 'cal', label: '🎛️ Calibration' }, { id: 'firmware', label: '📟 Modem firmware' },
            { id: 'logs', label: '📜 Logs' }, { id: 'files', label: '🧾 Config files' }] },
        { id: 'zugang', label: G.zugang, items: [{ id: 'users', label: '👥 Benutzer' }, { id: 'sessions', label: '🔑 Sitzungen' }, { id: 'emergency', label: '🆘 Notzugang' }, { id: 'audit', label: '📜 Protokoll' }] },
        { id: 'darstellung', label: G.darstellung, items: [{ id: 'appearance', label: '🎨 Appearance' }, { id: 'links', label: '🔗 Links' },
            { id: 'legal', label: '⚖️ Impressum & Datenschutz', ...(S.legalWarn ? { badge: '!', badgeClass: 'warn' } : {}) }] },
        { id: 'netz', label: G.netz, items: [{ id: 'wifi', label: '📶 WLAN' }, { id: 'ports', label: '🔌 Ports' }, { id: 'tls', label: '🔒 HTTPS' }] },
        { id: 'system', label: G.system, items: [{ id: 'system', label: '🖥️ Hardware & data' }, ...N8Kit.nav.SYS_ITEMS.map(([id, label]) => ({ id, label, ...(id === 'sys-crashes' && S.crashNew ? { badge: String(S.crashNew), badgeClass: 'bad' } : {}) }))] },
    ];
}
function showAdmin(a) {
    a = ADMIN_OLD[a] || a;
    const [base, sub] = a.split(':');
    if (!adminGroups().some(g => g.items.some(i => i.id === base))) a = 'settings';
    S.admin.tab = a;
    const nav = () => N8Kit.nav.tree($('adminNav'), adminGroups(), { active: a, key: 'n8hs-admin', onSelect: showAdmin });
    nav();
    const KIT = { users: 'access', sessions: 'access', audit: 'access', ports: 'net' };   // N8 Kit 1.4
    const pane = base.startsWith('sys-') || KIT[base] ? 'sys' : base;
    ADMIN_PANES.forEach(x => $('admin-' + x).classList.toggle('hidden', x !== pane));
    if (KIT[base] === 'access') {          // 👥 Benutzer & Zugang – wie HBlink4-FreeRadioID, gleich in allen N8-Systemen
        const el = $('admin-sys'); el.className = '';
        N8Kit.access.view(el, base, { req: api, me: S.me || {}, fields: ['display_name'], toast: (m, bad) => toast(m, bad),
            roles: [{ id: 'admin', label: 'Admin', assign: 'all' }, { id: 'viewer', label: 'Betrachter', assign: 'all' }],
            locked: (u, me) => u.username === me.username ? 'du' : '',
            intro: 'Wer sich anmelden darf. Admins ändern Einstellungen, kalibrieren und verwalten Benutzer; Betrachter sehen Live-Daten und Statistik.' });
    } else if (KIT[base] === 'net') {      // 🌐 Netz, Ports & Domains – wie N8 Crosslink
        const el = $('admin-sys'); el.className = '';
        N8Kit.net.view(el, base, { req: api, toast: (m, bad) => toast(m, bad) });
    } else if (pane === 'sys') loadSysView(base.slice(4));
    else Promise.resolve(({ settings: loadSettings, cps: loadCps, cal: loadCal, firmware: loadFirmware, users: loadUsers, appearance: loadAppearance, links: loadLinksAdmin,
       system: loadSystem, logs: loadLogs, files: loadFiles, audit: loadAudit, legal: loadLegalAdmin, tls: loadTls, wifi: loadWifi, emergency: loadEmergencyAdmin })[base]()).then(() => {
        if (base !== 'settings') return;
        nav();                                   // the sections of the settings are the children in the menu
        const box = document.querySelector('#admin-settings .tiles');
        document.querySelectorAll('#admin-settings form[data-sec]').forEach(f => { f.hidden = !!sub && f.dataset.sec !== sub; });
        if (box) box.classList.toggle('one', !!sub);
    }).catch(() => {});
    if (S.tab === 'admin') history.replaceState(null, '', '#admin/' + a);
}
function setRestart(on) { $('restartBanner').classList.toggle('hidden', !on); }
async function applyRestart(btn) {
    btn.disabled = true; btn.textContent = T('Applying …');
    try { await api('POST', '/api/admin/apply', {}); setRestart(false); toast('Radio service applied the settings'); }
    catch (e) { toast(e.message, true); }
    btn.disabled = false; btn.textContent = T('Apply now');
}

// settings
async function loadSettings() {
    const d = await api('GET', '/api/admin/settings');
    S.admin.settings = d; setRestart(d.restart_needed);
    $('admin-settings').innerHTML = `<div class="tiles">${d.sections.map(sec => `
        <form class="tile" data-sec="${sec.id}" data-submit="saveSection" ${ACT("@this")}>
            <h3>${esc(sec.title)}</h3><div class="subt">${esc(sec.subtitle)}</div>
            ${sec.fields.map(fieldHtml).join('')}
            <div class="actions"><button class="btn primary">Save</button></div>
        </form>`).join('')}</div>`;
    const portIn = document.querySelector('[name="modem.port"]');
    if (portIn) {
        const w = document.createElement('div'); w.className = 'pw-wrap';
        portIn.replaceWith(w); w.appendChild(portIn);
        w.insertAdjacentHTML('beforeend', '<button type="button" class="btn small" title="Find the modem" data-click="openSerialScan">🔍 Find</button>');
    }
    const preset = document.querySelector('[name="modem.preset"]');
    if (preset) preset.addEventListener('change', () => {
        const p = d.modem_presets[preset.value]; if (!p || !p.port) return;
        document.querySelector('[name="modem.port"]').value = p.port;
        document.querySelector('[name="modem.speed"]').value = String(p.speed);
        document.querySelector('[name="modem.duplex"]').checked = p.duplex;
    });
    const mp = document.querySelector('[name="network.preset"]');
    if (mp) mp.addEventListener('change', () => {
        const p = d.master_presets[mp.value]; if (!p || !p.host) return;
        document.querySelector('[name="network.host"]').value = p.host;
        document.querySelector('[name="network.port"]').value = p.port;
        document.querySelector('[name="network.name"]').value = p.label.replace('DMR Die ', '');
    });
}
function fieldHtml(f) {
    const tag = f.restart ? '' : '';
    const lbl = `<label for="f_${f.key}">${esc(f.label)}${tag}</label>`;
    const help = f.help ? `<div class="help">${esc(f.help)}</div>` : '';
    let input;
    if (f.kind === 'bool') input = `<label class="switch"><input type="checkbox" id="f_${f.key}" name="${f.key}" ${f.value ? 'checked' : ''}><span></span></label>`;
    else if (f.kind === 'choice') input = `<select id="f_${f.key}" name="${f.key}">${f.choices.map(c => `<option value="${esc(c[0])}" ${String(c[0]) === String(f.value) ? 'selected' : ''}>${esc(c[1])}</option>`).join('')}</select>`;
    else if (f.kind === 'longtext') return `<div class="row wide">${lbl}<textarea id="f_${f.key}" name="${f.key}" spellcheck="false">${esc(f.value)}</textarea>${help}</div>`;
    else if (f.kind === 'password') input = `<div class="pw-wrap"><input type="password" id="f_${f.key}" name="${f.key}" value="${esc(f.value)}" autocomplete="new-password"><button type="button" class="btn small" data-click="pwToggle" ${ACT("@this", true)}>👁</button></div>`;
    else if (f.kind === 'freq') input = `<input type="text" inputmode="decimal" id="f_${f.key}" name="${f.key}" value="${(f.value / 1e6).toFixed(4)}">`;
    else if (f.kind === 'time') input = `<input type="time" id="f_${f.key}" name="${f.key}" value="${esc(f.value)}">`;
    else if (f.kind === 'int' || f.kind === 'float') input = `<input type="number" id="f_${f.key}" name="${f.key}" value="${esc(f.value)}" ${f.kind === 'float' ? 'step="any"' : ''} ${f.min != null ? `min="${f.min}"` : ''} ${f.max != null ? `max="${f.max}"` : ''}>`;
    else input = `<input type="text" id="f_${f.key}" name="${f.key}" value="${esc(f.value)}">`;
    return `<div class="row">${lbl}${input}${help}</div>`;
}
async function saveSection(form) {
    const changes = {};
    form.querySelectorAll('[name]').forEach(i => { changes[i.name] = i.type === 'checkbox' ? i.checked : i.value; });
    try {
        const r = await api('POST', '/api/admin/settings', { changes });
        toast(r.changed.length ? `Saved (${r.changed.length})` : 'No changes');
        setRestart(r.restart_needed);
        const info = await api('GET', '/api/info'); S.info = { ...S.info, ...info }; renderHeader(); renderInfo(); renderSlots();
    } catch (e) { toast(e.message, true); }
}

// find the modem (serial port scan)
const PORT_INFO = [
    ['/dev/ttyAMA0', 'Hat on the GPIO header (MMDVM_HS_Hat, Dual Hat, …). Needs the UART switched on and Bluetooth off – the installer does that.'],
    ['/dev/serial0', 'Alias of the GPIO UART; points to ttyAMA0 (or ttyS0 while Bluetooth is on).'],
    ['/dev/ttyS0', 'Mini UART of the Pi. A hat only lands here while Bluetooth is on – unreliable, re-run the installer.'],
    ['/dev/ttyACM0', 'USB with native USB serial: ZUMspot, MMDVM_HS via USB, STM32 repeater boards.'],
    ['/dev/ttyUSB0', 'Board behind a USB-serial adapter (CH340, CP210x, FTDI).'],
];
async function openSerialScan(stopMmdvm) {
    modal(`<h2>🔍 Where is the modem?</h2>
        <p class="dim" style="margin:4px 0 10px">The scan lists all serial ports and asks each free one for its MMDVM firmware. The port the radio service already uses is not touched; its modem info comes from the radio service.</p>
        <div class="tbl-wrap"><table class="tbl" style="font-size:12.5px"><tbody>${PORT_INFO.map(([p, t]) => `<tr><td class="mono" style="vertical-align:top"><b>${p}</b></td><td style="white-space:normal">${t}</td></tr>`).join('')}</tbody></table></div>
        <div id="scanOut" style="margin-top:14px"><div class="empty">⏳ ${stopMmdvm ? 'Releasing the modem, scanning, taking it back …' : 'Scanning …'} (up to 15 seconds)</div></div>
        <div class="actions"><button class="btn" data-click="openSerialScan">↻ Scan again</button><button class="btn primary" data-click="closeModal">Close</button></div>`);
    $('ov').querySelector('.modal').classList.add('wide', 'scan');
    let d;
    try { d = await api('POST', '/api/admin/serial/scan', { stop_mmdvmhost: !!stopMmdvm }); } catch (e) { $('scanOut').innerHTML = `<div class="empty">${esc(e.message)}</div>`; return; }
    const st = p => ({ modem: `<span class="pill ok">✓ MMDVM modem</span>`, busy: `<span class="pill ${p.modem ? 'ok' : 'warn'}">in use by ${esc(p.users.map(u => u.name).join(', '))}</span>`,
        silent: '<span class="pill">no answer</span>', alias: `<span class="pill">→ ${esc(p.alias_of)}</span>`, 'no-permission': '<span class="pill bad">no permission</span>',
        error: `<span class="pill bad">error</span>` }[p.status] || `<span class="pill">${esc(p.status)}</span>`);
    const kind = p => ({ gpio: 'GPIO UART', 'gpio-mini': 'GPIO mini UART', usb: 'USB', other: 'serial' }[p.kind] || p.kind);
    const usb = p => p.usb && (p.usb.product || p.usb.idVendor) ? `<br><span class="dim">${esc([p.usb.manufacturer, p.usb.product].filter(Boolean).join(' ') || '')} ${p.usb.idVendor ? `(${esc(p.usb.idVendor)}:${esc(p.usb.idProduct || '')}${p.usb.driver ? ', ' + esc(p.usb.driver) : ''})` : ''}</span>` : '';
    const found = d.ports.filter(p => p.modem);
    const busy = d.ports.some(p => p.status === 'busy' && p.users.some(u => /mmdvm/i.test(u.name)));
    const perm = d.permissions || { ok: true, problems: [] };
    const permHtml = perm.ok ? '' : `<div class="banner warn" style="margin:0 0 10px;flex-direction:column;align-items:flex-start;gap:6px">
            <span>🔐 <b>Permissions are not complete</b> – the scan may not be able to open every port:</span>
            <ul style="margin:0 0 0 18px;padding:0;font-size:13px">${perm.problems.map(i => `<li><b>${esc(i.label)}</b>${i.detail ? ' – ' + esc(i.detail) : ''}</li>`).join('')}</ul>
            <span style="font-size:13px">Repair once on the console: <code class="mono">${esc(perm.fix)}</code></span></div>`;
    const busyHtml = busy ? `<div class="banner info" style="margin:0 0 10px"><span>⏸ The radio service has a port open, so it is not asked directly.${found.some(p => p.modem && p.modem.via) ? '' : ' The radio service itself has no modem connection.'}
            For a full scan the radio service can release the modem for a few seconds.</span>
            <button class="btn primary" data-click="openSerialScan" ${ACT(true)}>Release the modem &amp; scan</button></div>` : '';
    $('scanOut').innerHTML = permHtml + busyHtml + (d.stopped ? '<div class="dim" style="margin:0 0 8px;font-size:12.5px">The radio service released the modem for the scan and has it again.</div>' : '') + (found.length ? `<div class="banner" style="margin:0 0 10px;background:linear-gradient(135deg,rgba(48,209,88,.2),rgba(48,209,88,.05));border:1px solid rgba(48,209,88,.4)">
            <span>✓ Modem found on <b class="mono">${esc(found[0].port)}</b>: ${n8Badge(found[0].modem)}${esc(found[0].modem.description)}</span></div>` :
            `<div class="banner warn" style="margin:0 0 10px"><span>No modem answered. Is the board plugged in? On a GPIO hat: reboot once after the installation.</span></div>`) +
        `<div class="tbl-wrap"><table class="tbl scan-tbl"><thead><tr><th>Port</th><th>Type</th><th>Status</th><th class="hide-sm">Firmware</th><th></th></tr></thead><tbody>${d.ports.map(p => `
        <tr><td class="mono"><b>${esc(p.port)}</b>${p.port === d.configured ? ' <span class="pill tg" style="font-size:10.5px;padding:1px 7px">set</span>' : ''}</td>
        <td style="white-space:normal">${kind(p)}${usb(p)}</td><td>${st(p)}</td>
        <td class="hide-sm" style="white-space:normal;font-size:12px">${p.modem ? n8Badge(p.modem) + esc(p.modem.description) + (p.speed ? ` <span class="dim">@ ${p.speed}</span>` : '') + n8Diag(p.modem.n8) : ''}</td>
        <td class="num"><div class="scan-act">${p.status === 'alias' ? '' : `<button class="btn small" data-click="usePort" ${ACT({ port: p.port, speed: p.speed, kind: p.kind, desc: p.modem ? p.modem.description : "" })}>Use</button>`}${p.reset === 'gpio' ? `<button class="btn small" title="RESET on GPIO ${esc(d.reset_pin)}" data-click="scanReset" ${ACT(p.port, "@this")}>⟲ Reset</button>` : ''}</div></td></tr>`).join('')}
        </tbody></table></div><div id="scanReset"></div>`;
}
// N8-DMR-Modem (own firmware) in the modem scan: version badge, diagnostics, reset over the GPIO pin
function n8Badge(m) { return m && m.n8_version ? `<span class="pill ok n8-badge">📟 N8-DMR-Modem ${esc(m.n8_version)}</span> ` : ''; }
function n8Diag(n8) {
    if (!n8) return '';
    return `<div class="dim" style="margin-top:3px">${esc(T('running for'))} ${esc(fmtDur(n8.uptime))} · ${esc(T('last reset'))}: <span>${esc(T(n8.reset_cause))}</span>${n8.watchdog ? ' · <span>watchdog on</span>' : ''}</div>`;
}
async function scanReset(port, btn) {
    if (btn) btn.disabled = true;
    const out = $('scanReset');
    if (out) out.innerHTML = `<div class="empty">⏳ ${esc(T('Resetting the modem and asking it again …'))}</div>`;
    try {
        const r = await api('POST', '/api/admin/serial/reset', { port });
        const m = r.modem;
        if (out) out.innerHTML = m ? `<div class="banner" style="margin:10px 0 0;background:linear-gradient(135deg,rgba(48,209,88,.2),rgba(48,209,88,.05));border:1px solid rgba(48,209,88,.4);flex-direction:column;align-items:flex-start;gap:4px">
                <span>⟲ <span>Reset on</span> <b class="mono">${esc(port)}</b> – <span>the modem answers again</span>: ${n8Badge(m)}${esc(m.description || '')}</span>${n8Diag(m.n8)}</div>`
            : `<div class="banner warn" style="margin:10px 0 0"><span>⟲ <span>Reset sent – the modem does not answer yet. Wait a few seconds and scan again.</span></span></div>`;
    } catch (e) {
        if (out) out.innerHTML = `<div class="banner warn" style="margin:10px 0 0"><span>${esc(e.message)}</span></div>`;
    } finally { if (btn) btn.disabled = false; }
}
function usePort(p) {
    const set = (n, v) => { const e = document.querySelector(`[name="${n}"]`); if (e) { if (e.type === 'checkbox') e.checked = v; else e.value = v; } };
    set('modem.port', p.port);
    if (p.speed) set('modem.speed', String(p.speed));
    const dual = /dual|duplex|repeater/i.test(p.desc || '');
    set('modem.preset', p.kind === 'usb' ? (dual ? 'rpt_usb' : 'hs_usb') : (dual ? 'hs_dual' : 'hs_hat'));
    set('modem.duplex', dual);
    closeModal(); toast(`${p.port} set – press Save in “Modem”`);
}

// calibration – inside the radio service n8radio: live BER, offsets while measuring, automatic search
const T = s => (window.N8Kit && N8Kit.i18n ? N8Kit.i18n.t(s) : s);
const sgn = v => (v > 0 ? '+' : v < 0 ? '−' : '±') + Math.abs(v) + ' Hz';
const CAL = { hist: [], drag: false, mode: 'rx', timer: 0, lastSeen: 0, range: 5000, step: 50 };
try { const v = JSON.parse(localStorage.getItem('n8.calSweep2') || 'null'); if (v && v.range && v.step) { CAL.range = v.range; CAL.step = v.step; } } catch (e) { /* no storage */ }
// same plan as n8radio (calibrate.sweep_plan): coarse grid of ≤ ~21 points, then each smaller step around the best
const SWEEP_STEPS = [1, 5, 10, 50, 100, 500, 1000];
function sweepPlan(rng, step) {
    let coarse = SWEEP_STEPS.find(s => rng / s <= 10) || 1000; coarse = Math.max(coarse, step);
    return [coarse, ...SWEEP_STEPS.filter(s => s >= step && s < coarse).reverse()];
}
function calSweepOpts() {
    const r = $('calRange'), st = $('calStep'); if (!r || !st) return;
    CAL.range = Number(r.value); CAL.step = Number(st.value);
    [...st.options].forEach(o => { o.disabled = Number(o.value) > CAL.range; });
    if (CAL.step > CAL.range) { CAL.step = 50; st.value = '50'; }
    try { localStorage.setItem('n8.calSweep2', JSON.stringify({ range: CAL.range, step: CAL.step })); } catch (e) { /* no storage */ }
    const plan = sweepPlan(CAL.range, CAL.step);
    // coarse points cost ~0.6 s (or 0.55 s when nothing decodes), fine points ~0.8 s, the last level ~1.2 s
    const nc = 2 * CAL.range / plan[0] + 1;
    let n = nc, sec = nc * (plan.length > 1 ? 0.6 : 1.2);
    for (let i = 1; i < plan.length; i++) { const k = Math.max(0, 2 * plan[i - 1] / plan[i] - 2); n += k; sec += k * (i === plan.length - 1 ? 1.2 : 0.8); }
    const dur = sec < 90 ? `≈ ${Math.max(5, Math.round(sec / 5) * 5)} s` : `≈ ${Math.round(sec / 60)} min`;
    $('calSweepEst').textContent = `${T('about')} ${Math.round(n)} ${T('measurements')} · ${dur} · ${plan.map(x => x + ' Hz').join(' → ')}`;
    const sl = $('calSlider'); if (sl) { const m = Math.max(2000, CAL.range); sl.min = -m; sl.max = m; }
}
async function loadCal() {
    const d = await api('GET', '/api/admin/cal');
    S.admin.cal = d.cal; S.admin.calCfg = d;
    if (d.cal && d.cal.active) CAL.mode = d.cal.mode;
    const legacy = d.legacy ? `<div class="note warn" style="margin-bottom:14px">⚠️ <span>The calibration needs the radio service of N8-Hotspot 2.0. Finish the update first (Admin → System → Update).</span></div>` : '';
    $('admin-cal').innerHTML = `${legacy}
    <div class="grid g2 cal-grid">
        <div class="tile">
            <h3>🎛️ Frequency calibration</h3><div class="subt">Measures live while the hotspot keeps running – nothing has to be stopped.</div>
            <span class="seg" id="calMode"><button data-v="rx">📥 Receive (RX offset)</button><button data-v="tx">📤 Transmit (TX offset)</button></span>
            <ol class="cal-steps" id="calStepsRx" style="margin-top:14px">
                <li><span>Program a simplex channel on the hotspot frequency in your radio (frequency and color code below), any talkgroup.</span></li>
                <li><span>Press Start. Calls from the network pause during the measurement.</span></li>
                <li><span>Keep the radio keyed (no need to talk) and press “Find automatically” – or move the offset yourself until the BER is lowest.</span></li>
                <li><span>Press “Save & finish”. The new offset is active at once.</span></li>
            </ol>
            <ol class="cal-steps hidden" id="calStepsTx" style="margin-top:14px">
                <li><span>Have a receiver or a second radio ready on the TX frequency, ideally with a frequency or BER display.</span></li>
                <li><span>Press Start: the modem transmits the DMR 1031 Hz test signal for at most two minutes.</span></li>
                <li><span>Move the TX offset until the receiver shows no frequency error (or the clearest tone).</span></li>
                <li><span>Press “Save & finish”.</span></li>
            </ol>
            <div class="kv" style="margin-top:14px">
                <div class="k">RX frequency</div><div class="v mono">${esc(fmtFreq(d.rx_freq))}</div>
                <div class="k">TX frequency</div><div class="v mono">${esc(fmtFreq(d.tx_freq))}</div>
                <div class="k">Color code</div><div class="v">${esc(d.color_code)}</div>
                <div class="k">Modem</div><div class="v mono" id="calModem">${esc((d.modem || {}).description || d.port)}</div>
                <div class="k">Saved offsets</div><div class="v">RX <b id="calSavedRx">${sgn(d.rx_offset)}</b> · TX <b id="calSavedTx">${sgn(d.tx_offset)}</b></div>
            </div>
            <div class="actions" style="justify-content:flex-start">
                <button class="btn good" id="calStart" data-click="calStart">▶ Start</button>
                <button class="btn primary" id="calSave" data-click="calStop" ${ACT(true)} disabled>💾 Save &amp; finish</button>
                <button class="btn" id="calDiscard" data-click="calStop" ${ACT(false)} disabled>✕ Discard</button>
            </div>
            <div class="cal-prev" id="calPrev"></div>
            <label class="check" id="calBothWrap" style="margin-top:10px"><input type="checkbox" id="calBoth"> <span>Use the RX offset for TX as well (simplex hotspots: the same crystal)</span></label>
        </div>
        <div class="tile cal-live" id="calLive">
            <h3 style="display:flex;justify-content:space-between;align-items:center"><span>Live</span> <span class="pill" id="calPill">stopped</span></h3>
            <div class="subt" id="calSub">Press Start</div>
            <div class="cal-ber none" id="calBer">–</div>
            <div class="cal-off"><span id="calBerLabel">BER now</span> <span class="cal-sig" id="calSig"></span> <span id="calRssi">–</span></div>
            <svg class="cal-hist" id="calHist" viewBox="0 0 360 64" preserveAspectRatio="none"></svg>
            <div class="cal-offbox">
                <div class="cal-off"><span id="calOffName">RX offset</span></div>
                <div class="cal-freq" id="calOff">±0 Hz</div>
                <div class="btnrow cal-btns">
                    ${[-1000, -500, -100, -50, -10, -5, -1].map(d => `<button class="btn small" data-d="${d}">−${-d}</button>`).join('')}
                    ${[1, 5, 10, 50, 100, 500, 1000].map(d => `<button class="btn small" data-d="${d}">+${d}</button>`).join('')}
                </div>
                <input type="range" id="calSlider" min="-${CAL.range > 2000 ? CAL.range : 2000}" max="${CAL.range > 2000 ? CAL.range : 2000}" step="1" value="0" aria-label="Offset">
            </div>
            <div class="cal-sweep-opts" id="calSweepOpts">
                <label><span>Search range</span><select id="calRange">${[500, 1000, 2000, 5000, 10000].map(r => `<option value="${r}" ${r === CAL.range ? 'selected' : ''}>± ${r >= 1000 ? r / 1000 + ' kHz' : r + ' Hz'}</option>`).join('')}</select></label>
                <label><span>Steps</span><select id="calStep">${[1, 5, 10, 50, 100, 500, 1000].map(x => `<option value="${x}" ${x === CAL.step ? 'selected' : ''}>${x} Hz</option>`).join('')}</select></label>
                <span class="dim" id="calSweepEst"></span>
            </div>
            <div class="actions" style="justify-content:center">
                <button class="btn" id="calSweep" data-click="calSweep">🔎 Find automatically</button>
            </div>
            <div id="calSweepBox" class="hidden">
                <div class="cal-off" id="calSweepText"></div>
                <svg class="cal-sweep" id="calSweepSvg" viewBox="0 0 360 120"></svg>
            </div>
        </div>
    </div>`;
    bindSeg('calMode', v => { CAL.mode = v; renderCalState(); });
    ['calRange', 'calStep'].forEach(i => $(i).addEventListener('change', calSweepOpts));
    calSweepOpts(); calPrevRender();
    document.querySelectorAll('#calLive .cal-btns button').forEach(b => b.addEventListener('click', () => calNudge(Number(b.dataset.d))));
    const sl = $('calSlider');
    sl.addEventListener('input', () => { CAL.drag = true; $('calOff').textContent = sgn(Number(sl.value)); calSendSoon(Number(sl.value)); });
    sl.addEventListener('change', () => { CAL.drag = false; calSendSoon(Number(sl.value), true); });
    CAL.hist = [];
    renderCalState();
}
function berClass(b) { return b == null ? 'none' : b < 1 ? 'good' : b < 3 ? 'mid' : 'bad'; }
function calCur(c) { return CAL.mode === 'tx' ? c.tx_offset : c.rx_offset; }
function renderCalState() {
    const c = S.admin.cal || {}, el = $('calLive'); if (!el) return;
    const active = !!c.active, mode = active ? c.mode : CAL.mode;
    CAL.mode = mode;
    document.querySelectorAll('#calMode button').forEach(b => b.classList.toggle('active', b.dataset.v === mode));
    $('calStepsRx').classList.toggle('hidden', mode !== 'rx'); $('calStepsTx').classList.toggle('hidden', mode !== 'tx');
    $('calBothWrap').classList.toggle('hidden', mode !== 'rx');
    const unsure = !!(c.sweep && (c.sweep.wide || c.sweep.error));            // never copy a doubtful RX result to TX
    if (unsure) $('calBoth').checked = false;
    $('calBoth').disabled = unsure;
    $('calStart').disabled = active && c.mode === mode; $('calSave').disabled = !active; $('calDiscard').disabled = !active;
    $('calStart').textContent = active && c.mode !== mode ? T('▶ Switch') : T('▶ Start');
    const sweeping = c.sweep && !c.sweep.done;
    const pill = $('calPill');
    pill.className = 'pill ' + (active ? (mode === 'tx' ? 'rf' : 'ok') : '');
    pill.textContent = T(!active ? 'stopped' : mode === 'tx' ? '● transmitting' : sweeping ? '● searching' : '● measuring');
    let sub = !active ? 'Press Start' : mode === 'tx' ? 'The modem transmits the 1031 Hz test signal' : c.signal ? 'Signal received' : 'Waiting for a signal: key the radio (DMR, hotspot frequency)';
    if (c.sweep && c.sweep.hint && sweeping) sub = c.sweep.hint;
    $('calSub').textContent = T(sub) + (active && mode === 'tx' && c.tx_left != null ? ` · ${c.tx_left} s` : '');
    // BER and signal (RX only)
    const rx = mode === 'rx';
    ['calBer', 'calHist'].forEach(i => $(i).classList.toggle('hidden', !rx));
    const ber = active && rx ? c.ber : null;
    const b = $('calBer'); b.className = 'cal-ber ' + berClass(ber); b.textContent = ber != null ? ber.toFixed(2) + ' %' : '–';
    $('calBerLabel').textContent = T(rx ? 'BER now' : 'TX test signal') + (rx ? ' ·' : '');
    $('calSig').className = 'cal-sig' + (active && c.signal ? ' on' : '') + (rx ? '' : ' hidden');
    $('calRssi').textContent = active && rx && c.rssi != null && c.signal ? c.rssi + ' dBm' : '';
    if (active && rx && c.signal && ber != null) { CAL.hist.push(ber); if (CAL.hist.length > 60) CAL.hist.shift(); }
    calDrawHist();
    // offset
    const cur = calCur(c) ?? (mode === 'tx' ? (S.admin.calCfg || {}).tx_offset : (S.admin.calCfg || {}).rx_offset) ?? 0;
    $('calOffName').textContent = T(mode === 'tx' ? 'TX offset' : 'RX offset');
    if (!CAL.drag && !CAL.timer) { const sl = $('calSlider'); if (Math.abs(cur) > Number(sl.max)) { sl.min = -10000; sl.max = 10000; } $('calOff').textContent = sgn(cur); sl.value = cur; }
    document.querySelectorAll('#calLive .cal-btns button, #calSlider').forEach(x => { x.disabled = !active || (sweeping && rx); });
    $('calSweep').classList.toggle('hidden', !rx);
    if ($('calSweepOpts')) { $('calSweepOpts').classList.toggle('hidden', !rx); $('calRange').disabled = $('calStep').disabled = !!sweeping; }
    $('calSweep').disabled = !!sweeping || (active && !rx);
    $('calSweep').textContent = T(sweeping ? '🔎 Searching …' : '🔎 Find automatically');
    calDrawSweep(rx ? c.sweep : null);
}
function calDrawHist() {
    const svg = $('calHist'); if (!svg) return;
    const W = 360, H = 64, n = 60, bw = W / n, top = Math.max(2, ...CAL.hist);
    svg.innerHTML = CAL.hist.length ? CAL.hist.map((b, i) => {
        const h = Math.max(2, Math.min(1, b / top) * (H - 2));
        return `<rect x="${(i + n - CAL.hist.length) * bw + 0.5}" y="${H - h}" width="${bw - 1}" height="${h}" rx="1.5" class="${berClass(b)}"/>`;
    }).join('') : `<text x="${W / 2}" y="${H / 2 + 4}" text-anchor="middle" class="cal-empty">${esc(T('Key your radio – the BER appears here'))}</text>`;
}
function calDrawSweep(sw) {
    const box = $('calSweepBox'); if (!box) return;
    box.classList.toggle('hidden', !sw);
    if (!sw) return;
    const pts = sw.points || [];
    const nos = pts.filter(p => p.sync === false).length;
    let text = sw.error ? '⚠️ ' + T(sw.error) : sw.wide ? `⚠️ ${T('Decodable')} ${sgn(sw.wide[0])} … ${sgn(sw.wide[1])}: ${T(sw.warning || '')}` : sw.done ? `${T('Best RX offset')}: ${sgn(sw.best)}${sw.best_ber != null ? ' · BER ' + sw.best_ber.toFixed(2) + ' %' : ''}${sw.best_rssi != null ? ' · ' + sw.best_rssi + ' dBm' : ''}${sw.seconds != null ? ' · ' + Math.round(sw.seconds) + ' s' : ''}`
        : `${T(sw.phase === 'fine' ? 'Fine search' : 'Coarse search')}${sw.level ? ` (${sw.level} Hz)` : ''} · ${pts.length} ${T('points')}${nos ? ` · ${nos} ${T('without sync')}` : ''}`;
    $('calSweepText').textContent = text;
    const W = 360, H = 120, P = 22;
    if (!pts.length) { $('calSweepSvg').innerHTML = ''; return; }
    const R = sw.range || 1000;
    const xs = pts.map(p => p.offset), lo = Math.min(-R, ...xs), hi = Math.max(R, ...xs);
    const lab = o => (o > 0 ? '+' : '') + (Math.abs(o) >= 1000 ? (o / 1000) + 'k' : o);
    const ok = pts.filter(p => p.sync !== false);
    const top = Math.max(1, ...ok.map(p => p.ber));
    const X = o => P + (o - lo) / (hi - lo) * (W - 2 * P), Y = b => 6 + (1 - Math.min(1, b / top)) * (H - P - 10);
    // BER curve over the decodable points only; points without sync are grey marks on the baseline
    const line = ok.map((p, i) => `${i ? 'L' : 'M'}${X(p.offset).toFixed(1)},${Y(p.ber).toFixed(1)}`).join(' ');
    const rs = ok.filter(p => p.rssi != null), rlo = Math.min(-120, ...rs.map(p => p.rssi)), rhi = Math.max(-50, ...rs.map(p => p.rssi));
    const YR = r => 6 + (1 - (r - rlo) / (rhi - rlo)) * (H - P - 10);
    const rline = rs.length > 1 ? `<path d="${rs.map((p, i) => `${i ? 'L' : 'M'}${X(p.offset).toFixed(1)},${YR(p.rssi).toFixed(1)}`).join(' ')}" class="rssi"/>` : '';
    const nosync = pts.filter(p => p.sync === false).map(p => `<rect x="${X(p.offset) - 2.5}" y="${H - P - 3}" width="5" height="5" rx="1" class="nosync"><title>${p.offset} Hz: ${esc(T('no sync'))}</title></rect>`).join('');
    const ticks = [-R, -R / 2, 0, R / 2, R].map(o => `<line x1="${X(o)}" x2="${X(o)}" y1="6" y2="${H - P + 4}" class="grid"/><text x="${X(o)}" y="${H - 6}" text-anchor="middle">${lab(o)}</text>`).join('');
    const best = sw.best != null ? `<line x1="${X(sw.best)}" x2="${X(sw.best)}" y1="6" y2="${H - P + 4}" class="best"/>` : '';
    const legend = rs.length > 1 ? `<text x="${W - P}" y="14" text-anchor="end" class="rssi-l">RSSI</text><text x="${P + 2}" y="14" class="ber-l">BER</text>` : '';
    $('calSweepSvg').innerHTML = `${ticks}${rline}<path d="${line}" class="curve"/>${ok.map(p => `<circle cx="${X(p.offset)}" cy="${Y(p.ber)}" r="3" class="${berClass(p.ber)}"><title>${p.offset} Hz: ${p.ber} %${p.rssi != null ? ' · ' + p.rssi + ' dBm' : ''}</title></circle>`).join('')}${nosync}${best}${legend}`;
}
async function calStart() {
    const mode = CAL.mode;
    if (mode === 'tx') {
        const ok = await confirmBox({ title: 'Transmit the test signal?', body: 'The modem transmits on the hotspot frequency for at most two minutes. Only start it with an antenna or a dummy load connected.' }, 'Transmit');
        if (!ok) return;
    }
    $('calStart').disabled = true; CAL.hist = [];
    try { const r = await api('POST', '/api/admin/cal/start', { mode }); S.admin.cal = r.cal; renderCalState(); }
    catch (e) { toast(e.message, true); $('calStart').disabled = false; }
}
function calSendSoon(v, now) {
    clearTimeout(CAL.timer);
    CAL.timer = setTimeout(async () => {
        const key = CAL.mode === 'tx' ? 'tx_offset' : 'rx_offset';
        try { const r = await api('POST', '/api/admin/cal/offset', { [key]: v }); S.admin.cal = r.cal; CAL.hist = []; }
        catch (e) { toast(e.message, true); }
        CAL.timer = 0; renderCalState();
    }, now ? 0 : 160);
}
function calNudge(d) {
    const c = S.admin.cal || {};
    const v = Math.max(-10000, Math.min(10000, Number($('calSlider').value || calCur(c) || 0) + d));
    $('calSlider').value = v; $('calOff').textContent = sgn(v);
    calSendSoon(v);
}
async function calSweep() {
    CAL.mode = 'rx'; CAL.hist = [];
    calSweepOpts();
    try { const r = await api('POST', '/api/admin/cal/sweep', { range: CAL.range, step: CAL.step }); S.admin.cal = r.cal; renderCalState(); toast('Keep the radio keyed until the search is done'); }
    catch (e) { toast(e.message, true); }
}
function calPrevRender() {
    const el = $('calPrev'); if (!el) return;
    const p = (S.admin.calCfg || {}).previous;
    el.innerHTML = p ? `<button class="btn small" data-click="calPrevious">↩ ${esc(T('Back to the previous offset'))}</button>
        <span class="dim">RX ${sgn(p.rx)} · TX ${sgn(p.tx)}${p.ts ? ' · ' + esc(new Date(p.ts * 1000).toLocaleString()) : ''}</span>` : '';
}
async function calPrevious() {
    const p = (S.admin.calCfg || {}).previous; if (!p) return;
    const ok = await confirmBox({ title: T('Back to the previous offset?'), body: esc(`RX ${sgn(p.rx)} · TX ${sgn(p.tx)}. `) + esc(T('A running calibration ends without saving.')) }, T('Restore'));
    if (!ok) return;
    try {
        const r = await api('POST', '/api/admin/cal/previous', {});
        S.admin.calCfg = r; S.admin.cal = (await api('GET', '/api/admin/cal')).cal;
        $('calSavedRx').textContent = sgn(r.rx_offset); $('calSavedTx').textContent = sgn(r.tx_offset);
        calPrevRender(); renderCalState();
        toast(`${T('Restored')}: RX ${sgn(r.rx_offset)} · TX ${sgn(r.tx_offset)}`);
    } catch (e) { toast(e.message, true); }
}
// a failed or inconclusive search, or a jump of more than 1 kHz, is saved only after a clear warning
function calSaveRisk(c) {
    const cfg = S.admin.calCfg || {}, sw = c.sweep || {}, why = [];
    if (sw.error) why.push(T('The automatic search failed:') + ' ' + T(sw.error) + '.');
    if (sw.wide) why.push(T('The modem decodes over a wide range (AFC firmware), so the search cannot find the RX offset.'));
    const tx = c.mode === 'tx' || $('calBoth').checked;
    for (const [k, n] of [['rx_offset', 'RX'], ...(tx ? [['tx_offset', 'TX']] : [])]) {
        const nv = k === 'tx_offset' && c.mode === 'rx' ? c.rx_offset : c[k];
        if (nv != null && cfg[k] != null && Math.abs(nv - cfg[k]) > 1000) why.push(`${n}: ${sgn(cfg[k])} → ${sgn(nv)} (${T('more than 1 kHz change')}).`);
    }
    return why;
}
async function calStop(save) {
    const c = S.admin.cal || {};
    if (save) {
        const why = calSaveRisk(c);
        if (why.length) {
            const ok = await confirmBox({ title: T('Really save this offset?'), body: why.map(esc).join('<br>') + '<br><br><b>' + esc(T('A wrong offset stops DMR reception and transmission. If in doubt, discard.')) + '</b>' }, T('Save anyway'), 'danger');
            if (!ok) return;
        }
    }
    try {
        if (save && c.mode === 'rx' && $('calBoth').checked && c.tx_offset !== c.rx_offset)
            await api('POST', '/api/admin/cal/offset', { tx_offset: c.rx_offset });
        const both = c.mode === 'tx' || $('calBoth').checked;
        const r = await api('POST', '/api/admin/cal/stop', { save, tx: both });
        S.admin.cal = r.cal; S.admin.calCfg = r;
        $('calSavedRx').textContent = sgn(r.rx_offset); $('calSavedTx').textContent = sgn(r.tx_offset);
        calPrevRender(); renderCalState();
        toast(save ? `Saved: RX ${sgn(r.rx_offset)} · TX ${sgn(r.tx_offset)}` : T('Calibration ended, offsets unchanged'));
    } catch (e) { toast(e.message, true); }
}

// firmware – N8-DMR-Modem through the web interface
const FW = { sel: null, data: null, state: '', how: {} };
async function loadFirmware() {
    const d = await api('GET', '/api/admin/firmware');
    FW.data = d; if (!FW.sel) FW.sel = d.recommended;
    const m = d.modem || {}, n8 = m.n8 || null, B = d.bundle || {};
    const job = d.job || {};
    $('admin-firmware').innerHTML = `
    <div class="fw-status" id="fwStatus"></div>
    <div class="grid g2">
        <div class="tile">
            <h3>📟 Modem</h3><div class="subt">What answers on the modem port right now.</div>
            <div class="kv">
                <div class="k">Firmware</div><div class="v mono">${esc(m.description || '–')}</div>
                <div class="k">N8-DMR-Modem</div><div class="v">${d.is_n8 ? `<span class="pill ok">${esc(d.installed || '?')}</span>` : `<span class="pill">not installed</span>`}</div>
                <div class="k">Port</div><div class="v mono">${esc(d.port)} · ${d.usb ? 'USB' : 'GPIO'}</div>
                <div class="k">Operation</div><div class="v">${d.duplex ? 'Duplex' : 'Simplex'}</div>
                ${n8 ? `<div class="k">Running for</div><div class="v">${fmtDur(n8.uptime)}</div>
                <div class="k">Last reset</div><div class="v"><span>${esc(n8.reset_cause)}</span>${n8.watchdog ? ' · <span>watchdog on</span>' : ''}</div>
                <div class="k">Buffer overflows</div><div class="v">RX ${n8.rx_overflows} · TX ${n8.tx_overflows} · frame errors ${n8.frame_errors}</div>` : ''}
            </div>
            ${!d.suitable && m.description ? `<div class="note warn" style="margin-top:12px">⚠️ <span>This modem does not report an ADF7021 – N8-DMR-Modem is only for MMDVM_HS boards (hotspot boards with ADF7021).</span></div>` : ''}
            ${d.legacy ? `<div class="note" style="margin-top:12px">ℹ️ <span>MMDVMHost is still in use: it is stopped while the firmware is written and started again afterwards.</span></div>` : ''}
        </div>
        <div class="tile" id="fwJob"></div>
    </div>
    <div class="tile" style="margin-top:14px">
        <h3>⬇️ ${esc(B.name || 'N8-DMR-Modem')} <span class="pill tg">${esc(B.version || '')}</span></h3>
        <div class="subt">Own firmware for MMDVM_HS boards, simplex and duplex. Free software (${esc(B.license || 'GPL')}); the source code is in <span class="mono">${esc(B.source || '')}</span>.</div>
        <div class="fw-list">${[...(B.variants || [])].sort((a, b) => (b.id === d.recommended) - (a.id === d.recommended)).map(v => `
            <label class="fw-item ${v.ok ? '' : 'bad'}">
                <input type="radio" name="fwv" value="${esc(v.id)}" ${v.id === FW.sel ? 'checked' : ''} ${v.ok ? '' : 'disabled'}>
                <span class="fw-main"><b>${esc(v.board)}</b> ${v.id === d.recommended ? '<span class="pill ok">fits your modem</span>' : ''}
                    <span class="dim">${esc(v.mode === 'duplex' ? 'Duplex' : 'Simplex')} · TCXO ${esc(v.tcxo)} MHz · ${esc(v.host === 'usb' ? 'USB' : 'GPIO')}</span>
                    ${v.ok ? '' : `<span class="pill bad">${esc(v.error || 'checksum wrong')}</span>`}</span>
            </label>`).join('') || '<div class="dim">No firmware bundled.</div>'}</div>
        ${d.recommended ? '' : `<div class="note warn">⚠️ <span>The board could not be recognised – choose the variant printed on your board. A wrong TCXO value only gives a wrong frequency and can be fixed by writing again.</span></div>`}
        <div class="actions" style="justify-content:flex-start"><button class="btn primary" id="fwGo" data-click="fwFlash">⚡ Write firmware</button></div>
    </div>
    ${fwHowTile(d)}
    <div class="tile" style="margin-top:14px">
        <h3>📁 Own file</h3><div class="subt">A .bin you built yourself (e.g. from the source code). It is checked before anything is written.</div>
        <div class="actions" style="justify-content:flex-start">
            <input type="file" id="fwFile" accept=".bin,application/octet-stream">
            <label class="check"><input type="checkbox" id="fwUsb" ${d.usb ? 'checked' : ''} data-change="uncheckOther" ${ACT("@this", "fwBig")}> <span>USB board with bootloader (image from 0x08002000)</span></label>
            <label class="check"><input type="checkbox" id="fwBig" data-change="uncheckOther" ${ACT("@this", "fwUsb")}> <span>MMDVM repeater board (STM32F4/F7, up to 2 MB)</span></label>
            <button class="btn" data-click="fwUpload">⬆️ Check file</button>
        </div>
        <div id="fwUp">${fwUpInfo(d.upload)}</div>
    </div>`;
    document.querySelectorAll('input[name="fwv"]').forEach(r => r.addEventListener('change', () => { FW.sel = r.value; }));
    bindSeg('fwMethod', v => { FW.how.method = v; fwHowShow(); fwStatusRender(); fwGpioPoll(); });
    fwHowShow();
    ['fwBoot0', 'fwNrst'].forEach(i => $(i) && $(i).addEventListener('change', fwGpioPoll));
    fwGpioPoll();
    renderFlashJob(job);
}
// how the STM32 gets into its bootloader (serial boards): GPIO of the Pi, DTR/RTS of a USB-serial adapter, or by hand
function fwHowTile(d) {
    const c = FW.how = { ...(d.flash_cfg || {}) };
    const ports = [...new Set([...(d.ports || []), c.port].filter(Boolean))];
    return `<div class="tile" style="margin-top:14px">
        <h3>🔌 Way to the bootloader</h3><div class="subt">For serial boards (hats on the Pi and boards on a serial adapter) – like WPSD and Pi-Star with stm32flash. USB boards with bootloader use dfu-util instead.</div>
        <span class="seg" id="fwMethod"><button data-v="gpio" class="${c.method === 'gpio' ? 'active' : ''}">📍 GPIO of the Pi</button><button data-v="serial" class="${c.method === 'serial' ? 'active' : ''}">🔁 Serial adapter (DTR/RTS)</button><button data-v="manual" class="${c.method === 'manual' ? 'active' : ''}">✋ By hand (BOOT0 jumper)</button></span>
        <div class="fw-how">
            <label><span>Serial port</span><select id="fwPort">${ports.map(p => `<option ${p === c.port ? 'selected' : ''}>${esc(p)}</option>`).join('')}</select></label>
            <label><span>Speed</span><select id="fwBaud">${(d.bauds || [57600]).map(b => `<option value="${b}" ${b === c.baud ? 'selected' : ''}>${b} Bd</option>`).join('')}</select></label>
            <label class="fw-gpio"><span>BOOT0 (GPIO, BCM)</span><input type="number" id="fwBoot0" min="2" max="27" value="${esc(c.boot0)}"></label>
            <label class="fw-gpio"><span>Reset (GPIO, BCM)</span><input type="number" id="fwNrst" min="2" max="27" value="${esc(c.nrst)}"></label>
            <label class="fw-serial"><span>Wiring</span><select id="fwLines"><option value="rts" ${c.lines !== 'dtr' ? 'selected' : ''}>RTS → BOOT0, DTR → Reset</option><option value="dtr" ${c.lines === 'dtr' ? 'selected' : ''}>DTR → BOOT0, RTS → Reset</option></select></label>
            <label class="check fw-serial"><input type="checkbox" id="fwInvert" ${c.invert ? 'checked' : ''}> <span>Lines inverted (transistor stage)</span></label>
        </div>
        <div class="fw-gpio" id="fwGpio" style="margin-top:12px"><div class="dim">⏳ Reading the GPIO pins …</div></div>
        <div class="note fw-gpio" style="margin-top:10px">ℹ️ <span>Standard for MMDVM_HS_Hat, Dual Hat, ZUMspot RPi, NanoDV NPi, SkyBridge and the MMDVM repeater hats: UART /dev/ttyAMA0, BOOT0 on GPIO 20, reset on GPIO 21.</span></div>
        <div class="note fw-serial" style="margin-top:10px">ℹ️ <span>For a board on a USB-serial adapter (FTDI, CP210x, CH340) with RTS and DTR wired to BOOT0 and reset, as with stm32flash -i.</span></div>
        <div class="note fw-manual" style="margin-top:10px">ℹ️ <span>After pressing Write: set BOOT0 to 1 and press the reset button of the board, the hotspot waits up to 90 seconds. Afterwards set BOOT0 back to 0 and press reset again.</span></div>
    </div>`;
}
// live state of TX, RX, BOOT0 and RESET on the GPIO header, plus the GPIO permissions (polled while the page is open)
function fwGpioPoll() {
    clearTimeout(FW.gpioTimer);
    const el = $('fwGpio');
    if (!el || S.admin.tab !== 'firmware' || ((FW.how || {}).method || 'gpio') !== 'gpio' || document.hidden) {
        if (el) FW.gpioTimer = setTimeout(fwGpioPoll, 2000);
        return;
    }
    const b0 = Number(($('fwBoot0') || {}).value) || 20, rst = Number(($('fwNrst') || {}).value) || 21;
    api('GET', `/api/admin/firmware/gpio?boot0=${b0}&nrst=${rst}`).then(d => { if ($('fwGpio')) fwGpioRender(d); })
        .catch(e => { if ($('fwGpio')) $('fwGpio').innerHTML = `<div class="note warn">⚠️ <span>${esc(e.message)}</span></div>`; })
        .finally(() => { if ($('fwGpio')) FW.gpioTimer = setTimeout(fwGpioPoll, 1000); });
}
function fwGpioRender(d) {
    const a = d.access || {};
    const role = { TX: 'Pi → modem (UART)', RX: 'modem → Pi (UART)', BOOT0: 'low = firmware, high = bootloader', RST: 'low = reset, high = running' };
    const mode = p => p.mode === 'alt' ? `UART ${esc(p.func || '')}` : p.mode === 'output' ? 'Output' : p.mode === 'input' ? 'Input' : p.mode === 'off' ? 'Off' : '–';
    const warnPin = p => (p.name === 'TX' || p.name === 'RX') && p.mode && p.mode !== 'alt' ? 'The UART is not on this pin – enable_uart=1 missing?'
        : p.name === 'BOOT0' && p.level === true && FW.state !== 'running' ? 'BOOT0 is high: the modem starts its bootloader instead of the firmware.' : '';
    const cards = (d.pins || []).map(p => {
        const lvl = p.level === true ? 'hi' : p.level === false ? 'lo' : 'na';
        const w = warnPin(p);
        return `<div class="gpio-pin ${w ? 'warn' : ''}">
            <div class="gpio-head"><b>${esc(p.name)}</b><span class="gpio-led ${lvl}" title="${lvl}"></span><span class="gpio-lvl ${lvl}">${lvl === 'hi' ? 'high' : lvl === 'lo' ? 'low' : '?'}</span></div>
            <div class="gpio-sub mono">GPIO ${p.bcm}${p.header ? ` · Pin ${p.header}` : ''}</div>
            <div class="gpio-sub">${mode(p)}${p.pull ? ` · <span class="mono">${esc(p.pull)}</span>` : ''}</div>
            <div class="gpio-sub dim">${esc(role[p.name] || '')}</div>
            ${p.error ? `<div class="gpio-sub bad">${esc(p.error)}</div>` : ''}${w ? `<div class="gpio-sub warn">${esc(w)}</div>` : ''}
        </div>`;
    }).join('');
    const devs = (a.devices || []).map(x => `<span class="pill ${x.ok ? 'ok' : 'bad'}">${esc(x.path)} · ${esc(x.group)} ${esc(x.mode)}</span>`).join(' ');
    const perm = a.ok
        ? `<div class="gpio-perm ok">✓ <span>GPIO access ok</span> <span class="dim">(${esc(a.tool || '')}${a.group ? ', group gpio' : ''})</span> ${devs}</div>`
        : `<div class="note warn" style="margin-top:8px;flex-direction:column;align-items:flex-start;gap:6px">⚠️ <span><b>No access to the GPIO pins</b> – writing over GPIO would fail:</span>
            <ul style="margin:0 0 0 18px;padding:0;font-size:13px">${(a.problems || []).map(x => `<li>${esc(x)}</li>`).join('')}</ul>
            <span style="font-size:13px">${devs}</span>
            <span style="font-size:13px">Repair: Admin → System → Permissions &amp; sudo → Fix, or on the console <code class="mono">${esc(d.fix || '')}</code></span></div>`;
    FW.gpio = d; fwStatusRender();
    $('fwGpio').innerHTML = `<div class="gpio-title"><b>📍 GPIO pins live</b> <span class="dim">updated every second</span></div><div class="gpio-grid">${cards}</div>${perm}`;
}
// status line at the top of the firmware page: update, modem, GPIO – with BOOT0 high/low and a reset button
function fwStatusRender() {
    const el = $('fwStatus'); if (!el) return;
    const j = FW.job || {}, st = j.state || 'idle', pct = Math.round((j.progress || 0) * 100);
    const m = ((FW.data || {}).modem) || {};
    const how = (FW.how || {}).method || 'gpio';
    const busy = st === 'running' || st === 'checking';
    const upCls = { running: 'ok', checking: 'ok', done: 'ok', warning: 'warn', failed: 'bad' }[st] || '';
    const upTxt = { idle: 'ready', running: 'writing', checking: 'checking', done: 'done', warning: 'check', failed: 'failed' }[st] || st;
    const up = `<span class="fws-item"><span class="fws-k">⬆️ Update</span><span class="pill ${upCls}">${esc(T(upTxt))}</span>${busy ? `<span class="fws-bar"><span style="width:${pct}%"></span></span><b>${pct} %</b>` : ''}</span>`;
    const md = `<span class="fws-item"><span class="fws-k">📟 Modem</span><span class="dot ${m.open === false ? 'off' : m.description ? 'on' : 'unk'}"></span><span class="fws-v mono" title="${esc(m.description || '')}">${esc((m.description || '–').split(' ')[0])}</span></span>`;
    let gp;
    if (how !== 'gpio') gp = `<span class="fws-item"><span class="fws-k">📍 GPIO</span><span class="dim">${esc(T(how === 'serial' ? 'not used (serial adapter)' : 'not used (BOOT0 jumper)'))}</span></span>`;
    else if (!FW.gpio) gp = `<span class="fws-item"><span class="fws-k">📍 GPIO</span><span class="dim">…</span></span>`;
    else {
        const P = {}; (FW.gpio.pins || []).forEach(p => { P[p.name] = p; });
        const led = n => { const p = P[n] || {}; const l = p.level === true ? 'hi' : p.level === false ? 'lo' : 'na';
            return `<span class="fws-pin" title="GPIO ${p.bcm}"><span class="gpio-led ${l}"></span>${n}</span>`; };
        const acc = (FW.gpio.access || {}).ok;
        gp = `<span class="fws-item"><span class="fws-k">📍 GPIO</span>${['TX', 'RX', 'BOOT0', 'RST'].map(led).join('')}<span class="pill ${acc ? 'ok' : 'bad'}">${esc(T(acc ? 'access ok' : 'no access'))}</span></span>`;
    }
    const b0 = FW.gpio && (FW.gpio.pins || []).find(p => p.name === 'BOOT0');
    const b0high = !!(b0 && b0.level === true);
    const can = how === 'gpio' && FW.gpio && (FW.gpio.access || {}).ok && !busy;
    const ctl = how === 'gpio' ? `<span class="fws-ctl">
        <label class="fws-switch ${b0high ? 'on' : ''}" title="GPIO ${esc((b0 || {}).bcm || '')}"><span class="fws-sw-lbl">BOOT0</span>
            <label class="switch"><input type="checkbox" id="fwBoot0Sw" ${b0high ? 'checked' : ''} ${can ? '' : 'disabled'} data-change="fwBoot0" ${ACT("@checked")}><span></span></label>
            <span class="fws-sw-state">${b0high ? 'high' : 'low'}</span></label>
        <button class="btn small" ${can ? '' : 'disabled'} data-click="fwReset">⟲ ${esc(T('Reset (RST)'))}</button></span>` : '';
    const warn = how === 'gpio' && b0high && !busy ? `<div class="fws-warn">⚠️ ${esc(T('BOOT0 is high – after a reset the modem starts its bootloader, not the firmware. Set BOOT0 low and press Reset to get the modem back.'))}</div>` : '';
    el.innerHTML = `<div class="fws-row">${up}${md}${gp}${ctl}</div>${warn}`;
}
async function fwBoot0(high) {
    if (high && !confirm(T('Set BOOT0 high? After the next reset the modem starts its bootloader and the hotspot is off the air until BOOT0 is low again and the modem is reset.'))) { fwStatusRender(); return; }
    try { await api('POST', '/api/admin/firmware/gpio/boot0', { high }); toast(T(high ? 'BOOT0 is high' : 'BOOT0 is low')); fwGpioPoll(); }
    catch (e) { toast(e.message, true); fwStatusRender(); }
}
async function fwReset() {
    try { await api('POST', '/api/admin/firmware/gpio/reset', {}); toast(T('Reset sent to the modem')); fwGpioPoll(); }
    catch (e) { toast(e.message, true); }
}
function fwHowShow() {
    const m = (FW.how || {}).method || 'gpio';
    document.querySelectorAll('.fw-gpio').forEach(e => e.classList.toggle('hidden', m !== 'gpio'));
    document.querySelectorAll('.fw-serial').forEach(e => e.classList.toggle('hidden', m !== 'serial'));
    document.querySelectorAll('.fw-manual').forEach(e => e.classList.toggle('hidden', m !== 'manual'));
}
function fwHowValue() {
    if (!$('fwPort')) return undefined;
    return { method: (FW.how || {}).method || 'gpio', port: $('fwPort').value, baud: Number($('fwBaud').value), boot0: Number($('fwBoot0').value),
        nrst: Number($('fwNrst').value), lines: $('fwLines').value, invert: $('fwInvert').checked };
}
function fwUpInfo(u) {
    if (!u) return '';
    if (u.error) return `<div class="note warn">⚠️ <span>${esc(u.error)}</span></div>`;
    return `<div class="kv" style="margin-top:10px"><div class="k">File</div><div class="v mono">${esc(u.description || '(no description)')}</div>
        <div class="k">Size</div><div class="v">${Math.round(u.size / 1024)} KB · ${esc(u.format || '')}</div><div class="k">SHA-256</div><div class="v mono">${esc((u.sha256 || '').slice(0, 16))}…</div></div>
        <div class="actions" style="justify-content:flex-start"><button class="btn primary" data-click="fwFlash" ${ACT("upload")}>⚡ Write this file</button></div>`;
}
async function fwUpload() {
    const f = $('fwFile').files[0]; if (!f) { toast('Choose a file first', true); return; }
    try {
        const r = await fetch('/api/admin/firmware/upload' + ($('fwUsb').checked ? '?usb=1' : $('fwBig').checked ? '?big=1' : ''), { method: 'POST', credentials: 'same-origin', headers: { 'X-N8': '1', 'Content-Type': 'application/octet-stream' }, body: f });
        const j = await r.json().catch(() => ({}));
        if (!r.ok) throw new Error(j.error || r.statusText);
        if (FW.data) FW.data.upload = j.upload; $('fwUp').innerHTML = fwUpInfo(j.upload); toast('File checked');
    } catch (e) { $('fwUp').innerHTML = fwUpInfo({ error: e.message }); }
}
async function fwFlash(src) {
    const d = FW.data || {}, variant = src || FW.sel;
    if (!variant) { toast('Choose a variant', true); return; }
    const v = ((d.bundle || {}).variants || []).find(x => x.id === variant);
    const what = v ? `${v.board} (${v.mode}, TCXO ${v.tcxo} MHz)` : T('your own file');
    const usb = v ? v.host === 'usb' : !!(d.upload && d.upload.usb) || ($('fwUsb') && $('fwUsb').checked);
    const how = fwHowValue(), manual = !usb && how && how.method === 'manual';
    const ok = await confirmBox({ title: 'Write the modem firmware?', body: `${what}. ${T('The hotspot is off the air for about a minute. Do not switch it off while the firmware is written.')}${manual ? ' ' + T('Then set BOOT0 to 1 and press the reset button of the board.') : ''}` }, 'Write');
    if (!ok) return;
    try { const r = await api('POST', '/api/admin/firmware/flash', { variant, how: usb ? undefined : how, confirm: true }); renderFlashJob(r.job); }
    catch (e) { toast(e.message, true); }
}
function renderFlashJob(j) {
    const el = $('fwJob'); if (!el) return;
    j = j || {};
    const st = j.state || 'idle', pct = Math.round((j.progress || 0) * 100);
    const cls = { running: 'ok', checking: 'ok', done: 'ok', warning: 'warn', failed: 'bad' }[st] || '';
    const label = { idle: 'ready', running: '● writing', checking: '● checking', done: '✓ done', warning: '⚠️ check', failed: '✕ failed' }[st] || st;
    el.innerHTML = `<h3 style="display:flex;justify-content:space-between;align-items:center"><span>⚡ Update</span><span class="pill ${cls}">${esc(T(label))}</span></h3>
        <div class="subt">${esc(j.label || T('Choose a firmware below and press Write.'))}</div>
        ${st !== 'idle' ? `<div class="fw-bar"><div style="width:${pct}%" class="${st === 'failed' ? 'bad' : ''}"></div></div>
        <div class="cal-off" style="margin-top:6px">${esc(j.step || '')} · <b>${pct} %</b></div>
        ${(j.log || []).length ? `<div class="term" style="max-height:140px;margin-top:10px">${esc((j.log || []).join('\n'))}</div>` : ''}` : ''}`;
    const busy = st === 'running' || st === 'checking';
    document.querySelectorAll('#admin-firmware button').forEach(b => { b.disabled = busy; });
    FW.job = j; fwStatusRender();
    const was = FW.state; FW.state = st;
    if (was && was !== st && (st === 'done' || st === 'warning')) setTimeout(() => { if (S.admin.tab === 'firmware') loadFirmware().catch(() => {}); }, 1500);
}

// users
async function loadUsers() {
    const d = await api('GET', '/api/admin/users');
    $('admin-users').innerHTML = `<div class="grid users-grid">
        <div class="tile"><h3>👥 Users</h3><div class="subt">Admins change everything, viewers only see the dashboard (also when it is private).</div>
        <div class="tbl-wrap"><table class="tbl"><thead><tr><th>User</th><th>Role</th><th class="hide-sm">Last login</th><th></th></tr></thead><tbody>
        ${d.users.map(u => `<tr><td><b>${esc(u.username)}</b> ${u.default_pw ? '<span class="pill warn">factory password</span>' : ''} ${u.disabled ? '<span class="pill bad">locked</span>' : ''}<br><span class="dim">${esc(u.display_name)}</span></td>
            <td><span class="pill ${u.role === 'admin' ? 'ok' : ''}">${u.role}</span></td><td class="hide-sm">${u.last_login ? fmtDate(u.last_login) : '–'}</td>
            <td class="num"><button class="btn small" data-click="editUser" ${ACT(u)}>Edit</button></td></tr>`).join('')}
        </tbody></table></div></div>
        <form class="tile" data-submit="createUser" ${ACT("@this")}><h3>➕ New user</h3>
            <div class="row"><label>Username</label><input type="text" name="username" required></div>
            <div class="row"><label>Name</label><input type="text" name="display_name"></div>
            <div class="row"><label>Password</label><input type="password" name="password" required minlength="8" autocomplete="new-password"></div>
            <div class="row"><label>Role</label><select name="role"><option value="viewer">Viewer</option><option value="admin">Admin</option></select></div>
            <div class="actions"><button class="btn primary">Create</button></div></form></div>`;
}
async function createUser(f) {
    try { await api('POST', '/api/admin/users', { username: f.username.value, display_name: f.display_name.value, password: f.password.value, role: f.role.value }); toast('User created'); loadUsers(); }
    catch (e) { toast(e.message, true); }
}
function editUser(u) {
    modal(`<h2>Edit ${esc(u.username)}</h2><form data-submit="saveUser" ${ACT(u.id, "@this")}>
        <div class="row"><label>Username</label><input type="text" name="username" value="${esc(u.username)}"></div>
        <div class="row"><label>Name</label><input type="text" name="display_name" value="${esc(u.display_name)}"></div>
        <div class="row"><label>Role</label><select name="role"><option value="viewer" ${u.role === 'viewer' ? 'selected' : ''}>Viewer</option><option value="admin" ${u.role === 'admin' ? 'selected' : ''}>Admin</option></select></div>
        <div class="row"><label>New password (empty = keep)</label><input type="password" name="password" minlength="8" autocomplete="new-password"></div>
        <label style="display:flex;gap:8px;align-items:center" class="dim"><input type="checkbox" name="disabled" ${u.disabled ? 'checked' : ''}> Locked</label>
        <div class="err" id="uErr"></div>
        <div class="actions"><button type="button" class="btn danger" data-click="delUser" ${ACT(u.id, u.username)}>Delete</button><span style="flex:1"></span>
        <button type="button" class="btn" data-click="closeModal">Cancel</button><button class="btn primary">Save</button></div></form>`);
}
async function saveUser(id, f) {
    const b = { username: f.username.value, display_name: f.display_name.value, role: f.role.value, disabled: f.disabled.checked };
    if (f.password.value) b.password = f.password.value;
    try { await api('PATCH', `/api/admin/users/${id}`, b); closeModal(); toast('Saved'); loadUsers(); } catch (e) { $('uErr').textContent = e.message; }
}
async function delUser(id, name) {
    closeModal();
    if (!await confirmBox({ title: `Delete ${name}?`, body: 'The user and all sessions are removed.' }, 'Delete', 'danger')) return;
    try { await api('DELETE', `/api/admin/users/${id}`); toast('Deleted'); loadUsers(); } catch (e) { toast(e.message, true); }
}

// system
async function loadSystem() {
    const d = await api('GET', '/api/admin/system'), i = d.info;
    const memUsed = i.mem_total ? (i.mem_total - i.mem_available) : null;
    $('admin-system').innerHTML = `<div class="grid g2">
        <div class="tile"><h3>🖥️ Hardware</h3><div class="kv" style="margin-top:10px">
            <div class="k">Board</div><div class="v">${esc(i.model)}</div><div class="k">System</div><div class="v">${esc(i.os)}</div>
            <div class="k">Hostname / IP</div><div class="v">${esc(i.hostname)} · ${esc((i.ips || []).join(', '))}</div>
            <div class="k">CPU temperature</div><div class="v">${i.cpu_temp != null ? `<span class="pill ${i.cpu_temp < 60 ? 'ok' : i.cpu_temp < 75 ? 'warn' : 'bad'}">${i.cpu_temp} °C</span>` : '–'}</div>
            <div class="k">Load</div><div class="v">${i.load.join(' · ')} (${i.cpus} cores)</div>
            <div class="k">Memory</div><div class="v">${fmtBytes(memUsed)} of ${fmtBytes(i.mem_total)}</div>
            <div class="k">SD card</div><div class="v">${fmtBytes(i.disk_total - i.disk_free)} of ${fmtBytes(i.disk_total)}</div>
            <div class="k">Uptime</div><div class="v">${fmtDur(i.uptime, true)}</div></div>
            <div class="actions"><button class="btn" data-click="power" ${ACT("reboot")}>🔄 Reboot</button><button class="btn danger" data-click="power" ${ACT("poweroff")}>⏻ Shut down</button></div></div>
        <div class="tile"><h3>📦 Versions</h3><div class="kv" style="margin-top:10px"><div class="k">Live data</div><div class="v">${d.mqtt ? '<span class="pill ok">connected</span>' : '<span class="pill bad">not connected</span>'}</div>
                <div class="k">Radio service</div><div class="v mono" style="font-size:12px">${esc(d.legacy ? 'MMDVMHost + DMRGateway (1.x)' : (d.radio && d.radio.version ? 'n8radio ' + d.radio.version : d.versions.n8radio || '–'))}</div>
                <div class="k">Modem firmware</div><div class="v mono" style="font-size:12px">${esc(((d.radio || {}).modem || {}).description || '–')}</div>
                <div class="k">GPS</div><div class="v">${(() => { const g = (d.radio || {}).gps; if (!g || g.source === 'off') return T('off');
                    const p = g.position; return p ? `<span class="pill ok">${esc(g.source)}</span> ${p.lat.toFixed(4)}, ${p.lon.toFixed(4)}${g.sats ? ' · ' + g.sats + ' sat' : ''}` : `<span class="pill warn">${esc(g.error || T('no fix'))}</span>`; })()}</div>
                <div class="k">D-APRS</div><div class="v">${(() => { const a = (d.radio || {}).aprs; if (!a || a.state === 'off') return T('off');
                    return `<span class="pill ${a.state === 'connected' ? 'ok' : a.state === 'failed' ? 'bad' : 'warn'}">${esc(T(a.state))}</span> ${esc(a.call || '')} · ${a.sent || 0} ${T('sent')}`; })()}</div>
                ${d.versions.mmdvmhost && d.versions.mmdvmhost !== 'not installed' ? `<div class="k">MMDVMHost (1.x, rollback)</div><div class="v mono" style="font-size:12px">${esc(d.versions.mmdvmhost)}</div>` : ''}
                <div class="k">N8-Hotspot</div><div class="v">${esc(d.app_version)}${d.demo ? ' (demo)' : ''}</div></div></div>
        <div class="tile"><h3>📘 DMR ID list</h3><div class="subt">Callsigns and names for the dashboard and the radio service (DMRIds.dat).</div>
            <div class="kv"><div class="k">IDs</div><div class="v">${d.idlist.count.toLocaleString(N8Kit.locale())}</div><div class="k">Updated</div><div class="v">${d.idlist.updated ? fmtDate(d.idlist.updated) : 'never'}</div>
            ${d.idlist.error ? `<div class="k">Error</div><div class="v" style="color:#ff8a80;white-space:normal">${esc(d.idlist.error)}</div>` : ''}</div>
            <div class="actions"><button class="btn" data-click="refreshIds" ${ACT("@this")}>⟳ Update now</button></div></div>
        <div class="tile"><h3>🗂️ Talkgroup list</h3><div class="subt">Names from github.com/dhartmann1979/n8schicht, plus your own.</div>
            <div class="kv"><div class="k">Names</div><div class="v">${d.talkgroups.enabled ? d.talkgroups.count.toLocaleString(N8Kit.locale()) : 'off'}${d.talkgroups.own ? ` <span class="dim">+ ${d.talkgroups.own} own</span>` : ''}</div>
            <div class="k">Updated</div><div class="v">${d.talkgroups.updated ? fmtDate(d.talkgroups.updated) : 'copy shipped with N8-Hotspot'}</div>
            ${d.talkgroups.error ? `<div class="k">Error</div><div class="v" style="color:#ff8a80;white-space:normal">${esc(d.talkgroups.error)}</div>` : ''}</div></div>
        <div class="tile"><h3>🛡️ FreeRadioID.net</h3><div class="subt">Registered IDs (FRID badge) and avatars, loaded with the ID list.</div>
            <div class="kv"><div class="k">Registered IDs</div><div class="v">${d.frid.enabled ? d.frid.registered.toLocaleString(N8Kit.locale()) : 'off'}</div>
            <div class="k">Avatars cached</div><div class="v">${d.frid.avatars.with_avatar} <span class="dim">(${d.frid.avatars.without} without picture)</span></div>
            <div class="k">Updated</div><div class="v">${d.frid.updated ? fmtDate(d.frid.updated) : 'with the next ID list update'}</div>
            ${d.frid.error ? `<div class="k">Error</div><div class="v" style="color:#ff8a80;white-space:normal">${esc(d.frid.error)}</div>` : ''}</div></div>
        <div class="tile"><h3>🗄️ Data</h3><div class="kv"><div class="k">Calls stored</div><div class="v">${d.calls.toLocaleString(N8Kit.locale())}</div>
            <div class="k">Since</div><div class="v">${d.calls_since ? fmtDate(d.calls_since) : '–'}</div><div class="k">Folder</div><div class="v mono" style="font-size:12px">${esc(d.data_dir)}</div></div></div>
    </div>
    <div class="tile" id="legacyTile" style="margin-top:14px"></div>`;
    loadLegacy().catch(() => {});
}
// remove what 1.x needed (MMDVMHost, DMRGateway, MMDVMCal, mosquitto) – scripts/cleanup-legacy.sh
async function loadLegacy(r) {
    const d = r || await api('GET', '/api/admin/legacy'), el = $('legacyTile'); if (!el) return;
    const job = d.job || {};
    el.innerHTML = `<h3>🧹 Leftovers of version 1.x</h3>
        <div class="subt">MMDVMHost, DMRGateway, MMDVMCal and the MQTT broker are not needed any more since the radio service n8radio took over. They stay until you remove them, so the update could go back to 1.x.</div>
        ${d.present.length ? `<div class="term" style="max-height:120px">${esc(d.present.join('\n'))}</div>` : `<div class="note" style="margin-top:6px">✅ <span>Nothing left – the hotspot runs with the radio service only.</span></div>`}
        ${d.legacy ? `<div class="note warn" style="margin-top:10px">⚠️ <span>The update has not switched over to the radio service yet.</span></div>` : !d.radio_ok && d.present.length ? `<div class="note warn" style="margin-top:10px">⚠️ <span>The radio service delivers no live data right now – removing is only possible while it runs.</span></div>` : ''}
        ${d.present.length ? `<div class="actions" style="justify-content:flex-start">
            <button class="btn" data-click="legacyRun" ${ACT(true, "@this")}>🔍 Show what would be removed</button>
            <button class="btn danger" data-click="legacyRun" ${ACT(false, "@this")} ${d.possible ? '' : 'disabled'}>🧹 Remove leftovers</button></div>` : ''}
        ${job.out ? `<div class="term" style="margin-top:10px;max-height:260px">${esc(job.out)}</div>` : ''}`;
}
async function legacyRun(dry, btn) {
    if (!dry && !await confirmBox({ title: 'Remove the leftovers of 1.x?', body: 'MMDVMHost, DMRGateway, MMDVMCal, their services and the MQTT broker are removed, the ini files are kept as a backup. Going back to 1.x is not possible afterwards.' }, 'Remove', 'danger')) return;
    btn.disabled = true; const t = btn.textContent; btn.textContent = T('Working …');
    try { const r = await api('POST', '/api/admin/legacy/cleanup', { dry_run: dry, confirm: !dry }); loadLegacy(r); if (!dry) toast(r.job.state === 'done' ? 'Leftovers removed' : 'Removing failed – see the output', r.job.state !== 'done'); }
    catch (e) { toast(e.message, true); btn.disabled = false; btn.textContent = t; }
}
async function power(a) {
    if (!await confirmBox({ title: a === 'reboot' ? 'Reboot the hotspot?' : 'Shut down the hotspot?', body: a === 'reboot' ? 'It is back after about a minute.' : 'Unplug and replug the power to start it again.' }, a === 'reboot' ? 'Reboot' : 'Shut down', 'danger')) return;
    try { await api('POST', '/api/admin/power', { action: a }); toast(a === 'reboot' ? 'Rebooting …' : 'Shutting down …'); } catch (e) { toast(e.message, true); }
}
async function refreshIds(btn) {
    btn.disabled = true; btn.textContent = 'Loading …';
    try { const r = await api('POST', '/api/admin/idlist/refresh', {}); toast(`${r.count.toLocaleString(N8Kit.locale())} IDs${r.talkgroups ? ', ' + r.talkgroups.toLocaleString(N8Kit.locale()) + ' talkgroups' : ''} loaded`); loadSystem(); } catch (e) { toast(e.message, true); btn.disabled = false; btn.textContent = '⟳ Update now'; }
}

// logs
async function loadLogs() {
    const d = await api('GET', '/api/admin/logs'); S.admin.logs = d.entries;
    $('admin-logs').innerHTML = `<div class="tile"><h3 style="display:flex;justify-content:space-between;align-items:center">📜 Live log
        <span class="seg" id="logF"><button data-v="all" class="active">All</button><button data-v="mmdvm">Modem &amp; RF</button><button data-v="gateway">DMR server</button></span></h3>
        <div class="term logview" id="logView"></div>
        <div class="actions" style="justify-content:flex-start"><select id="jSvc" style="width:auto"><option>n8radio</option><option>n8hotspot</option><option>mmdvmhost</option><option>dmrgateway</option></select>
        <button class="btn" data-click="loadJournal">Show system journal</button></div>
        <pre class="term hidden" id="jView" style="height:320px"></pre></div>`;
    bindSeg('logF', v => { S.admin.logFilter = v; renderLogs(); });
    renderLogs();
}
function logLine(e) {
    const cls = { warning: 'w', error: 'e', fatal: 'e', debug: 't' }[e.level] || '';
    return `<div class="${cls}"><span class="t">${fmtTime(e.ts)}</span> <span class="g">${e.app === 'gateway' ? 'NET' : 'RF '}</span> ${esc(e.text)}</div>`;
}
function renderLogs() {
    const v = $('logView'); if (!v) return;
    v.innerHTML = S.admin.logs.filter(e => S.admin.logFilter === 'all' || e.app === S.admin.logFilter).slice(-400).map(logLine).join('') || '<div class="t">No log lines yet.</div>';
    v.scrollTop = v.scrollHeight;
}
function appendLog(e) {
    const v = $('logView'); if (!v || (S.admin.logFilter !== 'all' && e.app !== S.admin.logFilter)) return;
    const atEnd = v.scrollTop + v.clientHeight >= v.scrollHeight - 30;
    v.insertAdjacentHTML('beforeend', logLine(e));
    if (atEnd) v.scrollTop = v.scrollHeight;
}
async function loadJournal() { const j = $('jView'); j.classList.remove('hidden'); j.textContent = 'Loading …'; try { j.textContent = (await api('GET', `/api/admin/journal?service=${$('jSvc').value}&lines=300`)).text; j.scrollTop = j.scrollHeight; } catch (e) { j.textContent = e.message; } }

// files
async function loadFiles() {
    const d = await api('GET', '/api/admin/config-files');
    $('admin-files').innerHTML = `<div class="grid g2">${Object.entries(d).map(([n, t]) => `<div class="tile"><h3>🧾 ${esc(n)}</h3>
        <div class="subt">Generated from the settings. Additional lines: Settings → Expert.</div><pre class="term ini">${esc(t)}</pre></div>`).join('')}</div>`;
}

// sessions & audit
async function loadAudit() {
    const [s, a] = await Promise.all([api('GET', '/api/admin/sessions'), api('GET', '/api/admin/audit')]);
    const lbl = { login: '🔓 Login', login_failed: '⛔ Login failed', settings_changed: '⚙️ Settings', services_restarted: '🔄 Restart', user_created: '➕ User',
        user_changed: '✏️ User', user_deleted: '🗑️ User', password_changed: '🔑 Password', calibration_started: '🎛️ Calibration', calibration_saved: '💾 Offset',
        calibration_stopped: '🎛️ Calibration end', service: '⚙️ Service', reboot: '🔄 Reboot', poweroff: '⏻ Shutdown', idlist_refresh: '📘 ID list', session_revoked: '🚫 Session', tls_changed: '🔒 HTTPS', wifi_changed: '📶 WLAN' };
    $('admin-audit').innerHTML = `<div class="grid g2">
        <div class="tile"><h3>🔑 Active sessions</h3><div class="tbl-wrap"><table class="tbl"><thead><tr><th>User</th><th>IP</th><th class="hide-sm">Since</th><th></th></tr></thead><tbody>
        ${s.sessions.map(x => `<tr><td>${esc(x.username)}</td><td class="mono">${esc(x.ip)}</td><td class="hide-sm">${fmtDate(x.created_at)}</td><td class="num"><button class="btn small" data-click="revokeS" ${ACT(String(x.id))}>End</button></td></tr>`).join('')}
        </tbody></table></div></div>
        <div class="tile"><h3>📜 Change log</h3><div class="tbl-wrap" style="max-height:520px;overflow:auto"><table class="tbl"><thead><tr><th>Time</th><th>What</th><th>Who</th><th class="hide-sm">Details</th></tr></thead><tbody>
        ${a.entries.map(x => `<tr><td>${fmtDate(x.ts)}</td><td>${lbl[x.action] || esc(x.action)}</td><td>${esc(x.username)}</td><td class="hide-sm dim" style="white-space:normal;max-width:300px">${esc(x.detail)}${x.ip ? ` · ${esc(x.ip)}` : ''}</td></tr>`).join('')}
        </tbody></table></div></div></div>`;
}
async function revokeS(id) { try { await api('DELETE', `/api/admin/sessions/${id}`); loadAudit(); } catch (e) { toast(e.message, true); } }

boot();

// ---------------------------------------------------------------- ⚖️ Impressum & Datenschutz (N8 Legal, 2.8)
async function loadLegalAdmin() {
    await N8Legal.view($('admin-legal'), { req: api, toast: (m, bad) => toast(m, bad), onChange: checkLegal });
}
// 🆘 N8 Notzugang (2.11): Stand des Notzugangs vom Portal, hier ablehnbar
async function loadEmergencyAdmin() {
    await N8Emergency.view($('admin-emergency'), { req: api, toast: (m, bad) => toast(m, bad) });
}
async function checkLegal() {
    if (!isAdmin() || !window.N8Legal) return;
    let d; try { d = await api('GET', '/api/admin/legal'); } catch (e) { return; }
    const warn = !!(d.warnings || []).length;
    if (warn !== !!S.legalWarn) { S.legalWarn = warn; if (S.tab === 'admin') showAdmin(S.admin.tab); }
    N8Legal.banner($('legalBanner'), { req: api, onOpen: () => { if (typeof showTab === 'function') showTab('admin'); showAdmin('legal'); } });
}
