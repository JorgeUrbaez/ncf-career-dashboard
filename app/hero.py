"""The home page opener: every appointment drawn as one dot.

hero_html() gets counts only (year x walk-in x first-visit), never student rows.
The dots form the college shield, then regroup into three views on request.
"""
import base64
import io
import json
from pathlib import Path

from PIL import Image

from sizzle import _safe_js

ASSETS = Path(__file__).parent / "assets"
_SHIELD_BOX = (138, 59, 443, 364)       # where the shield sits inside logo.png


# Easter egg: four taps on the headline word "next" and the dots spell the maker's name.
AUTHOR = "Jorge Urbaez"
LINKEDIN = "https://www.linkedin.com/in/jorge-urbaez/"


def shield_mask(size):
    """'1' where the shield is white, row by row, on a size x size grid."""
    im = Image.open(ASSETS / "logo.png").convert("L").crop(_SHIELD_BOX).resize((size, size), Image.LANCZOS)
    return "".join("1" if v > 140 else "0" for v in im.getdata())


def dot_shield_uri(size=34, colour="#B3A369"):
    """A small dotted shield (SVG data URI), the same motif for the page mastheads."""
    m = shield_mask(size)
    dots = "".join(f'<circle cx="{i % size + .5}" cy="{i // size + .5}" r=".3"/>'
                   for i, v in enumerate(m) if v == "1")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
           f'fill="{colour}">{dots}</svg>')
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _counts_csv(rows):
    out = io.StringIO()
    out.write("academic_year,walk_in,first_visit_of_year,appointments\n")
    for r in rows:
        out.write(f"{r['year']},{'yes' if r['walk'] else 'no'},{'yes' if r['first'] else 'no'},{r['n']}\n")
    return out.getvalue()


_CSS = """
<style>
.dh { position: relative; width: 100vw; margin-left: calc(50% - 50vw); background: #161D33; color: #fff; overflow: hidden;
      font-family: 'Source Sans Pro', system-ui, sans-serif; margin-top: -3.6rem; }
.dh * { box-sizing: border-box; }
.dh-stage { position: relative; display: flex; align-items: center; min-height: clamp(500px, calc(100vh - 17rem), 740px); }
.dh canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: pan-y; }
.dh-copy { position: relative; margin-left: max(4vw, calc(50vw - 640px)); padding: 2rem 0 1.2rem; width: min(34rem, 40vw); pointer-events: none; }
.dh-copy button { pointer-events: auto; }
.dh-copy .k { font: 600 .95rem 'Source Sans Pro', sans-serif; letter-spacing: .04em; color: #E9D280; margin: 0 0 1.1rem; }
.dh h1 { font: 500 clamp(2.8rem, 5.4vw, 5.4rem)/.98 'Fraunces', Georgia, serif !important; letter-spacing: -.025em; color: #fff !important; margin: 0 !important; padding: 0 !important; }
.dh h1 em { font-style: italic; color: #E9D280; }
.dh h1 a { display: none; }
.dh h1 em { pointer-events: auto; touch-action: manipulation; -webkit-user-select: none; user-select: none; -webkit-tap-highlight-color: transparent; }
.dh .say a { pointer-events: auto; color: #E9D280 !important; font-weight: 700; text-decoration: underline; text-underline-offset: 4px; }
.dh .say { font-size: 1.28rem; line-height: 1.45; color: #DCE3D5; margin: 1.4rem 0 1.5rem; min-height: 5.6rem; max-width: 30rem; }
.dh .say b { color: #fff; }
.dh .go { pointer-events: auto; display: inline-block; margin-top: 1.1rem; padding: .7rem 1.5rem; border-radius: 999px; background: #E9D280; color: #161D33 !important; font: 700 1.05rem 'Source Sans Pro', sans-serif; text-decoration: none !important; transition: transform .1s, box-shadow .15s; }
.dh .go:hover { box-shadow: 0 4px 0 #fff; transform: translateY(-2px); }
.dh .views { display: flex; flex-wrap: wrap; gap: .1rem 1.4rem; border-top: 1px solid rgba(233,210,128,.28); padding-top: .5rem; }
.dh .views button { background: none; border: 0; border-bottom: 3px solid transparent; color: #AEB8CE; cursor: pointer;
      font: 600 1.08rem 'Source Sans Pro', sans-serif; padding: .55rem 0 .45rem; transition: color .15s, border-color .15s; }
.dh .views button:hover { color: #fff; }
.dh .views button[aria-pressed="true"] { color: #fff; border-bottom-color: #E9D280; }
.dh button:focus-visible { outline: 2px solid #E9D280; outline-offset: 3px; }
.dh-tools { position: absolute; right: max(2vw, calc(50vw - 660px)); bottom: .8rem; display: flex; gap: 1.1rem; }
.dh-tools button { background: none; border: 0; color: #AEB8CE; cursor: pointer; font: 600 .92rem 'Source Sans Pro', sans-serif; text-decoration: underline; text-underline-offset: 4px; padding: .2rem 0; }
.dh-tools button:hover { color: #E9D280; }
.dh-strip { display: grid; grid-template-columns: repeat(4, 1fr); max-width: 1280px; margin: 0 auto; padding: 0 4vw; border-top: 1px solid rgba(233,210,128,.28); }
.dh-strip > div { padding: 1.4rem 1.4rem 1.6rem; border-left: 1px solid rgba(233,210,128,.18); }
.dh-strip > div:first-child { border-left: 0; padding-left: 0; }
.dh-strip b { display: block; font: 500 clamp(2.2rem, 3.6vw, 3.4rem)/1 'Fraunces', Georgia, serif; color: #E9D280; font-variant-numeric: lining-nums; }
.dh-strip > div > span { display: block; margin-top: .5rem; font-size: 1.02rem; line-height: 1.35; color: #DCE3D5; }
.dh-note { max-width: 62rem; font-size: .9rem; line-height: 1.5; color: #56647C; margin: .8rem 0 0; font-family: 'Source Sans Pro', sans-serif; }
@media (max-width: 900px) {
  .dh-stage { min-height: 0; flex-direction: column; align-items: stretch; }
  .dh canvas { position: relative; height: 420px; order: 2; }
  .dh-copy { position: static; margin: 0; width: auto; padding: 2rem 6vw 0; }
  .dh h1 { font-size: clamp(2rem, 10vw, 2.8rem) !important; }
  .dh-tools { position: static; padding: 0 6vw 1rem; order: 3; }
  .dh-strip { grid-template-columns: repeat(2, 1fr); }
  .dh-strip > div:nth-child(3) { border-left: 0; padding-left: 0; }
}
</style>
"""

_JS = r"""
<script>
(function () {
  var D = __DATA__;
  function boot(tries) {
    var root = document.getElementById('dh');
    if (!root) { if (tries < 40) setTimeout(function () { boot(tries + 1); }, 100); return; }
    if (window.__dhStop) window.__dhStop();
    var cv = root.querySelector('canvas'), g = cv.getContext('2d'), say = root.querySelector('.say');
    var calm = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    var N = D.total, GOLD = '#E9D280', IVORY = '#F3EFE0', BLUE = '#6FA3C4';
    var X = new Float32Array(N), Y = new Float32Array(N), VX = new Float32Array(N), VY = new Float32Array(N),
        TX = new Float32Array(N), TY = new Float32Array(N), C = new Uint8Array(N), K = new Float32Array(N);
    var YR = new Uint8Array(N), W = new Uint8Array(N), F = new Uint8Array(N), i = 0;
    D.rows.forEach(function (r) {
      for (var j = 0; j < r.n; j++, i++) { YR[i] = r.y; W[i] = r.walk; F[i] = r.first; }
    });
    // a fixed shuffle so colours mix evenly inside the shield
    var order = new Int32Array(N), seed = 7;
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    for (i = 0; i < N; i++) { order[i] = i; K[i] = .035 + rnd() * .045; }
    for (i = N - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)), t = order[i]; order[i] = order[j]; order[j] = t; }
    var cells = [];
    for (i = 0; i < D.mask.length; i++) if (D.mask[i] === '1') cells.push(i);

    var w = 0, h = 0, dpr = 1, dot = 2, view = 'all', labels = [], mx = -999, my = -999, raf = 0, seen = true, dead = false;

    function area() {
      if (innerWidth > 900) {
        var left = w * .5, right = w - Math.max(w * .04, (w - 1280) / 2);
        return { x: left, y: 52, w: right - left, h: h - 152 };
      }
      return { x: 16, y: 50, w: w - 32, h: h - 110 };
    }

    function shield(a) {
      var side = Math.min(a.w, a.h + 40), x0 = a.x + (a.w - side) / 2, y0 = a.y + (a.h - side) / 2, s = side / D.size;
      var per = N / cells.length;
      for (var n = 0; n < N; n++) {
        var p = N - 1 - n, c = cells[Math.floor(n / per) % cells.length];
        var ex = per > 1 ? rnd() - .5 : 0, ey = per > 1 ? rnd() - .5 : 0;
        TX[p] = x0 + (c % D.size + .5 + ex * .8) * s; TY[p] = y0 + (Math.floor(c / D.size) + .5 + ey * .8) * s;
        C[p] = YR[p] === D.years.length - 1 && D.partial ? 1 : 0;
      }
      dot = Math.max(1.4, Math.min(3.6, s * .7));
      labels = D.partial ? [{ x: x0 + side / 2, y: y0 + side + 26, t: 'oldest at the bottom · gold on top is ' + D.years[D.years.length - 1] + ', so far', c: GOLD, a: 'center', s: 15 }] : [];
    }

    // stacks of dots on a shared baseline, one stack per group, all with the same cell size
    function columns(a, groups, test, colour, names) {
      var n = groups, gap = Math.min(34, a.w * .035), cw = (a.w - gap * (n - 1)) / n, count = [], m;
      for (m = 0; m < n; m++) count.push(0);
      for (var p = 0; p < N; p++) count[test(p)]++;
      var big = Math.max.apply(null, count), high = a.h - 56;
      var s = Math.min(9, Math.sqrt(cw * high / big));
      var per = Math.max(1, Math.floor(cw / s));
      while (Math.ceil(big / per) * s > high && s > 1) { s -= .1; per = Math.max(1, Math.floor(cw / s)); }
      var at = []; for (m = 0; m < n; m++) at.push(0);
      var base = a.y + a.h - 30;
      // gold on top of each stack, so the share reads as a band
      [0, 2, 1].forEach(function (pass) {
        for (var q = 0; q < N; q++) {
          if (colour(q) !== pass) continue;
          var b = test(q), k = at[b]++;
          TX[q] = a.x + b * (cw + gap) + (cw - per * s) / 2 + (k % per + .5) * s;
          TY[q] = base - (Math.floor(k / per) + .5) * s;
          C[q] = pass;
        }
      });
      dot = Math.max(1.2, s * .72);
      labels = [];
      for (m = 0; m < n; m++) {
        var cx = a.x + m * (cw + gap) + cw / 2, top = base - Math.ceil(count[m] / per) * s;
        labels.push({ x: cx, y: top - 12, t: count[m].toLocaleString('en-US'), c: '#fff', a: 'center', s: n > 5 ? 19 : 34, serif: 1 });
        labels.push({ x: cx, y: base + 24, t: names[m], c: '#DCE3D5', a: 'center', s: n > 5 && cw < 62 ? 12 : 15 });
      }
    }

    // the maker's name in dots: draw it off screen, then send one dot to each inked spot
    function signature(a) {
      var off = document.createElement('canvas'); off.width = Math.round(w); off.height = Math.round(h);
      var x = off.getContext('2d'), lines = D.author.toUpperCase().split(' '), fs = 200, font = function () { x.font = '600 ' + fs + 'px Fraunces, Georgia, serif'; };
      font();
      var wide = Math.max.apply(null, lines.map(function (l) { return x.measureText(l).width; }));
      fs = Math.min(fs * a.w / wide, a.h / (lines.length * 1.1)); font();
      x.textAlign = 'center'; x.textBaseline = 'middle';
      var mid = a.y + a.h / 2, lh = fs * 1.05;
      lines.forEach(function (l, k) { x.fillText(l, a.x + a.w / 2, mid + (k - (lines.length - 1) / 2) * lh); });
      var px = x.getImageData(0, 0, off.width, off.height).data, pts = [];
      for (var yy = 0; yy < off.height; yy++)
        for (var xx = 0; xx < off.width; xx++) if (px[(yy * off.width + xx) * 4 + 3] > 128) pts.push(xx, yy);
      var m = pts.length / 2, per = N / m;
      for (var n = 0; n < N; n++) {
        var p = order[n], q = Math.floor(n * m / N) * 2;
        TX[p] = pts[q] + (per > 1 ? rnd() - .5 : 0); TY[p] = pts[q + 1] + (per > 1 ? rnd() - .5 : 0);
        C[p] = pts[q + 1] > mid ? 1 : 0;
      }
      dot = Math.max(1.2, Math.min(3, Math.sqrt(m / N) * .85));
      labels = [];
    }

    function layout() {
      var a = area(), last = D.years.length - 1;
      seed = 11;
      if (view === 'sig') signature(a);
      else if (view === 'all') shield(a);
      else if (view === 'year') columns(a, D.years.length, function (p) { return YR[p]; },
        function (p) { return YR[p] === last && D.partial ? 1 : 0; },
        D.years.map(function (y, k) { return k === last && D.partial ? y + ' *' : y; }));
      else if (view === 'walk') columns(inset(a), 2, function (p) { return W[p]; }, function (p) { return W[p] ? 1 : 0; }, ['booked ahead', 'walked in']);
      else columns(inset(a), 2, function (p) { return F[p] ? 0 : 1; }, function (p) { return F[p] ? 0 : 1; }, ['first visit that year', 'coming back']);
    }
    function inset(a) { var cut = a.w * .12; return { x: a.x + cut, y: a.y, w: a.w - 2 * cut, h: a.h }; }

    function size(snap) {
      var r = cv.getBoundingClientRect();
      if (!r.width) return;
      dpr = Math.min(2, window.devicePixelRatio || 1);
      w = r.width; h = r.height; cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
      layout();
      if (snap) for (var p = 0; p < N; p++) { X[p] = TX[p]; Y[p] = TY[p]; VX[p] = VY[p] = 0; }
      wake();
    }

    function paint(ctx) {
      var cols = [IVORY, GOLD, BLUE];
      for (var c = 0; c < 3; c++) {
        ctx.fillStyle = cols[c];
        ctx.beginPath();      // one path per colour: far cheaper than 11k separate fills
        for (var p = 0; p < N; p++) if (C[p] === c) ctx.rect(X[p] - dot / 2, Y[p] - dot / 2, dot, dot);
        ctx.fill();
      }
      labels.forEach(function (l) {
        ctx.font = (l.serif ? "500 " : "600 ") + l.s + "px " + (l.serif ? "Fraunces, Georgia, serif" : "'Source Sans Pro', system-ui, sans-serif");
        ctx.fillStyle = l.c; ctx.textAlign = l.a; ctx.fillText(l.t, l.x, l.y);
      });
    }

    function frame() {
      raf = 0;
      if (dead) return;
      if (!document.body.contains(cv)) { stop(); return; }
      var moving = false, R = 70, R2 = R * R;
      for (var p = 0; p < N; p++) {
        var ax = (TX[p] - X[p]) * K[p], ay = (TY[p] - Y[p]) * K[p];
        var dx = X[p] - mx, dy = Y[p] - my, d2 = dx * dx + dy * dy;
        if (d2 < R2 && d2 > .01) { var d = Math.sqrt(d2), f = (1 - d / R) * 5; ax += dx / d * f; ay += dy / d * f; }
        VX[p] = (VX[p] + ax) * .78; VY[p] = (VY[p] + ay) * .78;
        X[p] += VX[p]; Y[p] += VY[p];
        if (!moving && (Math.abs(VX[p]) > .02 || Math.abs(VY[p]) > .02 || Math.abs(TX[p] - X[p]) > .3)) moving = true;
      }
      g.setTransform(dpr, 0, 0, dpr, 0, 0);
      g.clearRect(0, 0, w, h);
      paint(g);
      if (moving && seen) wake();
    }
    function wake() { if (!raf && !dead) raf = requestAnimationFrame(frame); }

    function pick(v) {
      view = v;
      root.querySelectorAll('.views button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.v === v); });
      say.innerHTML = D.say[v];
      layout();
      if (calm) for (var p = 0; p < N; p++) { X[p] = TX[p]; Y[p] = TY[p]; }
      wake();
    }
    root.querySelector('.views').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (b) pick(b.dataset.v);
    });
    var taps = 0, lastTap = 0;
    root.querySelector('h1 em').addEventListener('click', function () {
      var now = Date.now(); taps = now - lastTap < 1500 ? taps + 1 : 1; lastTap = now;
      if (taps < 4) return;
      taps = 0; pick('sig');
      if (innerWidth <= 900) cv.scrollIntoView({ behavior: calm ? 'auto' : 'smooth', block: 'center' });
    });
    function move(e) { var r = cv.getBoundingClientRect(); mx = e.clientX - r.left; my = e.clientY - r.top; if (!calm) wake(); }
    function leave() { mx = my = -999; wake(); }
    cv.addEventListener('pointermove', move); cv.addEventListener('pointerleave', leave);

    function save(href, name) { var a = document.createElement('a'); a.href = href; a.download = name; document.body.appendChild(a); a.click(); a.remove(); }
    root.querySelector('[data-save="png"]').addEventListener('click', function () {
      var out = document.createElement('canvas'); out.width = cv.width; out.height = cv.height;
      var x = out.getContext('2d'); x.fillStyle = '#161D33'; x.fillRect(0, 0, out.width, out.height);
      x.drawImage(cv, 0, 0); save(out.toDataURL('image/png'), 'every_appointment_' + view + '.png');
    });
    root.querySelector('[data-save="csv"]').addEventListener('click', function () {
      save('data:text/csv;charset=utf-8,' + encodeURIComponent(D.csv), 'every_appointment_counts.csv');
    });

    var io = new IntersectionObserver(function (es) { seen = es[0].isIntersecting; if (seen) wake(); });
    io.observe(cv);
    var lastW = 0;
    var ro = new ResizeObserver(function () {
      var r = cv.getBoundingClientRect();
      if (Math.abs(r.width - lastW) > 1) { lastW = r.width; size(false); }
    });
    ro.observe(cv);
    function stop() { dead = true; cancelAnimationFrame(raf); io.disconnect(); ro.disconnect(); }
    window.__dhStop = stop;

    // first visit of the session: the dots gather. Afterwards the picture is simply there.
    var r0 = cv.getBoundingClientRect(); lastW = r0.width;
    size(true);
    if (!calm && !window.__dhSeen) {
      var a0 = area();
      for (var p = 0; p < N; p++) { X[p] = a0.x + rnd() * a0.w; Y[p] = rnd() * h; }
      window.__dhSeen = true; wake();
    }
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { wake(); });
  }
  boot(0);
})();
</script>
"""


def hero_html(rows, cur_ay, partial, facts):
    """rows: year x walk-in x first-visit counts (db.dot_field()).
    cur_ay: the year in progress; partial: whether it is still unfinished.
    facts: four (figure, sentence) pairs for the strip under the picture."""
    ays = sorted(int(a) for a in rows["ay"].unique())
    name = lambda a: f"{a - 1}-{str(a)[2:]}"
    recs = [{"y": ays.index(int(r.ay)), "year": name(int(r.ay)), "walk": int(r.walk_in),
             "first": int(r.first_visit), "n": int(r.n)} for r in rows.itertuples()]
    total = sum(r["n"] for r in recs)
    walk = sum(r["n"] for r in recs if r["walk"])
    back = sum(r["n"] for r in recs if not r["first"])
    star = " An asterisk marks the year still in progress." if partial else ""
    say = {
        "all": f"<b>{total:,} dots. Each one is a time a student sat down with us</b>, since "
               f"{name(ays[0])}. Pick a view below to regroup them.",
        "year": f"The same dots, <b>stacked by academic year</b> (July to June).{star}",
        "walk": f"<b>{walk / total:.0%} walked in</b> without booking. The open door is not a slogan.",
        "back": f"<b>{back / total:.0%} of visits are a student coming back</b> later in the same year. "
                f"The rest are a first hello.",
    }
    who = f'<a href="{LINKEDIN}" target="_blank" rel="noopener">{AUTHOR}</a>' if LINKEDIN else f"<b>{AUTHOR}</b>"
    say["sig"] = f"You found it. This site was designed and built by {who}."
    size = 8
    while shield_mask(size).count("1") < total and size < 150:
        size += 2
    data = json.dumps({"total": total, "rows": recs, "years": [name(a) for a in ays], "partial": partial and cur_ay in ays,
                       "say": say, "author": AUTHOR, "size": size, "mask": shield_mask(size), "csv": _counts_csv(recs)})
    strip = "".join(f"<div><b>{n}</b><span>{t}</span></div>" for n, t in facts)
    body = f"""
<div class="dh" id="dh">
<div class="dh-stage">
<canvas role="img" aria-label="{total:,} appointments, one dot each"></canvas>
<div class="dh-copy">
<p class="k">New College of Florida Career Center</p>
<h1>Every student.<br>Every <em>next</em> step.</h1>
<p class="say">{say["all"]}</p>
<div class="views">
<button type="button" data-v="all" aria-pressed="true">All of them</button>
<button type="button" data-v="year" aria-pressed="false">Year by year</button>
<button type="button" data-v="walk" aria-pressed="false">Walk-ins</button>
<button type="button" data-v="back" aria-pressed="false">Coming back</button>
</div>
<a class="go" href="/numbers" target="_top">Explore the numbers &rarr;</a>
</div>
<div class="dh-tools"><button type="button" data-save="png">Save this picture</button><button type="button" data-save="csv">Download counts</button></div>
</div>
<div class="dh-strip">{strip}</div>
</div>
<p class="dh-note">Unit chart: one mark per appointment, N = {total:,}, cancelled and future bookings excluded, queried live.
"First visit" is a student's earliest appointment within an academic year; every later one in that year counts as coming back.
Position inside a group carries no meaning.</p>
"""
    return _CSS + body + _safe_js(_JS.replace("__DATA__", data))
