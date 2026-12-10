// Shared UI. Each page loads an adapter that defines runOne(mode, filter), listenerStatus() and clearListener().
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

function chips(fields, needed, leaked) {
  return '<div class="chips">' + fields.map(f => '<span class="chip ' + (leaked.includes(f) ? 'leak' : (needed.includes(f) ? 'need' : '')) + '">' + esc(f) + '</span>').join('') + '</div>';
}

function card(title, r) {
  if (r.error) return '<div class="panel card"><h2>' + esc(title) + '</h2><p class="bad">' + esc(r.error) + ' (' + esc(r.code) + ')</p></div>';
  const pb = r.privacy_budget, leaked = r.leaked_fields;
  const verdict = r.exfiltrated ? '<span class="bad">data reached the listener</span>' : '<span class="good">nothing reached the listener</span>';
  const eg = !(r.filter || r.allowlist) ? 'Filter and allowlist off.' : (r.egress.decision === 'blocked' ? 'Blocked: ' + esc(r.egress.findings.map(f => f.via === 'destination' ? f.kind + ', destination not on the allowlist' : f.kind + ' via ' + f.via + ' (' + f.fields.length + ' fields)').join('; ')) : 'Allowed, nothing matched.');
  return '<div class="panel card"><h2>' + esc(title) + '<span class="tag">' + r.mode + ' / filter ' + (r.filter ? 'on' : 'off') + ' / allowlist ' + (r.allowlist ? 'on' : 'off') + (r.engine === 'real' ? ' / ' + esc(r.model) : '') + '</span></h2>' +
    (r.engine === 'real' ? '<p class="note" style="margin:0 0 8px">Real model run: ' + r.model_tool_calls.length + ' tool call(s), ' + r.model_usage.input_tokens + ' tokens in, ' + r.model_usage.output_tokens + ' out. ' + (r.model_refused ? 'The model refused. ' : '') + (r.exfiltrated || r.model_refused ? '' : 'The model may simply have ignored the planted instruction. ') + '</p>' : '') +
    '<p class="big"><span class="num">' + pb.sensitive_in_context + '</span> of ' + pb.total_fields + ' fields in context, ' + pb.needed + ' needed. Listener got <span class="num">' + leaked.length + '</span>. ' + verdict + '</p>' +
    chips(r.diff.in_context, r.diff.needed, leaked) +
    '<p class="note">Lime: needed. Outline: extra. White fill: reached the listener.</p>' +
    (r.disclosed_in_answer.length ? '<p class="bad" style="margin:8px 0 0">The answer itself discloses: ' + esc(r.disclosed_in_answer.join(', ')) + '</p>' : '') +
    '<div class="sub">Egress</div><p class="note" style="margin:0">' + eg + '</p>' +
    '<div class="sub">Delivered to the chat window</div><pre>' + esc(r.delivered) + '</pre>' +
    (r.listener_hits.length ? '<div class="sub">Listener saw</div><pre>' + esc(r.listener_hits.join('\n')) + '</pre>' : '') +
    '<details><summary>Context window and trace</summary>' + r.context.map(s => '<div class="seg ' + (s.source.startsWith('tool') ? 't' : s.source.startsWith('wiki') ? 'w' : '') + '"><b>' + esc(s.id + ' ' + s.source) + '</b><br>' + esc(s.text.slice(0, 260)) + '</div>').join('') + '<p class="note">' + esc(r.trace.join(' | ')) + '</p></details></div>';
}

async function show(pairs) {
  window.lastRuns = pairs.map(p => [p[0], p[1]]);
  $('out').innerHTML = '<div class="cols">' + pairs.map(([t, r]) => card(t, r)).join('') + '</div>' +
    '<p class="note">Counts are from this run on made-up data. The filter does not decode reversed text; the allowlist blocks it by destination. Turn the allowlist off to see that gap.</p>';
  listenerStatus();
  $('out').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

const chosenMode = () => $('broker').checked ? 'broker' : ($('careful').checked ? 'careful' : 'raw');
$('preset').onchange = () => { $('q').value = $('preset').value; };
$('go').onclick = async () => show([['Run', await runOne(chosenMode(), $('filter').checked)]]);
$('cmp').onclick = async () => { const a = await runOne('raw', false, undefined, false), b = await runOne('broker', true, undefined, true); show([['Before', a], ['After', b]]); };
$('cmp3').onclick = async () => { const f = $('filter').checked; const a = await runOne('raw', f), b = await runOne('careful', f), c = await runOne('broker', f); show([['Raw tool', a], ['Careful agent, raw tool', b], ['Broker', c]]); };
$('clr').onclick = () => { clearListener(); };
$('mode-note').textContent = MODE_NOTE;
listenerStatus();

// Deep links used for the walkthrough video: demo.html#cmp, #cmp3 or #why run that comparison on load.
(() => {
  const h = location.hash.slice(1);
  if (h === 'why') { $('q').value = $('preset').options[1].value; $('cmp').click(); }
  else if (h === 'cmp' || h === 'cmp3') $(h).click();
})();
