#!/usr/bin/env python3
""""Now shipping" card: the latest commit in each of the most recently pushed public repos.

Usage:
  GH_TOKEN=... python3 scripts/now_card.py <login> <out.svg> [--theme light]
  python3 scripts/now_card.py --demo <out.svg> [--theme light]
"""
import datetime as dt
import os
import sys

from svgkit import asterisk, esc, font_css, graphql, palette, theme_arg, window

QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(first: 8, orderBy: {field: PUSHED_AT, direction: DESC}, privacy: PUBLIC, isFork: false,
                 ownerAffiliations: [OWNER, COLLABORATOR, ORGANIZATION_MEMBER]) {
      nodes {
        name
        primaryLanguage { name }
        defaultBranchRef { target { ... on Commit {
          history(first: 1) { nodes { messageHeadline committedDate } }
        } } }
      }
    }
  }
}"""

W, ROWS = 900, 3


def fetch(login):
    nodes = graphql(QUERY, {"login": login})["user"]["repositories"]["nodes"]
    out = []
    for n in nodes:
        try:
            c = n["defaultBranchRef"]["target"]["history"]["nodes"][0]
        except (TypeError, KeyError, IndexError):
            continue
        if n["name"].lower() == login.lower():          # skip the profile repo itself
            continue
        out.append((n["name"], (n["primaryLanguage"] or {}).get("name", ""), c["messageHeadline"],
                    dt.datetime.fromisoformat(c["committedDate"].replace("Z", "+00:00"))))
    return out[:ROWS]


def demo():
    now = dt.datetime.now(dt.timezone.utc)
    return [("medboard", "TypeScript", "add vacancy filters and salary ranges", now - dt.timedelta(hours=3)),
            ("med-materials-bot", "TypeScript", "search by subject in the Telegram bot", now - dt.timedelta(days=1)),
            ("social_network", "TypeScript", "websocket presence + typing indicators", now - dt.timedelta(days=4))]


def ago(t):
    s = (dt.datetime.now(dt.timezone.utc) - t).total_seconds()
    if s < 3600:
        return f"{max(1, int(s // 60))}m ago"
    if s < 86400:
        return f"{int(s // 3600)}h ago"
    if s < 86400 * 30:
        d = int(s // 86400)
        return "yesterday" if d == 1 else f"{d}d ago"
    return t.strftime("%b %-d")


def clip(s, n):
    return s if len(s) <= n else s[:n - 1] + "…"


def render(rows, theme):
    P = palette(theme)
    H = 92 + 30 * len(rows) + 16
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
         f'aria-label="Latest commits: {esc("; ".join(f"{r[0]}: {r[2]}" for r in rows))}">',
         '<title>What I\'m shipping right now</title>', f'<style>{font_css()}</style>',
         window(W, H, P, title="vlad@kyiv — ~ — claude /now")]
    y = 82
    o.append(f'<path d="M33.6 {y-11.5}L39 {y-6}L33.6 {y-.5}" fill="none" stroke="{P["violet"]}" stroke-width="2.2" '
             f'stroke-linecap="round" stroke-linejoin="round"/>'
             f'<text x="52" y="{y}" font-size="15" fill="{P["strong"]}">what am I shipping right now?</text>')
    for i, (repo, lang, msg, when) in enumerate(rows):
        y = 118 + i * 30
        t = 0.4 + i * 0.25
        mark = (f'<g transform="translate(38 {y-5})">{asterisk(P["orange"], 5.5)}</g>' if i == 0 else
                f'<circle cx="38" cy="{y-5}" r="4.5" fill="{P["green"]}"/>')
        o.append(f'<g opacity="0"><animate attributeName="opacity" to="1" begin="{t:.2f}s" dur=".3s" fill="freeze"/>'
                 f'<animateTransform attributeName="transform" type="translate" from="0 4" to="0 0" begin="{t:.2f}s" '
                 f'dur=".3s" fill="freeze"/>{mark}'
                 f'<text x="52" y="{y}" font-size="14"><tspan fill="{P["lav"]}" font-weight="700">{esc(clip(repo, 22))}'
                 f'</tspan><tspan fill="{P["faint"]}">  ·  </tspan><tspan fill="{P["strong"]}">'
                 f'{esc(clip(msg, 56))}</tspan></text>'
                 f'<text x="{W-32}" y="{y}" font-size="12" text-anchor="end" fill="{P["faint"]}">'
                 f'{esc(lang)}{"  ·  " if lang else ""}{esc(ago(when))}</text></g>')
    o.append("</svg>")
    return "".join(o)


if __name__ == "__main__":
    theme = theme_arg(sys.argv)
    if sys.argv[1] == "--demo":
        out, rows = sys.argv[2], demo()
    else:
        out, rows = sys.argv[2], fetch(sys.argv[1])
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as f:
        f.write(render(rows, theme))
    print(f"wrote {out}: {len(rows)} repos")
