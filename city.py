"""Render a GitHub contribution calendar as a glass city (animated SVG)."""
import json, math, os, random, sys, urllib.request
from datetime import date, timedelta

USER = os.getenv("GH_USER", "FaizanKhan2910")
TW, TH, MAX_H = 14, 7, 135          # tile half-width, half-height, tallest tower
W, H, OX, OY = 900, 640, 135, 175

def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
           weeks{contributionDays{date contributionCount weekday}}}}}}"""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"})
    data = json.load(urllib.request.urlopen(req))
    if "errors" in data:
        sys.exit(data["errors"])
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[(d["weekday"], d["contributionCount"], d["date"]) for d in w["contributionDays"]]
            for w in cal["weeks"]]

def demo():
    random.seed(7)
    start = date.today() - timedelta(days=364)
    weeks = {}
    for i in range(365):
        d = start + timedelta(i)
        wd = (d.weekday() + 1) % 7
        n = 0 if random.random() < .3 else int(random.expovariate(1 / 4)) + 1
        weeks.setdefault((i + (start.weekday() + 1) % 7) // 7, []).append((wd, n, d.isoformat()))
    return list(weeks.values())

def stats(weeks):
    counts = [n for w in weeks for _, n, _ in w]
    longest = run = 0
    for n in counts:
        run = run + 1 if n else 0
        longest = max(longest, run)
    cur = 0
    tail = counts if counts[-1] else counts[:-1]   # today may still be empty
    for n in reversed(tail):
        if not n:
            break
        cur += 1
    return sum(counts), cur, longest

def poly(pts, fill, extra="", tooltip=None):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    title = f"<title>{tooltip}</title>" if tooltip else ""
    return f'<polygon points="{p}" fill="{fill}" {extra}>{title}</polygon>'

def tower(x, y, h, lvl, tooltip=None):
    k = .82                                  # gap between buildings
    a, b = TW * k, TH * k
    top = [(x, y-b-h), (x+a, y-h), (x, y+b-h), (x-a, y-h)]
    left = [(x-a, y-h), (x, y+b-h), (x, y+b), (x-a, y)]
    right = [(x, y+b-h), (x+a, y-h), (x+a, y), (x, y+b)]
    edge = 'stroke="#fff" stroke-opacity=".35" stroke-width=".5"'
    s = (poly(left, f"url(#l{lvl})", edge, tooltip)
         + poly(right, f"url(#r{lvl})", edge, tooltip))
    z = 8
    while z < h - 4:                         # lit floors
        s += (f'<path d="M{x-a+2:.1f} {y-z+1:.1f}L{x-1.5:.1f} {y+b-z-1:.1f}'
              f'M{x+1.5:.1f} {y+b-z-1:.1f}L{x+a-2:.1f} {y-z+1:.1f}" '
              f'stroke="#e8f4ff" stroke-opacity=".28" stroke-width="1.6" stroke-dasharray="3 1.5"/>')
        z += 8
    s += poly(top, f"url(#t{lvl})", 'stroke="#fff" stroke-opacity=".75" stroke-width=".7"', tooltip)
    # reflection streak on the glass
    s += f'<path d="M{x-a*.65:.1f} {y-h+b*.55:.1f}v{h*.75:.1f}" stroke="#fff" stroke-opacity=".3"/>'
    return s

def render(weeks):
    peak = max((n for w in weeks for _, n, _ in w), default=1) or 1
    cells = sorted(((wi, wd, n, day) for wi, w in enumerate(weeks) for wd, n, day in w),
                   key=lambda c: (c[0] + c[1], c[0]))
    pos = lambda w, d: (OX + (w - d) * TW, OY + (w + d) * TH)
    # level: top, left, right
    colors = [("#7dd3fc", "#2563eb", "#1e3a8a"), ("#a5b4fc", "#4f46e5", "#312e81"),
              ("#d8b4fe", "#9333ea", "#581c87"), ("#fbcfe8", "#db2777", "#831843")]
    defs = ""
    for i, (t, l, r) in enumerate(colors):
        for key, c, o1, o2 in (("t", t, .95, .7), ("l", l, .85, .35), ("r", r, .9, .45)):
            defs += (f'<linearGradient id="{key}{i}" x1="0" y1="0" x2="0" y2="1">'
                     f'<stop stop-color="{c}" stop-opacity="{o1}"/>'
                     f'<stop offset="1" stop-color="{c}" stop-opacity="{o2}"/></linearGradient>')

    # floating glass slab under the city
    n_w, d = len(weeks), 14
    def corner(w, dd):
        return pos(w, dd)
    A, B, C, D = (corner(-1.2, -1.2), corner(n_w + .2, -1.2),
                  corner(n_w + .2, 7.2), corner(-1.2, 7.2))
    down = lambda p: (p[0], p[1] + d)
    edge = 'stroke="#c7d2fe" stroke-opacity=".35"'
    base = (poly([D, C, down(C), down(D)], "#312e81", f'fill-opacity=".55" {edge}')
            + poly([C, B, down(B), down(C)], "#1e1b4b", f'fill-opacity=".8" {edge}')
            + poly([A, B, C, D], "#a5b4fc", f'fill-opacity=".09" {edge}'))

    body = ""
    day_names = ("Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday")
    for wi, wd, n, day in cells:
        x, y = pos(wi, wd)
        day_name = day_names[wd]
        contribution_label = "contribution" if n == 1 else "contributions"
        readable_date = date.fromisoformat(day).strftime("%B %d, %Y")
        tooltip = f"{day_name}, {readable_date}: {n} {contribution_label}"
        tip = (f'<g class="tip" aria-hidden="true">'
               f'<rect x="430" y="82" width="430" height="40" rx="9" '
               f'fill="#0b1220" fill-opacity=".96" stroke="#7dd3fc" stroke-opacity=".8"/>'
               f'<text x="645" y="107" text-anchor="middle" font-size="14" '
               f'font-weight="700" fill="#f8fafc">{tooltip}</text></g>')
        if not n:
            k = .82
            shape = poly([(x, y-TH*k), (x+TW*k, y), (x, y+TH*k), (x-TW*k, y)], "#94a3b8",
                         'fill-opacity=".08" stroke="#cbd5e1" stroke-opacity=".16" stroke-width=".5"', tooltip)
            body += f'<g class="day" pointer-events="all" tabindex="0" role="img" aria-label="{tooltip}"><title>{tooltip}</title>{shape}{tip}</g>'
            continue
        ratio = math.sqrt(n / peak)          # sqrt keeps small days visible
        lvl = min(3, int(ratio * 4))
        body += (f'<g class="b day" pointer-events="all" tabindex="0" role="img" aria-label="{tooltip}" '
                 f'style="animation-delay:{(wi+wd)*.022:.2f}s">'
                 f'<title>{tooltip}</title>{tower(x, y, 6 + ratio * MAX_H, lvl, tooltip)}{tip}</g>')

    total, cur, longest = stats(weeks)
    panel = ""
    for i, (val, label) in enumerate([(total, "contributions, last 12 months"),
                                      (cur, "day current streak"),
                                      (longest, "day longest streak")]):
        x, y = 40, 420 + i * 62
        panel += (f'<rect x="{x}" y="{y}" width="200" height="52" rx="12" fill="#fff" fill-opacity=".05" '
                  f'stroke="#fff" stroke-opacity=".18"/>'
                  f'<text x="{x+14}" y="{y+25}" font-size="21" font-weight="700" fill="#f8fafc">{val:,}</text>'
                  f'<text x="{x+14}" y="{y+43}" font-size="11" fill="#a5b4fc">{label}</text>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Segoe UI,Helvetica,Arial,sans-serif">
<defs>{defs}
<radialGradient id="glow"><stop stop-color="#7c3aed" stop-opacity=".45"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient></defs>
<style>
.b{{animation:rise .9s cubic-bezier(.2,.8,.2,1) backwards}}
.day{{cursor:help;pointer-events:all}}
.tip{{opacity:0;visibility:hidden;pointer-events:none}}
.day:hover > .tip,.day:focus > .tip{{opacity:1;visibility:visible}}
.day:hover,.day:focus{{filter:brightness(1.3)}}
@keyframes rise{{from{{opacity:0;transform:translateY(-28px)}}}}
@media (prefers-reduced-motion:reduce){{.b{{animation:none}}}}
</style>
<rect width="{W}" height="{H}" rx="18" fill="#03040a"/>
<ellipse cx="470" cy="400" rx="430" ry="190" fill="url(#glow)"/>
<text x="40" y="52" font-size="24" font-weight="700" fill="#f8fafc">{USER}’s commit city</text>
<text x="40" y="74" font-size="13" fill="#94a3b8">Every tower is a day. Taller means more contributions. Hover a building for its day and count.</text>
{base}{body}{panel}
</svg>'''

if __name__ == "__main__":
    weeks = demo() if "--demo" in sys.argv else fetch()
    os.makedirs("assets", exist_ok=True)
    open("assets/city.svg", "w", encoding="utf-8").write(render(weeks))
