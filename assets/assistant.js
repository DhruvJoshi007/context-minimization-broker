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
      else if (has(t, 'why', 'explain', 'reason', 'low')) q = 'Why does ' + name + ' have only ' + ({ Priya: 12, Arjun: 4, Neha: 18 }[name]) + ' days of ' + (type || 'casual') + ' leave left?';
      else if (has(t, 'eligible', 'eligibility', 'can ', 'allowed', 'take', 'apply', 'leave')) {
        const d = +days || 1;
        q = 'Is ' + name + ' eligible for ' + d + (d === 1 ? ' day' : ' days') + ' of ' + (type || 'casual') + ' leave?';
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
    if ('broker' in p.set) { $('broker').checked = p.set.broker; flash('broker'); done.push('Broker: ' + (p.set.broker ? 'on' : 'off')); }
    if ('filter' in p.set) { $('filter').checked = p.set.filter; flash('filter'); done.push('Egress filter: ' + (p.set.filter ? 'on' : 'off')); }
    if ('careful' in p.set) { $('careful').checked = p.set.careful; if (p.set.careful) $('broker').checked = false; flash('careful'); done.push('Careful agent: on'); }
    return done;
  }

  async function send(text) {
    text = text.trim();
    if (!text) return;
    say('me', esc(text));
    box.value = '';
    const p = parse(text), done = apply(p);
    if (!done.length) {
      say('bot', 'I could not find a question or a setting in that. Try "Is Priya eligible for 5 days of sick leave?", "who is Arjun\'s manager", or "run it without the broker on the base64 page".');
      return;
    }
    say('bot', 'Filled in:<ul>' + done.map(d => '<li>' + esc(d) + '</li>').join('') + '</ul>' + (p.action === 'fill' ? 'Press Run when you are ready.' : 'Running it now.'));
    if (p.action !== 'fill') { $(p.action).click(); }
    if (p.action === 'go' || p.action === 'cmp' || p.action === 'cmp3') setTimeout(summary, 400);
  }

  // After a run, read the numbers back from the result cards on the page.
  function summary() {
    const nums = [...document.querySelectorAll('#out .card .big')].map(e => e.textContent.trim());
    if (nums.length) say('bot', 'Result (simulated data): ' + nums.map(esc).join(' | '));
  }

  $('chatsend').onclick = () => send(box.value);
  box.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); send(box.value); } };
  document.querySelectorAll('.sugg').forEach(b => { b.onclick = () => send(b.textContent); });
  say('bot', 'Tell me what to test in plain words and I will fill the form for you. I am a simple rule-based helper, not a language model.');
})();
