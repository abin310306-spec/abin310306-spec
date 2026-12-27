"""Draws the README images. Standard library only.

  python tools/build.py         fixed panels into assets/, daily panels into dist/
  python tools/build.py --live  only the daily panels (stats and calendar)

Numbers come from GitHub's public pages. If a request fails the script stops
and the images already published stay as they are.
"""
import base64, datetime as dt, html, json, math, os, re, sys, urllib.request
from pathlib import Path

USER = "abin310306-spec"
HERE = Path(__file__).parent
LIVE = "--live" in sys.argv
OUT = HERE.parent / "assets"

BG, EDGE, EMPTY = "#060812", "#182046", "#111735"
INK, SOFT, HOT = "#eef1ff", "#aeb7d6", "#6f86ff"
RAMP = ["#0d1440", "#18257a", "#2636b8", "#4058f5", "#8196ff", "#dbe1ff"]
CW = 0.6  # character width of the font, in em

FONT = "".join(
    f"@font-face{{font-family:M;font-weight:{w};src:url(data:font/woff2;base64,"
    f"{base64.b64encode((HERE / f'font/MartianMono-{w}.woff2').read_bytes()).decode()})}}"
    for w in (400, 700))
# Panels build once and stay. After that only light moves (.w .l .b), so nothing ever disappears.
CSS = """text{font-family:M,ui-monospace,Menlo,Consolas,monospace}
.p{animation:p .5s cubic-bezier(.16,1,.3,1) backwards;transform-box:fill-box;transform-origin:center}
.d{animation:d .55s cubic-bezier(.16,1,.3,1) backwards}
.s{animation:s .6s cubic-bezier(.16,1,.3,1) backwards}
.g{animation:g 1.1s ease-out backwards;transform-origin:0 0}
.w{animation:w 6s ease-out infinite}
.l{opacity:0;animation:l 4.5s ease-in-out infinite}
.b{animation:b 2.2s ease-in-out infinite}
@keyframes p{from{opacity:0;transform:scale(.2)}}
@keyframes d{from{opacity:0;transform:translateY(-26px)}}
@keyframes s{from{opacity:0;transform:translateX(-14px)}}
@keyframes g{from{transform:scaleY(0)}}
@keyframes w{6%{fill:#dbe1ff}16%{fill:#4058f5}}
@keyframes l{12%{opacity:.75}34%{opacity:0}}
@keyframes b{50%{fill:#dbe1ff}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}"""


def esc(s): return html.escape(str(s))
def delay(s): return f' style="animation-delay:{s:.2f}s"'
def sq(x, y, s, fill, extra=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{s:g}" height="{s:g}" rx="{s * .14:.1f}" fill="{fill}"{extra}/>'
def text(x, y, s, size=13, fill=INK, bold=False, end=False, mid=False, extra=""):
    a = ' text-anchor="end"' if end else ' text-anchor="middle"' if mid else ""
    b = ' font-weight="700"' if bold else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}"{b}{a}{extra}>{esc(s)}</text>'


def wrap(s, width, size):
    room, lines = int(width / (size * CW)), [""]
    for word in s.split():
        if len(lines[-1]) + len(word) + 1 > room and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = (lines[-1] + " " + word).strip()
    return lines


def save(name, w, h, label, body, gap=0):  # gap: empty strip below, so stacked cards do not touch
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h + gap}" width="{w}" height="{h + gap}" role="img" aria-label="{esc(label)}">'
        f"<style>{FONT}{CSS}</style>"
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="{BG}" stroke="{EDGE}"/>{body}</svg>\n',
        encoding="utf-8", newline="\n")


def title(x, y, name, hint=""):
    out = sq(x, y - 11, 12, HOT) + text(x + 22, y, name, 17, INK, True)
    return out + (text(x + 22 + len(name) * 17 * CW + 14, y, hint, 13, SOFT) if hint else "")


# ---------- header ----------
GLYPH = {
    "R": ["1111.", "1...1", "1...1", "1111.", "1.1..", "1..1.", "1...1"],
    "A": [".111.", "1...1", "1...1", "11111", "1...1", "1...1", "1...1"],
    "F": ["11111", "1....", "1....", "1111.", "1....", "1....", "1...."],
    "S": [".1111", "1....", "1....", ".111.", "....1", "....1", "1111."],
    "N": ["1...1", "11..1", "11..1", "1.1.1", "1..11", "1..11", "1...1"],
}


def face(x0, y0, pitch):
    """Rows of dashed lines: one dash is one square, so 2,400 squares stay small."""
    rows = json.loads((HERE / "face.json").read_text())
    n, cell, bands = len(rows), pitch * .84, {}
    for y, row in enumerate(rows):
        for m in re.finditer(r"(\d)\1*", row):
            band = int((n - y) / 5)  # builds from the shoulders up
            bands.setdefault(band, {}).setdefault(m[1], []).append(
                f"M{m.start() * pitch:g} {y * pitch + cell / 2:.2f}h{len(m[0]) * pitch - .01:g}")
    out = ""
    for band, shades in sorted(bands.items()):
        out += f'<g class="d"{delay(.05 + band * .09)}>' + "".join(
            f'<path stroke="{RAMP[int(s)]}" d="{"".join(d)}"/>' for s, d in sorted(shades.items())) + "</g>"
    return (f'<g transform="translate({x0:g} {y0:g})" fill="none" stroke-width="{cell:g}" '
            f'stroke-dasharray="{cell:g} {pitch - cell:g}">{out}</g>')


def word(x0, y0, pitch, s):
    out, col = "", 0
    for ch in s:
        for cx in range(5):
            cells = "".join(sq(x0 + (col + cx) * pitch, y0 + cy * pitch, pitch * .88, RAMP[3],
                               f' class="w"{delay(1.9 + (col + cx) * .035 + cy * .02)}')
                            for cy in range(7) if GLYPH[ch][cy][cx] == "1")
            out += f'<g class="p"{delay(.5 + (col + cx) * .03)}>{cells}</g>'
        col += 6
    return out


def header():
    label = "Ahmad Rafsan Maynarazbin, data analyst and UI/UX designer, Jakarta. Portrait and name drawn in blue squares."
    line = "I turn trade statistics and shopping data into pages you can scan in a minute."
    def words(x, y, w, size):
        out = ""
        for i, l in enumerate(wrap(line, w, size)):
            out += text(x, y + i * size * 1.6, l, size, INK, True, extra=f' class="s"{delay(1.2 + i * .1)}')
        y += (i + 1) * size * 1.6 + 8
        for i, l in enumerate(["Data analyst, UI/UX designer", "Jakarta, Indonesia"]):
            out += f'<g class="s"{delay(1.5 + i * .1)}>{sq(x, y - 9 + i * 23, 9, HOT)}{text(x + 18, y + i * 23, l, 13, SOFT)}</g>'
        return out
    save("header", 860, 312, label, face(28, 27.5, 4.45) + word(342, 52, 13.9, "RAFSAN") + words(342, 192, 486, 16))
    save("header-narrow", 420, 566, label, face(66, 22, 4.5) + word(27, 334, 10.45, "RAFSAN") + words(27, 442, 370, 15))


# ---------- about ----------
LOG = [  # real commits, hash as it appears in each repository
    ("0178af6", "unseen-library: 509 ideas, each with its source", "Dec 2026"),
    ("370cd20", "kafe-umkm-dashboard: orders reach the cashier live", "Dec 2026"),
    ("51d5de6", "online-shopping-dashboard: why shoppers leave", "Dec 2026"),
    ("023bb68", "comtrade-dashboard-skill: UN trade data to dashboard", "Dec 2026"),
    ("4877d48", "indonesia-export-analysis: first dashboard in R", "Dec 2026"),
]


def about():
    head, root = "open to data analyst and UI/UX design internships", "Information Science, UPN Veteran Jakarta"
    label = f"About, written as a git log. Now: {head}. " + " ".join(f"{m}." for _, m, _ in LOG) + f" Since 2024: {root}."
    n = len(LOG) + 2
    for name, w, x, step in (("about", 860, 28, 32), ("about-narrow", 420, 22, 68)):
        slim, top = w < 500, 82
        out = title(x, 42, "about", "git log --graph")
        out += f'<path class="g" style="transform-origin:0 {top}px" d="M{x + 6} {top}V{top + (n - 1) * step}" stroke="{RAMP[2]}" stroke-width="2"/>'
        rows = [("HEAD -> main", head, "now")] + LOG + [("root", root, "2024")]
        for i, (h, msg, when) in enumerate(rows):
            y, g = top + i * step, ""
            hot = i == 0
            g += (f'<rect x="{x + .5}" y="{y - 5.5}" width="11" height="11" rx="2" fill="{BG}" stroke="{HOT}" stroke-width="2"/>'
                  if hot else sq(x + 1, y - 5, 10, RAMP[3]))
            tx = x + 28
            g += text(tx, y + 5, h, 13, HOT if hot else SOFT)
            if slim:
                g += text(w - x, y + 5, when, 12, SOFT, end=True)
                repo, _, rest = msg.partition(": ")
                parts = [msg] if not rest else [repo, rest]
                parts = wrap(msg, w - x - tx, 12.5) if not rest else parts
                # repo name and note share the two lines under the hash
                g += "".join(text(tx, y + 23 + j * 17, p, 12.5, INK, True) for j, p in enumerate(parts))
            else:
                g += text(tx + (len(h) + 2) * 13 * CW, y + 5, msg, 13, INK, True) + text(w - x, y + 5, when, 12, SOFT, end=True)
            out += f'<g class="s"{delay(.25 + i * .12)}>{g}</g>'
        save(name, w, top + (n - 1) * step + (56 if slim else 34), label, out)


# ---------- stack ----------
# Icon paths: Simple Icons (CC0). Font: Martian Mono, subset (OFL, see font/OFL.txt).
STACK = [("r", "R"), ("python", "Python"), ("javascript", "JavaScript"), ("typescript", "TypeScript"), ("react", "React"),
         ("vite", "Vite"), ("html5", "HTML"), ("css", "CSS"), ("tailwindcss", "Tailwind"), ("supabase", "Supabase"),
         ("threedotjs", "three.js"), ("figma", "Figma"), ("git", "Git"), ("nodedotjs", "Node.js")]


def stack():
    icons = json.loads((HERE / "icons.json").read_text())
    label = "Tools used in these repositories: " + ", ".join(n for _, n in STACK) + "."
    for name, w, x, cols, tile in (("stack", 860, 28, 7, 52), ("stack-narrow", 420, 22, 4, 52)):
        out, step = title(x, 42, "stack", "used in the repos below" if w > 500 else "used below"), (w - 2 * x) / cols
        for i, (key, n) in enumerate(STACK):
            cx, y = x + step * (i % cols + .5), 70 + i // cols * 96
            k = 26 / 24
            out += (f'<g class="p"{delay(.2 + i * .05)}>{sq(cx - tile / 2, y, tile, RAMP[0])}'
                    f'<path transform="translate({cx - 13:.1f} {y + 13}) scale({k:.3f})" fill="{RAMP[4]}" d="{icons[key]}"/></g>'
                    + text(cx, y + 73, n, 12, SOFT, mid=True))
        save(name, w, 70 + math.ceil(len(STACK) / cols) * 96 + 4, label, out)


# ---------- live data ----------
def get(url, as_json=False):
    head = {"User-Agent": "readme-builder"}
    if as_json and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r:
        body = r.read().decode("utf-8")
    return json.loads(body) if as_json else body


def calendar():
    page = get(f"https://github.com/users/{USER}/contributions")
    tips = dict(re.findall(r'<tool-tip[^>]*\bfor="([\w-]+)"[^>]*>([^<]*)', page))
    days = []
    for cell in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", page):
        date, cid, level = (re.search(rf'\b{a}="([^"]+)"', cell)[1] for a in ("data-date", "id", "data-level"))
        m = re.match(r"([\d,]+) contribution", tips[cid])
        days.append((dt.date.fromisoformat(date), int(m[1].replace(",", "")) if m else 0, int(level)))
    if len(days) < 360:
        sys.exit("Contribution calendar looks different than expected; keeping the old images.")
    return sorted(days)


def languages(repos):
    total = {}
    for r in repos:
        for lang, size in get(r["languages_url"], True).items():
            if lang != "HTML":  # bundled single-file pages would drown out everything else
                total[lang] = total.get(lang, 0) + size
    top = sorted(total.items(), key=lambda t: -t[1])[:5]
    whole = sum(total.values())
    return [(n, s / whole * 100) for n, s in top]


def longest(days):
    best = run = []
    for d in days:
        run = run + [d] if d[1] else []
        if len(run) > len(best): best = run
    return best


def stats(days, repos, langs):
    year = sum(d[1] for d in days)
    bars = [(year, "contributions", "contribs"), (sum(1 for d in days if d[1]), "active days", "days"),
            (max(d[1] for d in days), "best day", "best day"), (len(repos), "public repos", "repos")]
    colours = [RAMP[3], "#eef1ff", RAMP[4], RAMP[2], "#626c93"]
    label = ("In the last year: " + ", ".join(f"{v} {n}" for v, n, _ in bars) + ". Languages by code size, HTML left out: "
             + ", ".join(f"{n} {p:.0f}%" for n, p in langs) + ".")
    cells = []
    for i, (_, p) in enumerate(langs): cells += [i] * max(1, round(p))
    cells = (cells + [len(langs) - 1] * 100)[:100]

    def draw_bars(x, base, step, bw, short):
        out = ""
        for i, (v, n, s) in enumerate(bars):
            blocks, bx = max(1, round(1 + math.log10(max(v, 1)) * 4.4)), x + i * step
            for b in range(blocks):
                c = RAMP[4] if b == blocks - 1 else RAMP[3] if b >= blocks / 2 else RAMP[2]
                out += f'<rect class="d"{delay(.2 + i * .08 + b * .05)} x="{bx:g}" y="{base - (b + 1) * 11:g}" width="{bw}" height="9.5" rx="1.5" fill="{c}"/>'
            out += text(bx + bw / 2, base - blocks * 11 - 8, f"{v:,}", 17, INK, True, mid=True)
            out += text(bx + bw / 2, base + 22, s if short else n, 12, SOFT, mid=True)
        return out

    def draw_langs(x, y, lx):
        out = ""
        for r in range(10):
            out += f'<g class="p"{delay(.3 + r * .06)}>' + "".join(
                sq(x + c * 15.6, y + r * 15.6, 13.6, colours[cells[r * 10 + c]]) for c in range(10)) + "</g>"
        for i, (n, p) in enumerate(langs):
            out += sq(lx, y + 1 + i * 27, 11, colours[i]) + text(lx + 20, y + 11 + i * 27, n, 13, INK, True)
            out += text(lx + 158, y + 11 + i * 27, f"{p:.0f}%", 13, SOFT, end=True)
        return out

    save("stats", 860, 276, label,
         title(28, 42, "stats", "last year, log scale") + draw_bars(36, 220, 112, 74, False)
         + title(500, 42, "languages", "by size, no HTML") + draw_langs(500, 72, 674))
    save("stats-narrow", 420, 512, label,
         title(22, 42, "stats", "last year, log scale") + draw_bars(26, 204, 98, 74, True)
         + title(22, 282, "languages", "by size, no HTML") + draw_langs(22, 312, 208))


def streak(days):
    total, best = sum(d[1] for d in days), longest(days)
    lit = {d[0] for d in best}
    span = f"{best[0][0]:%b} {best[0][0].day} to {best[-1][0]:%b} {best[-1][0].day}" if best else ""
    unit = "day" if len(best) == 1 else "days"
    label = f"Contribution calendar: {total} contributions in the last year. Longest streak {len(best)} {unit}, {span}."
    shade = [EMPTY, RAMP[1], RAMP[2], RAMP[3], RAMP[4]]
    first = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)
    weeks = (days[-1][0] - first).days // 7 + 1

    def draw(x, y, pitch, show):
        out, skip, seen, cols, active = "", weeks - show, None, {}, ""
        for date, count, level in days:
            wk, dow = (date - first).days // 7 - skip, (date.weekday() + 1) % 7
            if wk < 0: continue
            if date.month != seen and (date.day <= 7) and wk < show - 2:
                out += text(x + wk * pitch, y - 9, f"{date:%b}", 11, SOFT)
            seen = date.month
            ring = f' stroke="{RAMP[5]}" stroke-width="1.5"' if date in lit else ""
            if count: ring += f' class="b"{delay(1.6 + (wk + dow * 3) % 7 * .3)}'  # active days keep glowing
            cols.setdefault(wk, []).append(sq(x + wk * pitch, y + dow * pitch, pitch * .84, EMPTY))
            if count:
                active += f'<g class="p"{delay(.1 + wk / show * 1.3)}>{sq(x + wk * pitch, y + dow * pitch, pitch * .84, shade[level], ring)}</g>'
        for wk, c in cols.items(): out += f'<g class="p"{delay(.1 + wk / show * 1.3)}>{"".join(c)}</g>'
        cell = pitch * .84
        for wk, c in cols.items():  # a band of light crosses the year; dashes line up with the squares
            top = y + (7 - len(c) if wk == 0 else 0) * pitch
            out += (f'<path class="l"{delay(1.6 + wk / show * 3)} d="M{x + wk * pitch + cell / 2:g} {top:g}v{len(c) * pitch - .01:g}" '
                    f'stroke="{RAMP[2]}" stroke-width="{cell:g}" stroke-dasharray="{cell:g} {pitch - cell:g}"/>')
        out += active  # on top, so the light never dims a real contribution
        for d, n in ((1, "Mon"), (3, "Wed"), (5, "Fri")): out += text(x - 10, y + (d + .75) * pitch, n, 11, SOFT, end=True)
        return out

    def note(x, y, big, small): return text(x, y, big, 17, HOT, True) + text(x, y + 18, small, 11.5, SOFT)

    save("streak", 860, 232, label, title(28, 42, "streak", "one square is one day") + draw(66, 94, 14.4, weeks)
         + text(832, 42, f"{total:,} in the last year", 13, HOT, True, end=True)
         + text(832, 214, f"longest streak: {len(best)} {unit}, {span}", 12, SOFT, end=True))
    save("streak-narrow", 420, 282, label, title(22, 42, "streak", "last 24 weeks") + draw(60, 94, 14.1, 24)
         + note(22, 232, f"{total:,}", "in the last year") + note(188, 232, f"{len(best)} {unit}", f"longest, {span}"))


# ---------- projects ----------
PROJECTS = [
    ("comtrade-dashboard-skill", "An agent skill that turns UN trade data for one country into an analysis and a dashboard.", "R, JavaScript"),
    ("online-shopping-dashboard", "Why shoppers leave without buying, from 12,330 sessions of one online store.", "R"),
    ("unseen-library", "Type one word, get five nearby ideas and one unexpected one, each with a source.", "React, Python"),
    ("kafe-umkm-dashboard", "Menu, cashier and owner screens for a cafe. Unofficial concept, simulated data.", "TypeScript"),
    ("ruang-sebelah", "A local 3D office that shows what your Claude Code agents are doing.", "three.js"),
    ("indonesia-export-analysis", "Indonesia's exports, 2019 to 2023, analysed in R from UN Comtrade.", "R, JavaScript"),
]


def projects():
    for name, w, x in (("projects", 860, 28), ("projects-narrow", 420, 22)):
        save(name, w, 64, "Projects", title(x, 39, "projects", "gh repo list"))
    for repo, desc, lang in PROJECTS:
        out = sq(24, 26, 12, HOT) + text(46, 37, repo, 14.5, INK, True)
        out += "".join(text(24, 68 + j * 20, l, 12.5, SOFT, extra=f' class="s"{delay(.2 + j * .1)}') for j, l in enumerate(wrap(desc, 372, 12.5)))
        out += text(24, 144, lang, 12.5, HOT)
        out += "".join(sq(354 + j * 11, 135, 9, RAMP[j + 1], f' class="p"{delay(.4 + j * .08)}') for j in range(4))
        save(f"repo-{repo}", 420, 166, f"{repo}. {desc} {lang}.", out, gap=5)


def links():
    for name, s in (("portfolio", "rafsan.online"), ("video", "video work")):
        save(f"link-{name}", 206, 58, s, sq(22, 23, 12, HOT) + text(46, 34.5, s, 14.5, INK, True), gap=5)
    label = "git push origin main. Thanks for stopping by."
    for name, w, x in (("push", 860, 28), ("push-narrow", 420, 22)):
        n = 40 if w > 500 else 19
        p = (w - 2 * x) / n
        out = text(x, 40, "$ git push origin main", 14.5, INK, True)
        out += "".join(sq(x + i * p, 58, p * .84, RAMP[1 + min(3, i * 4 // n)], f' class="p"{delay(.3 + i * .03)}') for i in range(n))
        out += "".join(sq(x + i * p, 58, p * .84, RAMP[5], f' class="l"{delay(1.8 + i / n * 3)}') for i in range(n))
        out += text(x, 58 + p + 24, "main -> main. Thanks for stopping by.", 13, SOFT)
        save(name, w, round(58 + p + 46), label, out)


if not LIVE:
    header(); about(); stack(); projects(); links()
OUT = HERE.parent / "dist"
days = calendar()
repos = [r for r in get(f"https://api.github.com/users/{USER}/repos?per_page=100", True) if not r["fork"]]
langs = languages(repos)
stats(days, repos, langs); streak(days)
print(sum(d[1] for d in days), "contributions,", len(repos), "repos,", [(n, round(p)) for n, p in langs])
