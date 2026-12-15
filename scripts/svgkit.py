"""Shared bits for the profile SVG generators: palettes, embedded font, small glyphs."""
import base64
import os

HERE = os.path.dirname(os.path.abspath(__file__))

DARK = dict(
    bg0="#1c1f3a", bg1="#14162b", border="#4a4d6b", rule="#2e3152", glow="#7c3aed", glow_op=".4",
    strong="#ffffff", dim="#8b8fb0", faint="#5d6185", violet="#a78bfa", lav="#c4b5fd", deep="#7c3aed",
    green="#86efac", orange="#e8956a", orange2="#f0b27a", orange3="#f7c9a6", cell="#23264a", grid="#2a2d4d",
    shimmer="#ffd9c2", flash="#ffffff", dot_fill="#1c1f3a",
    levels=("#3f327f", "#6d28d9", "#8b5cf6", "#c4b5fd"),
    lights=("#ff5f57", "#febc2e", "#28c840"),
)

LIGHT = dict(
    bg0="#ffffff", bg1="#f4f1ff", border="#d9d4f2", rule="#e7e3f8", glow="#a78bfa", glow_op=".18",
    strong="#1c1f3a", dim="#5b5f7e", faint="#9a9cb8", violet="#7c3aed", lav="#6d28d9", deep="#7c3aed",
    green="#15803d", orange="#d9622b", orange2="#e07b45", orange3="#e8955f", cell="#ebe8f7", grid="#e4e0f5",
    shimmer="#ffc7a8", flash="#1c1f3a", dot_fill="#ffffff",
    levels=("#d8ccfb", "#a78bfa", "#7c3aed", "#4c1d95"),
    lights=("#ff5f57", "#febc2e", "#28c840"),
)


def palette(theme):
    return LIGHT if theme == "light" else DARK


def theme_arg(argv):
    """Pop `--theme light|dark` from argv and return it (default dark)."""
    if "--theme" in argv:
        i = argv.index("--theme")
        theme = argv[i + 1]
        del argv[i:i + 2]
        return theme
    return "dark"


def font_css(family="JBM"):
    out = []
    for w in (400, 700):
        with open(os.path.join(HERE, "fonts", f"jbm-{w}.woff2"), "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        out.append(f"@font-face{{font-family:'{family}';font-weight:{w};"
                   f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
    return "".join(out) + (f"text{{font-family:'{family}','JetBrains Mono',ui-monospace,Menlo,Consolas,"
                           f"monospace;white-space:pre}}")


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def asterisk(color, size=5.5, dur=1.1):
    """Rotating 8-ray spinner centred on (0, 0), like Claude Code's thinking indicator."""
    rays = "".join(f'<line x1="0" y1="-{size}" x2="0" y2="{size}" transform="rotate({r})"/>'
                   for r in (0, 45, 90, 135))
    return (f'<g stroke="{color}" stroke-width="2" stroke-linecap="round"><g>{rays}'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="{dur}s" '
            f'repeatCount="indefinite"/></g></g>')


def window(w, h, P, title=None, glow_cx=".85"):
    """Terminal window chrome: background, glow, border and (optionally) a title bar."""
    s = (f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{P["bg0"]}"/>'
         f'<stop offset="1" stop-color="{P["bg1"]}"/></linearGradient>'
         f'<radialGradient id="glow" cx="{glow_cx}" cy=".2" r=".6"><stop offset="0" stop-color="{P["glow"]}"/>'
         f'<stop offset="1" stop-color="{P["glow"]}" stop-opacity="0"/></radialGradient></defs>'
         f'<rect width="{w}" height="{h}" rx="16" fill="url(#bg)"/>'
         f'<rect width="{w}" height="{h}" rx="16" fill="url(#glow)" opacity="{P["glow_op"]}"/>'
         f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="15.5" fill="none" stroke="{P["border"]}"/>')
    if title is not None:
        a, b, c = P["lights"]
        s += (f'<circle cx="28" cy="26" r="6" fill="{a}"/><circle cx="48" cy="26" r="6" fill="{b}"/>'
              f'<circle cx="68" cy="26" r="6" fill="{c}"/>'
              f'<text x="{w/2}" y="30" text-anchor="middle" font-size="12" fill="{P["dim"]}">{esc(title)}</text>'
              f'<line x1="0" y1="48" x2="{w}" y2="48" stroke="{P["rule"]}"/>')
    return s


def graphql(query, variables):
    """POST a GraphQL query to GitHub with GH_TOKEN/GITHUB_TOKEN; exit with a message on errors."""
    import json
    import sys
    import urllib.request
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]
