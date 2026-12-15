"""Generate assets/header(-light).svg and assets/footer(-light).svg for the profile README.

Run: python3 scripts/profile_svgs.py   (writes into assets/)

Text is set in the bundled JetBrains Mono subset (OFL) so it looks the same
on every OS. Glyphs the font lacks (prompt chevron, tree corner, bullets,
arrows, flag, spinner) are drawn as vector shapes on the monospace grid.
Animations are SMIL, which works in <img>-embedded SVGs in Chrome/Firefox/Safari.
"""
import os, random, sys
from svgkit import palette, font_css

OUT_DIR = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")
FS = 16                # font size
CW = FS * 0.6          # JetBrains Mono advance = 600/1000 em

C = {}  # filled per theme in main


SPECIAL = set("❯⎿●→▸✻") | {"🇺"}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Scene:
    def __init__(self, w, h, loop=None):
        self.w, self.h, self.loop = w, h, loop
        self.parts, self.used = [], []

    def t(self, sec):
        return f"loop.begin+{sec:.2f}s" if self.loop else f"{sec:.2f}s"

    def reveal(self, sec, dur=0.25, rise=4, until=None):
        """Attributes + children that fade/slide an element in at `sec` (and out at `until`)."""
        kids = [f'<animate attributeName="opacity" from="0" to="1" begin="{self.t(sec)}" dur="{dur}s" fill="freeze"/>']
        if rise:
            kids.append(f'<animateTransform attributeName="transform" type="translate" from="0 {rise}" to="0 0" '
                        f'begin="{self.t(sec)}" dur="{dur}s" fill="freeze"/>')
        if until is not None:
            kids.append(f'<set attributeName="opacity" to="0" begin="{self.t(until)}" fill="freeze"/>')
        if self.loop:
            kids.append('<set attributeName="opacity" to="0" begin="loop.begin"/>')
        return 'opacity="0"', "".join(kids)

    # --- glyphs drawn on the grid: x = left edge of the cell, y = baseline
    @staticmethod
    def glyph(ch, x, y, color):
        if ch == "❯":
            return (f'<path d="M{x+1.6:.1f} {y-11.5:.1f}L{x+7:.1f} {y-6:.1f}L{x+1.6:.1f} {y-0.5:.1f}" fill="none" '
                    f'stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>')
        if ch == "⎿":
            return (f'<path d="M{x+3:.1f} {y-16:.1f}V{y-5:.1f}H{x+CW+1:.1f}" fill="none" stroke="{color}" '
                    f'stroke-width="1.3" stroke-linecap="round"/>')
        if ch == "●":
            return f'<circle cx="{x+CW/2:.1f}" cy="{y-5.5:.1f}" r="4" fill="{color}"/>'
        if ch == "→":
            return (f'<path d="M{x+1:.1f} {y-5:.1f}H{x+CW-1:.1f}M{x+CW-4.5:.1f} {y-8.5:.1f}L{x+CW-1:.1f} {y-5:.1f}'
                    f'L{x+CW-4.5:.1f} {y-1.5:.1f}" fill="none" stroke="{color}" stroke-width="1.4" '
                    f'stroke-linecap="round" stroke-linejoin="round"/>')
        if ch == "▸":
            return f'<path d="M{x+2:.1f} {y-10:.1f}L{x+8:.1f} {y-5.5:.1f}L{x+2:.1f} {y-1:.1f}Z" fill="{color}"/>'
        if ch == "🇺":  # Ukrainian flag, 2 cells wide
            return (f'<g><rect x="{x+1:.1f}" y="{y-12:.1f}" width="17" height="6" rx="1.5" fill="#3b82f6"/>'
                    f'<rect x="{x+1:.1f}" y="{y-6:.1f}" width="17" height="6" rx="1.5" fill="#facc15"/>'
                    f'<rect x="{x+1:.1f}" y="{y-7.5:.1f}" width="17" height="3" fill="#3b82f6"/>'
                    f'<rect x="{x+1:.1f}" y="{y-6:.1f}" width="17" height="1.5" fill="#facc15"/></g>')
        raise KeyError(ch)

    def line(self, x0, y, segs, size=FS):
        """segs: list of (text, color[, bold]). Returns svg for one terminal line."""
        cw = size * 0.6
        col, texts, shapes = 0, [], []
        for seg in segs:
            s, color = seg[0], seg[1]
            bold = len(seg) > 2 and seg[2]
            run, run_col = "", col
            for ch in s:
                if ch in SPECIAL:
                    if run.strip():
                        texts.append((run_col, run, color, bold))
                    shapes.append(self.glyph(ch, x0 + col * cw, y, color))
                    col += 2 if ch == "🇺" else 1
                    run, run_col = "", col
                else:
                    if not run:
                        run_col = col
                    run += ch; col += 1
                    self.used.append(ch)
            if run.strip():
                texts.append((run_col, run, color, bold))
        out = []
        for c0, s, color, bold in texts:
            lead = len(s) - len(s.lstrip(" "))
            out.append(f'<text x="{x0 + (c0 + lead) * cw:.1f}" y="{y}" font-size="{size}" fill="{color}"'
                       f'{" font-weight=\"700\"" if bold else ""}>{esc(s.strip())}</text>')
        return "".join(shapes + out), col

    def typed(self, x, y, s, start, step=0.055, color=None):
        color = color or C["strong"]
        """Command typed char by char (visibility per tspan keeps the layout fixed)."""
        spans = []
        for i, ch in enumerate(s):
            self.used.append(ch)
            reset = '<set attributeName="visibility" to="hidden" begin="loop.begin"/>' if self.loop else ""
            spans.append(f'<tspan x="{x + i * CW:.1f}" visibility="hidden">{esc(ch)}'
                         f'<set attributeName="visibility" to="visible" begin="{self.t(start + i * step)}" fill="freeze"/>'
                         f'{reset}</tspan>')
        return f'<text y="{y}" font-size="{FS}" fill="{color}">{"".join(spans)}</text>', start + len(s) * step

    def spinner(self, x, y, start, end, label="Cogitating…", hint="(esc to interrupt)"):
        a, kids = self.reveal(start, rise=0, until=end)
        cx, cy = x + CW / 2, y - 5.5
        rays = "".join(f'<line x1="0" y1="-5.5" x2="0" y2="5.5" transform="rotate({r})"/>' for r in (0, 45, 90, 135))
        for ch in label + " " + hint:
            self.used.append(ch)
        lw = len(label) * CW
        gid = f"shim{int(start * 100)}"
        return (f'<defs><linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{x+2*CW-120:.0f}" y1="0" '
                f'x2="{x+2*CW:.0f}" y2="0" spreadMethod="pad">'
                f'<stop offset="0" stop-color="{C["orange"]}"/><stop offset=".5" stop-color="{C["shimmer"]}"/>'
                f'<stop offset="1" stop-color="{C["orange"]}"/>'
                f'<animateTransform attributeName="gradientTransform" type="translate" from="0 0" to="{lw+120:.0f} 0" '
                f'dur="1.1s" repeatCount="indefinite"/></linearGradient></defs>'
                f'<g {a}>{kids}'
                f'<g transform="translate({cx:.1f} {cy:.1f})" stroke="{C["orange"]}" stroke-width="2" stroke-linecap="round">'
                f'<g>{rays}<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.2s" '
                f'repeatCount="indefinite"/></g></g>'
                f'<text x="{x + 2*CW:.1f}" y="{y}" font-size="{FS}" fill="url(#{gid})">{esc(label)}</text>'
                f'<text x="{x + (3 + len(label))*CW:.1f}" y="{y}" font-size="{FS}" fill="{C["faint"]}">{esc(hint)}</text>'
                f'</g>')

    def cursor(self, x, y, start):
        reset = '<set attributeName="visibility" to="hidden" begin="loop.begin"/>' if self.loop else ""
        return (f'<rect x="{x:.1f}" y="{y-14}" width="9" height="18" rx="1" fill="{C["strong"]}" visibility="hidden">'
                f'<set attributeName="visibility" to="visible" begin="{self.t(start)}" fill="freeze"/>{reset}'
                f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1.05s" '
                f'repeatCount="indefinite"/></rect>')

    def frame(self, title=None, glow_cx=".85"):
        w, h = self.w, self.h
        bar = ""
        if title:
            self.used.extend(title)
            bar = (f'<circle cx="28" cy="26" r="6" fill="#ff5f57"/><circle cx="48" cy="26" r="6" fill="#febc2e"/>'
                   f'<circle cx="68" cy="26" r="6" fill="#28c840"/>'
                   f'<text x="{w/2}" y="30" text-anchor="middle" font-size="12" fill="{C["dim"]}">{esc(title)}</text>'
                   f'<line x1="0" y1="48" x2="{w}" y2="48" stroke="{C["rule"]}"/>')
        return (f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["bg0"]}"/>'
                f'<stop offset="1" stop-color="{C["bg1"]}"/></linearGradient>'
                f'<radialGradient id="glow" cx="{glow_cx}" cy=".2" r=".6"><stop offset="0" stop-color="{C["glow"]}"/>'
                f'<stop offset="1" stop-color="{C["glow"]}" stop-opacity="0"/></radialGradient></defs>'
                f'<rect width="{w}" height="{h}" rx="16" fill="url(#bg)"/>'
                f'<rect width="{w}" height="{h}" rx="16" fill="url(#glow)" opacity="{C["glow_op"]}">'
                f'<animate attributeName="opacity" values="{float(C["glow_op"])*.75:.2f};{float(C["glow_op"])*1.5:.2f};{float(C["glow_op"])*.75:.2f}" dur="6s" repeatCount="indefinite"/></rect>'
                f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15.5" fill="none" stroke="{C["border"]}"/>' + bar)

    def render(self, body, desc):
        css = font_css()
        loop = (f'<rect width="0" height="0"><animate id="loop" attributeName="x" from="0" to="0" '
                f'begin="0s;loop.end" dur="{self.loop}s"/></rect>') if self.loop else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{esc(desc)}">'
                f'<title>{esc(desc)}</title><style>{css}'
                "</style>"
                f'{loop}{body}</svg>')


V = ["10001", "10001", "10001", "10001", "01010", "01010", "00100"]
S = ["01111", "10000", "10000", "01110", "00001", "00001", "11110"]


def header():
    sc = Scene(900, 300)
    random.seed(7)
    b = [sc.frame("vlad@kyiv — ~/snpkhy — claude")]
    X = 32
    chevron, _ = sc.line(X, 88, [("❯", C["violet"])])
    b.append(chevron)
    cmd, t = sc.typed(X + 2 * CW, 88, 'claude "who is vlad?"', 0.6)
    b.append(cmd)

    t_ans = t + 1.55
    b.append(sc.spinner(X, 124, t + 0.25, t_ans))

    lines = [
        [("●", C["green"]), (" ", C["dim"]), ("Vlad Sapozhnyk", C["strong"], True),
         (" — AI-native Product Engineer · Kyiv ", C["dim"]), ("🇺", "")],
        [("  ⎿ ", C["faint"]), ("ships end-to-end: ", C["dim"]), ("idea → spec → agents → prod", C["lav"])],
        [("  ⎿ ", C["faint"]), ("recs refactor in ", C["dim"]), ("1 day", C["strong"]), (" · ", C["dim"]),
         ("−$3K/mo infra", C["green"]), (" · ", C["dim"]), ("+3% RPI", C["green"])],
        [("  ⎿ ", C["faint"]), ("stack: ", C["dim"]), ("TypeScript · React (Native) · Go · Python · Node · .NET", C["lav"])],
        [("  ⎿ ", C["faint"]), ("daily driver: ", C["dim"]), ("Claude Code", C["lav"]),
         (" + custom skills & sub-agents", C["dim"])],
    ]
    widest = 0
    for i, segs in enumerate(lines):
        svg, cols = sc.line(X, 124 + 28 * i, segs)
        widest = max(widest, X + cols * CW)
        a, kids = sc.reveal(t_ans + 0.3 * i)
        b.append(f'<g {a}>{kids}{svg}</g>')
    t_done = t_ans + 0.3 * len(lines)

    # contribution-graph monogram: the squares spell "VS"
    pitch, size = 14, 11
    cols = len(V[0]) * 2 + 1
    gx = 900 - 34 - (cols * pitch - (pitch - size))
    assert gx > widest + 24, (gx, widest)
    gy = 96
    cells = []
    for r in range(7):
        row = V[r] + "0" + S[r]
        for c in range(cols):
            x, y = gx + c * pitch, gy + r * pitch
            if row[c] == "1":
                fill = random.choice([C["levels"][1], C["levels"][2], C["levels"][2], C["levels"][3]])
                t_on = t_ans + 0.25 + c * 0.11 + r * 0.025
                tw = ""
                if random.random() < 0.45:
                    tw = (f'<animate attributeName="opacity" values="1;.6;1" dur="{random.uniform(2.6, 4.8):.1f}s" '
                          f'begin="{t_done + 1.2 + random.uniform(0, 3):.2f}s" repeatCount="indefinite"/>')
                cells.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2.5" fill="{C["cell"]}"/>'
                             f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2.5" fill="{fill}" opacity="0">'
                             f'<animate attributeName="opacity" from="0" to="1" begin="{t_on:.2f}s" dur=".18s" '
                             f'fill="freeze"/>{tw}</rect>')
            else:
                shade = C["cell"]
                cells.append(f'<rect x="{x}" y="{y}" width="{size}" height="{size}" rx="2.5" fill="{shade}"/>')
    a, kids = sc.reveal(t_ans, dur=0.4, rise=0)
    b.append(f'<g {a}>{kids}{"".join(cells)}</g>')
    cap_x = gx + (cols * pitch - (pitch - size)) / 2
    cap = "git log --author=vlad"
    sc.used.extend(cap)
    a, kids = sc.reveal(t_done + 0.2, rise=0)
    b.append(f'<g {a}>{kids}<text x="{cap_x:.1f}" y="{gy + 7*pitch + 18}" text-anchor="middle" font-size="11" '
             f'fill="{C["faint"]}">{cap}</text></g>')

    # final prompt + status line
    a, kids = sc.reveal(t_done, rise=0)
    p2, _ = sc.line(X, 272, [("❯", C["violet"])])
    b.append(f'<g {a}>{kids}{p2}</g>')
    b.append(sc.cursor(X + 2 * CW, 272, t_done))
    status = [("▸▸", C["violet"]), (" auto-ship on", C["violet"]), (" (shift+tab to cycle)", C["faint"])]
    n = sum(len(s[0]) for s in status)
    sl, _ = sc.line(868 - n * 7.2, 272, status, size=12)
    a, kids = sc.reveal(t_done, rise=0)
    b.append(f'<g {a}>{kids}{sl}</g>')
    return sc.render("".join(b), 'claude "who is vlad?" — Vlad Sapozhnyk, AI-native Product Engineer, Kyiv')


def footer():
    sc = Scene(900, 132, loop=14)
    b = [sc.frame(glow_cx=".15")]
    X = 32
    ch, _ = sc.line(X, 44, [("❯", C["violet"])])
    b.append(ch)
    cmd, t = sc.typed(X + 2 * CW, 44, "claude \"what's next?\"", 0.5)
    b.append(cmd)
    t_ans = t + 1.3
    b.append(sc.spinner(X, 80, t + 0.2, t_ans, label="Shipping…"))
    lines = [
        [("●", C["green"]), (" ", C["dim"]), ("building AI-native products that people actually use", C["strong"])],
        [("  ⎿ ", C["faint"]), ("open to new opportunities", C["green"]), (" — say hi on ", C["dim"]),
         ("LinkedIn", C["lav"]), (" · ", C["dim"]), ("Telegram", C["lav"]), (" · ", C["dim"]), ("Email", C["lav"])],
    ]
    for i, segs in enumerate(lines):
        svg, _ = sc.line(X, 80 + 28 * i, segs)
        a, kids = sc.reveal(t_ans + 0.3 * i)
        b.append(f'<g {a}>{kids}{svg}</g>')
    return sc.render("".join(b), "claude \"what's next?\" — building AI-native products; open to new opportunities")


for theme in ("dark", "light"):
    C.clear(); C.update(palette(theme))
    suffix = "" if theme == "dark" else "-light"
    open(f"{OUT_DIR}/header{suffix}.svg", "w").write(header())
    open(f"{OUT_DIR}/footer{suffix}.svg", "w").write(footer())
print("ok")
