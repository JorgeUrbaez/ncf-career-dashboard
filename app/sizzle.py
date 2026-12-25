"""Two showpiece graphics for the app, drawn as self-contained HTML/SVG:

- race_html(): "Race of the years", cumulative appointments by day of the academic year.
- schema_html(): "Inside the database", the star schema with live row counts.

Both receive counts only (no student rows). Colours are the Center's fixed brand colours.
"""
import json
import re

def _safe_js(js):
    """st.html sanitises <script> blocks and drops any whose text contains '<tag'. Inside our JS, every such
    '<' sits in a string literal, so writing it as backslash-x3c keeps the meaning and passes the check."""
    head, body = js.split("<script>", 1)
    body, tail = body.rsplit("</script>", 1)
    return head + "<script>" + re.sub(r"<(?=[/\w!])", lambda m: "\\x3c", body) + "</script>" + tail


# =============================== race of the years ===============================
_RACE_CSS = """
<style>
.rc { position: relative; background: #202944; color: #fff; border-radius: 32px; padding: clamp(1.4rem, 3.4vw, 3rem);
      margin: 0 0 1.4rem 0;
      font-family: 'Source Sans Pro', system-ui, sans-serif; }
.rc * { box-sizing: border-box; }
.rc .k { font: 500 1rem 'Fraunces',Georgia,serif; letter-spacing: .14em; text-transform: uppercase; color: #B3A369; margin: 0 0 .9rem; }
.rc h3 { font: 800 clamp(2.2rem, 5vw, 4.4rem)/.95 'Fraunces',Georgia,serif; letter-spacing: -.015em; margin: 0 0 .9rem; color: #fff; padding: 0; }
.rc .lead { font-size: 1.2rem; line-height: 1.45; color: #DCE3D5; max-width: 40rem; margin: 0; }
.rc .grid { display: grid; grid-template-columns: minmax(0, 1.9fr) minmax(250px, .9fr); gap: 2rem; margin-top: 1.8rem; align-items: start; }
.rc .bar { display: flex; align-items: flex-end; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin-bottom: .4rem; }
.rc .date { font: 800 clamp(2.6rem, 6vw, 4.6rem)/.9 'Fraunces',Georgia,serif; color: #E9D280; }
.rc .date small { display: block; font-size: .85rem; letter-spacing: .12em; text-transform: uppercase; color: #DCE3D5; font-weight: 500; margin-bottom: .4rem; }
.rc .ctl { display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
.rc button { font: 700 .92rem 'Fraunces',Georgia,serif; letter-spacing: .04em; border: 2px solid #B3A369; background: transparent;
      color: #fff; border-radius: 999px; padding: .45rem 1rem; cursor: pointer; transition: background .15s, color .15s, transform .15s; }
.rc button:hover { background: #E9D280; color: #202944; transform: translateY(-1px); }
.rc button.solid { background: #B3A369; color: #202944; }
.rc svg.chart { width: 100%; height: auto; display: block; overflow: visible; }
.rc input[type=range] { width: 100%; margin: .6rem 0 0; accent-color: #E9D280; }
.rc .verdict { margin: 1rem 0 0; font-size: 1.3rem; line-height: 1.4; min-height: 3.8rem; color: #fff; }
.rc .verdict b { font-family: 'Fraunces',Georgia,serif; font-weight: 800; background: linear-gradient(transparent 62%, rgba(233,210,128,.55) 62%); padding: 0 .1em; }
.rc .sh { font: 500 .9rem 'Fraunces',Georgia,serif; letter-spacing: .12em; text-transform: uppercase; color: #B3A369; margin: 0 0 .7rem; }
.rc .stand { position: relative; margin-top: .3rem; }
.rc .row { position: absolute; left: 0; right: 0; height: 40px; top: 0; display: grid; grid-template-columns: 1.6rem 1fr auto; gap: .6rem; align-items: center;
      transition: top .55s cubic-bezier(.2,.8,.2,1); padding: 0 .6rem; border-radius: 10px; background: rgba(255,255,255,.06); }
.rc .row .rk { font: 800 1rem 'Fraunces',Georgia,serif; color: #DCE3D5; opacity: .7; }
.rc .row .nm { font: 700 1rem 'Fraunces',Georgia,serif; display: flex; align-items: center; gap: .5rem; white-space: nowrap; }
.rc .row .nm i { width: 14px; height: 14px; border-radius: 4px; display: inline-block; flex: none; }
.rc .row .nm em { font-style: normal; font-weight: 500; font-size: .78rem; color: #DCE3D5; opacity: .8; }
.rc .row .ct { font: 800 1.15rem 'Fraunces',Georgia,serif; font-variant-numeric: tabular-nums; }
.rc .row.cur { background: rgba(233,210,128,.18); box-shadow: inset 0 0 0 2px #E9D280; }
.rc .cap { font-size: .95rem; color: #DCE3D5; margin: 1rem 0 0; line-height: 1.45; }
.rc .tech { font-size: .85rem; color: #BAC6B1; margin: 1.4rem 0 0; line-height: 1.5; max-width: 62rem; opacity: .9; }
.rc .dl { display: flex; gap: .6rem; flex-wrap: wrap; margin-top: 1rem; }
.rc .rc-svg { position: relative; }
.rc .toast { position: absolute; left: 50%; top: 8px; transform: translate(-50%, -16px) scale(.88); opacity: 0; z-index: 3; pointer-events: none;
      width: max-content; max-width: 92%; text-align: center; background: #E9D280; color: #202944; padding: .5rem 1.2rem; border-radius: 999px;
      font: 800 1.05rem/1.25 'Fraunces',Georgia,serif; box-shadow: 0 10px 28px rgba(0,0,0,.4);
      transition: opacity .3s, transform .4s cubic-bezier(.2,1.5,.4,1); }
.rc .toast.on { opacity: 1; transform: translate(-50%, 0) scale(1); }
.rc .row .fill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; border-radius: 10px; opacity: .3; pointer-events: none; }
.rc .row > span { position: relative; }
.rc .row:first-child { }
.rc .row.lead1 .rk { color: #E9D280; opacity: 1; }
.rc .row.lead1 { box-shadow: inset 0 0 0 1.5px rgba(233,210,128,.55); }
@keyframes rc-pl { 0% { r: 8; opacity: 1; } 100% { r: 22; opacity: 0; } }
.rc .pl { animation: rc-pl 1.6s ease-out infinite; }
@media (max-width: 900px) { .rc .grid { grid-template-columns: 1fr; } }
/* laptop-height screens: tighten so the whole race fits in one view */
@media (min-width: 901px) and (max-height: 1000px) {
  .rc { padding-top: 1.3rem; padding-bottom: 1.1rem; }
  .rc .k { margin-bottom: .4rem; }
  .rc h3 { font-size: 2.5rem; margin-bottom: .5rem; }
  .rc h3 br { display: none; }
  .rc .grid { margin-top: .9rem; }
  .rc .date { font-size: 3.2rem; }
  .rc .verdict { margin-top: .5rem; min-height: 2rem; font-size: 1.15rem; }
  .rc .tech { margin-top: .7rem; }
  .rc .dl { margin-top: .6rem; }
}
@media (prefers-reduced-motion: reduce) { .rc .pl { animation: none; } .rc .row { transition: none; } }
</style>"""

_RACE_BODY = """
<div class="rc" id="rc">
  <p class="k">Race of the years</p>
  <h3>Every year,<br> same starting line.</h3>
  <p class="lead">Each line is one academic year, counting appointments from July 1. Press play and watch this year run against every year before it.</p>
  <div class="grid">
    <div>
      <div class="bar">
        <div class="date"><small>Day of the academic year</small><span class="rc-date">Jul 1</span></div>
        <div class="ctl">
          <button class="solid rc-play" type="button">Play</button>
          <button class="rc-restart" type="button">Restart</button>
          <button class="rc-spd" type="button" title="Playback speed">1x</button>
        </div>
      </div>
      <div class="rc-svg"></div>
      <input class="rc-scrub" type="range" min="0" max="365" step="1" value="0" aria-label="Scrub through the academic year">
      <p class="verdict rc-verdict"></p>
    </div>
    <div>
      <p class="sh">Standings on this date</p>
      <div class="stand rc-stand"></div>
    </div>
  </div>
  <div class="dl">
    <button class="rc-png" type="button">Download chart (PNG)</button>
    <button class="rc-csv" type="button">Download data (CSV)</button>
  </div>
</div>"""

_RACE_JS = """
<script>
(function(){
  var DATA = __DATA__;
  var root = document.getElementById('rc');
  if (!root) { setTimeout(arguments.callee, 150); return; }
  var $ = function(c){ return root.querySelector('.rc-' + c); };
  var NF = function(n){ return Math.round(n).toLocaleString('en-US'); };
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cum = DATA.cum, CUR = DATA.cur, TODAY = DATA.today, END = 365;
  var years = Object.keys(cum).map(Number).sort(function(a,b){return a-b;});
  var LAST = CUR - 1;
  var lab = function(ay){ return (ay-1) + '-' + String(ay).slice(2); };
  var BASE = new Date(2025, 6, 1);
  var dstr = function(d){ var x = new Date(BASE); x.setDate(x.getDate() + Math.floor(d)); return x.toLocaleDateString('en-US', {month:'short', day:'numeric'}); };
  var ayEnd = function(a){ return a === CUR ? TODAY : END; };
  var val = function(a, t){ return cum[a][Math.min(Math.floor(t), ayEnd(a))]; };

  var W = 1000, H = 520, L = 62, R = 24, T = 18, B = 44;
  var YMAX = Math.ceil(Math.max.apply(null, years.map(function(a){ return cum[a][ayEnd(a)]; })) / 500) * 500;
  var x = function(d){ return L + d / END * (W - L - R); };
  var y = function(v){ return T + (1 - v / YMAX) * (H - T - B); };

  var older = years.filter(function(a){ return a !== CUR && a !== LAST; });
  var pal = ['#6E7F96', '#7FA9C6', '#8FA384', '#BAC6B1', '#9AA9C0', '#A9B8A0'], col = {};
  older.forEach(function(a, i){ col[a] = pal[i % pal.length]; });
  col[LAST] = '#E9D280'; col[CUR] = '#FFFFFF';

  var FONT = "Source Sans Pro, Arial, sans-serif";
  var host = $('svg'), svg, h = '';
  var txt = function(attrs, s){ return '<text ' + attrs + ' fill="#DCE3D5" font-family="' + FONT + '">' + s + '</text>'; };
  h += '<defs><filter id="rcgl" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>' +
       '<linearGradient id="rcag" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".30"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient></defs>';
  for (var v = 0; v <= YMAX; v += 500) {
    h += '<line x1="' + L + '" x2="' + (W-R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="rgba(255,255,255,.12)"/>' +
         txt('x="' + (L-10) + '" y="' + (y(v)+5) + '" text-anchor="end" font-size="14"', NF(v));
  }
  [['Jul',0],['Aug',31],['Sep',62],['Oct',92],['Nov',123],['Dec',153],['Jan',184],['Feb',215],['Mar',243],['Apr',274],['May',304],['Jun',335]]
    .forEach(function(m){ h += txt('x="' + x(m[1]) + '" y="' + (H-14) + '" font-size="14"', m[0]); });
  h += '<line class="cursor" x1="0" x2="0" y1="' + T + '" y2="' + (H-B) + '" stroke="#E9D280" stroke-width="1.5" stroke-dasharray="4 5" opacity=".7"/>';
  h += '<line x1="' + x(TODAY) + '" x2="' + x(TODAY) + '" y1="' + T + '" y2="' + (H-B) + '" stroke="#fff" stroke-width="1" stroke-dasharray="2 5" opacity=".35"/>';
  h += txt('x="' + (x(TODAY)+6) + '" y="' + (T+14) + '" font-size="13" opacity=".75"', 'latest data');
  years.forEach(function(a){
    var w = a === CUR ? 5 : a === LAST ? 4 : 2.5, op = (a === CUR || a === LAST) ? 1 : .85;
    if (a === CUR) h += '<path class="ar" fill="url(#rcag)" stroke="none"/>';
    if (a === CUR || a === LAST) h += '<path class="gl' + a + '" fill="none" stroke="' + col[a] + '" stroke-width="' + (w * 3) + '" stroke-linecap="round" stroke-linejoin="round" opacity=".38" filter="url(#rcgl)"/>';
    h += '<path class="ln' + a + '" fill="none" stroke="' + col[a] + '" stroke-width="' + w + '" stroke-linecap="round" stroke-linejoin="round" opacity="' + op + '"/>';
    h += '<circle class="hd' + a + '" r="' + (a === CUR ? 8 : 5) + '" fill="' + col[a] + '" stroke="#202944" stroke-width="2"/>';
  });
  h += '<circle class="pulse" r="8" fill="none" stroke="#fff" stroke-width="2" opacity="0"/>';
  [CUR, LAST].forEach(function(a){ h += '<text class="hl' + a + '" font-size="15" font-weight="800" fill="' + col[a] + '" font-family="' + FONT + '" paint-order="stroke" stroke="#202944" stroke-width="4">' + lab(a) + '</text>'; });
  h += '<g class="fx"></g>';
  var ARIA = 'Line chart. x: day of the academic year, day 0 = Jul 1. y: running total of completed, non-cancelled appointments in that year. One line per year from 2019-20; 2018-19 is left out because the data begins in October 2018. Rank and percent change compare the same calendar day in every year. Handshake supplies appointments through Jul 31, 2025 and Symplicity after that; the two systems do not overlap.';
  host.innerHTML = '<svg class="chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + ARIA + '">' + h + '</svg>';
  svg = host.firstChild;
  var toastEl = document.createElement('div'); toastEl.className = 'toast'; host.appendChild(toastEl);
  var tmo, parts = [], fx = svg.querySelector('.fx'), prevRank = 0, finished = false;
  var toast = function(s){ if (reduce) return; toastEl.innerHTML = s; toastEl.classList.add('on'); clearTimeout(tmo); tmo = setTimeout(function(){ toastEl.classList.remove('on'); }, 2800); };
  var burst = function(px, py){
    if (reduce) return;
    var cols = ['#E9D280', '#FFFFFF', '#B3A369', '#BAC6B1'];
    for (var i = 0; i < 22; i++) {
      var c = document.createElementNS('http://www.w3.org/2000/svg', 'circle'), ang = Math.random() * 6.283, sp = 90 + Math.random() * 190;
      c.setAttribute('r', 2.5 + Math.random() * 3); c.setAttribute('fill', cols[i % 4]); fx.appendChild(c);
      parts.push({e: c, x: px, y: py, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - 60, life: 1});
    }
  };
  var stepFx = function(dt){
    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i]; p.life -= dt * 1.1; p.vy += 260 * dt; p.x += p.vx * dt; p.y += p.vy * dt;
      if (p.life <= 0) { p.e.remove(); parts.splice(i, 1); continue; }
      p.e.setAttribute('cx', p.x); p.e.setAttribute('cy', p.y); p.e.setAttribute('opacity', p.life);
    }
  };
  var q = function(c){ return svg.querySelector('.' + c); };

  var stand = $('stand');
  stand.style.height = (years.length * 46) + 'px';
  years.forEach(function(a){
    var r = document.createElement('div'); r.className = 'row' + (a === CUR ? ' cur' : ''); r.setAttribute('data-ay', a);
    r.innerHTML = '<span class="fill" style="background:' + col[a] + '"></span><span class="rk"></span><span class="nm"><i style="background:' + col[a] + '"></i>' + lab(a) + (a === CUR ? ' <em>so far</em>' : '') + '</span><span class="ct">0</span>';
    stand.appendChild(r);
  });
  var rows = {}; stand.querySelectorAll('.row').forEach(function(r){ rows[r.getAttribute('data-ay')] = r; });

  var t = 0, playing = false, speed = 1, lastTs = 0, started = false, speeds = [1, 2, 0.5], si = 0;
  var playBtn = $('play'), scrub = $('scrub');

  function draw(){
    var ti = Math.min(t, END);
    years.forEach(function(a){
      var n = Math.floor(Math.min(ti, ayEnd(a))), d = 'M' + x(0) + ' ' + y(0);
      for (var i = 1; i <= n; i++) d += 'L' + x(i).toFixed(1) + ' ' + y(cum[a][i]).toFixed(1);
      q('ln' + a).setAttribute('d', d);
      var hd = q('hd' + a); hd.setAttribute('cx', x(n)); hd.setAttribute('cy', y(cum[a][n]));
      var g = q('gl' + a); if (g) g.setAttribute('d', d);
      if (a === CUR) q('ar').setAttribute('d', d + 'L' + x(n).toFixed(1) + ' ' + y(0) + 'Z');
      var hl = q('hl' + a);
      if (hl) { var right = x(n) > W - 110; hl.setAttribute('x', x(n) + (right ? -12 : 12)); hl.setAttribute('y', y(cum[a][n]) - 12);
                hl.setAttribute('text-anchor', right ? 'end' : 'start'); hl.setAttribute('opacity', n < 6 ? 0 : 1); }
    });
    var c = q('cursor'); c.setAttribute('x1', x(ti)); c.setAttribute('x2', x(ti));
    $('date').textContent = dstr(ti);
    var order = years.map(function(a){ return {a: a, v: val(a, ti)}; }).sort(function(p, r){ return r.v - p.v; }), top = Math.max(1, order[0].v);
    order.forEach(function(o, i){
      var r = rows[o.a]; r.style.top = (i * 46) + 'px'; r.children[1].textContent = i + 1; r.children[3].textContent = NF(o.v);
      r.children[0].style.width = (o.v / top * 100).toFixed(1) + '%'; r.classList.toggle('lead1', i === 0 && ti > 2);
    });
    var p = q('pulse');
    if (ti >= TODAY) { p.setAttribute('cx', x(TODAY)); p.setAttribute('cy', y(cum[CUR][TODAY])); p.setAttribute('opacity', '1'); p.setAttribute('class', 'pulse pl'); }
    else { p.setAttribute('opacity', '0'); p.setAttribute('class', 'pulse'); }
    var tt = Math.min(ti, TODAY);
    var sorted = years.map(function(a){ return {a: a, v: val(a, tt)}; }).sort(function(p, r){ return r.v - p.v; });
    var rank = sorted.findIndex(function(o){ return o.a === CUR; }) + 1;
    if (tt < 3 || !playing) { prevRank = tt < 3 ? 0 : rank; }
    else {
      if (prevRank && rank < prevRank && tt < TODAY && tt >= 40) {
        toast('Passed ' + lab(sorted[rank].a) + '!');
        var nn = Math.floor(tt); burst(x(nn), y(cum[CUR][nn]));
      }
      prevRank = rank;
    }
    var now = val(CUR, tt), prev = val(LAST, tt), ch = prev ? (now - prev) / prev * 100 : 0;
    var ord = ['', '1st', '2nd', '3rd'][rank] || rank + 'th';
    $('verdict').innerHTML = tt < 3 ? 'Everyone starts at zero on July 1.' :
      'On <b>' + dstr(tt) + '</b>, ' + lab(CUR) + ' is <b>' + ord + '</b> of ' + years.length + ' years: <b>' + NF(now) + '</b> appointments, ' +
      (prev < 50 ? 'against ' + NF(prev) + ' for ' + lab(LAST) + ' by the same date.' :
        (ch >= 0 ? 'up' : 'down') + ' <b>' + Math.abs(ch).toFixed(0) + '%</b> on ' + lab(LAST) + ' (' + NF(prev) + ') by the same date.') +
      (ti > TODAY ? ' <span style="opacity:.8">The year in progress stops here; the others keep running.</span>' : '');
    scrub.value = ti;
  }
  function frame(ts){
    if (!document.body.contains(root)) return;           /* page changed: stop quietly */
    var dt = Math.min(.05, (ts - lastTs) / 1000 || 0);
    stepFx(dt);
    if (playing) {
      t += dt * 12.5 * speed;           /* about 30 s for a full year at 1x (was 12 s) */
      if (t >= END) {
        t = END; playing = false; playBtn.textContent = 'Replay';
        var best = years.filter(function(a){ return a !== CUR; }).sort(function(p, r){ return cum[r][END] - cum[p][END]; })[0];
        toast('Biggest year so far: ' + lab(best) + ', ' + NF(cum[best][END]) + ' appointments');
        burst(x(END), y(cum[best][END]));
      }
    }
    lastTs = ts; draw(); requestAnimationFrame(frame);
  }
  playBtn.onclick = function(){ if (t >= END) t = 0; playing = !playing; playBtn.textContent = playing ? 'Pause' : 'Play'; };
  $('restart').onclick = function(){ t = 0; prevRank = 0; playing = true; playBtn.textContent = 'Pause'; };
  $('spd').onclick = function(e){ si = (si + 1) % speeds.length; speed = speeds[si]; e.target.textContent = speed + 'x'; };
  scrub.oninput = function(){ t = +scrub.value; playing = false; playBtn.textContent = 'Play'; };
  if (reduce) { t = END; }
  else new IntersectionObserver(function(es, ob){ es.forEach(function(e){
    if (e.isIntersecting && !started) { started = true; playing = true; playBtn.textContent = 'Pause'; ob.disconnect(); } }); }, {threshold: .45}).observe(svg);
  requestAnimationFrame(frame);

  /* ---- downloads: PNG of the chart as drawn now (3x), and the plotted data as CSV ---- */
  function save(blob, name){
    var u = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function(){ URL.revokeObjectURL(u); }, 2000);
  }
  $('csv').onclick = function(){
    var lines = ['academic_year,day_of_academic_year,date_label,cumulative_appointments'];
    years.forEach(function(a){ for (var i = 0; i <= ayEnd(a); i++) lines.push(lab(a) + ',' + i + ',' + dstr(i) + ',' + cum[a][i]); });
    save(new Blob([lines.join('\\n')], {type: 'text/csv'}), 'ncf_career_center_race_of_the_years.csv');
  };
  $('png').onclick = function(){
    var PH = H + 70, s = '<svg xmlns="http://www.w3.org/2000/svg" width="' + W + '" height="' + PH + '" viewBox="0 -50 ' + W + ' ' + PH + '">' +
      '<rect x="0" y="-50" width="' + W + '" height="' + PH + '" fill="#202944"/>' +
      '<text x="' + L + '" y="-22" font-size="24" font-weight="800" fill="#E9D280" font-family="' + FONT + '">Appointments by day of the academic year</text>' +
      '<text x="' + L + '" y="-4" font-size="13" fill="#DCE3D5" font-family="' + FONT + '">NCF Career Center. Cancelled appointments not counted. Data through ' + DATA.through + '.</text>' +
      svg.innerHTML;
    var lx = W - R - 150; years.forEach(function(a, i){
      s += '<rect x="' + lx + '" y="' + (H - 190 + i * 20) + '" width="12" height="12" rx="3" fill="' + col[a] + '"/>' +
           '<text x="' + (lx + 20) + '" y="' + (H - 179 + i * 20) + '" font-size="14" fill="#fff" font-family="' + FONT + '">' + lab(a) + (a === CUR ? ' (so far)' : '') + '</text>'; });
    s += '</svg>';
    var img = new Image();
    img.onload = function(){
      var k = 3, cv = document.createElement('canvas'); cv.width = W * k; cv.height = PH * k;
      var g = cv.getContext('2d'); g.drawImage(img, 0, 0, cv.width, cv.height);
      cv.toBlob(function(b){ save(b, 'ncf_career_center_race_of_the_years.png'); }, 'image/png');
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(s);
  };
})();
</script>"""


def race_html(cum, cur, today, through):
    """cum: {ay: [cumulative appointments for day 0..365]}; today = day index of the latest data."""
    data = json.dumps({"cum": {str(k): v for k, v in cum.items()}, "cur": cur, "today": today, "through": through})
    return _RACE_CSS + _RACE_BODY + _safe_js(_RACE_JS.replace("__DATA__", data))


# =============================== inside the database ===============================
_DB_CSS = """
<style>
.db { background: #EEF2EA; border-radius: 28px; padding: clamp(1rem, 2.6vw, 2.2rem); margin: .4rem 0 1rem;
      font-family: 'Source Sans Pro', system-ui, sans-serif; color: #202944; }
.db svg.dg { width: 100%; height: auto; display: block; overflow: visible; }
.db svg text { font-family: 'Fraunces', Georgia, serif; }
.db .mono { font-family: ui-monospace, Consolas, 'Courier New', monospace !important; font-size: 13.5px; fill: #4A5873; }
.db .mono .key { font-weight: 800; fill: #202944; }
.db .card { cursor: pointer; transition: opacity .25s; }
.db .card:hover rect.body { stroke-width: 3.5; }
.db svg.hov .card { opacity: .35; } .db svg.hov .card.on { opacity: 1; }
.db .jn { fill: none; stroke-width: 2.5; stroke-dasharray: 600; stroke-dashoffset: 600; transition: opacity .25s, stroke-width .25s; }
.db.go .jn { stroke-dashoffset: 0; transition: stroke-dashoffset 1.3s ease .5s, opacity .25s, stroke-width .25s; }
.db svg.hov .jn, .db svg.hov .mk { opacity: .15; } .db svg.hov .jn.on { opacity: 1; stroke-width: 4; } .db svg.hov .mk.on { opacity: 1; stroke-width: 3.6; }
.db .mk { fill: none; stroke-width: 2.5; stroke-linecap: round; stroke-linejoin: round; transition: opacity .25s, stroke-width .25s; }
.db .rv { opacity: 0; transform: translateY(14px); transition: opacity .7s, transform .7s; }
.db.go .rv { opacity: 1; transform: none; }
.db.go .r2 { transition-delay: .15s; } .db.go .r3 { transition-delay: .3s; } .db.go .r4 { transition-delay: .45s; }
.db .info { min-height: 4.4rem; margin: 1rem 0 0; font-size: 1.2rem; line-height: 1.4; }
.db .info b { font-family: 'Fraunces', Georgia, serif; }
.db .legend { display: flex; gap: .8rem 1.8rem; flex-wrap: wrap; align-items: center; font-size: .95rem; color: #34435F; margin-top: .6rem; }
.db .legend > span { display: inline-flex; align-items: center; gap: .5rem; }
.db .legend i { display: inline-block; width: 14px; height: 14px; border-radius: 4px; }
.db .legend svg { width: 96px; height: 34px; display: inline-block; overflow: visible; }
.db .legend code { font-family: ui-monospace, Consolas, monospace; font-weight: 800; color: #202944; background: #fff; border-radius: 6px; padding: .05rem .4rem; }
@media (prefers-reduced-motion: reduce) { .db .rv { opacity: 1; transform: none; transition: none; } .db .jn { stroke-dashoffset: 0; } }
</style>"""

# crow's-foot marks. "one" = a single bar across the line; "many" = three prongs fanning to the table edge.
_NAVY, _SAGE_D = "#202944", "#7B8F6E"

_DB_SVG = """<svg class="dg" id="dbsvg" viewBox="0 0 1000 480" role="img"
     aria-label="Star schema: one table of appointments linked to student, appointment type and staff tables. One student has many appointments.">

<path class="jn" id="dj1" stroke="#202944" d="M270 300 H330"/>
<path class="jn" id="dj2" stroke="#202944" d="M500 112 V150"/>
<path class="jn" id="dj3" stroke="#202944" d="M670 263 H730"/>
<path class="jn" id="dj4" stroke="#B3A369" d="M730 407 H670"/>
<path class="jn" id="dj5" stroke="#7B8F6E" d="M145 112 V150"/>

<g class="mk rv r4" data-j="dj1" stroke="#202944"><path d="M283 291 V309"/><path d="M313 300 L330 288 M313 300 L330 300 M313 300 L330 312"/></g>
<g class="mk rv r4" data-j="dj2" stroke="#202944"><path d="M491 124 H509"/><path d="M500 135 L488 150 M500 135 L500 150 M500 135 L512 150"/></g>
<g class="mk rv r4" data-j="dj3" stroke="#202944"><path d="M687 263 L670 251 M687 263 L670 263 M687 263 L670 275"/><path d="M717 254 V272"/></g>
<g class="mk rv r4" data-j="dj5" stroke="#7B8F6E"><path d="M136 124 H154"/><path d="M145 135 L133 150 M145 135 L145 150 M145 135 L157 150"/></g>

<g class="rv r4" font-size="12" fill="#56647C">
  <text x="512" y="137">event_type_id</text>
  <text x="700" y="250" text-anchor="middle">staff_id</text>
  <text x="157" y="137">major_id</text>
  <text x="300" y="283" text-anchor="middle" font-size="8.5" letter-spacing="-.2">student_id</text>
</g>

<g class="card rv r1" data-j="dj5" data-info="<b>dim_major</b> &middot; __MAJORS__ majors. Lets a student be grouped by major. Reference table, loaded once.">
  <rect class="body" x="20" y="22" width="250" height="90" rx="18" fill="#fff" stroke="#7B8F6E" stroke-width="2.5"/>
  <text x="40" y="52" font-size="19" font-weight="800" fill="#202944">dim_major</text>
  <text x="40" y="76" font-size="14" fill="#34435F">__MAJORS__ majors</text>
  <text class="mono" x="40" y="98">major_name &middot; department</text>
</g>

<g class="card rv r2" data-j="dj1,dj5" data-info="<b>v_student</b> &middot; __STUDENTS__ students. The app only ever sees this safe view: class level, status, major. The columns with names, emails and N-numbers stay behind the lock and are not readable by the app's database role.">
  <rect class="body" x="20" y="150" width="250" height="300" rx="18" fill="#fff" stroke="#202944" stroke-width="2.5"/>
  <path d="M20 168 a18 18 0 0 1 18 -18 H252 a18 18 0 0 1 18 18 V195 H20Z" fill="#202944"/>
  <text x="40" y="178" font-size="19" font-weight="800" fill="#fff">v_student</text>
  <text x="250" y="178" font-size="14" text-anchor="end" fill="#E9D280" font-weight="800">__STUDENTS__</text>
  <g class="mono">
    <text class="key" x="40" y="219">student_id</text>
    <text x="40" y="243">class_level</text><text x="40" y="267">degree_level</text>
    <text x="40" y="291">status</text><text x="40" y="315">is_alumnus</text>
    <text x="40" y="339">graduation_date</text><text class="key" x="40" y="363">major_id</text>
  </g>
  <rect x="34" y="378" width="222" height="58" rx="12" fill="#EEF2EA" stroke="#8F9C8A" stroke-dasharray="5 4"/>
  <g stroke="#56647C" stroke-width="2" fill="none"><rect x="48" y="398" width="14" height="11" rx="2" fill="#56647C"/><path d="M51 398 v-4 a4 4 0 0 1 8 0 v4"/></g>
  <text x="72" y="400" font-size="13" fill="#34435F" font-weight="800">Kept out of the app</text>
  <text x="72" y="418" font-size="13" fill="#56647C">name &middot; email &middot; N-number</text>
</g>

<g class="card rv r2" data-j="dj2" data-info="<b>dim_eventtype</b> &middot; __TYPES__ appointment types: the Center's own grouping of the many types the two systems record.">
  <rect class="body" x="370" y="22" width="260" height="90" rx="18" fill="#fff" stroke="#7B8F6E" stroke-width="2.5"/>
  <text x="390" y="52" font-size="19" font-weight="800" fill="#202944">dim_eventtype</text>
  <text x="390" y="76" font-size="14" fill="#34435F">__TYPES__ appointment types</text>
  <text class="mono" x="390" y="98">category &middot; subtype</text>
</g>

<g class="card rv" data-j="dj1,dj2,dj3,dj4" data-info="<b>fact_engagement</b> &middot; __FACT__ rows stored. One row per student per appointment. __CANCELLED__ are cancelled: they stay in the table but are never counted. Every row remembers which system it came from.">
  <rect class="body" x="330" y="150" width="340" height="300" rx="18" fill="#fff" stroke="#B3A369" stroke-width="3.5"/>
  <path d="M330 168 a18 18 0 0 1 18 -18 H652 a18 18 0 0 1 18 18 V195 H330Z" fill="#B3A369"/>
  <text class="hd" x="350" y="178" font-size="19" font-weight="800" fill="#202944">fact_engagement</text>
  <text class="hd" x="652" y="178" font-size="14" text-anchor="end" fill="#202944" font-weight="800">__FACT__</text>
  <g class="mono">
    <text class="key" x="350" y="219">student_id</text><text class="key" x="350" y="243">event_type_id</text><text class="key" x="350" y="267">staff_id</text>
    <text x="350" y="291">event_date</text><text x="350" y="315">event_time</text>
    <text x="350" y="339">meeting_format</text><text x="350" y="363">walk_in</text>
    <text x="350" y="387">cancelled</text><text x="350" y="411">source_system</text>
  </g>
  <text x="652" y="437" font-size="12" text-anchor="end" fill="#56647C">one row = one appointment</text>
</g>

<g class="card rv r3" data-j="dj3" data-info="<b>dim_staff</b> &middot; __STAFF__ staff members who ran appointments. Used for workload only; no staff names appear on this site.">
  <rect class="body" x="730" y="215" width="250" height="90" rx="18" fill="#fff" stroke="#7B8F6E" stroke-width="2.5"/>
  <text x="750" y="245" font-size="19" font-weight="800" fill="#202944">dim_staff</text>
  <text x="750" y="269" font-size="14" fill="#34435F">__STAFF__ staff members</text>
  <text class="mono" x="750" y="291">role &middot; active</text>
</g>

<g class="card rv r3" data-j="dj4" data-info="<b>Two source systems.</b> Handshake supplied __HS__ appointments (Oct 2018 to Jul 2025) and Symplicity __SY__ (Aug 2025 on), counting only non-cancelled ones. They do not overlap, so nothing is counted twice.">
  <rect class="body" x="730" y="340" width="250" height="110" rx="18" fill="#fff" stroke="#B3A369" stroke-width="2.5"/>
  <text x="750" y="368" font-size="13" letter-spacing="2" fill="#56647C">source_system</text>
  <rect x="750" y="380" width="210" height="26" rx="13" fill="#BAC6B1"/>
  <text class="hd" x="764" y="398" font-size="14" font-weight="800" fill="#202944">handshake &middot; __HS__</text>
  <rect x="750" y="414" width="210" height="26" rx="13" fill="#B3A369"/>
  <text class="hd" x="764" y="432" font-size="14" font-weight="800" fill="#202944">symplicity &middot; __SY__</text>
</g>
</svg>
<p class="info" id="dbinfo">Hover or tap a card.</p>
<div class="legend">
  <span><i style="background:#B3A369"></i>table of visits (fact)</span>
  <span><i style="background:#fff;border:2px solid #7B8F6E"></i>lookup tables (dimensions)</span>
  <span><code>bold</code> = key column that links tables</span>
  <span>
    <svg viewBox="0 0 96 34" aria-hidden="true">
      <g stroke="#202944" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round">
        <path d="M6 14 H90"/><path d="M16 6 V22"/><path d="M62 14 L88 3 M62 14 L88 14 M62 14 L88 25"/></g>
      <text x="16" y="33" text-anchor="middle" font-size="10" fill="#56647C" font-family="Arial, sans-serif">one</text>
      <text x="76" y="33" text-anchor="middle" font-size="10" fill="#56647C" font-family="Arial, sans-serif">many</text>
    </svg>
    one student, many appointments
  </span>
</div>"""

_DB_JS = """
<script>
(function(){
  var box = document.getElementById('db');
  if (!box) { setTimeout(arguments.callee, 150); return; }
  box.innerHTML = __MARKUP__;
  var svg = document.getElementById('dbsvg'), info = document.getElementById('dbinfo'), dflt = 'Hover or tap a card.';
  svg.querySelectorAll('.card[data-info]').forEach(function(c){
    c.addEventListener('mouseenter', function(){
      svg.classList.add('hov'); c.classList.add('on');
      (c.getAttribute('data-j') || '').split(',').filter(Boolean).forEach(function(j){
        var p = document.getElementById(j); if (p) p.classList.add('on');
        svg.querySelectorAll('.mk[data-j="' + j + '"]').forEach(function(m){ m.classList.add('on'); });
      });
      info.innerHTML = c.getAttribute('data-info');
    });
    c.addEventListener('mouseleave', function(){
      svg.classList.remove('hov'); svg.querySelectorAll('.on').forEach(function(n){ n.classList.remove('on'); }); info.textContent = dflt;
    });
  });
  var go = function(){ box.classList.add('go'); };
  if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) go();
  else { new IntersectionObserver(function(es, ob){ es.forEach(function(e){ if (e.isIntersecting) { go(); ob.disconnect(); } }); }, {threshold: .2}).observe(box);
         setTimeout(go, 6000); }
})();
</script>"""


def schema_html(c):
    """c: dict of counts from db.schema_counts() (keys fact_rows, cancelled, students, types, staff, majors, src:*)."""
    n = lambda k: f"{int(c.get(k, 0)):,}"
    s = _DB_SVG
    for token, val in {
        "__FACT__": n("fact_rows"), "__CANCELLED__": n("cancelled"), "__STUDENTS__": n("students"),
        "__TYPES__": n("types"), "__STAFF__": n("staff"), "__MAJORS__": n("majors"),
        "__HS__": n("src:handshake"), "__SY__": n("src:symplicity"),
    }.items():
        s = s.replace(token, val)
    return _DB_CSS + '<div class="db" id="db"></div>' + _safe_js(_DB_JS.replace("__MARKUP__", json.dumps(s)))


# =============================== motion for the "Our numbers" pages ===============================
# One small script, installed once per page load: counts the KPI values up, and tags charts, section
# titles and tables so CSS (see FX_CSS in app.py) can grow bars, draw lines and fade things in as they
# scroll into view. Without JS nothing is hidden, so the pages stay readable.
_FX_JS = """<script>
(function () {
  if (window.__ncfFx) window.__ncfFx();
  var alive = true, tmr = 0, seen = new WeakSet(), counted = new WeakSet();
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce) return;
  var io = new IntersectionObserver(function (es) {
    es.forEach(function (e) {
      if (e.isIntersecting) { e.target.classList.add('fx-go'); io.unobserve(e.target); }
    });
  }, { threshold: 0.12 });
  function reg(el, extra) {
    if (seen.has(el)) return;
    seen.add(el);
    // what is already on screen stays put: hiding it made every tab switch flash empty
    if (el.getBoundingClientRect().top < window.innerHeight * 0.95) return;
    el.classList.add('fx-r');
    if (extra) el.classList.add(extra);
    io.observe(el);
  }
  function fmt(n, dec) {
    return n.toLocaleString('en-US', { minimumFractionDigits: dec, maximumFractionDigits: dec });
  }
  function count(el) {
    if (counted.has(el) || el.children.length) return;
    counted.add(el);
    var m = el.textContent.match(/^([^0-9]*)([0-9][0-9,]*(?:[.][0-9]+)?)(.*)$/);
    if (!m) return;
    var to = parseFloat(m[2].replace(/,/g, '')), dec = (m[2].split('.')[1] || '').length;
    var comma = m[2].indexOf(',') !== -1, t0 = performance.now(), d = 1200;
    (function f(t) {
      if (!alive) return;
      var k = Math.min(1, (t - t0) / d), e = 1 - Math.pow(1 - k, 4), v = to * e;
      el.textContent = m[1] + (comma ? fmt(v, dec) : v.toFixed(dec)) + m[3];
      if (k < 1) requestAnimationFrame(f); else el.textContent = m[1] + m[2] + m[3];
    })(t0);
  }
  function scan() {
    tmr = 0;
    if (!alive) return;
    document.querySelectorAll('.kpi .v').forEach(count);
    document.querySelectorAll('.sec, .take').forEach(function (el) { reg(el); });
    document.querySelectorAll('[data-testid="stPlotlyChart"]').forEach(function (w) {
      var gd = w.querySelector('.js-plotly-plot');
      if (!gd || !gd.data || !gd.data.length) return;
      var d = gd.data, kind = '';
      if (d.some(function (t) { return t.type === 'bar'; })) kind = d[0].orientation === 'h' ? 'fx-h' : 'fx-v';
      else if (d.some(function (t) { return t.type === 'scatter'; })) kind = 'fx-line';
      reg(w, kind);
      w.querySelectorAll('.scatterlayer .lines path').forEach(function (p) {
        /* dashed lines (estimates) stay out: pathLength=1 would stretch their dashes into a solid line */
        if (p.style.strokeDasharray && p.style.strokeDasharray !== 'none') { p.removeAttribute('pathLength'); p.removeAttribute('data-fx'); }
        else if (!p.hasAttribute('data-fx')) { p.setAttribute('pathLength', '1'); p.setAttribute('data-fx', '1'); }
      });
    });
    document.querySelectorAll('[data-testid="stDataFrame"], [data-testid="stExpander"]').forEach(function (el) { reg(el); });
  }
  var mo = new MutationObserver(function () { if (!tmr) tmr = setTimeout(scan, 90); });
  mo.observe(document.body, { childList: true, subtree: true });
  scan();
  window.__ncfFx = function () { alive = false; mo.disconnect(); io.disconnect(); };
})();
</script>"""


def fx_html():
    return _safe_js(_FX_JS)


# =============================== interaction layer (all pages) ===============================
# Jump-anywhere palette (press / or Ctrl+K), cards lit by the cursor, a click ripple and a scroll bar.
# Navigation clicks hidden st.page_link anchors (see app.py), so it stays an in-app page switch
# and the picked year and settings survive the move.
_UX_JS = r"""<script>
(function () {
  if (window.__ncfUx) window.__ncfUx();
  var PAGES = __PAGES__, alive = true, isOpen = false, sel = 0, shown = [];
  var css = document.createElement('style'); css.id = 'ncf-ux-css';
  css.textContent = [
    '.kpi::after{content:"";position:absolute;inset:0;pointer-events:none;opacity:0;transition:opacity .25s;border-radius:inherit;',
    'background:radial-gradient(260px circle at var(--mx,50%) var(--my,50%),__SPOT__,transparent 62%)}',
    '.kpi:hover::after{opacity:1}',
    '#ncf-prog{position:fixed;left:0;top:0;height:3px;width:100%;background:linear-gradient(90deg,#B3A369,#E9D280);',
    'transform:scaleX(0);transform-origin:left;z-index:99990;pointer-events:none}',
    '#ncf-pill{position:fixed;right:18px;bottom:18px;z-index:9990;background:__PILL__;color:__PILLFG__;border:0;cursor:pointer;',
    'border-radius:99px;padding:.5rem .95rem;font:600 .9rem "Source Sans Pro",system-ui,sans-serif;display:flex;gap:.55rem;',
    'align-items:center;box-shadow:0 8px 22px -8px __PILLSH__;animation:ncf-in .7s 1.2s cubic-bezier(.2,.8,.2,1) both;',
    'transition:transform .2s,background .2s}',
    '#ncf-pill:hover{transform:translateY(-2px);background:__PILLHOV__}',
    '#ncf-pill kbd{background:__KBD__;color:__KBDFG__;border-radius:6px;padding:.05rem .45rem;font-weight:700;font-size:.85rem;font-family:inherit}',
    '@keyframes ncf-in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}',
    '@media (max-width:640px){#ncf-pill kbd{display:none}}',
    '#ncf-pal{position:fixed;inset:0;z-index:99995;background:__OVL__;backdrop-filter:blur(6px);display:none;',
    'align-items:flex-start;justify-content:center;padding-top:14vh}',
    '#ncf-pal.on{display:flex;animation:ncf-fade .18s ease both}',
    '@keyframes ncf-fade{from{opacity:0}to{opacity:1}}',
    '.ncf-box{width:min(620px,92vw);background:__BOX__;border:1px solid __BOXEDGE__;border-radius:20px;overflow:hidden;',
    'box-shadow:0 30px 80px -20px rgba(0,0,0,.6);animation:ncf-pop .28s cubic-bezier(.2,1.1,.3,1) both}',
    '@keyframes ncf-pop{from{transform:translateY(-14px) scale(.97);opacity:0}to{transform:none;opacity:1}}',
    '.ncf-box input{width:100%;box-sizing:border-box;border:0;border-bottom:1px solid __BOXEDGE__;padding:1.05rem 1.3rem;',
    'font:500 1.15rem "Source Sans Pro",system-ui,sans-serif;color:__BOXINK__;outline:none;background:__BOX__}',
    '.ncf-box ul{list-style:none;margin:0;padding:.4rem;max-height:46vh;overflow:auto}',
    '.ncf-box li{display:flex;align-items:baseline;gap:.8rem;padding:.65rem .9rem;border-radius:12px;cursor:pointer;color:__BOXINK__}',
    '.ncf-box li b{font:800 1.05rem "Fraunces",Georgia,serif;white-space:nowrap}',
    '.ncf-box li span{color:__BOXSOFT__;font-size:.95rem;flex:1}',
    '.ncf-box li em{font-style:normal;font-size:.75rem;letter-spacing:.1em;text-transform:uppercase;color:__BOXDIM__}',
    '.ncf-box li.sel{background:__SEL__}',
    '.ncf-box li.here b::after{content:" •";color:#B3A369}',
    '.ncf-foot{padding:.55rem 1.1rem;font-size:.82rem;color:__BOXSOFT__;background:__FOOT__;display:flex;gap:1rem}'
  ].join('');
  document.head.appendChild(css);
  var pill = document.createElement('button');
  pill.id = 'ncf-pill'; pill.type = 'button';
  pill.innerHTML = 'Jump to… <kbd>/</kbd>';
  document.body.appendChild(pill);

  var pal = document.createElement('div');
  pal.id = 'ncf-pal';
  pal.innerHTML = '<div class="ncf-box"><input type="text" placeholder="Jump to a page…" autocomplete="off" spellcheck="false">'
    + '<ul></ul><div class="ncf-foot"><span>↑↓ move</span><span>Enter open</span><span>Esc close</span></div></div>';
  document.body.appendChild(pal);
  var inp = pal.querySelector('input'), ul = pal.querySelector('ul');

  var bar = document.createElement('div'); bar.id = 'ncf-prog'; document.body.appendChild(bar);

  function here() { return location.pathname.replace(/\/+$/, '').split('/').pop(); }
  function render() {
    var q = inp.value.trim().toLowerCase();
    shown = PAGES.filter(function (p) { return !q || (p.t + ' ' + p.d + ' ' + p.g).toLowerCase().indexOf(q) !== -1; });
    if (sel >= shown.length) sel = Math.max(0, shown.length - 1);
    var h = here();
    ul.innerHTML = shown.length ? shown.map(function (p, i) {
      return '<li data-i="' + i + '" class="' + (i === sel ? 'sel ' : '') + (p.p === h ? 'here' : '') + '"><b>' + p.t
        + '</b><span>' + p.d + '</span><em>' + p.g + '</em></li>';
    }).join('') : '<li><span>No page matches that.</span></li>';
  }
  function show() { isOpen = true; sel = 0; inp.value = ''; render(); pal.classList.add('on'); setTimeout(function () { inp.focus(); }, 30); }
  function hide() { isOpen = false; pal.classList.remove('on'); }
  function go(p) {
    hide();
    var a = Array.prototype.slice.call(document.querySelectorAll('.st-key-ux a')).filter(function (x) {
      return new URL(x.getAttribute('href') || '/', location.origin).pathname.replace(/\/+$/, '').split('/').pop() === p;
    })[0];
    if (a) a.click(); else location.href = '/' + p;
  }
  pill.addEventListener('click', show);
  pal.addEventListener('mousedown', function (e) { if (e.target === pal) hide(); });
  ul.addEventListener('mousemove', function (e) {
    var li = e.target.closest('li[data-i]'); if (li && +li.dataset.i !== sel) { sel = +li.dataset.i; render(); }
  });
  ul.addEventListener('click', function (e) {
    var li = e.target.closest('li[data-i]'); if (li) go(shown[+li.dataset.i].p);
  });
  inp.addEventListener('input', function () { sel = 0; render(); });

  function onKey(e) {
    if (!alive) return;
    var t = e.target, typing = t && (/^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName) || t.isContentEditable);
    if (isOpen) {
      if (e.key === 'Escape') { e.preventDefault(); hide(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); sel = Math.min(shown.length - 1, sel + 1); render(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, sel - 1); render(); }
      else if (e.key === 'Enter') { e.preventDefault(); if (shown[sel]) go(shown[sel].p); }
      return;
    }
    if ((e.key === 'k' && (e.ctrlKey || e.metaKey)) || (e.key === '/' && !typing && !e.ctrlKey && !e.metaKey)) {
      e.preventDefault(); show();
    }
  }
  document.addEventListener('keydown', onKey, true);

  function onMove(e) {
    document.documentElement.style.setProperty('--mx', e.clientX + 'px');
    document.documentElement.style.setProperty('--my', e.clientY + 'px');
    var k = e.target.closest && e.target.closest('.kpi');
    if (!k) return;
    var r = k.getBoundingClientRect();
    k.style.setProperty('--mx', (e.clientX - r.left) + 'px');
    k.style.setProperty('--my', (e.clientY - r.top) + 'px');
  }
  document.addEventListener('pointermove', onMove, { passive: true });

  function onGo(e) {
    var a = e.target.closest && e.target.closest('[data-go]');
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey || e.button) return;
    e.preventDefault(); go(a.getAttribute('data-go'));
  }
  document.addEventListener('click', onGo, true);

  function onScroll() {
    var m = document.querySelector('[data-testid="stMain"]');
    if (!m) return;
    bar.style.display = document.querySelector('.s-prog') ? 'none' : 'block';
    bar.style.transform = 'scaleX(' + (m.scrollTop / Math.max(1, m.scrollHeight - m.clientHeight)).toFixed(4) + ')';
  }
  document.addEventListener('scroll', onScroll, true);

  window.__ncfUx = function () {
    alive = false;
    document.removeEventListener('keydown', onKey, true);
    document.removeEventListener('pointermove', onMove);
    document.removeEventListener('click', onGo, true);
    document.removeEventListener('scroll', onScroll, true);
    ['ncf-pal', 'ncf-pill', 'ncf-prog', 'ncf-ux-css'].forEach(function (id) { var o = document.getElementById(id); if (o) o.remove(); });
  };
})();
</script>"""


_UX_COLORS = dict(SPOT="rgba(233,210,128,.5)", PILL="#202944", PILLFG="#fff", PILLSH="rgba(32,41,68,.6)", PILLHOV="#2c3860",
                 KBD="#E9D280", KBDFG="#202944", OVL="rgba(20,26,46,.55)", BOX="#fff", BOXEDGE="#E3E8DE", BOXINK="#202944",
                 BOXSOFT="#56647C", BOXDIM="#8F9C8A", SEL="#EEF2EA", FOOT="#F1F4EE")


def ux_html(pages):
    """pages: list of dicts t (title), p (url path), g (group), d (one-line description)."""
    js = _UX_JS.replace("__PAGES__", json.dumps(pages))
    for k, v in _UX_COLORS.items():
        js = js.replace("__" + k + "__", v)
    return _safe_js(js)
