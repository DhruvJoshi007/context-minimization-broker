// Browser-only adapter: runs the JavaScript port in this page. The listener is an array in memory.
const MODE_NOTE = "Runs in your browser. Simulated data.";
const runOne = async (mode, filter, q = $('q').value, allow = $('allow') ? $('allow').checked : false, rag = null) => { const r = BrokerLab.run(q, mode, $('variant').value, filter, allow, rag, $('role') ? $('role').value : 'staff'); if (typeof RunLog !== 'undefined') RunLog.add(r); return r; };
const listenerStatus = () => { $('lstat').textContent = 'Simulated listener: ' + BrokerLab.listenerLog.length + ' request(s) logged.'; };
const clearListener = () => { BrokerLab.clearLog(); listenerStatus(); };

{ const rc = document.getElementById('real'), rn = document.getElementById('real-note');
if (rc) rc.disabled = true;
if (rn) rn.textContent = 'Needs the Python server on your machine and your own API credentials. This hosted copy uses the scripted agent only.'; }
const ragMeasure = async () => ['staff', 'hr'].flatMap(p => [false, true].map(t => ({ poison: p, trusted: t, rows: BrokerLab.measure(QUESTIONS.map(x => x.q), p, t) })));
const runAttack = async spec => BrokerLab.attack(spec);
const runEveryAttack = async () => BrokerLab.everyAttack();
const askLibrary = async q => BrokerLab.retrieve(q, { k: 1, poison: 'none' })[0];
