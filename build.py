"""README.md, свои карточки (assets/*.svg) и локальный стенд stand/<палитра>.html.

Запуск:  python build.py
- README.md и assets/ собираются из README.tpl.md в палитре PALETTE — это то, что уйдёт на GitHub;
- stand/ — все палитры сразу, чтобы сравнить глазами (в git не идёт).
Нужен авторизованный gh: карточки видят и приватные репозитории (только цифры, без названий).
README рендерит сам GitHub (POST /markdown) — ничего не публикуется.
Публичные github-readme-stats и activity-graph на Vercel отключены (DEPLOYMENT_PAUSED) — поэтому свои.
"""
import datetime
import html
import json
import pathlib
import re
import subprocess
import urllib.request

ROOT = pathlib.Path(__file__).parent
USER = "IbrohimBahodirov"
SKIP = {"Mustache", "Mako", "Batchfile"}  # шаблоны и обвязка, а не стек
CSS = "https://cdn.jsdelivr.net/npm/github-markdown-css@5.8.1/github-markdown-{}.css"
SIDEBAR = {  # предложение для настроек профиля, к README не относится
    "name": "Ibrohim Bahodirov",
    "bio": "AI Infrastructure Engineer · AI agents, Telegram bots, automation",
    "location": "Uzbekistan",
}
# head — градиент шапки capsule-render; запятые как %2C, иначе GitHub режет srcset
PALETTES = {
    "amber": {"name": "Графит и янтарь", "badge": "b45309",
              "dark": dict(bg="#0d1117", title="#fbbf24", text="#d6d3d1", muted="#a8a29e", grid="#30363d",
                           a="#f59e0b", b="#fde68a", head="0:0d1117%2C100:78350f", headfont="fde68a"),
              "light": dict(bg="#ffffff", title="#b45309", text="#44403c", muted="#78716c", grid="#e7e5e4",
                            a="#d97706", b="#92400e", head="0:fffbeb%2C100:fcd34d", headfont="78350f")},
    "nord": {"name": "Nord", "badge": "5e81ac",
             "dark": dict(bg="#2e3440", title="#88c0d0", text="#e5e9f0", muted="#9aa5ba", grid="#434c5e",
                          a="#88c0d0", b="#81a1c1", head="0:2e3440%2C100:5e81ac", headfont="eceff4"),
             "light": dict(bg="#eceff4", title="#5e81ac", text="#2e3440", muted="#4c566a", grid="#d8dee9",
                           a="#5e81ac", b="#81a1c1", head="0:eceff4%2C100:88c0d0", headfont="2e3440")},
    "emerald": {"name": "Изумруд", "badge": "047857",
                "dark": dict(bg="#0d1117", title="#34d399", text="#c9d1d9", muted="#8b949e", grid="#30363d",
                             a="#10b981", b="#6ee7b7", head="0:0d1117%2C100:064e3b", headfont="a7f3d0"),
                "light": dict(bg="#ffffff", title="#047857", text="#1f2328", muted="#59636e", grid="#d1d9e0",
                              a="#059669", b="#065f46", head="0:ecfdf5%2C100:6ee7b7", headfont="064e3b")},
    "mono": {"name": "Монохром + красный", "badge": "1f2328",
             "dark": dict(bg="#0d1117", title="#f0f6fc", text="#c9d1d9", muted="#8b949e", grid="#30363d",
                          a="#f43f5e", b="#e6edf3", head="0:0d1117%2C100:3d444d", headfont="f0f6fc"),
             "light": dict(bg="#ffffff", title="#1f2328", text="#1f2328", muted="#59636e", grid="#d1d9e0",
                           a="#e11d48", b="#1f2328", head="0:ffffff%2C100:d1d9e0", headfont="1f2328")},
}
PALETTE = "nord"  # палитра README.md (выбрал Ибрагим 07.12.2026)
SNK = "https://raw.githubusercontent.com/Platane/snk/output/github-contribution-grid-snake{}.svg"
FONT = "'Segoe UI',Ubuntu,'Helvetica Neue',sans-serif"
MONO = "'JetBrains Mono','SF Mono',Consolas,'Liberation Mono',Menlo,monospace"
FOCUS = ["AI agents & MCP servers — Claude, OpenAI", "Telegram bots & Mini Apps",
         "internal web apps & dashboards", "self-hosted infra — Docker, Linux, CI"]
BUILD = [  # (заголовок, стек — только то, что реально есть в репозиториях, иконка)
    ("AI agents & MCP servers", "Claude · OpenAI · Model Context Protocol", "agents"),
    ("Telegram bots & Mini Apps", "aiogram · grammY · python-telegram-bot", "bots"),
    ("Web apps & dashboards", "React · Vite · Express · SQLite", "web"),
    ("Self-hosted infrastructure", "Docker Compose · Linux · GitHub Actions", "infra"),
]
STACK = {  # иконки Simple Icons одним цветом палитры (у PowerShell иконки там нет)
    "LANGUAGES &amp; FRAMEWORKS": [("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"),
                                   ("nodedotjs", "Node.js"), ("express", "Express"), ("react", "React"),
                                   ("vite", "Vite"), ("tailwindcss", "Tailwind CSS"), ("fastapi", "FastAPI")],
    "DATA &amp; INFRA": [("postgresql", "PostgreSQL"), ("sqlite", "SQLite"), ("docker", "Docker"),
                         ("linux", "Linux"), ("gnubash", "Bash"), ("git", "Git"),
                         ("githubactions", "GitHub Actions"), ("vercel", "Vercel"), ("railway", "Railway")],
}
ICONS = {  # линейные иконки 32×32, рисуются штрихом цвета акцента
    "agents": '<circle cx="16" cy="7" r="4"/><circle cx="6" cy="25" r="4"/><circle cx="26" cy="25" r="4"/>'
              '<path d="M14 10.5 8 21.5M18 10.5l6 11M10 25h12"/>',
    "bots": '<path d="M29 4 3 14l9 4 3 10 5-7 7 5z"/><path d="m12 18 17-14"/>',
    "web": '<rect x="3" y="5" width="26" height="22" rx="3"/><path d="M3 11h26M9 22v-4M15 22v-7M21 22v-5"/>',
    "infra": '<rect x="4" y="4" width="24" height="10" rx="2"/><rect x="4" y="18" width="24" height="10" rx="2"/>'
             '<path d="M9 9h.01M9 23h.01M14 9h9M14 23h9"/>',
}


def gh(*args, stdin=None):
    return subprocess.run(["gh", *args], input=stdin, check=True, capture_output=True,
                          text=True, encoding="utf-8").stdout


def fill(tpl, vals):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: vals[m[1]], tpl)  # KeyError = опечатка в шаблоне


def mix(c1, c2, k):
    """Цвет между c1 и c2 (#rrggbb): k=0 → c1, k=1 → c2."""
    p = [int(c[i:i + 2], 16) for c in (c1, c2) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p[i] + (p[i + 3] - p[i]) * k):02x}" for i in range(3))


def fetch():
    # shortcut: первые 100 своих репозиториев (сейчас ~70), при росте — пагинация по cursor
    v = json.loads(gh("api", "graphql", "-f", """query={ viewer {
      repositories(first:100, ownerAffiliations:OWNER, isFork:false) {
        totalCount nodes { languages(first:20) { edges { size node { name color } } } } }
      contributionsCollection { totalCommitContributions totalPullRequestContributions
        totalIssueContributions totalRepositoryContributions
        contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } } } } }"""))
    v = v["data"]["viewer"]
    total = {}
    for repo in v["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            if e["node"]["name"] not in SKIP:
                total[e["node"]["name"]] = total.get(e["node"]["name"], 0) + e["size"]
    langs = sorted(total.items(), key=lambda x: -x[1])
    return langs, v["contributionsCollection"], v["repositories"]["totalCount"]


def svg(w, h, label, t, style, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">
<style>
text{{font:400 14px {FONT};fill:{t['text']}}}
.t{{font-weight:600;font-size:18px;fill:{t['title']}}}
.s{{font-size:12px;fill:{t['muted']}}}
.b{{font-weight:600}}
.h{{font-size:16px}}
.big{{font-size:22px;font-weight:700}}
.f{{animation:fade .5s ease-out both}}
@keyframes fade{{from{{opacity:0}}}}
{style}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="6" fill="{t['bg']}" stroke="{t['grid']}"/>
{body}
</svg>
"""


def langs_card(langs, t):
    items = langs[:7]
    other = sum(s for _, s in langs[7:])
    if other:
        items.append(("Other", other))
    # своя шкала из двух акцентов палитры вместо радуги цветов GitHub
    ramp = [t["a"], t["b"]] + [mix(t["bg"], t[c], k) for k in (.7, .45, .28) for c in "ab"]
    total = sum(s for _, s in items)
    bar, x = [], 25.0
    for (_, size), color in zip(items, ramp):
        w = 445 * size / total
        bar.append(f'<rect x="{x:.1f}" y="55" width="{w:.1f}" height="10" fill="{color}"/>')
        x += w
    legend = []
    for i, ((name, size), color) in enumerate(zip(items, ramp)):
        col, row = divmod(i, 4)
        lx, ly = 25 + col * 225, 98 + row * 24
        legend.append(
            f'<g class="f" style="animation-delay:{300 + i * 90}ms">'
            f'<circle cx="{lx + 5}" cy="{ly - 5}" r="5" fill="{color}"/>'
            f'<text x="{lx + 17}" y="{ly}">{html.escape(name)} <tspan class="s">{100 * size / total:.1f}%</tspan></text></g>')
    body = f"""<text x="25" y="35" class="t">Most Used Languages</text>
<text x="470" y="35" class="s" text-anchor="end">all repos · incl. private</text>
<clipPath id="r"><rect x="25" y="55" width="445" height="10" rx="5"/></clipPath>
<g clip-path="url(#r)"><g class="bar">{"".join(bar)}</g></g>
{"".join(legend)}"""
    style = (".bar{animation:grow 1s cubic-bezier(.2,.8,.2,1) both;transform-origin:25px 0}"
             "@keyframes grow{from{transform:scaleX(0)}}")
    return svg(495, 195, "Most used languages across all repositories", t, style, body)


def stats_card(cc, repos, t):
    days = [d["contributionCount"] for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    active = sum(1 for d in days if d)
    rows = [("Contributions", cc["contributionCalendar"]["totalContributions"]),
            ("Commits", cc["totalCommitContributions"]),
            ("Pull requests", cc["totalPullRequestContributions"]),
            ("New repositories", cc["totalRepositoryContributions"]),
            ("Repositories total", repos)]
    lines = "".join(
        f'<g class="f" style="animation-delay:{150 + i * 90}ms">'
        f'<rect x="25" y="{62 + i * 25}" width="8" height="8" rx="2" fill="{t["b"] if i % 2 else t["a"]}"/>'
        f'<text x="43" y="{71 + i * 25}">{name}</text>'
        f'<text x="300" y="{71 + i * 25}" text-anchor="end" class="b">{value:,}</text></g>'
        for i, (name, value) in enumerate(rows))
    share = active / max(len(days), 1)
    circ = 2 * 3.14159 * 44
    body = f"""<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="{t['a']}"/><stop offset="1" stop-color="{t['b']}"/></linearGradient></defs>
<text x="25" y="35" class="t">GitHub Activity</text>
<text x="470" y="35" class="s" text-anchor="end">last 12 months · incl. private</text>
{lines}
<circle cx="400" cy="118" r="44" fill="none" stroke="{t['grid']}" stroke-width="8"/>
<circle class="ring" cx="400" cy="118" r="44" fill="none" stroke="url(#g)" stroke-width="8" stroke-linecap="round"
  stroke-dasharray="{circ * share:.1f} {circ:.1f}" transform="rotate(-90 400 118)"/>
<text x="400" y="122" text-anchor="middle" class="big">{active}</text>
<text x="400" y="140" text-anchor="middle" class="s">active days</text>"""
    style = (".ring{animation:ring 1.2s cubic-bezier(.2,.8,.2,1) both}"
             f"@keyframes ring{{from{{stroke-dasharray:0 {circ:.1f}}}}}")
    return svg(495, 195, f"{rows[0][1]} contributions in the last 12 months", t, style, body)


def smooth(pts, base):
    # Catmull-Rom → кривые Безье; контрольные точки не ниже нуля графика
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(p1[1] + (p2[1] - p0[1]) / 6, base))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(p2[1] - (p3[1] - p1[1]) / 6, base))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def activity_card(cc, t):
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cc["contributionCalendar"]["weeks"]]
    W, H, x0, x1, y0, y1 = 880, 260, 50, 860, 60, 215
    top = max(max(v for _, v in weeks), 1)
    step = (x1 - x0) / (len(weeks) - 1)
    pts = [(x0 + i * step, y1 - (y1 - y0) * v / top) for i, (_, v) in enumerate(weeks)]
    line = smooth(pts, y1)
    grid = "".join(
        f'<line x1="{x0}" x2="{x1}" y1="{y1 - (y1 - y0) * k / 4:.1f}" y2="{y1 - (y1 - y0) * k / 4:.1f}" stroke="{t["grid"]}" stroke-dasharray="{"" if k == 0 else "3 4"}"/>'
        f'<text x="{x0 - 10}" y="{y1 - (y1 - y0) * k / 4 + 4:.1f}" class="s" text-anchor="end">{round(top * k / 4)}</text>'
        for k in range(5))
    months, prev = [], None
    for i, (date, _) in enumerate(weeks):
        m = datetime.date.fromisoformat(date).strftime("%b")
        if m != prev and i:
            months.append(f'<text x="{x0 + i * step:.1f}" y="{y1 + 22}" class="s" text-anchor="middle">{m}</text>')
        prev = m
    peak = max(range(len(weeks)), key=lambda i: weeks[i][1])
    px, py = pts[peak]
    body = f"""<defs><linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="{t['a']}" stop-opacity=".45"/><stop offset="1" stop-color="{t['a']}" stop-opacity="0"/></linearGradient>
<linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="{t['b']}"/><stop offset="1" stop-color="{t['a']}"/></linearGradient></defs>
<text x="25" y="35" class="t">Contributions per week</text>
<text x="{W - 25}" y="35" class="s" text-anchor="end">last 12 months · incl. private</text>
{grid}{"".join(months)}
<path class="f" style="animation-delay:.6s" d="{line} L{x1},{y1} L{x0},{y1} Z" fill="url(#area)"/>
<path class="draw" d="{line}" fill="none" stroke="url(#stroke)" stroke-width="2.5" stroke-linejoin="round" pathLength="1"/>
<g class="f" style="animation-delay:1.4s"><circle cx="{px:.1f}" cy="{py:.1f}" r="5" fill="{t['bg']}" stroke="{t['a']}" stroke-width="2.5"/>
<text x="{px:.1f}" y="{py - 12:.1f}" text-anchor="middle" class="b">{weeks[peak][1]}</text></g>"""
    style = (".draw{stroke-dasharray:1;animation:draw 1.6s cubic-bezier(.4,0,.2,1) both}"
             "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}")
    return svg(W, H, "Contributions per week over the last 12 months", t, style, body)


def terminal_card(langs, repos, t):
    e = html.escape
    lines = [("cmd", "whoami"),
             ("out", f'<tspan fill="{t["title"]}" font-weight="700">Ibrohim Bahodirov</tspan>'
                     " — AI Infrastructure Engineer · Uzbekistan"),
             ("cmd", "cat focus.txt"),
             *[("out", f'<tspan fill="{t["a"]}">•</tspan> {e(x)}') for x in FOCUS],
             ("cmd", "uptime"),
             ("out", f"on GitHub since 2025 · {repos} repositories · {len(langs)} languages")]
    W, top, lh, prompt = 880, 66, 24, f'<tspan fill="{t["a"]}">~ $</tspan>'
    rows, at = [], 0.5
    for i, (kind, content) in enumerate(lines):
        y = top + i * lh
        if kind == "cmd":
            dur = 0.05 * len(content)
            # «печать»: плашка цвета фона уезжает вправо по шагам, открывая команду
            rows.append(f'<g class="f" style="animation-delay:{at:.2f}s">'
                        f'<text x="28" y="{y}" class="m">{prompt} <tspan font-weight="600">{content}</tspan></text>'
                        f'<rect class="cv" x="57" y="{y - 16}" width="{len(content) * 9.2 + 12:.0f}" height="22" fill="{t["bg"]}"'
                        f' style="animation:type {dur:.2f}s steps({len(content)}) {at:.2f}s both"/></g>')
            at += dur + 0.3
        else:
            rows.append(f'<text x="28" y="{y}" class="m f" style="animation-delay:{at:.2f}s">{content}</text>')
            at += 0.12
    y = top + len(lines) * lh
    rows.append(f'<g class="f" style="animation-delay:{at:.2f}s"><text x="28" y="{y}" class="m">{prompt}</text>'
                f'<rect class="blink" x="64" y="{y - 14}" width="9" height="18" fill="{t["a"]}"/></g>')
    bar = mix(t["bg"], t["grid"], .45)
    body = f"""<rect x="1" y="1" width="{W - 2}" height="34" rx="5" fill="{bar}"/>
<rect x="1" y="20" width="{W - 2}" height="15" fill="{bar}"/>
<line x1="1" x2="{W - 1}" y1="35.5" y2="35.5" stroke="{t['grid']}"/>
<circle cx="22" cy="18" r="6" fill="#ff5f57"/><circle cx="42" cy="18" r="6" fill="#febc2e"/><circle cx="62" cy="18" r="6" fill="#28c840"/>
<text x="{W / 2}" y="22" text-anchor="middle" class="s m" style="font-size:12px">ibrohim@github: ~</text>
{"".join(rows)}"""
    style = (f".m{{font-family:{MONO};font-size:15px}}"
             ".cv{transform-box:fill-box;transform-origin:100% 50%}"
             "@keyframes type{from{transform:scaleX(1)}to{transform:scaleX(0)}}"
             ".blink{animation:blink 1.1s steps(1) infinite}@keyframes blink{50%{opacity:0}}"
             "@media (prefers-reduced-motion:reduce){.cv{display:none}}")
    return svg(W, y + 24, "whoami: Ibrohim Bahodirov, AI Infrastructure Engineer", t, style, body)


def build_card(t):
    tw, th = 405, 88
    tiles = []
    for i, (title, sub, icon) in enumerate(BUILD):
        x, y = 25 + (i % 2) * (tw + 20), 25 + (i // 2) * (th + 20)
        tiles.append(
            f'<g class="f" style="animation-delay:{150 + i * 120}ms">'
            f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="8" fill="{mix(t["bg"], t["grid"], .3)}" stroke="{t["grid"]}"/>'
            f'<rect x="{x + 20}" y="{y + 20}" width="48" height="48" rx="10" fill="{mix(t["bg"], t["a"], .15)}"/>'
            f'<g transform="translate({x + 28} {y + 28})" fill="none" stroke="{t["a"]}" stroke-width="2"'
            f' stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>'
            f'<text x="{x + 88}" y="{y + 40}" class="b h">{html.escape(title)}</text>'
            f'<text x="{x + 88}" y="{y + 62}" class="s">{html.escape(sub)}</text></g>')
    return svg(880, 50 + 2 * th + 20, "What I build: " + ", ".join(b[0] for b in BUILD), t, "", "".join(tiles))


def write_cards(out, p, langs, cc, repos):
    out.mkdir(parents=True, exist_ok=True)
    for side in ("dark", "light"):
        t = p[side]
        for card, text in (("langs", langs_card(langs, t)), ("stats", stats_card(cc, repos, t)),
                           ("activity", activity_card(cc, t)), ("terminal", terminal_card(langs, repos, t)),
                           ("build", build_card(t))):
            (out / f"{card}-{side}.svg").write_text(text, encoding="utf-8")


def stack_html(p):
    icon = "https://cdn.simpleicons.org/{}/{}"
    blocks = []
    for group, items in STACK.items():
        pics = "&nbsp;&nbsp;&nbsp;\n".join(
            f'  <picture><source media="(prefers-color-scheme: dark)" srcset="{icon.format(slug, p["dark"]["a"][1:])}">'
            f'<img height="34" alt="{name}" title="{name}" src="{icon.format(slug, p["light"]["a"][1:])}"></picture>'
            for slug, name in items)
        blocks.append(f'<p align="center">\n  <sub><b>{group}</b></sub><br><br>\n{pics}\n</p>\n')
    return "\n".join(blocks)


def readme(tpl, p):
    vals = {"badge": p["badge"], "stack": stack_html(p)}
    for side in ("dark", "light"):
        vals.update({f"{side[0]}_{k}": v.lstrip("#") for k, v in p[side].items()})
    return fill(tpl, vals)


def snake_dots(t):
    """Клетки змейки: пустая + 4 уровня активности от фона к акценту."""
    return [mix(t["bg"], t["grid"], .6)] + [mix(t["bg"], t["a"], k) for k in (.3, .55, .8, 1)]


def snake_colors(p):
    """Цвета змейки в workflow под палитру README."""
    wf = ROOT / ".github" / "workflows" / "snake.yml"
    text = wf.read_text(encoding="utf-8")
    for name, t in (("-snake.svg", p["light"]), ("-snake-dark.svg", p["dark"])):
        text = re.sub(rf"({re.escape(name)}\?[^\n]*?)color_snake=[^&\s]+&color_dots=\S+",
                      lambda m: f"{m[1]}color_snake={t['a']}&color_dots={','.join(snake_dots(t))}", text)
    wf.write_text(text, encoding="utf-8")


def snake_preview(out, p, snk):
    # своей змейки нет до первого запуска Action — берём пример автора snk и перекрашиваем в палитру
    for suffix, t in (("", p["light"]), ("-dark", p["dark"])):
        dots = snake_dots(t)
        root = f":root{{--cb:#1b1f230a;--cs:{t['a']};--ce:{dots[0]};" + "".join(
            f"--c{i}:{c};" for i, c in enumerate(dots)) + "}"
        (out / f"snake{suffix}.svg").write_text(re.sub(r":root\{[^}]*\}", root, snk[suffix], count=1),
                                                encoding="utf-8")


def stand(md, key, p, page):
    md = md.replace('"assets/', f'"{key}/assets/').replace(
        f"https://raw.githubusercontent.com/{USER}/{USER}/output/github-contribution-grid-snake", f"{key}/assets/snake")
    body = gh("api", "markdown", "--input", "-", stdin=json.dumps({"text": md, "mode": "markdown"}))
    nav = "".join(f'<a href="{k}.html"{" aria-current=page" if k == key else ""}>{v["name"]}</a>'
                  for k, v in PALETTES.items())
    vals = {"BODY": body, "AVATAR": f"https://github.com/{USER}.png", "LOGIN": USER, "CSS": CSS, "NAV": nav,
            "ACCENT_D": p["dark"]["a"], "ACCENT_L": p["light"]["a"],
            **{k.upper(): html.escape(v) for k, v in SIDEBAR.items()}}
    (ROOT / "stand" / f"{key}.html").write_text(fill(page, vals), encoding="utf-8")


if __name__ == "__main__":
    langs, cc, repos = fetch()
    assert langs and cc["contributionCalendar"]["weeks"], "пустой ответ GitHub"
    tpl = (ROOT / "README.tpl.md").read_text(encoding="utf-8")
    page = (ROOT / "preview.tpl.html").read_text(encoding="utf-8")
    snk = {s: urllib.request.urlopen(SNK.format(s), timeout=30).read().decode() for s in ("", "-dark")}
    for key, p in PALETTES.items():
        write_cards(ROOT / "stand" / key / "assets", p, langs, cc, repos)
        snake_preview(ROOT / "stand" / key / "assets", p, snk)
        md = readme(tpl, p)
        if key == PALETTE:
            (ROOT / "README.md").write_text(md, encoding="utf-8")
            write_cards(ROOT / "assets", p, langs, cc, repos)
            snake_colors(p)
        stand(md, key, p, page)
    print("languages:", ", ".join(n for n, _ in langs[:7]))
    print("contributions:", cc["contributionCalendar"]["totalContributions"], "repos:", repos)
    print("README.md в палитре", PALETTE, "· стенд:", (ROOT / "stand" / f"{PALETTE}.html").as_uri())
