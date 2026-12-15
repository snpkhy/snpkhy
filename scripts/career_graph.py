#!/usr/bin/env python3
"""Draw the career timeline as `git log --graph --oneline` output (assets/career(-light).svg).

Run: python3 scripts/career_graph.py      Edit COMMITS below to update it.
"""
import hashlib
import os
import sys

from svgkit import asterisk, esc, font_css, palette, window

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

# newest first: (lane, refs, message, date). Lane 0 is main.
COMMITS = [
    (0, "HEAD -> main, tag: open-to-work", "merge inkitt: recommendations shipped", "Dec 2026"),
    (1, "covent", "ship AI features into uni.diamonds admin", "now"),
    (2, "", "galatea recs refactor in 1 day: -$3K/mo, +3% RPI", "Oct 2026"),
    (1, "", "join covent it: ai fullstack engineer", "Sep 2026"),
    (2, "", "join inkitt: recommendations (go, python, ts)", "Aug 2026"),
    (0, "", "merge obrio: 50+ production funnels", "Aug 2026"),
    (1, "", "funnels 8h -> 2h with code + AI", "2026"),
    (1, "", "join obrio by genesis: techops", "Aug 2025"),
    (0, "", "merge i.c.e.: real-time video at scale", "Aug 2025"),
    (1, "", "latency ~1 min -> ~3s", "2025"),
    (1, "", "20 -> 100 cameras per instance", "2024"),
    (1, "", "join i.c.e.: product engineer", "May 2024"),
    (0, "tag: silver", "kyiv regional 2024: 2nd place", "2024"),
    (0, "tag: gold", "softserve 2023: 1st place", "2023"),
    (0, "", "init: c/c++, rendering, first lines of code", ""),
]
# edges between rows: (from_row, to_row) using each row's lane; first row is the child (newer).
EDGES = [
    (0, 5), (5, 8), (8, 12), (12, 13), (13, 14),          # main
    (11, 12), (10, 11), (9, 10), (8, 9),                  # i.c.e branch: fork from 12, merge at 8
    (7, 8), (6, 7), (5, 6),                               # obrio: fork from 8, merge at 5
    (4, 5), (2, 4), (0, 2),                               # inkitt: fork from 5, merge at 0
    (3, 5), (1, 3),                                       # covent: fork from 5, still open
]
OPEN = [1]                                                # rows whose branch keeps going up

W = 900
ROW, TOP = 22, 76
LANE_X0, LANE_DX = 44, 22
TEXT_X = 130
FS, CW = 13, 13 * 0.6


def lane_x(l):
    return LANE_X0 + l * LANE_DX


def row_y(r):
    return TOP + r * ROW


def render(theme):
    P = palette(theme)
    lane_col = (P["violet"], P["orange"], P["green"])
    H = TOP + len(COMMITS) * ROW + 18
    t0, dt = 0.3, 0.11
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
           f'aria-label="Career as a git graph: I.C.E., OBRIO by Genesis, Inkitt and Covent IT">',
           '<title>Career as git log --graph</title>',
           f'<style>{font_css()}</style>',
           window(W, H, P, title="vlad@kyiv — ~/career — git log --graph --oneline --all", glow_cx=".9")]

    # edges first (under the dots), drawn in as their child row appears
    for a, b in EDGES:
        la, lb = COMMITS[a][0], COMMITS[b][0]
        x1, y1, x2, y2 = lane_x(la), row_y(a), lane_x(lb), row_y(b)
        lane = la if la != 0 else lb
        col = lane_col[min(lane, 2)]
        if la == lb:
            d = f"M{x1},{y1} L{x2},{y2}"
        elif la == 0:  # merge: branch (newer) is on main, older on lane -> curve out of main
            d = f"M{x1},{y1} C{x1},{y1 + ROW * .8} {x2},{y1 + ROW * .2} {x2},{min(y1 + ROW, y2)} L{x2},{y2}"
        else:          # fork: newer commit on a lane, parent on main
            d = f"M{x1},{y1} L{x1},{max(y2 - ROW, y1)} C{x1},{y2 - ROW * .2} {x2},{y2 - ROW * .8} {x2},{y2}"
        length = abs(y2 - y1) + abs(x2 - x1) + 10
        t = t0 + b * dt
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="2.2" stroke-linecap="round" '
                   f'stroke-dasharray="{length:.0f}" stroke-dashoffset="{length:.0f}">'
                   f'<animate attributeName="stroke-dashoffset" to="0" begin="{t:.2f}s" dur=".35s" fill="freeze"/>'
                   f'</path>')
    for r in OPEN:  # ongoing branch: dashed line continuing upward
        l = COMMITS[r][0]
        out.append(f'<path d="M{lane_x(l)},{row_y(r)} V{row_y(0) - 14}" stroke="{lane_col[l]}" stroke-width="2.2" '
                   f'stroke-dasharray="2 4" stroke-linecap="round" opacity="0">'
                   f'<animate attributeName="opacity" to="1" begin="{t0 + len(COMMITS) * dt:.2f}s" dur=".4s" '
                   f'fill="freeze"/></path>')

    for r, (lane, refs, msg, date) in enumerate(COMMITS):
        x, y = lane_x(lane), row_y(r)
        t = t0 + r * dt
        col = lane_col[min(lane, 2)]
        h = hashlib.md5(msg.encode()).hexdigest()[:7]
        dot = (f'<circle cx="{x}" cy="{y}" r="5" fill="{P["bg0"]}" stroke="{col}" stroke-width="2.4"/>'
               if lane == 0 and r in (0, 5, 8) else f'<circle cx="{x}" cy="{y}" r="4.5" fill="{col}"/>')
        parts = [f'<tspan fill="{P["orange"]}">{h}</tspan> ']
        if refs:
            bits = []
            for ref in refs.split(", "):
                if ref.startswith("HEAD"):
                    bits.append(f'<tspan fill="{P["lav"]}" font-weight="700">HEAD -&gt; </tspan>'
                                f'<tspan fill="{P["green"]}" font-weight="700">{esc(ref[8:])}</tspan>')
                elif ref.startswith("tag:"):
                    bits.append(f'<tspan fill="{P["violet"]}" font-weight="700">{esc(ref)}</tspan>')
                else:
                    bits.append(f'<tspan fill="{P["orange2"]}" font-weight="700">{esc(ref)}</tspan>')
            parts.append(f'<tspan fill="{P["dim"]}">(</tspan>' + f'<tspan fill="{P["dim"]}">, </tspan>'.join(bits)
                         + f'<tspan fill="{P["dim"]}">)</tspan> ')
        strong = msg.startswith(("merge", "galatea", "funnels", "latency", "20 ->", "softserve", "kyiv"))
        parts.append(f'<tspan fill="{P["strong"] if strong else P["dim"]}">{esc(msg)}</tspan>')
        line = (f'<text x="{TEXT_X}" y="{y + 4.5}" font-size="{FS}">{"".join(parts)}</text>'
                f'<text x="{W - 32}" y="{y + 4.5}" font-size="12" text-anchor="end" fill="{P["faint"]}">'
                f'{esc(date)}</text>')
        out.append(f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{t:.2f}s" dur=".2s" '
                   f'fill="freeze"/>{dot}{line}</g>')

    # live marker on the ongoing branch + HEAD pulse
    lx, ly = lane_x(COMMITS[1][0]), row_y(1)
    end = t0 + len(COMMITS) * dt
    out.append(f'<g opacity="0" transform="translate({lx} {ly})"><animate attributeName="opacity" to="1" '
               f'begin="{end:.2f}s" dur=".3s" fill="freeze"/>{asterisk(P["orange"], 6.5)}</g>')
    hx, hy = lane_x(0), row_y(0)
    out.append(f'<circle cx="{hx}" cy="{hy}" r="5" fill="none" stroke="{P["violet"]}" stroke-width="1.5" opacity="0">'
               f'<animate attributeName="r" values="5;14" dur="2s" begin="{end:.2f}s" repeatCount="indefinite"/>'
               f'<animate attributeName="opacity" values=".9;0" dur="2s" begin="{end:.2f}s" repeatCount="indefinite"/>'
               f'</circle>')
    out.append("</svg>")
    return "".join(out)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for theme in ("dark", "light"):
        suffix = "" if theme == "dark" else "-light"
        with open(os.path.join(OUT, f"career{suffix}.svg"), "w") as f:
            f.write(render(theme))
    print("wrote career.svg, career-light.svg")
