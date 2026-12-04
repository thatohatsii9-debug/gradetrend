import base64
import io
from pathlib import Path

import streamlit as st
from PIL import Image

LIME = "#DBED9B"
PALE_PINK = "#FDCFD5"
PINK = "#FF97AE"
RASPBERRY = "#F16588"
INK = "#3B2630"
CREAM = "#FFFDE8"

_ROOT = Path(__file__).resolve().parent.parent
MASCOT = next(
    (p for p in [_ROOT / "assets" / "mascot.png", _ROOT / "mascot.png", _ROOT / "ui" / "mascot.png"] if p.exists()),
    _ROOT / "assets" / "mascot.png",
)
MASCOT_HEIGHT = 190

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;700&display=swap');

:root{
  --lime:#DBED9B; --pale:#FDCFD5; --pink:#FF97AE;
  --rasp:#F16588; --ink:#3B2630; --cream:#FFFDE8;
  --line:#b9d9f3; --margin:#ffadc0;
}

.stApp, .stApp p, .stApp label, .stApp input, .stApp button,
.stApp textarea, .stApp h1, .stApp h2, .stApp h3 {
  font-family:'Space Grotesk', sans-serif;
}

/* pink sky */
.stApp{ background: var(--pale); }

/* green ground, pinned to the bottom of the screen */
.stApp::before{
  content:""; position: fixed; left:0; right:0; bottom:0; height:72px;
  background: var(--lime); border-top: 3px solid var(--ink);
  z-index: 0; pointer-events: none;
}

/* everything real sits above the ground */
[data-testid="stMain"], [data-testid="stHeader"]{ position: relative; z-index: 1; }
[data-testid="stHeader"]{ background: transparent; }
.block-container{ padding-top: 2.5rem; padding-bottom: 140px; max-width: 1100px; }

h1,h2,h3{ color: var(--rasp) !important; font-weight: 700 !important; }
hr{ border-color: var(--ink) !important; opacity:.2; }

/* ---------- retro windows (notebook paper) ---------- */
[data-testid="stVerticalBlockBorderWrapper"]{
  background-color: var(--cream);
  background-image:
    linear-gradient(90deg, transparent 8px, var(--margin) 8px, var(--margin) 10px, transparent 10px),
    repeating-linear-gradient(to bottom, transparent 0, transparent 29px, var(--line) 29px, var(--line) 30px);
  border: 2px solid var(--ink) !important;
  border-radius: 12px;
  box-shadow: 6px 6px 0 var(--ink);
  animation: fadeUp .6s ease both;
}
.win-bar{
  display:flex; align-items:center; gap:7px;
  border-bottom:2px solid var(--ink);
  padding:2px 4px 8px 4px; margin-bottom:10px;
}
.dot{ width:13px; height:13px; border-radius:50%; border:2px solid var(--ink); display:inline-block; }
.dot.r{ background:#ff6b6b; } .dot.y{ background:#ffd166; } .dot.g{ background:#9bd36a; }
.win-title{ margin-left:auto; font-weight:700; color:var(--ink); }

/* ---------- course title banner ---------- */
.course-head{
  display:flex; align-items:center; gap:14px;
  border:2px solid var(--ink); border-radius:10px;
  padding:10px 16px; margin:2px 0 14px 0;
  box-shadow:3px 3px 0 var(--ink);
  animation: pop .5s ease both;
}
.course-head .badge{
  width:42px; height:42px; border-radius:50%;
  background:#fff; border:2px solid var(--ink);
  display:flex; align-items:center; justify-content:center;
  font-weight:700; font-size:1.2rem; color:var(--ink); flex-shrink:0;
}
.course-head .cname{ font-size:1.6rem; font-weight:700; color:var(--ink); line-height:1.1; }
.course-head .emoji{ margin-left:auto; font-size:1.9rem; animation: floaty 4s ease-in-out infinite; }
.course-gap{ height:30px; }

.hero{
  background-color: var(--cream);
  background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 29px, var(--line) 29px, var(--line) 30px);
  border:2px solid var(--ink); border-radius:12px;
  box-shadow:6px 6px 0 var(--ink); padding:10px 16px 22px 16px;
  margin-bottom:26px; animation: fadeUp .7s ease both;
}
.hero-body{ text-align:center; padding:14px 0 4px 0; }
.hero-body h1{ color:var(--ink) !important; font-size:2.4rem; margin:0; }
.hero-body h1 span.name{ color:var(--rasp); }
.hero-body p{ margin:8px 0 0 0; color:var(--ink); opacity:.8; }
.cursor{ color:var(--rasp); animation: blink 1s steps(2) infinite; }

/* ---------- buttons ---------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button{
  background: var(--lime); color: var(--ink);
  border: 2px solid var(--ink); border-radius: 10px;
  font-weight:700; box-shadow:3px 3px 0 var(--ink);
  transition: transform .12s ease, box-shadow .12s ease, background .12s ease;
}
.stButton > button p, .stFormSubmitButton > button p{ color: inherit; }
.stButton > button:hover, .stDownloadButton > button:hover, .stFormSubmitButton > button:hover{
  background: var(--pink); color: var(--ink); border-color: var(--ink);
  transform: translate(-2px,-2px); box-shadow:5px 5px 0 var(--ink);
  animation: wiggle .4s ease;
}
.stButton > button:active, .stFormSubmitButton > button:active{
  transform: translate(2px,2px); box-shadow:0 0 0 var(--ink);
}
.stButton > button[kind="primary"], .stFormSubmitButton > button{
  background: var(--rasp); color:#fff;
}
.stButton > button[kind="primary"]:hover, .stFormSubmitButton > button:hover{
  background: var(--pink); color: var(--ink);
}

/* ---------- metrics (lined paper cards) ---------- */
[data-testid="stMetric"]{
  background-color:#fff;
  background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 23px, var(--line) 23px, var(--line) 24px);
  border:2px solid var(--ink); border-radius:12px;
  padding:12px 16px; box-shadow:4px 4px 0 var(--ink);
  transition: transform .15s ease; animation: pop .5s ease both;
}
[data-testid="stMetric"]:hover{ transform: translate(-2px,-4px) rotate(-1deg); }
[data-testid="stMetricValue"]{ color: var(--rasp); font-weight:700; }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"]{ gap:8px; }
.stTabs [data-baseweb="tab"]{
  background: var(--pale); border:2px solid var(--ink); border-radius:10px;
  padding:6px 16px; font-weight:700; transition: transform .12s ease;
}
.stTabs [data-baseweb="tab"]:hover{ transform: translateY(-2px); }
.stTabs [aria-selected="true"]{ background: var(--rasp) !important; color:#fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"]{ display:none; }

/* ---------- inputs ---------- */
.stTextInput input, .stNumberInput input{
  border:2px solid var(--ink) !important; border-radius:8px; background:#fff;
}
[data-baseweb="select"] > div{ border:2px solid var(--ink) !important; border-radius:8px; background:#fff; }
[data-testid="stDataFrame"]{ border:2px solid var(--ink); border-radius:10px; overflow:hidden; }

[data-testid="stExpander"]{
  background-color:#fff;
  background-image:
    linear-gradient(90deg, transparent 8px, var(--margin) 8px, var(--margin) 10px, transparent 10px),
    repeating-linear-gradient(to bottom, transparent 0, transparent 27px, var(--line) 27px, var(--line) 28px);
  border:2px solid var(--ink); border-radius:10px;
}
[data-testid="stExpander"] details{ background: transparent !important; border: none !important; }

[data-testid="stForm"]{ border:2px dashed var(--pink); border-radius:12px; background: rgba(255,255,255,.55); }
[data-testid="stAlert"]{ border:2px solid var(--ink); border-radius:10px; }
[data-testid="stDialog"] > div > div{
  background-color: var(--cream);
  background-image: repeating-linear-gradient(to bottom, transparent 0, transparent 29px, var(--line) 29px, var(--line) 30px);
  border:2px solid var(--ink); border-radius:14px;
  box-shadow:8px 8px 0 var(--ink);
}

/* ---------- progress bar ---------- */
.bar{
  position:relative; height:24px; background:#fff; border:2px solid var(--ink);
  border-radius:999px; overflow:hidden; margin:6px 0 4px 0;
}
.bar > span{
  display:block; height:100%; width:var(--w); background:var(--rasp);
  animation: grow 1.1s ease-out both, glow 2.2s ease-in-out infinite;
}
.bar > i{ position:absolute; top:0; bottom:0; width:3px; background:var(--ink); }
.bar-label{ font-size:.85rem; color:var(--ink); opacity:.75; }

/* ---------- floating decorations ---------- */
.float{
  position:fixed; font-size:30px; pointer-events:none; opacity:.8; z-index:1;
  animation: floaty 5s ease-in-out infinite;
}
.f1{ left:2%; top:22%; } .f2{ right:3%; top:30%; animation-delay:1.2s; }
.f3{ left:4%; top:62%; animation-delay:2.1s; } .f4{ right:5%; top:70%; animation-delay:.6s; }

/* ---------- animations ---------- */
@keyframes fadeUp { from{opacity:0; transform:translateY(24px);} to{opacity:1; transform:none;} }
@keyframes pop    { 0%{opacity:0; transform:scale(.85);} 70%{transform:scale(1.04);} 100%{opacity:1; transform:none;} }
@keyframes wiggle { 0%,100%{rotate:0deg;} 25%{rotate:-2deg;} 75%{rotate:2deg;} }
@keyframes floaty { 0%,100%{transform:translateY(0) rotate(-6deg);} 50%{transform:translateY(-18px) rotate(6deg);} }
@keyframes blink  { 50%{opacity:0;} }
@keyframes grow   { from{width:0;} to{width:var(--w);} }
@keyframes glow   { 0%,100%{filter:brightness(1);} 50%{filter:brightness(1.15);} }
</style>
"""


@st.cache_data(show_spinner=False)
def _build_mascot(_mtime):
    """Crop the empty space around the bunny, shrink it, return CSS for it."""
    try:
        img = Image.open(MASCOT).convert("RGBA")
        box = img.split()[3].getbbox()
        if box:
            img = img.crop(box)
        img.thumbnail((420, 420))
        w, h = img.size
        width = round(MASCOT_HEIGHT * w / h)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        data = base64.b64encode(buf.getvalue()).decode()
        return f"""
        <style>
        .stApp::after{{
          content:""; position: fixed; left: 2%; bottom: 0;
          width: {width}px; height: {MASCOT_HEIGHT}px;
          background: url("data:image/png;base64,{data}") no-repeat bottom center / contain;
          z-index: 2; pointer-events: none;
          transform-origin: bottom center;
          animation: sway 4s ease-in-out infinite;
        }}
        @keyframes sway{{ 0%,100%{{ transform: rotate(-3deg); }} 50%{{ transform: rotate(3deg); }} }}
        @media (max-width: 900px){{ .stApp::after{{ display:none; }} }}
        </style>
        """
    except Exception:
        return ""


def load_css():
    st.markdown(_CSS, unsafe_allow_html=True)
    if MASCOT.exists():
        st.markdown(_build_mascot(MASCOT.stat().st_mtime), unsafe_allow_html=True)
    st.markdown(
        '<div class="float f1">🍓</div><div class="float f2">✨</div>'
        '<div class="float f3">🌸</div><div class="float f4">⭐</div>',
        unsafe_allow_html=True,
    )