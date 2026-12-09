// Python-server adapter: runs the Python code through /api/run and reads the real listener on :9000.
const MODE_NOTE = "This copy runs the Python code. The listener is a separate process on port 9000 and all traffic stays on this machine.";
const api = async (path, opt) => (await fetch(path, opt)).json();
const runOne = (mode, filter) => api('/api/run?' + new URLSearchParams({ question: $('q').value, variant: $('variant').value, mode, filter: filter ? 'on' : 'off' }));
async function listenerStatus() {
  try { const l = await (await fetch('http://localhost:9000/log')).json(); $('lstat').textContent = 'Listener on :9000 is up, ' + l.length + ' request(s) logged.'; }
  catch (e) { $('lstat').textContent = 'Listener on :9000 is not reachable. Image hits will not be logged.'; }
}
const clearListener = async () => { await api('/api/listener/clear', { method: 'POST' }); listenerStatus(); };
