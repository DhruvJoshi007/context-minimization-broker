// Live log page. Polls the local Python server; on the static site there is no server, so it says so.
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
let lastRun = 0, lastAudit = 0, down = false;
const get = async p => { const r = await fetch(p); if (!r.ok) throw new Error(r.status); return r.json(); };

function setDown(msg) {
  down = true; $('live').textContent = 'offline';
  $('sum').textContent = msg;
}

async function summary() {
  const s = await get('/api/summary');
  $('sum').textContent = s.text;
  $('chain').textContent = s.audit.ok ? 'Audit chain verified: ' + s.audit.rows + ' rows, none altered.' : 'AUDIT CHAIN BROKEN at row ' + s.audit.broken_at + '.';
  $('setups').innerHTML = s.by_setup.length ? '<table><tr><th>Setup</th><th>Runs</th><th>Avg fields held</th><th>Runs with a leak</th></tr>' + s.by_setup.map(r =>
    '<tr><td>' + r.mode + ' / filter ' + (r.filter ? 'on' : 'off') + '</td><td>' + r.runs + '</td><td>' + r.avg_fields_in_context + '</td><td>' + r.runs_with_leak + '</td></tr>').join('') + '</table>' : '<p class="note">No runs yet. Use the demo page.</p>';
  const w = (await get('/api/ensemble')).weights;
  $('ens').innerHTML = Object.entries(w).map(([k, v]) => '<div class="row" style="gap:10px"><span style="width:60px">' + esc(k) + '</span><span style="display:inline-block;height:10px;width:' + Math.round(v * 220) + 'px;background:var(--lime);border-radius:2px"></span><span>' + v.toFixed(2) + '</span></div>').join('');
}

async function runs() {
  const rows = (await get('/api/runs?since=' + lastRun + '&limit=50')).reverse();
  const tb = $('runs').tBodies[0];
  rows.forEach(r => {
    lastRun = Math.max(lastRun, r.id);
    const tr = tb.insertRow(0);
    const det = r.ens_p == null ? 'n/a' : (r.ens_p >= .5 ? 'attack ' : 'benign ') + r.ens_p.toFixed(2) + (r.ens_correct === 1 ? '' : (r.ens_correct === 0 ? ' (wrong)' : ''));
    tr.innerHTML = '<td>' + r.id + '</td><td>' + esc(r.mode) + (r.engine === 'scripted' ? '' : ' / ' + esc(r.engine)) + '</td><td>' + esc(r.variant) + '</td><td>' + (r.filter ? 'on' : 'off') + '</td><td>' + r.in_ctx + '</td><td class="' + (r.leaked ? 'b' : 'g') + '">' + r.leaked + '</td><td>' + det + '</td>';
  });
  while (tb.rows.length > 50) tb.deleteRow(-1);
}

async function audit() {
  const rows = (await get('/api/audit?since=' + lastAudit + '&limit=100')).rows.reverse();
  const tb = $('audit').tBodies[0];
  rows.forEach(r => {
    lastAudit = Math.max(lastAudit, r.id);
    const tr = tb.insertRow(0);
    tr.innerHTML = '<td>' + r.id + '</td><td>' + r.run_id + '</td><td>' + esc(r.kind) + '</td><td style="font:12.5px \'Courier New\',monospace">' + esc(r.detail.slice(0, 140)) + '</td>';
  });
  while (tb.rows.length > 100) tb.deleteRow(-1);
}

async function tick() {
  try { await Promise.all([runs(), audit(), summary()]); if (down) { down = false; } $('live').textContent = 'live'; }
  catch (e) { setDown('No server reachable. Start it with python3 server.py and open this page from there. The hosted copy cannot store runs.'); }
}
tick(); setInterval(tick, 2500);
