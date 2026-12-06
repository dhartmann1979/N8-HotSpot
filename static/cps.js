/* N8-Hotspot – 📟 CPS & operating mode (3.6.0).
 * Switch between amateur radio and PMR446, frequency plans (built in, own CSV/CHIRP), RepeaterMap import with a
 * check for repeaters on the hotspot frequency, and CPS profiles: save, load (with a preview) and preset.
 * Rules (what the hardware can do) live in n8hotspot/bandplan.py. Base language English, German in i18n-app.js.
 * CSP: no inline handlers – data-click / data-change with ACT(...). */
const CP = { d: null, plan: null, rep: null, radius: 50, dmr: false, busy: false };
const cpQ = sel => document.querySelector('#admin-cps ' + sel);
const cpMhz = hz => hz ? (hz % 1000 ? (hz / 1e6).toFixed(5) : (hz / 1e6).toFixed(4)) : '–';
const cpModeLabel = id => ({ afu: 'Amateur radio', pmr446: 'PMR446' })[id] || id;

async function loadCps() {
    const el = $('admin-cps');
    if (!el.querySelector('#cpRoot')) el.innerHTML = '<div class="tile empty">Loading …</div>';
    try { CP.d = await api('GET', '/api/admin/cps'); } catch (e) { el.innerHTML = `<div class="tile">⚠️ ${esc(e.message)}</div>`; return; }
    if (!CP.plan || !CP.d.plans.some(p => p.id === CP.plan)) CP.plan = CP.d.band.mode === 'pmr446' ? 'pmr446' : 'afu70';
    cpRender();
    if (CP.d.repeaters.count) cpLoadRepeaters();
}
function cpSet(d) { CP.d = { ...CP.d, ...d }; if (d.restart_needed !== undefined) setRestart(d.restart_needed); cpRender(); }

function cpRender() {
    const d = CP.d, b = d.band, el = $('admin-cps');
    const mode = b.modes.find(m => m.id === b.mode) || b.modes[0];
    const probs = b.problems.length ? `<div class="banner warn">⚠️ <span class="grow"><b>The current settings do not fit the operating mode:</b> ${b.problems.map(p => `<span>${esc(T(p))}</span>`).join(' · ')}</span></div>` : '';
    const conf = d.repeaters.conflicts.length ? `<div class="banner warn">📡 <span class="grow"><b>Repeaters on your hotspot frequency</b> · <span>RepeaterMap, within 100 km</span>: ${d.repeaters.conflicts.slice(0, 5).map(r => `<b class="notranslate">${esc(r.call)}</b> ${esc(r.qth)}${r.distance_km != null ? ` (${esc(r.distance_km)} km)` : ''} – <span>${esc(r.hit.map(h => T(h)).join(' + '))}</span>`).join(' · ')}. <span>Choose another frequency so you do not disturb them.</span></span></div>` : '';
    const modeCards = b.modes.map(m => `<button type="button" class="cp-mode ${m.id === b.mode ? 'on' : ''}" data-click="cpMode" ${ACT(m.id)} ${m.id === b.mode ? 'aria-pressed="true"' : ''}>
            <span class="cp-ico">${m.icon}</span><b>${esc(m.label)}</b><span class="dim">${esc(m.text)}</span>
            ${m.id === b.mode ? '<span class="pill ok">active</span>' : `<span class="pill">switch</span>`}</button>`).join('')
        + b.unsupported.map(u => `<div class="cp-mode off" title="${esc(T(u.reason))}"><span class="cp-ico">${u.icon}</span><b>${esc(u.label)}</b><span class="dim">${esc(u.reason)}</span><span class="pill bad">not with this hardware</span></div>`).join('');
    const pmrSel = b.mode === 'pmr446' ? `<label class="cp-inline"><span>PMR446 channel</span> <select data-change="cpPmrChannel" ${ACT('@this')}>${Array.from({ length: 16 }, (_, i) => `<option value="${i + 1}" ${b.pmr_channel === i + 1 ? 'selected' : ''}>K${i + 1} · ${cpMhz(446006250 + i * 12500)} MHz</option>`).join('')}</select></label>` : '';
    const power = b.power_mw != null ? `${b.power_mw < 1 ? b.power_mw.toFixed(2) : Math.round(b.power_mw)} mW <span class="dim">(${esc(b.rf_level)} %, <span>the board can at most about</span> ${Math.round(b.max_mw)} mW)</span>` : '<span class="dim">set by the external radio</span>';
    const limit = mode.limit_mw ? `<span class="pill ${b.power_mw != null && b.power_mw <= mode.limit_mw ? 'ok' : 'warn'}"><span>limit</span> ${mode.limit_mw} mW</span>` : '<span class="pill">no limit</span>';
    const plan = d.plans.find(p => p.id === CP.plan) || d.plans[0];
    const planOpts = d.plans.map(p => `<option value="${esc(p.id)}" ${p.id === plan.id ? 'selected' : ''}>${p.builtin ? '📘' : '📗'} ${esc(p.builtin ? T(p.name) : p.name)} (${p.channels.length})</option>`).join('');
    const chanRows = plan.channels.map((c, i) => `<tr class="${c.active ? 'wf-cur' : ''}"><td style="white-space:normal"><b class="notranslate">${esc(c.name)}</b>${c.note ? `<div class="dim wf-sub">${esc(c.note)}</div>` : ''}</td>
        <td class="mono">${cpMhz(c.rx)}</td><td class="mono hide-sm">${c.tx !== c.rx ? cpMhz(c.tx) : '<span class="dim">simplex</span>'}</td><td class="num hide-sm">${esc(c.cc)}</td>
        <td class="num">${c.active ? '<span class="pill ok">in use</span>' : c.why_not ? `<span class="pill dim" title="${esc(T(c.why_not))}">not allowed</span>` : `<button class="btn small primary" data-click="cpUseChannel" ${ACT(plan.id, i)}>Use</button>`}</td></tr>`).join('');
    const segs = d.segments.map(s => `<tr><td>${esc(s.band)}</td><td class="mono">${cpMhz(s.from)} – ${cpMhz(s.to)}</td><td style="white-space:normal">${esc(s.use)}</td>
        <td><span class="pill ${({ hotspot: 'ok', pmr446: 'ok', banned: 'bad', unsupported: 'bad', repeater: 'warn' })[s.kind] || ''}">${esc(({ hotspot: 'hotspot ok', pmr446: 'PMR446 mode', banned: 'refused', unsupported: 'not possible', repeater: 'repeaters', 'no gateway': 'no gateway' })[s.kind] || s.kind)}</span></td></tr>`).join('');
    const rp = d.repeaters;
    const profRows = d.profiles.map(p => `<tr><td><b class="notranslate">${esc(p.name)}</b><div class="dim wf-sub">${fmtDate(p.created)}${p.by ? ' · ' + esc(p.by) : ''}</div></td>
        <td><span class="pill">${esc(cpModeLabel(p.band_mode))}</span></td><td class="hide-sm notranslate">${esc(p.callsign)}</td><td class="mono hide-sm">${cpMhz(p.rx_freq)}</td>
        <td class="num wf-btns"><button class="btn small primary" data-click="cpProfileLoad" ${ACT(p.name)}>📥 Apply profile</button>
            <a class="btn small" href="/api/admin/cps/profiles/download?name=${encodeURIComponent(p.name)}" download>⬇️ File</a>
            <button class="btn small" data-click="cpProfileDelete" ${ACT(p.name)}>🗑️</button></td></tr>`).join('');
    el.innerHTML = `<div id="cpRoot">${probs}${conf}
        <div class="tile cp-tile"><h3>📶 Operating mode</h3>
            <div class="subt">Amateur radio has no limits beyond what the hardware can do. In PMR446 the hotspot only accepts DMR446 channels 1–16, simplex and at most 500 mW – also the radio service checks this before the frequency goes to the modem.</div>
            <div class="cp-modes">${modeCards}</div>
            <div class="kv cp-kv">
                <div class="k">Frequency</div><div class="v"><b class="mono">${cpMhz(b.rx_freq)} MHz</b>${b.duplex ? ` / <span class="mono">${cpMhz(b.tx_freq)}</span> <span class="pill">duplex</span>` : ' <span class="pill">simplex</span>'} ${pmrSel}</div>
                <div class="k">Transmit power</div><div class="v">${power} ${limit}</div>
                <div class="k">Board</div><div class="v">${b.adf7021 ? '<span class="pill ok">ADF7021 hotspot board</span>' : '<span class="pill warn">repeater board / other</span>'} <span class="dim">${esc(b.preset || '')}</span></div>
            </div>
            <p class="dim cp-legal">⚖️ PMR446 in Germany: general assignment of the Bundesnetzagentur. Check yourself whether your use is covered (fixed station, antenna, connection to a network) – N8-HotSpot only enforces the technical limits.</p>
        </div>

        <div class="tile cp-tile"><h3>🗺️ Band and frequency plans</h3>
            <div class="subt">Pick a channel and the hotspot takes over frequency and color code. Channels the operating mode or the hardware does not allow are greyed out. Import your own plan as CSV (Name;RX MHz;TX MHz;CC;TS – RX/TX as the hotspot sees them) or a CHIRP export.</div>
            <div class="wf-bar"><select data-change="cpPlan" ${ACT('@this')} class="cp-plan">${planOpts}</select>
                ${plan.builtin ? '' : `<button class="btn small" data-click="cpPlanDelete" ${ACT(plan.id)}>🗑️ Delete plan</button>`}</div>
            ${plan.note || plan.source ? `<div class="dim wf-sub">${esc(T(plan.note || ''))}${plan.source ? ` <span>Source:</span> ${esc(T(plan.source))}` : ''}</div>` : ''}
            <div class="tbl-wrap cp-scroll"><table class="tbl"><thead><tr><th>Channel</th><th>RX</th><th class="hide-sm">TX</th><th class="num hide-sm">CC</th><th></th></tr></thead><tbody>${chanRows}</tbody></table></div>
            <div class="wf-form cp-form"><b>📥 Import a frequency plan</b>
                <div class="wf-bar"><input id="cpPlanName" placeholder="${esc(T('Name of the plan'))}" maxlength="40">
                <label class="btn small">📄 <span>Choose CSV file</span><input type="file" accept=".csv,.txt,text/csv" hidden data-change="cpPlanFile" ${ACT('@this')}></label></div></div>
            <details class="cp-seg"><summary>📊 Band plan overview (2 m, 70 cm, PMR446, Freenet)</summary>
                <div class="tbl-wrap"><table class="tbl"><thead><tr><th>Band</th><th>MHz</th><th>Use</th><th></th></tr></thead><tbody>${segs}</tbody></table></div>
                <div class="dim wf-sub">After the DARC band plans (2 m, 70 cm 05/2025) – binding is the current band plan. The modem firmware refuses the satellite segments.</div></details>
        </div>

        <div class="tile cp-tile"><h3>📡 RepeaterMap</h3>
            <div class="subt">Repeaters from repeatermap.de: which ones are near you, and a warning when one of them uses your hotspot frequency. Distances from the position under Settings → Station.</div>
            <div class="wf-bar">${rp.count ? `<span class="pill ok">${esc(rp.count)} <span>repeaters</span></span> <span class="dim">${esc(rp.source)} · ${fmtDate(rp.updated)}</span>` : '<span class="pill">not loaded yet</span>'}</div>
            <div class="wf-bar"><button class="btn small primary" data-click="cpRepFetch" ${ACT('@this')}>🌐 Load from repeatermap.de</button>
                <label class="btn small">📄 <span>Import file (JSON)</span><input type="file" accept=".json,application/json" hidden data-change="cpRepFile" ${ACT('@this')}></label>
                ${rp.count ? `<button class="btn small" data-click="cpRepClear">🗑️ Remove</button>` : ''}</div>
            <div id="cpRep">${rp.count ? '<div class="empty">Loading …</div>' : ''}</div>
        </div>

        <div class="tile cp-tile"><h3>💾 CPS profiles</h3>
            <div class="subt">Save all settings and your own frequency plans as a file (.n8cps), load them again – also into a new image with the N8 Image-Builder – or keep basic settings on the hotspot to switch with one click. Before loading you see what changes.</div>
            <div class="wf-bar"><a class="btn small primary" id="cpExport" href="/api/admin/cps/export" download>⬇️ Save profile as file</a>
                <label class="cp-inline"><input type="checkbox" id="cpSecrets" data-change="cpSecrets" ${ACT('@checked')}> <span>with passwords</span></label>
                <label class="btn small">📤 <span>Load profile file</span><input type="file" accept=".n8cps,.json" hidden data-change="cpProfileFile" ${ACT('@this')}></label></div>
            <div class="wf-bar"><input id="cpProfName" placeholder="${esc(T('e.g. Home AFU or PMR446 field day'))}" maxlength="40">
                <button class="btn small" data-click="cpProfileSave">💾 Keep current settings as profile</button></div>
            ${d.profiles.length ? `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>Profile</th><th>Mode</th><th class="hide-sm">Callsign</th><th class="hide-sm">Frequency</th><th></th></tr></thead><tbody>${profRows}</tbody></table></div>` : '<div class="empty">No profile on the hotspot yet.</div>'}
        </div></div>`;
    cpRepRender();
}

async function cpRun(fn, okMsg) {
    if (CP.busy) return; CP.busy = true;
    try { const r = await fn(); if (r) cpSet(r); if (okMsg) toast(T(okMsg)); return r; }
    catch (e) { toast(T(e.message), true); }
    finally { CP.busy = false; }
}
async function cpMode(mode) {
    if (mode === CP.d.band.mode) return;
    const pmr = mode === 'pmr446';
    const ok = await confirmBox({ title: pmr ? T('Switch to PMR446?') : T('Back to amateur radio?'),
        body: esc(T(pmr ? 'The hotspot goes to DMR446 channel 1 (or the one you pick), simplex, and reports 0 W. Your amateur radio frequencies are remembered and come back when you switch back.'
                       : 'The remembered amateur radio frequency, duplex and power come back.')) }, T('Switch'));
    if (!ok) return;
    const r = await cpRun(() => api('POST', '/api/admin/cps/mode', { mode }), pmr ? 'PMR446 active' : 'Amateur radio active');
    if (r) { CP.plan = pmr ? 'pmr446' : 'afu70'; cpRender(); }
}
function cpPmrChannel(sel) { cpRun(() => api('POST', '/api/admin/cps/mode', { mode: 'pmr446', channel: Number(sel.value) }), 'Channel set'); }
function cpPlan(sel) { CP.plan = sel.value; cpRender(); }
function cpUseChannel(plan, i) { cpRun(() => api('POST', '/api/admin/cps/channel', { plan, index: i }), 'Channel set'); }
async function cpPlanDelete(id) {
    if (!await confirmBox({ title: T('Delete plan?'), body: '' }, T('Delete'), 'danger')) return;
    CP.plan = null; await cpRun(() => api('POST', '/api/admin/cps/plan/delete', { id }), 'Deleted');
}
function cpReadFile(input, max) {
    const f = input.files && input.files[0]; input.value = '';
    if (!f) return Promise.resolve(null);
    if (f.size > max) { toast(T('The file is too big.'), true); return Promise.resolve(null); }
    return f.text().then(text => ({ name: f.name, text }));
}
async function cpPlanFile(input) {
    const f = await cpReadFile(input, 1024 * 1024); if (!f) return;
    const name = (cpQ('#cpPlanName').value || f.name.replace(/\.[^.]+$/, '')).slice(0, 40);
    const r = await cpRun(() => api('POST', '/api/admin/cps/plan/import', { name, text: f.text, source: f.name }));
    if (r) { CP.plan = r.id; cpRender(); toast(`${T('Plan imported')}: ${r.channels} ${T('channels')}`); }
}

// RepeaterMap
async function cpRepFetch(btn) {
    btn.disabled = true; btn.textContent = T('Loading …');
    const r = await cpRun(() => api('POST', '/api/admin/cps/repeaters/fetch', {}));
    if (r) { toast(`${r.count} ${T('repeaters')}`); cpLoadRepeaters(); }
    else { btn.disabled = false; btn.textContent = '🌐 ' + T('Load from repeatermap.de'); }
}
async function cpRepFile(input) {
    const f = await cpReadFile(input, 40 * 1024 * 1024); if (!f) return;
    let data; try { data = JSON.parse(f.text); } catch (e) { toast(T('This is not a JSON file.'), true); return; }
    const rows = Array.isArray(data) ? data : data && data.relais;
    if (!Array.isArray(rows)) { toast(T('Not a RepeaterMap file (expected a list “relais”).'), true); return; }
    // only what the hotspot uses – keeps the upload small even for the whole map
    const slim = rows.map(r => ({ call: r.call, qth: r.qth, locator: r.locator, mode: r.mode, rx: r.rx, tx: r.tx, lat: r.lat, lon: r.lon }));
    const r = await cpRun(() => api('POST', '/api/admin/cps/repeaters/import', { data: { relais: slim }, file: f.name }));
    if (r) { toast(`${r.count} ${T('repeaters')}`); cpLoadRepeaters(); }
}
async function cpRepClear() {
    if (!await confirmBox({ title: T('Remove the RepeaterMap data?'), body: '' }, T('Remove'), 'danger')) return;
    CP.rep = null; await cpRun(() => api('POST', '/api/admin/cps/repeaters/clear', {}));
}
async function cpLoadRepeaters() {
    try { CP.rep = await api('GET', `/api/admin/cps/repeaters?radius=${CP.radius}&dmr=${CP.dmr ? 1 : 0}`); } catch (e) { CP.rep = { error: e.message }; }
    cpRepRender();
}
function cpRadius(sel) { CP.radius = Number(sel.value); cpLoadRepeaters(); }
function cpDmrOnly(on) { CP.dmr = on; cpLoadRepeaters(); }
function cpRepRender() {
    const box = cpQ('#cpRep'); if (!box || !CP.d.repeaters.count) return;
    const r = CP.rep; if (!r) return;
    if (r.error) { box.innerHTML = `<div class="empty">⚠️ ${esc(r.error)}</div>`; return; }
    const hz = CP.d.band.rx_freq;
    const rows = r.rows.map(x => { const hit = Math.abs(x.tx - hz) < 12500 || Math.abs(x.rx - hz) < 12500;
        return `<tr class="${hit ? 'cp-hit' : ''}"><td><b class="notranslate">${esc(x.call)}</b><div class="dim wf-sub">${esc(x.qth)} ${x.locator ? '· ' + esc(x.locator) : ''}</div></td>
        <td class="mono">${cpMhz(x.tx)}</td><td class="mono hide-sm">${cpMhz(x.rx)}</td><td class="hide-sm">${esc(x.mode)}</td>
        <td class="num">${x.distance_km != null ? esc(x.distance_km) + ' km' : '–'}</td><td>${hit ? '<span class="pill bad">your frequency</span>' : x.hw ? '' : '<span class="pill dim">other band</span>'}</td></tr>`; }).join('');
    box.innerHTML = `<div class="wf-bar"><label class="cp-inline"><span>Radius</span> <select data-change="cpRadius" ${ACT('@this')}>${[10, 25, 50, 100, 250].map(k => `<option value="${k}" ${k === CP.radius ? 'selected' : ''}>${k} km</option>`).join('')}</select></label>
        <label class="cp-inline"><input type="checkbox" data-change="cpDmrOnly" ${ACT('@checked')} ${CP.dmr ? 'checked' : ''}> <span>DMR only</span></label>
        ${r.has_position ? '' : '<span class="pill warn">no position set – Settings → Station</span>'}</div>
        ${r.rows.length ? `<div class="tbl-wrap cp-scroll"><table class="tbl"><thead><tr><th>Repeater</th><th>Output</th><th class="hide-sm">Input</th><th class="hide-sm">Mode</th><th class="num">Distance</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>`
                      : '<div class="empty">No repeater in this radius.</div>'}`;
}

// profiles
function cpSecrets(on) { cpQ('#cpExport').href = '/api/admin/cps/export' + (on ? '?secrets=1' : ''); }
function cpPreviewHtml(p) {
    const val = (r, v) => r.key === 'band.mode' ? esc(T(cpModeLabel(v))) : r.kind === 'freq' ? cpMhz(v) + ' MHz' : typeof v === 'boolean' ? (v ? '✓' : '–') : esc(v === '' || v == null ? '–' : v);
    const rows = p.changes.map(r => `<tr${r.error ? ' class="cp-hit"' : ''}><td>${esc(T(r.label))}</td><td class="dim">${val(r, r.old)}</td><td><b>${val(r, r.new)}</b>${r.error ? `<div class="dim">${esc(T(r.error))}</div>` : ''}</td></tr>`).join('');
    return `<div class="kv"><div class="k">Profile</div><div class="v"><b class="notranslate">${esc(p.name)}</b> <span class="dim">${esc(p.app || '')}${p.created ? ' · ' + fmtDate(p.created) : ''}</span></div>
            <div class="k">Mode</div><div class="v"><span class="pill">${esc(cpModeLabel(p.band_mode))}</span> ${p.secrets ? '<span class="pill warn">contains passwords</span>' : '<span class="pill">without passwords – yours stay</span>'}</div>
            ${p.plans.length ? `<div class="k">Plans</div><div class="v">${p.plans.map(x => `${esc(x.name)} (${esc(x.channels)})`).join(', ')}</div>` : ''}</div>
        ${p.problems.length ? `<div class="banner warn">⚠️ <span class="grow">${p.problems.map(x => esc(T(x))).join(' · ')}</span></div>` : ''}
        ${p.changes.length ? `<div class="tbl-wrap cp-scroll"><table class="tbl"><thead><tr><th>Setting</th><th>now</th><th>from the profile</th></tr></thead><tbody>${rows}</tbody></table></div>` : '<div class="empty">The profile has the same settings as the hotspot.</div>'}
        ${p.unknown.length ? `<div class="dim wf-sub"><span>Ignored (unknown here):</span> ${esc(p.unknown.join(', '))}</div>` : ''}`;
}
function cpPreviewModal(p, onApply) {
    const blocked = p.problems.length || p.changes.some(r => r.error);
    modal(`<h2>📥 <span>Load profile?</span></h2>${cpPreviewHtml(p)}
        <div class="actions"><button class="btn" data-click="closeModal">Cancel</button>
        <button class="btn primary" id="cpApplyBtn" ${blocked ? 'disabled' : ''}>Load profile</button></div>`);
    $('cpApplyBtn').onclick = () => { closeModal(); onApply(); };
}
async function cpProfileFile(input) {
    const f = await cpReadFile(input, 2 * 1024 * 1024); if (!f) return;
    let profile; try { profile = JSON.parse(f.text); } catch (e) { toast(T('This is not an N8-HotSpot CPS profile (.n8cps).'), true); return; }
    let p; try { p = await api('POST', '/api/admin/cps/preview', { profile }); } catch (e) { toast(T(e.message), true); return; }
    cpPreviewModal(p, () => cpRun(() => api('POST', '/api/admin/cps/apply', { profile }), 'Profile loaded'));
}
async function cpProfileLoad(name) {
    let p; try { p = await api('POST', '/api/admin/cps/profiles/preview', { name }); } catch (e) { toast(T(e.message), true); return; }
    cpPreviewModal(p, () => cpRun(() => api('POST', '/api/admin/cps/profiles/apply', { name }), 'Profile loaded'));
}
async function cpProfileSave() {
    const name = cpQ('#cpProfName').value.trim();
    if (!name) { toast(T('Please enter a name for the profile.'), true); cpQ('#cpProfName').focus(); return; }
    if (CP.d.profiles.some(p => p.name.toLowerCase() === name.toLowerCase()) &&
        !await confirmBox({ title: T('Overwrite profile?'), body: esc(name) }, T('Overwrite'))) return;
    await cpRun(() => api('POST', '/api/admin/cps/profiles/save', { name, secrets: true }), 'Profile saved');
}
async function cpProfileDelete(name) {
    if (!await confirmBox({ title: T('Delete profile?'), body: esc(name) }, T('Delete'), 'danger')) return;
    await cpRun(() => api('POST', '/api/admin/cps/profiles/delete', { name }), 'Deleted');
}
