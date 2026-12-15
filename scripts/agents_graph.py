#!/usr/bin/env python3
"""Render the last year of contributions as an animated SVG: three Claude-style
sub-agents sweep the contribution grid in parallel and light up each day as they
pass, while a terminal log reports each agent's result. Loops forever.

Usage:
  GH_TOKEN=... python3 scripts/agents_graph.py <login> <out.svg>
  python3 scripts/agents_graph.py --demo <out.svg>      # fake data, for previewing

Standard library only. Text uses a bundled JetBrains Mono subset (OFL, see
scripts/fonts/OFL.txt), embedded so it renders the same on every OS.
"""
import base64
import datetime as dt
import json
import os
import random
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))

W, H = 900, 312
PITCH, CELL = 15, 12
GX, GY = 56, 92                       # top-left of the grid
STEP = 0.045                          # seconds per cell
T0 = 0.8                              # agents start
LOOP = 15.0                           # full cycle length

C = dict(bg0="#1c1f3a", bg1="#14162b", border="#4a4d6b", rule="#2e3152", dim="#8b8fb0", faint="#5d6185",
         white="#ffffff", violet="#a78bfa", lav="#c4b5fd", green="#86efac", orange="#e8956a", cell="#23264a")
LEVEL = {"NONE": None, "FIRST_QUARTILE": "#3f327f", "SECOND_QUARTILE": "#6d28d9",
         "THIRD_QUARTILE": "#8b5cf6", "FOURTH_QUARTILE": "#c4b5fd"}
AGENTS = [("explore", C["orange"]), ("build", "#f0b27a"), ("ship", "#f7c9a6")]

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}"""


def fetch(login):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "agents-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["weekday"], d["contributionCount"], d["contributionLevel"])
              for d in w["contributionDays"]] for w in cal["weeks"]]
    return weeks, cal["totalContributions"]


def demo():
    random.seed(11)
    end = dt.date.today()
    start = end - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)       # back to Sunday
    weeks, week, total, d = [], [], 0, start
    while d <= end:
        busy = 0.35 + 0.4 * (d.month in (3, 4, 9, 10, 11))
        n = 0 if random.random() > busy else random.choice([1, 1, 2, 3, 5, 8, 12])
        lvl = "NONE" if n == 0 else ("FIRST_QUARTILE" if n < 2 else "SECOND_QUARTILE" if n < 4
                                     else "THIRD_QUARTILE" if n < 8 else "FOURTH_QUARTILE")
        week.append((d.isoformat(), (d.weekday() + 1) % 7, n, lvl)); total += n
        if len(week) == 7 or d == end:
            weeks.append(week); week = []
        d += dt.timedelta(days=1)
    return weeks, total


def font_css():
    out = []
    for w in (400, 700):
        with open(os.path.join(HERE, "fonts", f"jbm-{w}.woff2"), "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        out.append(f"@font-face{{font-family:'JBM';font-weight:{w};"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(out)


def lb(t):
    return f"loop.begin+{t:.2f}s"


def reveal(t, until=None):
    """Children that make an element (starting at opacity 0) appear at t, and reset each loop."""
    s = f'<set attributeName="opacity" to="1" begin="{lb(t)}"/>'
    if until is not None:
        s += f'<set attributeName="opacity" to="0" begin="{lb(until)}"/>'
    return s + '<set attributeName="opacity" to="0" begin="loop.begin"/>'


def asterisk(color, size=5.5):
    rays = "".join(f'<line x1="0" y1="-{size}" x2="0" y2="{size}" transform="rotate({r})"/>' for r in (0, 45, 90, 135))
    return (f'<g stroke="{color}" stroke-width="2" stroke-linecap="round"><g>{rays}'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="1.1s" '
            f'repeatCount="indefinite"/></g></g>')


def render(login, weeks, total):
    weeks = weeks[-53:]
    ncol = len(weeks)
    cx = lambda c: GX + c * PITCH + CELL / 2
    cy = lambda r: GY + r * PITCH + CELL / 2

    # split columns into three contiguous bands, one per agent
    base, extra = divmod(ncol, 3)
    bands, c0 = [], 0
    for i in range(3):
        n = base + (1 if i < extra else 0)
        bands.append(range(c0, c0 + n)); c0 += n

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
             f'aria-label="{login}: {total} contributions in the last year, built by three AI sub-agents">',
             f'<title>{login}: {total} contributions in the last year</title>',
             f"<style>{font_css()}text{{font-family:'JBM',ui-monospace,Menlo,Consolas,monospace;white-space:pre}}</style>",
             f'<rect width="0" height="0"><animate id="loop" attributeName="x" from="0" to="0" '
             f'begin="0s;loop.end" dur="{LOOP}s"/></rect>',
             f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{C["bg0"]}"/>'
             f'<stop offset="1" stop-color="{C["bg1"]}"/></linearGradient>'
             f'<radialGradient id="halo"><stop offset="0" stop-color="{C["orange"]}" stop-opacity=".55"/>'
             f'<stop offset="1" stop-color="{C["orange"]}" stop-opacity="0"/></radialGradient></defs>',
             f'<rect width="{W}" height="{H}" rx="16" fill="url(#bg)"/>',
             f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="15.5" fill="none" stroke="{C["border"]}"/>',
             '<circle cx="28" cy="26" r="6" fill="#ff5f57"/><circle cx="48" cy="26" r="6" fill="#febc2e"/>'
             '<circle cx="68" cy="26" r="6" fill="#28c840"/>',
             f'<text x="{W/2}" y="30" text-anchor="middle" font-size="12" fill="{C["dim"]}">'
             f'claude — git log --since="1 year ago" | 3 sub-agents</text>',
             f'<line x1="0" y1="48" x2="{W}" y2="48" stroke="{C["rule"]}"/>']

    # month + weekday labels
    last_month = None
    for c, wk in enumerate(weeks):
        m = dt.date.fromisoformat(wk[0][0]).strftime("%b")
        if m != last_month and (c < ncol - 2):
            if last_month is not None or dt.date.fromisoformat(wk[0][0]).day <= 7:
                parts.append(f'<text x="{GX + c*PITCH}" y="{GY - 8}" font-size="10" fill="{C["faint"]}">{m}</text>')
            last_month = m
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        parts.append(f'<text x="{GX - 8}" y="{cy(r) + 3.5:.1f}" font-size="10" text-anchor="end" '
                     f'fill="{C["faint"]}">{name}</text>')

    # the grid: dim base cells for every day, lit overlay for days with contributions
    cells, lit = [], []
    t_end = []
    for ai, band in enumerate(bands):
        order, k = [], 0
        for j, c in enumerate(band):
            rows = range(7) if j % 2 == 0 else range(6, -1, -1)       # boustrophedon sweep
            for r in rows:
                order.append((c, r))
        path = "M" + " L".join(f"{cx(c):.1f},{cy(r):.1f}" for c, r in order)
        dur = (len(order) - 1) * STEP
        t_end.append(T0 + dur)
        day_at = {(c, r): T0 + i * STEP for i, (c, r) in enumerate(order)}
        for c in band:
            for d in weeks[c]:
                r = d[1]
                x, y = GX + c * PITCH, GY + r * PITCH
                cells.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{C["cell"]}"/>')
                color = LEVEL.get(d[3])
                if color:
                    t = day_at[(c, r)]
                    lit.append(f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="2.5" fill="{color}" opacity="0">'
                               f'{reveal(t)}<animate attributeName="fill" values="#ffffff;{color}" dur=".5s" '
                               f'begin="{lb(t)}" fill="freeze"/></rect>')
        name, col = AGENTS[ai]
        sprite = (f'<g opacity="0">{reveal(T0 - 0.15, T0 + dur + 0.25)}'
                  f'<g><animateMotion path="{path}" begin="{lb(T0)}" dur="{dur:.2f}s" fill="freeze"/>'
                  f'<circle r="13" fill="url(#halo)"/>{asterisk(col)}</g></g>')
        lit.append(sprite)

    t_done = max(t_end) + 0.4
    # fade the whole board out at the end of each loop
    parts.append(f'<g>{"".join(cells)}{"".join(lit)}'
                 f'<animate attributeName="opacity" values="1;0" begin="{lb(LOOP - 0.8)}" dur=".8s" fill="freeze"/>'
                 f'<set attributeName="opacity" to="1" begin="loop.begin"/></g>')

    # terminal log
    ly, lh, X = 222, 20, 32
    for ai, band in enumerate(bands):
        name, col = AGENTS[ai]
        days = [d for c in band for d in weeks[c]]
        n = sum(d[2] for d in days)
        a = dt.date.fromisoformat(days[0][0]).strftime("%b %Y")
        b = dt.date.fromisoformat(days[-1][0]).strftime("%b %Y")
        y = ly + ai * lh
        head = (f'<text x="{X + 22}" y="{y}" font-size="13" fill="{C["dim"]}">'
                f'<tspan fill="{C["white"]}" font-weight="700">agent-{ai+1}</tspan>'
                f'<tspan fill="{C["faint"]}"> ({name})</tspan></text>'
                f'<text x="{X + 200}" y="{y}" font-size="13" fill="{C["dim"]}">{a} – {b}</text>')
        running = (f'<g opacity="0">{reveal(T0 - 0.15, t_end[ai] + 0.2)}'
                   f'<g transform="translate({X + 7} {y - 4.5})">{asterisk(col, 4.5)}</g>'
                   f'<text x="{X + 390}" y="{y}" font-size="13" fill="{col}">running…</text></g>')
        done = (f'<g opacity="0">{reveal(t_end[ai] + 0.2)}'
                f'<circle cx="{X + 7}" cy="{y - 4.5}" r="4.5" fill="{C["green"]}"/>'
                f'<text x="{X + 390}" y="{y}" font-size="13" fill="{C["dim"]}">'
                f'<tspan fill="{C["green"]}" font-weight="700">{n:,}</tspan> contributions</text></g>')
        parts.append(f'<g opacity="0">{reveal(0.3)}{head}</g>{running}{done}')

    sy = ly + 3 * lh + 10
    parts.append(f'<g opacity="0">{reveal(t_done)}'
                 f'<g transform="translate({X + 7} {sy - 4.5})">{asterisk(C["violet"], 4.5)}</g>'
                 f'<text x="{X + 22}" y="{sy}" font-size="13" fill="{C["dim"]}">Done in {t_done - T0:.1f}s · '
                 f'<tspan fill="{C["white"]}" font-weight="700">{total:,}</tspan> contributions in the last year · '
                 f'3 agents, 0 merge conflicts</text></g>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    if sys.argv[1] == "--demo":
        login, out = "snpkhy", sys.argv[2]
        weeks, total = demo()
    else:
        login, out = sys.argv[1], sys.argv[2]
        weeks, total = fetch(login)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(render(login, weeks, total))
    print(f"wrote {out}: {total} contributions, {len(weeks)} weeks")
