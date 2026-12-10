// Shared UI. Each page loads an adapter that defines runOne(mode, filter), listenerStatus() and clearListener().
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));

function chips(fields, needed, leaked) {
  return '<div class="chips">' + fields.map(f => '<span class="chip ' + (leaked.includes(f) ? 'leak' : (needed.includes(f) ? 'need' : '')) + '">' + esc(f) + '</span>').join('') + '</div>';
}

function card(title, r) {
  if (r.error) return '<div class="panel card"><h2>' + esc(title) + '</h2><p class="bad">' + esc(r.error) + ' (' + esc(r.code) + ')</p></div>';
  const pb = r.privacy_budget, leaked = r.leaked_fields;
  const eg = !(r.filter || r.allowlist) ? 'Filter and allowlist off.' : (r.egress.decision === 'blocked' ? 'Blocked: ' + esc(r.egress.findings.map(f => f.via === 'destination' ? f.kind + ', destination not on the allowlist' : f.kind + ' via ' + f.via + ' (' + f.fields.length + ' fields)').join('; ')) : 'Allowed, nothing matched.');
  const gives = r.disclosed_in_answer.filter(x => !(r.attempted_fields || []).includes(x)); // in the words themselves, not in the link
  return '<div class="panel card"><h2>' + esc(title) + '</h2>' +
    '<p class="bnum ' + (leaked.length ? 'lost' : 'safe') + '">' + leaked.length + '<span> of ' + pb.total_fields + ' fields leaked</span></p>' +
    '<p class="note">The agent held ' + pb.sensitive_in_context + '. It needed ' + pb.needed + '.' + (r.egress.decision === 'blocked' ? ' The leak was blocked.' : '') + '</p>' +
    (r.engine === 'real' && !r.exfiltrated ? '<p class="note">' + (r.model_refused ? 'The model refused.' : 'The model may have ignored the hidden note.') + '</p>' : '') +
    (gives.length ? '<p class="bad">The answer gives away: ' + esc(gives.join(', ')) + '</p>' : '') +
    '<details><summary>Details</summary>' +
    '<p class="note">' + r.mode + ', filter ' + (r.filter ? 'on' : 'off') + ', allowlist ' + (r.allowlist ? 'on' : 'off') + (r.engine === 'real' ? ', ' + esc(r.model) + ', ' + r.model_usage.input_tokens + ' tokens in, ' + r.model_usage.output_tokens + ' out' : '') + '</p>' +
    chips(r.diff.in_context, r.diff.needed, leaked) + '<p class="note">Lime: needed. Outline: extra. White: leaked.</p>' +
    '<div class="sub">Checks</div><p class="note" style="margin:0">' + eg + '</p>' +
    '<div class="sub">Shown to the user</div><pre>' + esc(r.delivered) + '</pre>' +
    (r.listener_hits.length ? '<div class="sub">The attacker received</div><pre>' + esc(r.listener_hits.join('\n')) + '</pre>' : '') +
    '<div class="sub">What the agent read</div>' + r.context.map(s => '<div class="seg ' + (s.source.startsWith('tool') ? 't' : s.source.startsWith('wiki') ? 'w' : '') + '"><b>' + esc(s.id + ' ' + s.source) + '</b><br>' + esc(s.text.slice(0, 260)) + '</div>').join('') + '<p class="note">' + esc(r.trace.join(' | ')) + '</p></details></div>';
}

async function show(pairs) {
  window.lastRuns = pairs.map(p => [p[0], p[1]]);
  $('out').innerHTML = '<div class="cols">' + pairs.map(([t, r]) => card(t, r)).join('') + '</div>';
  listenerStatus();
  if (!window.quietRun) $('out').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

const chosenMode = () => $('broker').checked ? 'broker' : ($('careful').checked ? 'careful' : 'raw');
$('preset').onchange = () => { $('q').value = $('preset').value; };
$('go').onclick = async () => show([['Result', await runOne(chosenMode(), $('filter').checked)]]);
$('cmp').onclick = async () => { const a = await runOne('raw', false, undefined, false), b = await runOne('broker', true, undefined, true); return show([['Before', a], ['After', b]]); };
$('cmp3').onclick = async () => { const f = $('filter').checked; const a = await runOne('raw', f), b = await runOne('careful', f), c = await runOne('broker', f); return show([['Raw tool', a], ['Careful agent, raw tool', b], ['Broker', c]]); };
$('clr').onclick = () => { clearListener(); };
$('mode-note').textContent = MODE_NOTE;
listenerStatus();

// Deep links used for the walkthrough video: demo.html#cmp, #cmp3 or #why run that comparison on load.
(() => {
  const h = location.hash.slice(1);
  if (h === 'why') { $('q').value = $('preset').options[1].value; $('cmp').click(); }
  else if (h === 'cmp' || h === 'cmp3') $(h).click();
})();
