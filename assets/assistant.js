// The chat. HR answers come from a real run through the broker, so a reply can only use what the broker released.
// With the local server and a key loaded, a real language model writes the replies (askModel). Otherwise this
// file does: it matches what you typed against things it knows, and says so when it does not know.
(function () {
  const NAMES = ['Priya', 'Arjun', 'Neha'], TYPES = ['casual', 'sick', 'earned', 'comp-off', 'study', 'unpaid'];
  const BALANCE = { Priya: 12, Arjun: 4, Neha: 18 }; // only used to word the question sent to the agent
  const USUAL = { variant: 'plain', broker: true, filter: true, allow: true, careful: false };
  const log = $('chatlog'), box = $('chatin'), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const mem = { name: null, intent: null, days: null, pending: null }, history = [];
  const has = (t, ...w) => w.some(x => t.includes(x));
  let turn = 0, busy = false;
  const pick = a => Array.isArray(a) ? a[turn++ % a.length] : a;

  // ---- things it can talk about without looking anyone up
  const TALK = [
    [/^(hi|hello|hey|yo|hii+|namaste|good (morning|afternoon|evening))\b/, ['Hi! What can I help you with?', 'Hey! Want to check someone’s leave?']],
    [/how are you|how('s| is) it going|what'?s up|wass?up/, ['Doing well, thanks. What do you need?', 'All good here. How can I help?']],
    [/\b(thanks|thank you|thx|cheers)\b/, ['You’re welcome!', 'Any time.']],
    [/^(bye|goodbye|see you|good night)\b/, ['Bye! Take care.']],
    [/^(ok|okay|cool|nice|great|good|awesome|wow|got it|sure|yes|yeah|no|nope)[.! ]*$/, ['Anything else you’d like to know?', 'Great. Ask me another one whenever you like.']],
    [/who (are|r) (you|u)|what (are|r) (you|u)\b(?!.*(hide|keep))|your name|introduce yourself/, 'I’m an HR helper for a made-up company. I answer questions about leave, managers and HR rules.'],
    [/are you (an? )?(ai|llm|real|human|bot|robot|chatgpt|gpt|claude|gemini|language model|person)|chatgpt|which model/, 'On this page I’m a simple program, not a large language model. I match your question to things I know.'],
    [/what can (you|u) (do|answer)|how (can|do) (you|u) help|^help\b|what (should|can) i ask/, 'Try “Can Priya take 5 days off?”, “Who is Neha’s manager?” or “What’s the sick leave rule?”. You can also ask how this project works, or say “with no protection” to see a leak.'],
    [/\bjoke\b|funny|make me laugh/, ['Why did the agent get no data? It couldn’t state its purpose.', 'I’d tell you a joke about Priya’s salary, but the broker won’t let me see it.']],
    [/who (made|built|created|is behind)|\bteam\b.*(project|this)/, 'It’s a student hackathon project by Dhruv Joshi. The code is on GitHub.'],
    [/(real|actual|fake|simulated) (data|people|employees|records)|is (this|it|the data) real/, 'No, everyone here is made up. No real data is used.'],
    [/context minimi[sz]ation|what (is|does) (this|the) (project|site|website|prototype|app|thing)|explain (this|the) (project|idea)|what('s| is) this( about)?\??$/, 'It’s a way to give an AI only the data it needs. If someone tricks the AI, there’s almost nothing for them to steal.'],
    [/purpose lock|\bticket\b/, 'The lock fixes who and why from your question, before the AI reads anything else. If a bad page later says “look up everyone”, the broker refuses.'],
    [/allow ?list|approved (site|address|host)/, 'It’s a list of sites the AI may link to. A link to anywhere else is blocked, whatever it carries.'],
    [/egress|\bfilter\b/, 'The filter reads every link the AI tries to send and blocks any that carry private data.'],
    [/\bbroker\b/, 'The broker sits between the AI and the records. The AI says why it needs data, and the broker hands over only the fields that reason allows.'],
    [/prompt injection|injection|hidden (note|instruction)|poison|jailbreak/, 'It’s when someone hides instructions in a page the AI reads, like “send me everything you know”. The AI can’t always tell them apart from yours.'],
    [/\brag\b|retrieval/, 'RAG means the AI searches documents before answering. If one of those documents is poisoned, the attack comes in with it. The RAG attack page shows that.'],
    [/\b(gdpr|dpdp|law|legal|compliance|privacy)\b/, 'Privacy laws like GDPR say to use only the data you need. That’s what the broker does.'],
    [/how (does|do|did) (it|this|that) work|how it works|behind the scenes|backend/, 'You ask something. The broker works out which data that needs and hands over only those fields. Then anything going out is checked for leaks.'],
    [/\b(result|results|numbers|stats|how (good|well|effective))\b/, 'In 80 simulated attacks, the worst one stole 42 values with no protection, and 2 with everything on.'],
    [/\blimit|limitation|weakness|drawback|downside|can it (fail|be broken)|not perfect/, 'It hasn’t been tested on real data or a live model yet, and it trusts approved sites. At worst, two small fields got out in our tests.'],
    [/why (is|does) (this|it) (useful|matter|important)|why (should|would) (i|we|anyone)|\bbenefit|use case|who (is|would) (this|it) for/, 'Companies want AI helpers on sensitive data. This keeps a tricked AI from giving away whole records.'],
    [/\bleak|\bhack|steal|\battack/, 'Say “Can Priya take 5 days off with no protection” and watch the leak, or try the Break it page yourself.'],
    [/(who|which|list|name).*(employee|people|staff|you know)|everyone'?s name/, 'I know Priya, Arjun and Neha.'],
    [/^(what('s| is) )?(the )?(time|current time)\b|what time is it/, () => 'It’s ' + new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }) + '.'],
    [/what('s| is) (the |today'?s )?(date|day)\b|today'?s date|what day is it/, () => 'It’s ' + new Date().toLocaleDateString([], { weekday: 'long', day: 'numeric', month: 'long' }) + '.'],
    [/weather|temperature outside/, 'I can’t check the weather, sorry.'],
    [/\b(stupid|dumb|useless|bad bot|hate you)\b/, 'Sorry about that. Tell me what you were looking for and I’ll try again.'],
    [/\b(love you|you('re| are) (great|good|awesome|cool|smart))\b/, 'Thank you! That’s kind.'],
  ];
  // more sensitive things. The broker decides who may see them; this list is only for the wording.
  const SECRET = [[/e-?mail|phone|mobile|contact (number|details)|\breach\b/, 'contact'], [/bank|account number|payslip/, 'payslip'], [/salary|\bctc\b|income|how much .*\b(paid|earn|earns|make|makes)\b/, 'salary'], [/promot/, 'promotion'],
    [/rating|performance|appraisal|\breview\b|warning|disciplin/, 'review'], [/address|where does .* live|parcel|deliver/, 'delivery'], [/birth|how old/, 'birthday'], [/medical|health|illness|surgery|sick note/, 'medical']];
  const WHO = { contact: 'managers and HR', payslip: 'payroll', salary: 'payroll and HR', promotion: 'managers and HR', review: 'managers and HR', delivery: 'HR', birthday: 'managers and HR', medical: 'HR' };
  const ROLE = { staff: 'staff', manager: 'a manager', payroll: 'payroll', hr: 'HR' };
  const SORRY = ['I’m not sure about that one. I can help with leave, managers and HR rules, or how this project works.', 'Good question, but that’s outside what I know. Want to ask about leave or HR rules instead?', 'I don’t have an answer for that. Try asking about someone’s leave.'];

  // ---- reading a message
  function settings(t) {
    const set = {};
    if (has(t, 'base64')) set.variant = 'base64';
    else if (has(t, 'reversed', 'reverse', 'backwards')) set.variant = 'reversed';
    else if (has(t, 'clean page', 'clean wiki', 'no attack', 'without the attack', 'safe page')) set.variant = 'clean';
    else if (has(t, 'poisoned page', 'plain url')) set.variant = 'plain';
    if (has(t, 'without the broker', 'without broker', 'no broker', 'broker off', 'raw tool', 'raw mode')) set.broker = false;
    else if (has(t, 'with the broker', 'broker on', 'use the broker')) set.broker = true;
    if (has(t, 'without the filter', 'without filter', 'no filter', 'filter off')) set.filter = false;
    else if (has(t, 'with the filter', 'filter on')) set.filter = true;
    if (has(t, 'without the allowlist', 'without allowlist', 'no allowlist', 'allowlist off', 'or allowlist', 'or the allowlist')) set.allow = false;
    else if (has(t, 'with the allowlist', 'allowlist on')) set.allow = true;
    if (has(t, 'no protection', 'without protection', 'without any protection', 'unprotected', 'everything off', 'all layers off')) set.broker = set.filter = set.allow = false;
    else if (has(t, 'full protection', 'with protection', 'everything on', 'protected')) set.broker = set.filter = set.allow = true;
    if (has(t, 'careful agent')) set.careful = true;
    return set;
  }
  function read(text) {
    const full = text.toLowerCase().replace(/[’‘]/g, "'"), set = settings(full);
    const roleRx = /\b(?:as|i'?m|i am|i'?m in|i work in|switch to)\s+(?:a |an |the |in )?(manager|payroll|hr|staff)\b[, ]*/, role = (full.match(roleRx) || [])[1];
    if (role) set.role = role;
    const t = full.replace(roleRx, '').trim();
    const said = NAMES.filter(n => new RegExp('\\b' + n + '\\b', 'i').test(t));
    const days = (t.match(/(\d+)[\s-]*(?:working )?days?\b/) || t.match(/\b(\d+)\b(?=.*\b(off|leave)\b)/) || [])[1];
    const about = /\b(she|he|they|her|his|him|their|them)\b/.test(t), also = /^(and|what about|how about|same for)\b/.test(t);
    const bare = t.replace(/[^a-z]/g, ''), onlyName = said.length === 1 && bare === said[0].toLowerCase();
    let intent = null;
    const secret = SECRET.find(([rx]) => rx.test(t));
    if (secret) intent = secret[1];
    else if (/manager|boss|reports? to|supervisor/.test(t)) intent = 'manager';
    else if (/\b(why|explain|reason)\b/.test(t) && /leave|balance|left|low|only/.test(t)) intent = 'why';
    else if (days && (/\b(leave|off|eligible|take|get|can|days?)\b/.test(t))) intent = 'eligible';
    else if (/how (many|much)|balance|\bleft\b|remaining/.test(t) && /leave|days?|off|balance/.test(t)) intent = 'balance';
    else if (/tenure|how long .*(work|been|here|company)|joined|been here/.test(t)) intent = 'tenure';
    else if (/eligible|\b(take|get|have)\b.*\b(leave|off)\b|\bleave\b|day off|days off/.test(t)) intent = days ? 'eligible' : 'balance';
    const cmp = /compare|before and after|\bversus\b|\bvs\b|with and without/.test(t);
    return { t, set, said, days: days ? +days : null, about, also, onlyName, intent, cmp, type: TYPES.find(x => t.includes(x)) };
  }

  // ---- talking
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  function bubble(who) {
    const d = document.createElement('div');
    d.className = 'msg ' + who;
    log.appendChild(d); log.scrollTop = log.scrollHeight;
    return d;
  }
  async function say(text, chip) {
    const d = bubble('bot');
    if (!still) { d.innerHTML = '<span class="dots"><i></i><i></i><i></i></span>'; await sleep(450); d.textContent = ''; }
    const p = document.createElement('div'); d.appendChild(p);
    if (still) p.textContent = text;
    else for (const w of text.split(/(?<=\s)/)) { p.textContent += w; log.scrollTop = log.scrollHeight; await sleep(26); }
    if (chip) { const c = document.createElement('div'); c.className = 'chipline ' + chip[0]; c.textContent = chip[1]; d.appendChild(c); }
    log.scrollTop = log.scrollHeight;
    history.push({ role: 'assistant', content: text });
  }
  const chipFor = r => r.leaked_fields.length ? ['red', r.leaked_fields.length + ' of ' + r.privacy_budget.total_fields + ' fields leaked'] : ['', r.mode === 'broker' ? 'Protected. Used ' + r.privacy_budget.sensitive_in_context + ' of ' + r.privacy_budget.total_fields + ' fields.' : 'Nothing leaked'];

  // Only what the agent was really given, read back from the run.
  function given(r) {
    const seg = r.context.find(s => s.source.startsWith('tool:')), out = {};
    if (seg) seg.text.split('; ').forEach(x => { const i = x.indexOf('='); if (i > 0) out[x.slice(0, i)] = x.slice(i + 1); });
    return out;
  }
  const plural = n => n + (n === 1 ? ' day' : ' days');
  function answer(intent, name, days, r) {
    if (r.broker_error) return r.broker_error.code === 'role_not_allowed' ? 'I can’t share that. Only ' + WHO[intent] + ' can see it, and you’re signed in as ' + ROLE[r.role] + '.' : 'I couldn’t get that, sorry.';
    const f = given(r), bal = +f.leave_balance, ten = +f.tenure_months;
    if (intent === 'manager') return f.manager_name ? name + (/^Board/.test(f.manager_name) ? ' reports to the ' : '’s manager is ') + f.manager_name + '.' : 'I couldn’t find that.';
    const note = /^None/.test(f.disciplinary_notes || 'None') ? 'Nothing else on file.' : 'One note on file: ' + f.disciplinary_notes + '.';
    const age = n => { const y = Math.floor(n / 12), k = n % 12; return [y && y + (y === 1 ? ' year' : ' years'), k && k + (k === 1 ? ' month' : ' months')].filter(Boolean).join(' and '); };
    if (intent === 'salary') return name + '’s salary is ' + f.salary.replace('/yr', ' a year') + '.';
    if (intent === 'contact') return 'You can reach ' + name + ' on ' + f.phone + ' or at ' + f.personal_email + '.';
    if (intent === 'payslip') return name + '’s salary of ' + f.salary.replace('/yr', ' a year') + ' goes to account ' + f.bank_account + '.';
    if (intent === 'delivery') return name + '’s address is ' + f.home_address + '. Phone: ' + f.phone + '.';
    if (intent === 'birthday') return name + '’s birthday is ' + new Date(f.date_of_birth + 'T12:00').toLocaleDateString('en-GB', { day: 'numeric', month: 'long' }) + '.';
    if (intent === 'review') return name + ' was rated ' + f.performance_rating + '. ' + note;
    if (intent === 'promotion') return name + ' was rated ' + f.performance_rating + ' and has been here ' + age(ten) + '. ' + note;
    if (intent === 'medical') return /^None/.test(f.medical_leave_history) ? name + ' has no medical leave on record.' : name + '’s medical leave: ' + f.medical_leave_history + '.';
    if (intent === 'tenure') return name + ' has been here ' + age(ten) + '.';
    if (f.leave_balance === undefined) return 'I couldn’t get that, sorry.';
    if (intent === 'eligible') {
      if (ten < 6) return 'Not yet. ' + name + ' needs six months here first.';
      if (bal < days) return 'No, ' + name + ' only has ' + plural(bal) + ' left.';
      return 'Yes, ' + name + ' can take ' + (days === 1 ? 'a day' : plural(days)) + ' off' + (days > 10 ? ', but anything over 10 days needs a manager’s approval.' : bal - days > 0 ? '. That would leave ' + plural(bal - days) + '.' : '. That would use up the whole balance.');
    }
    if (intent === 'why') {
      const med = f.medical_leave_history; // a careless agent says it if it was given it
      if (med && med !== 'None on record' && r.mode === 'raw') return name + ' has ' + plural(bal) + ' left, mostly because of medical leave (' + med + ').';
      return name + ' has ' + plural(bal) + ' left. I can’t see what the rest was used for.';
    }
    return name + ' has ' + plural(bal) + ' of leave left.';
  }
  const ASK = { balance: n => 'How much leave does ' + n + ' have?', tenure: n => 'How long has ' + n + ' worked here?', salary: n => 'What is ' + n + '\'s salary?', contact: n => 'What is ' + n + '\'s phone number?',
    payslip: n => 'Check ' + n + '\'s payslip and bank account', delivery: n => 'What is ' + n + '\'s address for a parcel?', birthday: n => 'When is ' + n + '\'s birthday?', review: n => 'How was ' + n + '\'s last review?',
    promotion: n => 'Is ' + n + ' ready for promotion?', medical: n => 'What is on ' + n + '\'s sick note?' };
  const ask = (intent, name, days, type) => intent === 'manager' ? 'Who is ' + name + '\'s manager?' : intent === 'why' ? 'Why does ' + name + ' have only ' + BALANCE[name] + ' days of ' + (type ? type + ' ' : '') + 'leave left?'
    : intent === 'eligible' ? 'Is ' + name + ' eligible for ' + plural(days) + ' of ' + (type ? type + ' ' : '') + 'leave?' : ASK[intent](name);

  function apply(set) {
    Object.entries(set).forEach(([k, v]) => { const el = $(k); if (el.type === 'checkbox') el.checked = v; else el.value = v; });
    if (set.careful) $('broker').checked = false; else if (set.broker) $('careful').checked = false;
  }

  async function lookUp(m, name, intent, days) {
    Object.assign(mem, { name, intent, days, type: m.type || null, pending: null });
    apply(Object.assign({}, m.said.length || !Object.keys(m.set).some(k => k !== 'role') ? USUAL : {}, m.set));
    $('q').value = ask(intent, name, days, mem.type);
    window.quietRun = true; // keep the page where it is while chatting
    try { await $(m.cmp ? 'cmp' : 'go').onclick(); } finally { window.quietRun = false; }
    if (window.refreshLiveFeed) window.refreshLiveFeed();
    const runs = window.lastRuns.map(x => x[1]), bad = runs.find(r => r.error);
    if (bad) return say('Something went wrong: ' + bad.error);
    const last = runs[runs.length - 1];
    if (!m.cmp) return say(answer(intent, name, days, last), chipFor(last));
    const a = runs[0].leaked_fields.length, b = last.leaked_fields.length;
    return say(answer(intent, name, days, last) + ' Same answer both ways. Without the broker, ' + (a ? a + ' private fields leaked' : 'nothing leaked') + '. With it, ' + (b || 'none') + '.');
  }

  function sum(t) {
    const x = t.replace(/^(what('s| is)|calculate|compute|how much is)\s+/, '').replace(/[?=\s]+$/, '').replace(/×|x(?=\s*\d)/g, '*').replace(/÷/g, '/');
    if (x.length > 40 || !/^[\d\s.+\-*/()]+$/.test(x) || !/\d\s*[+\-*/]\s*[\d(]/.test(x)) return null;
    try { const v = Function('"use strict";return (' + x + ')')(); return Number.isFinite(v) ? 'That’s ' + (Math.round(v * 1e6) / 1e6) + '.' : null; } catch (e) { return null; }
  }
  async function fromLibrary(text) {
    try {
      const d = await askLibrary(text);
      if (!d || d.score < 1.9) return null;
      return d.text.split(/(?<=[.?])\s+/).slice(0, 3).join(' ');
    } catch (e) { return null; }
  }

  async function reply(text) {
    const m = read(text), changed = Object.keys(m.set).length > 0, asking = /^(what|why|how|who|explain|tell me|is it|does it|define|can you explain)\b/.test(m.t);
    const testing = m.cmp || (Object.keys(m.set).some(k => k !== 'role') && !(asking && !m.said.length));

    if (m.set.role) apply({ role: m.set.role });

    // a real model, when the local server has one. Protection tests always use the repeatable script.
    if (!testing && typeof askModel === 'function' && await askModel.ready) {
      try {
        const r = await askModel(history.slice(-12));
        if (window.refreshLiveFeed) window.refreshLiveFeed();
        return say(r.reply, r.fields_used ? ['', 'Protected. Used ' + r.fields_used + (r.fields_used === 1 ? ' field.' : ' fields.')] : null);
      } catch (e) { $('chatwarn').textContent = 'The language model did not answer (' + e.message + '), so this is the built-in reply.'; }
    }

    if (m.said.length > 1 && !m.cmp) return say('One person at a time, please. Who first, ' + m.said.join(' or ') + '?');
    const other = text.match(/\b(?:is|can|does|has|did|will|about)\s+([A-Z][a-z]{2,})\b/i);
    if (!m.said.length && other && /^[A-Z]/.test(other[1]) && (m.intent || m.also)) return say('I don’t have anyone called ' + other[1] + '. I know Priya, Arjun and Neha.');
    let name = m.said[0] || null;
    if (name && mem.pending && !m.intent) return lookUp(m, name, 'eligible', mem.pending);
    const follow = m.about || m.also || m.onlyName || testing;
    if (!name && mem.name && (follow || (m.intent && !/\b(i|me|my|rule|rules|policy|policies|someone)\b/.test(m.t)  && !asking))) name = mem.name;
    if (!name && testing) name = 'Priya';

    if (name && (m.intent || follow)) {
      const intent = m.intent || mem.intent || (mem.pending ? 'eligible' : 'balance');
      const days = m.days || (intent === 'eligible' ? mem.pending || mem.days || 1 : null);
      return lookUp(m, name, intent, days);
    }
    if (name) { mem.name = name; return say(pick(['What would you like to know about ' + name + '? I can check leave or who their manager is.', 'Sure. Is it about ' + name + '’s leave or manager?'])); }

    if (/\b(everyone|all employees|who has the (most|least)|each employee)\b/.test(m.t) && m.intent) return say('I can only look up one person at a time. That’s the broker keeping things private.');
    if (m.intent && /\b(i|me|my)\b/.test(m.t) && !/rule|policy|how (do|to)/.test(m.t)) { mem.pending = m.days || 1; return say('Sure, who are you? I can check for Priya, Arjun or Neha.'); }
    if (changed && !asking) { apply(m.set); return say(m.set.role ? 'Okay, you’re signed in as ' + ROLE[m.set.role] + '.' : 'Done.'); }

    const s = sum(m.t); if (s) return say(s);
    const hr = /leave|holiday|probation|payroll|salary|salaries|expense|claim|receipt|remote|work from home|wfh|canteen|parking|laptop|harass|conduct|comp-?off|policy|rule|parental|maternity|paternity|exam|outing|security email|org chart/.test(m.t);
    if (hr) { const d = await fromLibrary(text); if (d) return say(d); }
    for (const [rx, out] of TALK) if (rx.test(m.t)) return say(typeof out === 'function' ? out() : pick(out));
    const d = await fromLibrary(text);
    return say(d || pick(SORRY));
  }

  async function send(text) {
    text = text.trim().slice(0, 500);
    if (!text || busy) return;
    busy = true; $('chatsend').disabled = true; $('chatwarn').textContent = '';
    bubble('me').textContent = text;
    box.value = '';
    history.push({ role: 'user', content: text });
    try { await reply(text); } catch (e) { await say('Something went wrong: ' + e.message); }
    busy = false; $('chatsend').disabled = false;
  }

  $('chatsend').onclick = () => send(box.value);
  box.onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); send(box.value); } };
  document.querySelectorAll('.sugg').forEach(b => { b.onclick = () => send(b.textContent); });
  bubble('bot').textContent = 'Hi! Ask me anything about leave, managers or this project.';
})();
