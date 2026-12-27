#!/usr/bin/env python3
"""Menggambar semua kartu di profil ini dan menulis README.md.

Teksnya dari profile.toml, gambarnya dari assets/art (render Blender buatan
sendiri, sumbernya di folder blender), angkanya dari API GitHub. Kartunya disimpan
di assets/cards. Dipanggil .github/workflows/cards.yml setiap ada push dan
sekali sehari. Tidak memakai layanan kartu milik orang lain.

Jalankan sendiri:

    GITHUB_TOKEN=... python3 scripts/cards.py khaichi11

Token wajib ada karena kalender kontribusi hanya tersedia lewat GraphQL.
"""

import base64
import json
import os
import sys
import tomllib
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"
INK, SHELL, GOLD, CORAL, RUST = "#12213F", "#FFF6EA", "#FFC23D", "#E8452B", "#B92F17"
MARGIN, ROUND = 8, 20       # jarak antar kartu dibuat dari tepi bening tiap gambar
NARROW = "(max-width: 1279px)"  # di bawah ini kolom README tidak muat dua kartu
WIB = timezone(timedelta(hours=7))

# Dihitung per repositori, bukan per byte. Satu notebook berisi keluaran gambar
# bisa berukuran puluhan megabyte dan membuat proyek C yang jauh lebih banyak
# dikerjakan terlihat sekecil dua persen.
SKIP_LANGS = {"Makefile", "Dockerfile", "Shell", "Batchfile", "CMake"}
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")

WIDTHS = json.loads((ROOT / "assets/fonts/widths.json").read_text())


# ---------------------------------------------------------------- data

def get(url, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-cards"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", f"Bearer {os.environ['GITHUB_TOKEN']}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def repositories(user):
    """Repositori publik milik sendiri: bukan fork, tidak diarsipkan, bukan profil ini."""
    out, page = [], 1
    while True:
        batch = get(f"{API}/users/{user}/repos?per_page=100&page={page}&type=owner")
        out += batch
        if len(batch) < 100:
            break
        page += 1
    return [r for r in out if not (r["private"] or r["fork"] or r["archived"] or r["name"].lower() == user.lower())]


def languages(repos):
    """Porsi tiap bahasa, dari yang terbesar, dan jumlah repositori yang dihitung."""
    total, counted = {}, 0
    for repo in repos:
        try:
            sizes = {k: v for k, v in get(repo["languages_url"]).items() if k not in SKIP_LANGS}
        except urllib.error.HTTPError:
            continue
        if sizes:
            counted += 1
            for name, size in sizes.items():
                total[name] = total.get(name, 0) + size / sum(sizes.values())
    return sorted(((k, v / counted) for k, v in total.items()), key=lambda kv: -kv[1]), counted


def calendar(user):
    """Kontribusi harian setahun terakhir per minggu, dan jumlahnya menurut GitHub."""
    query = ("query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions "
             "weeks{contributionDays{date contributionCount}}}}}}")
    data = get(f"{API}/graphql", {"query": query, "variables": {"u": user}})
    found = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return [[(date.fromisoformat(d["date"]), d["contributionCount"]) for d in w["contributionDays"]]
            for w in found["weeks"]], found["totalContributions"]


def summary(weeks, total):
    days = [d for w in weeks for d in w]
    best = run = 0
    for _, count in days:
        run = run + 1 if count else 0
        best = max(best, run)
    return {"total": total, "active": sum(1 for _, c in days if c), "streak": best}


# ---------------------------------------------------------------- alat gambar

def n(v):
    return f"{v:.1f}".removesuffix(".0")


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def measure(s, size, font):
    return sum(WIDTHS[font].get(c, 600) for c in s) * size / 1000


def fit(s, size, width, font, least=12.5):
    """Huruf dikecilkan sampai muat. Kalau masih terlalu panjang, ujungnya dipotong."""
    size = max(least, min(size, size * width / measure(s, size, font)))
    while measure(s, size, font) > width:
        s = s.rstrip("…")[:-1] + "…"
    return s, size


def text(x, y, s, size, fill=INK, font="b", anchor="start", fade=1.0):
    extra = (f' text-anchor="{anchor}"' if anchor != "start" else "") + (f' opacity="{fade}"' if fade < 1 else "")
    return f'<text class="{font}" x="{n(x)}" y="{n(y)}" font-size="{n(size)}" fill="{fill}"{extra}>{esc(s)}</text>'


def paragraph(x, y, s, size, width, lead, fill=INK, font="b", fade=1.0):
    """Teks yang dipatahkan sendiri; mengembalikan gambar dan garis dasar baris berikutnya."""
    kind, lines, line = "inter" if font == "b" else "poppins", [], ""
    for word in s.split():
        if line and measure(f"{line} {word}", size, kind) > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    lines.append(line)
    return "".join(text(x, y + lead * i, s, size, fill, font, fade=fade) for i, s in enumerate(lines)), y + lead * len(lines)


def picture(name, width, height):
    """Render untuk satu kartu, atau kertas polos kalau rendernya belum dibuat."""
    file = ROOT / f"assets/art/{name}.webp"
    if not file.exists():
        return paper(width, height)
    data = base64.b64encode(file.read_bytes()).decode()
    return (f'<image width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice" '
            f'href="data:image/webp;base64,{data}"/>')


def paper(width, height, light="#FFF4E3", dark="#F4E6CF"):
    """Kertas polos dengan arah cahaya yang sama seperti pada render."""
    return (f'<linearGradient id="paper" x2="1" y2="1"><stop stop-color="{light}"/><stop offset="1" stop-color="{dark}"/>'
            f'</linearGradient><rect width="{width}" height="{height}" fill="url(#paper)"/>')


def fonts():
    out = []
    for name, family in (("Poppins-SemiBold", "h"), ("Inter-Medium", "b")):
        data = base64.b64encode((ROOT / f"assets/fonts/{name}.woff2").read_bytes()).decode()
        out.append(f'@font-face{{font-family:"{family}";src:url(data:font/woff2;base64,{data}) format("woff2")}}')
    return "".join(out)


# Gerakannya mulai dari separuh ukuran, jadi gambar yang terpotret di tengah
# jalan tetap menunjukkan perbandingan yang benar.
STYLE = fonts() + (
    ".h{font-family:h,Poppins,sans-serif;font-weight:600}.b{font-family:b,Inter,sans-serif;font-weight:500}"
    ".tall,.long{animation:tall .7s cubic-bezier(.2,.8,.2,1) both}.long{animation-name:long}"
    "@keyframes tall{from{transform:scaleY(.45)}}@keyframes long{from{transform:scaleX(.5)}}"
    "@media (prefers-reduced-motion:reduce){.tall,.long{animation:none}}")


def save(name, width, height, label, body):
    outer_w, outer_h = width + 2 * MARGIN, height + 2 * MARGIN
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{outer_w}" height="{outer_h}" '
           f'viewBox="{-MARGIN} {-MARGIN} {outer_w} {outer_h}" role="img" aria-label="{esc(label)}"><style>{STYLE}</style>'
           f'<clipPath id="card"><rect width="{width}" height="{height}" rx="{ROUND}"/></clipPath>'
           f'<g clip-path="url(#card)">{body}</g></svg>\n')
    (ROOT / f"assets/cards/{name}.svg").write_text(svg)


def shown(name, label, wide=False, url=None):
    """Kartu di dalam README. Yang lebar punya versi sempit untuk ponsel, selebar kartu setengah."""
    tag = f'<img align="top" src="assets/cards/{name}.svg" width="{820 if wide else 410}" alt="{esc(label)}">'
    if wide:
        tag = f'<picture><source media="{NARROW}" srcset="assets/cards/{name}-narrow.svg" width="410">{tag}</picture>'
    return f'<a href="{esc(url)}">{tag}</a>' if url else tag


# ---------------------------------------------------------------- kartu

def hero(cfg):
    label = ("khaichi, spelled with a pencil, a ribbon cable, a camera, a chili, a koi, a ruler, and a potted plant. "
             + cfg["title"])
    for name, width, art, pad, big, lead in (("hero", 804, 240, 36, 28, 36), ("hero-narrow", 394, 396, 26, 27, 34)):
        body = text(pad, art + 38, cfg["label"], 16, RUST, "h")
        title, y = paragraph(pad, art + 38 + lead + 2, cfg["title"], big, width - 2 * pad, lead, font="h")
        about, y = paragraph(pad, y - 4, cfg["text"], 16.5, width - 2 * pad, 25)
        height = round(y + 4)
        save(name, width, height, label, paper(width, height) + picture(name, width, art) + body + title + about)
    return shown("hero", label, wide=True)


def wave(weeks, x, y, width, tall):
    """Satu batang per minggu, simetris terhadap garis tengah seperti gelombang suara.

    Cahayanya dari kiri atas, sama seperti pada render."""
    totals = [sum(c for _, c in w) for w in weeks]
    top, step = max(totals) or 1, width / len(totals)
    bar = step * .66
    rods, shadows, names, month, last = [], [], [], None, -99
    for i, (week, total) in enumerate(zip(weeks, totals)):
        cx = x + step * (i + .5)
        high = max(tall * total / top, bar)
        for group, dx, dy, fill in ((shadows, 3, 4, "#040B1E"), (rods, 0, 0, f"url(#{'gold' if total == top else 'rod'})")):
            group.append(f'<g transform="translate({n(cx + dx)},{n(y + dy)})"><rect class="tall" style="animation-delay:'
                         f'{i * .014:.2f}s" x="{n(-bar / 2)}" y="{n(-high / 2)}" width="{n(bar)}" height="{n(high)}" '
                         f'rx="{n(bar / 2)}" fill="{fill}"/></g>')
        first = week[0][0]
        if month not in (None, first.month) and cx - last > 46 and cx < x + width - 14:
            names.append(text(cx, y + tall / 2 + 27, MONTHS[first.month - 1][:3], 14, SHELL, anchor="middle", fade=.75))
            last = cx
        month = first.month
    shades = "".join(
        f'<linearGradient id="{name}"><stop stop-color="{a}"/><stop offset=".45" stop-color="{b}"/><stop offset="1" '
        f'stop-color="{c}"/></linearGradient>' for name, a, b, c in (("rod", "#FFFFFF", SHELL, "#CDBFAE"),
                                                                     ("gold", "#FFE291", GOLD, "#D9931A")))
    return (f'{shades}<filter id="soft" x="-5%" y="-10%" width="110%" height="120%"><feGaussianBlur stdDeviation="2"/>'
            f'</filter><g filter="url(#soft)" opacity=".6">{"".join(shadows)}</g>{"".join(rods)}{"".join(names)}')


def span(week):
    a, b = week[0][0], week[-1][0]
    left = f"{a.day}" if a.month == b.month else f"{a.day} {MONTHS[a.month - 1]}"
    return f"{left} to {b.day} {MONTHS[b.month - 1]}"


def year(cfg, weeks, facts):
    loud = max(weeks, key=lambda w: sum(c for _, c in w))
    peak = f"{sum(c for _, c in loud)} in the loudest week, {span(loud)}"
    rows = (f"{facts['active']} days", "with at least one"), (f"{facts['streak']} days", "in a row at best")
    ink = "#132B5E", "#0A1A3D"
    label = f"{cfg['title']}: {facts['total']:,} contributions in the last 12 months, {peak}"

    def fact(x, y, value, note, size):
        wide = measure(value, size, "poppins") + 9
        return text(x, y, value, size, SHELL, "h") + text(x + wide, y - 1, note, 15.5, SHELL, fade=.8), x + wide + measure(
            note, 15.5, "inter")

    def key(x, y):
        return f'<rect x="{n(x)}" y="{y - 13}" width="5" height="16" rx="2.5" fill="{GOLD}"/>'

    body = text(36, 54, cfg["title"], 22, SHELL, "h") + text(31, 146, f"{facts['total']:,}", 92, GOLD, "h")
    body += text(36, 180, "contributions in the last 12 months", 16, SHELL) + wave(weeks, 372, 138, 396, 128)
    body += key(768 - measure(peak, 15.5, "inter") - 16, 52) + text(768, 52, peak, 15.5, SHELL, anchor="end")
    one, x = fact(36, 268, *rows[0], 22)
    body += one + fact(x + 34, 268, *rows[1], 22)[0]
    body += text(768, 267, "Each bar is one week", 15.5, SHELL, anchor="end", fade=.8)
    save("year", 804, 304, label, paper(804, 304, *ink) + body)

    body = text(26, 50, cfg["title"], 22, SHELL, "h") + text(22, 136, f"{facts['total']:,}", 88, GOLD, "h")
    body += text(26, 168, "contributions in the last 12 months", 16, SHELL) + wave(weeks, 26, 262, 342, 130)
    body += key(26, 398) + text(40, 398, peak, 15.5, SHELL)
    body += fact(26, 434, *rows[0], 20)[0] + fact(26, 466, *rows[1], 20)[0]
    save("year-narrow", 394, 494, label, paper(394, 494, *ink) + body)
    return shown("year", label, wide=True)


def top_languages(cfg, ranked, counted):
    top = ranked[0][1]
    body = picture("pencil", 394, 380) + text(26, 52, cfg["title"], 23, INK, "h")
    body += text(26, 104, f"Share across {counted} public repositories", 14.5, fade=.75)
    for i, (name, share) in enumerate(ranked[:5]):
        y = 140 + 47 * i
        body += text(26, y, name, 17, INK, "h") + text(368, y, f"{share * 100:.0f}%", 17, INK, "h", "end")
        body += f'<rect x="26" y="{y + 10}" width="342" height="8" rx="4" fill="{INK}" opacity=".12"/>'
        body += (f'<g transform="translate(26,{y + 10})"><rect class="long" style="animation-delay:{i * .08:.2f}s" '
                 f'width="{n(342 * share / top)}" height="8" rx="4" fill="{CORAL if i == 0 else INK}"/></g>')
    label = f"{cfg['title']}: " + ", ".join(f"{name} {share * 100:.0f}%" for name, share in ranked[:5])
    save("languages", 394, 380, label, body)
    return shown("languages", label)


def latest(cfg, repos, user):
    body = picture("wires", 394, 380) + text(26, 52, cfg["title"], 23, SHELL, "h")
    repos = sorted(repos, key=lambda r: r["pushed_at"], reverse=True)[:4]
    for i, repo in enumerate(repos):
        y = 118 + 68 * i
        name, size = fit(repo["name"], 17, 268, "poppins")
        day = datetime.fromisoformat(repo["pushed_at"]).astimezone(WIB)
        note = ", ".join(filter(None, (repo["language"], f"{day.day} {MONTHS[day.month - 1]}")))
        body += text(104, y + 1, name, size, SHELL, "h") + text(104, y + 22, note, 14.5, SHELL, fade=.9)
    label = f"{cfg['title']}: " + ", ".join(repo["name"] for repo in repos)
    save("latest", 394, 380, label, body)
    return shown("latest", label, url=f"https://github.com/{user}?tab=repositories")


def project(p, user):
    ink = SHELL if p.get("dark") else INK
    name, height, wide = p["art"], 380, p.get("wide", False)
    if wide:
        body = picture(name, 804, 436) + text(36, 62, p["name"], 36, ink, "h")
        body += text(768, 60, p["made_with"], 15.5, ink, anchor="end", fade=.8)
        save(name, 804, 436, p["alt"], body + paragraph(36, 95, p["text"], 17, 700, 25, ink)[0])
        name, height = f"{name}-narrow", 490
    # Alatnya di sebelah judul, atau di bawahnya kalau tidak muat.
    beside = measure(p["name"], 27, "poppins") + measure(p["made_with"], 14.5, "inter") + 24 <= 342
    where, side = ((368, 51), "end") if beside else ((26, 76), "start")
    body = picture(name, 394, height) + text(26, 52, p["name"], 27, ink, "h")
    body += text(*where, p["made_with"], 14.5, ink, anchor=side, fade=.9 if p.get("dark") else .8)
    save(name, 394, height, p["alt"], body + paragraph(26, 82 if beside else 105, p["text"], 16, 342, 23, ink)[0])
    return shown(p["art"], p["alt"], wide, f"https://github.com/{user}/{p['repo']}")


def about(cfg):
    label = f"{cfg['left_title']}: {'; '.join(cfg['left'])}. {cfg['right_title']}: " + "; ".join(
        f"{k}: {v}" for k, v in cfg["right"])
    body = text(36, 56, cfg["left_title"], 23, INK, "h") + text(448, 56, cfg["right_title"], 23, INK, "h")
    for i, line in enumerate(cfg["left"]):
        body += text(36, 94 + 30 * i, line, 16.5)
    for i, (kind, tools) in enumerate(cfg["right"]):
        body += text(448, 94 + 30 * i, kind, 15.5, fade=.8) + text(518, 94 + 30 * i, tools, 16.5)
    save("about", 804, 330, label, picture("ruler", 804, 330) + body)

    body, y = text(26, 52, cfg["left_title"], 23, INK, "h"), 86
    for line in cfg["left"]:
        part, y = paragraph(26, y, line, 16, 342, 23)
        body, y = body + part, y + 8
    body, y = body + text(26, y + 30, cfg["right_title"], 23, INK, "h"), y + 64
    for kind, tools in cfg["right"]:
        part, end = paragraph(98, y, tools, 16, 270, 23)
        body, y = body + text(26, y, kind, 15, fade=.8) + part, end + 8
    save("about-narrow", 394, 590, label, picture("ruler-narrow", 394, 590) + body)
    return shown("about", label, wide=True)


def link(item):
    ink = SHELL if item.get("dark") else INK
    body = picture(item["art"], 394, 116) + text(26, 56, item["name"], 25, ink, "h")
    save(item["art"], 394, 116, item["name"], body + text(26, 83, item["text"], 15.5, ink, fade=.85))
    return shown(item["art"], item["name"], url=item["url"])


# ---------------------------------------------------------------- halaman

def readme(cfg, cards, user):
    """Isi kartu ditulis juga sebagai teks biasa, supaya bisa dicari dan dibaca pembaca layar."""
    projects = "\n".join(f"- **[{p['name']}](https://github.com/{user}/{p['repo']})**: {p['text']} {p['made_with']}."
                         for p in cfg["project"])
    does = "\n".join(f"- {line}" for line in cfg["about"]["left"])
    uses = "\n".join(f"- {kind}: {tools}" for kind, tools in cfg["about"]["right"])
    links = ", ".join(f"[{i['name']}]({i['url']})" for i in cfg["link"])
    joined = "<!--\n-->".join(cards)
    (ROOT / "README.md").write_text(f"""<!-- Ditulis oleh scripts/cards.py. Yang diubah profile.toml, bukan berkas ini. -->
<p align="center">{joined}</p>

<details>
<summary>This page in plain text</summary>
<br>

{cfg['hero']['text']}

{projects}

**{cfg['about']['left_title']}**

{does}

**{cfg['about']['right_title']}**

{uses}

**Links**: {links}

The [numbers](assets/numbers.md) come from GitHub and are redrawn every day. Languages are counted per repository, without forks. Every object on this page was modelled in Blender: [source](blender).

</details>
""")


def table(weeks, facts, ranked):
    """Angka yang sama dalam bentuk tabel, untuk pembaca layar."""
    months = {}
    for day, count in (d for w in weeks for d in w):
        months[day.year, day.month] = months.get((day.year, day.month), 0) + count
    rows = [f"# The numbers behind the cards\n\n{facts['total']:,} contributions in the last twelve months, "
            f"{facts['active']} days with at least one, {facts['streak']} days in a row at best. The total is the "
            "one GitHub shows on my profile. The table covers the days on its calendar, which can start a week later.\n",
            "| Month | Contributions |\n|---|---:|"]
    rows += [f"| {MONTHS[m - 1]} {y} | {c} |" for (y, m), c in months.items()]
    rows += ["\n| Language | Share of my public repositories |\n|---|---:|"]
    rows += [f"| {name} | {share * 100:.1f}% |" for name, share in ranked]
    (ROOT / "assets/numbers.md").write_text("\n".join(rows) + "\n")


def main():
    if len(sys.argv) != 2:
        sys.exit("pemakaian: GITHUB_TOKEN=... cards.py <nama-pengguna>")
    user, cfg = sys.argv[1], tomllib.loads((ROOT / "profile.toml").read_text())
    # Semua data diambil dulu. Kalau GitHub sedang gagal, kartu yang lama tidak tersentuh.
    repos, (weeks, total) = repositories(user), calendar(user)
    ranked, counted = languages(repos)
    facts = summary(weeks, total)
    (ROOT / "assets/cards").mkdir(exist_ok=True)
    cards = [hero(cfg["hero"]), year(cfg["year"], weeks, facts), top_languages(cfg["languages"], ranked, counted),
             latest(cfg["latest"], repos, user)]
    cards += [project(p, user) for p in cfg["project"]] + [about(cfg["about"])] + [link(i) for i in cfg["link"]]
    readme(cfg, cards, user)
    table(weeks, facts, ranked)
    print(facts, counted, "repositori,", ranked[0][0])


if __name__ == "__main__":
    main()
