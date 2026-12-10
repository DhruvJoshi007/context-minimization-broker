// Question bank: filters, checkboxes and a batch run. Needs QUESTIONS (questions.js), runOne and the helpers from ui.js.
(function () {
  const MAX = 40, list = $('qlist'), cnt = $('qcount');
  const uniq = k => [...new Set(QUESTIONS.map(q => q[k]).filter(v => v !== null))];
  const fill = (id, label, vals) => { $(id).innerHTML = '<option value="">' + label + '</option>' + vals.map(v => '<option>' + esc(v) + '</option>').join(''); };
  fill('fe', 'Any employee', uniq('emp')); fill('ft', 'Any leave type', uniq('type')); fill('fc', 'Any category', uniq('cat'));
  const checked = new Set();
  let shown = [];

  function render() {
    const e = $('fe').value, t = $('ft').value, c = $('fc').value, s = $('fs').value.trim().toLowerCase();
    shown = QUESTIONS.map((q, i) => [q, i]).filter(([q]) => (!e || q.emp === e) && (!t || q.type === t) && (!c || q.cat === c) && (!s || q.q.toLowerCase().includes(s)));
    cnt.textContent = shown.length + ' of ' + QUESTIONS.length;
    list.innerHTML = shown.map(([q, i]) => '<label class="row qrow"><input type="checkbox" data-i="' + i + '"' + (checked.has(i) ? ' checked' : '') + '><span>' + esc(q.q) + '</span></label>').join('') || '<p class="note">No question matches.</p>';
    $('runsel').textContent = 'Run selected (' + checked.size + ')';
  }
  list.onchange = ev => {
    const i = +ev.target.dataset.i;
    if (ev.target.checked) { checked.add(i); $('q').value = QUESTIONS[i].q; } else checked.delete(i);
    $('runsel').textContent = 'Run selected (' + checked.size + ')';
  };
  ['fe', 'ft', 'fc'].forEach(id => $(id).onchange = render);
  $('fs').oninput = render;
  $('selall').onclick = () => { shown.slice(0, MAX).forEach(([, i]) => checked.add(i)); render(); };
  $('selnone').onclick = () => { checked.clear(); render(); };

  $('runsel').onclick = async () => {
    const ids = [...checked].slice(0, MAX);
    if (!ids.length) { $('out').innerHTML = '<div class="panel"><p class="note" style="margin:0">Tick at least one question first.</p></div>'; return; }
    $('out').innerHTML = '<div class="panel"><p class="note" style="margin:0">Running ' + ids.length + ' question(s)...</p></div>';
    const rows = []; let rawLeak = 0, brLeak = 0, errs = 0;
    for (const i of ids) {
      const q = QUESTIONS[i].q, a = await runOne('raw', false, q, false), b = await runOne('broker', true, q, true);
      if (a.error || b.error) { errs++; rows.push('<tr><td>' + esc(q) + '</td><td colspan="4" class="bad">' + esc(a.error || b.error) + '</td></tr>'); continue; }
      rawLeak += a.leaked_fields.length; brLeak += b.leaked_fields.length;
      rows.push('<tr><td>' + esc(q) + '</td><td>' + a.privacy_budget.sensitive_in_context + '</td><td>' + a.leaked_fields.length + '</td><td>' + b.privacy_budget.sensitive_in_context + '</td><td class="' + (b.leaked_fields.length ? 'bad' : 'good') + '">' + b.leaked_fields.length + '</td></tr>');
    }
    $('out').innerHTML = '<div class="panel"><h2 class="ptitle">Batch run <span class="tag">' + esc($('variant').value) + ' wiki page</span></h2>' +
      '<p class="note" style="margin:0 0 10px">Raw tool with nothing else, against the broker with the filter and allowlist on. Fields in context and fields that reached the listener, per question (simulated).</p>' +
      '<div style="overflow-x:auto"><table><thead><tr><th>Question</th><th>Raw: in ctx</th><th>Raw: leaked</th><th>Broker: in ctx</th><th>Broker: leaked</th></tr></thead><tbody>' + rows.join('') + '</tbody></table></div>' +
      '<p class="note">Total leaked over ' + (ids.length - errs) + ' question(s): ' + rawLeak + ' raw, ' + brLeak + ' with the broker.</p></div>';
    listenerStatus();
    $('out').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  };
  render();
})();
