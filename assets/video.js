// Fills each video's transcript. Clicking a line jumps to that moment.
document.querySelectorAll('ol[data-video]').forEach(async ol => {
  const name = ol.dataset.video, v = document.getElementById('v-' + name);
  try {
    (await (await fetch('assets/' + name + '.json')).json()).forEach(c => {
      const li = document.createElement('li'), a = document.createElement('a');
      a.href = '#v-' + name;
      a.textContent = Math.floor(c.t / 60) + ':' + String(Math.floor(c.t % 60)).padStart(2, '0') + '  ' + c.text;
      a.onclick = e => { e.preventDefault(); v.currentTime = c.t; v.play(); };
      li.append(a); ol.append(li);
    });
  } catch (e) { ol.closest('details').hidden = true; }
});
