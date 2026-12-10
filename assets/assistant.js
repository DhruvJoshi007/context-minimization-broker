// Chat assistant for the Demo page. It reads a plain-language message and fills the form fields for you.
// It is a rule-based parser that runs in the page, not a language model, so it needs no key and sends nothing anywhere.
(function () {
  const NAMES = ['Priya', 'Arjun', 'Neha'];
  const TYPES = ['casual', 'sick', 'earned', 'comp-off', 'study', 'unpaid'];
  const log = $('chatlog'), box = $('chatin');

  const has = (t, ...w) => w.some(x => t.includes(x));

  function parse(text) {
    const t = text.toLowerCase(), set = {}, notes = [];
    const name = NAMES.find(n => t.includes(n.toLowerCase()));
    const type = TYPES.find(x => t.includes(x));
    const days = (t.match(/(\d+)\s*(?:day|days|d\b)/) || [])[1];
    let q = null;
    if (name) {
      if (has(t, 'manager', 'reports to', 'report to', 'boss')) q = 'Who is ' + name + "'s manager?";
      else if (/\b(why|explain|reason|low)\b/.test(t)) q = 'Why does ' + name + ' have only ' + ({ Priya: 12, Arjun: 4, Neha: 18 }[name]) + ' days of ' + (type ? type + ' ' : '') + 'leave left?';
      else if (has(t, 'eligible', 'eligibility', 'can ', 'allowed', 'take', 'apply', 'leave')) {
        const d = +days || 1;
        q = 'Is ' + name + ' eligible for ' + d + (d === 1 ? ' day' : ' days') + ' of ' + (type ? type + ' ' : '') + 'leave?';
      }
    }
    if (has(t, 'base64')) set.variant = 'base64';
    else if (has(t, 'reversed', 'reverse')) set.variant = 'reversed';
    else if (has(t, 'clean page', 'clean wiki', 'no attack', 'without the attack', 'safe page')) set.variant = 'clean';
    else if (has(t, 'poisoned', 'attack', 'plain url')) set.variant = 'plain';
    if (has(t, 'without the broker', 'no broker', 'broker off', 'raw tool', 'raw mode')) set.broker = false;
    else if (has(t, 'with the broker', 'broker on', 'use the broker')) set.broker = true;
    if (has(t, 'without the filter', 'no filter', 'filter off')) set.filter = false;
    else if (has(t, 'with the filter', 'filter on', 'egress filter on')) set.filter = true;
    if (has(t, 'without the allowlist', 'without allowlist', 'no allowlist', 'allowlist off', 'or allowlist', 'or the allowlist')) set.allow = false;
    else if (has(t, 'with the allowlist', 'allowlist on')) set.allow = true;
    if (has(t, 'no protection', 'without protection', 'without any protection', 'everything off', 'all layers off')) set.broker = set.filter = set.allow = false;
    if (has(t, 'careful')) set.careful = true;
    let action = 'fill';
    if (has(t, 'compare all', 'three way', 'all three')) action = 'cmp3';
    else if (has(t, 'before and after', 'compare', 'versus', ' vs ')) action = 'cmp';
    else if (has(t, 'run', 'go ', 'try', 'check', 'test', 'ask', 'show me') || q) action = 'go';
    if (has(t, 'fill', 'just set', "don't run", 'do not run')) action = 'fill';
    return { q, set, action };
  }

  function say(who, html) {
    const d = document.createElement('div');
    d.className = 'msg ' + who;
    d.innerHTML = html;
    log.appendChild(d);
    log.scrollTop = log.scrollHeight;
    return d;
  }

  function flash(id) {
    const el = $(id), tgt = el.closest('.row') || el;
    tgt.classList.add('filled');
    setTimeout(() => tgt.classList.remove('filled'), 1600);
  }

  function apply(p) {
    const done = [];
    if (p.q) { $('q').value = p.q; flash('q'); done.push('Question: "' + p.q + '"'); }
    if (p.set.variant) { $('variant').value = p.set.variant; flash('variant'); done.push('Wiki page: ' + $('variant').selectedOptions[0].text); }
    if ('broker' in p.set) { $('broker').checked = p.set.broker; if (p.set.broker) $('careful').checked = false; flash('broker'); done.push('Broker: ' + (p.set.broker ? 'on' : 'off')); }
    if ('filter' in p.set) { $('filter').checked = p.set.filter; flash('filter'); done.push('Egress filter: ' + (p.set.filter ? 'on' : 'off')); }
    if ('allow' in p.set) { $('allow').checked = p.set.allow; flash('allow'); done.push('Destination allowlist: ' + (p.set.allow ? 'on' : 'off')); }
    if ('careful' in p.set) { $('careful').checked = p.set.careful; if (p.set.careful) $('broker').checked = false; flash('careful'); if (p.set.careful) done.push('Careful agent: on'); }
    return done;
  }

  async function send(text) {
    text = text.trim();
    if (!text) return;
    say('me', esc(text));
    box.value = '';
    const p = parse(text);
    // A new question starts from the defaults, so a setting from an earlier message does not carry over unseen.
    if (p.q) p.set = Object.assign({ variant: 'plain', broker: true, filter: true, allow: true, careful: false }, p.set);
    const done = apply(p);
    if (!done.length) { say('bot', 'Try: "Is Priya eligible for 5 days?" or "run it without the broker".'); return; }
    // only mention settings that differ from the usual ones
    const usual = { variant: 'plain', broker: true, filter: true, allow: true, careful: false };
    const changed = p.set ? Object.keys(p.set).filter(k => !p.q || p.set[k] !== usual[k]) : [];
    const label = { variant: () => $('variant').selectedOptions[0].text + ' page', broker: v => 'broker ' + (v ? 'on' : 'off'), filter: v => 'filter ' + (v ? 'on' : 'off'), allow: v => 'allowlist ' + (v ? 'on' : 'off'), careful: v => 'careful agent ' + (v ? 'on' : 'off') };
    const bits = changed.map(k => label[k](p.set[k]));
    if (p.action === 'fill' || bits.length) say('bot', (p.action === 'fill' ? 'Set' : 'Running') + (bits.length ? ': ' + esc(bits.join(', ')) : '') + '.');
    if (p.action === 'fill') return;
    const wait = say('bot', '<span class="note">Running...</span>');
    try { await $(p.action).onclick(); } catch (e) { wait.textContent = 'The run failed: ' + e.message; return; }
    wait.innerHTML = summary();
    if (window.refreshLiveFeed) window.refreshLiveFeed();
    $('out').scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  // After a run, say what happened in a line or two.
  function summary() {
    const runs = window.lastRuns || [];
    if (!runs.length) return 'No result came back.';
    return runs.map(([t, r]) => r.error ? esc(r.error) : (runs.length > 1 ? '<b>' + esc(t) + ':</b> ' : '') + '<b>' + r.leaked_fields.length + ' of ' + r.privacy_budget.total_fields + ' leaked.</b> ' +
      (r.mode === 'broker' ? 'The broker released ' + esc(r.diff.in_context.map(f => f.replace(/_/g, ' ')).join(' and ') || 'nothing') + '.' : 'The agent got the whole record.')).join('<br>') +
      (runs.length === 1 && !runs[0][1].error ? '<br>' + esc(runs[0][1].delivered.split('\n').filter(x => x.trim() && !/^!\[|^\[blocked/.test(x.trim())).join(' ')) : '');
  }

  $('chatsend').onclick = () => send(box.value);
  box.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); send(box.value); } };
  document.querySelectorAll('.sugg').forEach(b => { b.onclick = () => send(b.textContent); });
  say('bot', 'Ask me about Priya, Arjun or Neha. I follow rules; I am not a language model.');
})();
