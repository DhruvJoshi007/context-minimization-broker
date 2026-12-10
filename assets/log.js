// Live log page. Polls the local Python server; on the static site it reads the runs kept in this browser instead.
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
    '<tr><td>' + r.mode + ' / filter ' + (r.filter ? 'on' : 'off') + ' / allowlist ' + (r.allowlist ? 'on' : 'off') + '</td><td>' + r.runs + '</td><td>' + r.avg_fields_in_context + '</td><td>' + r.runs_with_leak + '</td></tr>').join('') + '</table>' : '<p class="note">No runs yet. Use the Try it page.</p>';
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
    tr.innerHTML = '<td>' + r.id + '</td><td>' + esc(r.mode) + (r.engine === 'scripted' ? '' : ' / ' + esc(r.engine)) + '</td><td>' + esc(r.variant) + '</td><td>' + (r.filter ? 'on' : 'off') + '</td><td>' + (r.allowlist ? 'on' : 'off') + '</td><td>' + r.in_ctx + '</td><td class="' + (r.leaked ? 'b' : 'g') + '">' + r.leaked + '</td><td>' + det + '</td>';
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

// No server: build the same tables from the runs saved in this browser by the Try it page.
let samples = null; // the recorded test runs, shown until this browser has runs of its own
function localView() {
  let rows = RunLog.all();
  const mine = rows.length > 0;
  if (!mine && samples === null) { samples = []; fetch('assets/test_runs.json').then(r => r.json()).then(j => { samples = j.map(r => ({ id: r.run, mode: r.broker ? 'broker' : 'raw', variant: r.page, filter: r.filter, allowlist: r.allowlist, in_ctx: r.held, leaked: r.leaked, audit: [{ decision: r.refused ? 'deny' : 'allow', question: r.question, role: r.role, fields_given: r.held }] })); localView(); }).catch(() => {}); }
  if (!mine) rows = samples || [];
  $('live').textContent = mine ? 'this browser' : 'recorded';
  const leaks = rows.filter(r => r.leaked).length;
  $('sum').textContent = rows.length ? rows.length + (mine ? ' run(s) saved in this browser, ' : ' test runs we recorded, ') + leaks + ' with a leak. Simulated data.' + (mine ? '' : ' Yours will show here once you ask something.') : 'No runs yet. Ask something on the Try it page.';
  $('chain').textContent = 'The hash-chained audit table and the learned detector need the local Python server. Here the broker decisions are listed as they were made.';
  const by = {};
  rows.forEach(r => { const k = r.mode + ' / filter ' + (r.filter ? 'on' : 'off') + ' / allowlist ' + (r.allowlist ? 'on' : 'off'); (by[k] = by[k] || []).push(r); });
  $('setups').innerHTML = rows.length ? '<table><tr><th>Setup</th><th>Runs</th><th>Avg fields held</th><th>Runs with a leak</th></tr>' + Object.entries(by).map(([k, v]) =>
    '<tr><td>' + k + '</td><td>' + v.length + '</td><td>' + (v.reduce((a, r) => a + r.in_ctx, 0) / v.length).toFixed(1) + '</td><td>' + v.filter(r => r.leaked).length + '</td></tr>').join('') + '</table>' : '<p class="note">No runs yet.</p>';
  $('ens').innerHTML = '<p class="note">Needs the local server.</p>';
  const rt = $('runs').tBodies[0], at = $('audit').tBodies[0];
  rt.innerHTML = rows.slice(-50).reverse().map(r => '<tr><td>' + r.id + '</td><td>' + esc(r.mode) + '</td><td>' + esc(r.variant) + '</td><td>' + (r.filter ? 'on' : 'off') + '</td><td>' + (r.allowlist ? 'on' : 'off') + '</td><td>' + r.in_ctx + '</td><td class="' + (r.leaked ? 'b' : 'g') + '">' + r.leaked + '</td><td>n/a</td></tr>').join('');
  at.innerHTML = rows.slice(-30).reverse().flatMap(r => (r.audit || []).map(a => '<tr><td></td><td>' + r.id + '</td><td>' + esc(a.decision || '') + '</td><td style="font:12.5px \'Courier New\',monospace">' + esc(JSON.stringify(a).slice(0, 140)) + '</td></tr>')).join('');
}

async function tick() {
  try { await Promise.all([runs(), audit(), summary()]); down = false; $('live').textContent = 'live'; }
  catch (e) { down = true; localView(); }
}
document.addEventListener('runlogged', () => { if (down) localView(); });
window.addEventListener('storage', () => { if (down) localView(); });
tick(); setInterval(tick, 2500);

// Export and clear. Clearing only applies to runs kept in this browser; the server database is not touched.
$('dl').onclick = async () => {
  let rows; try { rows = await get('/api/runs?since=0&limit=500'); } catch (e) { rows = RunLog.all(); }
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(rows, null, 2)], { type: 'application/json' }));
  a.download = 'broker-runs.json'; a.click(); URL.revokeObjectURL(a.href);
};
$('clrlog').onclick = () => { if (down) { if (confirm('Delete the runs saved in this browser?')) { RunLog.clear(); localView(); } } else alert('These runs are in the server database. Delete runs.db to reset it.'); };
