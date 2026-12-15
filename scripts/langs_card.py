#!/usr/bin/env python3
"""Languages across my public repos, rendered like `tokei` output with animated bars.

Usage:
  GH_TOKEN=... python3 scripts/langs_card.py <login> <out.svg> [--theme light]
  python3 scripts/langs_card.py --demo <out.svg> [--theme light]
"""
import os
import sys

from svgkit import esc, font_css, graphql, palette, theme_arg, window

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
  }
}"""

W, TOP_N = 900, 6
IGNORE = {"HTML", "CSS", "SCSS", "Dockerfile", "Shell", "Makefile", "Procfile", "Batchfile", "PowerShell"}


def fetch(login):
    totals, colors = {}, {}
    for repo in graphql(QUERY, {"login": login})["user"]["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            if n in IGNORE:
                continue
            totals[n] = totals.get(n, 0) + e["size"]
            colors[n] = e["node"]["color"] or "#8b8fb0"
    return [(n, b, colors[n]) for n, b in sorted(totals.items(), key=lambda kv: -kv[1])]


def demo():
    return [("TypeScript", 2_400_000, "#3178c6"), ("Python", 820_000, "#3572A5"), ("Go", 410_000, "#00ADD8"),
            ("JavaScript", 300_000, "#f1e05a"), ("C#", 210_000, "#178600"), ("C++", 120_000, "#f34b7d"),
            ("Vue", 40_000, "#41b883"), ("Rust", 15_000, "#dea584")]


def human(b):
    for unit in ("B", "KB", "MB", "GB"):
        if b < 1024:
            return f"{b:.0f} {unit}" if unit == "B" else f"{b:.1f} {unit}"
        b /= 1024
    return f"{b:.1f} TB"


def render(langs, theme):
    P = palette(theme)
    total = sum(b for _, b, _ in langs) or 1
    rows = langs[:TOP_N]
    rest = sum(b for _, b, _ in langs[TOP_N:])
    if rest:
        rows.append(("Other", rest, P["faint"]))
    H = 120 + 28 * len(rows) + 74
    BAR_X, BAR_W = 330, 420
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Languages: {esc(", ".join(f"{n} {b/total:.0%}" for n, b, _ in rows))}">',
         '<title>Languages across my repositories</title>', f'<style>{font_css()}</style>',
         window(W, H, P, title="vlad@kyiv — ~ — tokei")]
    y = 82
    o.append(f'<path d="M33.6 {y-11.5}L39 {y-6}L33.6 {y-.5}" fill="none" stroke="{P["violet"]}" stroke-width="2.2" '
             f'stroke-linecap="round" stroke-linejoin="round"/>'
             f'<text x="52" y="{y}" font-size="15" fill="{P["strong"]}">tokei ~/repos --sort size</text>')
    rule = lambda yy: f'<line x1="32" y1="{yy}" x2="{W-32}" y2="{yy}" stroke="{P["rule"]}" stroke-dasharray="4 4"/>'
    y = 108
    o.append(rule(y))
    o.append(f'<text y="{y+20}" font-size="12" fill="{P["faint"]}"><tspan x="52">Language</tspan>'
             f'<tspan x="200">Size</tspan><tspan x="{BAR_X}">Share</tspan>'
             f'<tspan x="{W-32}" text-anchor="end">%</tspan></text>')
    o.append(rule(y + 30))
    for i, (name, b, color) in enumerate(rows):
        yy = y + 54 + i * 28
        share = b / total
        w = max(3, BAR_W * share / (rows[0][1] / total))     # scale to the leader so bars read well
        t = 0.3 + i * 0.12
        o.append(f'<circle cx="38" cy="{yy-4.5}" r="5" fill="{color}"/>'
                 f'<text x="52" y="{yy}" font-size="14" fill="{P["strong"]}" font-weight="700">{esc(name)}</text>'
                 f'<text x="200" y="{yy}" font-size="13" fill="{P["dim"]}">{human(b)}</text>'
                 f'<rect x="{BAR_X}" y="{yy-12}" width="{BAR_W}" height="10" rx="5" fill="{P["cell"]}"/>'
                 f'<rect x="{BAR_X}" y="{yy-12}" width="0" height="10" rx="5" fill="{P["violet"] if i else P["deep"]}">'
                 f'<animate attributeName="width" to="{w:.1f}" begin="{t:.2f}s" dur=".9s" fill="freeze" '
                 f'calcMode="spline" keyTimes="0;1" keySplines=".2 .8 .2 1"/></rect>'
                 f'<text x="{W-32}" y="{yy}" font-size="13" text-anchor="end" fill="{P["strong"]}">'
                 f'{share*100:.1f}</text>')
    yy = y + 54 + len(rows) * 28 - 10
    o.append(rule(yy))
    o.append(f'<text y="{yy+24}" font-size="13" fill="{P["dim"]}"><tspan x="52" font-weight="700" '
             f'fill="{P["strong"]}">Total</tspan><tspan x="200">{human(total)}</tspan>'
             f'<tspan x="{BAR_X}">{len(langs)} languages</tspan></text>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    theme = theme_arg(sys.argv)
    if sys.argv[1] == "--demo":
        out, langs = sys.argv[2], demo()
    else:
        out, langs = sys.argv[2], fetch(sys.argv[1])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(render(langs, theme))
    print(f"wrote {out}: {len(langs)} languages")
