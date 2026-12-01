#!/usr/bin/env python3
"""
Render the profile README cards as standalone SVGs into cards/.

Design language: "Obsidian & Titanium".
  - graphite panels with a brushed-metal grain and a machined bezel
  - platinum type, one champagne-gold accent
  - Cormorant Garamond (display), Inter (text), IBM Plex Mono (labels), all SIL OFL

Every card is a plain SVG shown through <img>, so it only uses what GitHub allows there:
inline CSS, SMIL, SVG filters and fonts embedded as data URIs. No JS, no network requests.
Live numbers come from data/contributions.json (scripts/fetch_contributions.py).
"""
import base64
import datetime
import json
import math
import os
from html import escape

from fontTools.ttLib import TTFont
from PIL import ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
DATA = os.path.join(ROOT, "data", "contributions.json")
FONTS = os.path.join(ROOT, "fonts")
OUT = os.path.join(ROOT, "cards")

# ---- tokens ----------------------------------------------------------------
W = 880
GAP = 12
COL = W / 3
INK = "#08090b"
PANEL_TOP = "#181a1f"
PANEL_BOT = "#0d0e11"
HAIR = "#2a2d33"
TXT = "#e9ebef"
SOFT = "#a7adb7"
MUTED = "#767c87"
DIM = "#4d525b"
GOLD = "#d8bd84"
GOLD_DEEP = "#9c7a3c"

SERIF = "'Cormorant Garamond', 'Times New Roman', Georgia, serif"
SANS = "Inter, system-ui, -apple-system, 'Segoe UI', sans-serif"
MONO = "'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace"

FONT_FILES = {
    "serif-500": ("Cormorant Garamond", "normal", 500),
    "serif-600": ("Cormorant Garamond", "normal", 600),
    "serif-500i": ("Cormorant Garamond", "italic", 500),
    "sans-400": ("Inter", "normal", 400),
    "sans-500": ("Inter", "normal", 500),
    "sans-600": ("Inter", "normal", 600),
    "mono-400": ("IBM Plex Mono", "normal", 400),
    "mono-500": ("IBM Plex Mono", "normal", 500),
}

# ---- text measuring (for wrapping and chip widths) --------------------------
_cache = {}


def _pil(key, size):
    k = (key, size)
    if k not in _cache:
        tmp = f"/tmp/{key}.ttf"
        if not os.path.exists(tmp):
            f = TTFont(os.path.join(FONTS, key + ".woff2"))
            f.flavor = None
            f.save(tmp)
        _cache[k] = ImageFont.truetype(tmp, size * 4)  # 4x for sub-pixel accuracy
    return _cache[k]


def tw(text, key, size, ls=0.0):
    return _pil(key, size).getlength(text) / 4 + ls * len(text)


def wrap(text, key, size, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if tw(trial, key, size) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


# ---- shared svg machinery ---------------------------------------------------
BASE_CSS = """
text{font-variant-numeric:lining-nums;font-feature-settings:"lnum" 1}
@keyframes rise{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes fade{from{opacity:0}to{opacity:1}}
@keyframes cell{from{opacity:0;transform:scale(.4)}to{opacity:1;transform:none}}
@keyframes breathe{0%,100%{opacity:.55}50%{opacity:1}}
.rise{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}
.fade{animation:fade 1.1s ease-out both}
.cell{transform-box:fill-box;transform-origin:center;animation:cell .5s cubic-bezier(.2,.8,.2,1) both}
.breathe{animation:breathe 3.6s ease-in-out infinite}
@media (prefers-reduced-motion: reduce){.rise,.fade,.cell,.breathe{animation:none!important;opacity:1!important;transform:none!important}.sheen{display:none}}
"""


def font_face(keys):
    out = []
    for k in keys:
        fam, style, weight = FONT_FILES[k]
        b64 = base64.b64encode(open(os.path.join(FONTS, k + ".woff2"), "rb").read()).decode()
        out.append(
            f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
        )
    return "".join(out)


DEFS = f"""
<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PANEL_TOP}"/><stop offset="1" stop-color="{PANEL_BOT}"/></linearGradient>
<linearGradient id="bezel" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#8d939d"/><stop offset=".18" stop-color="#3b3f46"/><stop offset=".5" stop-color="#1b1d22"/>
  <stop offset=".82" stop-color="#3a3e45"/><stop offset="1" stop-color="#6d737d"/></linearGradient>
<linearGradient id="plat" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffffff"/><stop offset=".38" stop-color="#c3c8d0"/><stop offset=".52" stop-color="#8f96a1"/>
  <stop offset=".7" stop-color="#d9dde3"/><stop offset="1" stop-color="#9aa1ac"/></linearGradient>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fbefcf"/><stop offset=".4" stop-color="{GOLD}"/><stop offset=".55" stop-color="#a58444"/>
  <stop offset="1" stop-color="#e4cb94"/></linearGradient>
<linearGradient id="spec" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="hair" x1="0" y1="0" x2="1" y2="0">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<radialGradient id="glow" cx=".18" cy="0" r=".9"><stop offset="0" stop-color="#fff" stop-opacity=".085"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
<radialGradient id="goldglow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{GOLD}" stop-opacity=".16"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
<filter id="brush" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.004 0.9" numOctaves="2" seed="7"/>
  <feColorMatrix type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  .55 0 0 0 -.2"/>
</filter>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="3.2"/></filter>
"""


def panel(w, h, r=18, grain=True, uid="p"):
    g = (
        f'<g clip-path="url(#{uid}c)" opacity=".3"><rect width="{w}" height="{h}" filter="url(#brush)"/></g>'
        if grain
        else ""
    )
    return (
        f'<clipPath id="{uid}c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath>'
        f'<rect width="{w}" height="{h}" rx="{r}" fill="url(#panel)"/>'
        f'<rect width="{w}" height="{h}" rx="{r}" fill="url(#glow)"/>{g}'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{r - .5}" fill="none" stroke="url(#bezel)"/>'
        f'<rect x="{r}" y="1" width="{w - 2 * r}" height="1" fill="url(#hair)" opacity="1.6"/>'
    )


def svg(w, h, body, fonts, label, left=0, right=0, bottom=GAP, extra_defs="", extra_css=""):
    if left:
        body = f'<g transform="translate({left:.3f} 0)">{body}</g>'
    tw_, th_ = w + left + right, h + bottom
    css = font_face(fonts) + BASE_CSS + extra_css
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{tw_:.3f}" height="{th_}" viewBox="0 0 {tw_:.3f} {th_}" '
        f'role="img" aria-label="{escape(label)}"><title>{escape(label)}</title>'
        f"<style>{css}</style><defs>{DEFS}{extra_defs}</defs>{body}</svg>"
    )


def label(x, y, text, color=MUTED, size=10.5, ls=2.2, anchor="start", key="mono"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-family="{MONO}" font-size="{size}" '
        f'letter-spacing="{ls}" text-anchor="{anchor}">{escape(text.upper())}</text>'
    )


def save(name, content):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  {name:<28}{len(content) / 1024:6.1f} KB")


# ---- data -------------------------------------------------------------------
D = json.load(open(DATA))
DAYS = D["days"]
fmt_date = lambda iso: datetime.date.fromisoformat(iso).strftime("%-d %b %Y")

# ============================================================================
# 1. HERO
# ============================================================================
def hero():
    w, h = W, 400
    cx, cy = 722, 196

    # engraved guilloche face: a rosette of rotated ellipses
    rosette = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="94" ry="34" transform="rotate({a} {cx} {cy})"/>' for a in range(0, 180, 6)
    )
    # bezel ticks
    ticks = []
    for i in range(120):
        a = i * 3
        major = i % 10 == 0
        r1, r2 = (113, 124) if major else (118, 124)
        x1, y1 = cx + r1 * math.sin(math.radians(a)), cy - r1 * math.cos(math.radians(a))
        x2, y2 = cx + r2 * math.sin(math.radians(a)), cy - r2 * math.cos(math.radians(a))
        ticks.append(
            f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{GOLD if major else "#6a707b"}" stroke-width="{1.4 if major else .8}" '
            f'opacity="{.95 if major else .7}"/>'
        )

    body = panel(w, h, 22, uid="h")
    body += f'<circle cx="{cx}" cy="{cy}" r="190" fill="url(#goldglow)"/>'

    # --- left column
    body += f'<g class="rise" style="animation-delay:.05s">'
    body += f'<rect x="48" y="58" width="22" height="1" fill="{GOLD}"/>'
    body += label(80, 62, "Full-stack developer", GOLD, 11, 3.2)
    body += "</g>"

    name_style = f'font-family="{SERIF}" font-weight="600" font-size="86" letter-spacing="-.5"'
    body += '<g class="rise" style="animation-delay:.15s">'
    body += f'<text x="44" y="158" fill="url(#plat)" {name_style}>Sairaja Krishna</text>'
    body += f'<text x="44" y="236" fill="url(#plat)" {name_style}>Meka</text>'
    # moving specular sweep, clipped to the glyphs by using the same text as the fill target
    body += (
        f'<text x="44" y="158" fill="url(#sweep)" {name_style}>Sairaja Krishna</text>'
        f'<text x="44" y="236" fill="url(#sweep)" {name_style}>Meka</text>'
    )
    body += "</g>"

    body += (
        f'<g class="rise" style="animation-delay:.3s"><text x="48" y="284" fill="{SOFT}" font-family="{SERIF}" '
        f'font-style="italic" font-weight="500" font-size="25">Dependable web apps, from database to interface.</text></g>'
    )

    # --- info strip
    body += f'<rect x="48" y="318" width="784" height="1" fill="url(#hair)"/>'
    cols = [
        (48, "Based in", "Kakinada, India"),
        (272, "Studying", "B.Tech CSE · KL University ’28"),
        (560, "Working with", "React · Spring Boot · MySQL"),
    ]
    for i, (x, k, v) in enumerate(cols):
        body += f'<g class="rise" style="animation-delay:{.45 + i * .1:.2f}s">'
        body += label(x, 346, k, MUTED, 9.5, 2.4)
        body += f'<text x="{x}" y="368" fill="{TXT}" font-family="{SANS}" font-size="14" font-weight="500">{escape(v)}</text></g>'

    # --- emblem
    body += f'<g class="fade" style="animation-delay:.2s"><g transform="translate({cx} {cy}) scale(.93) translate({-cx} {-cy})">'
    body += f'<circle cx="{cx}" cy="{cy}" r="148" fill="none" stroke="url(#bezel)" stroke-width="1"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="136" fill="url(#panel)" stroke="url(#ringmetal)" stroke-width="9"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="130" fill="none" stroke="#000" stroke-opacity=".55" stroke-width="2"/>'
    body += "".join(ticks)
    body += f'<circle cx="{cx}" cy="{cy}" r="108" fill="url(#face)" stroke="#000" stroke-opacity=".6"/>'
    body += f'<g fill="none" stroke="#fff" stroke-opacity=".07" stroke-width=".7">{rosette}</g>'
    body += f'<circle cx="{cx}" cy="{cy}" r="72" fill="none" stroke="{GOLD}" stroke-opacity=".55" stroke-width=".8"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="68" fill="#0c0d10" fill-opacity=".72" stroke="#fff" stroke-opacity=".08"/>'
    body += (
        f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" fill="url(#plat)" font-family="{SERIF}" '
        f'font-weight="600" font-size="62" letter-spacing="1">SK</text>'
    )
    body += label(cx, cy + 44, "Full-stack", GOLD, 8.5, 3, "middle")
    # gem at 12 o'clock
    body += f'<circle cx="{cx}" cy="{cy - 136}" r="5.2" fill="url(#gold)" stroke="#000" stroke-opacity=".5"/>'
    body += f'<circle cx="{cx}" cy="{cy - 136}" r="2" fill="#fff" fill-opacity=".8"/>'
    # slow orbiting highlight on the bezel
    body += (
        f'<g><circle cx="{cx}" cy="{cy}" r="136" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width="2" '
        f'stroke-linecap="round" stroke-dasharray="46 810" class="sheen">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="14s" repeatCount="indefinite"/></circle></g>'
    )
    body += "</g></g>"

    extra = f"""
<linearGradient id="sweep" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="170" y2="60">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".95"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
  <animateTransform attributeName="gradientTransform" type="translate" values="-260 0; 640 0; 640 0" keyTimes="0;.45;1" dur="7s" repeatCount="indefinite"/>
</linearGradient>
<linearGradient id="ringmetal" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#f1f3f6"/><stop offset=".22" stop-color="#7c828c"/><stop offset=".45" stop-color="#2a2d33"/>
  <stop offset=".62" stop-color="#9aa0aa"/><stop offset=".8" stop-color="#3b3f46"/><stop offset="1" stop-color="#d5d9df"/></linearGradient>
<radialGradient id="face" cx=".38" cy=".3" r=".9"><stop offset="0" stop-color="#23262c"/><stop offset="1" stop-color="#0a0b0d"/></radialGradient>
"""
    save(
        "hero.svg",
        svg(w, h, body, ["serif-600", "serif-500i", "sans-500", "mono-400"],
            "Sairaja Krishna Meka, full-stack developer", extra_defs=extra),
    )


# ============================================================================
# 2. SECTION HEADERS
# ============================================================================
def section(fname, numeral, title, note):
    w, h = W, 46
    body = panel(w, h, 14, grain=False, uid="s")
    body += (
        f'<text x="26" y="30" fill="url(#gold)" font-family="{SERIF}" font-style="italic" font-weight="500" font-size="23">{numeral}</text>'
    )
    body += f'<rect x="66" y="14" width="1" height="18" fill="{HAIR}"/>'
    body += label(86, 27, title, TXT, 11.5, 3.4)
    body += label(w - 26, 27, note, DIM, 9.5, 2.2, "end")
    body += f'<rect x="{86 + tw(title.upper(), "mono-400", 11.5, 3.4) + 22:.1f}" y="23" width="{w - 26 - tw(note.upper(), "mono-400", 9.5, 2.2) - 22 - (86 + tw(title.upper(), "mono-400", 11.5, 3.4) + 22):.1f}" height="1" fill="url(#hair)"/>'
    save(fname, svg(w, h, body, ["serif-500i", "mono-400"], f"{numeral}. {title}"))


# ============================================================================
# 3. CONTRIBUTION CHRONOGRAPH  (the centrepiece)
#    One machined bar per day around a watch bezel, a year read clockwise from 12 o'clock.
# ============================================================================
def heatmap():
    w, h = W, 476
    cx, cy = 254, 238
    R0 = 100         # where the day bars start
    RMAX = 84        # longest bar
    nz = sorted(d["count"] for d in DAYS if d["count"] > 0)
    q = lambda p: nz[min(len(nz) - 1, int(len(nz) * p))] if nz else 1
    t1, t2, t3 = q(.4), q(.7), q(.92)
    top_count = max(d["count"] for d in DAYS) or 1

    def level(c):
        if c == 0:
            return 0
        return 1 if c <= t1 else 2 if c <= t2 else 3 if c <= t3 else 4

    base = {0: "#2b2e34", 1: "#5d636d", 2: "#9ca3ae", 3: "#eceff3", 4: "#efd596"}
    n = len(DAYS)
    start = datetime.date.fromisoformat(DAYS[0]["date"])
    polar = lambda r, a: (cx + r * math.sin(math.radians(a)), cy - r * math.cos(math.radians(a)))

    body = panel(w, h, 22, uid="m")
    body += f'<circle cx="{cx}" cy="{cy}" r="250" fill="url(#goldglow)"/>'

    # --- dial furniture
    body += f'<circle cx="{cx}" cy="{cy}" r="212" fill="none" stroke="url(#bezel)" stroke-width="1.2"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="206" fill="url(#face)" stroke="#000" stroke-opacity=".6"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="94" fill="none" stroke="url(#ringmetal)" stroke-width="6"/>'
    body += f'<circle cx="{cx}" cy="{cy}" r="90" fill="#0b0c0f" stroke="#000" stroke-opacity=".6"/>'
    rosette = "".join(
        f'<ellipse cx="{cx}" cy="{cy}" rx="70" ry="25" transform="rotate({a} {cx} {cy})"/>' for a in range(0, 180, 9)
    )
    body += f'<g fill="none" stroke="#fff" stroke-opacity=".06" stroke-width=".6">{rosette}</g>'
    # concentric scale rings behind the bars
    for rr in (R0 + 26, R0 + 52, R0 + RMAX):
        body += f'<circle cx="{cx}" cy="{cy}" r="{rr}" fill="none" stroke="#fff" stroke-opacity=".05" stroke-dasharray="1 4"/>'

    # --- month ticks + labels on the outer track
    seen = set()
    for i, d in enumerate(DAYS):
        dt = datetime.date.fromisoformat(d["date"])
        if dt.day == 1:
            a = i / n * 360
            x1, y1 = polar(R0 + RMAX + 10, a)
            x2, y2 = polar(R0 + RMAX + 20, a)
            body += f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{GOLD}" stroke-width="1.3" opacity=".9"/>'
            if True:
                # label sits mid-month, so use the middle of this month's arc
                days_in = (datetime.date(dt.year + (dt.month == 12), dt.month % 12 + 1, 1) - dt).days
                am = (i + days_in / 2) / n * 360
                lx, ly = polar(R0 + RMAX + 40, am)
                body += (
                    f'<text x="{lx:.1f}" y="{ly + 3.2:.1f}" text-anchor="middle" fill="{MUTED}" font-family="{MONO}" '
                    f'font-size="9.5" letter-spacing="1.4">{dt.strftime("%b").upper()}</text>'
                )
    # minute-track: a faint hairline for each day, so empty days still read as part of the instrument
    for i, d in enumerate(DAYS):
        a = i / n * 360
        x1, y1 = polar(R0 - 2, a)
        x2, y2 = polar(R0 + 4, a)
        body += f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="#3a3e46" stroke-width=".7"/>'

    # --- the day bars
    glow, bars, cores = "", "", ""
    for i, d in enumerate(DAYS):
        c = d["count"]
        if c == 0:
            continue
        a = i / n * 360
        lv = level(c)
        ln = 14 + math.sqrt(c / top_count) * (RMAX - 14)
        x1, y1 = polar(R0 + 6, a)
        x2, y2 = polar(R0 + 6 + ln - 4, a)
        delay = i / n * 3.6
        bars += (
            f'<line class="bar" style="animation-delay:{delay:.2f}s" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
            f'stroke="{base[lv]}" stroke-width="{2.1 if lv < 4 else 2.4}" stroke-linecap="round"/>'
        )
        if lv >= 2:
            cores += (
                f'<line class="bar" style="animation-delay:{delay:.2f}s" x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" '
                f'stroke="#fff" stroke-opacity=".6" stroke-width=".6" stroke-linecap="round"/>'
            )
        if lv == 4:
            glow += (
                f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{GOLD}" stroke-opacity=".5" '
                f'stroke-width="5" stroke-linecap="round" filter="url(#soft)"/>'
            )
        if lv >= 3:  # a small jewel at the tip
            tx, ty = polar(R0 + ln + 1, a)
            cores += f'<circle cx="{tx:.2f}" cy="{ty:.2f}" r="{1.5 if lv == 3 else 2}" fill="{"#fff" if lv == 3 else "url(#gold)"}"/>'
    body += glow + bars + cores

    # --- centre readout
    body += '<g class="rise">'
    body += label(cx, cy - 36, "Last 12 months", GOLD, 8.5, 2.6, "middle")
    body += (
        f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" fill="url(#plat)" font-family="{SERIF}" font-weight="600" '
        f'font-size="56" letter-spacing="-.5">{D["total"]:,}</text>'
    )
    body += f'<text x="{cx}" y="{cy + 40}" text-anchor="middle" fill="{MUTED}" font-family="{SERIF}" font-style="italic" font-weight="500" font-size="18">contributions</text>'
    body += "</g>"

    # --- sweeping second hand
    hx, hy = polar(R0 + RMAX + 4, 0)
    body += (
        f'<g class="sheen"><line x1="{cx}" y1="{cy - 94}" x2="{cx}" y2="{cy - R0 - RMAX - 2}" stroke="{GOLD}" stroke-width="1" opacity=".45">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="24s" repeatCount="indefinite"/></line></g>'
    )
    # 12 o'clock marker
    body += f'<polygon points="{cx - 6},{cy - 232} {cx + 6},{cy - 232} {cx},{cy - 220}" fill="url(#gold)" stroke="#000" stroke-opacity=".5"/>'

    # --- right column: monthly totals as engraved bars
    x0 = 556
    colw = w - x0 - 40
    body += '<g class="rise" style="animation-delay:.1s">'
    body += f'<rect x="{x0}" y="46" width="22" height="1" fill="{GOLD}"/>'
    body += label(x0 + 32, 50, "Contribution chronograph", GOLD, 11, 3)
    body += f'<text x="{x0}" y="88" fill="{TXT}" font-family="{SERIF}" font-style="italic" font-weight="500" font-size="23">One bar for every day, read clockwise.</text>'
    body += "</g>"
    months = list(D["months"].items())
    mmax = max(v for _, v in months) or 1
    rowh, ry0 = 22, 130
    barx = x0 + 66
    barw = colw - 66 - 38
    for k, (ym, v) in enumerate(months):
        y = ry0 + k * rowh
        dt = datetime.date.fromisoformat(ym + "-01")
        lab = dt.strftime("%b ’%y").upper()
        frac = math.sqrt(v / mmax) if v else 0
        fill = "url(#gold)" if v == mmax else "url(#plat)"
        body += f'<g class="rise" style="animation-delay:{.15 + k * .04:.2f}s">'
        body += label(x0, y + 10, lab, DIM, 9, 1.4)
        body += f'<rect x="{barx}" y="{y + 2}" width="{barw}" height="10" rx="5" fill="#0d0e11" stroke="#23262b"/>'
        if v:
            body += (
                f'<rect x="{barx + 1}" y="{y + 3}" width="{max(8, frac * (barw - 2)):.1f}" height="8" rx="4" fill="{fill}"/>'
                f'<rect x="{barx + 4}" y="{y + 4}" width="{max(2, frac * (barw - 2) - 6):.1f}" height="1.4" rx=".7" fill="#fff" opacity=".55"/>'
            )
        body += f'<text x="{x0 + colw}" y="{y + 11}" text-anchor="end" fill="{TXT if v == mmax else SOFT}" font-family="{MONO}" font-size="10">{v}</text>'
        body += "</g>"
    lx = x0 + colw - 5 * 14 + 4
    body += label(lx - 10, h - 30, "Less", DIM, 9, 1.4, "end")
    for k, lvl in enumerate((1, 2, 3, 4)):
        body += f'<line x1="{lx + k * 14 + 4}" y1="{h - 40}" x2="{lx + k * 14 + 4}" y2="{h - 28}" stroke="{base[lvl]}" stroke-width="3" stroke-linecap="round"/>'
    body += label(lx + 4 * 14 + 8, h - 30, "More", DIM, 9, 1.4)
    body += label(x0, h - 30, f"Synced {fmt_date(D['generated'][:10])}", DIM, 9, 1.6)

    extra = """
<linearGradient id="ringmetal" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#f1f3f6"/><stop offset=".22" stop-color="#7c828c"/><stop offset=".45" stop-color="#2a2d33"/>
  <stop offset=".62" stop-color="#9aa0aa"/><stop offset=".8" stop-color="#3b3f46"/><stop offset="1" stop-color="#d5d9df"/></linearGradient>
<radialGradient id="face" cx=".4" cy=".3" r=".9"><stop offset="0" stop-color="#1d2025"/><stop offset="1" stop-color="#090a0c"/></radialGradient>
"""
    css = "@keyframes grow{from{opacity:0}to{opacity:1}}.bar{animation:grow .35s ease-out both}"
    save("heatmap.svg", svg(w, h, body, ["serif-600", "serif-500i", "mono-400"],
                           f"Contribution chronograph: {D['total']} contributions in the last year",
                           extra_defs=extra, extra_css=css))


# ============================================================================
# 4. LIVE STAT TILES
# ============================================================================
def tiles():
    inner = (W - 2 * GAP) / 3
    h = 138
    best = D["busiest"]
    items = [
        ("Active days", f"{D['active_days']}", "Days with a commit", "plat"),
        ("Best day", f"{best['count']}", fmt_date(best["date"]), "gold"),
        ("Longest streak", f"{D['longest_streak']}", "Consecutive days", "plat"),
    ]
    sides = [(0, GAP * 2 / 3), (GAP / 3, GAP / 3), (GAP * 2 / 3, 0)]
    for i, ((lab, num, sub, tone), (l, r)) in enumerate(zip(items, sides)):
        body = panel(inner, h, 18, uid="t")
        body += f'<g class="rise" style="animation-delay:{i * .12:.2f}s">'
        body += label(26, 38, lab, MUTED, 10.5, 2.6)
        body += f'<rect x="26" y="50" width="16" height="1" fill="{GOLD}" opacity=".7"/>'
        body += (
            f'<text x="24" y="102" fill="url(#{"gold" if tone == "gold" else "plat"})" font-family="{SERIF}" '
            f'font-weight="600" font-size="58" letter-spacing="-.5">{escape(num)}</text>'
        )
        body += f'<text x="{inner - 26}" y="102" text-anchor="end" fill="{MUTED}" font-family="{SANS}" font-size="11.5">{escape(sub)}</text>'
        body += "</g>"
        save(f"tile-{i + 1}.svg", svg(inner, h, body, ["serif-600", "sans-400", "mono-400"], f"{lab}: {num}", left=l, right=r))


# ============================================================================
# 5. MILESTONES
# ============================================================================
def milestones():
    w, h = W, 164
    items = [
        ("250+", "Problems solved", "CodeChef · data structures and algorithms"),
        ("AWS", "Cloud Practitioner", "Amazon Web Services · certified"),
        ("B2", "Linguaskill", "Cambridge English"),
    ]
    body = panel(w, h, 22, uid="ms")
    cw = w / 3
    for i, (big, t, sub) in enumerate(items):
        x = i * cw + 40
        body += f'<g class="rise" style="animation-delay:{i * .12:.2f}s">'
        body += f'<text x="{x}" y="96" fill="url(#plat)" font-family="{SERIF}" font-weight="600" font-size="54" letter-spacing="-.3">{big}</text>'
        body += f'<text x="{x}" y="122" fill="{TXT}" font-family="{SANS}" font-weight="500" font-size="14">{escape(t)}</text>'
        body += f'<text x="{x}" y="142" fill="{MUTED}" font-family="{SANS}" font-size="11.5">{escape(sub)}</text>'
        body += f'<rect x="{x + 2}" y="38" width="16" height="1" fill="{GOLD}"/>'
        body += "</g>"
        if i:
            body += f'<rect x="{i * cw}" y="30" width="1" height="{h - 60}" fill="{HAIR}"/>'
    save("milestones.svg", svg(w, h, body, ["serif-600", "sans-400", "sans-500", "mono-400"],
                               "250+ CodeChef problems solved, AWS Cloud Practitioner, Linguaskill B2"))


# ============================================================================
# 6. STACK  (spec-sheet layout)
# ============================================================================
def stack():
    groups = [
        ("Languages", ["Java", "JavaScript", "Python", "C"]),
        ("Frontend", ["React", "HTML", "CSS"]),
        ("Backend", ["Spring Boot", "REST APIs", "MVC"]),
        ("Data", ["MySQL", "PostgreSQL", "MongoDB"]),
        ("Cloud & workflow", ["AWS EC2", "S3", "VPC", "Git", "CI/CD"]),
    ]
    w = W
    pad = 34
    colw = (w - 2 * pad - 24) / 2
    rowh = 84
    h = 2 * pad - 6 + rowh * 3 - 18
    body = panel(w, h, 22, uid="st")
    # grid positions: two columns for the first four groups, last spans the full width
    pos = [(0, 0), (1, 0), (0, 1), (1, 1), (0, 2)]
    for gi, ((lab, items), (c, r)) in enumerate(zip(groups, pos)):
        x0 = pad + c * (colw + 24)
        y = pad - 6 + r * rowh
        body += f'<g class="rise" style="animation-delay:{gi * .09:.2f}s">'
        body += f'<rect x="{x0}" y="{y + 7}" width="12" height="1" fill="{GOLD}"/>'
        body += label(x0 + 20, y + 11, lab, GOLD, 10, 2.8)
        x = x0
        for it in items:
            cw = tw(it, "sans-500", 13) + 30
            body += (
                f'<rect x="{x}" y="{y + 26}" width="{cw:.1f}" height="30" rx="15" fill="url(#chip)" stroke="url(#bezel)"/>'
                f'<rect x="{x + 13}" y="{y + 27}" width="{cw - 26:.1f}" height="1" fill="url(#hair)"/>'
                f'<text x="{x + cw / 2:.1f}" y="{y + 46}" text-anchor="middle" fill="{TXT}" font-family="{SANS}" font-weight="500" font-size="13">{escape(it)}</text>'
            )
            x += cw + 9
        body += "</g>"
    # hairline rules between rows and columns
    for r in (1, 2):
        body += f'<rect x="{pad}" y="{pad - 6 + r * rowh - 14}" width="{w - 2 * pad}" height="1" fill="{HAIR}" opacity=".7"/>'
    body += f'<rect x="{w / 2 - 12 + 12}" y="{pad - 6}" width="1" height="{rowh * 2 - 28}" fill="{HAIR}" opacity=".7"/>'
    extra = '<linearGradient id="chip" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#262930"/><stop offset="1" stop-color="#14161a"/></linearGradient>'
    save("stack.svg", svg(w, h, body, ["sans-500", "mono-400"], "Tech stack", extra_defs=extra))


# ============================================================================
# 7. PROJECTS
# ============================================================================
PROJECTS = [
    ("01", "Urban-Tech Dashboard", "Smart-city monitoring",
     "Web dashboards for monitoring and interacting with utilities and city services, tuned for fast rendering and lean resource loading.",
     ["HTML", "CSS", "JavaScript", "Spring Boot", "MySQL"], "40% faster page loads"),
    ("02", "Citizen–Politician Platform", "Civic issue tracking",
     "Full-stack platform where citizens raise civic issues and follow how their representatives respond.",
     ["React", "Spring Boot", "MySQL", "Git", "CI/CD"], "Automated cloud build and deploy"),
    ("03", "IR Rover Bot Navigator", "Autonomous robotics",
     "Arduino rover that detects obstacles with infrared sensors and steers around them on its own.",
     ["Arduino Uno", "IR sensors", "Embedded C"], "Sensor-driven navigation"),
]


def projects():
    inner = (W - 2 * GAP) / 3
    h = 384
    sides = [(0, GAP * 2 / 3), (GAP / 3, GAP / 3), (GAP * 2 / 3, 0)]
    for i, ((num, title, sub, desc, tags, out), (l, r)) in enumerate(zip(PROJECTS, sides)):
        body = panel(inner, h, 20, uid="pj")
        body += f'<g class="rise" style="animation-delay:{i * .14:.2f}s">'
        body += f'<text x="26" y="52" fill="url(#gold)" font-family="{SERIF}" font-style="italic" font-weight="500" font-size="22">{num}</text>'
        body += f'<rect x="58" y="45" width="{inner - 84:.1f}" height="1" fill="url(#hair)"/>'
        tl = wrap(title, "serif-600", 27, inner - 52)
        y = 94
        for ln in tl:
            body += f'<text x="26" y="{y}" fill="url(#plat)" font-family="{SERIF}" font-weight="600" font-size="27" letter-spacing="-.2">{escape(ln)}</text>'
            y += 28
        body += label(26, y + 6, sub, GOLD, 9.5, 2.4)
        y += 34
        for ln in wrap(desc, "sans-400", 12.5, inner - 52):
            body += f'<text x="26" y="{y}" fill="{SOFT}" font-family="{SANS}" font-size="12.5">{escape(ln)}</text>'
            y += 19
        # tags
        tx, ty = 26, h - 108
        for t in tags:
            cw = tw(t, "mono-400", 10) + 18
            if tx + cw > inner - 26:
                tx, ty = 26, ty + 26
            body += (
                f'<rect x="{tx}" y="{ty}" width="{cw:.1f}" height="21" rx="10.5" fill="#15171b" stroke="{HAIR}"/>'
                f'<text x="{tx + cw / 2:.1f}" y="{ty + 14}" text-anchor="middle" fill="{SOFT}" font-family="{MONO}" font-size="10">{escape(t)}</text>'
            )
            tx += cw + 6
        body += f'<rect x="26" y="{h - 46}" width="{inner - 52:.1f}" height="1" fill="{HAIR}"/>'
        body += f'<text x="26" y="{h - 20}" fill="{GOLD}" font-family="{MONO}" font-size="10.5" letter-spacing=".6">↗  {escape(out)}</text>'
        body += "</g>"
        save(f"project-{i + 1}.svg", svg(inner, h, body, ["serif-600", "serif-500i", "sans-400", "mono-400"],
                                         f"{title}: {sub}", left=l, right=r))


# ============================================================================
# 8. LINK BUTTONS + FOOTER
# ============================================================================
def buttons():
    half = (W - GAP) / 2
    h = 74
    for name, big, small, l, r in (
        ("link-linkedin.svg", "LinkedIn", "linkedin.com/in/sairajakrishna", 0, GAP / 2),
        ("link-repos.svg", "Repositories", "github.com/SAIRAJA-2K7", GAP / 2, 0),
    ):
        body = panel(half, h, 20, uid="b")
        body += f'<text x="30" y="36" fill="url(#plat)" font-family="{SERIF}" font-weight="600" font-size="27">{big}</text>'
        body += f'<text x="30" y="56" fill="{MUTED}" font-family="{MONO}" font-size="10.5" letter-spacing=".6">{escape(small)}</text>'
        body += f'<circle cx="{half - 44}" cy="{h / 2}" r="19" fill="url(#chip2)" stroke="url(#bezel)"/>'
        body += f'<text x="{half - 44}" y="{h / 2 + 6}" text-anchor="middle" fill="{GOLD}" font-family="{SANS}" font-size="17">↗</text>'
        extra = '<linearGradient id="chip2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a2d34"/><stop offset="1" stop-color="#121418"/></linearGradient>'
        save(name, svg(half, h, body, ["serif-600", "sans-400", "mono-400"], f"{big}: {small}", left=l, right=r, extra_defs=extra))


def footer():
    w, h = W, 34
    body = label(w / 2, 20, f"Sairaja Krishna Meka  ·  {datetime.date.today().year}  ·  numbers refresh daily", DIM, 9.5, 2.6, "middle")
    body = f'<rect x="{w / 2 - 190}" y="0" width="380" height="1" fill="url(#hair)"/>' + body
    save("footer.svg", svg(w, h, body, ["mono-400"], "Footer", bottom=0))


if __name__ == "__main__":
    print("rendering cards:")
    hero()
    section("sec-1.svg", "I", "Activity", "Live from GitHub")
    heatmap()
    tiles()
    milestones()
    section("sec-2.svg", "II", "Craft", "Tools I build with")
    stack()
    section("sec-3.svg", "III", "Selected work", "Projects")
    projects()
    buttons()
    footer()
