#!/usr/bin/env python3
"""Render a daily-contributions area chart as an animated SVG.

Usage:
  GH_TOKEN=... python3 scripts/activity_graph.py <login> <out.svg> [days] [--theme light]
  python3 scripts/activity_graph.py --demo <out.svg> [--theme light]   # fake data, for previewing

Standard library only, so it runs on a bare GitHub Actions runner.
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.request

W, H = 900, 300
PAD_L, PAD_R, PAD_T, PAD_B = 56, 32, 70, 46
from svgkit import font_css, palette, theme_arg

THEME = "dark"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch(login, days):
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    to = dt.datetime.now(dt.timezone.utc).replace(hour=23, minute=59, second=59, microsecond=0)
    frm = (to - dt.timedelta(days=days - 1)).replace(hour=0, minute=0, second=0)
    body = json.dumps({"query": QUERY, "variables": {
        "login": login, "from": frm.isoformat(), "to": to.isoformat()}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "activity-graph"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    pts = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    return sorted(pts)[-days:]


def demo(days):
    random.seed(3)
    today = dt.date.today()
    return [((today - dt.timedelta(days=days - 1 - i)).isoformat(),
             max(0, int(random.gauss(4, 4)) if random.random() > .25 else 0)) for i in range(days)]


def smooth_path(xy):
    """Catmull-Rom → cubic Bézier, with control points clamped between neighbours so the curve
    never overshoots a data point or dips below the baseline."""
    d = f"M{xy[0][0]:.1f},{xy[0][1]:.1f}"
    for i in range(len(xy) - 1):
        p0 = xy[i - 1] if i else xy[i]
        p1, p2 = xy[i], xy[i + 1]
        p3 = xy[i + 2] if i + 2 < len(xy) else p2
        lo, hi = min(p1[1], p2[1]), max(p1[1], p2[1])
        clamp = lambda v: max(lo, min(hi, v))
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, clamp(p1[1] + (p2[1] - p0[1]) / 6))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, clamp(p2[1] - (p3[1] - p1[1]) / 6))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def nice_max(v):
    for step in (4, 8, 12, 20, 40, 60, 100, 200, 400, 1000):
        if v <= step:
            return step
    return v


def render(login, pts):
    P = palette(THEME)
    BG0, BG1, BORDER, GRID = P["bg0"], P["bg1"], P["border"], P["grid"]
    LINE, AREA, DOT, TITLE, LABEL, ACCENT = P["violet"], P["deep"], P["strong"], P["violet"], P["dim"], P["lav"]
    n = len(pts)
    counts = [c for _, c in pts]
    total, peak = sum(counts), max(counts)
    ymax = nice_max(max(peak, 1))
    cw, ch = W - PAD_L - PAD_R, H - PAD_T - PAD_B
    X = lambda i: PAD_L + cw * i / (n - 1)
    Y = lambda v: PAD_T + ch * (1 - v / ymax)
    xy = [(X(i), Y(c)) for i, c in enumerate(counts)]
    line = smooth_path(xy)
    area = f"{line} L{xy[-1][0]:.1f},{H - PAD_B} L{xy[0][0]:.1f},{H - PAD_B} Z"

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="{login}: {total} contributions in the last {n} days">',
           f'<title>{login}: {total} contributions in the last {n} days</title>',
           f'<style>{font_css()}</style><defs>'
           f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/>'
           f'<stop offset="1" stop-color="{BG1}"/></linearGradient>'
           f'<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{AREA}" stop-opacity="{".55" if THEME == "dark" else ".35"}"/>'
           f'<stop offset="1" stop-color="{AREA}" stop-opacity="0"/></linearGradient>'
           f'<linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{AREA}"/>'
           f'<stop offset=".6" stop-color="{LINE}"/><stop offset="1" stop-color="{ACCENT}"/></linearGradient>'
           f'<clipPath id="reveal"><rect x="0" y="0" width="0" height="{H}">'
           f'<animate attributeName="width" from="0" to="{W}" dur="1.8s" begin=".2s" fill="freeze" '
           f'calcMode="spline" keySplines=".4 0 .2 1" keyTimes="0;1"/></rect></clipPath>'
           f'<filter id="glow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3"/></filter>'
           f'</defs>',
           f'<rect width="{W}" height="{H}" rx="12" fill="url(#bg)"/>',
           f'<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="11.5" fill="none" stroke="{BORDER}"/>',
           f'<text x="{PAD_L - 24}" y="36" font-size="16" font-weight="700" fill="{TITLE}">$ git activity '
           f'<tspan fill="{LABEL}" font-weight="400">--days={n}</tspan></text>',
           f'<text x="{W - PAD_R}" y="36" font-size="13" text-anchor="end" fill="{LABEL}">'
           f'<tspan fill="{DOT}" font-weight="700">{total}</tspan> contributions · peak '
           f'<tspan fill="{DOT}" font-weight="700">{peak}</tspan>/day</text>']

    for k in range(5):  # horizontal grid + y labels
        v = ymax * k / 4
        y = Y(v)
        out.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{W - PAD_R}" y2="{y:.1f}" stroke="{GRID}" '
                   f'stroke-dasharray="{"0" if k == 0 else "3 5"}"/>')
        out.append(f'<text x="{PAD_L - 10}" y="{y + 4:.1f}" font-size="11" text-anchor="end" fill="{LABEL}">{v:g}</text>')
    for i, (d, _) in enumerate(pts):  # x labels every 5 days + last
        if i % 5 == 0 or i == n - 1:
            day = dt.date.fromisoformat(d)
            lab = day.strftime("%b %-d") if (i == 0 or day.day <= 5 or i == n - 1) else str(day.day)
            out.append(f'<text x="{X(i):.1f}" y="{H - PAD_B + 22}" font-size="11" text-anchor="middle" '
                       f'fill="{LABEL}">{lab}</text>')

    out.append(f'<g clip-path="url(#reveal)">'
               f'<path d="{area}" fill="url(#area)"/>'
               f'<path d="{line}" fill="none" stroke="{LINE}" stroke-width="6" opacity=".35" filter="url(#glow)"/>'
               f'<path d="{line}" fill="none" stroke="url(#stroke)" stroke-width="2.5" stroke-linejoin="round" '
               f'stroke-linecap="round"/>')
    for i, (x, y) in enumerate(xy):
        if counts[i]:
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="{BG0}" stroke="{DOT}" stroke-width="1.6"/>')
    out.append('</g>')

    # pulsing marker on the most recent day
    lx, ly = xy[-1]
    out.append(f'<g opacity="0"><animate attributeName="opacity" to="1" begin="1.9s" dur=".3s" fill="freeze"/>'
               f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="5" fill="none" stroke="{ACCENT}" stroke-width="1.5">'
               f'<animate attributeName="r" values="5;13" dur="1.8s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values="1;0" dur="1.8s" repeatCount="indefinite"/></circle>'
               f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4.5" fill="{ACCENT}"/></g>')
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    THEME = theme_arg(sys.argv)
    if sys.argv[1] == "--demo":
        login, out, pts = "snpkhy", sys.argv[2], demo(31)
    else:
        login, out = sys.argv[1], sys.argv[2]
        pts = fetch(login, int(sys.argv[3]) if len(sys.argv) > 3 else 31)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(render(login, pts))
    print(f"wrote {out}: {sum(c for _, c in pts)} contributions over {len(pts)} days")
