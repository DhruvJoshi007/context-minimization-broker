// Python-server adapter: runs the Python code through /api/run and reads the real listener on :9000.
const MODE_NOTE = "This copy runs the Python code. The listener is a separate process on port 9000 and all traffic stays on this machine.";
let realEngine = 'real';
const api = async (path, opt) => (await fetch(path, opt)).json();
const runOne = (mode, filter, q = $('q').value, allow = $('allow') ? $('allow').checked : false, rag = null) => api('/api/run?' + new URLSearchParams({ question: q, variant: $('variant').value, mode, filter: filter ? 'on' : 'off', allowlist: allow ? 'on' : 'off', engine: $('real').checked && !rag ? realEngine : 'scripted',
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
