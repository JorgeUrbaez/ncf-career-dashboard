"""Career Center student engagement app (Streamlit).

Front door: a scroll-through story for the public (page_home).
Behind it: "Our numbers" pages with the detail, and a staff area (Update data).

Every number comes from a live SQL query (see db.py). Run:
    .venv\\Scripts\\streamlit run app\\app.py
"""
import base64
import json
import math
import textwrap
from html import escape
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path

import db
import sizzle
import hero as hero_art

st.set_page_config(page_title="NCF Career Center", page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
                   layout="wide")

# ---- New College of Florida brand colors (Career Center brand kit) ----
# Navy leads, gold and sage accompany it; blue, teal, green and crimson stay secondary and sparing.
NAVY = "#202944"                       # the brand guide navy (Career Center brand colors)
GOLD, LGOLD, SAGE = "#B3A369", "#E9D280", "#BAC6B1"
GREEN, BLUE, TEAL, CRIMSON = "#0A4624", "#215E86", "#1D6F5B", "#A00A32"
SKY, PALE = "#7FA9C6", "#DCE3D5"       # light tint of the brand blue, pale sage
# Banyan mascot for the loading screen, inlined so it shows with no extra request.
def _small_logo(px=96):
    import io
    from PIL import Image
    im = Image.open(Path(__file__).parent / "assets" / "logo.png").convert("RGBA").resize((px, px), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


LOGO_SMALL = _small_logo()
MASCOT = "data:image/png;base64," + base64.b64encode(
    (Path(__file__).parent / "assets" / "mascot.png").read_bytes()).decode()
# The Center's LinkedIn page (override with CAREER_CENTER_LINKEDIN in .env).
import os
LINKEDIN_URL = os.environ.get("CAREER_CENTER_LINKEDIN") or "https://www.linkedin.com/company/careercenterncf/"
PARTIAL = "Year in progress"
FULL = "Full year"
DISPLAY = "'Fraunces', Georgia, serif"

# One palette. Everything below (CSS, charts) reads from P.
LIGHT = dict(
    bg="#F4F1E8", text=NAVY, muted="#34435F", soft="#56647C", head=NAVY, num=NAVY, link=BLUE,
    panel="#EBE6D8", metric="#FFFDF8", card="#FFFDF8", deep=NAVY, deepedge=NAVY, grid="#DFD9C6", dim="#8F9C8A",
    hlbg="linear-gradient(transparent 62%, #E9D280 62%)", hlcol=NAVY, pale="#DCE3D5",
    b1="rgba(233,210,128,.55)", b2="rgba(186,198,177,.75)", b3="rgba(179,163,105,.28)", spot="rgba(233,210,128,.30)", dots="rgba(32,41,68,.16)",
    ink=NAVY, fill=NAVY, onfill="#FFFFFF", btn="#FFFDF8", glass="rgba(244,241,232,.9)", shade="rgba(32,41,68,.35)",
    edge="rgba(32,41,68,.14)", edge2="rgba(32,41,68,.07)", lift="rgba(32,41,68,.10)", line="rgba(32,41,68,.12)",
    main=NAVY, main2=SAGE, acc=GOLD, acc2=LGOLD, prev=SAGE, l1="#8FA384", l2=GOLD, errc=GOLD,
    seq=[NAVY, BLUE, TEAL, SAGE, GOLD, LGOLD, "#8A93A8"],
    lines=["#8FA384", GOLD, BLUE, TEAL, CRIMSON],
    heat=[[0, "#F1F4EE"], [.5, SAGE], [1, NAVY]], heatmin="#F1F4EE")
P = LIGHT
MAIN, MAIN2, ACC, ACC2 = P["main"], P["main2"], P["acc"], P["acc2"]
# colour names for the text that explains the charts
N_MAIN, N_ACC, N_OTH, N_ERR = "navy", "gold", "sage", "gold"
FIXED = dict(shield=hero_art.dot_shield_uri(), gold=GOLD, lgold=LGOLD, sage=SAGE, navy=NAVY, blue=BLUE, sky=SKY, display=DISPLAY, palec=PALE)


def T(css):
    """Fill the __TOKENS__ in a CSS string from the current palette."""
    for k, v in {**{k: v for k, v in P.items() if isinstance(v, str)}, **FIXED}.items():
        css = css.replace(f"__{k.upper()}__", v)
    return css


CSS = """
@import url('https://fonts.googleapis.com/css2?family=Fraunces:ital,opsz,wght@0,9..144,400..800;1,9..144,400..800&display=swap');
html { font-size: 112.5%; }
.stApp { background: __BG__; color: __TEXT__; }
[data-testid="stAppViewContainer"], [data-testid="stMain"], [data-testid="stHeader"] { background: transparent; }
[data-testid="stMain"] { position: relative; z-index: 1; overflow-x: hidden; }
.block-container { padding-top: 5.6rem; max-width: 1280px; }
h1, h2, h3, .hero h1 { font-family: __DISPLAY__; letter-spacing: -0.01em; }
h2, h3 { color: __HEAD__; font-size: 2rem !important; font-weight: 800; }
p, li, label, .stMarkdown { font-size: 1.1rem; }
.hero { background: #161D33; color: white; width: 100vw; margin: -1.4rem 0 2rem calc(50% - 50vw);
        padding: 4rem max(4vw, calc(50vw - 600px)) 3.2rem; border-bottom: 6px solid __GOLD__; }
.hero h1 { color: white; margin: 0; font-size: clamp(3rem, 6vw, 5.6rem) !important; padding: 0; line-height: 1; font-weight: 500; letter-spacing: -.025em; }
.hero p { color: __PALEC__; margin: .9rem 0 0 0; font-size: 1.35rem; max-width: 38rem; }
[data-testid="stMetric"] { background: __METRIC__; border: 1px solid __GRID__;
        padding: 1.1rem 1.3rem; border-radius: 14px; }
[data-testid="stMetricValue"] { font-family: __DISPLAY__; font-size: 2.9rem; color: __NUM__; font-weight: 800; }
[data-testid="stMetricLabel"] p { font-family: __DISPLAY__; font-weight: 500; font-size: .92rem; letter-spacing: .1em; text-transform: uppercase; color: __SOFT__; white-space: normal; overflow: visible; text-overflow: clip; word-break: normal; overflow-wrap: normal; }
[data-testid="stMetricLabel"] { overflow: visible; }
[data-testid="stPageLink"] p { font-size: 1.1rem; }
[data-testid="stMetricDelta"] { font-size: 1.05rem; }
[data-testid="stCaptionContainer"] p, .stCaption { font-size: 1rem; }
.note { color: __SOFT__; font-size: 1.05rem; }
.take { padding: .2rem 0 .4rem; font-size: 1.55rem; line-height: 1.45; margin: 0 0 1.8rem 0; color: __TEXT__;
        max-width: 62rem; }
.take b { font-family: __DISPLAY__; font-weight: 800; background: __HLBG__; padding: 0 .12em; }
[data-testid="stRadio"] label p, [data-testid="stMultiSelect"] label p { font-size: 1.1rem; }
[data-testid="stTopNav"] a, [data-testid="stTopNav"] button, header a { font-size: 1.1rem; }
[data-testid="stTopNav"] a p, [data-testid="stTopNav"] button p, [data-testid="stTopNav"] [data-testid="stMarkdownContainer"] p { font-size: 1.1rem; font-weight: 600; }
"""

st.markdown("<style>" + T(CSS) + "</style>", unsafe_allow_html=True)


_PAGE = {"slug": "chart", "i": 0}


def hero(title, question):
    _PAGE["slug"] = "".join(c if c.isalnum() else "_" for c in title.lower()).strip("_")
    _PAGE["i"] = 0
    st.markdown(f'<div class="hero"><h1>{title}</h1><p>{question}</p></div>',
                unsafe_allow_html=True)
    st.html(sizzle.fx_html(), unsafe_allow_javascript=True)


def take(html):
    """One plain sentence under the hero: what stands out on this page."""
    st.markdown(f'<div class="take">{html}</div>', unsafe_allow_html=True)


def bars(fig, top):
    """Value labels with thousands commas, a zero baseline and headroom so labels never clip."""
    fig.update_traces(texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False)
    fig.update_yaxes(range=[0, float(top) * 1.15], tickformat=",")
    return fig


def style(fig, height=420, legend=True):
    """Common chart look. The legend sits right under the section title, not at the bottom."""
    fig.update_layout(
        template="plotly_white", height=height,
        font=dict(size=17, color=P["text"], family="Source Sans Pro, Arial, sans-serif"),
        margin=dict(l=10, r=10, t=70 if legend else 30, b=10), showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0,
                    title=None, font=dict(size=17, color=P["text"])),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(font_size=16, bgcolor=P["card"], font_color=P["text"], bordercolor=P["grid"]),
        modebar=dict(bgcolor="rgba(0,0,0,0)", color=P["soft"], activecolor=P["text"]))
    fig.update_xaxes(showgrid=False, title=None, tickfont=dict(size=16, color=P["text"]), linecolor=P["grid"])
    fig.update_yaxes(gridcolor=P["grid"], title=None, zeroline=False, tickfont=dict(size=16, color=P["text"]))
    return fig


def fig_table(fig):
    """The numbers behind a Plotly figure as one tidy table: series, category, value (+ error bars)."""
    frames = []
    for tr in fig.data:
        name = getattr(tr, "name", None) or ""
        if tr.type == "heatmap":
            z = pd.DataFrame(tr.z, index=list(tr.y), columns=list(tr.x))
            f = z.rename_axis(index="row", columns="column").stack().rename("value").reset_index()
            f.columns = ["row", "column", "value"]
            f.insert(0, "series", name or "heatmap")
        elif tr.type in ("bar", "scatter"):
            if tr.type == "scatter" and tr.mode == "text":
                continue                                   # label-only helper traces
            horiz = getattr(tr, "orientation", None) == "h" or (tr.type == "bar" and tr.error_x is not None
                                                                 and tr.error_x.array is not None)
            cat, val = (tr.y, tr.x) if horiz else (tr.x, tr.y)
            if cat is None or val is None:
                continue
            if tr.meta is not None and not isinstance(tr.meta, str):
                cat = tr.meta                              # real category names for manually grouped bars
            f = pd.DataFrame({"series": name, "category": list(cat), "value": list(val)})
            e = tr.error_x if horiz else tr.error_y
            if e is not None and e.array is not None:
                f["interval_plus"] = list(e.array)
                f["interval_minus"] = list(e.arrayminus if e.arrayminus is not None else e.array)
                f["interval_low"] = f["value"] - f["interval_minus"]
                f["interval_high"] = f["value"] + f["interval_plus"]
        else:
            continue
        frames.append(f)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def chart(fig, note=None):
    """Show a chart with a camera button (PNG, 3x) and a CSV download of exactly what is drawn."""
    _PAGE["i"] += 1
    name = f"ncf_career_center_{_PAGE['slug']}_{_PAGE['i']}"
    st.plotly_chart(fig, width="stretch", config={
        "displaylogo": False, "toImageButtonOptions": {"format": "png", "filename": name, "scale": 3},
        "modeBarButtonsToRemove": ["lasso2d", "select2d"]})
    df = fig_table(fig)
    c1, c2, c3 = st.columns([4, 1.5, 1.5])
    with c1:
        if note:
            st.caption(note)
    with c2:
        png_button()
    if not df.empty:
        c3.download_button("Download data (CSV)", df.to_csv(index=False).encode("utf-8"),
                           file_name=name + ".csv", mime="text/csv", key=name, use_container_width=True)


def png_button():
    """Visible 'Download chart (PNG)' button. It presses the Plotly camera of the chart just above it
    (client side, 3x resolution), so no image library is needed on the server."""
    css = """<style>html,body{margin:0;overflow:hidden;background:transparent}
button{width:100%;height:45px;border:1.67px solid __INK__;border-radius:999px;box-sizing:border-box;
background:__BTN__;color:__INK__;font:400 15.75px 'Source Sans Pro','Source Sans 3',system-ui,sans-serif;cursor:pointer;
box-shadow:0 4px 0 __INK__;transition:background .18s,color .18s,transform .1s,box-shadow .1s}
button:hover{background:__FILL__;color:__ONFILL__;box-shadow:0 4px 0 __GOLD__}
button:active{transform:translateY(4px);box-shadow:0 0 0 __GOLD__}</style>"""
    components.html(T(css) + """
<button id="b">Download chart (PNG)</button>
<script>
document.getElementById('b').onclick=function(){
  try{
    var node=window.frameElement, gd=null;
    while(node && !gd){
      var s=node.previousElementSibling;
      while(s && !gd){var f=s.querySelectorAll('.js-plotly-plot'); if(f.length) gd=f[f.length-1]; s=s.previousElementSibling;}
      node=node.parentElement;
    }
    var cam=gd && gd.querySelector('.modebar-btn[data-title*="png" i]');
    if(cam){cam.click();}else{alert('Use the camera icon at the top right of the chart.');}
  }catch(e){alert('Use the camera icon at the top right of the chart.');}
};
</script>""", height=52)


# ---- statistics helpers (hand-coded, no scipy) ----
Z = {0.80: 1.2816, 0.90: 1.6449, 0.95: 1.9600}
ERR = "#6B7280"        # whisker gray: readable on the background and on the bars


def lvl():
    """Interval level chosen on the page picker (shared across pages)."""
    return st.session_state.get("_lv", 0.95)


def zc():
    return Z[lvl()]


def lvs():
    return f"{int(round(lvl() * 100))}%"


def wilson(k, n, z=None):
    """Wilson score interval for a proportion, returned in percent. Behaves at small n and at 0 or 100%."""
    z = z or zc()
    if not n:
        return float("nan"), float("nan")
    p, den = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return (c - h) * 100, (c + h) * 100


def newcombe(k1, n1, k2, n2, z=None):
    """Newcombe hybrid-score interval for p1 - p2, in percentage points: (difference, low, high)."""
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = (v / 100 for v in wilson(k1, n1, z))
    l2, u2 = (v / 100 for v in wilson(k2, n2, z))
    d = p1 - p2
    return (d * 100, (d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)) * 100,
            (d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)) * 100)


def p_two_prop(k1, n1, k2, n2):
    """Two-sided p-value of the pooled two-proportion z-test."""
    p = (k1 + k2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 1.0 if se == 0 else math.erfc(abs(k1 / n1 - k2 / n2) / se / math.sqrt(2))


def cmp_mean(m1, s1, n1, m2, s2, n2):
    """Welch z interval and p-value for a difference of means: (difference, low, high, p)."""
    d, se = m1 - m2, math.sqrt(s1 ** 2 / n1 + s2 ** 2 / n2)
    return d, d - zc() * se, d + zc() * se, (1.0 if se == 0 else math.erfc(abs(d) / se / math.sqrt(2)))


def bh(ps):
    """Benjamini-Hochberg adjusted p-values (q-values, false discovery rate)."""
    m = len(ps)
    order_ = sorted(range(m), key=lambda i: ps[i])
    q, prev = [0.0] * m, 1.0
    for rank in range(m, 0, -1):
        i = order_[rank - 1]
        prev = min(prev, ps[i] * m / rank)
        q[i] = prev
    return q


def wil(ks, ns):
    """Wilson bounds for lists of counts (ns may be one number): returns (low list, high list) in percent."""
    ns = [ns] * len(ks) if not hasattr(ns, "__len__") else ns
    pairs = [wilson(float(k), float(n)) for k, n in zip(ks, ns)]
    return [p[0] for p in pairs], [p[1] for p in pairs]


def whisker(vals, lo, hi, color=ERR, horizontal=False, width=5):
    bar = dict(type="data", symmetric=False, array=[h - v for v, h in zip(vals, hi)],
               arrayminus=[v - l for v, l in zip(vals, lo)], visible=True, color=color, thickness=2, width=width)
    return {"error_x" if horizontal else "error_y": bar}


def share_change(df, grp, a, b, kcol):
    """Each group's share in year a vs year b: Newcombe interval, z-test p, Benjamini-Hochberg q across groups."""
    A, B = df[df.ay == a].set_index(grp)[kcol], df[df.ay == b].set_index(grp)[kcol]
    na, nb = float(A.sum()), float(B.sum())
    rows = []
    for g in A.index.union(B.index):
        ka, kb = float(A.get(g, 0)), float(B.get(g, 0))
        d, lo, hi = newcombe(ka, na, kb, nb)
        rows.append({"group": g, "k_a": ka, "k_b": kb, "share_a": ka / na * 100, "share_b": kb / nb * 100,
                     "diff": d, "lo": lo, "hi": hi, "p": p_two_prop(ka, na, kb, nb)})
    t = pd.DataFrame(rows)
    t["q"] = bh(t["p"].tolist())
    t["sig"] = t["q"] < (1 - lvl())
    return t


def change_table(t, label, a, b):
    out = pd.DataFrame({label: t["group"], f"Share {ay_name(a)} (%)": t.share_a.round(1),
                        f"Share {ay_name(b)} (%)": t.share_b.round(1), "Change (pts)": t["diff"].round(1),
                        f"{lvs()} CI low": t.lo.round(1), f"{lvs()} CI high": t.hi.round(1),
                        "p (z-test)": t.p.map(lambda v: f"{v:.3g}"), "q (BH)": t.q.map(lambda v: f"{v:.3g}"),
                        "Differs?": ["yes" if s_ else "no" for s_ in t.sig]})
    return out.reindex(t["diff"].abs().sort_values(ascending=False).index)


def tbl(df, name):
    """A table with its own CSV download."""
    st.dataframe(df, hide_index=True, width="stretch")
    st.download_button("Download table (CSV)", df.to_csv(index=False).encode("utf-8"),
                       file_name=f"ncf_career_center_{_PAGE['slug']}_{name}.csv", mime="text/csv",
                       key=f"{_PAGE['slug']}_{name}")


def method(text):
    st.markdown(f'<p class="note"><b>Method.</b> {text}</p>', unsafe_allow_html=True)


def visit_df():
    v = load("visit_stats").copy()
    v["ay"] = v["ay"].astype(int)
    for c in ("students", "mean", "sd", "median", "p90", "max_n"):
        v[c] = v[c].astype(float)
    return v.set_index("ay")


def visit_ci():
    """Normal-approximation interval for each year's mean visits per student."""
    v = visit_df()
    return {int(ay): (r["mean"] - zc() * r.sd / math.sqrt(r.students), r["mean"] + zc() * r.sd / math.sqrt(r.students))
            for ay, r in v.iterrows() if r.students > 1}


def gbars(cats, series, horizontal=False, sfx="", dec=0, ci_note=True):
    """Grouped bars drawn by hand so each value label sits beyond its whisker.
    series: dicts with name, color, vals and optional lo, hi (same units as vals)."""
    n, ns = len(cats), len(series)
    w = 0.8 / ns
    fig = go.Figure()
    top = 0.0
    for j, s_ in enumerate(series):
        vals = [float(v) for v in s_["vals"]]
        lo, hi = s_.get("lo"), s_.get("hi")
        pos = [i + (j - (ns - 1) / 2) * w for i in range(n)]
        has = lo is not None
        far = hi if has else vals
        top = max(top, max([v for v in far if v == v] or [0]))
        cd = list(zip(cats, lo if has else vals, hi if has else vals))
        hv = ("<b>%{customdata[0]}</b><br>" + s_["name"] + f": %{{{'x' if horizontal else 'y'}:,.{max(dec, 1) if sfx else dec}f}}" + sfx
              + (f"<br>{lvs()} CI %{{customdata[1]:,.1f}}{sfx} to %{{customdata[2]:,.1f}}{sfx}" if has else "")
              + "<extra></extra>")
        kw = dict(name=s_["name"], marker_color=s_["color"], width=[w * 0.9] * n, meta=list(cats),
                  customdata=cd, hovertemplate=hv)
        err = whisker(vals, lo, hi, horizontal=horizontal) if has else {}
        if horizontal:
            fig.add_trace(go.Bar(x=vals, y=pos, orientation="h", **kw, **err))
            fig.add_trace(go.Scatter(x=far, y=pos, mode="text", text=[f"   {v:,.{dec}f}{sfx}" for v in vals],
                                     textposition="middle right", showlegend=False, hoverinfo="skip",
                                     textfont=dict(size=15), cliponaxis=False))
        else:
            fig.add_trace(go.Bar(x=pos, y=vals, **kw, **err))
            fig.add_trace(go.Scatter(x=pos, y=far, mode="text", text=[f"{v:,.{dec}f}{sfx}" for v in vals],
                                     textposition="top center", showlegend=False, hoverinfo="skip",
                                     textfont=dict(size=15), cliponaxis=False))
    fig.update_layout(bargap=0, barmode="overlay")
    if horizontal:
        fig.update_yaxes(tickvals=list(range(n)), ticktext=list(cats), range=[n - 0.45, -0.55])
        fig.update_xaxes(range=[0, top * 1.22], ticksuffix=sfx, tickformat="," if not sfx else None)
    else:
        fig.update_xaxes(tickvals=list(range(n)), ticktext=list(cats), range=[-0.55, n - 0.45])
        fig.update_yaxes(range=[0, (100 if sfx and top > 60 else top) * 1.15], ticksuffix=sfx,
                         tickformat="," if not sfx else None)
    return fig


# ---- data (cached 10 minutes; the Update page clears the cache) ----
@st.cache_data(ttl=600, show_spinner="Loading from the database...")
def load(name):
    return getattr(db, name)()


try:
    fresh = load("freshness").iloc[0]
except Exception as e:
    st.error(f"The database could not be reached: {e}")
    st.stop()

CUR = int(fresh["current_ay"])           # academic year in progress
LAST = CUR - 1                            # latest complete year
last_date = fresh["last_date"]
SO_FAR = f"Jul 1 to {last_date:%b} {last_date.day}"
MONTHS = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun"]
MONTH_FULL = {"Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October",
              "Nov": "November", "Dec": "December", "Jan": "January", "Feb": "February",
              "Mar": "March", "Apr": "April", "May": "May", "Jun": "June"}


def ay_name(ay):
    return f"{ay - 1}-{str(ay)[2:]}"


def tag(df):
    """Mark years that are not full (so charts can show them lighter)."""
    df = df.copy()
    df["status"] = [PARTIAL if a == CUR else FULL for a in df["ay"]]
    df["year"] = [ay_name(a) + (" (so far)" if a == CUR else "") for a in df["ay"]]
    return df


def pct(a, b):
    return None if not b else f"{(a - b) / b * 100:+.0f}%"


def order(df):
    return df.sort_values("ay")["year"].drop_duplicates().tolist()


# Two-sided Student t critical values, df 1..10 (no scipy in this app). Beyond 10 df: normal values.
T_CRIT = {0.80: [3.078, 1.886, 1.638, 1.533, 1.476, 1.440, 1.415, 1.397, 1.383, 1.372, 1.282],
          0.90: [6.314, 2.920, 2.353, 2.132, 2.015, 1.943, 1.895, 1.860, 1.833, 1.812, 1.645],
          0.95: [12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 1.960]}


def tcrit(level, df):
    t = T_CRIT[level]
    return t[min(df, 11) - 1]


def estimate(level=0.95):
    """Pace-based finish for the year in progress: (estimates, past full years, current row).

    Ratio estimator. r_i = (count by this calendar date) / (full-year count) for each past full year i.
    Finish = so_far / r. Each estimate is (middle, low, high):
      middle = so_far / mean(r)
      low/high = so_far / (mean(r) +/- t * s * sqrt(1 + 1/n)), the prediction interval for the
      share of a NEW year (not just the mean share), mapped through the same formula.
    Needs n >= 2 past years; level is 0.80, 0.90 or 0.95."""
    p = load("pace")
    hist = p[p.ay < CUR].copy()
    now = p[p.ay == CUR].iloc[0]
    n = len(hist)
    out = {}
    for label, sf, full in [("Appointments", "sf_total", "full_total"),
                            ("Students served", "sf_students", "full_students")]:
        ratio = hist[sf] / hist[full]
        rbar, s = ratio.mean(), ratio.std(ddof=1)
        half = tcrit(level, n - 1) * s * (1 + 1 / n) ** 0.5
        r_hi, r_lo = min(rbar + half, 1.0), max(rbar - half, 0.05)
        out[label] = (now[sf] / rbar, now[sf] / r_hi, now[sf] / r_lo)
    return out, hist, now


def pace_diagnostics(hist, level):
    """Per-year share-finished table plus leave-one-year-out back-test for appointments."""
    h = hist.sort_values("ay").reset_index(drop=True)
    h["r"] = h.sf_total / h.full_total
    rows = []
    for i, row in h.iterrows():
        rest = h.drop(i)["r"]
        if len(rest) < 3:
            continue
        rb, s = rest.mean(), rest.std(ddof=1)
        half = tcrit(level, len(rest) - 1) * s * (1 + 1 / len(rest)) ** 0.5
        pred = row.sf_total / rb
        lo, hi = row.sf_total / min(rb + half, 1.0), row.sf_total / max(rb - half, .05)
        rows.append({"Academic year": ay_name(int(row.ay)), "Count by cutoff": int(row.sf_total),
                     "Actual full year": int(row.full_total), "Share finished by cutoff": round(row.r, 3),
                     "Predicted (others only)": round(pred), "Error %": round((pred - row.full_total) / row.full_total * 100, 1),
                     "Interval low": round(lo), "Interval high": round(hi),
                     "Actual inside interval": bool(lo <= row.full_total <= hi)})
    return h, pd.DataFrame(rows)


# =============================== story (public front door) ===============================
STORY_CSS = """
.block-container { max-width: 1280px; padding: 5.6rem 4vw 5rem; }
.s-kick { font-family: __DISPLAY__; font-weight: 500; letter-spacing: .14em; text-transform: uppercase;
        color: __TEXT__; font-size: 1.05rem; margin: 0 0 1.2rem 0; display: flex; align-items: center; gap: .8rem; }
.stMarkdown p.s-statement, p.s-statement { font-family: __DISPLAY__; font-weight: 800; font-size: clamp(1.8rem, 3.6vw, 3.2rem);
        line-height: 1.18; text-align: center; max-width: 56rem; margin: 3rem auto 5rem auto;
        color: __TEXT__; letter-spacing: -.01em; text-wrap: balance; }
.s-statement b { color: __HLCOL__; background: __HLBG__; font-weight: 800; }
.s-statement .dim { color: __SOFT__; font-weight: 500; }
.s-ch { margin: 4rem 0 .5rem 0; }
.s-ch p.s-head { font-size: clamp(2rem, 3.4vw, 3rem); }
.s-ch p.s-text { font-size: 1.25rem; }
.s-num { font-family: __DISPLAY__; font-weight: 800; color: __NUM__; line-height: .9;
        font-size: clamp(4.5rem, 10vw, 9rem); letter-spacing: -.03em; margin: 0; }
.s-num small { font-size: .38em; color: __GOLD__; letter-spacing: 0; }
.s-head { font-family: __DISPLAY__; font-weight: 800; color: __HEAD__; line-height: 1.02;
        font-size: clamp(2rem, 3.8vw, 3.4rem); margin: .6rem 0 1rem 0; letter-spacing: -.01em; }
.s-text { font-size: 1.3rem; color: __MUTED__; max-width: 32rem; line-height: 1.45; }
.s-reasons { margin: 1.5rem 0 3rem 0; }
.s-row { display: flex; justify-content: space-between; align-items: baseline; gap: 1.5rem;
        border-top: 3px solid __TEXT__; padding: 1.1rem .5rem; }
.s-row:last-child { border-bottom: 3px solid __TEXT__; }
.s-row:hover { background: __GOLD__; }
.s-row .t { font-family: __DISPLAY__; font-weight: 800; text-transform: uppercase;
        font-size: clamp(1.6rem, 3.4vw, 3rem); color: __HEAD__; line-height: 1; }
.s-row .n { font-family: __DISPLAY__; font-weight: 500; font-size: 1.5rem; color: __LINK__;
        white-space: nowrap; }
.s-row:hover .t, .s-row:hover .n { color: __NAVY__; }
.s-cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 1.2rem;
        margin: 2rem 0; }
.s-card { background: __PANEL__; border-radius: 24px; padding: 1.6rem 1.8rem; }
.s-card.gold { background: __GOLD__; }
.s-card .v { font-family: __DISPLAY__; font-weight: 800; color: __NUM__; font-size: clamp(3rem, 5vw, 4.6rem);
        line-height: 1; }
.s-card.gold .v { color: __NAVY__; }
.s-card .l { font-size: 1.15rem; color: __TEXT__; margin-top: .5rem; }
.s-card.gold .l { color: __NAVY__; }
.s-close { background: __DEEP__; border: 0; border-radius: 32px; padding: 3.4rem 3.4rem 3rem; margin: 5rem 0 1.5rem 0; }
.s-close h2 { font-family: __DISPLAY__; font-weight: 800; text-transform: uppercase; color: white !important;
        font-size: clamp(2.4rem, 5.6vw, 5rem) !important; line-height: .95; margin: 0 0 1rem 0; }
.s-close h2 em { font-style: normal; color: __GOLD__; }
.s-close p { color: __PALEC__; font-size: 1.3rem; max-width: 36rem; margin: 0; }
.s-foot { color: __SOFT__; font-size: 1rem; margin-top: 1rem; }
.s-slide { border-radius: 32px; margin: 0 0 1.4rem 0; display: flex; align-items: center;
        padding: 2.6rem clamp(1.6rem, 5vw, 4.4rem); box-sizing: border-box; overflow: hidden; contain: paint; }
.s-slide.dk { background: __DEEP__; border: 0; }
.s-slide.lt { background: __PANEL__; border: 0; }
.s-slide.dk .s-kick { color: __GOLD__; }
.s-slide.dk .s-num { color: __LGOLD__; }
.s-slide.dk .s-head { color: white; }
.s-slide.dk .s-text { color: __PALEC__; }
.s-slide.dk .s-row { border-color: rgba(255,255,255,.45); }
.s-slide.dk .s-row .t { color: white; }
.s-slide.dk .s-row .n { color: __LGOLD__; }
.s-slide .s-in { width: 100%; display: grid; grid-template-columns: minmax(0, 1.05fr) minmax(0, 1fr); gap: clamp(1.5rem, 4vw, 4rem);
        align-items: center; }
.s-slide .s-in.solo { grid-template-columns: 1fr; }
.s-slide .s-num { font-size: clamp(5rem, 12vw, 11rem); line-height: .85; }
.s-two { display: flex; flex-wrap: wrap; gap: 1rem 2.6rem; font-size: .55em; }
.s-two em { display: block; font: 600 1.15rem/1.2 'Source Sans Pro', system-ui, sans-serif; letter-spacing: .04em; margin-top: .6rem; }
.s-slide .s-head { font-size: clamp(2rem, 3.4vw, 3.2rem); margin-top: 1.2rem; }
.s-slide .s-text { font-size: 1.25rem; max-width: 36rem; }
.s-slide .s-row { padding: .7rem .5rem; }
.s-slide .s-row .t { font-size: clamp(1.05rem, 1.6vw, 1.5rem); line-height: 1.1; }
.s-slide .s-row .n { font-size: 1.3rem; }
.s-slide .s-reasons { margin: 0; }
.s-mini { position: relative; padding-top: 34px; }
.s-mini .row { --g: clamp(.2rem, .45vw, .42rem); display: flex; align-items: flex-start; gap: 0; }
.s-mini .c { flex: 1; min-width: 0; padding: 0 var(--g); }
.s-mini .bw { position: relative; border-bottom: 3px solid __SOFT__; margin: 0 calc(-1 * var(--g)); padding: 0 var(--g);
        height: clamp(220px, 34vh, 300px); }
.s-mini .bw i { position: absolute; left: var(--g); right: var(--g); bottom: 0; height: var(--h); background: __SAGE__;
        border-radius: 8px 8px 0 0; opacity: .6; box-sizing: border-box; }
.s-mini .c.hi i { background: __GOLD__; opacity: 1; }
.s-mini .c.part i { background: repeating-linear-gradient(45deg, __SAGE__ 0 8px, transparent 8px 14px); opacity: .9;
        border: 2px solid __SAGE__; }
.s-slide.lt .c i { background: __MAIN__; opacity: .35; }
.s-slide.lt .c.hi i { background: __GOLD__; opacity: 1; }
.s-slide.lt .c.part i { background: repeating-linear-gradient(45deg, __MAIN__ 0 8px, transparent 8px 14px); border-color: __MAIN__; opacity: .5; }
.s-mini .c em { position: absolute; left: 0; right: 0; bottom: var(--h); text-align: center; padding-bottom: .3rem;
        font-style: normal; font-family: __DISPLAY__; font-weight: 800; font-size: clamp(.8rem, 1.15vw, 1.05rem);
        color: __TEXT__; white-space: nowrap; }
.s-slide.dk .c em { color: white; }
.s-mini .c span { display: block; text-align: center; font-size: clamp(.7rem, .95vw, .9rem); margin-top: .5rem;
        color: __SOFT__; line-height: 1.15; min-height: 2.4em; }
.s-slide.dk .c span { color: __PALEC__; }
.s-mini .cap { font-size: .95rem; color: __SOFT__; margin: .9rem 0 0 0; }
.s-slide.dk .cap { color: __PALEC__; }
.s-mini.pct::before { content: "100% of the year's total"; position: absolute; top: 0; left: 0; right: 0; height: 34px;
        border-bottom: 2px dashed __SOFT__; font-size: .85rem; text-align: right; color: __SOFT__; box-sizing: border-box; }
.s-slide.dk .s-mini.pct::before { color: __PALEC__; border-color: __PALEC__; }
.s-nav { position: fixed; top: 4.2rem; left: 0; right: 0; z-index: 8999; display: flex; justify-content: safe center; gap: .4rem;
        padding: .45rem .8rem; overflow-x: auto; background: __BG__; border-bottom: 1px solid __GRID__;
        visibility: hidden; }
.s-nav.on { visibility: visible; }
.s-nav button { flex: none; background: none; border: 1px solid __GRID__; border-radius: 999px; padding: .3rem .95rem;
        color: __TEXT__; font: 600 .95rem 'Source Sans Pro', system-ui, sans-serif; cursor: pointer; }
.s-nav button:hover { border-color: __TEXT__; }
.s-nav button[aria-current="true"] { background: __NAVY__; border-color: __NAVY__; color: #fff; }
@media (max-width: 560px) { .s-nav { top: 3.6rem; } }
.s-prog { position: fixed; top: 0; left: 0; right: 0; height: 5px; z-index: 1000003; pointer-events: none; }
.s-prog i { display: block; height: 100%; width: 100%; background: __GOLD__; transform: scaleX(0); transform-origin: 0 50%; will-change: transform; }
/* reasons: one card per appointment type, stacking as you scroll (office-rules style) */
.r-stack { position: relative; margin: 0 0 3rem 0; padding-bottom: 1rem; }
.r-card { position: sticky; top: calc(7.6rem + var(--i) * .7rem); min-height: min(45vh, 370px); box-sizing: border-box;
        background: __PANEL__; border-radius: 32px; border: 0;
        padding: 1.7rem clamp(1.6rem, 4vw, 3.6rem) 1.5rem; margin: 0 0 1.4rem 0;
        display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: clamp(1.5rem, 4vw, 4rem);
        align-content: start; box-shadow: 0 -10px 24px __LIFT__; }
.r-card .k { font-size: 1.05rem; letter-spacing: .14em; text-transform: uppercase; color: __SOFT__; font-weight: 700;
        margin: 0 0 1.4rem 0; }
.r-card .k b { color: __HEAD__; }
.r-card .h { font-family: __DISPLAY__; font-weight: 800; text-transform: uppercase; color: __HEAD__;
        font-size: clamp(2.4rem, 5.2vw, 4.8rem); line-height: .95; letter-spacing: -.01em; margin: 0; padding: 0; }
.r-card .h.md { font-size: clamp(2rem, 4vw, 3.6rem); }
.r-card .h.lg { font-size: clamp(1.6rem, 3vw, 2.7rem); line-height: 1; }
.r-card .n { font-family: __DISPLAY__; font-weight: 800; color: __NUM__; font-size: clamp(3.4rem, 6vw, 5.6rem); line-height: .9; margin: 0; }
.r-card .u { font-size: 1.15rem; color: __TEXT__; margin: .4rem 0 0 0; }
.r-card .bar { height: 10px; background: __GRID__; border-radius: 6px; margin: 1.1rem 0 0 0; overflow: hidden; }
.r-card .bar i { display: block; height: 100%; background: __GOLD__; width: var(--w); }
.r-card .d { font-size: 1.2rem; line-height: 1.45; color: __MUTED__; margin: 1.6rem 0 0 0; max-width: 30rem; }
.r-card .d.soon { color: __SOFT__; font-style: italic; }
@media (max-width: 900px) { .r-card { grid-template-columns: 1fr; gap: 1rem; min-height: 0; padding: 1.5rem 1.3rem 1.4rem; border-radius: 26px; }
        .r-card .k { margin-bottom: .7rem; font-size: .9rem; } .r-card .d { margin-top: 1rem; font-size: 1.1rem; } .r-card .bar { margin-top: .8rem; } }
@media (max-width: 900px) { .s-slide .s-in { grid-template-columns: 1fr; } .s-slide { padding: 2rem 1.4rem; } }
"""

SCRIPT = """<script>
(function () {
  if (window.__sstop) window.__sstop();
  var main = document.querySelector('[data-testid="stMain"]');
  if (!main) return;
  /* height covered by the top bar plus the section links */
  function head() { var n = document.querySelector('.s-nav'); return n ? n.getBoundingClientRect().bottom : 0; }
  function paint() {
    var bar = document.querySelector('.s-prog i'), nav = document.querySelector('.s-nav');
    if (bar) bar.style.transform = 'scaleX(' + (main.scrollTop / Math.max(1, main.scrollHeight - main.clientHeight)).toFixed(4) + ')';
    if (!nav) return;
    var here = '', limit = head() + 120;
    nav.querySelectorAll('button').forEach(function (b) {
      var el = document.getElementById(b.dataset.to);
      if (el && el.getBoundingClientRect().top < limit) here = b.dataset.to;
    });
    nav.classList.toggle('on', here !== '');       /* hidden over the opening picture */
    nav.querySelectorAll('button').forEach(function (b) {
      var on = b.dataset.to === here;
      if (on && b.getAttribute('aria-current') !== 'true')   /* narrow screens: keep it in view */
        nav.scrollLeft = b.offsetLeft - (nav.clientWidth - b.offsetWidth) / 2;
      b.setAttribute('aria-current', on);
    });
  }
  function jump(e) {
    var b = e.target.closest && e.target.closest('.s-nav button');
    var el = b && document.getElementById(b.dataset.to);
    if (el) main.scrollTop += el.getBoundingClientRect().top - head() - 12;
  }
  main.addEventListener('scroll', paint, { passive: true });
  document.addEventListener('click', jump);
  window.__sstop = function () { main.removeEventListener('scroll', paint); document.removeEventListener('click', jump); };
  paint();
})();
</script>"""


def _html(s):
    """Streamlit markdown treats indented or blank-line-separated HTML as code: flatten it."""
    return " ".join(line.strip() for line in s.splitlines() if line.strip())


def page_home():
    st.markdown("<style>" + T(STORY_CSS) + "</style>", unsafe_allow_html=True)

    s = tag(load("ay_summary"))
    a = s[s.ay == LAST].iloc[0]
    b = s[s.ay == LAST - 1].iloc[0]
    rr, rb = a["repeat"] / a.students * 100, b["repeat"] / b.students * 100
    wa, wb = a.walk_ins / a.total * 100, b.walk_ins / b.total * 100
    last_y, prev_y = (f'<span style="white-space:nowrap">{ay_name(y)}</span>' for y in (LAST, LAST - 1))

    # --- opener: every appointment as one dot, then four live figures ---
    sf0 = load("so_far").set_index("ay")
    facts = []
    if CUR in sf0.index and LAST in sf0.index:
        n0, o0 = sf0.loc[CUR], sf0.loc[LAST]
        ch = (n0.total - o0.total) / o0.total * 100 if o0.total else 0
        facts.append((f"{int(n0.total):,}", f"appointments since July 1, {'up' if ch >= 0 else 'down'} "
                      f"{abs(ch):.0f}% on the same dates last year"))
    facts += [(f"{int(a.students):,}", f"students came in {last_y}"),
              (f"{int(a.total):,}", f"appointments in {last_y}"),
              (f"{rr:.0f}%", f"of those students came back in {last_y}")]
    st.html(hero_art.hero_html(load("dot_field"), CUR, True, facts), unsafe_allow_javascript=True)

    # --- statement ---
    st.markdown(_html("""
<p class="s-statement">We believe a career starts with a <b>conversation</b>. That is why we keep the
<b>door open</b>, the calendar flexible, <span class="dim">and every student's next step in view.
Here is what that looked like, one number at a time.</span></p>"""), unsafe_allow_html=True)

    st.markdown(_html('<div class="s-nav">' + "".join(
        f'<button type="button" data-to="{i}">{t}</button>' for i, t in
        [("s-students", "Students"), ("s-back", "Coming back"), ("s-reasons", "Reasons"),
         ("s-months", "Busy months"), ("s-year", "This year")]) + '</div>'), unsafe_allow_html=True)
    st.html(T("<div class=\"s-prog\"><i></i></div>") + SCRIPT, unsafe_allow_javascript=True)

    # --- one big number per screen ---
    def slide(kick, num, head, text="", extra="", dark=False, sid=""):
        t = f'<p class="s-text">{text}</p>' if text else ""
        r = f'<div class="s-r">{extra}</div>' if extra else ""
        return _html(f'<section id="{sid}" class="s-slide {"dk" if dark else "lt"}"><div class="s-in{"" if extra else " solo"}">'
                     f'<div class="s-l"><p class="s-kick">{kick}</p><p class="s-num">{num}</p>'
                     f'<p class="s-head">{head}</p>{t}</div>{r}</div></section>')

    def show(sections):
        st.markdown("".join(sections), unsafe_allow_html=True)

    def cnt(v, suf=""):
        return f"{round(v):,}{suf}"

    def mini(vals, labels, hi, fmt="{:,.0f}", scale=None, part=None, cap=""):
        """Bars on a true zero baseline. scale=None -> tallest bar fills the box; scale=100 -> percent of 100."""
        top = scale or max(vals) or 1
        cols = "".join(
            f'<div class="c{" hi" if i == hi else ""}{" part" if i == part else ""}">'
            f'<div class="bw" style="--h:{max(v / top * 100, 0.8):.1f}%"><em>{fmt.format(v)}</em><i></i></div>'
            f'<span>{lab}</span></div>'
            for i, (v, lab) in enumerate(zip(vals, labels)))
        c = f'<p class="cap">{cap}</p>' if cap else ""
        return f'<div class="s-mini{" pct" if scale else ""}"><div class="row">{cols}</div>{c}</div>'

    # AY2019 (2018-19) is a partial first year, so charts start at AY2020; the year in progress is hatched
    sm = s[s.ay >= 2020].reset_index(drop=True)
    yl = [f"{x - 1 - 2000}-{x - 2000}" + ("<br>so far" if x == CUR else "") for x in sm.ay]
    hi = int((sm.ay == LAST).idxmax())                                     # highlight the latest full year
    part = int((sm.ay == CUR).idxmax()) if (sm.ay == CUR).any() else None
    s2 = sm.assign(share_back=sm["repeat"] / sm["students"] * 100, share_walk=sm["walk_ins"] / sm["total"] * 100)
    kw = dict(part=part)
    up = lambda x, y: ("Up " if x >= y else "Down ") + f"{abs((x - y) / y * 100):.0f}%"

    story = []
    story.append(slide("01 &nbsp; Showing up", cnt(a.students), f"students sat down with us in {last_y}.",
                      f"{up(a.students, b.students)} on {prev_y}. Each one counted once, however many times they came.",
                      mini(s2.students.tolist(), yl, hi, **kw), dark=True, sid="s-students"))
    story.append(slide("02 &nbsp; Every conversation", cnt(a.total), "appointments, start to finish.",
                      f"About {a.total / a.students:.1f} per student in {last_y}. "
                      "Cancelled appointments are not counted.",
                      mini(s2.total.tolist(), yl, hi, **kw)))
    story.append(slide("03 &nbsp; Coming back", cnt(rr, "<small>%</small>"), "of them came back for more.",
                      f"Two or more appointments in {last_y}; a year before it was {rb:.0f}%. "
                      "One conversation leads to the next: a resume, a mock interview, an offer.",
                      mini(s2.share_back.tolist(), yl, hi, "{:.0f}%", scale=100, **kw), dark=True, sid="s-back"))
    story.append(slide("04 &nbsp; The open door", cnt(wa, "<small>%</small>"), "of appointments were walk-ins.",
                      f"No booking needed. Students just showed up with a question. In {prev_y} it was {wb:.0f}%.",
                      mini(s2.share_walk.tolist(), yl, hi, "{:.0f}%", scale=100, **kw)))

    ty = load("type_by_year")
    top = (ty[(ty.ay == LAST) & (ty.appointment_type != "Type not recorded")].nlargest(6, "total"))
    story.append(_html(
        f'<div class="s-ch" id="s-reasons"><p class="s-kick">05 &nbsp; What brings them</p>'
        f'<p class="s-head">The {len(top)} reasons that bring most students to us.</p>'
        f'<p class="s-text">The biggest ones in {last_y}, with how many appointments each one filled.</p></div>'))
    try:
        desc = json.loads((Path(__file__).parent / "assets" / "reason_descriptions.json").read_text(encoding="utf-8"))
    except Exception:
        desc = {}
    cards = []
    for i, r in enumerate(top.itertuples()):
        name = r.appointment_type
        size = "" if len(name) <= 34 else ("md" if len(name) <= 60 else "lg")
        text = (desc.get(name) or "").strip()
        d = (f'<p class="d">{escape(text)}</p>' if text else
             '<p class="d soon">A short description of this appointment is coming soon.</p>')
        cards.append(
            f'<div class="r-card" style="--i:{i}"><div><p class="k">Reason <b>{i + 1:02d}</b> of {len(top):02d}</p>'
            f'<div class="h {size}">{escape(name)}</div></div>'
            f'<div><p class="n">{r.total:,}</p><p class="u">appointments in {last_y} '
            f'&middot; {r.total / a.total * 100:.0f}% of the year</p>'
            f'<div class="bar"><i style="--w:{r.total / top.total.max() * 100:.0f}%"></i></div>{d}</div></div>')
    show(story)
    st.markdown(_html(f'<div class="r-stack">{"".join(cards)}</div>'), unsafe_allow_html=True)

    m = load("monthly_by_year")
    full = m[(m.ay < CUR) & (m.ay > 2019)]
    avg = full.groupby("month")["total"].mean().reindex(MONTHS)
    peak, low = avg.idxmax(), avg.idxmin()
    st.markdown(slide("06 &nbsp; The rhythm of the year", f"{MONTH_FULL[peak][:3]}<small>.</small>",
                      f"{MONTH_FULL[peak]} is our busiest month.",
                      f"In a typical {MONTH_FULL[peak]} we hold about {avg[peak]:,.0f} appointments; "
                      f"in {MONTH_FULL[low]}, about {avg[low]:,.0f}.",
                      mini(avg.round(0).tolist(), MONTHS, MONTHS.index(peak)), sid="s-months"), unsafe_allow_html=True)

    # --- race of the years (animated, cumulative appointments by day of the academic year) ---
    dc = load("daily_cumulative")
    dc = dc[dc.ay >= 2020]
    cum = {}
    for ay_, g in dc.groupby("ay"):
        arr = [0] * 366
        for d_, n_ in zip(g.day, g.n):
            if 0 <= d_ <= 365:
                arr[int(d_)] += int(n_)
        run_, tot_ = [], 0
        for v_ in arr:
            tot_ += v_
            run_.append(tot_)
        cum[int(ay_)] = run_
    if CUR in cum:
        today_i = (pd.Timestamp(last_date) - pd.Timestamp(CUR - 1, 7, 1)).days
        st.html(sizzle.race_html(cum, CUR, today_i, f"{last_date:%B} {last_date.day}, {last_date.year}"),
                unsafe_allow_javascript=True)

    out, hist, now = estimate()
    mid_s, lo_s, hi_s = out["Students served"]
    mid_a, lo_a, hi_a = out["Appointments"]
    sf = load("so_far").set_index("ay")
    note = ""
    if CUR in sf.index and LAST in sf.index:
        n, o = sf.loc[CUR], sf.loc[LAST]
        note = (f"So far {n.students:,} students ({SO_FAR}), {pct(n.students, o.students)} against the same dates last year. ")
    ending = []
    both = "".join(f"<span>~{round(v, -1):,.0f}<em>{w}</em></span>"
                   for v, w in ((mid_s, "students"), (mid_a, "appointments")))
    ending.append(slide("07 &nbsp; And this year?", f'<span class="s-two">{both}</span>',
                      f"expected in {ay_name(CUR)}.",
                      f"{note}Estimated by June 30 from the pace of past years: likely {round(lo_s, -1):,.0f} to "
                      f"{round(hi_s, -1):,.0f} students and {round(lo_a, -1):,.0f} to {round(hi_a, -1):,.0f} "
                      f"appointments. Data runs through {last_date:%B} {last_date.day}.",
                      mini([float(v) for v in sm.students.where(sm.ay != CUR, round(mid_s, -1))], 
                           [l.replace("so far", "est.") for l in yl], hi, **kw),
                      dark=True, sid="s-year"))

    # --- the takeaway: the whole story in one paragraph, from live numbers ---
    ending.append(_html(f"""
<style>
.s-take {{ margin: 5rem 0 0 0; padding: clamp(2rem, 4vw, 3.4rem); border-radius: 32px; background: #202944; color: #fff;
  position: relative; overflow: hidden; }}
.s-take > * {{ position: relative; }}
.s-take .k {{ font: 500 .95rem 'Fraunces', Georgia, serif; letter-spacing: .14em; text-transform: uppercase; color: #B3A369; margin: 0 0 1rem 0; }}
.s-take h3 {{ font: 800 clamp(2rem, 4.4vw, 3.6rem)/1.05 'Fraunces', Georgia, serif !important; color: #fff !important;
  margin: 0 0 1.4rem 0; padding: 0; max-width: 46rem; text-transform: none; }}
.s-take h3 em {{ font-style: normal; color: #E9D280; }}
.s-take p.t {{ font-size: clamp(1.2rem, 1.8vw, 1.45rem); line-height: 1.5; color: #DCE3D5; margin: 0; max-width: 44rem; }}
.s-take p.n {{ margin: 1.2rem 0 0 0; font-size: .95rem; color: #8F9C8A; }}
</style>
<div class="s-take"><p class="k">The takeaway</p>
<h3>{last_y}: <em>{a.students:,} students</em> came <em>{a.total:,} times.</em></h3>
<p class="t">Students who find the door open tend to come back, and each visit makes a plan a little more real.
The next pages show who they are, why they come, when, and where this year is heading.</p>
<p class="n">Counted live from our records, cancelled appointments excluded.</p></div>"""))
    show(ending)

    # --- closing ---
    st.markdown(_html("""
<div class="s-close"><h2>Want the <em>details?</em></h2>
<p>The numbers pages go deeper: by class year, by reason, by month, and where this year is heading.</p></div>"""),
                unsafe_allow_html=True)
    st.markdown(T("""<style>
[data-testid="stElementContainer"]:has(> [data-testid="stPageLink"]), [data-testid="stPageLink"],
[data-testid="stPageLink"] > div { width: 100% !important; }
[data-testid="stPageLink"] a { background: __DEEP__; border: none; border-radius: 999px; width: 100%;
  justify-content: center; padding: .75rem .6rem; box-shadow: 0 5px 0 __GOLD__; transition: transform .1s, background .18s, box-shadow .1s; }
[data-testid="stPageLink"] a:hover { background: __LGOLD__; }
[data-testid="stPageLink"] a:active { box-shadow: 0 0 0 __GOLD__; }
[data-testid="stPageLink"] a p { color: white !important; font-weight: 700; font-size: clamp(.72rem, 1.05vw, .92rem);
  white-space: nowrap; }
[data-testid="stPageLink"] a:hover p { color: __NAVY__ !important; }
</style>"""), unsafe_allow_html=True)
    g = st.columns(4)
    for i, t in enumerate(["Overview", "Who they are", "Why they come", "When they come"]):
        g[i].page_link(PAGES[t], label=t if t != "Overview" else "Numbers at a glance")
    st.markdown(f'<p class="s-foot">Data through {last_date:%B} {last_date.day}, {last_date.year}. '
                'Only counts are shown: no names, emails or student IDs, ever.</p>',
                unsafe_allow_html=True)


# =============================== our numbers (detail) ===============================
# ---------- shared pieces for the "Our numbers" pages ----------
NUM_CSS = """
.kgrid { display: grid; grid-template-columns: repeat(auto-fit, minmax(235px, 1fr)); gap: 1rem; margin: .2rem 0 1.2rem; }
.kpi { position: relative; background: __METRIC__; border-radius: 20px; padding: 1.1rem 1.3rem 1.05rem;
        border: 1px solid __GRID__; overflow: hidden; }
.kpi .l { font-family: __DISPLAY__; font-weight: 500; font-size: .92rem; letter-spacing: .1em; text-transform: uppercase; color: __SOFT__; }
.kpi .v { font-family: __DISPLAY__; font-weight: 800; font-size: 3.3rem; line-height: 1.05; color: __NUM__; margin: .3rem 0 .45rem; }
.kpi .d { display: inline-block; font-weight: 700; font-size: .98rem; padding: .12rem .65rem; border-radius: 99px; }
.kpi .d.up { background: __SAGE__; color: __NAVY__; }
.kpi .d.down { background: __LGOLD__; color: __NAVY__; }
.kpi .d.flat { background: __GRID__; color: __SOFT__; }
.kpi .s { font-size: .95rem; color: __SOFT__; margin-top: .45rem; }
.kpi svg { position: absolute; right: 1.1rem; bottom: 1.1rem; width: 30%; height: 38px; overflow: visible; }
.kpi .s { padding-right: 34%; }
.sec { margin: 2.2rem 0 .5rem; }
.sec .t { font-family: __DISPLAY__; font-weight: 800; font-size: 1.9rem; color: __HEAD__; line-height: 1.15;
        padding-top: 1.1rem; border-top: 1px solid __GRID__; }
.sec .p { color: __SOFT__; font-size: 1.05rem; margin: .3rem 0 0 0; }
.keys { display: flex; flex-wrap: wrap; gap: .5rem 1.4rem; margin: .1rem 0 .3rem; font-size: 1rem; color: __SOFT__; }
.keys .kd { display: inline-flex; align-items: center; gap: .45rem; }
.keys .kd i { width: 14px; height: 14px; border-radius: 4px; display: inline-block; }
.ctlh { font-family: __DISPLAY__; font-weight: 500; letter-spacing: .12em; text-transform: uppercase; font-size: .85rem;
        color: __SOFT__; margin: 0 0 .1rem; }
"""

# ---- motion for the "Our numbers" pages (script in sizzle.fx_html tags the elements) ----
FX_CSS = """
.hero { position: relative; overflow: hidden; }
.hero::after { content: ""; position: absolute; pointer-events: none; right: max(2vw, calc(50vw - 640px)); top: 50%;
        width: 21rem; height: 21rem; transform: translateY(-46%); opacity: .5; background: url("__SHIELD__") center / contain no-repeat; }
.hero h1, .hero p { position: relative; z-index: 1; }
@media (max-width: 900px) { .hero::after { display: none; } }
@keyframes fx-fade { from { opacity: 0; } to { opacity: 1; } }
.take b { background-repeat: no-repeat; background-position: left; background-size: 100% 100%;
        animation: fx-hl 1s .7s cubic-bezier(.2,.8,.2,1) backwards; }
@keyframes fx-hl { from { background-size: 0% 100%; } to { background-size: 100% 100%; } }
.kpi { transition: transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s; animation-fill-mode: backwards; }
.kpi:hover { transform: translateY(-4px); box-shadow: 0 10px 24px -12px __SHADE__; }
.kpi::before { content: ""; position: absolute; left: 0; top: 0; height: 4px; width: 100%; background: __GOLD__; }
.kpi svg { animation: fx-wipe 1.1s .45s cubic-bezier(.3,.7,.2,1) both; }
@keyframes fx-wipe { from { clip-path: inset(-12px 100% -12px -4px); } to { clip-path: inset(-12px -12px -12px -4px); } }
.kpi svg circle { animation: fx-pop .5s 1.35s cubic-bezier(.3,1.6,.5,1) both; transform-box: fill-box; transform-origin: center; }
@keyframes fx-pop { from { transform: scale(0); opacity: 0; } to { transform: scale(1); opacity: 1; } }
.sec .t { position: relative; }
.sec .t::before { content: ""; position: absolute; left: 0; top: -1px; height: 3px; width: 3.4rem; background: __GOLD__;
        border-radius: 2px; transform: scaleX(0); transform-origin: left; transition: transform .8s .15s cubic-bezier(.2,.8,.2,1); }
.sec.fx-go .t::before { transform: scaleX(1); }
/* scroll-in: JS adds fx-r, then fx-go once the element is on screen */
.fx-r { opacity: 0; transform: translateY(18px);
        transition: opacity .7s ease, transform .8s cubic-bezier(.2,.8,.2,1); }
.fx-r.fx-go { opacity: 1; transform: none; }
/* bars grow from the baseline, their labels and whiskers fade in after them */
.fx-v:not(.fx-go) .barlayer .point path { transform: scaleY(0); }
.fx-h:not(.fx-go) .barlayer .point path { transform: scaleX(0); }
.fx-v .barlayer .point path, .fx-h .barlayer .point path { transform-box: fill-box; }
.fx-v .barlayer .point path { transform-origin: 50% 100%; }
.fx-h .barlayer .point path { transform-origin: 0% 50%; }
.fx-v.fx-go .barlayer .point path { animation: fx-barv .95s cubic-bezier(.2,.8,.2,1) backwards; }
.fx-h.fx-go .barlayer .point path { animation: fx-barh .95s cubic-bezier(.2,.8,.2,1) backwards; }
@keyframes fx-barv { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@keyframes fx-barh { from { transform: scaleX(0); } to { transform: scaleX(1); } }
.fx-v:not(.fx-go) .barlayer text, .fx-h:not(.fx-go) .barlayer text,
.fx-v:not(.fx-go) .errorbars, .fx-h:not(.fx-go) .errorbars { opacity: 0; }
.fx-v.fx-go .barlayer text, .fx-h.fx-go .barlayer text, .fx-v.fx-go .errorbars, .fx-h.fx-go .errorbars {
        animation: fx-fade .6s .75s ease backwards; }
/* lines are drawn left to right, markers pop in behind them */
.fx-line:not(.fx-go) .scatterlayer .lines path[data-fx] { stroke-dasharray: 1; stroke-dashoffset: 1; }
.fx-line.fx-go .scatterlayer .lines path[data-fx] { stroke-dasharray: 1; animation: fx-draw 1.5s .1s ease-out backwards; }
@keyframes fx-draw { from { stroke-dashoffset: 1; } to { stroke-dashoffset: 0; } }
.fx-line:not(.fx-go) .scatterlayer .points { opacity: 0; }
.fx-line.fx-go .scatterlayer .points { animation: fx-fade .6s 1s ease backwards; }
@media (prefers-reduced-motion: reduce) {
  .take, .take b, .kpi, .kpi::before, .kpi svg, .kpi svg circle { animation: none !important; }
  .fx-r { opacity: 1; transform: none; transition: none; }
}
"""

FX_CSS += "".join(f".fx-v.fx-go .barlayer .point:nth-child({i}) path {{ animation-delay: {i * 45}ms; }}"
                  f".fx-h.fx-go .barlayer .point:nth-child({i}) path {{ animation-delay: {i * 45}ms; }}" for i in range(2, 16))
st.markdown("<style>" + T(NUM_CSS + FX_CSS) + "</style>", unsafe_allow_html=True)


def sec(title, sub=None):
    st.markdown(_html(f'<div class="sec"><div class="t">{title}</div>'
                      + (f'<div class="p">{sub}</div>' if sub else "") + '</div>'), unsafe_allow_html=True)


def all_years():
    return sorted(int(y) for y in load("ay_summary")["ay"])


def ay_label(ay):
    ay = int(ay)
    return ay_name(ay) + (" (so far)" if ay == CUR else " (starts Oct 2018)" if ay == 2019 else "")


def year_bar(page, compare=True):
    """Year picker and 'compare with' picker, shared across pages. Returns (year, other or None)."""
    ys = all_years()[::-1]
    a0 = st.session_state.get("_ya", LAST)
    a0 = a0 if a0 in ys else LAST
    b0 = st.session_state.get("_yb", a0 - 1)
    b0 = b0 if b0 in ys else None
    with st.container(border=True):
        cols = st.columns([1, 1, 1, 1.7] if compare else [1, 1, 2.2])
        with cols[0]:
            st.markdown('<p class="ctlh">Year</p>', unsafe_allow_html=True)
            a = st.selectbox("Year", ys, index=ys.index(a0), format_func=ay_label,
                             key=f"{page}_a", label_visibility="collapsed")
        b = None
        if compare:
            with cols[1]:
                st.markdown('<p class="ctlh">Compare with</p>', unsafe_allow_html=True)
                opts = [None] + ys
                b = st.selectbox("Compare with", opts, index=opts.index(b0) if b0 in opts else 0,
                                 format_func=lambda y: "No comparison" if y is None else ay_label(y),
                                 key=f"{page}_b", label_visibility="collapsed")
        with cols[-2]:
            st.markdown('<p class="ctlh">Interval level</p>', unsafe_allow_html=True)
            lv0 = lvl()
            lv = st.selectbox("Interval level", [0.80, 0.90, 0.95], index=[0.80, 0.90, 0.95].index(lv0),
                              format_func=lambda v: f"{int(v * 100)}% confidence", key=f"{page}_lv",
                              label_visibility="collapsed")
        with cols[-1]:
            st.markdown('<p class="ctlh">How to read this page</p>', unsafe_allow_html=True)
            st.caption(f"{N_MAIN.capitalize()} is the year you picked, {N_ACC} the year you compare it with. "
                       "Gray whiskers are confidence intervals at the chosen level. "
                       "Your choices stay when you move to another page.")
    st.session_state["_ya"], st.session_state["_yb"], st.session_state["_lv"] = a, b, lv
    return a, (None if b == a else b)


def key_row(a, b=None, other=True):
    items = [(MAIN, f"{ay_name(a)} (picked)")]
    if b:
        items.append((ACC, f"{ay_name(b)} (compared)"))
    if other:
        items.append((MAIN2, "Other years"))
    st.markdown(_html('<div class="keys">' + "".join(
        f'<span class="kd"><i style="background:{c}"></i>{t}</span>' for c, t in items) + '</div>'),
        unsafe_allow_html=True)


def spark(vals, hi=None):
    vals = [float(v) for v in vals]
    if len(vals) < 2:
        return ""
    lo, mx = min(vals), max(vals)
    rng = (mx - lo) or 1
    pts = [(i / (len(vals) - 1) * 100, 30 - (v - lo) / rng * 26 - 2) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    dot = ""
    if hi is not None and 0 <= hi < len(pts):
        dot = f'<circle cx="{pts[hi][0]:.1f}" cy="{pts[hi][1]:.1f}" r="4.5" fill="{ACC}" stroke="{MAIN}" stroke-width="1.5"/>'
    return (f'<svg viewBox="0 0 100 32" preserveAspectRatio="none"><polyline points="{line}" fill="none" '
            f'stroke="{MAIN}" stroke-width="2" vector-effect="non-scaling-stroke" stroke-linejoin="round" '
            f'stroke-linecap="round"/>{dot}</svg>')


def chip(new, old, mode="pct"):
    """A small up/down pill. mode 'pct' = percent change, 'pts' = percentage points, 'abs' = plain difference."""
    if new is None or old is None or (mode == "pct" and not old):
        return ""
    d = (new - old) / old * 100 if mode == "pct" else new - old
    unit = "%" if mode == "pct" else " pts" if mode == "pts" else ""
    shown = f"{abs(d):.0f}{unit}" if mode != "abs" else f"{abs(d):.1f}"
    if round(abs(d), 1) == 0:
        return '<span class="d flat">no change</span>'
    return f'<span class="d {"up" if d > 0 else "down"}">{"&#9650;" if d > 0 else "&#9660;"} {shown}</span>'


def kpis(cards):
    """cards: dicts with label, value, chip (html), sub, series, hi."""
    html = ""
    for c in cards:
        html += (f'<div class="kpi">{spark(c.get("series", []), c.get("hi")) if c.get("series") else ""}'
                 f'<div class="l">{c["label"]}</div><div class="v">{c["value"]}</div>'
                 f'{c.get("chip", "")}<div class="s">{c.get("sub", "")}</div></div>')
    st.markdown(_html(f'<div class="kgrid">{html}</div>'), unsafe_allow_html=True)


def year_bars(df, col, a, b=None, pct=False, decimals=0, height=400, k=None, n=None, ci=None):
    """One bar per year: the picked year navy, the compared year gold, the rest sage; the year in progress hatched.
    k, n: count columns -> Wilson intervals. ci: {ay: (low, high)} -> given intervals (e.g. a mean)."""
    d = tag(df.sort_values("ay"))
    vals = d[col].astype(float)
    colors = [MAIN if y == a else ACC if y == b else MAIN2 for y in d.ay]
    shapes = ["/" if y == CUR else "" for y in d.ay]
    sfx = "%" if pct else ""
    lo = hi = None
    if k and n:
        lo, hi = wil(d[k].tolist(), d[n].tolist())
    elif ci:
        lo = [ci[y][0] if y in ci else v for y, v in zip(d.ay, vals)]
        hi = [ci[y][1] if y in ci else v for y, v in zip(d.ay, vals)]
    marker = dict(color=colors, pattern=dict(shape=shapes, size=7, solidity=.45, fgcolor=colors, bgcolor=P["card"]))
    if lo is None:
        fig = go.Figure(go.Bar(
            x=d.year, y=vals, marker=marker, text=vals, texttemplate=f"%{{y:,.{decimals}f}}" + sfx,
            textposition="outside", cliponaxis=False, textfont=dict(size=16),
            hovertemplate="%{x}<br>%{y:,.2f}<extra></extra>" if decimals else "%{x}<br>%{y:,.0f}<extra></extra>"))
        top = float(vals.max())
    else:
        dd = max(decimals, 1) if pct else decimals
        hv = ("%{x}<br>%{y:,." + str(dd + (1 if decimals else 0)) + "f}" + sfx + f" ({lvs()} CI "
              "%{customdata[0]:,." + str(dd + (1 if decimals else 0)) + "f}" + sfx + " to %{customdata[1]:,."
              + str(dd + (1 if decimals else 0)) + "f}" + sfx + ")<extra></extra>")
        fig = go.Figure(go.Bar(x=d.year, y=vals, marker=marker, customdata=list(zip(lo, hi)), hovertemplate=hv,
                               **whisker(vals, lo, hi)))
        fig.add_trace(go.Scatter(x=d.year, y=hi, mode="text", textposition="top center", showlegend=False,
                                 text=[f"{v:,.{decimals}f}{sfx}" for v in vals], hoverinfo="skip",
                                 textfont=dict(size=16), cliponaxis=False))
        top = max(v for v in hi if v == v)
    fig.update_layout(bargap=.28)
    fig.update_yaxes(range=[0, (100 if pct and top > 60 else top) * 1.15],
                     tickformat="," if not pct else None, ticksuffix=sfx)
    return style(fig, height, legend=False)


def side_table(rows, a, b):
    """rows: (label, value_a, value_b, kind[, test]); kind 'n' count, 'p' percent, 'x' decimal.
    test = ('p', ka, na, kb, nb) for a share or ('m', ma, sa, na, mb, sb, nb) for a mean."""
    def f(v, k):
        return "-" if v is None else f"{v:,.0f}" if k == "n" else f"{v:.1f}%" if k == "p" else f"{v:.2f}"
    out = []
    for r in rows:
        lab, va, vb, k = r[:4]
        ci, pv = "-", "-"
        if va is None or vb is None:
            ch = "-"
        elif k == "p":
            ch = f"{va - vb:+.1f} pts"
        else:
            ch = f"{(va - vb) / vb * 100:+.0f}%" if vb else "-"
        if len(r) > 4 and va is not None and vb is not None:
            t = r[4]
            if t[0] == "p":
                _, lo, hi = newcombe(*t[1:])
                ci, pv = f"{lo:+.1f} to {hi:+.1f} pts", f"{p_two_prop(*t[1:]):.3g}"
            else:
                _, lo, hi, p_ = cmp_mean(*t[1:])
                ci, pv = f"{lo:+.2f} to {hi:+.2f}", f"{p_:.3g}"
        out.append({"Measure": lab, ay_name(a): f(va, k), ay_name(b): f(vb, k), "Change": ch,
                    f"{lvs()} CI of the change": ci, "p-value": pv})
    st.dataframe(out, hide_index=True, width="stretch")


def yr(df, ay):
    one = df[df.ay == ay]
    return one.iloc[0] if len(one) else None


def ay_data():
    s = load("ay_summary").copy()
    s["ay"] = s["ay"].astype(int)
    for c in ("avg_visits",):
        s[c] = s[c].astype(float)
    s["came_back"] = s["repeat"] / s["students"] * 100
    s["walk_share"] = s["walk_ins"] / s["total"] * 100
    return s


def fair_pair(a, b):
    """True when the pair is the year in progress against the year before: then use the same dates in both."""
    return b is not None and {a, b} == {CUR, CUR - 1}


def unfair_note(a, b):
    if CUR in (a, b) and not fair_pair(a, b) and b is not None:
        st.caption(f"{ay_name(CUR)} is still in progress, so it will look lower than a full year. "
                   f"For an even match, compare it with {ay_name(CUR - 1)}.")


def wrap(t, n=34):
    w = textwrap.wrap(t, n)
    return "<br>".join(w[:3]) + ("..." if len(w) > 3 else "")


# =============================== our numbers pages ===============================
def page_overview():
    hero("Numbers at a glance", "Pick a year, compare it with another, and see how the Center did.")
    a, b = year_bar("glance")
    s = ay_data()
    fair = fair_pair(a, b)
    sf = load("so_far").set_index("ay")
    full = s[(s.ay >= 2020) & (s.ay <= LAST)]
    hi = (full.ay.tolist().index(a)) if a in full.ay.tolist() else None

    def vals(ay):
        if fair:
            r = sf.loc[ay]
            return dict(students=r.students, total=r.total, third=r.total / r.students,
                        walk=r.walk_ins / r.total * 100)
        r = yr(s, ay)
        return dict(students=r.students, total=r.total, third=r.came_back, walk=r.walk_share)
    va, vb = vals(a), (vals(b) if b else None)
    note = f"Jul 1 to {last_date:%b} {last_date.day}" if fair else ""

    ra = yr(s, a)
    if b:
        chg = (va["students"] - vb["students"]) / vb["students"] * 100
        take(f"{'So far in' if a == CUR else 'In'} <b>{ay_name(a)}</b> the Center worked with "
             f"<b>{va['students']:,.0f} students</b> in <b>{va['total']:,.0f} appointments</b>: "
             f"{abs(chg):.0f}% {'more' if chg >= 0 else 'fewer'} students than {ay_name(b)}"
             f"{' over the same dates' if fair else ''}.")
    else:
        take(f"{'So far in' if a == CUR else 'In'} <b>{ay_name(a)}</b> the Center worked with "
             f"<b>{va['students']:,.0f} students</b> in <b>{va['total']:,.0f} appointments</b>.")
    cb = lambda k: (vb[k] if vb else None)
    sub = lambda txt, k, f: (f"{txt} in {ay_name(b)}: {f(vb[k])}" if vb else txt)
    kpis([
        dict(label="Students served", value=f"{va['students']:,.0f}", chip=chip(va["students"], cb("students")),
             sub=sub("Each student counted once", "students", lambda v: f"{v:,.0f}"),
             series=full.students.tolist(), hi=hi),
        dict(label="Appointments", value=f"{va['total']:,.0f}", chip=chip(va["total"], cb("total")),
             sub=sub("Completed, not cancelled", "total", lambda v: f"{v:,.0f}"),
             series=full.total.tolist(), hi=hi),
        dict(label="Visits per student" if fair else "Students who came back",
             value=f"{va['third']:.1f}" if fair else f"{va['third']:.0f}%",
             chip=chip(va["third"], cb("third"), "abs" if fair else "pts"),
             sub=sub("Appointments per student" if fair else "Two or more appointments", "third",
                     (lambda v: f"{v:.1f}") if fair else (lambda v: f"{v:.0f}%")),
             series=(full.total / full.students).tolist() if fair else full.came_back.tolist(), hi=hi),
        dict(label="Walk-in appointments", value=f"{va['walk']:.0f}%", chip=chip(va["walk"], cb("walk"), "pts"),
             sub=sub("Drop-in, not booked ahead", "walk", lambda v: f"{v:.0f}%"),
             series=full.walk_share.tolist(), hi=hi)])
    if fair:
        st.caption(f"{ay_name(CUR)} and {ay_name(CUR - 1)} are compared over the same dates ({note}), so it is an even match.")
    else:
        unfair_note(a, b)

    sec("Year by year", "Every academic year on one scale. Change the measure to see another side.")
    m = st.radio("Measure", ["Students served", "Appointments", "Students who came back (%)",
                             "Walk-in appointments (%)"], horizontal=True, label_visibility="collapsed")
    col, isp = {"Students served": ("students", False), "Appointments": ("total", False),
                "Students who came back (%)": ("came_back", True), "Walk-in appointments (%)": ("walk_share", True)}[m]
    key_row(a, b)
    kn = {"came_back": dict(k="repeat", n="students"), "walk_share": dict(k="walk_ins", n="total")}.get(col, {})
    chart(year_bars(s, col, a, b, pct=isp, **kn),
          note=(f"Gray whiskers: {lvs()} Wilson score interval for the share (n = students for 'came back', "
                "appointments for 'walk-in'). Counts are census totals and carry no sampling interval.") if kn
          else "Census count per academic year, no sampling interval; hatched bar = year in progress (partial). "
               "Unit: students counted once per year, or completed non-cancelled appointments.")
    st.caption(f"{ay_name(CUR)} is in progress (data through {last_date:%b} {last_date.day}) and drawn hatched. "
               "2018-19 starts in October 2018, when the old system's records begin.")

    if b:
        sec("Side by side", f"{ay_name(a)} against {ay_name(b)}, full years, with a test for each difference.")
        ra, rb = yr(s, a), yr(s, b)
        vs_ = visit_df()
        side_table([("Students served", ra.students, rb.students, "n"),
                    ("Appointments", ra.total, rb.total, "n"),
                    ("Visits per student", ra.avg_visits, rb.avg_visits, "x",
                     ("m", vs_.loc[a, "mean"], vs_.loc[a, "sd"], vs_.loc[a, "students"],
                      vs_.loc[b, "mean"], vs_.loc[b, "sd"], vs_.loc[b, "students"])),
                    ("Students who came back", ra.came_back, rb.came_back, "p",
                     ("p", ra["repeat"], ra.students, rb["repeat"], rb.students)),
                    ("Walk-in appointments", ra.walk_share, rb.walk_share, "p",
                     ("p", ra.walk_ins, ra.total, rb.walk_ins, rb.total))], a, b)
        method(f"Shares carry Wilson score intervals; the change in a share uses Newcombe's hybrid-score interval and a "
               f"pooled two-proportion z-test. The change in visits per student is a Welch z interval (visit counts are "
               f"right-skewed, but n is in the hundreds, so the mean is close to normal). Tests are unadjusted here; "
               f"the Who and Why pages adjust across many groups (Benjamini-Hochberg). These are <i>census</i> data, "
               f"not a sample, so an interval answers a process question: how far could a figure move from one year to "
               f"the next by chance alone, if each year is one draw from the Center's ongoing activity? Walk-in share is "
               f"over appointments, which cluster within students, so its intervals are somewhat optimistic.")

    sec("Keep exploring")
    g = st.columns(3)
    pages = [("Students served", "How many students did we reach?"),
             ("Who they are", "Which class years use the Center?"),
             ("Why they come", "What do students come for?"),
             ("When they come", "Which months are busiest?"),
             ("Coming back", "Do students return?"),
             ("Walk-ins and format", "Drop-in or scheduled, in person or online?"),
             ("Looking ahead", "Where is this year heading?")]
    for i, (t, d) in enumerate(pages):
        with g[i % 3]:
            st.page_link(PAGES[t], label=f"**{t}**\n\n{d}")


def page_served():
    hero("Students served", "How many students did the Center reach, and how often did they come?")
    a, b = year_bar("served")
    s = ay_data()
    ra, rb = yr(s, a), (yr(s, b) if b else None)
    full = s[(s.ay >= 2020) & (s.ay <= LAST)]
    hi = full.ay.tolist().index(a) if a in full.ay.tolist() else None
    take(f"In <b>{ay_name(a)}</b> each student came about <b>{ra.avg_visits:.1f} times</b> on average: "
         f"{ra.students:,} students, {ra.total:,} appointments.")
    cm = lambda k, mode="pct": chip(ra[k], rb[k], mode) if rb is not None else ""
    kpis([dict(label="Students served", value=f"{ra.students:,}", chip=cm("students"),
               sub=f"{ay_name(b)}: {rb.students:,}" if rb is not None else "Each counted once",
               series=full.students.tolist(), hi=hi),
          dict(label="Appointments", value=f"{ra.total:,}", chip=cm("total"),
               sub=f"{ay_name(b)}: {rb.total:,}" if rb is not None else "Every completed visit",
               series=full.total.tolist(), hi=hi),
          dict(label="Visits per student", value=f"{ra.avg_visits:.1f}", chip=cm("avg_visits", "abs"),
               sub=f"{ay_name(b)}: {rb.avg_visits:.1f}" if rb is not None else "Appointments / students",
               series=full.avg_visits.tolist(), hi=hi)])
    unfair_note(a, b)

    sec("Year by year")
    m = st.radio("Measure", ["Students (each counted once)", "Appointments", "Visits per student"],
                 horizontal=True, label_visibility="collapsed")
    col = {"Students (each counted once)": "students", "Appointments": "total", "Visits per student": "avg_visits"}[m]
    key_row(a, b)
    chart(year_bars(s, col, a, b, decimals=1 if col == "avg_visits" else 0,
                    ci=visit_ci() if col == "avg_visits" else None),
          note=(f"Gray whiskers: {lvs()} interval for the mean, mean ± z·s/√n with the year's own s and n "
                "(normal approximation).") if col == "avg_visits"
          else "Census count per academic year, no sampling interval. Students are distinct within each year; appointments "
               "are completed and non-cancelled. Hatched bar = year in progress.")
    st.markdown(f'<p class="note">Students are counted once per year. Appointments count every visit, so one '
                f'student with three visits adds three. {ay_name(CUR)} is in progress. 2018-19 begins in October 2018. '
                f'Counts are census totals, so they have no sampling interval; only averages and shares do.</p>',
                unsafe_allow_html=True)

    sec("Growth from one year to the next", "Change in the measure above compared with the year before (full years only).")
    g = s[(s.ay >= 2021) & (s.ay <= LAST)].copy().sort_values("ay")
    prev = s.set_index("ay")[col].astype(float)
    g["chg"] = [(r[col] - prev[r.ay - 1]) / prev[r.ay - 1] * 100 for _, r in g.iterrows()]
    cols = [MAIN if v >= 0 else ACC for v in g.chg]
    fig = go.Figure(go.Bar(x=[ay_name(y) for y in g.ay], y=g.chg, marker_color=cols, text=g.chg,
                           texttemplate="%{y:+.0f}%", textposition="outside", cliponaxis=False))
    fig.update_yaxes(ticksuffix="%", zeroline=True, zerolinecolor=P["dim"])
    pad = max(abs(g.chg).max() * 0.25, 5)
    fig.update_yaxes(range=[min(g.chg.min() - pad, -pad), g.chg.max() + pad])
    chart(style(fig, 340, legend=False),
          note="Year-over-year percent change, (x_t - x_{t-1}) / x_{t-1}, of the measure picked above; one bar per full academic "
               "year from 2020-21. A point estimate on census counts, so no interval. A short base year inflates the next change.")
    st.caption("2019-20 is a short year because of the spring 2020 shutdown, so its change and the one after it are unusual.")

    sf = load("so_far").set_index("ay")
    if CUR in sf.index and LAST in sf.index:
        sec(f"Fair comparison: {SO_FAR}", f"{ay_name(CUR)} against the same dates last year, so the year in progress is not penalized.")
        d = sf.loc[[LAST, CUR]].reset_index()
        d["year"] = d["ay"].map(ay_name)
        long = d.melt(id_vars="year", value_vars=["students", "total", "walk_ins"], var_name="m", value_name="n")
        long["m"] = long["m"].map({"students": "Students", "total": "Appointments", "walk_ins": "Walk-ins"})
        fig = px.bar(long, x="m", y="n", color="year", barmode="group", text="n",
                     color_discrete_sequence=[ACC, MAIN])
        bars(fig, long.n.max())
        chart(style(fig, 380),
              note="Cumulative counts from Jul 1 to the latest data date, for each of the two years (same window, so the "
                   "comparison is like for like). Students are distinct within the window, so the bar is not the sum of months.")

    with st.expander("See the numbers"):
        t = s[["year", "students", "total", "avg_visits", "one_time", "repeat"]].rename(columns={
            "year": "Year", "students": "Students", "total": "Appointments", "avg_visits": "Visits per student",
            "one_time": "Came once", "repeat": "Came back"})
        st.dataframe(t, hide_index=True, width="stretch")
    with st.expander("Distribution of visits per student, by year"):
        v = visit_df()
        ci = visit_ci()
        t = pd.DataFrame({"Year": [ay_label(y) for y in v.index], "Students (n)": v.students.astype(int).values,
                          "Mean": v["mean"].round(2).values, "SD": v.sd.round(2).values,
                          "Median": v["median"].values, "90th percentile": v.p90.values,
                          "Max": v.max_n.astype(int).values,
                          f"{lvs()} CI low": [round(ci[y][0], 2) if y in ci else None for y in v.index],
                          f"{lvs()} CI high": [round(ci[y][1], 2) if y in ci else None for y in v.index],
                          "SD/mean": (v.sd / v["mean"]).round(2).values})
        tbl(t, "visits_per_student")
        method("Visits per student is strongly right-skewed (median well below the mean, a long tail of heavy users), "
               "so the mean and its normal-approximation interval describe the average load, not a typical student; "
               "use the median and 90th percentile for that. Unit of analysis: one student-year. Appointments are "
               "completed, non-cancelled and dated on or before the latest load. The data are a census of everyone "
               "served, so the interval measures year-to-year process variability, not sampling error.")


def page_who():
    hero("Who they are", "Which class years use the Center, and has that changed?")
    a, b = year_bar("who")
    d = load("level_by_year").copy()
    d["ay"] = d["ay"].astype(int)
    levels = ["First year", "Second year", "Third year", "Fourth year+", "Graduate", "Alumni", "Other / unknown"]
    d["share"] = d["students"] / d.groupby("ay")["students"].transform("sum") * 100
    da = d[d.ay == a].sort_values("students", ascending=False)
    if len(da):
        t0 = da.iloc[0]
        take(f"In <b>{ay_name(a)}</b> the largest group was <b>{t0.class_level.lower()} students</b>: "
             f"{t0.students:,} of {da.students.sum():,}, or <b>{t0.share:.0f}%</b>.")
        n = da.set_index("class_level")
        top3 = da.head(3)
        kpis([dict(label=r.class_level, value=f"{r.share:.0f}%",
                   chip=(chip(r.share, d[(d.ay == b) & (d.class_level == r.class_level)].share.sum() or None, "pts")
                         if b else ""),
                   sub=f"{r.students:,} students") for r in top3.itertuples()])
    unfair_note(a, b)

    sec("The mix, group by group", "Count of students, or each group's share of the year.")
    mode = st.radio("Show", ["Number of students", "Share of students (%)"], horizontal=True, label_visibility="collapsed")
    col = "students" if mode.startswith("Number") else "share"
    series = []
    for yy, color in [(a, MAIN), (b, ACC)]:
        if yy is None:
            continue
        o = d[d.ay == yy].set_index("class_level").reindex(levels).fillna(0)
        s_ = dict(name=ay_name(yy), color=color, vals=o[col].tolist())
        if col == "share":
            s_["lo"], s_["hi"] = wil(o.students.tolist(), float(d[d.ay == yy].students.sum()))
        series.append(s_)
    chart(style(gbars(levels, series, horizontal=True, sfx="%" if col == "share" else "", dec=0), 520),
          note=(f"Gray whiskers: {lvs()} Wilson score interval for each group's share of that year's students."
                if col == "share" else "Count of distinct students per class level and year (current class level, so earlier "
                                       "years are approximate). Census count, no interval."))
    st.markdown('<p class="note">Class year is each student\'s current level, so earlier years are approximate '
                '(a recent graduate shows as Alumni in every year).</p>', unsafe_allow_html=True)

    if b:
        sec("Did the mix change?", f"Each group's share of students, {ay_name(b)} to {ay_name(a)}, with a test for each group.")
        tc = share_change(d, "class_level", a, b, "students")
        tbl(change_table(tc, "Class year", a, b), "class_year_change")
        method(f"Change in share = share in {ay_name(a)} minus share in {ay_name(b)}, in percentage points, with a Newcombe "
               f"hybrid-score {lvs()} interval and a pooled two-proportion z-test. Seven groups are tested at once, so the "
               f"q column is the Benjamini-Hochberg adjusted p-value (false discovery rate); a group \"differs\" when "
               f"q is below {1 - lvl():.2f}. Each student counts once per year, so the units are independent within a year. "
               f"A year-in-progress comparison covers fewer months, which can shift the mix for reasons of timing, not behavior.")

    sec("How the mix has changed", "Each bar is one year and adds up to 100%.")
    t = tag(d)
    fig = px.bar(t, x="year", y="share", color="class_level", category_orders={"year": order(t), "class_level": levels},
                 color_discrete_sequence=P["seq"], hover_data={"students": True, "share": ":.0f"})
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    chart(style(fig, 460),
          note="Stacked composition: each bar is one academic year, segments are each class level's share of that year's "
               "distinct students (they sum to 100%). Class level is the student's current value, a snapshot, so past "
               "years are approximate. No intervals are drawn on stacked shares; use the table above for those.")

    sec("Follow one group")
    pick = st.selectbox("Class year", levels, index=0)
    one = tag(d[d.class_level == pick].sort_values("ay"))
    key_row(a, b)
    one = one.assign(n_year=one.ay.map(d.groupby("ay").students.sum()))
    chart(year_bars(one, "share", a, b, pct=True, height=340, k="students", n="n_year"),
          note=f"Gray whiskers: {lvs()} Wilson score interval, n = all students served that year.")
    with st.expander("See the numbers"):
        p = d.pivot_table(index="class_level", columns="ay", values="students", aggfunc="sum").reindex(levels)
        p.columns = [ay_name(c) for c in p.columns]
        st.dataframe(p.fillna(0).astype(int), width="stretch")


def page_why():
    hero("Why they come", "What do students come to the Center for?")
    a, b = year_bar("why")
    d = load("type_by_year").copy()
    d["ay"] = d["ay"].astype(int)
    d["share"] = d["total"] / d.groupby("ay")["total"].transform("sum") * 100
    d["label"] = d["appointment_type"].map(wrap)
    c1, c2 = st.columns([1, 2])
    n = c1.slider("How many reasons to show", 4, 15, 8)
    basis = c2.radio("Count", ["Appointments", "Share of the year (%)"], horizontal=True)
    col = "total" if basis == "Appointments" else "share"
    da = d[d.ay == a].sort_values("total", ascending=False)
    known = da[da.appointment_type != "Type not recorded"]
    if len(known):
        k = known.iloc[0]
        take(f"The most common reason in <b>{ay_name(a)}</b> was <b>{k.appointment_type}</b>, with <b>{k.total:,}</b> "
             f"appointments ({k.share:.0f}% of the year).")
    top = da.head(n)
    labels = top.label.tolist()
    series = []
    for yy, color in [(a, MAIN), (b, ACC)]:
        if yy is None:
            continue
        sub = d[d.ay == yy]
        o = sub.set_index("label").reindex(labels)
        s_ = dict(name=ay_name(yy), color=color, vals=o[col].fillna(0).tolist())
        if col == "share":
            s_["lo"], s_["hi"] = wil(o.total.fillna(0).tolist(), float(sub.total.sum()))
        series.append(s_)
    sec(f"Top reasons in {ay_name(a)}" + (f", against {ay_name(b)}" if b else ""))
    chart(style(gbars(labels, series, horizontal=True, sfx="%" if col == "share" else "", dec=0),
                150 + n * (74 if b else 52)),
          note=(f"Gray whiskers: {lvs()} Wilson score interval for the share of the year's appointments "
                "(optimistic: appointments cluster within students).") if col == "share"
          else "Count of completed, non-cancelled appointments per reason and year (unit: appointment). Census count, "
               "no interval. Reasons are appointment types; the top ones are shown.")
    st.markdown('<p class="note">"Type not recorded" means the appointment had no type in the source system. '
                'Types are the Center\'s own categories.</p>', unsafe_allow_html=True)
    unfair_note(a, b)

    if b:
        sec("Biggest changes", f"Share of the year, {ay_name(b)} to {ay_name(a)}, in percentage points, with {lvs()} intervals.")
        tc = share_change(d, "appointment_type", a, b, "total")
        shown = tc[tc.group != "Type not recorded"].sort_values("diff")
        pick = pd.concat([shown.head(5), shown.tail(5)]).drop_duplicates("group")
        xs = pick["diff"].tolist()
        fig = go.Figure(go.Bar(y=[wrap(t, 38) for t in pick.group], x=xs, orientation="h", meta=pick.group.tolist(),
                               marker_color=[MAIN if v >= 0 else ACC for v in xs],
                               marker_opacity=[1 if sg else 0.45 for sg in pick.sig],
                               customdata=list(zip(pick.lo, pick.hi, pick.q)),
                               hovertemplate="%{y}<br>%{x:+.2f} pts (CI %{customdata[0]:+.2f} to %{customdata[1]:+.2f}, "
                                             "q = %{customdata[2]:.3g})<extra></extra>",
                               **whisker(xs, pick.lo.tolist(), pick.hi.tolist(), horizontal=True)))
        fig.add_trace(go.Scatter(
            x=[h if v >= 0 else l for v, l, h in zip(xs, pick.lo, pick.hi)], y=[wrap(t, 38) for t in pick.group],
            mode="text", text=[(f"{v:+.1f}" + ("*" if sg else "")).join(["   " if v >= 0 else "", "" if v >= 0 else "   "])
                               for v, sg in zip(xs, pick.sig)],
            textposition=["middle right" if v >= 0 else "middle left" for v in xs], showlegend=False,
            hoverinfo="skip", textfont=dict(size=15), cliponaxis=False))
        fig.update_yaxes(autorange="reversed")
        r = max(float(pick.lo.abs().max()), float(pick.hi.abs().max())) * 1.3
        fig.update_xaxes(range=[-r, r], zeroline=True, zerolinecolor=P["dim"], ticksuffix=" pts")
        chart(style(fig, 90 + len(pick) * 54, legend=False),
              note=f"{N_MAIN.capitalize()}: bigger share than {ay_name(b)}; {N_ACC}: smaller. * and full color: differs after "
                   f"Benjamini-Hochberg adjustment (q < {1 - lvl():.2f}); faded bars do not.")
        with st.expander("All appointment types: change, interval, p and q"):
            tbl(change_table(tc, "Appointment type", a, b), "reason_change")
            method(f"Change in share of the year's appointments, Newcombe hybrid-score {lvs()} interval, pooled "
                   f"two-proportion z-test, then Benjamini-Hochberg across all {len(tc)} types. Appointments (not students) "
                   "are the unit, and one student can book several, so the test treats correlated rows as independent: "
                   "p-values and intervals are optimistic, and small differences should be read as suggestive. "
                   "Types with very few appointments have wide intervals and cannot be distinguished from noise.")

    sec("Follow reasons over time", "Share of each year's appointments. Pick the reasons to follow.")
    names = [t for t in da.appointment_type if t != "Type not recorded"]
    chosen = st.multiselect("Reasons", sorted(d.appointment_type.unique()), default=names[:3])
    if chosen:
        fig = go.Figure()
        for i, t in enumerate(chosen):
            o = d[(d.appointment_type == t) & (d.ay >= 2020)].sort_values("ay")
            colr = P["seq"][i % len(P["seq"])] if i else MAIN
            lo_, hi_ = wil(o.total.tolist(), d.groupby("ay").total.sum().reindex(o.ay).tolist())
            err = whisker(o.share.tolist(), lo_, hi_, color=colr, width=3)
            err["error_y"]["thickness"] = 1.5
            fig.add_trace(go.Scatter(x=[ay_name(y) for y in o.ay], y=o.share, name=wrap(t, 40).replace("<br>", " "),
                                     mode="lines+markers", line=dict(color=colr, width=4),
                                     marker=dict(size=9), **err))
        fig.update_yaxes(ticksuffix="%", rangemode="tozero")
        chart(style(fig, 420), note=f"Thin whiskers: {lvs()} Wilson score interval per year (appointments are the unit).")
    with st.expander("All appointment types for this year"):
        t = da[["appointment_type", "total", "students", "share"]].rename(columns={
            "appointment_type": "Type", "total": "Appointments", "students": "Students", "share": "Share (%)"})
        t["Share (%)"] = t["Share (%)"].round(1)
        st.dataframe(t, hide_index=True, width="stretch")


def pd_concat_unique(a, b):
    import pandas as pd
    out = pd.concat([a, b])
    return out[~out.index.duplicated()]


def page_when():
    hero("When they come", "Which months are busiest, and how does one year compare with another?")
    a, b = year_bar("when")
    m = load("monthly_by_year").copy()
    m["ay"] = m["ay"].astype(int)
    c1, c2 = st.columns([1, 2])
    measure = c1.radio("Count", ["Appointments", "Students"], horizontal=True)
    col = "total" if measure == "Appointments" else "students"
    typ = m[(m.ay >= 2020) & (m.ay <= LAST)].groupby("month")[col].mean().reindex(MONTHS)
    take(f"In a typical year <b>{MONTH_FULL[typ.idxmax()]}</b> is the busiest month (about <b>{typ.max():.0f}</b> "
         f"{measure.lower()}) and <b>{MONTH_FULL[typ.idxmin()]}</b> the quietest (about {typ.min():.0f}).")
    extra_pool = [y for y in all_years() if y not in (a, b)]
    extra = c2.multiselect("Add other years to the lines", extra_pool, format_func=ay_name, default=[])

    sec(f"{measure} by month", "Months run July to June, like the academic year.")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=MONTHS, y=typ.values, name="Typical year (average)", mode="lines",
                             line=dict(color=MAIN2, width=10), opacity=.9, hoverinfo="skip"))
    for i, y in enumerate(extra):
        row = m[m.ay == y].set_index("month").reindex(MONTHS)
        fig.add_trace(go.Scatter(x=MONTHS, y=row[col], name=ay_name(y), mode="lines", line=dict(color=P["lines"][i % 5], width=2),
                                 opacity=.8))
    for yy, color, w in [(b, ACC, 4), (a, MAIN, 5)]:
        if yy is None:
            continue
        row = m[m.ay == yy].set_index("month").reindex(MONTHS)
        fig.add_trace(go.Scatter(x=MONTHS, y=row[col], name=ay_label(yy), mode="lines+markers",
                                 line=dict(color=color, width=w), marker=dict(size=10), connectgaps=False))
    fig.update_xaxes(categoryorder="array", categoryarray=MONTHS)
    chart(style(fig, 500),
          note=f"Monthly time series, one line per academic year (x = month in Jul-Jun order). The {N_OTH} band is the mean of the "
               "full years 2019-20 onward. Observations are completed, non-cancelled appointments counted by appointment date. "
               "Months without records are left as gaps, not zeros.")
    st.markdown(f'<p class="note">The wide {N_OTH} band is the average of full years from 2019-20 to '
                f'{ay_name(LAST)}. A line that stops is a year still in progress. A missing month means no records, not zero.</p>',
                unsafe_allow_html=True)

    sec("Every year at a glance", "Darker means busier. Gaps are months with no records yet.")
    pv = m.pivot_table(index="ay", columns="month", values=col, aggfunc="sum").reindex(columns=MONTHS)
    pv = pv.sort_index(ascending=False)
    z = pv.values
    fig = go.Figure(go.Heatmap(
        z=z, x=MONTHS, y=[ay_label(y) for y in pv.index], xgap=3, ygap=3,
        colorscale=P["heat"], showscale=False,
        text=z, texttemplate="%{z:,.0f}", textfont=dict(size=14), hoverongaps=False,
        hovertemplate="%{y}, %{x}: %{z:,.0f}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", type="category")
    fig.update_xaxes(side="top")
    chart(style(fig, 90 + 46 * len(pv), legend=False),
          note="Heatmap of the year x month matrix, cell = the measure picked above, colour scaled linearly from the smallest to "
               "the largest cell. A blank cell is a month with no records. Colour encodes the raw count, so it also reflects "
               "how many days the Center was open.")

    wd = load("weekday_by_month").copy()
    wd["ay"] = wd["ay"].astype(int)
    wd = wd[(wd.ay >= 2020) & (wd.ay <= LAST)]
    if not wd.empty:
        sec("Which weekday, which month", "Average appointments on a day the Center had any, across the full years since 2019-20.")
        g = wd.groupby(["month", "dow"]).agg(total=("total", "sum"), days=("days_open", "sum")).reset_index()
        g["per_day"] = g["total"] / g["days"]
        dows = [d for d in range(1, 8) if g[g.dow == d]["total"].sum() >= 0.01 * g["total"].sum()]
        names = {1: "Mon", 2: "Tue", 3: "Wed", 4: "Thu", 5: "Fri", 6: "Sat", 7: "Sun"}
        pd_ = g.pivot(index="dow", columns="month", values="per_day").reindex(index=dows, columns=MONTHS)
        best = pd_.stack().idxmax()
        st.markdown(f'<p class="note">The busiest slot is <b>{names[best[0]]}s in {MONTH_FULL[best[1]]}</b>, about '
                    f'<b>{pd_.stack().max():.0f}</b> appointments on a day with any.</p>', unsafe_allow_html=True)
        fig = go.Figure(go.Heatmap(
            z=pd_.values, x=MONTHS, y=[names[d] for d in dows], xgap=3, ygap=3,
            colorscale=P["heat"], showscale=False,
            text=pd_.values, texttemplate="%{z:.1f}", textfont=dict(size=14), hoverongaps=False,
            hovertemplate="%{y} in %{x}: %{z:.1f} per day<extra></extra>"))
        fig.update_yaxes(autorange="reversed", type="category")
        fig.update_xaxes(side="top")
        chart(style(fig, 90 + 54 * len(dows), legend=False),
              note="Heatmap of weekday x month. Cell = total appointments divided by the number of days with at least one "
                   "appointment, pooled over full academic years 2019-20 onward (a proxy for days open, since the data has no "
                   "calendar of closures). Colour is scaled linearly from the smallest to the largest cell; weekdays with under "
                   "1% of all appointments are left out.")

    sec("Typical month", f"Average of full years with a {lvs()} interval for the mean, and your picked year drawn over it.")
    full_m = m[(m.ay >= 2020) & (m.ay <= LAST)].pivot_table(index="ay", columns="month", values=col, aggfunc="sum")
    full_m = full_m.reindex(columns=MONTHS)
    n_y, sd_y = full_m.count(), full_m.std()
    half = [tcrit(lvl(), int(k) - 1) * s_ / math.sqrt(k) if k > 1 else 0.0 for k, s_ in zip(n_y, sd_y.fillna(0))]
    lo_m, hi_m = (typ - half).clip(lower=0).tolist(), (typ + half).tolist()
    fig = go.Figure(go.Bar(x=MONTHS, y=typ.values, marker_color=MAIN2, name="Typical year (mean of full years)",
                           customdata=list(zip(lo_m, hi_m, sd_y.fillna(0), n_y)),
                           hovertemplate="%{x}: mean %{y:,.0f}<br>CI %{customdata[0]:,.0f} to %{customdata[1]:,.0f}"
                                         "<br>SD %{customdata[2]:,.0f}, n = %{customdata[3]} years<extra></extra>",
                           **whisker(typ.tolist(), lo_m, hi_m)))
    fig.add_trace(go.Scatter(x=MONTHS, y=hi_m, mode="text", text=[f"{v:,.0f}" for v in typ], showlegend=False,
                             textposition="top center", hoverinfo="skip", textfont=dict(size=15), cliponaxis=False))
    row = m[m.ay == a].set_index("month").reindex(MONTHS)[col]
    fig.add_trace(go.Scatter(x=MONTHS, y=row, name=ay_label(a), mode="lines+markers",
                             line=dict(color=MAIN, width=4), marker=dict(size=10)))
    fig.update_yaxes(range=[0, float(max(max(hi_m), row.max(skipna=True) or 0)) * 1.18], tickformat=",")
    chart(style(fig, 440), note=f"Gray whiskers: {lvs()} t-interval for the mean month across {int(n_y.max())} full years "
                                 f"(mean ± t(n-1)·s/√n, t = {tcrit(lvl(), int(n_y.max()) - 1):.2f}).")
    st.caption("2018-19 is left out of the average because its records start in October.")

    with st.expander("Seasonality table: mean, spread and seasonal index"):
        tot = typ.sum()
        t = pd.DataFrame({"Month": MONTHS, "Mean": typ.round(0).values, "SD across years": sd_y.round(0).values,
                          "CV (SD/mean, %)": (sd_y / typ * 100).round(0).values,
                          "Min": full_m.min().round(0).values, "Max": full_m.max().round(0).values,
                          "Share of the year (%)": (typ / tot * 100).round(1).values,
                          "Seasonal index (100 = average month)": (typ / typ.mean() * 100).round(0).values,
                          f"{lvs()} CI low": [round(v) for v in lo_m], f"{lvs()} CI high": [round(v) for v in hi_m],
                          "Years (n)": n_y.astype(int).values})
        tbl(t, "seasonality")
        method(f"Unit of analysis: one calendar month in one full academic year ({ay_name(2020)} to {ay_name(LAST)}, "
               f"n = {int(n_y.max())}). The mean is across years; SD is the sample standard deviation across years; "
               "the seasonal index is the month's mean divided by the average of the 12 monthly means. With so few years "
               "the intervals are wide and use Student's t rather than the normal. The pattern is descriptive: "
               "no formal time-series model (trend, autocorrelation) is fitted. The spring 2020 shutdown falls in "
               f"{ay_name(2020)} and inflates the spread for March to June.")


def page_back():
    hero("Coming back", "Do students come once, or do they keep coming back?")
    a, b = year_bar("back")
    s = ay_data()
    ra, rb = yr(s, a), (yr(s, b) if b else None)
    full = s[(s.ay >= 2020) & (s.ay <= LAST)]
    hi = full.ay.tolist().index(a) if a in full.ay.tolist() else None
    take(f"In <b>{ay_name(a)}</b>, <b>{ra.came_back:.0f}%</b> of students came back for a second appointment or more. "
         f"Students averaged <b>{ra.avg_visits:.1f}</b> visits.")
    kpis([dict(label="Came back", value=f"{ra.came_back:.0f}%", chip=chip(ra.came_back, rb.came_back, "pts") if rb is not None else "",
               sub=f"{ra['repeat']:,} students with two or more visits", series=full.came_back.tolist(), hi=hi),
          dict(label="Came once", value=f"{100 - ra.came_back:.0f}%",
               chip=chip(100 - ra.came_back, 100 - rb.came_back, "pts") if rb is not None else "",
               sub=f"{ra.one_time:,} students with a single visit", series=(100 - full.came_back).tolist(), hi=hi),
          dict(label="Visits per student", value=f"{ra.avg_visits:.1f}",
               chip=chip(ra.avg_visits, rb.avg_visits, "abs") if rb is not None else "",
               sub="Average appointments", series=full.avg_visits.tolist(), hi=hi)])
    if a == CUR or b == CUR:
        st.caption(f"{ay_name(CUR)} is in progress, so its share who came back looks lower: students have had less time to return.")

    sec("Share who came back", "Two or more appointments in the same academic year.")
    key_row(a, b)
    chart(year_bars(s, "came_back", a, b, pct=True, k="repeat", n="students"),
          note=f"Gray whiskers: {lvs()} Wilson score interval, n = students served that year.")
    if b:
        ra_, rb_ = yr(s, a), yr(s, b)
        dd_, lo_, hi_ = newcombe(ra_["repeat"], ra_.students, rb_["repeat"], rb_.students)
        pv_ = p_two_prop(ra_["repeat"], ra_.students, rb_["repeat"], rb_.students)
        st.markdown(f'<p class="note"><b>{ay_name(a)} vs {ay_name(b)}:</b> {dd_:+.1f} percentage points '
                    f'({lvs()} CI {lo_:+.1f} to {hi_:+.1f}; pooled z-test p = {pv_:.3g}). '
                    f'Newcombe hybrid-score interval. Each student counts once per year, so the units are independent '
                    f'within a year. Census data: read the interval as year-to-year process variability.</p>',
                    unsafe_allow_html=True)

    sec("How many times students visit", "Share of each year's students by number of appointments.")
    v = load("visit_bands").copy()
    v["ay"] = v["ay"].astype(int)
    bands = ["1 visit", "2 visits", "3 visits", "4 to 5 visits", "6 or more"]
    v["share"] = v["students"] / v.groupby("ay")["students"].transform("sum") * 100
    series = []
    for yy, color in [(a, MAIN), (b, ACC)]:
        if yy is None:
            continue
        o = v[v.ay == yy].set_index("band").reindex(bands).fillna(0)
        lo_, hi_ = wil(o.students.tolist(), float(v[v.ay == yy].students.sum()))
        series.append(dict(name=ay_name(yy), color=color, vals=o.share.tolist(), lo=lo_, hi=hi_))
    chart(style(gbars(bands, series, sfx="%", dec=0), 420),
          note=f"Gray whiskers: {lvs()} Wilson score interval for each band's share of the year's students.")

    sec("Every year", "Each bar adds up to 100% of that year's students.")
    t = tag(v)
    fig = px.bar(t, x="year", y="share", color="band", category_orders={"year": order(t), "band": bands},
                 color_discrete_sequence=[MAIN2, ACC, BLUE, TEAL, MAIN], hover_data={"students": True, "share": ":.0f"})
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    chart(style(fig, 440),
          note="Stacked composition of students by number of appointments in the year (the bands above); one bar per academic "
               "year, segments sum to 100%. Unit: one student-year. No intervals on the stacked shares; the year-by-year "
               "whiskers are on the charts above.")
    st.markdown('<p class="note">"Came back" means two or more appointments in that year. A year still in progress looks '
                'lower because students have had less time to return.</p>', unsafe_allow_html=True)
    method("Shares of students use Wilson score intervals (n = students that year); differences use the Newcombe hybrid-score "
           "interval and a pooled two-proportion z-test. Each student is counted once per year, so units are independent within "
           "a year, though the same student can appear in several years. Mean visits use mean ± z·s/√n with the year's own s; "
           "visits per student are right-skewed, so the mean is shown next to the median and 90th percentile on Students served. "
           "Census data: intervals describe year-to-year process variability. The year in progress is truncated, which biases "
           "both 'came back' and mean visits downward.")

    sec("Average visits per student")
    key_row(a, b)
    chart(year_bars(s, "avg_visits", a, b, decimals=1, height=360, ci=visit_ci()),
          note=f"Gray whiskers: {lvs()} interval for the mean (mean ± z·s/√n, year's own s and n).")
    if b:
        vs_ = visit_df()
        _, lo_, hi_, pv_ = cmp_mean(vs_.loc[a, "mean"], vs_.loc[a, "sd"], vs_.loc[a, "students"],
                                    vs_.loc[b, "mean"], vs_.loc[b, "sd"], vs_.loc[b, "students"])
        st.markdown(f'<p class="note"><b>{ay_name(a)} vs {ay_name(b)}:</b> difference in mean visits '
                    f'{vs_.loc[a, "mean"] - vs_.loc[b, "mean"]:+.2f} ({lvs()} CI {lo_:+.2f} to {hi_:+.2f}; Welch z p = {pv_:.3g}). '
                    f'Visits per student are right-skewed (median {vs_.loc[a, "median"]:.0f}, 90th percentile '
                    f'{vs_.loc[a, "p90"]:.0f} in {ay_name(a)}), so the mean is pulled up by a small group of heavy users; '
                    f'the Central Limit Theorem keeps the interval approximately valid at these sample sizes.</p>',
                    unsafe_allow_html=True)


def page_access():
    hero("Walk-ins and format", "Do students drop in or schedule, and do they meet in person or online?")
    a, b = year_bar("access")
    s = ay_data()
    f = load("access_by_year").copy()
    f["ay"] = f["ay"].astype(int)
    f["share"] = f["total"] / f.groupby("ay")["total"].transform("sum") * 100
    f["walk_rate"] = f["walk_ins"] / f["total"] * 100
    fmts = ["In person", "Online", "Phone, email or other"]
    ra, rb = yr(s, a), (yr(s, b) if b else None)
    take(f"In <b>{ay_name(a)}</b>, <b>{ra.walk_share:.0f}%</b> of appointments were walk-ins: "
         f"<b>{ra.walk_ins:,}</b> of {ra.total:,}.")

    def fshare(ay, name):
        o = f[(f.ay == ay) & (f.format == name)]
        return float(o.share.iloc[0]) if len(o) else 0.0
    full = s[(s.ay >= 2020) & (s.ay <= LAST)]
    hi = full.ay.tolist().index(a) if a in full.ay.tolist() else None
    ser = lambda name: [fshare(y, name) for y in full.ay]
    kpis([dict(label="Walk-ins", value=f"{ra.walk_share:.0f}%", chip=chip(ra.walk_share, rb.walk_share, "pts") if rb is not None else "",
               sub=f"{ra.walk_ins:,} of {ra.total:,} appointments", series=full.walk_share.tolist(), hi=hi),
          dict(label="In person", value=f"{fshare(a, 'In person'):.0f}%",
               chip=chip(fshare(a, "In person"), fshare(b, "In person"), "pts") if b else "",
               sub="Share of appointments", series=ser("In person"), hi=hi),
          dict(label="Online", value=f"{fshare(a, 'Online'):.0f}%",
               chip=chip(fshare(a, "Online"), fshare(b, "Online"), "pts") if b else "",
               sub="Share of appointments", series=ser("Online"), hi=hi)])
    unfair_note(a, b)

    sec("Walk-in share of appointments")
    key_row(a, b)
    chart(year_bars(s, "walk_share", a, b, pct=True, height=380, k="walk_ins", n="total"),
          note=f"Gray whiskers: {lvs()} Wilson score interval, n = appointments that year.")
    if b:
        dd_, lo_, hi_ = newcombe(ra.walk_ins, ra.total, rb.walk_ins, rb.total)
        pv_ = p_two_prop(ra.walk_ins, ra.total, rb.walk_ins, rb.total)
        st.markdown(f'<p class="note"><b>{ay_name(a)} vs {ay_name(b)}:</b> {dd_:+.1f} percentage points '
                    f'({lvs()} CI {lo_:+.1f} to {hi_:+.1f}; pooled z-test p = {pv_:.3g}).</p>',
                    unsafe_allow_html=True)

    sec("Meeting format", "Share of appointments by how they were held.")
    series, series_w = [], []
    for yy, color in [(a, MAIN), (b, ACC)]:
        if yy is None:
            continue
        o = f[f.ay == yy].set_index("format").reindex(fmts).fillna(0)
        n_tot = float(o.total.sum())
        lo_, hi_ = wil(o.total.tolist(), n_tot)
        series.append(dict(name=ay_name(yy), color=color, vals=o.share.tolist(), lo=lo_, hi=hi_))
        lo_w, hi_w = wil(o.walk_ins.tolist(), o.total.tolist())
        series_w.append(dict(name=ay_name(yy), color=color, vals=o.walk_rate.tolist(), lo=lo_w, hi=hi_w))
    chart(style(gbars(fmts, series, sfx="%", dec=0), 400),
          note=f"Gray whiskers: {lvs()} Wilson score interval, n = appointments that year.")

    sec("Walk-in rate within each format", "Of the appointments held this way, how many were drop-ins?")
    chart(style(gbars(fmts, series_w, sfx="%", dec=0), 380),
          note=f"Gray whiskers: {lvs()} Wilson score interval, n = appointments held in that format. "
               "Small formats have wide intervals.")

    sec("Format over the years", "Each bar adds up to 100%.")
    t = tag(f)
    fig = px.bar(t, x="year", y="share", color="format",
                 color_discrete_map={"In person": MAIN, "Online": ACC, "Phone, email or other": MAIN2},
                 category_orders={"year": order(t), "format": fmts})
    fig.update_yaxes(ticksuffix="%", range=[0, 100])
    chart(style(fig, 440),
          note="Stacked composition of appointments by meeting format, one bar per academic year (segments sum to 100%). Unit: "
               "one appointment. Blank formats are folded into 'Phone, email or other', so the share of that segment partly "
               "reflects data entry, not behavior.")
    st.markdown('<p class="note">Walk-in and format were recorded differently by the two systems (Handshake until July 2025, '
                'Symplicity since). Some years have more blanks than others, so read big jumps between those years with care.</p>',
                unsafe_allow_html=True)
    method("Intervals are Wilson score intervals for proportions; differences use the Newcombe hybrid-score interval with a "
           "pooled two-proportion z-test. The unit is the appointment, and one student can book several, so observations are "
           "clustered within students: the true uncertainty is somewhat wider than shown (design effect above 1). Data are a "
           "census of recorded appointments, so read intervals as year-to-year process variability, not sampling error. "
           "Walk-in and format come from two systems with different recording rules (Handshake to Jul 2025, Symplicity after), "
           "so differences across that boundary can reflect recording practice, not behavior. Tests are unadjusted for multiple comparisons.")


def page_ahead():
    hero("Looking ahead", f"Where is {ay_name(CUR)} likely to finish, based on how past years unfolded?")
    sfkey = {"Appointments": "sf_total", "Students served": "sf_students"}
    c1, c2 = st.columns([2, 1])
    with c1:
        with st.container(border=True):
            st.markdown('<p class="ctlh">What if the rest of the year runs different from usual?</p>', unsafe_allow_html=True)
            adj = st.slider("Rest of the year compared with the usual pace", -30, 30, 0, 5, format="%+d%%",
                            label_visibility="collapsed")
    with c2:
        level = st.radio("Interval level", [0.80, 0.90, 0.95], index=2, horizontal=True,
                         format_func=lambda v: f"{int(v * 100)}%")
        st.caption("Slide to test a busier or quieter rest of the year. The interval level sets how wide the range is.")
    out, hist, now = estimate(level)
    lv = f"{int(level * 100)}%"

    def shift(label, x):
        base = float(now[sfkey[label]])
        return base + (x - base) * (1 + adj / 100)
    est = {k: tuple(shift(k, x) for x in v) for k, v in out.items()}
    mid_a, lo_a, hi_a = est["Appointments"]
    take(f"At this pace {ay_name(CUR)} should finish near <b>{round(mid_a, -1):,.0f} appointments</b> "
         f"({lv} prediction interval {round(lo_a, -1):,.0f} to {round(hi_a, -1):,.0f}).")
    last = hist[hist.ay == LAST].iloc[0]
    cards = []
    for label, key in [("Appointments", "full_total"), ("Students served", "full_students")]:
        mid, lo, hi = est[label]
        cards.append(dict(label=f"{label}, expected finish", value=f"{round(mid, -1):,.0f}",
                          chip=chip(mid, float(last[key])),
                          sub=f"{lv} PI {round(lo, -1):,.0f} to {round(hi, -1):,.0f}. {ay_name(LAST)}: {int(last[key]):,}"))
    cards.append(dict(label="So far", value=f"{int(now['sf_total']):,}",
                      sub=f"Appointments, {SO_FAR}"))
    kpis(cards)
    n_h = len(hist)
    r_all = hist.sf_total / hist.full_total
    st.markdown(
        f'<p class="note"><b>Method.</b> Ratio estimator on the share of the year already complete. For each of the '
        f'{n_h} past full years, r<sub>i</sub> = count by {SO_FAR.split(" to ")[1]} / full-year count '
        f'(mean {r_all.mean():.3f}, sd {r_all.std(ddof=1):.3f}). Expected finish = so-far count / mean(r). '
        f'The range is a {lv} <i>prediction</i> interval for the share finished in a new year, '
        f'mean(r) &plusmn; t<sub>{n_h - 1}</sub>&middot;s&middot;&radic;(1 + 1/n), mapped through the same division. '
        f'It is not a confidence interval for the mean, and it covers pace variation only, not events that '
        f'change the rules (a new recording system, a staffing change). With n = {n_h} years it is wide and '
        f'assumes the years are exchangeable and r is roughly normal.</p>', unsafe_allow_html=True)
    with st.expander("Diagnostics: per-year shares and leave-one-year-out back-test"):
        hh, bt = pace_diagnostics(hist, level)
        st.markdown("**Share of the year finished by the same cutoff date**")
        share_tbl = pd.DataFrame({"Academic year": [ay_name(int(y)) for y in hh.ay],
                                  "Count by cutoff": hh.sf_total.astype(int), "Full year": hh.full_total.astype(int),
                                  "Share finished r": hh.r.round(3)})
        st.dataframe(share_tbl, hide_index=True, width="stretch")
        st.markdown(f"**Back-test.** Each past year predicted from the *other* years only, with a {lv} interval. "
                    f"Coverage: {int(bt['Actual inside interval'].sum())} of {len(bt)} years inside.")
        st.dataframe(bt, hide_index=True, width="stretch")
        st.download_button("Download back-test (CSV)", bt.to_csv(index=False).encode("utf-8"),
                           file_name="ncf_career_center_ahead_backtest.csv", mime="text/csv")

    sec("Against past years", "Full-year appointments, with the expected finish for this year.")
    h = hist.sort_values("ay")
    xs = [ay_name(y) for y in h.ay] + [ay_name(CUR) + " (expected)"]
    ys = h.full_total.astype(float).tolist() + [mid_a]
    cols = [MAIN2] * len(h) + [MAIN]
    fig = go.Figure(go.Bar(x=xs, y=ys, marker=dict(color=cols, pattern=dict(shape=[""] * len(h) + ["/"], size=7, solidity=.45,
                                                                           fgcolor=cols, bgcolor=P["card"])),
                           text=ys, texttemplate="%{y:,.0f}", textposition="outside", cliponaxis=False,
                           error_y=dict(type="data", symmetric=False, visible=True, color=P["errc"], thickness=3, width=8,
                                        array=[0] * len(h) + [hi_a - mid_a], arrayminus=[0] * len(h) + [mid_a - lo_a])))
    fig.update_yaxes(range=[0, max(ys + [hi_a]) * 1.18], tickformat=",")
    fig.update_layout(bargap=.28)
    chart(style(fig, 400, legend=False),
          note=f"{N_ERR.capitalize()} whisker: {lv} prediction interval for the expected finish (n = {n_h} past years). Method above.")

    sec("Running total through the year")
    m = tag(load("monthly_by_year"))
    fullm = m[(m.ay >= 2021) & (m.ay < CUR)]
    cum = (fullm.pivot_table(index="month", columns="ay", values="total", aggfunc="sum").reindex(MONTHS).fillna(0).cumsum())
    share = (cum / cum.iloc[-1]).mean(axis=1)
    fig = go.Figure()
    for ay in [LAST - 1, LAST]:
        y = m[m.ay == ay].set_index("month").reindex(MONTHS)["total"].fillna(0).cumsum()
        fig.add_trace(go.Scatter(x=MONTHS, y=y, name=ay_name(ay), mode="lines",
                                 line=dict(color=ACC if ay == LAST else MAIN2, width=4)))
    cur_m = m[m.ay == CUR].set_index("month").reindex(MONTHS)["total"]
    done = cur_m.dropna().index.tolist()
    actual = cur_m.fillna(0).cumsum()[done]
    fig.add_trace(go.Scatter(x=done, y=actual, name=f"{ay_name(CUR)} so far", mode="lines+markers",
                             line=dict(color=MAIN, width=5), marker=dict(size=9)))
    last_full = done[-2] if len(done) > 1 else done[-1]
    rest = MONTHS[MONTHS.index(last_full):]
    base = actual[last_full]
    shape = share.reindex(rest)
    proj = base + (mid_a - base) * (shape - shape.iloc[0]) / (1 - shape.iloc[0])
    fig.add_trace(go.Scatter(x=rest, y=proj, name="Estimate", mode="lines", line=dict(color=MAIN, width=4, dash="dash")))
    fig.update_xaxes(categoryorder="array", categoryarray=MONTHS)
    chart(style(fig, 480),
          note="Cumulative appointments by month. The dashed line is the point estimate: the year-to-date total plus the "
               "remaining expected volume, spread over the months with the average seasonal shape (share of the full-year "
               "total reached by each month, mean of full years 2020-21 onward). The last partial month is re-estimated.")
    st.caption("Appointments added up month by month. The dashed line is the estimate.")
    st.markdown('<p class="note">Estimates use full years from 2020-21 on. 2019-20 is left out because the spring 2020 shutdown '
                'changed everything, and 2018-19 because it starts in October. Future years beyond this one are not projected: '
                'two systems and few years of data would make that guess unreliable.</p>', unsafe_allow_html=True)


def page_about():
    hero("About the data", "Where the numbers come from and what they mean.")
    st.markdown(f"""
### What you are looking at
Every chart is a live question asked of the Career Center database, so what you see is always
what is stored there. Only counts appear. No names, emails or student IDs are shown.

### Words used
- **Academic year**: July 1 to June 30. "2025-26" means July 2025 to June 2026.
- **Students served**: each student counted once in the period shown.
- **Appointments**: every completed one-on-one appointment. Cancelled ones are left out.
- **Came back**: a student with two or more appointments in the year.
- **Walk-in**: a drop-in appointment that was not booked ahead.
- **Year in progress**: {ay_name(CUR)}. Data runs through **{last_date:%B} {last_date.day}, {last_date.year}**.

### Inside the database
The Center's records live in a small database, drawn below. Hover a card to see how it connects.
"""
    )
    st.html(sizzle.schema_html(load("schema_counts").set_index("k")["n"].to_dict()), unsafe_allow_javascript=True)
    st.markdown(f"""
### Where the data comes from
- **Handshake**: appointments from 2018 to July 31, 2025.
- **Symplicity**: appointments from August 1, 2025 onward.
- The two systems do not overlap, so no appointment is counted twice.

### Things to keep in mind
- Class year is each student's current level, so earlier years are approximate.
- 2018-19 begins in October 2018, so it is a short year.
- Group events, workshops and fairs are not in the data yet. These pages cover appointments.

To refresh the numbers from Symplicity, use the **Update data** page (staff only).
""")
    st.html(f"""<p style="margin:2.5rem 0 0; padding-top:1rem; border-top:1px solid rgba(32,41,68,.15);
        font-size:.95rem; color:#56647C">Built by <a href="{hero_art.LINKEDIN}" target="_blank" rel="noopener"
        style="color:{BLUE}; font-weight:600">{hero_art.AUTHOR}</a>, 2026. Career Success Intern, Data Science,
        New College of Florida.</p>""")


# =============================== staff ===============================
@st.cache_resource
def _update_state():
    """Shared by every visitor: stops two updates from running at once or back to back."""
    return {"running": False, "last": 0.0}


SIGN_IN_MINUTES = 30


def _signed_in():
    """The staff member signed in on this browser tab, or None. Expires after 30 idle minutes."""
    import time
    who = st.session_state.get("staff")
    if who and time.time() - who["at"] > SIGN_IN_MINUTES * 60:
        who = st.session_state.pop("staff") and None
    if who:
        who["at"] = time.time()
    return who


def page_update():
    import time

    import auth
    import updater

    hero("Update data", "Bring the dashboard up to date with Symplicity. Staff only.")

    need = updater.is_configured()
    missing = [k for k, ok in need.items() if not ok]
    if missing:
        st.warning("Not set up yet on this computer: " + ", ".join(missing) +
                   ". See the How to page.")
        return

    who = _signed_in()
    if not who:
        left, _ = st.columns([1, 1])
        with left, st.form("sign_in", clear_on_submit=False):
            st.markdown("#### Sign in")
            user = st.text_input("Username", autocomplete="username")
            pw = st.text_input("Password", type="password", autocomplete="current-password")
            ok = st.form_submit_button("Sign in", type="primary")
        if ok:
            try:
                st.session_state["staff"] = {**auth.sign_in(user, pw), "at": time.time()}
            except auth.AuthError as e:
                st.error(str(e))
                return
            st.rerun()
        st.caption("Each person has their own account, so every update is recorded under a name. "
                   "No account yet? See the How to page.")
        return

    a1, a2 = st.columns([5, 1], vertical_alignment="center")
    a1.markdown(f"Signed in as **{escape(who['name'])}**.")
    if a2.button("Sign out", width="stretch"):
        st.session_state.pop("staff", None)
        st.rerun()

    try:
        last, runs = auth.history()
    except auth.AuthError as e:
        st.error(str(e))
        return
    c1, c2 = st.columns(2)
    c1.metric("Latest appointment in the data", f"{last_date:%b} {last_date.day}, {last_date.year}")
    loaded = fresh["last_loaded"]
    c2.metric("Last updated by", last[0] if last else "No one yet")
    c2.caption(last[1] + " (Eastern)" if last else
               (f"Data was loaded {loaded:%b} {loaded.day}, {loaded.year}, before sign-ins existed."
                if loaded == loaded and loaded is not None else ""))
    st.markdown("""
Pressing **Update now** asks Symplicity for the newest appointment report, adds any new students,
and saves new or changed appointments. Nothing is deleted, and running it twice does no harm.
Only counts are shown here, never student information.
""")

    dry = st.checkbox("Practice run: check what would change, but save nothing", value=True)
    if st.button("Run practice check" if dry else "Update now", type="primary"):
        _run_update(who, dry, auth, updater)
        try:
            runs = auth.history()[1]
        except auth.AuthError:
            pass
    if runs:
        st.markdown("#### Recent updates")
        st.dataframe(runs, hide_index=True, width="stretch")


def _run_update(who, dry, auth, updater):
    import time

    state = _update_state()
    if state["running"]:
        st.info("An update is already running. Wait for it to finish.")
        return
    if time.time() - state["last"] < 60:
        st.info("An update just finished. Wait a minute before running another.")
        return
    try:
        run_id = auth.start_log(who["username"], dry)      # no log entry, no update
    except auth.AuthError as e:
        st.error(str(e))
        return

    def record(res=None, message=None):
        try:
            auth.finish_log(run_id, res, message)
        except auth.AuthError as e:
            st.warning(f"The update log could not be written: {e}")

    state["running"] = True
    log = st.status("Updating..." if not dry else "Practice check...", expanded=True)
    try:
        res = updater.run_update(dry_run=dry, progress=lambda m: log.write(m))
    except updater.UpdateError as e:
        log.update(label="Stopped. Nothing was changed.", state="error")
        st.error(str(e))
        record(message=str(e))
        return
    except Exception as e:      # never show details that could contain secrets or student data
        log.update(label="Stopped. Nothing was changed.", state="error")
        st.error(f"Something unexpected went wrong ({type(e).__name__}). Nothing was changed.")
        record(message=type(e).__name__)
        return
    finally:
        state["running"] = False
        state["last"] = time.time()
    record(res)

    log.update(label="Practice check finished. Nothing was saved." if dry else "Done. The dashboard is up to date.",
               state="complete")
    if not dry:
        st.cache_data.clear()
    st.markdown("#### " + ("What would change" if dry else "What changed"))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("New appointments", f"{res['appointments_new']:,}")
    m2.metric("Changed appointments", f"{res['appointments_changed']:,}")
    m3.metric("New students", f"{res['students_new']:,}")
    m4.metric("Latest appointment", f"{res['latest_date']:%b} {res['latest_date'].day}, {res['latest_date'].year}")
    if res["appointments_rejected"]:
        st.warning(f"{res['appointments_rejected']:,} appointments were not loaded because Symplicity has no "
                   "matching student for them. They are counted, never silently dropped.")
    if not res["report_rerun"]:
        st.info(f"The report could not be refreshed, so Symplicity's last completed run "
                f"({res['report_last_run'][:10]}) was used.")
    st.caption(f"The report held {res['report_rows']:,} appointments. Students in the database: "
               f"{res['students_before']:,} before, {res['students_after']:,} after.")


def page_howto():
    hero("How to", "Keep the numbers fresh, and understand how everything fits together.")

    st.markdown("### Ask an AI assistant where to find anything")
    st.markdown("""
Download this guide and give it to Claude, ChatGPT or any other AI chat (upload the file, or paste its text).
Then just ask, for example: *"Where do I see how many walk-ins we had last year?"* or
*"How do I download the monthly numbers for the Annual Report?"* The guide describes every page, number,
chart and download, so the assistant can tell you exactly where to click. It has no figures in it, so it
never goes out of date when the data refreshes.
""")
    guide = Path(__file__).parent / "assets" / "dashboard_guide_for_ai.md"
    st.download_button("Download the guide for AI assistants (.md)", guide.read_bytes(),
                       file_name="ncf_career_center_dashboard_guide.md", mime="text/markdown", key="ai_guide")

    st.markdown("### Update the numbers (about 2 minutes)")
    st.markdown("""
The numbers update themselves every morning at about 4 AM Eastern (a scheduled job on GitHub pulls the
latest appointments from Symplicity), so the dashboard is always current through the day before.
Update by hand only if you need today's appointments right away:

1. Open **Staff > Update data** at the top of the page.
2. **Sign in** with your own username and password (see *Give someone access* below if you do not have one).
3. Leave **Practice run** ticked and press **Run practice check**. It shows what would change and saves nothing.
4. If the counts look sensible, untick **Practice run** and press **Update now**.
5. Wait for "Done. The dashboard is up to date." Every page now shows the new numbers.

Running it twice does no harm: appointments are matched on their Symplicity record number, so nothing is counted twice, and nothing is ever deleted.
Every run, practice or real, is recorded with your name and shows under **Recent updates**.
""")

    st.markdown("### Give someone access")
    st.markdown("""
Accounts are made on the computer that runs the app, not on the website. In the project folder run:

```
.venv\\Scripts\\python scripts\\python\\add_user.py
```

It asks for a username, the person's name and a password (hidden while typed, and only a scrambled version is stored).
Run it again with the same username to reset a password. Add `--list` to see who has access, or
`--off USERNAME` to remove someone: their past updates stay in the log.
""")

    st.markdown("### What happens when you press Update now")
    st.markdown("""
1. The app asks Symplicity to re-run the saved report **Counseling Appointments (All)** and reads the result.
   The report is used because Symplicity's plain feed leaves out cancelled appointments.
2. New students are added to the database. Names, emails and N-numbers are used only to match people and are never shown.
3. New appointments are saved and changed ones are updated.
4. Any appointment whose student cannot be found is **counted as rejected**, never silently dropped.
5. Everything happens in one step: if something fails, nothing is changed.
""")

    st.markdown("### How the numbers are made")
    st.markdown("""
- **Academic year**: July 1 to June 30. "2025-26" is July 2025 to June 2026.
- **Students served**: each student counted once in the period.
- **Appointments**: completed one-on-one appointments. Cancelled ones are left out.
- **Came back**: students with two or more appointments in the year.
- **Walk-in share**: walk-in appointments divided by all appointments that year.
- **Expected this year**: the current year is compared with how complete past years were on the same date, then scaled up. It is an estimate, not a promise.
- **Sources**: Handshake up to July 31, 2025, Symplicity from August 1, 2025. They do not overlap.
""")

    st.markdown("### How the pieces fit")
    st.markdown("""
**Symplicity and Handshake** (where appointments are recorded) feed the **database** (Postgres on Supabase),
which the **dashboard** (this app) reads with a **read-only login** that cannot see student names or emails.
Only the Update page uses a separate login that can write, and it sits behind each person's own sign-in.
""")

    st.markdown("### Common questions")
    with st.expander("The numbers did not change after I updated"):
        st.markdown("Symplicity only holds what staff have entered. Check the **Latest appointment** date on the Update page. "
                    "If it is recent, the data is current. Charts also refresh on their own every ten minutes.")
    with st.expander("It says the report could not be refreshed"):
        st.markdown("The app used Symplicity's last completed run instead. If that run is old, open the report "
                    "in Symplicity, run it by hand, then update again.")
    with st.expander("Some appointments were rejected"):
        st.markdown("Those appointments belong to an email address with no student record. "
                    "Add the student in Symplicity, then run the update again and they will load.")
    with st.expander("It says too many wrong passwords"):
        st.markdown("After five wrong passwords that account locks for five minutes. Wait, then try again.")
    with st.expander("I want to add a new kind of data (workshops, events, internships)"):
        st.markdown("Each one needs its own Symplicity report with one row per student. Ask Jorge: the database "
                    "has room for them, the report and the loader still have to be added.")

    st.markdown("### Handing over")
    st.markdown("""
**Settle who owns these** before the person who built this leaves:
- The **database** (Supabase project) and its admin login
- The **Symplicity API token**
- The **staff accounts** (add the new person, switch off the one leaving)
- The **code repository** (private, on GitHub)

Pass passwords and tokens in person or through a password manager, never by email.

**Not done yet**
- Workshop, information session, event and lobby check-in attendance (needs per-student Symplicity reports)
- Internships and job postings
- Enrollment per year, needed for "share of students served"
- Short descriptions for the appointment types (`app/assets/reason_descriptions.json`)
""")

    st.markdown("### Running the app on another computer (for IT or a grader)")
    st.markdown("""
1. Copy the project folder and install the requirements: `pip install -r requirements.txt`
2. Create a file named `.env` next to `README.md` with the database settings (`PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD`).
   Add `PGADMIN_USER` and `PGADMIN_PASSWORD` (plus the Symplicity settings) only if this computer should be able to update data.
3. Start it: `streamlit run app/app.py`

The `.env` file holds passwords, so it is never saved in Git and never shared. Student data never leaves the database.
""")


# =============================== Our numbers hub ===============================
NUM_CARDS = [
    ("Overview", "glance", "At a glance", "Pick a year and compare it with another."),
    ("Students served", "served", "Students served", "How many students came, year after year."),
    ("Who they are", "who", "Who they are", "Class year and who walks in."),
    ("Why they come", "why", "Why they come", "Appointment reasons, from resumes to interviews."),
    ("When they come", "when", "When they come", "The busy months and the seasonal pattern."),
    ("Coming back", "back", "Coming back", "One-time visitors versus repeat students."),
    ("Walk-ins and format", "access", "Walk-ins and format", "Walk-in or booked, in person or online."),
    ("Looking ahead", "ahead", "Looking ahead", "Where this year is heading."),
    ("About", "about", "About the data", "Where the numbers come from and how they are built."),
]

HUB_CSS = """
.ng { border-top: 2px solid __INK__; margin: 0 0 1.5rem; }
a.nc { display: grid; grid-template-columns: 4.5rem 1fr minmax(0, 17rem) 3rem; align-items: center; gap: 1.4rem;
  padding: 1.35rem 1rem; border-bottom: 1px solid __GRID__; text-decoration: none !important; color: __INK__ !important;
  transition: background .25s, color .25s, padding .25s cubic-bezier(.2,.8,.2,1); }
a.nc:hover { background: __DEEP__; padding-left: 1.8rem; padding-right: .2rem; }
a.nc.nc.nc:focus-visible { outline: 3px solid __GOLD__; outline-offset: -3px; }
a.nc .nn { font: italic 500 1.7rem/1 __DISPLAY__; color: __GOLD__; }
a.nc b { display: block; font: 650 clamp(1.7rem, 3.2vw, 2.7rem)/1.05 __DISPLAY__; letter-spacing: -.015em; }
a.nc .nd { display: block; margin-top: .35rem; font-size: 1.08rem; color: __SOFT__; }
a.nc .nf { text-align: right; }
a.nc .nf em { display: block; font: 600 clamp(2rem, 3.6vw, 3.1rem)/1 __DISPLAY__; font-style: normal;
  font-variant-numeric: lining-nums tabular-nums; }
a.nc .nf i { display: block; margin-top: .3rem; font-style: normal; font-size: .95rem; line-height: 1.3; color: __SOFT__; }
a.nc .go { font-size: 1.8rem; color: __GOLD__; transition: transform .25s; }
a.nc:hover b { color: #fff; }
a.nc:hover .nd, a.nc:hover .nf i { color: __PALEC__; }
a.nc:hover .nf em { color: __LGOLD__; }
a.nc:hover .go { transform: translateX(6px); color: __LGOLD__; }
@media (max-width: 760px) {
  a.nc { grid-template-columns: 2.6rem 1fr; gap: .3rem .9rem; }
  a.nc .nf { grid-column: 2; text-align: left; }
  a.nc .go { display: none; }
}
@media (prefers-reduced-motion: reduce) { a.nc, a.nc .go { transition: none; } }
"""


def _hub_figures():
    """One live figure per question, keyed by page path: (figure, what it is)."""
    year = ay_name(LAST)
    s = load("ay_summary")
    a = s[s.ay == LAST].iloc[0]
    lv = load("level_by_year")
    lv = lv[lv.ay == LAST]
    known = lv[lv.class_level != "Other / unknown"]
    top_level = known.loc[known.students.idxmax()]
    ty = load("type_by_year")
    ty = ty[ty.ay == LAST]
    named = ty[ty.appointment_type != "Type not recorded"]
    top_type = named.loc[named.total.idxmax()]
    m = load("monthly_by_year")
    peak = m[(m.ay < CUR) & (m.ay > 2019)].groupby("month")["total"].mean().idxmax()
    sf = load("so_far").set_index("ay")
    now = int(sf.loc[CUR, "total"]) if CUR in sf.index else 0
    return {
        "glance": (f"{int(a.total):,}", f"appointments in {year}"),
        "served": (f"{int(a.students):,}", f"students in {year}"),
        "who": (f"{top_level.students / lv.students.sum() * 100:.0f}%",
                f"{top_level.class_level.replace('+', ' or later').lower()} students, the largest group"),
        "why": (f"{top_type.total / ty.total.sum() * 100:.0f}%",
                f"top reason: {top_type.appointment_type}"),
        "when": (peak, "busiest month on average"),
        "back": (f"{a['repeat'] / a.students * 100:.0f}%", f"came back in {year}"),
        "access": (f"{a.walk_ins / a.total * 100:.0f}%", f"walked in, {year}"),
        "ahead": (f"{now:,}", f"so far in {ay_name(CUR)}"),
        "about": (f"{int(s.total.sum()):,}", "appointments on record"),
    }


def page_numbers():
    hero("Our numbers", "What do you want to know? Pick a question, and the numbers behind it open up.")
    fig = _hub_figures()
    rows = "".join(
        f'<a class="nc" data-go="{p}" href="/{p}"><span class="nn">{i + 1:02d}</span>'
        f'<span><b>{t}</b><span class="nd">{d}</span></span>'
        f'<span class="nf"><em>{fig[p][0]}</em><i>{fig[p][1]}</i></span><span class="go">&rarr;</span></a>'
        for i, (_k, p, t, d) in enumerate(NUM_CARDS))
    st.markdown("<style>" + T(HUB_CSS) + "</style>" + _html(f'<div class="ng">{rows}</div>'),
                unsafe_allow_html=True)


# =============================== navigation ===============================
PAGES = {
    "Home": st.Page(page_home, title="Our story", default=True),
    "Numbers": st.Page(page_numbers, title="Our numbers", url_path="numbers"),
    "Overview": st.Page(page_overview, title="At a glance", url_path="glance"),
    "Students served": st.Page(page_served, title="Students served", url_path="served"),
    "Who they are": st.Page(page_who, title="Who they are", url_path="who"),
    "Why they come": st.Page(page_why, title="Why they come", url_path="why"),
    "When they come": st.Page(page_when, title="When they come", url_path="when"),
    "Coming back": st.Page(page_back, title="Coming back", url_path="back"),
    "Walk-ins and format": st.Page(page_access, title="Walk-ins and format", url_path="access"),
    "Looking ahead": st.Page(page_ahead, title="Looking ahead", url_path="ahead"),
    "About": st.Page(page_about, title="About the data", url_path="about"),
    "Update data": st.Page(page_update, title="Update data", url_path="update"),
    "How to": st.Page(page_howto, title="How to", url_path="howto"),
}

_NUMBER_PATHS = {p for _k, p, _t, _d in NUM_CARDS} | {"numbers"}
nav = st.navigation(list(PAGES.values()), position="hidden")

# ---- top bar: flat links (no drop-down), so "Our numbers" is a real page that leads to the others ----
TB_CSS = """
[data-testid="stHeader"] { background: transparent !important; pointer-events: none; }
[data-testid="stToolbar"] { pointer-events: none; }
[data-testid="stToolbar"] button, [data-testid="stToolbar"] a, [data-testid="stToolbar"] [role="button"] { pointer-events: auto; }
.tb { position: fixed; top: 0; left: 0; right: 0; height: 4.2rem; z-index: 9000; display: flex; align-items: center; gap: .3rem;
  padding: 0 4.5rem 0 1.1rem; background: __GLASS__; backdrop-filter: blur(14px) saturate(1.2);
  border-bottom: 1px solid __GRID__; }
.tb a { text-decoration: none !important; font: 700 1.08rem 'Source Sans Pro', system-ui, sans-serif; color: __INK__ !important;
  padding: .55rem 1.05rem; border-radius: 999px; position: relative; white-space: nowrap; transition: background .2s, color .2s, transform .2s; }
.tb a:hover { background: __FILL__; color: __ONFILL__ !important; }
.tb a:active { transform: translateY(2px) scale(.96); }
.tb a.on { background: __FILL__; color: __ONFILL__ !important; }
.tb a.logo { padding: 0 .9rem 0 0; margin-right: .5rem; background: none !important; display: flex; align-items: center; gap: .7rem; transform: none !important; }
.tb a.logo img { height: 2.9rem; width: 2.9rem; flex: none; object-fit: contain; border-radius: 10px; transition: transform .4s cubic-bezier(.2,1.4,.3,1); }
.tb a.logo:hover img { transform: rotate(-8deg) scale(1.08); }
.tb a.logo span { font: 800 1.15rem/1.05 __DISPLAY__; color: __HEAD__; }
.tb a.logo span i { display: block; font-style: normal; font-weight: 500; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; color: __SOFT__; }
.tb .sp { flex: 1; }
.tb a.staff { font-weight: 600; font-size: .98rem; color: __SOFT__ !important; }
.tb a.staff.on, .tb a.staff:hover { color: __ONFILL__ !important; }
@media (max-width: 900px) { .tb a.logo span { display: none; }
  .tb a.staff { display: none; } }
@media (max-width: 560px) { .tb { height: 3.6rem; padding: 0 2.9rem 0 .6rem; gap: .1rem; }
  .tb a { font-size: .95rem; padding: .45rem .7rem; }
  .tb a.logo { padding: 0 .4rem 0 0; margin-right: 0; flex: none; } .tb a.logo img { height: 2.3rem; width: 2.3rem; }
  .block-container { padding-top: 4.4rem !important; }
  .pbtn { white-space: nowrap; padding: .7rem 1.2rem; font-size: 1rem; gap: .55rem; }
  .ft { padding: 1.2rem 1.2rem; }
  [data-testid="stMetric"] [data-testid="stMetricValue"] { font-size: 2.1rem; }
  [data-testid="stMetric"] [data-testid="stMetricValue"] > div { white-space: normal; overflow: visible; text-overflow: clip; } }

/* light / night switch */
@media (max-width: 560px) { .tb .sp { display: none; } }

/* invisible helper blocks (style-only markdown, script-only html, the fixed bar) would each add a flex gap; collapse them */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] [data-testid="stMarkdownContainer"] > style:only-child),
[data-testid="stElementContainer"]:has(> .stHtml > script:only-child) { display: none; }
[data-testid="stElementContainer"]:has(.tb) { margin-bottom: -1rem; }

/* shared "key" buttons: fill on hover, press down on click */
.pbtn { display: inline-flex; align-items: center; gap: .7rem; padding: .8rem 1.6rem; border-radius: 999px; background: __BTN__;
  color: __INK__ !important; border: 2px solid __INK__; font: 800 1.08rem __DISPLAY__; text-decoration: none !important;
  box-shadow: 0 5px 0 __INK__; transition: background .18s, color .18s, border-color .18s, transform .1s, box-shadow .1s; }
.pbtn:hover { background: __FILL__; color: __ONFILL__ !important; border-color: __FILL__; box-shadow: 0 5px 0 __GOLD__; }
.pbtn:active { transform: translateY(5px); box-shadow: 0 0 0 __GOLD__; }
.pbtn b { background: __INK__; color: __BTN__; border-radius: 6px; padding: 0 .38rem; font: 800 1rem/1.3 Arial, sans-serif; transition: background .18s, color .18s; }
.pbtn:hover b { background: __ONFILL__; color: __FILL__; }
.pbtn.li:hover { background: #0A66C2; border-color: #0A66C2; color: #fff !important; box-shadow: 0 5px 0 #004182; }
.pbtn.li:hover b { background: #fff; color: #0A66C2; }
.pbtn.li:active { box-shadow: 0 0 0 #004182; }
/* Streamlit restyles any focused link (a rounded box and a ring); keep our shapes after a click */
a.pbtn.pbtn.pbtn:focus, a.pbtn.pbtn.pbtn:focus:not(:focus-visible) { border-radius: 999px; box-shadow: 0 5px 0 __INK__; }
a.pbtn.pbtn.pbtn:focus:hover { box-shadow: 0 5px 0 __GOLD__; }
a.pbtn.pbtn.pbtn.li:focus:hover { box-shadow: 0 5px 0 #004182; }
a.pbtn.pbtn.pbtn:focus:active { box-shadow: 0 0 0 __GOLD__; }
a.pbtn.pbtn.pbtn:focus-visible { outline: 3px solid __GOLD__; outline-offset: 4px; }
div.tb a:focus, div.tb a:focus:not(:focus-visible) { border-radius: 999px; box-shadow: none; }
div.tb a:focus-visible { outline: 3px solid __GOLD__; outline-offset: 1px; }
.ft { margin: 3.5rem 0 .5rem; padding: 1.5rem 1.8rem; background: __METRIC__; border: 1px solid __GRID__; border-radius: 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 1.2rem 2rem; flex-wrap: wrap; }
.ft div { font-size: 1.1rem; color: __SOFT__; line-height: 1.4; }
.ft div b { display: block; font: 800 1.45rem __DISPLAY__; color: __HEAD__; }
/* the other buttons in the app */
.stButton button, .stDownloadButton button { transition: background .18s, color .18s, transform .1s, box-shadow .1s !important;
  box-shadow: 0 4px 0 __INK__ !important; border: 2px solid __INK__ !important; border-radius: 999px !important; font-weight: 700 !important; }
.stButton button:hover, .stDownloadButton button:hover { background: __FILL__ !important; color: __ONFILL__ !important; border-color: __FILL__ !important; box-shadow: 0 4px 0 __GOLD__ !important; }
.stButton button:hover p, .stDownloadButton button:hover p { color: __ONFILL__ !important; }
.stButton button:active, .stDownloadButton button:active { transform: translateY(4px); box-shadow: 0 0 0 __GOLD__ !important; }
[data-testid="stPageLink"] a:active { transform: translateY(3px) !important; }
#ncf-pill:active { transform: translateY(2px) !important; }
"""
_cur = nav.url_path or ""
st.markdown("<style>" + T(TB_CSS) + "</style>" + _html(f"""
<div class="tb">
<a class="logo" data-go="" href="/"><img src="{LOGO_SMALL}" alt="New College of Florida"><span>Career Center<i>New College of Florida</i></span></a>
<a class="{'on' if _cur == '' else ''}" data-go="" href="/">Our story</a>
<a class="{'on' if _cur in _NUMBER_PATHS else ''}" data-go="numbers" href="/numbers">Our numbers</a>
<span class="sp"></span>
<a class="staff{' on' if _cur == 'update' else ''}" data-go="update" href="/update">Update data</a>
<a class="staff{' on' if _cur == 'howto' else ''}" data-go="howto" href="/howto">How to</a>
</div>"""), unsafe_allow_html=True)

# ---- interaction layer: jump-anywhere palette (press / or Ctrl+K), lit cards, click ripple ----
_JUMP = [
    ("Home", "", "Start", "The story: who we served and what it meant"),
    ("Numbers", "numbers", "Our numbers", "Pick a question and open the numbers behind it"),
    ("Overview", "glance", "Our numbers", "The year in a handful of headline numbers"),
    ("Students served", "served", "Our numbers", "How many students, year after year"),
    ("Who they are", "who", "Our numbers", "Class year and who comes in"),
    ("Why they come", "why", "Our numbers", "Appointment reasons: resumes, interviews, plans"),
    ("When they come", "when", "Our numbers", "Busy months and the seasonal pattern"),
    ("Coming back", "back", "Our numbers", "One-time visitors versus repeat students"),
    ("Walk-ins and format", "access", "Our numbers", "Walk-in or booked, in person or online"),
    ("Looking ahead", "ahead", "Our numbers", "Where this year is heading"),
    ("About", "about", "Our numbers", "Where the data comes from and how it is built"),
    ("Update data", "update", "Staff", "Refresh the numbers from the latest reports"),
    ("How to", "howto", "Staff", "Set up and run the app"),
]
with st.container(key="ux"):                       # hidden anchors: the palette clicks these for an in-app switch
    for _k, _p, _g, _d in _JUMP:
        st.page_link(PAGES[_k], label=_k)
st.markdown("<style>.st-key-ux{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);"
            "pointer-events:none;opacity:0}</style>", unsafe_allow_html=True)
st.html(sizzle.ux_html([{"t": PAGES[k].title, "p": p, "g": g, "d": d} for k, p, g, d in _JUMP]),
        unsafe_allow_javascript=True)
nav.run()

# ---- footer on every page: LinkedIn lives here, not in the top bar ----
st.markdown("<style>" + T(TB_CSS) + "</style>" + _html(f"""
<div class="ft"><div><b>Follow the Career Center</b>Jobs, events and news from the team, on LinkedIn.</div>
<a class="pbtn li" href="{LINKEDIN_URL}" target="_blank" rel="noopener noreferrer"><b>in</b>Find us on LinkedIn</a></div>"""),
            unsafe_allow_html=True)
