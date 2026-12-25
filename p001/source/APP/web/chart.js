/* Small SVG line chart with a hover and keyboard readout. */
function lineChart(el, o) {
  var W = Math.max(300, el.clientWidth || 640), H = o.h || 240, L = 48, R = 14, T = 14, B = 34, n = o.x.length;
  var X = function (i) { return L + (n < 2 ? 0 : i / (n - 1) * (W - L - R)); }, Y = function (v) { return T + (1 - (v - o.min) / (o.max - o.min)) * (H - T - B); };
  var path = function (a) { var on = false; return a.map(function (v, i) { if (v === null) { on = false; return ''; } var s = (on ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(v).toFixed(1); on = true; return s; }).join(''); };
  var s = '', k, g = 4;
  for (k = 0; k <= g; k++) { var v = o.min + (o.max - o.min) * k / g; s += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v) + '" y2="' + Y(v) + '" stroke="var(--line)"/><text x="' + (L - 8) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + o.fmt(v) + '</text>'; }
  var every = Math.ceil(n / Math.max(3, Math.floor(W / 80)));
  o.x.forEach(function (t, i) { if (i % every === 0) s += '<text x="' + X(i) + '" y="' + (H - 12) + '" text-anchor="middle">' + t + '</text>'; });
  (o.ctx || []).forEach(function (c) { s += '<path d="' + path(c) + '" fill="none" stroke="var(--ctx)" stroke-width="1.5" stroke-dasharray="4 4"/>'; });
  if (o.band) s += o.band.map(function (b, i) { return '<line x1="' + X(i) + '" x2="' + X(i) + '" y1="' + Y(b[0]) + '" y2="' + Y(b[1]) + '" stroke="var(--acc)" stroke-width="2" opacity=".45"/>'; }).join('');
  s += '<path d="' + path(o.y) + '" fill="none" stroke="var(--acc)" stroke-width="2" stroke-linejoin="round"/>';
  o.y.forEach(function (v, i) { if (v === null) return; var bad = o.flag && o.flag[i]; if (bad || o.dots) s += '<circle cx="' + X(i) + '" cy="' + Y(v) + '" r="' + (bad ? 6 : 4) + '" fill="var(--' + (bad ? 'bad' : 'acc') + ')" stroke="var(--card)" stroke-width="2"/>'; });
  el.className = 'ch';
  el.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" tabindex="0" role="img" aria-label="' + o.label + '">' + s + '<line class="cx" y1="' + T + '" y2="' + (H - B) + '" stroke="var(--mute)" visibility="hidden"/></svg><div class="tip" hidden></div>';
  var svg = el.firstChild, tip = el.lastChild, cx = svg.querySelector('.cx'), cur = 0;
  function show(i) { cur = Math.max(0, Math.min(n - 1, i)); var v = o.y[cur], px = X(cur) / W * el.clientWidth; cx.setAttribute('x1', X(cur)); cx.setAttribute('x2', X(cur)); cx.setAttribute('visibility', 'visible'); tip.hidden = false; tip.textContent = o.tip(cur); var hw = tip.offsetWidth / 2; tip.style.left = Math.max(hw, Math.min(el.clientWidth - hw, px)) + 'px'; tip.style.top = Math.max(44, Y(v === null ? o.min : v) / H * svg.clientHeight) + 'px'; }
  function hide() { tip.hidden = true; cx.setAttribute('visibility', 'hidden'); }
  svg.addEventListener('pointermove', function (e) { var r = svg.getBoundingClientRect(); show(Math.round(((e.clientX - r.left) / r.width * W - L) / (W - L - R) * (n - 1))); });
  svg.addEventListener('pointerleave', hide); svg.addEventListener('blur', hide); svg.addEventListener('focus', function () { show(cur); });
  svg.addEventListener('keydown', function (e) { if (e.key === 'ArrowRight') { show(cur + 1); e.preventDefault(); } if (e.key === 'ArrowLeft') { show(cur - 1); e.preventDefault(); } });
}
