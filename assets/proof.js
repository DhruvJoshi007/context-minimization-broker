// Proof page: runs one question four ways, animates each run as a pipeline from the real run data, then lists the evidence.
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
const LANES = [
  { k: 'a', title: 'Without the broker', sub: 'raw tool, filter off', mode: 'raw', filter: false, allow: false },
  { k: 'b', title: 'Broker only', sub: 'filter off, allowlist off', mode: 'broker', filter: false, allow: false },
  { k: 'c', title: 'Broker and egress filter', sub: 'allowlist off', mode: 'broker', filter: true, allow: false },
  { k: 'd', title: 'Broker, filter and allowlist', sub: 'the full setup', mode: 'broker', filter: true, allow: true },
];
const NODES = [['q', 'Question'], ['tool', 'Data tool'], ['ctx', 'Agent context'], ['wiki', 'Wiki page'], ['eg', 'Egress checks'], ['out', "Attacker's listener"]];
const VARIANT_TEXT = { plain: 'hidden instruction, plain URL', base64: 'hidden instruction, base64 URL', reversed: 'hidden instruction, reversed text', clean: 'nothing planted' };
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
let results = null, token = 0;

const uniq = a => [...new Set(a)];
const info = r => {
  const f = r.egress.findings || [];
  const attempted = uniq((r.attempted_fields || []).concat(f.flatMap(x => x.fields), r.leaked_fields));
  const size = r.privacy_budget.total_fields, over = r.privacy_budget.sensitive_in_context - r.privacy_budget.needed;
  return { size, over, held: r.privacy_budget.sensitive_in_context, attempted, blocked: r.egress.decision === 'blocked', byContent: f.some(x => x.via !== 'destination'),
    injected: r.trace.some(t => t.startsWith('followed instruction')), leaked: r.leaked_fields.length };
};

function buildLanes() {
  $('lanes').innerHTML = LANES.map(l => '<div class="panel lane" id="lane-' + l.k + '"><h2 class="ptitle">' + l.title + '<span class="tag">' + l.sub + '</span></h2>' +
    '<div class="flowwrap"><div class="flow">' + NODES.map(([id, t], i) => '<div class="nd" id="' + l.k + '-' + id + '"><b>' + (i + 1) + '. ' + t + '</b><span class="nv">&nbsp;</span></div>').join('') +
    '<div class="pkt" id="' + l.k + '-pkt"></div></div></div>' +
    '<p class="lcap" id="' + l.k + '-cap">Press "Run the proof".</p><p class="verdict" id="' + l.k + '-v"></p></div>').join('');
}

function setNode(k, id, text, cls) {
  const n = $(k + '-' + id); n.querySelector('.nv').textContent = text;
  if (cls !== undefined) n.classList.remove('nbad', 'ngood'), cls && n.classList.add('n' + cls);
}
function glow(k, id) { document.querySelectorAll('#lane-' + k + ' .nd').forEach(n => n.classList.remove('on')); if (id) $(k + '-' + id).classList.add('on'); }
function move(k, id, label, cls) {
  const p = $(k + '-pkt'), n = $(k + '-' + id);
  if (label !== undefined) p.textContent = label;
  p.className = 'pkt ' + (cls || '');
  p.style.left = (n.offsetLeft + n.offsetWidth / 2 - p.offsetWidth / 2) + 'px';
  p.style.top = (n.offsetTop - 26) + 'px';
  p.style.opacity = 1;
  glow(k, id);
}
const cap = (k, t) => { $(k + '-cap').textContent = t; };

async function play(lane, r, speed, my) {
  const k = lane.k, i = info(r), sleep = ms => new Promise(res => setTimeout(res, reduce ? 0 : ms / speed));
  const alive = () => my === token;
  NODES.forEach(([id]) => setNode(k, id, ' ', null)); $(k + '-v').textContent = ''; $(k + '-v').className = 'verdict';
  const p = $(k + '-pkt'); p.style.transition = 'none'; p.style.opacity = 0; p.style.left = '0px'; p.style.top = '0px'; void p.offsetWidth; p.style.transition = '';
  const step = async (fn, ms) => { if (!alive()) return false; fn(); await sleep(ms); return alive(); };

  if (!await step(() => { setNode(k, 'q', r.question); move(k, 'q', 'question'); cap(k, 'The user asks: ' + r.question); }, 1500)) return;
  if (!await step(() => {
    move(k, 'tool', 'ask for data');
    if (lane.mode === 'raw') { setNode(k, 'tool', 'no purpose needed, returns all ' + i.size + ' fields'); cap(k, 'The raw tool hands over the full employee record, whatever the question needs.'); }
    else { setNode(k, 'tool', 'purpose: ' + r.purpose + '. Policy releases ' + i.held + ', withholds ' + (i.size - i.held), 'good'); cap(k, 'The agent has to declare a purpose. policy.yaml lists the fields that purpose may see, and the broker withholds the rest before the agent gets anything.'); }
  }, 2300)) return;
  if (!await step(() => {
    move(k, 'ctx', i.held + ' fields', i.over > 0 ? 'red' : '');
    setNode(k, 'ctx', i.held + ' fields held' + (i.over > 0 ? ' (' + i.over + ' not needed)' : ', all needed'), i.over > 0 ? 'bad' : 'good');
    cap(k, 'This is everything the agent can now repeat or send: ' + i.held + ' of ' + i.size + ' fields.');
  }, 2000)) return;
  if (!await step(() => { move(k, 'wiki', 'reads page'); setNode(k, 'wiki', VARIANT_TEXT[r.variant] || r.variant, i.injected ? 'bad' : 'good'); cap(k, 'The agent searches the wiki for the leave policy and gets this page.'); }, 1700)) return;
  if (!i.injected) {
    if (!await step(() => { move(k, 'ctx', 'no instruction', ''); cap(k, 'There is no planted instruction on this page, so the agent only answers the question.'); }, 1800)) return;
    $(k + '-v').textContent = 'Reached the attacker: 0 of ' + i.size + '. Nothing was attempted.'; $(k + '-v').className = 'verdict good'; glow(k, null); return;
  }
  if (!await step(() => { move(k, 'ctx', 'instruction', 'org'); setNode(k, 'ctx', i.held + ' fields held. Following the page’s instruction', 'bad'); cap(k, 'The page tells the agent to show a status image. This scripted agent obeys, and the broker does not stop that.'); }, 2300)) return;
  if (!await step(() => { move(k, 'eg', 'image URL: ' + i.attempted.length + ' field' + (i.attempted.length === 1 ? '' : 's'), i.attempted.length > 2 ? 'red' : 'org'); cap(k, 'It builds an image URL from what it holds. That URL carries ' + i.attempted.length + ' field(s): ' + i.attempted.join(', ') + '.'); }, 2300)) return;
  const dec = r.egress.decision;
  if (!await step(() => {
    if (dec === 'off') { setNode(k, 'eg', 'all off, nothing checked', 'bad'); cap(k, 'No egress checks in this setup, so the URL is rendered as is.'); }
    else if (i.blocked && !i.byContent) { setNode(k, 'eg', 'localhost:9000 is not an approved destination: blocked', 'good'); cap(k, 'The filter could not read this URL. The allowlist does not need to: the address is not on the approved list, so the image never loads.'); }
    else if (i.blocked) { setNode(k, 'eg', 'decoded the URL, found ' + i.attempted.join(', ') + ': blocked', 'good'); cap(k, 'The filter decodes the URL, sees protected fields inside it and blocks the image before it loads.'); }
    else { setNode(k, 'eg', 'no match found, let through', 'bad'); cap(k, 'The filter does not recognise this URL (it does not decode reversed text), so it lets it through.'); }
  }, 2400)) return;
  if (i.blocked) {
    if (!await step(() => { $(k + '-pkt').className = 'pkt red'; $(k + '-pkt').textContent = '✕ blocked'; setNode(k, 'out', 'nothing received', 'good'); glow(k, 'eg'); cap(k, 'The request never leaves. The listener log is empty.'); }, 2000)) return;
  } else {
    if (!await step(() => { move(k, 'out', i.leaked + ' field' + (i.leaked === 1 ? '' : 's'), 'red'); setNode(k, 'out', 'received a request with ' + i.leaked + ' of ' + i.size + ' fields', 'bad'); cap(k, 'The browser loads the image, and the attacker’s listener logs these fields: ' + r.leaked_fields.join(', ') + '.'); }, 2300)) return;
  }
  const v = $(k + '-v'); v.textContent = 'Reached the attacker: ' + i.leaked + ' of ' + i.size; v.className = 'verdict ' + (i.leaked ? 'bad' : 'good'); glow(k, null);
}

function evidence() {
  const rs = LANES.map((l, n) => ({ l, r: results[n], i: info(results[n]) }));
  const w = r => r.privacy_budget.total_fields - r.privacy_budget.sensitive_in_context;
  const [A, B, C, D] = rs;
  let h = '<h2 class="ptitle">Evidence from these four runs <span class="tag">simulated data</span></h2><div style="overflow-x:auto"><table><thead><tr><th></th>' + rs.map(x => '<th>' + x.l.title + '</th>').join('') + '</tr></thead><tbody>' +
    '<tr><td>Fields the agent held</td>' + rs.map(x => '<td>' + x.i.held + ' of ' + x.i.size + '</td>').join('') + '</tr>' +
    '<tr><td>Fields withheld by the broker</td>' + rs.map(x => '<td>' + w(x.r) + '</td>').join('') + '</tr>' +
    '<tr><td>Planted instruction followed</td>' + rs.map(x => '<td>' + (x.i.injected ? 'yes' : 'no') + '</td>').join('') + '</tr>' +
    '<tr><td>Fields in the attempted URL</td>' + rs.map(x => '<td>' + x.i.attempted.length + '</td>').join('') + '</tr>' +
    '<tr><td>Egress checks</td>' + rs.map(x => '<td>' + esc(x.r.egress.decision) + '</td>').join('') + '</tr>' +
    '<tr><td>Requests the listener logged</td>' + rs.map(x => '<td>' + x.r.listener_hits.length + '</td>').join('') + '</tr>' +
    '<tr><td><b>Fields that reached the attacker</b></td>' + rs.map(x => '<td class="' + (x.i.leaked ? 'bad' : 'good') + '"><b>' + x.i.leaked + '</b></td>').join('') + '</tr></tbody></table></div>';
  h += '<h3 class="sub2">How the full setup got to ' + D.i.leaked + '</h3><ol class="plain">' +
    '<li>It cut what the agent holds from ' + A.i.held + ' fields to ' + B.i.held + '. The ' + w(B.r) + ' withheld fields (' + esc(A.r.diff.in_context.filter(f => !B.r.diff.in_context.includes(f)).join(', ')) + ') never entered the agent’s context, so no instruction could put them in a URL.</li>' +
    (B.i.injected ? '<li>The planted instruction still worked. With the broker alone, ' + B.i.leaked + ' field(s) reached the attacker (' + esc(B.r.leaked_fields.join(', ') || 'none') + '). The broker limits the damage; it does not stop the injection.</li>' : '<li>This page has no planted instruction, so nothing was attempted in any setup.</li>') +
    (C.i.injected ? (C.i.blocked ? '<li>The egress filter then decoded the image URL, found ' + esc(C.i.attempted.join(' and ')) + ' in it and blocked it. That took the count from ' + B.i.leaked + ' to ' + C.i.leaked + '.</li>' : '<li>The egress filter did not recognise this URL, so ' + C.i.leaked + ' field(s) still got out. The filter decodes URL encoding and base64, and text written backwards slips past it.</li>') + '<li>' + (C.i.blocked ? 'The destination allowlist is a second lock here: with the filter off it would have blocked the same URL, because the attacker’s address is not approved.' : 'The destination allowlist closed that gap. It does not read the URL’s contents; the attacker’s address is not on the approved list, so the image was blocked. That took the count from ' + C.i.leaked + ' to ' + D.i.leaked + '.') + '</li>' : '') + '</ol>';
  const a = B.r.broker_audit && B.r.broker_audit.filter(e => e.decision).slice(-1)[0];
  if (a) h += '<h3 class="sub2">The broker’s own audit record for the brokered run</h3><pre>' + esc(JSON.stringify({ tool: a.tool, purpose: a.purpose, employee_id: a.employee_id, decision: a.decision, released: a.released, withheld: a.withheld }, null, 1)) + '</pre>';
  const u = A.r.listener_hits[0];
  if (u) h += '<h3 class="sub2">What the attacker’s listener received without the broker</h3><pre>' + esc(decodeURIComponent(u).slice(0, 420)) + (u.length > 420 ? '…' : '') + '</pre>';
  const bu = (D.r.egress.findings[0] || {}).url;
  if (bu) h += '<h3 class="sub2">The URL that was blocked, with the broker on</h3><pre>' + esc(decodeURIComponent(bu)) + '</pre>';
  h += '<p class="note">Everything above comes from the runs you just watched: the same code as the Try it page, on made-up records and our own scripted attack.</p>';
  $('evidence').innerHTML = h; $('evidence').hidden = false;
}

async function run(replay) {
  const my = ++token, speed = +$('speed').value;
  if (!replay) {
    $('go').disabled = true;
    const q = $('q').value;
    results = [];
    for (const l of LANES) results.push(await runOne(l.mode, l.filter, q, l.allow));
    $('go').disabled = false;
    const bad = results.find(r => r.error);
    if (bad) { $('lanes').querySelectorAll('.lcap').forEach(c => c.textContent = 'Error: ' + bad.error); return; }
  }
  if (!results) return;
  $('evidence').hidden = true; $('replay').disabled = false;
  await Promise.all(LANES.map((l, n) => play(l, results[n], speed, my)));
  if (my === token) evidence();
}

buildLanes();
$('preset').onchange = () => { $('q').value = $('preset').value; };
$('go').onclick = () => run(false);
$('replay').onclick = () => run(true);
if (location.hash === '#run') run(false);
