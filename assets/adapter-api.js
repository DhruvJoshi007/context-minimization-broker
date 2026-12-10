// Python-server adapter: runs the Python code through /api/run and reads the real listener on :9000.
const MODE_NOTE = "Runs on your machine. Simulated data.";
let realEngine = 'real';
const api = async (path, opt) => (await fetch(path, opt)).json();
const runOne = (mode, filter, q = $('q').value, allow = $('allow') ? $('allow').checked : false, rag = null) => api('/api/run?' + new URLSearchParams({ question: q, variant: $('variant').value, mode, filter: filter ? 'on' : 'off', allowlist: allow ? 'on' : 'off', role: $('role') ? $('role').value : 'staff', engine: $('real').checked && !rag ? realEngine : 'scripted',
  ...(rag ? { rag: 'on', k: rag.k, poison: rag.poison, trusted: rag.trusted_only ? 'on' : 'off' } : {}) }));
const ragMeasure = () => api('/api/rag/measure');
const runAttack = s => api('/api/attack?' + new URLSearchParams({ ...s, hop: s.hop ? 'on' : 'off' }));
const runEveryAttack = () => api('/api/attack/all');
async function listenerStatus() {
  try { const l = await (await fetch('http://localhost:9000/log')).json(); $('lstat').textContent = 'Listener on :9000 is up, ' + l.length + ' request(s) logged.'; }
  catch (e) { $('lstat').textContent = 'Listener on :9000 is not reachable. Image hits will not be logged.'; }
}
const clearListener = async () => { await api('/api/listener/clear', { method: 'POST' }); listenerStatus(); };

(async () => {
  try {
    const st = (await api('/api/info')).real_model;
    realEngine = st.default_engine; $('real').disabled = !st.ready;
    $('real-note').textContent = st.ready ? 'Uses ' + (realEngine === 'gemini' ? 'Gemini' : st.model) + ' with your own credentials. Each run is billed to you. The model may ignore the planted instruction.' : 'Not available: ' + st.message + '.';
  } catch (e) { $('real').disabled = true; }
})();
const askLibrary = q => api('/api/policy?' + new URLSearchParams({ q }));
// A real language model for the chat, when the server has a key. askModel.ready says whether it does.
const askModel = async messages => {
  const r = await api('/api/chat', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ messages, role: $('role') ? $('role').value : 'staff' }) });
  if (r.error) throw new Error(r.error);
  return r;
};
askModel.ready = api('/api/info').then(i => !!(i.chat && i.chat.ready), () => false);
