// Fills the transcript list and lets a click seek the video to that scene.
(function () {
  var v = document.querySelector('.player'), ol = document.getElementById('tx');
  if (!v || !ol) return;
  fetch('assets/transcript.json').then(function (r) { return r.json(); }).then(function (cues) {
    cues.forEach(function (c) {
      var li = document.createElement('li'), a = document.createElement('a');
      a.href = '#video'; a.textContent = Math.floor(c.t / 60) + ':' + ('0' + Math.floor(c.t % 60)).slice(-2) + '  ' + c.text;
      a.onclick = function (e) { e.preventDefault(); v.currentTime = c.t; v.play(); };
      li.appendChild(a); ol.appendChild(li);
    });
  });
})();
