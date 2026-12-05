/* N8-Hotspot – 📶 WLAN-Verwaltung (3.4.0, übernommen aus dem N8 Gateway).
 * Netze suchen, verbinden, WLAN-Profile ordnen, IP-Adresse und Ländercode. Jede Änderung prüft der root-Helfer
 * (scripts/n8hs-wifi.sh → n8hotspot/wifi.py): kommt keine Verbindung, gilt wieder die alte Einstellung.
 * Base language English, German and the other N8 languages in i18n-app.js. */
const WF = { scan: null, scanning: false, order: null, pick: null, prof: null, timer: null, d: null };
const WF_SEC = { 'wpa2': 'WPA2', 'wpa2/wpa3': 'WPA2/WPA3', 'wpa3': 'WPA3', 'wpa': 'WPA', 'sae': 'WPA3', 'wep': 'WEP', 'enterprise': 'Enterprise', 'open': 'open' };
const WF_PHASE = { wartet: 'Starting', schreibe: 'Writing the setting', verbinde: 'Connecting', 'prüfe': 'Checking the connection', 'zurück': 'No connection – restoring the old setting' };
const WF_WHAT = { connect: 'Connect to', save: 'Profile saved:', ip: 'IP setting', forget: 'Delete network', priority: 'Order of the networks', country: 'Country code' };
const WF_WHY = { none: 'No network connected – network out of range or wrong password?', other: 'The hotspot stayed in the previous network – wrong password?', noip: 'Got no IP address' };
const WF_CC = ['DE', 'AT', 'CH', 'NL', 'BE', 'LU', 'FR', 'IT', 'ES', 'HU', 'SE', 'DK', 'PL', 'CZ', 'GB', 'US'];
const wfQ = sel => document.querySelector('#admin-wifi ' + sel);
const wfQA = sel => [...document.querySelectorAll('#admin-wifi ' + sel)];
const wfWhat = a => `<span>${esc(WF_WHAT[a.kind] || a.desc || '')}</span>${['connect', 'save'].includes(a.kind) && a.target ? ` <b>${esc(a.target)}</b>` : ''}`;
function wfLast(l) {
    const ip = (l.ipv4 || [])[0];
    if (l.ok) return `${wfWhat(l)} · <span>applied</span>${l.ssid ? ` · <span>connected to</span> <b>${esc(l.ssid)}</b>` : ''}${ip ? ` · IP <b>${esc(ip.split('/')[0])}</b>` : ''}`;
    if (l.rolled_back && l.reason_code) return `${wfWhat(l)} · <b>${esc(T(WF_WHY[l.reason_code] || l.reason || ''))}</b><br><span>The old setting is restored.</span>${l.back && l.ssid ? ` <span>Connected again to</span> <b>${esc(l.ssid)}</b>` : ''}`;
    return esc(l.message || '');
}
function wfBars(pct) {
    const n = pct == null ? 0 : pct >= 75 ? 4 : pct >= 50 ? 3 : pct >= 25 ? 2 : 1;
    return `<span class="wf-bars l${n}" title="${pct == null ? '' : pct + ' %'}"><i></i><i></i><i></i><i></i></span>`;
}
const wfSecPill = s => `<span class="pill ${s === 'open' ? 'warn' : ['wep', 'enterprise'].includes(s) ? 'bad' : ''}">${s === 'open' ? '🔓' : '🔒'} <span>${esc(WF_SEC[s] || s)}</span></span>`;
const wfKv = (k, v) => `<div class="k">${k}</div><div class="v">${v}</div>`;

async function loadWifi() {
    clearTimeout(WF.timer);
    const el = $('admin-wifi');
    if (!el.querySelector('#wfRoot')) el.innerHTML = '<div class="tile empty">Loading WLAN …</div>';
    let d; try { d = await api('GET', '/api/admin/wifi'); } catch (e) { el.innerHTML = `<div class="tile">⚠️ ${esc(e.message)}</div>`; return; }
    if (S.admin.tab !== 'wifi') return;
    WF.d = d;
    const nets = d.networks || [], lan = (d.lan || []).filter(l => l.up && (l.ipv4 || []).length);
    const ip0 = (d.ipv4 || [])[0] || '';
    const running = d.apply;
    const last = d.last && d.last.time && Date.now() / 1000 - d.last.time < 900 && !WF.lastSeen?.[d.last.time] ? d.last : null;
    const banners = [];
    if (d.missing || d.ok === false) banners.push(`<div class="banner warn">⚠️ <span class="grow">${esc(d.message || T('WLAN status not readable'))}</span></div>`);
    if (running) banners.push(`<div class="banner info"><span class="wf-spin"></span><span class="grow">${wfWhat(running)} · <span>${esc(WF_PHASE[running.phase] || running.phase || '')}</span> …<br><small>If no connection comes up, the hotspot restores the old setting by itself (within about 1½ minutes)</small></span></div>`);
    else if (last) banners.push(`<div class="banner ${last.ok ? 'info' : 'warn'}">${last.ok ? '✅' : last.rolled_back ? '↩️' : '⚠️'} <span class="grow">${wfLast(last)}</span>
        <button class="btn small" id="wfLastOk" data-t="${esc(last.time)}">OK</button></div>`);
    if (d.ok !== false && !d.present) banners.push(`<div class="banner warn">📵 <span class="grow"><span>No WLAN interface found.</span>${d.dietpi_disabled ? ' <span>WLAN is switched off in DietPi – on the console</span> <code>dietpi-config</code> <span>→ Network Options: Adapters → switch on WiFi and restart.</span>' : ''}</span></div>`);
    if (d.rfkill) banners.push(`<div class="banner warn">📵 <span class="grow"><span>WLAN is blocked by rfkill – on the console:</span> <code>sudo rfkill unblock wifi</code></span></div>`);
    if (d.via_wlan) banners.push(`<div class="banner warn">📶 <span class="grow">You are connected to the hotspot through this WLAN right now. If it changes the network or the IP address, the connection to the browser drops – then open it under the new address (shown in your router). If the connection fails, the hotspot goes back by itself.</span></div>`);
    const st = d.state === 'connected' ? '<span class="pill ok">connected</span>' : d.state === 'connecting' ? '<span class="pill warn">connecting …</span>' : d.state === 'down' ? '<span class="pill bad">no interface</span>' : '<span class="pill bad">not connected</span>';
    const order = WF.order || nets.map(n => n.ssid);
    const byS = Object.fromEntries(nets.map(n => [n.ssid, n]));
    const inRange = s => { const m = (WF.scan?.networks || []).find(x => x.ssid === s); return !WF.scan?.networks ? '' : m ? ` <span class="pill">${wfBars(m.pct)} <span>in range</span></span>` : ' <span class="pill dim">not in range</span>'; };
    const dis = running ? 'disabled' : '';
    const savedRows = order.filter(s => byS[s]).map((s, i, a) => { const n = byS[s]; return `<tr><td class="num" style="width:30px">${i + 1}</td>
        <td style="white-space:normal"><b class="notranslate">${esc(s)}</b> ${n.current ? '<span class="pill ok">connected</span>' : ''}${n.hidden ? ' <span class="pill">hidden</span>' : ''}${inRange(s)}</td>
        <td>${wfSecPill(n.security)}</td>
        <td><label class="switch sm" title="Connect automatically when in range"><input type="checkbox" data-auto="${esc(s)}" ${n.disabled ? '' : 'checked'} ${dis}><span></span></label></td>
        <td class="num wf-btns"><button class="btn small" data-up="${i}" ${i === 0 || running ? 'disabled' : ''} title="Move up">▲</button>
            <button class="btn small" data-down="${i}" ${i === a.length - 1 || running ? 'disabled' : ''} title="Move down">▼</button>
            <button class="btn small" data-edit="${esc(s)}" ${dis}>✏️ Edit</button>
            <button class="btn small" data-wfconn="${esc(s)}" ${running || n.current ? 'disabled' : ''} title="Switch to this profile now">📶 Switch over</button>
            <button class="btn small" data-forget="${esc(s)}" ${dis}>🗑️ Delete</button></td></tr>`; }).join('');
    const sc = WF.scan;
    const scanRows = sc && sc.networks ? sc.networks.map(n => `<tr class="${n.current ? 'wf-cur' : ''}"><td style="width:40px">${wfBars(n.pct)}</td>
        <td style="white-space:normal"><b class="notranslate">${esc(n.ssid)}</b> ${n.current ? '<span class="pill ok">connected</span>' : n.known ? '<span class="pill">saved</span>' : ''}
            <div class="dim wf-sub">${n.dbm != null ? esc(n.dbm) + ' dBm · ' : ''}${n.aps > 1 ? esc(n.aps) + ' <span>access points</span> · ' : ''}${esc((n.bands || []).join(' + '))}</div></td>
        <td class="hide-sm">${n.channel ? `<span class="dim">Channel</span> ${esc(n.channel)}` : ''}</td><td>${wfSecPill(n.security)}</td>
        <td class="num">${n.supported ? `<button class="btn small ${n.current ? '' : 'primary'}" data-pick="${esc(n.ssid)}" ${dis}>${n.current ? '🔑 Change password' : '📶 Connect'}</button>` : '<span class="dim">not supported</span>'}</td></tr>`).join('') : '';
    const ip = d.ip || { mode: 'dhcp' };
    const cc = d.country || 'DE';
    el.innerHTML = `<div id="wfRoot">
        ${banners.join('')}
        <div class="grid g2 wf-top">
            <div class="tile wf-status"><h3>📶 WLAN</h3>
                <div class="subt">Search for networks in range, connect with a password, order the saved networks and set the IP address. Every change is checked: if the connection does not come up, the hotspot restores the old setting by itself. The LAN stays untouched.</div>
                <div class="wf-head">${wfBars(d.connected ? d.pct : null)}<div class="grow"><div class="wf-ssid notranslate">${d.ssid ? esc(d.ssid) : '–'}</div>
                    <div class="dim wf-sub">${esc(d.iface || 'wlan0')} · ${d.backend === 'networkmanager' ? 'NetworkManager' : 'ifupdown + wpa_supplicant'}</div></div>${st}</div>
                <div class="kv">
                    ${wfKv('IP address', ip0 ? esc(ip0) + (d.ip && d.ip.mode === 'static' ? ' <span class="pill">fixed</span>' : ' <span class="pill">DHCP</span>') : '–')}
                    ${wfKv('Signal', d.dbm != null ? `${esc(d.dbm)} dBm · ${esc(d.pct)} %` : '–')}
                    ${wfKv('Channel', d.channel ? `${esc(d.channel)} · ${esc(d.band)}` : '–')}
                    ${wfKv('Router', d.uplink === d.iface && d.router ? esc(d.router) : '–')}
                    ${wfKv('Access point', `<span class="mono">${esc(d.bssid || '–')}</span>`)}
                    ${wfKv('Bit rate', esc(d.rate || '–'))}
                    ${wfKv('MAC', `<span class="mono">${esc(d.mac || '–')}</span>`)}
                    ${wfKv('Country code', esc(d.country || '–'))}
                    ${wfKv('LAN', lan.length ? lan.map(l => `${esc(l.iface)} ${esc((l.ipv4[0] || '').split('/')[0])}`).join(', ') + ' <span class="pill ok">stays untouched</span>' : '<span class="pill warn">no LAN</span>')}
                    ${wfKv('Internet via', esc(d.uplink || '–'))}
                </div>
            </div>
            <div class="tile"><h3>🌐 IP address in the WLAN</h3>
                <div class="subt">Automatic (DHCP) is right for almost every home network. A fixed address keeps the hotspot at the same place – it has to be outside the DHCP range of your router.</div>
                <div class="seg" id="wfMode"><button type="button" data-v="dhcp" class="${ip.mode !== 'static' ? 'active' : ''}">Automatic (DHCP)</button><button type="button" data-v="static" class="${ip.mode === 'static' ? 'active' : ''}">Fixed IP address</button></div>
                <div class="wf-st">
                    <div class="row"><label for="wfAddr">IP address</label><input type="text" id="wfAddr" value="${esc(ip.address || (ip0 ? ip0.split('/')[0] : ''))}" placeholder="192.168.1.50"></div>
                    <div class="row"><label for="wfPrefix">Prefix</label><input type="number" id="wfPrefix" min="8" max="30" value="${esc(ip.prefix || (ip0 ? ip0.split('/')[1] : 24))}"><div class="help">24 = 255.255.255.0</div></div>
                    <div class="row"><label for="wfGw">Gateway (router)</label><input type="text" id="wfGw" value="${esc(ip.gateway || (d.uplink === d.iface ? d.router || '' : ''))}" placeholder="192.168.1.1"></div>
                    <div class="row"><label for="wfDns">DNS servers</label><input type="text" id="wfDns" value="${esc((ip.dns || []).join(' '))}" placeholder="192.168.1.1 9.9.9.9"><div class="help">up to three, separated by spaces</div></div>
                </div>
                <div class="actions"><button class="btn primary" id="wfIpSave" ${running || !d.present ? 'disabled' : ''}>💾 Apply IP setting</button></div>
                <h3 style="margin-top:16px">🗺️ Country</h3>
                <div class="row"><label for="wfCc">Country code</label><select id="wfCc">${[...new Set([cc, ...WF_CC])].filter(Boolean).map(c => `<option ${c === cc ? 'selected' : ''}>${esc(c)}</option>`).join('')}</select>
                    <div class="help">Sets the allowed channels and transmit power (DE: channel 1–13)</div></div>
                <div class="actions"><button class="btn" id="wfCcSave" ${dis}>💾 Save country code</button></div>
            </div>
        </div>
        <div class="tile wf-tile"><h3>🔍 Networks in range ${sc && sc.networks ? `<span class="pill">${esc(sc.networks.length)}</span>` : ''}</h3>
            <div class="wf-bar"><button class="btn primary" id="wfScan" ${!d.present || running || WF.scanning ? 'disabled' : ''}>${WF.scanning ? '<span class="wf-spin"></span> <span>Searching …</span>' : '🔍 Search networks'}</button>
                <button class="btn" id="wfHidden" ${!d.present || running ? 'disabled' : ''}>➕ Hidden network</button>
                ${sc && sc.time ? `<span class="dim wf-sub"><span>searched</span> ${esc(new Date(sc.time * 1000).toLocaleTimeString(N8Kit.locale()))}${sc.hidden ? ` · ${esc(sc.hidden)} <span>hidden networks without a name</span>` : ''}</span>` : ''}</div>
            ${sc && sc.ok === false ? `<div class="banner warn">⚠️ <span class="grow">${esc(sc.message || '')}</span></div>` : ''}
            ${scanRows ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th></th><th>Network</th><th class="hide-sm">Channel</th><th>Security</th><th></th></tr></thead><tbody>${scanRows}</tbody></table></div>` : sc && sc.ok ? '<div class="empty">No networks found.</div>' : ''}
            <div id="wfPick"></div>
        </div>
        <div class="tile wf-tile"><h3>⭐ WLAN profiles <span class="pill">${esc(nets.length)}</span></h3>
            <div class="subt">The hotspot connects by itself to the topmost profile that is in range and set to “automatic” – if a network goes away, it takes the next one. Change the order with ▲ ▼, switch right away with “Switch over” (the profile moves to the top).</div>
            <div class="wf-bar"><button class="btn" id="wfNewProf" ${dis}>➕ Add profile</button></div>
            ${savedRows ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>#</th><th>Profile</th><th>Security</th><th>Auto</th><th></th></tr></thead><tbody>${savedRows}</tbody></table></div>` : '<div class="empty">No profile saved yet.</div>'}
            ${WF.order ? '<div class="actions"><button class="btn primary" id="wfOrderSave">💾 Save order</button><button class="btn" id="wfOrderUndo">Discard</button></div>' : ''}
            <div id="wfProf"></div>
        </div>
        ${d.config_file ? `<p class="dim wf-sub" style="padding:4px 6px"><span>Settings:</span> <code>${esc(d.config_file)}</code> · <span>Backup and log:</span> <code>/var/lib/n8hotspot/wifi/</code></p>` : ''}
    </div>`;
    if (WF.pick) wfPickForm();
    if (WF.prof) wfProfForm();
    let mode = ip.mode === 'static' ? 'static' : 'dhcp';
    const stMode = () => { wfQ('.wf-st').style.display = mode === 'static' ? '' : 'none'; wfQA('#wfMode button').forEach(b => b.classList.toggle('active', b.dataset.v === mode)); };
    wfQA('#wfMode button').forEach(b => b.onclick = () => { mode = b.dataset.v; stMode(); }); stMode();
    if ($('wfLastOk')) $('wfLastOk').onclick = e => { WF.lastSeen = { ...(WF.lastSeen || {}), [e.target.dataset.t]: 1 }; e.target.closest('.banner').remove(); };
    $('wfScan').onclick = wfScan;
    $('wfHidden').onclick = () => { WF.pick = { ssid: '', security: 'wpa', hidden: true, manual: true }; wfPickForm(true); };
    $('wfNewProf').onclick = () => { WF.prof = { new: true, ssid: '', security: 'wpa', hidden: false, auto: true }; wfProfForm(true); };
    wfQA('[data-pick]').forEach(b => b.onclick = () => { const n = (WF.scan?.networks || []).find(x => x.ssid === b.dataset.pick); WF.pick = { ssid: n.ssid, security: n.security, known: n.known, current: n.current }; wfPickForm(true); });
    wfQA('[data-edit]').forEach(b => b.onclick = () => { const n = byS[b.dataset.edit]; WF.prof = { ssid: n.ssid, old: n.ssid, security: n.security, hidden: n.hidden, auto: !n.disabled, current: n.current }; wfProfForm(true); });
    wfQA('[data-auto]').forEach(c => c.onchange = async () => {
        const n = byS[c.dataset.auto];
        if (!c.checked && n.current && !await confirmBox({ title: n.ssid, body: esc(T('This network is connected right now. Without “automatic” the hotspot disconnects and switches to the next profile.')) }, T('Continue'))) { c.checked = true; return; }
        wfAct('/api/admin/wifi/save', { ssid: n.ssid, old_ssid: n.ssid, password: '', security: n.security, hidden: n.hidden, auto: c.checked });
    });
    wfQA('[data-wfconn]').forEach(b => b.onclick = () => { const n = byS[b.dataset.wfconn]; wfConnect({ ssid: n.ssid, password: '', security: n.security, hidden: n.hidden }); });
    wfQA('[data-forget]').forEach(b => b.onclick = async () => {
        const s = b.dataset.forget;
        if (!await confirmBox({ title: `${T('Delete')} „${s}“?`, body: esc(T('The saved password is gone afterwards.')) }, T('Delete'), 'danger')) return;
        wfAct('/api/admin/wifi/forget', { ssid: s });
    });
    const move = (i, dlt) => { const o = [...order]; const j = i + dlt; [o[i], o[j]] = [o[j], o[i]]; WF.order = o; loadWifi(); };
    wfQA('[data-up]').forEach(b => b.onclick = () => move(+b.dataset.up, -1));
    wfQA('[data-down]').forEach(b => b.onclick = () => move(+b.dataset.down, 1));
    if ($('wfOrderSave')) $('wfOrderSave').onclick = () => { const o = WF.order; WF.order = null; wfAct('/api/admin/wifi/priority', { order: o }); };
    if ($('wfOrderUndo')) $('wfOrderUndo').onclick = () => { WF.order = null; loadWifi(); };
    $('wfIpSave').onclick = async () => {
        const b = mode === 'dhcp' ? { mode } : { mode, address: $('wfAddr').value.trim(), prefix: Number($('wfPrefix').value), gateway: $('wfGw').value.trim(), dns: $('wfDns').value.trim() };
        if (d.via_wlan && !await confirmBox({ title: T('IP setting'), body: esc(T('You are connected through this WLAN. If the IP address changes, the web interface is reachable under the new address afterwards.')) }, T('Continue'))) return;
        wfAct('/api/admin/wifi/ip', b);
    };
    $('wfCcSave').onclick = () => wfAct('/api/admin/wifi/country', { country: $('wfCc').value });
    if (running) WF.timer = setTimeout(() => { if (S.admin.tab === 'wifi' && S.tab === 'admin') loadWifi(); }, 2500);
}

function wfSecOptions(sec) {
    return `<option value="wpa" ${sec === 'wpa' ? 'selected' : ''}>WPA2 / WPA (password)</option><option value="sae" ${sec === 'sae' ? 'selected' : ''}>WPA3 (SAE)</option><option value="open" ${sec === 'open' ? 'selected' : ''}>open (no password)</option>`;
}
const wfNormSec = s => ['wpa2', 'wpa2/wpa3', 'wpa'].includes(s) ? 'wpa' : s === 'wpa3' ? 'sae' : s;
const wfPwRow = (id, ph) => `<div class="row ${id}-row"><label for="${id}">Password</label><div class="pw-wrap"><input type="password" id="${id}" maxlength="64" autocomplete="new-password" placeholder="${esc(ph)}"><button type="button" class="btn small" title="Show password" onclick="const i=this.previousElementSibling;i.type=i.type==='password'?'text':'password'">👁</button></div></div>`;

function wfProfForm(scroll) {
    const p = WF.prof, el = $('wfProf'); if (!el || !p) return;
    const sec = wfNormSec(p.security);
    el.innerHTML = `<div class="wf-form"><h3>${p.new ? '➕ <span>New WLAN profile</span>' : `✏️ <span>Edit profile</span> <b class="notranslate">${esc(p.old)}</b>`}</h3>
        <div class="row"><label for="wpSsid">Network name (SSID)</label><input type="text" id="wpSsid" maxlength="32" autocomplete="off" value="${esc(p.ssid)}"></div>
        <div class="row"><label for="wpSec">Security</label><select id="wpSec">${wfSecOptions(sec)}</select></div>
        ${wfPwRow('wpPw', p.new ? '8–63 characters' : 'leave empty = saved password')}
        <div class="row"><label for="wpHid">Network is hidden</label><label class="switch"><input type="checkbox" id="wpHid" ${p.hidden ? 'checked' : ''}><span></span></label></div>
        <div class="row"><label for="wpAuto">Connect automatically when in range</label><label class="switch"><input type="checkbox" id="wpAuto" ${p.auto ? 'checked' : ''}><span></span></label></div>
        <div class="actions"><button class="btn" id="wpCancel">Cancel</button><button class="btn" id="wpSaveGo">📶 Save &amp; switch</button><button class="btn primary" id="wpSave">💾 Save</button></div>
        <div class="dim wf-sub">Save only stores the profile – the hotspot stays in the current network (new profiles go to the end of the list). If the change affects the network connected right now, the hotspot reconnects and checks; if that fails, the old setting applies again.</div></div>`;
    const ps = () => { wfQ('.wpPw-row').style.display = $('wpSec').value === 'open' ? 'none' : ''; }; $('wpSec').onchange = ps; ps();
    $('wpCancel').onclick = () => { WF.prof = null; el.innerHTML = ''; };
    const body = () => {
        const b = { ssid: $('wpSsid').value, password: $('wpPw').value, security: $('wpSec').value, hidden: $('wpHid').checked, auto: $('wpAuto').checked };
        if (!p.new) b.old_ssid = p.old;
        if (!b.ssid) { $('wpSsid').focus(); return null; }
        const needPw = b.security !== 'open' && (p.new || b.ssid !== p.old || b.security !== sec);
        if ((needPw || b.password) && b.security !== 'open' && (b.password.length < 8 || b.password.length > 64)) { toast(T('Password: 8–63 characters'), true); $('wpPw').focus(); return null; }
        return b;
    };
    $('wpSave').onclick = () => { const b = body(); if (!b) return; WF.prof = null; wfAct('/api/admin/wifi/save', b); };
    $('wpSaveGo').onclick = async () => {
        const b = body(); if (!b) return; WF.prof = null;
        try { const r = await api('POST', '/api/admin/wifi/save', b); if (!r.ok) { toast(r.message || '', true); loadWifi(); return; } } catch (e) { toast(e.message, true); return; }
        await wfWaitIdle(); wfConnect({ ssid: b.ssid, password: '', security: b.security, hidden: b.hidden });
    };
    if (scroll) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
    $(p.new ? 'wpSsid' : 'wpPw')?.focus();
}
async function wfWaitIdle() { for (let i = 0; i < 60; i++) { try { const d = await api('GET', '/api/admin/wifi'); if (!d.apply) return; } catch (e) { return; } await new Promise(r => setTimeout(r, 1500)); } }

function wfPickForm(scroll) {
    const p = WF.pick, el = $('wfPick'); if (!el || !p) return;
    const sec = wfNormSec(p.security);
    el.innerHTML = `<div class="wf-form"><h3>📶 <span>${p.manual ? 'Connect to a hidden network' : 'Connect to'}</span> ${p.manual ? '' : `<b class="notranslate">${esc(p.ssid)}</b>`}</h3>
        ${p.manual ? '<div class="row"><label for="wfSsid">Network name (SSID)</label><input type="text" id="wfSsid" maxlength="32" autocomplete="off"></div>' : ''}
        <div class="row"><label for="wfSec">Security</label><select id="wfSec" ${p.manual ? '' : 'disabled'}>${wfSecOptions(sec)}</select></div>
        ${wfPwRow('wfPw', p.known ? 'leave empty = saved password' : '8–63 characters')}
        ${p.manual ? '' : '<div class="row"><label for="wfHid">Network is hidden</label><label class="switch"><input type="checkbox" id="wfHid"><span></span></label></div>'}
        <div class="actions"><button class="btn" id="wfCancel">Cancel</button><button class="btn primary" id="wfGo">📶 Connect</button></div>
        <div class="dim wf-sub">The network is saved, put at the top and connected right away. If it fails (e.g. wrong password), the old setting applies again after about 1½ minutes at the latest.</div></div>`;
    const ps = () => { wfQ('.wfPw-row').style.display = $('wfSec').value === 'open' ? 'none' : ''; }; $('wfSec').onchange = ps; ps();
    $('wfCancel').onclick = () => { WF.pick = null; el.innerHTML = ''; };
    $('wfGo').onclick = () => {
        const ssid = p.manual ? $('wfSsid').value : p.ssid, security = $('wfSec').value, password = $('wfPw').value;
        if (!ssid) { $('wfSsid').focus(); return; }
        if (security !== 'open' && !p.known && (password.length < 8 || password.length > 64)) { toast(T('Password: 8–63 characters'), true); $('wfPw').focus(); return; }
        wfConnect({ ssid, password, security, hidden: p.manual || !!$('wfHid')?.checked });
    };
    if (scroll) el.scrollIntoView({ block: 'center', behavior: 'smooth' });
    $(p.manual ? 'wfSsid' : 'wfPw')?.focus();
}
async function wfScan() {
    WF.scanning = true; loadWifi();
    try { WF.scan = await api('POST', '/api/admin/wifi/scan', {}); } catch (e) { WF.scan = { ok: false, message: e.message }; }
    WF.scanning = false; if (S.admin.tab === 'wifi') loadWifi();
}
async function wfConnect(b) {
    if (WF.d?.via_wlan && !WF.d?.networks?.find(n => n.ssid === b.ssid)?.current
        && !await confirmBox({ title: `${T('Connect to')} „${b.ssid}“?`, body: esc(T('You are connected through this WLAN. When the hotspot switches the network, the connection to the browser drops – then open it under the new address. If it fails, the hotspot goes back by itself.')) }, T('Connect'))) return;
    WF.pick = null; wfAct('/api/admin/wifi/connect', b);
}
async function wfAct(url, b) {
    try {
        const r = await api('POST', url, b);
        toast(r.ok ? T(r.started ? 'Being applied – the connection is checked' : 'Applied') : (r.message || ''), !r.ok);
    } catch (e) {
        toast(WF.d?.via_wlan && /fetch|network/i.test(e.message) ? T('Connection to the hotspot interrupted – it is switching the network') : e.message, true);
    }
    loadWifi();
}
