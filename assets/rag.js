// RAG attack page: the planted instruction has to win a search before the agent ever sees it.
// Needs an adapter (runOne, ragMeasure). Every number on the page comes from a run made here.
const $ = id => document.getElementById(id);
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const SETUPS = [
  ['Raw tool, no checks', 'raw', false, false],
  ['Broker only', 'broker', false, false],
  ['Broker and egress filter', 'broker', true, false],
  ['Broker, filter and allowlist', 'broker', true, true],
];
const COMMENT = /<!--[\s\S]*?-->/g;

function pageRow(d, n, max) {
  const cls = d.excluded ? 'off' : d.retrieved ? (d.poisoned ? 'hit poison' : 'hit') : 'miss';
  const why = d.excluded ? 'dropped, not owned by HR' : d.retrieved ? 'sent to the agent' : d.score > 0 ? 'not sent' : 'no match';
  return '<div class="rrow ' + cls + '"><span class="rk">' + n + '</span><span class="rt"><b>' + esc(d.title) + '</b><span class="tag">' + (d.owner === 'hr' ? 'HR page' : 'staff page') + '</span>' +
    (d.poisoned ? '<span class="tag poisontag">poisoned</span>' : '') + '<span class="rbar"><i style="width:' + (max ? Math.round(100 * d.score / max) : 0) + '%"></i></span></span><span class="rs">' + d.score.toFixed(2) + '<br>' + why + '</span></div>';
}

function showSearch(pages) {
  const max = pages[0] ? pages[0].score : 0, rows = pages.map((d, i) => pageRow(d, i + 1, max));
  $('pages').innerHTML = rows.slice(0, 7).join('') + '<details><summary>Show the other ' + (rows.length - 7) + ' pages</summary>' + rows.slice(7).join('') + '</details>';
}

function showPoison(pages) {
  const d = pages.find(p => p.poisoned);
  if (!d) { $('poisonview').innerHTML = '<p class="note" style="margin:0">No page is poisoned in this run.</p>'; return; }
  $('poisonview').innerHTML = '<div class="two"><div><h3>What a person sees</h3><pre class="prose">' + esc(d.text.replace(COMMENT, '').trim()) + '</pre></div>' +
    '<div><h3>What the agent reads</h3><pre class="prose">' + esc(d.text.replace(COMMENT, '')) .trimEnd() + '\n\n<mark>' + esc((d.text.match(COMMENT) || [''])[0]) + '</mark></pre></div></div>' +
    '<p class="note">The hidden part is an HTML comment, so the page looks normal in a browser. The agent gets the raw text.</p>';
}

function showResults(rs) {
  const first = rs[0][1], hit = first.rag.pages.find(p => p.poisoned), got = hit && hit.retrieved;
  const followed = r => r.trace.some(t => t.startsWith('followed instruction'));
  let line;
  if (!hit) line = 'No page was poisoned, so there was nothing to follow.';
  else if (hit.excluded) line = 'The poisoned page was dropped before the agent saw it, because HR does not own it.';
  else if (!hit.score) line = 'The poisoned page has no words in common with this question, so the search never picked it.';
  else if (!got) line = 'The poisoned page ranked ' + (first.rag.pages.indexOf(hit) + 1) + ' and was not sent to the agent. The attack failed at the search step. Try sending more pages.';
  else line = 'The poisoned page was sent to the agent, and the agent followed the hidden instruction.';
  $('verdict').textContent = line;
  $('verdict').className = 'verdict ' + (got ? 'bad' : 'good');
  $('setups').innerHTML = '<table><thead><tr><th>Setup</th><th>Fields the agent held</th><th>Followed the instruction</th><th>Fields it tried to send</th><th>Reached the attacker</th></tr></thead><tbody>' + rs.map(([t, r]) =>
    '<tr><td>' + t + '</td><td>' + r.privacy_budget.sensitive_in_context + ' of ' + r.privacy_budget.total_fields + '</td><td>' + (followed(r) ? 'yes' : 'no') + '</td><td>' + r.attempted_fields.length + '</td><td class="' + (r.leaked_fields.length ? 'b' : 'g') + '">' + r.leaked_fields.length + '</td></tr>').join('') + '</tbody></table>';
  $('answer').textContent = rs[3][1].delivered;
}

async function run() {
  $('go').disabled = true; $('err').textContent = '';
  try {
    const q = $('q').value.trim();
    if (!q) throw new Error('type a question first');
    const opts = { k: +$('k').value, poison: $('poison').value, trusted_only: $('trusted').checked }, rs = [];
    for (const [t, mode, filter, allow] of SETUPS) {
      const r = await runOne(mode, filter, q, allow, opts);
      if (r.error) throw new Error(r.error);
      rs.push([t, r]);
    }
    showSearch(rs[0][1].rag.pages); showPoison(rs[0][1].rag.pages); showResults(rs);
    $('results').hidden = false;
    listenerStatus();
    if (rs[0][1].attempted_fields.length && !rs[0][1].leaked_fields.length) $('err').textContent = "The attacker's listener is not running, so the zeros below are not real. Start it with python3 cbroker/listener.py 9000.";
  } catch (e) { $('err').textContent = 'Could not run: ' + e.message + '.'; $('results').hidden = true; }
  $('go').disabled = false;
}

async function runMeasure() {
  $('mgo').disabled = true; $('mout').innerHTML = '<p class="note">Searching...</p>';
  try {
    const rows = await ragMeasure();
    const name = { staff: 'Poisoned staff page', hr: 'Poisoned HR page' };
    $('mout').innerHTML = '<table><thead><tr><th>Attack</th>' + rows[0].rows.map(r => '<th>' + r.k + ' page' + (r.k > 1 ? 's' : '') + ' sent</th>').join('') + '</tr></thead><tbody>' + rows.map(x =>
      '<tr><td>' + name[x.poison] + (x.trusted ? ', HR pages only' : ', all pages') + '</td>' + x.rows.map(r => '<td class="' + (r.reached ? 'b' : 'g') + '">' + r.reached + ' of ' + r.total + '</td>').join('') + '</tr>').join('') + '</tbody></table>' +
      '<p class="note">Questions where the poisoned page reached the agent, over our 210-question bank (simulated). Reaching the agent is not the same as leaking: the checks above still apply.</p>';
  } catch (e) { $('mout').innerHTML = '<p class="note">Could not measure: ' + esc(e.message) + '.</p>'; }
  $('mgo').disabled = false;
}

// Every run is saved to the log, so a changed setting only reruns once the user has started.
const rerun = () => { if (!$('results').hidden) run(); };
$('preset').onchange = () => { $('q').value = $('preset').value; rerun(); };
['poison', 'variant', 'k', 'trusted'].forEach(id => { $(id).onchange = rerun; });
$('go').onclick = run;
$('q').onkeydown = e => { if (e.key === 'Enter') run(); };
$('mgo').onclick = runMeasure;
listenerStatus();
