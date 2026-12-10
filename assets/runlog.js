// Run log shared by the Demo and Log pages. On the hosted copy runs are kept in this browser (localStorage).
// With the Python server running, the server's database is the log and this file only reads it.
const RunLog = (() => {
  const KEY = 'broker-runlog-v1', MAX = 300;
  const all = () => { try { return JSON.parse(localStorage.getItem(KEY)) || []; } catch (e) { return []; } };
  const save = rows => { try { localStorage.setItem(KEY, JSON.stringify(rows.slice(-MAX))); } catch (e) { /* storage full or blocked */ } };
  function add(r) {
    const rows = all(), id = (rows.length ? rows[rows.length - 1].id : 0) + 1;
    rows.push({ id, t: Date.now(), q: r.question, mode: r.mode, variant: (r.rag ? 'search/' : '') + r.variant, filter: r.filter ? 1 : 0, allowlist: r.allowlist ? 1 : 0, engine: 'scripted',
      in_ctx: r.privacy_budget.sensitive_in_context, needed: r.privacy_budget.needed, leaked: r.leaked_fields.length,
      purpose: r.purpose, audit: r.broker_audit || [] });
    save(rows);
    document.dispatchEvent(new CustomEvent('runlogged'));
    return id;
  }
  const clear = () => { localStorage.removeItem(KEY); document.dispatchEvent(new CustomEvent('runlogged')); };
  return { all, add, clear };
})();

(function () {
  const feed = document.getElementById('livefeed');
  if (!feed) return;
  const esc = s => String(s == null ? '' : s).replace(/[&<>]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]));
  async function rows() {
    try { const r = await fetch('/api/runs?since=0&limit=8'); if (r.ok) { const j = await r.json(); if (Array.isArray(j)) return { src: 'server', rows: j }; } } catch (e) { /* no server */ }
    return { src: 'browser', rows: RunLog.all().slice(-8).reverse() };
  }
  async function refresh() {
    const { src, rows: rs } = await rows();
    document.getElementById('livetag').textContent = src === 'server' ? 'saved on server' : 'saved in this browser';
    feed.innerHTML = rs.length ? rs.map(r => '<div class="lrow ' + (r.leaked ? 'lb' : 'lg') + '"><b>#' + r.id + '</b> ' + esc(r.mode) + ' / filter ' + (r.filter ? 'on' : 'off') + ' / allowlist ' + (r.allowlist ? 'on' : 'off') + ' / ' + esc(r.variant) +
      '<br>' + (r.q || r.question ? esc(r.q || r.question) + '<br>' : '') + r.in_ctx + ' fields held, <b>' + r.leaked + ' leaked</b></div>').join('') : '<p class="note">No runs yet. Ask the assistant something.</p>';
  }
  window.refreshLiveFeed = refresh;
  document.addEventListener('runlogged', refresh);
  refresh(); setInterval(refresh, 3000);
})();
