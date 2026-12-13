#!/usr/bin/env python3
"""UnixDroid GitHub profile art: animated red-and-black SVGs for the profile README.

    python3 scripts/build.py

Theme: a Kali terminal / red-team field file. Black panels, one red accent,
a touch of green only for the live "active" dot and the shell prompt.
Every piece of text is turned into vector outlines (Anton + JetBrains Mono,
SIL OFL 1.1, in scripts/fonts), so the art looks identical on every device
and needs no web fonts. Animations are plain CSS inside each SVG and switch
off for people who ask their system for reduced motion.

Needs: pip install fonttools uharfbuzz
"""
import math
import random
import re
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts" / "fonts"
ICONS = ROOT / "scripts" / "icons"
OUT = ROOT / "assets"

# ------------------------------------------------------------------ look
BG = "#07070a"
PANEL = "#0d0d11"
PANEL2 = "#121217"
LINE = "#1e1e25"
LINE2 = "#2a2a33"
RED = "#ff2b3a"
REDDIM = "#6e0f17"
REDGLOW = "#ff2b3a"
WHITE = "#f3f3f1"
GREY = "#a1a1aa"
MUTE = "#5d5d66"
GREEN = "#36e27b"

# ------------------------------------------------------------------ content
STATS = [("34K+", "instagram"), ("11K+", "facebook"), ("v13", "ceh certified"), ("SOC", "day job")]

TERMINAL = [  # (kind, text)
    ("prompt", "~"),
    ("cmd", "whoami"),
    ("out", "Pushpendra Vishwakarma. Ethical hacker, SOC analyst and founder of UnixDroid."),
    ("out", "I teach cybersecurity in Hinglish to 34K+ learners and build security tools in Python."),
    ("prompt", "~"),
    ("cmd", "cat ~/.motto"),
    ("motto", "Code. Hack. Market. Repeat."),
    ("prompt", "~"),
    ("cmd", "ls ~/stack"),
    ("ls", ("offense/", "kali  nmap  metasploit  burp-suite  osint")),
    ("ls", ("defense/", "splunk  wireshark  siem  soc-triage")),
    ("ls", ("build/", "python  flask  bash  web-security")),
    ("ls", ("teach/", "reels  courses  ceh-notes  roadmaps")),
]

CARDS = [
    {"file": "card-ceh", "kicker": "repo / CEH-Notes-Unixdroid", "name": "CEH v13 Notes", "motif": "notes",
     "desc": ["Complete CEH v13 study guide with", "modules, examples and hands-on labs."],
     "foot": "study guide  ·  ceh v13"},
    {"file": "card-pytoolkit", "kicker": "repo / Python-Security-Toolkit", "name": "Py Toolkit", "motif": "radar",
     "desc": ["Readable Python tools: port scanner,", "banner grabber, recon and crypto."],
     "foot": "python  ·  mit license"},
    {"file": "card-soc", "kicker": "repo / SOC-Analyst-Toolkit", "name": "SOC Toolkit", "motif": "target",
     "desc": ["Splunk detections, Windows Event IDs,", "MITRE ATT&CK and IR playbooks."],
     "foot": "blue team  ·  detection"},
    {"file": "card-linux", "kicker": "repo / Linux-for-Hackers", "name": "Linux Kit", "motif": "terminal",
     "desc": ["Linux & Kali reference, cheat sheets", "and handy read-only bash scripts."],
     "foot": "linux  ·  bash  ·  mit"},
]

TOOLS = [  # (file, name, icon, what I use it for)
    ("tool-kali", "Kali Linux", "kalilinux", "my daily attack box"),
    ("tool-nmap", "Nmap", None, "recon and port scanning"),
    ("tool-burp", "Burp Suite", "burpsuite", "web app testing"),
    ("tool-metasploit", "Metasploit", "metasploit", "exploits in the lab"),
    ("tool-wireshark", "Wireshark", "wireshark", "packet analysis"),
    ("tool-splunk", "Splunk", "splunk", "SIEM and SOC triage"),
]

CLEARANCE = [  # (title, issuer, status, live)
    ("Certified Ethical Hacker v13", "EC-Council", "CERTIFIED", False),
    ("Cybersecurity Expert Masters Program", "Simplilearn", "COMPLETED", False),
    ("Technical Executive (SOC)", "Raj Software Technology", "ACTIVE", True),
    ("Bachelor of Computer Applications", "YCMOU", "2026", False),
]

STAGES = [("stage-1", "01", "WHOAMI", "recon"), ("stage-2", "02", "FEATURED WORK", "weaponize"),
          ("stage-3", "03", "THE ARSENAL", "exploit"), ("stage-4", "04", "CLEARANCE", "escalate"),
          ("stage-5", "05", "STILL HACKING", "persist")]

LINKS = [("link-instagram", "instagram", "@unixdroid.in"), ("link-youtube", "youtube", "youtube"),
         ("link-website", "globe", "unixdroid.com"), ("link-linkedin", "linkedin", "linkedin")]


# ------------------------------------------------------------------ fonts -> outlines
class Face:
    def __init__(self, key, file):
        self.key = key
        path = FONTS / file
        self.tt = TTFont(path)
        self.upem = self.tt["head"].unitsPerEm
        self.gs = self.tt.getGlyphSet()
        self.order = self.tt.getGlyphOrder()
        blob = hb.Blob.from_file_path(str(path))
        self.hbfont = hb.Font(hb.Face(blob))
        self.cap = self.tt["OS/2"].sCapHeight / self.upem
        self._paths = {}

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True, "liga": False, "calt": False})
        return [(i.codepoint, p.x_advance, p.x_offset, p.y_offset) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]

    def glyph_d(self, gid):
        if gid not in self._paths:
            pen = SVGPathPen(self.gs)
            self.gs[self.order[gid]].draw(pen)
            self._paths[gid] = pen.getCommands()
        return self._paths[gid]

    def width(self, text, size, track=0):
        g = self.shape(text)
        return sum(a for _, a, _, _ in g) * size / self.upem + track * max(len(g) - 1, 0)


class Svg:
    """Collects glyph defs so each glyph is stored once per file and reused with <use>."""

    def __init__(self, w, h, title):
        self.w, self.h, self.title = w, h, title
        self.defs = {}
        self.css = []
        self.body = []
        self.extra_defs = []

    def text(self, face, s, x, y, size, fill=WHITE, anchor="start", track=0, cls=None, opacity=None):
        glyphs = face.shape(s)
        sc = size / face.upem
        w = face.width(s, size, track)
        if anchor == "middle":
            x -= w / 2
        elif anchor == "end":
            x -= w
        uses = []
        cx = 0.0
        for gid, adv, xo, yo in glyphs:
            d = face.glyph_d(gid)
            if d:
                gkey = f"{face.key}{gid}"
                self.defs[gkey] = d
                uses.append(f'<use xlink:href="#{gkey}" x="{(cx + xo) / sc * 1 + x / sc:.1f}" y="{-(y / sc) - yo:.1f}"/>'
                            if False else
                            f'<use xlink:href="#{gkey}" transform="translate({x + (cx + xo) * sc:.2f} {y - yo * sc:.2f}) scale({sc:.5f} {-sc:.5f})"/>')
            cx += adv + track / sc
        attrs = f' fill="{fill}"'
        if cls:
            attrs += f' class="{cls}"'
        if opacity is not None:
            attrs += f' opacity="{opacity}"'
        self.body.append(f"<g{attrs}>{''.join(uses)}</g>")
        return w

    def add(self, s):
        self.body.append(s)

    def style(self, s):
        self.css.append(s)

    def render(self):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.defs.items())
        css = "".join(self.css)
        style = f"<style>@media (prefers-reduced-motion: no-preference){{{css}}}</style>" if css else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(self.title)}">'
                f"<title>{esc(self.title)}</title>{style}<defs>{defs}{''.join(self.extra_defs)}</defs>{''.join(self.body)}</svg>")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


ANTON = MONO = MONOB = None


def load_fonts():
    global ANTON, MONO, MONOB
    ANTON = Face("a", "Anton-Regular.ttf")
    MONO = Face("m", "JetBrainsMono-Regular.ttf")
    MONOB = Face("b", "JetBrainsMono-Bold.ttf")


def icon_path(name):
    raw = (ICONS / f"{name}.svg").read_text()
    return re.search(r'<path d="([^"]+)"', raw).group(1)


def icon(svg, name, x, y, size, fill=WHITE, cls=None):
    """Draw a 24x24 icon (official Simple Icons mark, or a plain glyph drawn here) at x,y."""
    s = size / 24
    c = f' class="{cls}"' if cls else ""
    t = f'transform="translate({x:.1f} {y:.1f}) scale({s:.4f})"'
    if name == "radar":  # Nmap has no official mark in Simple Icons: plain radar glyph instead
        svg.add(f'<g {t}{c} fill="none" stroke="{fill}" stroke-width="2"><circle cx="12" cy="12" r="10"/>'
                f'<circle cx="12" cy="12" r="5.5"/><path d="M12 2v20M2 12h20"/><circle cx="16" cy="8" r="1.6" fill="{fill}" stroke="none"/></g>')
    elif name == "globe":
        svg.add(f'<g {t}{c} fill="none" stroke="{fill}" stroke-width="2"><circle cx="12" cy="12" r="10"/>'
                f'<ellipse cx="12" cy="12" rx="4.2" ry="10"/><path d="M2.5 9h19M2.5 15h19"/></g>')
    elif name == "linkedin":  # LinkedIn's mark is no longer in Simple Icons: plain "in" tile
        svg.add(f'<g {t}{c}><rect x="1.5" y="1.5" width="21" height="21" rx="3.5" fill="none" stroke="{fill}" stroke-width="2"/>'
                f'<rect x="6" y="10" width="2.8" height="8" fill="{fill}"/><circle cx="7.4" cy="6.8" r="1.7" fill="{fill}"/>'
                f'<path d="M11.2 10h2.7v1.2c.6-.9 1.6-1.5 3-1.5 2.2 0 3.1 1.4 3.1 3.8V18h-2.8v-4c0-1.2-.4-1.9-1.4-1.9s-1.8.7-1.8 2V18h-2.8z" fill="{fill}"/></g>')
    else:
        svg.add(f'<path {t}{c} fill="{fill}" d="{icon_path(name)}"/>')


def panel(svg, x, y, w, h, rx=16, fill=PANEL, stroke=LINE):
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>')


def grid(svg, pid, x, y, w, h, step=24, color="#14141a", rx=16):
    svg.extra_defs.append(f'<pattern id="{pid}" width="{step}" height="{step}" patternUnits="userSpaceOnUse">'
                          f'<path d="M{step} 0H0V{step}" fill="none" stroke="{color}" stroke-width="1"/></pattern>')
    svg.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{pid})"/>')


# ------------------------------------------------------------------ hero
def hero():
    W, H = 1200, 520
    s = Svg(W, H, "UnixDroid: the field journal of an ethical hacker")
    s.extra_defs.append(f'<clipPath id="hc"><rect x="0" y="0" width="{W}" height="{H}" rx="18"/></clipPath>'
                        f'<linearGradient id="scan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
                        f'<stop offset=".5" stop-color="{RED}" stop-opacity=".06"/><stop offset="1" stop-color="{RED}" stop-opacity="0"/></linearGradient>'
                        f'<radialGradient id="glow" cx=".22" cy=".55" r=".55"><stop offset="0" stop-color="{RED}" stop-opacity=".16"/>'
                        f'<stop offset="1" stop-color="{RED}" stop-opacity="0"/></radialGradient>'
                        f'<linearGradient id="rainfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
                        f'<stop offset=".35" stop-color="#fff" stop-opacity="1"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
                        f'<mask id="rainmask"><rect x="0" y="0" width="{W}" height="{H}" fill="url(#rainfade)"/></mask>')
    s.add(f'<g clip-path="url(#hc)">')
    s.add(f'<rect width="{W}" height="{H}" fill="{BG}"/>')
    grid(s, "hg", 0, 0, W, H, 28, "#111116", 0)
    s.add(f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')

    # binary rain behind the title, faint red
    rnd = random.Random(7)
    s.add('<g mask="url(#rainmask)" opacity=".4">')
    for c in range(16):
        x = 40 + c * 38 + rnd.uniform(-6, 6)
        dur = rnd.uniform(7, 13)
        delay = -rnd.uniform(0, dur)
        s.style(f"@keyframes r{c}{{from{{transform:translateY(-260px)}}to{{transform:translateY(0)}}}}"
                f".r{c}{{animation:r{c} {dur:.2f}s linear {delay:.2f}s infinite}}")
        s.add(f'<g class="r{c}">')
        for k in range(20):
            ch = rnd.choice("01")
            op = rnd.choice([.18, .25, .35, .5])
            s.text(MONO, ch, x, -250 + k * 26 + 260, 16, fill=RED, opacity=op)
        s.add("</g>")
    s.add("</g>")

    # left: kicker + giant title
    L = 56
    s.text(MONOB, "//", L, 86, 16, fill=RED)
    s.text(MONO, "field journal of an ethical hacker", L + 30, 86, 16, fill=GREY)
    tw = 540
    size = (330 - 22) / (2 * ANTON.cap)
    for word in ("UNIX", "DROID"):
        size = min(size, tw / (ANTON.width(word, 1) or 1))
    y1 = 116 + ANTON.cap * size
    y2 = y1 + ANTON.cap * size + 22
    # glitch copies (offset slices) under the clean title
    s.extra_defs.append(f'<clipPath id="sl1"><rect x="0" y="{y1 - ANTON.cap * size * .62:.0f}" width="700" height="26"/></clipPath>'
                        f'<clipPath id="sl2"><rect x="0" y="{y2 - ANTON.cap * size * .35:.0f}" width="700" height="18"/></clipPath>'
                        f'<clipPath id="sl3"><rect x="0" y="{y2 - ANTON.cap * size * .85:.0f}" width="700" height="12"/></clipPath>')
    s.style("@keyframes gl1{0%,88%{opacity:0;transform:translateX(0)}88.5%{opacity:1;transform:translateX(-14px)}90%{opacity:1;transform:translateX(9px)}91%,100%{opacity:0}}"
            ".g1{animation:gl1 7s steps(1,end) 1.5s infinite}"
            "@keyframes gl2{0%,89%{opacity:0;transform:translateX(0)}89.5%{opacity:1;transform:translateX(16px)}91.5%{opacity:1;transform:translateX(-8px)}92.5%,100%{opacity:0}}"
            ".g2{animation:gl2 7s steps(1,end) 1.5s infinite}"
            "@keyframes gl3{0%,90%{opacity:0}90.5%{opacity:1;transform:translateX(-20px)}92%,100%{opacity:0}}"
            ".g3{animation:gl3 7s steps(1,end) 1.5s infinite}"
            "@keyframes shake{0%,88%,93%,100%{transform:translateX(0)}89%{transform:translateX(3px)}91%{transform:translateX(-3px)}}"
            ".tt{animation:shake 7s steps(1,end) 1.5s infinite}")
    s.add('<g class="tt">')
    s.text(ANTON, "UNIX", L, y1, size, fill=WHITE)
    s.text(ANTON, "DROID", L, y2, size, fill=RED)
    s.add("</g>")
    for cls, clip, col in (("g1", "sl1", RED), ("g2", "sl2", WHITE), ("g3", "sl3", WHITE)):
        s.add(f'<g clip-path="url(#{clip})" opacity="0" class="{cls}">')
        s.text(ANTON, "UNIX", L, y1, size, fill=col)
        s.text(ANTON, "DROID", L, y2, size, fill=RED if col == WHITE else WHITE)
        s.add("</g>")
    s.text(MONO, "pushpendra vishwakarma  ·  ethical hacker  ·  soc analyst", L, 482, 15, fill=MUTE)

    # divider with travelling packet
    s.add(f'<path d="M660 48V472" stroke="{LINE2}" stroke-width="1.5"/>')
    s.style("@keyframes pk{0%{transform:translateY(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translateY(400px);opacity:0}}"
            ".pk{animation:pk 3.2s linear infinite}")
    s.add(f'<rect x="658" y="48" width="5" height="22" rx="2" fill="{RED}" class="pk"/>')

    # right: kali terminal with a looping scan
    TX, TY, TW, TH = 696, 48, 452, 286
    panel(s, TX, TY, TW, TH, 12, PANEL, LINE2)
    s.add(f'<path d="M{TX} {TY + 36}H{TX + TW}" stroke="{LINE2}" stroke-width="1.5"/>')
    for i, col in enumerate((RED, MUTE, MUTE)):
        s.add(f'<circle cx="{TX + 20 + i * 18}" cy="{TY + 18}" r="5.5" fill="{col}"/>')
    icon(s, "kalilinux", TX + TW - 34, TY + 7, 22, fill=GREY)
    s.text(MONO, "unixdroid@kali: ~", TX + TW / 2, TY + 23, 13, fill=GREY, anchor="middle")
    lines = [
        ("p1", "┌──(", "unixdroid@kali", ")-[~]"),
        ("c", "└─$ ", "nmap -sV 10.10.14.7", ""),
        ("o", "PORT     STATE  SERVICE", "", ""),
        ("o2", "22/tcp   open   ssh", "", ""),
        ("o2", "80/tcp   open   http", "", ""),
        ("o2", "445/tcp  open   smb", "", ""),
        ("c", "└─$ ", "echo \"learn. hack. teach.\"", ""),
        ("o3", "learn. hack. teach.", "", ""),
    ]
    ly = TY + 70
    cycle = 12.0
    for i, (kind, a, b, c) in enumerate(lines):
        x = TX + 22
        fs = 15
        if kind == "p1":
            w = s.text(MONO, a, x, ly, fs, fill=GREEN, cls=f"tl{i}")
            w2 = s.text(MONOB, b, x + w, ly, fs, fill=RED, cls=f"tl{i}")
            s.text(MONO, c, x + w + w2, ly, fs, fill=GREEN, cls=f"tl{i}")
        elif kind == "c":
            w = s.text(MONO, a, x, ly, fs, fill=GREEN, cls=f"tl{i}")
            s.text(MONOB, b, x + w, ly, fs, fill=WHITE, cls=f"tl{i}")
        elif kind == "o":
            s.text(MONOB, a, x, ly, fs, fill=GREY, cls=f"tl{i}")
        elif kind == "o2":
            parts = a.split("open")
            w = s.text(MONO, parts[0], x, ly, fs, fill=WHITE, cls=f"tl{i}")
            w2 = s.text(MONOB, "open", x + w, ly, fs, fill=RED, cls=f"tl{i}")
            s.text(MONO, parts[1], x + w + w2, ly, fs, fill=WHITE, cls=f"tl{i}")
        else:
            s.text(MONOB, a, x, ly, fs, fill=RED, cls=f"tl{i}")
        t0 = 0.4 + i * 0.75
        p0 = t0 / cycle * 100
        s.style(f"@keyframes tl{i}{{0%,{p0:.1f}%{{opacity:0}}{p0 + .4:.1f}%,92%{{opacity:1}}96%,100%{{opacity:0}}}}"
                f".tl{i}{{animation:tl{i} {cycle}s steps(1,end) infinite}}")
        ly += 27
    # blinking cursor after the last line
    s.style("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:blink 1s steps(1,end) infinite}")
    s.add(f'<rect x="{TX + 22}" y="{ly - 14}" width="9" height="17" fill="{RED}" class="cur"/>')

    # stats under the terminal
    sx = TX
    colw = TW / 4
    for i, (num, label) in enumerate(STATS):
        cx = sx + i * colw
        if i:
            s.add(f'<path d="M{cx:.0f} 372V462" stroke="{LINE2}" stroke-width="1.5"/>')
        s.text(ANTON, num, cx + (14 if i else 0), 418, 44, fill=RED if i == 0 else WHITE)
        s.text(MONO, label, cx + (14 if i else 0), 450, 12, fill=GREY)
    s.text(MONO, "unixdroid.com", TX + TW, 482, 13, fill=MUTE, anchor="end")

    # scanline sweep
    s.style("@keyframes sw{0%{transform:translateY(-140px)}100%{transform:translateY(" + str(H + 20) + "px)}}"
            ".sw{animation:sw 6s linear infinite}")
    s.add(f'<rect x="0" y="0" width="{W}" height="120" fill="url(#scan)" class="sw"/>')
    s.add("</g>")
    s.add(f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="18" fill="none" stroke="{LINE2}" stroke-width="1.5"/>')
    return s


# ------------------------------------------------------------------ link pills
def link(name, ic, label):
    h = 60
    tw = MONOB.width(label, 22)
    w = int(24 + 30 + 16 + tw + 26)
    s = Svg(w, h, label)
    s.add(f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="10" fill="{PANEL}" stroke="{LINE2}" stroke-width="2"/>')
    s.add(f'<rect x="1" y="1" width="6" height="{h - 2}" rx="3" fill="{RED}"/>')
    icon(s, ic, 24, 15, 30, fill=RED)
    s.text(MONOB, label, 24 + 30 + 16, 38, 22, fill=WHITE)
    return s


# ------------------------------------------------------------------ stage header
def stage(num, title, phase, idx):
    W, H = 1200, 112
    s = Svg(W, H, f"Stage {num}: {title}")
    panel(s, 1, 1, W - 2, H - 2, 14, PANEL, LINE2)
    # red tab
    s.add(f'<path d="M15 1H200V{H - 1}H15A14 14 0 0 1 1 {H - 15}V15A14 14 0 0 1 15 1Z" fill="{RED}"/>')
    s.text(MONOB, "STAGE", 26, 44, 15, fill=BG, track=3)
    s.text(ANTON, num, 26, 92, 46, fill=BG)
    s.text(ANTON, title, 232, 76, 48, fill=WHITE)
    tw = ANTON.width(title, 48)
    s.style("@keyframes cu{0%,49%{opacity:1}50%,100%{opacity:0}}.cu{animation:cu 1.1s steps(1,end) infinite}")
    s.add(f'<rect x="{232 + tw + 12:.0f}" y="40" width="14" height="36" fill="{RED}" class="cu"/>')
    # kill chain tracker
    names = [p for _, _, _, p in STAGES]
    x0, x1 = 760, 1160
    step = (x1 - x0) / (len(names) - 1)
    s.add(f'<path d="M{x0} 46H{x1}" stroke="{LINE2}" stroke-width="2"/>')
    s.add(f'<path d="M{x0} 46H{x0 + step * idx:.0f}" stroke="{RED}" stroke-width="2"/>')
    s.style("@keyframes pu{0%{r:9;opacity:.9}100%{r:22;opacity:0}}.pu{animation:pu 1.6s ease-out infinite}")
    for i, n in enumerate(names):
        cx = x0 + step * i
        if i < idx:
            s.add(f'<circle cx="{cx:.0f}" cy="46" r="6" fill="{RED}"/>')
            col = GREY
        elif i == idx:
            s.add(f'<circle cx="{cx:.0f}" cy="46" r="9" fill="none" stroke="{RED}" stroke-width="2" class="pu"/>')
            s.add(f'<circle cx="{cx:.0f}" cy="46" r="8" fill="{RED}"/>')
            col = RED
        else:
            s.add(f'<circle cx="{cx:.0f}" cy="46" r="6" fill="{PANEL}" stroke="{MUTE}" stroke-width="2"/>')
            col = MUTE
        s.text(MONOB if i == idx else MONO, n, cx, 84, 13, fill=col, anchor="middle")
    return s


# ------------------------------------------------------------------ whoami terminal
def terminal():
    W = 1200
    fs = 18
    lh = 31
    rows = []
    for kind, t in TERMINAL:
        rows.append((kind, t))
    H = 70 + len(rows) * lh + 40
    s = Svg(W, H, "whoami: Pushpendra Vishwakarma, ethical hacker, SOC analyst and founder of UnixDroid.")
    panel(s, 1, 1, W - 2, H - 2, 14, PANEL, LINE2)
    s.add(f'<path d="M1 46H{W - 1}" stroke="{LINE2}" stroke-width="1.5"/>')
    for i, col in enumerate((RED, MUTE, MUTE)):
        s.add(f'<circle cx="{26 + i * 22}" cy="23" r="6.5" fill="{col}"/>')
    s.text(MONO, "unixdroid@kali: ~", W / 2, 29, 15, fill=GREY, anchor="middle")
    icon(s, "kalilinux", W - 48, 9, 28, fill=GREY)
    y = 46 + 40
    t = 0.3
    cmd_i = 0
    for i, (kind, txt) in enumerate(rows):
        x = 32
        cls = f"w{i}"
        if kind == "prompt":
            w = s.text(MONO, "┌──(", x, y, fs, fill=GREEN, cls=cls)
            w2 = s.text(MONOB, "unixdroid@kali", x + w, y, fs, fill=RED, cls=cls)
            s.text(MONO, f")-[{txt}]", x + w + w2, y, fs, fill=GREEN, cls=cls)
            dt = 0.25
        elif kind == "cmd":
            w = s.text(MONO, "└─$ ", x, y, fs, fill=GREEN, cls=cls)
            tw = s.text(MONOB, txt, x + w, y, fs, fill=WHITE, cls=cls)
            # typing: a cover that slides away char by char
            n = len(txt)
            dur = 0.07 * n
            s.style(f"@keyframes ty{i}{{from{{opacity:1;transform:translateX(0)}}99%{{opacity:1}}to{{opacity:0;transform:translateX({tw + 4:.1f}px)}}}}"
                    f".ty{i}{{animation:ty{i} {dur:.2f}s steps({n},end) {t + 0.25:.2f}s both}}")
            s.add(f'<rect x="{x + w - 2:.1f}" y="{y - fs}" width="{tw + 14:.1f}" height="{fs + 8}" fill="{PANEL}" opacity="0" class="ty{i}"/>')
            dt = 0.25 + dur + 0.25
        elif kind == "out":
            s.text(MONO, txt, x, y, fs, fill=WHITE, cls=cls)
            dt = 0.18
        elif kind == "motto":
            s.text(ANTON, txt, x, y + 2, 26, fill=RED, cls=cls)
            dt = 0.3
        else:
            folder, items = txt
            s.text(MONOB, folder, x, y, fs, fill=RED, cls=cls)
            s.text(MONO, items, x + 130, y, fs, fill=WHITE, cls=cls)
            dt = 0.16
        s.style(f".{cls}{{opacity:0;animation:ap .01s {t:.2f}s forwards}}")
        t += dt
        y += lh
    s.style("@keyframes ap{to{opacity:1}}")
    # final prompt + cursor
    s.style(f"@keyframes bl{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}.fc{{opacity:0;animation:ap .01s {t:.2f}s forwards,bl 1s steps(1,end) {t:.2f}s infinite}}")
    w = s.text(MONO, "└─$ ", 32, y, fs, fill=GREEN, cls="fc")
    s.add(f'<rect x="{32 + w:.0f}" y="{y - fs + 2}" width="11" height="{fs + 2}" fill="{RED}" class="fc"/>')
    s.h = y + 30
    s.add_h = True
    return fix_height(s)


def fix_height(s):
    # the outer panel was drawn with the provisional height; rewrite it
    s.body[0] = f'<rect x="1" y="1" width="{s.w - 2}" height="{s.h - 2}" rx="14" fill="{PANEL}" stroke="{LINE2}" stroke-width="1.5"/>'
    return s


# ------------------------------------------------------------------ featured cards
def card(c):
    W, H = 600, 300
    s = Svg(W, H, f"{c['name']}: {' '.join(c['desc'])}")
    panel(s, 1, 1, W - 2, H - 2, 16, PANEL, LINE2)
    grid(s, "cg", 1, 1, W - 2, H - 2, 22, "#121218", 16)
    s.add(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="none" stroke="{LINE2}" stroke-width="1.5"/>')
    s.text(MONO, c["kicker"], 30, 46, 13, fill=MUTE)
    s.text(ANTON, c["name"], 30, 112, 50, fill=WHITE)
    for k, line in enumerate(c["desc"]):
        s.text(MONO, line, 30, 158 + k * 24, 15, fill=GREY)
    s.add(f'<path d="M30 232H{W - 30}" stroke="{LINE2}" stroke-width="1.5"/>')
    s.text(MONO, c["foot"], 30, 268, 14, fill=MUTE)
    s.style("@keyframes ar{0%,100%{transform:translateX(0)}50%{transform:translateX(6px)}}.ar{animation:ar 1.4s ease-in-out infinite}")
    s.text(MONOB, "open repo", W - 56, 268, 14, fill=RED, anchor="end")
    s.text(MONOB, "→", W - 30, 268, 16, fill=RED, anchor="end", cls="ar")
    motif(s, c["motif"], 484, 120)
    return s


def motif(s, kind, cx, cy):
    if kind == "radar":
        s.extra_defs.append(f'<linearGradient id="wedge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
                            f'<stop offset="1" stop-color="{RED}" stop-opacity=".55"/></linearGradient>')
        for r in (70, 46, 23):
            s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{LINE2}" stroke-width="1.5"/>')
        s.add(f'<path d="M{cx - 70} {cy}H{cx + 70}M{cx} {cy - 70}V{cy + 70}" stroke="{LINE2}" stroke-width="1.5"/>')
        s.style(f"@keyframes rot{{to{{transform:rotate(360deg)}}}}.rot{{transform-origin:{cx}px {cy}px;animation:rot 3s linear infinite}}")
        s.add(f'<g class="rot"><path d="M{cx} {cy}L{cx + 70} {cy}A70 70 0 0 0 {cx + 70 * math.cos(math.radians(-50)):.1f} {cy + 70 * math.sin(math.radians(-50)):.1f}Z" fill="url(#wedge)"/>'
              f'<path d="M{cx} {cy}H{cx + 70}" stroke="{RED}" stroke-width="2"/></g>')
        for k, (ang, rr) in enumerate(((20, 55), (140, 38), (250, 64), (310, 30))):
            bx = cx + rr * math.cos(math.radians(ang))
            by = cy + rr * math.sin(math.radians(ang))
            off = ((360 - ang) % 360) / 360 * 3
            s.style(f"@keyframes bp{k}{{0%{{opacity:1}}60%,100%{{opacity:0}}}}.bp{k}{{animation:bp{k} 3s linear {off - 3:.2f}s infinite}}")
            s.add(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4.5" fill="{RED}" class="bp{k}"/>')
    elif kind == "target":
        s.style(f"@keyframes rot2{{to{{transform:rotate(360deg)}}}}.rt{{transform-origin:{cx}px {cy}px;animation:rot2 9s linear infinite}}"
                f"@keyframes ring{{0%{{r:10;opacity:.9}}100%{{r:64;opacity:0}}}}.rg{{animation:ring 2.2s ease-out infinite}}.rg2{{animation:ring 2.2s ease-out 1.1s infinite}}")
        s.add(f'<circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{RED}" stroke-width="2" class="rg"/>')
        s.add(f'<circle cx="{cx}" cy="{cy}" r="10" fill="none" stroke="{RED}" stroke-width="2" class="rg2"/>')
        s.add(f'<g class="rt"><circle cx="{cx}" cy="{cy}" r="56" fill="none" stroke="{WHITE}" stroke-width="2" stroke-dasharray="14 10"/></g>')
        s.add(f'<circle cx="{cx}" cy="{cy}" r="36" fill="none" stroke="{GREY}" stroke-width="1.5"/>')
        s.add(f'<path d="M{cx - 74} {cy}H{cx - 22}M{cx + 22} {cy}H{cx + 74}M{cx} {cy - 74}V{cy - 22}M{cx} {cy + 22}V{cy + 74}" stroke="{WHITE}" stroke-width="2"/>')
        s.add(f'<circle cx="{cx}" cy="{cy}" r="7" fill="{RED}"/>')
    elif kind == "notes":
        x0, y0 = cx - 70, cy - 70
        s.add(f'<rect x="{x0}" y="{y0}" width="140" height="150" rx="8" fill="{PANEL2}" stroke="{LINE2}" stroke-width="1.5"/>')
        s.add(f'<rect x="{x0}" y="{y0}" width="140" height="26" rx="8" fill="{RED}"/><rect x="{x0}" y="{y0 + 14}" width="140" height="12" fill="{RED}"/>')
        s.text(MONOB, "CEH v13", cx, y0 + 18, 12, fill=BG, anchor="middle")
        cyc = 6
        for k in range(5):
            ly = y0 + 46 + k * 22
            s.add(f'<rect x="{x0 + 14}" y="{ly - 8}" width="13" height="13" rx="3" fill="none" stroke="{MUTE}" stroke-width="1.5"/>')
            s.add(f'<rect x="{x0 + 36}" y="{ly - 4}" width="{[82, 64, 76, 56, 70][k]}" height="6" rx="3" fill="{LINE2}"/>')
            p = (0.5 + k * 0.7) / cyc * 100
            s.style(f"@keyframes ck{k}{{0%,{p:.1f}%{{opacity:0}}{p + 1:.1f}%,90%{{opacity:1}}95%,100%{{opacity:0}}}}.ck{k}{{animation:ck{k} {cyc}s steps(1,end) infinite}}")
            s.add(f'<path d="M{x0 + 16.5} {ly - 1.5}l3.5 3.5 6.5-7" fill="none" stroke="{RED}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" class="ck{k}"/>')
    elif kind == "password":
        final = "K7#qZ!"
        scram = "a$3P1@"
        bw, gap = 26, 4
        n = len(final)
        tot = n * bw + (n - 1) * gap
        x0 = cx - tot / 2
        y0 = cy - 46
        for k in range(n):
            bx = x0 + k * (bw + gap)
            s.add(f'<rect x="{bx:.1f}" y="{y0}" width="{bw}" height="38" rx="5" fill="{PANEL2}" stroke="{LINE2}" stroke-width="1.5"/>')
            p = 18 + k * 7
            s.style(f"@keyframes sq{k}{{0%,{p}%{{opacity:1}}{p + .5}%,100%{{opacity:0}}}}.sq{k}{{animation:sq{k} 5s steps(1,end) infinite both}}"
                    f"@keyframes fi{k}{{0%,{p}%{{opacity:0}}{p + .5}%,93%{{opacity:1}}97%,100%{{opacity:0}}}}.fi{k}{{animation:fi{k} 5s steps(1,end) infinite both}}"
                    f"@keyframes fl{k}{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-2px)}}}}")
            s.text(MONOB, scram[k], bx + bw / 2, y0 + 25, 16, fill=MUTE, anchor="middle", cls=f"sq{k}", opacity=0)
            s.text(MONOB, final[k], bx + bw / 2, y0 + 25, 16, fill=WHITE, anchor="middle", cls=f"fi{k}")
        s.add(f'<rect x="{x0:.1f}" y="{y0 + 56}" width="{tot}" height="8" rx="4" fill="{LINE2}"/>')
        s.style(f"@keyframes mt{{0%,15%{{transform:scaleX(.08)}}60%,93%{{transform:scaleX(1)}}100%{{transform:scaleX(.08)}}}}"
                f".mt{{transform-origin:{x0:.1f}px 0;animation:mt 5s ease-out infinite}}")
        s.add(f'<rect x="{x0:.1f}" y="{y0 + 56}" width="{tot}" height="8" rx="4" fill="{RED}" class="mt"/>')
        s.text(MONO, "strength", x0, y0 + 88, 12, fill=MUTE)
        s.text(MONOB, "STRONG", x0 + tot, y0 + 88, 12, fill=RED, anchor="end")
    elif kind == "terminal":
        tw, th = 180, 128
        x0, y0 = cx - tw / 2, cy - th / 2
        s.add(f'<rect x="{x0:.0f}" y="{y0:.0f}" width="{tw}" height="{th}" rx="10" fill="{PANEL2}" stroke="{LINE2}" stroke-width="1.5"/>')
        s.add(f'<path d="M{x0:.0f} {y0 + 26:.0f}h{tw}" stroke="{LINE2}" stroke-width="1.5"/>')
        for d, col in enumerate((RED, MUTE, MUTE)):
            s.add(f'<circle cx="{x0 + 16 + d * 14:.0f}" cy="{y0 + 13:.0f}" r="4" fill="{col}"/>')
        lines = [("$ ", "whoami", GREEN, WHITE), ("$ ", "ls ~/kali", GREEN, WHITE),
                 ("", "exploits  tools", RED, None), ("$ ", "sudo -l", GREEN, WHITE)]
        ly = y0 + 48
        for k, (p, t, pc, tc) in enumerate(lines):
            lx = x0 + 14
            if p:
                w = s.text(MONO, p, lx, ly, 13, fill=pc, cls=f"tm{k}")
                s.text(MONOB, t, lx + w, ly, 13, fill=tc, cls=f"tm{k}")
            else:
                s.text(MONOB, t, lx, ly, 13, fill=pc, cls=f"tm{k}")
            pr = 10 + k * 20
            s.style(f"@keyframes tm{k}{{0%,{pr}%{{opacity:0}}{pr + 2}%,92%{{opacity:1}}96%,100%{{opacity:0}}}}.tm{k}{{animation:tm{k} 5s steps(1,end) infinite both}}")
            ly += 22
        s.style("@keyframes tcur{0%,49%{opacity:1}50%,100%{opacity:0}}.tcur{animation:tcur 1s steps(1,end) infinite}")
        s.add(f'<rect x="{x0 + 14:.0f}" y="{ly - 12:.0f}" width="8" height="14" fill="{RED}" class="tcur"/>')


# ------------------------------------------------------------------ arsenal tiles
def tool(i, name, ic, use):
    W, H = 390, 150
    s = Svg(W, H, f"{name}: {use}")
    panel(s, 1, 1, W - 2, H - 2, 14, PANEL, LINE2)
    s.add(f'<rect x="26" y="28" width="70" height="70" rx="12" fill="{PANEL2}" stroke="{RED}" stroke-width="2"/>')
    icon(s, ic or "radar", 41, 43, 40, fill=WHITE)
    s.text(ANTON, name, 118, 70, 34, fill=WHITE)
    s.text(MONO, use, 118, 98, 14, fill=GREY)
    s.text(MONO, f"0{i + 1}", W - 24, 44, 13, fill=MUTE, anchor="end")
    # scan bar
    s.extra_defs.append(f'<clipPath id="tc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="14"/></clipPath>'
                        f'<linearGradient id="tb" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{RED}" stop-opacity="0"/>'
                        f'<stop offset="1" stop-color="{RED}" stop-opacity=".22"/></linearGradient>')
    s.style(f"@keyframes sb{{0%{{transform:translateX(-120px)}}40%,100%{{transform:translateX({W + 20}px)}}}}"
            f".sb{{animation:sb 5s ease-in-out {i * 0.6:.1f}s infinite backwards}}")
    s.add(f'<g clip-path="url(#tc)"><g class="sb" transform="translate(-200 0)"><rect x="0" y="0" width="100" height="{H}" fill="url(#tb)"/>'
          f'<rect x="99" y="0" width="2" height="{H}" fill="{RED}" opacity=".7"/></g></g>')
    s.add(f'<path d="M26 122H{W - 26}" stroke="{LINE2}" stroke-width="1.5"/>')
    s.add(f'<rect x="26" y="121" width="44" height="3" rx="1.5" fill="{RED}"/>')
    return s


# ------------------------------------------------------------------ clearance file
def clearance():
    W = 1200
    rowh = 78
    H = 110 + len(CLEARANCE) * rowh + 26
    s = Svg(W, H, "Clearance: " + "; ".join(f"{t}, {i}, {st.lower()}" for t, i, st, _ in CLEARANCE))
    panel(s, 1, 1, W - 2, H - 2, 14, PANEL, LINE2)
    s.text(MONOB, "CLEARANCE FILE", 32, 54, 16, fill=WHITE, track=3)
    s.text(MONO, "// subject: pushpendra vishwakarma  ·  alias: unixdroid", 232, 54, 14, fill=MUTE)
    # verified label: straight, simple
    lw = MONOB.width("VERIFIED", 15, 3) + 36
    s.add(f'<rect x="{W - 32 - lw:.0f}" y="30" width="{lw:.0f}" height="36" rx="6" fill="none" stroke="{RED}" stroke-width="2"/>')
    s.text(MONOB, "VERIFIED", W - 32 - lw / 2, 54, 15, fill=RED, anchor="middle", track=3)
    s.add(f'<path d="M32 88H{W - 32}" stroke="{LINE2}" stroke-width="1.5"/>')
    s.style("@keyframes rowin{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}"
            "@keyframes lv{0%,100%{opacity:1}50%{opacity:.25}}.lv{animation:lv 1.4s ease-in-out infinite}")
    for k, (title, issuer, status, live) in enumerate(CLEARANCE):
        y = 88 + k * rowh
        cls = f"cr{k}"
        s.style(f".{cls}{{opacity:0;animation:rowin .45s ease-out {0.3 + k * 0.35:.2f}s forwards}}")
        s.add(f'<g class="{cls}">')
        s.text(MONOB, f"0{k + 1}", 32, y + 48, 15, fill=RED)
        s.text(ANTON, title, 84, y + 50, 30, fill=WHITE)
        s.text(MONO, issuer, 640, y + 47, 16, fill=GREY)
        cw = MONOB.width(status, 14, 2) + 40 + (18 if live else 0)
        x = W - 32 - cw
        filled = status in ("CERTIFIED",)
        s.add(f'<rect x="{x:.0f}" y="{y + 24}" width="{cw:.0f}" height="34" rx="17" fill="{RED if filled else "none"}" stroke="{RED if not live else GREEN}" stroke-width="2"/>')
        tx = x + 20
        if live:
            s.add(f'<circle cx="{tx + 5:.0f}" cy="{y + 41}" r="5" fill="{GREEN}" class="lv"/>')
            tx += 18
        s.text(MONOB, status, tx, y + 46, 14, fill=BG if filled else (GREEN if live else RED), track=2)
        s.add("</g>")
        if k < len(CLEARANCE) - 1:
            s.add(f'<path d="M32 {y + rowh}H{W - 32}" stroke="{LINE}" stroke-width="1.5"/>')
    return s


# ------------------------------------------------------------------ colophon
def colophon():
    W, H = 1200, 200
    s = Svg(W, H, "Code. Hack. Market. Repeat. UnixDroid, @unixdroid.in")
    panel(s, 1, 1, W - 2, H - 2, 14, BG, LINE2)
    grid(s, "fg", 1, 1, W - 2, H - 2, 26, "#111116", 14)
    words = ["CODE.", "HACK.", "MARKET.", "REPEAT."]
    size = 64
    gap = 26
    total = sum(ANTON.width(w, size) for w in words) + gap * 3
    x = (W - total) / 2
    s.style("@keyframes hl{0%,20%{fill:" + WHITE + "}25%,45%{fill:" + RED + "}50%,100%{fill:" + WHITE + "}}")
    for k, w in enumerate(words):
        cls = f"hw{k}"
        s.style(f".{cls}{{animation:hl 6s steps(1,end) {k * 1.5 - 6:.1f}s infinite}}")
        s.text(ANTON, w, x, 112, size, fill=WHITE, cls=cls)
        x += ANTON.width(w, size) + gap
    s.text(MONO, "unixdroid  ·  @unixdroid.in  ·  unixdroid.com", W / 2, 158, 15, fill=MUTE, anchor="middle")
    return s


# ------------------------------------------------------------------ build
def main():
    load_fonts()
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"hero": hero(), "terminal": terminal(), "clearance": clearance(), "colophon": colophon()}
    for f, ic, label in LINKS:
        out[f] = link(f, ic, label)
    for i, (f, num, title, phase) in enumerate(STAGES):
        out[f] = stage(num, title, phase, i)
    for c in CARDS:
        out[c["file"]] = card(c)
    for i, (f, name, ic, use) in enumerate(TOOLS):
        out[f] = tool(i, name, ic, use)
    for name, svg in out.items():
        (OUT / f"{name}.svg").write_text(svg.render())
    print(f"wrote {len(out)} images to {OUT}")


if __name__ == "__main__":
    main()
