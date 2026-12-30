#!/usr/bin/env python3
"""Génère le site : la page d'accueil (français, anglais) et une page par projet.

Les textes sont dans content/fr.json et content/en.json, les chiffres de GitHub dans
content/github.json (relevés par tools/github_stats.py).
Après une modification :  python3 build.py
Aucune dépendance : bibliothèque standard uniquement.
"""
import hashlib
import json
import re
import struct
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).parent
SITE = "https://ethanblombou.com"
EMAIL = "ethancte@gmail.com"
LINKEDIN = "https://www.linkedin.com/in/ethan-blombou"
GITHUB = "https://github.com/BuildRunnerFr"
CV = "/assets/cv-ethan-blombou.pdf"   # "" cache les deux boutons du CV
SECTIONS = ["projects", "about", "journey", "skills", "stats", "life", "contact"]
THEME = "#ffffff"             # couleur de la barre du navigateur sur téléphone


def asset(path):
    """Adresse d'un fichier de style ou de script, suivie d'un numéro tiré de son contenu.
    Le numéro change quand le fichier change : le navigateur d'un visiteur déjà venu recharge
    alors le fichier tout de suite, au lieu de garder l'ancien en mémoire pendant des heures."""
    digest = hashlib.sha256((ROOT / path.lstrip("/")).read_bytes()).hexdigest()[:10]
    return f"{path}?v={digest}"


ICONS = '<link rel="icon" href="/favicon-v4.svg" type="image/svg+xml">\n<link rel="icon" href="/favicon-v4-32.png" sizes="32x32" type="image/png">\n<link rel="apple-touch-icon" href="/apple-touch-icon-v4.png">'


# ---------- petits outils ----------

UNITS = r"€|\$|%|euros?|dollars?|secondes?|minutes?|heures?|jours?|semaines?|mois|millions?|lignes?|tests?|équipes?|dépôts?|contributions?|sources?|tech"


def nbsp_fr(text):
    """Espaces insécables de la typographie française : ponctuation, guillemets, milliers, nombres et unités."""
    text = re.sub(r" ([:;?!»])", "\u00a0\\1", text).replace("« ", "«\u00a0")
    text = re.sub(r"(?<=\d) (?=\d{3}(?!\d))", "\u202f", text)
    return re.sub(rf"(?<=\d) (?=(?:{UNITS})(?!\w))", "\u00a0", text)


def curly(text):
    """L'apostrophe typographique, dans les deux langues. Les textes de content/ se tapent avec l'apostrophe du clavier."""
    return text.replace("'", "\u2019")


def short(text, limit=155):
    """Le début d'un texte, coupé à une fin de phrase, sinon à un mot : pour la description des moteurs de recherche."""
    text = re.sub(r"<[^>]+>", "", text)
    if len(text) <= limit:
        return text
    ends = [m.end() for m in re.finditer(r"[.!?](?= )", text) if m.end() <= limit]
    return text[: ends[-1]] if ends and ends[-1] > 60 else text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


def walk(node, fn):
    if isinstance(node, str):
        return fn(node)
    if isinstance(node, list):
        return [walk(n, fn) for n in node]
    if isinstance(node, dict):
        return {k: walk(v, fn) for k, v in node.items()}
    return node


def image_size(path):
    """Dimensions intrinsèques d'un PNG, d'un WebP ou d'un SVG, pour éviter les sauts de mise en page."""
    data = path.read_bytes()
    if path.suffix == ".png":
        return struct.unpack(">II", data[16:24])
    if path.suffix == ".webp":
        kind = data[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
        w, h = struct.unpack("<HH", data[26:30])
        return w & 0x3FFF, h & 0x3FFF
    head = data[:2000].decode("utf-8", "ignore")
    m = re.search(r'viewBox="([^"]+)"', head)
    if m:
        parts = [float(x) for x in m.group(1).replace(",", " ").split()]
        return parts[2], parts[3]
    w = re.search(r'\swidth="([\d.]+)', head)
    h = re.search(r'\sheight="([\d.]+)', head)
    return float(w.group(1)), float(h.group(1))


def logo(stem, alt, cls="logo"):
    """Balise <img> d'un logo d'organisation, ou rien si le fichier manque."""
    for ext in ("svg", "webp", "png"):
        path = ROOT / "assets" / "logos" / f"{stem}.{ext}"
        if path.exists():
            w, h = image_size(path)
            shape = "wide" if w / h > 3.5 else "square" if w / h < 1.25 else "mid"
            return (
                f'<img class="{cls} {cls}--{shape} {cls}--{stem}" src="/assets/logos/{path.name}" '
                f'alt="{escape(alt)}" width="{round(w)}" height="{round(h)}" loading="lazy" decoding="async">'
            )
    return ""


def icon(slug):
    if slug and (ROOT / "assets" / "icons" / f"{slug}.svg").exists():
        return f'<img class="ic" src="/assets/icons/{slug}.svg" alt="" width="18" height="18" loading="lazy" decoding="async">'
    return ""


def variants(src, own_width=0):
    """Largeurs disponibles d'une image : « nom.webp » et ses réductions « nom-800.webp » rangées dans le même dossier."""
    path = ROOT / src.lstrip("/")
    base = re.sub(r"-\d+$", "", path.stem)
    found = {}
    for f in path.parent.glob(f"{base}*{path.suffix}"):
        m = re.fullmatch(re.escape(base) + r"(?:-(\d+))?", f.stem)
        if m and (m.group(1) or own_width):
            found[int(m.group(1)) if m.group(1) else own_width] = "/" + f.relative_to(ROOT).as_posix()
    return sorted(found.items())


def srcset(files):
    return ", ".join(f"{path} {w}w" for w, path in files)


def photo(stem, w, h, meta, sizes, cls="shot"):
    """Photo en WebP à plusieurs largeurs, avec légende. `sizes` dit au navigateur la largeur d'affichage, pour qu'il choisisse le bon fichier."""
    files = variants(f"/assets/photos/{stem}.webp")
    return (
        f'<figure class="{cls}"><img src="{files[-1][1]}" srcset="{srcset(files)}" sizes="{sizes}" '
        f'alt="{escape(meta["alt"])}" width="{w}" height="{h}" loading="lazy" decoding="async">'
        f'<figcaption>{meta["caption"]}</figcaption></figure>'
    )


def day_label(iso, months, year=True):
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {months[m - 1]}" + (f" {y}" if year else "")


SVG = {
    "arrow": '<svg class="i i--arrow" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M4 10h11M10.5 5l5 5-5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "back": '<svg class="i i--back" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M16 10H5M9.5 5l-5 5 5 5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "down": '<svg class="i i--down" viewBox="0 0 20 20" width="16" height="16" aria-hidden="true"><path d="M10 3v10M5.5 9l4.5 4.5L14.5 9M4 16.5h12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "mail": '<svg class="i" viewBox="0 0 24 24" width="19" height="19" aria-hidden="true"><path fill="currentColor" d="M2.6 4h18.8c1.1 0 2.1.9 2.1 2.1v.5L12 13.6.5 6.6v-.5C.5 4.9 1.5 4 2.6 4zM.5 9.2v8.7c0 1.2 1 2.1 2.1 2.1h18.8c1.1 0 2.1-.9 2.1-2.1V9.2L12 16.1z"/></svg>',
    "github": '<svg class="i" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M12 .5a11.5 11.5 0 0 0-3.64 22.41c.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.36-3.88-1.36-.52-1.33-1.28-1.69-1.28-1.69-1.05-.71.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.76 2.7 1.25 3.36.96.1-.75.4-1.25.73-1.54-2.55-.29-5.24-1.28-5.24-5.69 0-1.26.45-2.29 1.19-3.09-.12-.29-.52-1.46.11-3.05 0 0 .97-.31 3.17 1.18a11 11 0 0 1 5.78 0c2.2-1.49 3.17-1.18 3.17-1.18.63 1.59.23 2.76.11 3.05.74.8 1.19 1.83 1.19 3.09 0 4.42-2.69 5.39-5.26 5.68.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 12 .5z"/></svg>',
    "linkedin": '<svg class="i" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path fill="currentColor" d="M20.45 20.45h-3.56v-5.57c0-1.33-.02-3.04-1.85-3.04-1.85 0-2.14 1.45-2.14 2.94v5.67H9.35V9h3.41v1.56h.05c.48-.9 1.64-1.85 3.37-1.85 3.6 0 4.27 2.37 4.27 5.45zM5.34 7.43a2.06 2.06 0 1 1 0-4.13 2.06 2.06 0 0 1 0 4.13zM7.12 20.45H3.56V9h3.56zM22.22 0H1.77C.79 0 0 .77 0 1.73v20.54C0 23.23.79 24 1.77 24h20.45c.98 0 1.78-.77 1.78-1.73V1.73C24 .77 23.2 0 22.22 0z"/></svg>',
}

# ---------- graphiques ----------

def heatmap(days, months):
    """Calendrier d'activité : une colonne par semaine, du dimanche au samedi comme sur GitHub, une case par jour."""
    first = date.fromisoformat(days[0][0])
    pad = (first.weekday() + 1) % 7  # dimanche = 0
    cell, gap = 13, 3
    cols = (pad + len(days) + 6) // 7
    rects, labels, seen = [], [], set()
    for i, (iso, n) in enumerate(days):
        col, row = divmod(pad + i, 7)
        level = 0 if n == 0 else 1 if n < 4 else 2 if n < 10 else 3 if n < 25 else 4
        x, y = col * (cell + gap), 18 + row * (cell + gap)
        rects.append(f'<rect class="l{level}" style="--c:{col}" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3"><title>{day_label(iso, months)} : {n}</title></rect>')
        ym = iso[:7]
        if ym not in seen and int(iso[8:]) <= 7:
            seen.add(ym)
            labels.append(f'<text x="{x}" y="10">{months[int(iso[5:7]) - 1]}</text>')
    w, h = cols * (cell + gap) - gap, 18 + 7 * (cell + gap) - gap
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true">{"".join(labels)}{"".join(rects)}</svg>'


def lang_bar(languages, other_label, lang):
    bar = "".join(f'<span class="langs__seg langs__seg--{i}" style="flex-grow:{pct}"></span>' for i, (_, pct) in enumerate(languages[:6]))

    def share(pct):
        return f"{str(pct).replace('.', ',')}\u00a0%" if lang == "fr" else f"{pct}%"

    items = "".join(
        f'<li><i class="langs__dot langs__seg--{i}"></i>{other_label if name == "other" else escape(name)}<span>{share(pct)}</span></li>'
        for i, (name, pct) in enumerate(languages[:6])
    )
    return f'<div class="langs__bar" aria-hidden="true">{bar}</div><ul class="langs__list">{items}</ul>'


# ---------- icônes en pixels ----------
# « # » encre, « a » couleur d'accent, « l » accent clair ; tout autre caractère est vide
PIX = {
    "mark": ["..##", ".a#.", "#a..", "##.."],
    "trophy": [".########.", "##aaaaaa##", "#.aaalaa.#", "##aaalaa##", ".#aaaaaa#.", "..#aaaa#..", "...#aa#...", "....##....", "...####...", "..######.."],
    "piano": ["##########", "#l#l#l#l##", "#l#l#l#l##", "#l#l#l#l##", "#llllllll#", "#llllllll#", "##########"],
    "pin": ["..####..", ".#aaaa#.", "#aa##aa#", "#aa##aa#", ".#aaaa#.", "..#aa#..", "...##...", "...##..."],
    "chat": ["#########.", "#aaaaaaa#.", "#a#a#a#a#.", "#aaaaaaa#.", "#########.", "..##......", ".##......."],
    "hammer": ["####......", "#aa#####..", "#aaaaaaa#.", "#aaaaa#aa#", "#aa##l##a#", "####l#..##", "...#l#....", "...#l#....", "...#l#....", "...###...."],
    "shield": ["#########", "#aaaaaaa#", "#aaaaala#", "#aaaalaa#", "#alalaaa#", "#aalaaaa#", ".#aaaaa#.", "..#aaa#..", "...#a#...", "....#...."],
    "cap": ["......#......", "....##a##....", "..##aaaaa##..", "##aaaaaaaaa##", "..##aaaaa##.#", "..#l##a##l#.#", "..#lll#lll#.#", "..#lllllll#.a", "...#######..."],
    "hourglass": ["########", ".#llll#.", ".#aaaa#.", "..#aa#..", "...##...", "...##...", "..#la#..", ".#laal#.", ".#aaaa#.", "########"],
    "pawn": ["...##...", "..#la#..", "..#aa#..", "...##...", "..#aa#..", "..#aa#..", ".#laaa#.", ".#aaaa#.", "########"],
    "ball": ["....####....", "..##l##l##..", ".#llllllll#.", ".#lll##lll#.", "###l####l###", "##ll####ll##", "#llll##llll#", "#llllllllll#", ".#l##ll##l#.", ".###llll###.", "..##llll##..", "....####...."],
    "flag": ["##.......", "#a###....", "#aaaa###.", "#alaaaa#.", "#aaaa###.", "#a###....", "##.......", "#........", "#........"],
    "bars": [".......###", ".......#a#", "....####a#", "....#a##a#", ".####a##a#", ".#l##a##a#", ".#l##a##a#", "##########"],
    "heart": [".##..##.", "#aa##aa#", "#alaaaa#", "#aaaaaa#", ".#aaaa#.", "..#aa#..", "...##..."],
}
PIX_COLORS = {"#": "var(--px-ink, #0b0d0e)", "a": "var(--px-a, #5b4ff0)", "l": "var(--px-l, #c9c5ff)"}


def pix(name, size=28, cls=""):
    """Petite icône en pixels, dessinée dans la page."""
    rows = PIX[name]
    w, h = max(len(r) for r in rows), len(rows)
    rects = "".join(
        f'<rect x="{x}" y="{y}" width="1" height="1" fill="{PIX_COLORS[ch]}"/>'
        for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in PIX_COLORS
    )
    return (
        f'<svg class="pix{" " + cls if cls else ""}" viewBox="0 0 {w} {h}" width="{round(size * w / max(w, h))}" height="{round(size * h / max(w, h))}" '
        f'shape-rendering="crispEdges" aria-hidden="true">{rects}</svg>'
    )


# ---------- gabarit commun ----------

def shell(c, *, title, description, path, alt_path, body, home, page="home", extra_head="", scripts=("main",)):
    lang, ui = c["lang"], c["ui"]
    url = SITE + path
    alt_lang = "en" if lang == "fr" else "fr"
    fr_path, en_path = (path, alt_path) if lang == "fr" else (alt_path, path)
    nav_links = "".join(f'<li><a href="{"" if s == "contact" else home}#{s}" data-nav="{s}">{c["nav"][s]}</a></li>' for s in SECTIONS)
    script_tags = "".join(f'<script src="{asset(f"/assets/js/{s}.js")}" defer></script>' for s in scripts)
    cv_button = f'      <a class="tool tool--cv" href="{asset(CV)}" download>{ui["cv_short"]}{SVG["down"]}</a>\n' if CV else ""
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{escape(description)}">
<meta name="author" content="Ethan Blombou">
<meta name="theme-color" content="{THEME}">
<meta name="color-scheme" content="light">
<link rel="canonical" href="{url}">
<link rel="alternate" hreflang="fr" href="{SITE}{fr_path}">
<link rel="alternate" hreflang="en" href="{SITE}{en_path}">
<link rel="alternate" hreflang="x-default" href="{SITE}{fr_path}">
<meta property="og:type" content="{'profile' if page == 'home' else 'article'}">
<meta property="og:site_name" content="Ethan Blombou">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="{c["og_locale"]}">
<meta property="og:image" content="{SITE}{asset("/assets/og.png")}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Ethan Blombou">
<meta name="twitter:card" content="summary_large_image">
{ICONS}
<link rel="stylesheet" href="{asset("/assets/css/style.css")}">
<script>document.documentElement.classList.add('js')</script>
{extra_head}</head>
<body class="page--{page}">
<a class="skip" href="#main">{ui["skip"]}</a>

<header class="top" id="top-of-page">
  <nav class="nav wrap" aria-label="{ui["nav_label"]}">
    <a class="nav__brand" href="{home}#home">{pix("mark", 16)}Ethan Blombou</a>
    <ul class="nav__links" id="nav-links">{nav_links}</ul>
    <div class="nav__tools">
{cv_button}      <a class="tool" href="{alt_path}" lang="{alt_lang}" hreflang="{alt_lang}" data-lang-link><span aria-hidden="true">{alt_lang.upper()}</span><span class="sr-only">{"English" if alt_lang == "en" else "Français"}</span></a>
      <button class="nav__toggle" type="button" aria-expanded="false" aria-controls="nav-links"><span class="nav__toggle-bars" aria-hidden="true"></span><span class="sr-only">{ui["menu"]}</span></button>
    </div>
  </nav>
  <div class="progress" aria-hidden="true"><span class="progress__bar"></span></div>
</header>

{body}

<footer class="footer">
  <div class="wrap footer__in">
    <p>© 2026 Ethan Blombou</p>
    <p>{c["footer"]["note"]}</p>
    <p><a href="#top-of-page">{ui["top"]} ↑</a></p>
  </div>
</footer>

{script_tags}
</body>
</html>
"""


def shead(title, id_, lead=""):
    lead_html = f'<p class="shead__lead">{lead}</p>' if lead else ""
    return f'<header class="shead"><h2 class="shead__t" id="{id_}">{title}</h2>{lead_html}</header>'


def night(c, title, text=""):
    """Le contact : sous l'horizon, dans la nuit. Le même en bas de toutes les pages."""
    ui, ct = c["ui"], c["contact"]
    text_html = f'<p class="night__text">{text}</p>' if text else ""
    cv_link = f'        <li><a class="link" href="{asset(CV)}" download>{SVG["down"]}{ui["cv"]}<span class="link__handle">{ui["cv_note"]}</span></a></li>\n' if CV else ""
    return f"""  <section class="night" id="contact" aria-labelledby="contact-title">
    <div class="horizon" aria-hidden="true"></div>
    <div class="wrap night__in">
      <div><h2 class="shead__t" id="contact-title">{title}</h2>{text_html}</div>
      <div class="night__mail">
        <a class="mail" href="mailto:{EMAIL}"><span class="sr-only">{ct["email_label"]} : </span>{EMAIL}</a>
        <button class="copy" type="button" data-copy="{EMAIL}" data-done="{ui["copied"]}">{ui["copy"]}</button>
        <span class="copy__status" role="status" aria-live="polite"></span>
      </div>
      <ul class="night__links">
        <li><a class="link" href="{LINKEDIN}" rel="noopener me">{SVG["linkedin"]}{ct["linkedin"]}<span class="link__handle">in/ethan-blombou</span></a></li>
        <li><a class="link" href="{GITHUB}" rel="noopener me">{SVG["github"]}{ct["github"]}<span class="link__handle">BuildRunnerFr</span></a></li>
{cv_link}      </ul>
    </div>
  </section>"""


def live_tag(c, p):
    return f'<span class="live"><i></i>{c["ui"]["status"]["live"]}</span>' if p["status"] == "live" else ""


def project_cover(cv, cls, sizes, eager=False):
    load = 'fetchpriority="high"' if eager else 'loading="lazy"'
    files = variants(cv["src"], cv["w"])
    many = f' srcset="{srcset(files)}" sizes="{sizes}"' if len(files) > 1 else ""
    focus = f' style="object-position:{cv["focus"]}"' if cv.get("focus") else ""
    return f'<img class="{cls}" src="{cv["src"]}"{many} alt="{escape(cv["alt"])}" width="{cv["w"]}" height="{cv["h"]}"{focus} {load} decoding="async">'


def rank_icon(rank):
    """Une coupe pour les quatre premières places, un drapeau pour les autres."""
    return "trophy" if int(rank["n"]) <= 4 else "flag"


def cover_kind(cv):
    """Une photo remplit sa tuile, un dessin en pixels se pose dessus sans cadre, une capture garde un cadre et une ombre."""
    return " cover--bleed" if cv.get("bleed") else " cover--art" if cv.get("art") else ""


def project_url(c, p):
    return ("/projets/" if c["lang"] == "fr" else "/en/projects/") + p["slug"] + "/"


# ---------- page d'accueil ----------

def home(c, gh):
    lang, ui = c["lang"], c["ui"]
    h, a, x, pr, sk, ct, lf, stt, jn, cz = (c[k] for k in ("hero", "about", "experience", "projects", "skills", "contact", "life", "stats", "journey", "certs"))
    months, nt = ui["months"], ui["net"]
    projects = pr["list"]
    by_key = {p["key"]: p for p in projects}
    opened_m = int(gh["account_opened"][5:7])
    facts_gh = {
        # « plus de 1 100 » : arrondi à la centaine en dessous
        "repos": gh["repos"], "public": gh["public_repos"], "contributions": f'{gh["contributions"] // 100 * 100:,}'.replace(",", " " if lang == "fr" else ","), "active": gh["active_days"],
        "opened": f'{("juin" if lang == "fr" else "June") if opened_m == 6 else months[opened_m - 1]} {gh["account_opened"][:4]}',
        "synced": day_label(gh["synced"], months),
    }

    def with_gh(text):
        text = text.format(**facts_gh)
        return nbsp_fr(text) if lang == "fr" else text

    # légende du réseau de l'en-tête : le script change la phrase quand le curseur est là
    net_cap = (
        f'<p class="netcap" id="net-cap" data-you="{escape(nt["you"])}" data-idle="{escape(nt["idle"])}">'
        f'<b>ospf</b><span>{nt["idle"]}</span></p>'
    )

    # en ce moment : ce qui est en cours, posé sur la route en pointillé ; {clé} devient le lien vers la page du projet
    nw = h["now"]
    to = {key: f'<a href="{project_url(c, p)}">{p["name"]}</a>' for key, p in by_key.items()}

    def now_item(it):
        side = 3 * max(len(PIX[it["icon"]]), len(PIX[it["icon"]][0]))     # trois points d'écran par case, quelle que soit l'icône
        return f'<li class="now__i"><span class="now__pix">{pix(it["icon"], side)}</span><p class="now__what">{it["what"].format(**to)}</p><p class="now__txt">{it["text"]}</p></li>'

    now = f'<div class="now"><h2 class="now__t">{nw["title"]}</h2><ul class="now__list">{"".join(now_item(it) for it in nw["items"])}</ul></div>'

    # mes hackathons, dans l'ordre, avec le classement quand il y en a un : la frise qui ouvre la partie Projets
    pm = pr["palmares"]

    def palm_item(key, when, hack, what=""):
        p = by_key[key]
        r = p.get("rank")
        top = bool(r) and rank_icon(r) == "trophy"
        if r:
            cup = pix("trophy", 26, "palm__cup") if top else ""
            rank_html = f'<span class="palm__rank">{cup}{r["n"]}<sup>{r["suffix"]}</sup></span>'
        else:
            rank_html = f'<span class="palm__rank palm__rank--word">{p["palm"]}</span>'
        return (
            f'<li class="palm__i{" palm__i--top" if top else ""}"><a href="{project_url(c, p)}">{rank_html}'
            f'<span class="palm__hack">{hack}</span><span class="palm__proj">{what or p["name"]}</span><span class="palm__date">{when}</span></a></li>'
        )

    palmares = (
        f'<div class="palm"><h3 class="palm__t">{pm["title"]}</h3><ol class="palm__list">'
        + "".join(palm_item(*it) for it in pm["items"]) + "</ol></div>"
    )

    # projets : une carte par projet, qui ouvre sa page. Un grand, quatre moyens, des rangées de trois,
    # et des moyens pour finir si la dernière rangée de trois n'est pas pleine
    last = len(projects) - 1
    wide = {1, 2, 3, 4} | set(range(last + 1 - {0: 0, 1: 4, 2: 2}[(last - 4) % 3], last + 1))

    def card(p, i):
        feat = bool(p.get("spotlight"))
        rank, plate, aw = p.get("rank"), p.get("tile"), p.get("award")
        hack = re.sub(r"<[^>]+>", "", aw["tag"]) if aw else ""
        # sous l'image : l'étiquette du classement, sinon le cadre du projet en toutes lettres
        if rank and aw:
            award = f'<p class="award-tag">{pix(rank_icon(rank), 14)}<span>{rank["badge"]} · {aw["tag"]}</span></p>'
        else:
            award = live_tag(c, p) or f'<p class="pc__tag">{p["tag"]}</p>'
        cv = p.get("card") or p["cover"]
        kind = "" if plate else cover_kind(cv)
        if plate == "rank" and rank.get("prizes"):
            won = "".join(f"<span><b>{pz[0]}</b> {pz[1]}</span>" for pz in rank["prizes"])
            cover = (
                f'<span class="plate plate--rank plate--wide">{pix("trophy", 60)}<span class="plate__won"><b>{rank["badge"]}</b>'
                f'<small>{hack}</small><span class="plate__prizes">{won}<small>{pr["credits"]}</small></span></span></span>'
            )
        elif plate == "rank":
            cover = f'<span class="plate plate--rank">{pix(rank_icon(rank), 36)}<b>{rank["n"]}<sup>{rank["suffix"]}</sup></b><small>{hack}</small></span>'
        elif plate == "logo":
            cover = f'<span class="plate">{logo(p["logos"][0][0], p["logos"][0][1], "plogo")}</span>'
        else:
            cover = project_cover(cv, "cover__img", "(min-width: 900px) 620px, 92vw" if feat else "(min-width: 1000px) 540px, (min-width: 640px) 46vw, 92vw")
        points = '<ul class="points">' + "".join(f"<li>{t}</li>" for t in p["highlights"]) + "</ul>" if feat else ""
        go = f'<span class="pc__go">{ui["see_project"]}{SVG["arrow"]}</span>' if feat else ""
        size = " pc--feat" if feat else " pc--wide" if i in wide else ""
        return f"""
        <li class="pc{size}{" pc--row" if i > 2 else ""}">
          <a class="pc__link" href="{project_url(c, p)}">
            <div class="cover{kind}" style="view-transition-name:cover-{p["key"]}">{cover}<span class="cover__open" aria-hidden="true">{SVG["arrow"]}</span></div>
            <div class="pc__body">
              {award}
              <div class="pc__head"><h3 class="pc__name">{p["name"]}</h3><p class="pc__period">{p["period"]}</p></div>
              <p class="pc__tagline">{p["tagline"]}</p>{points}{go}
            </div>
          </a>
        </li>"""

    cards = "".join(card(p, i) for i, p in enumerate(projects))

    # à propos : le portrait, une citation, une photo, deux petites tuiles
    quote = f"«\u00a0{a['quote']}\u00a0»" if lang == "fr" else f"“{a['quote']}”"
    based, spoken, quality = a["facts"]
    spoken_rows = "".join(
        f'<li><span>{part.split(" ", 1)[0].capitalize()}</span><span>{part.split(" ", 1)[1].strip("()")}</span></li>' for part in spoken[1].split(", ")
    )

    # parcours : expériences et formation sur un même fil
    def tile(stem, name):
        img = logo(stem, name)
        return f'<span class="logotile">{img}</span>' if img else ""

    def step(it, kind, current=False):
        when, _, place = it["dates"].partition(" · ")
        place_html = f'<span class="step__place">{place}</span>' if place else ""
        now = f'<span class="live"><i></i>{jn["now"]}</span>' if current else ""
        logos = tile(it["logo"], it["org"]) + (tile(it["logo2"], it["org2"]) if it.get("logo2") else "")
        bullets = "".join(f"<li>{b}</li>" for b in it.get("bullets", []))
        note = it.get("note")
        shots = "".join(photo(ph["stem"], ph["w"], ph["h"], ph, "84px", "shot shot--step") for ph in it.get("photos", []))
        extra = (
            (f'<ul class="points">{bullets}</ul>' if bullets else "")
            + (f'<p class="step__note"><span>{note["label"]}</span>{note["text"]}</p>' if note else "")
            + (f'<div class="step__shots">{shots}</div>' if shots else "")
        )
        return (
            f'<li class="step"><span class="step__dot" aria-hidden="true"></span>'
            f'<p class="step__when"><span class="step__kind">{jn["kinds"][kind]}</span><span class="step__dates">{when}</span>{place_html}{now}</p>'
            f'<div class="step__head"><div class="step__logos">{logos}</div><h3>{it["org"]}</h3><p class="step__org">{it.get("role") or it["what"]}</p></div>'
            f'<div class="step__body">{extra}</div></li>'
        )

    xp, edu = x["items"], x["edu"]
    steps = step(xp[0], "xp", True) + step(xp[1], "xp") + step(edu[0], "edu") + step(xp[2], "xp") + step(edu[2], "edu") + step(edu[1], "edu")

    # compétences : une ligne par domaine ; à côté, les certifications, en lignes elles aussi
    skillrows = "".join(
        f'<div class="skillrow"><h3>{g["name"]}</h3><ul class="skilllist">'
        + "".join(f"<li>{icon(slug)}{escape(name)}</li>" for name, slug in g["items"]) + "</ul></div>"
        for g in sk["groups"]
    )

    def cert(it):
        mark = (
            f'<img class="cert__mark" src="/assets/badges/{it["badge"]}.webp" alt="" width="160" height="160" loading="lazy" decoding="async">'
            if it.get("badge") else pix(it["icon"], 30, "cert__mark")
        )
        state = f'<span class="cert__state">{cz["progress"]}</span>' if it["state"] == "progress" else ""
        text = f'<span class="cert__text"><span class="cert__name">{it["name"]}</span><span class="cert__by">{it["by"]}</span></span>'
        return f'<li class="cert cert--{it["state"]}"><div class="cert__in">{mark}{text}{state}</div></li>'

    certs = "".join(cert(it) for it in cz["items"])

    # à côté : une étagère de mangas en volume, puis les autres centres d'intérêt
    def book(i, it):
        # la couverture : une image rangée dans assets/mangas/ (plusieurs largeurs), sinon le titre et l'auteur en toutes lettres
        files = [(w, f"/assets/mangas/{it['slug']}-{w}.webp") for w in (160, 320) if (ROOT / "assets" / "mangas" / f"{it['slug']}-{w}.webp").exists()]
        if files:
            front = (
                f'<span class="book__front book__front--art"><img src="{files[-1][1]}" srcset="{srcset(files)}" sizes="(min-width: 900px) 148px, 84px" '
                f'alt="{escape(it["title"])}, {escape(it["author"])}" width="320" height="480" loading="lazy" decoding="async"></span>'
            )
        else:
            front = f'<span class="book__front"><b>{it["title"]}</b><small>{it["author"]}</small></span>'
        return f'<li class="book book--{i % 4}"><div class="book__box"><span class="book__spine" aria-hidden="true">{it["title"]}</span>{front}</div></li>'

    sh = lf["shelf"]
    books = "".join(book(i, it) for i, it in enumerate(sh["items"]))
    hobby_icons = {"chess": "pawn", "foot": "ball", "piano": "piano", "ctf": "flag", "quant": "bars"}
    hobbies = "".join(f'<li class="hobby">{pix(hobby_icons[p["key"]], 34)}<h3>{p["name"]}</h3><p>{p["text"]}</p></li>' for p in lf["panels"])

    jsonld = json.dumps(
        {
            "@context": "https://schema.org", "@type": "Person", "name": "Ethan Blombou", "url": SITE + "/",
            "image": SITE + "/assets/ethan.jpg", "email": "mailto:" + EMAIL, "jobTitle": x["items"][0]["role"],
            "worksFor": {"@type": "Organization", "name": "Société Générale"},
            "alumniOf": [{"@type": "CollegeOrUniversity", "name": "IMT Atlantique"}, {"@type": "CollegeOrUniversity", "name": "IUT de Vélizy"}],
            "knowsLanguage": ["fr", "en", "es"], "sameAs": [LINKEDIN, GITHUB],
        },
        ensure_ascii=False,
    )

    body = f"""<main id="main">

  <section class="hero" id="home">
    <div class="wrap">
      <p class="badge"><span class="badge__dot" aria-hidden="true"></span>{h["badge"]}</p>
      <h1 class="pxname" id="pxname" data-text="Ethan Blombou"><span class="pxname__text">Ethan Blombou</span></h1>
      {net_cap}
      <div class="hero__row">
        <p class="hero__statement">{h["statement"]}</p>
        <div class="hero__side">
          <p class="hero__lead">{h["lead"]}</p>
          <div class="hero__cta">
            <a class="btn" href="#projects">{h["cta_projects"]}{SVG["arrow"]}</a>
            <span class="socials" role="group" aria-label="{escape(ui["socials"])}">
              <a href="{GITHUB}" rel="noopener me" aria-label="GitHub">{SVG["github"]}</a>
              <a href="{LINKEDIN}" rel="noopener me" aria-label="LinkedIn">{SVG["linkedin"]}</a>
              <a href="#contact" aria-label="{escape(ui["write"])}">{SVG["mail"]}</a>
            </span>
          </div>
        </div>
      </div>
      {now}
    </div>
  </section>

  <section class="section" id="projects" aria-labelledby="projects-title">
    <div class="wrap">
      {shead(pr["title"], "projects-title")}
      {palmares}
      <ul class="pcs">{cards}
      </ul>
    </div>
  </section>

  <section class="section" id="about" aria-labelledby="about-title">
    <div class="wrap">
      <div class="about__lead">
        <h2 class="shead__t" id="about-title">{a["title"]}</h2>
        <p class="about__big">{a["paragraphs"][0]}</p>
        <div class="about__more">{"".join(f"<p>{t}</p>" for t in a["paragraphs"][1:])}</div>
      </div>
      <div class="bento">
        <picture class="tile tile--portrait">
          <source type="image/webp" srcset="/assets/ethan-400.webp 400w, /assets/ethan-640.webp 640w" sizes="(min-width: 900px) 290px, 46vw">
          <img src="/assets/ethan.jpg" alt="{escape(h["photo_alt"])}" width="890" height="1205" loading="lazy" decoding="async">
        </picture>
        <blockquote class="tile tile--quote"><p>{quote}</p></blockquote>
        <div class="tile tile--heart">{pix("heart", 88)}<div><p class="tile__k">{quality[0]}</p><p class="tile__v">{quality[1]}</p></div></div>
        <div class="tile tile--photo">{photo(a["photo"]["stem"], a["photo"]["w"], a["photo"]["h"], a["photo"], "(min-width: 900px) 580px, 92vw", "shot")}</div>
        <div class="tile tile--facts">
          <div><p class="tile__k">{pix("pin", 22)}{based[0]}</p><p class="tile__v">{based[1]}</p></div>
          <div><p class="tile__k">{pix("chat", 22)}{spoken[0]}</p><ul class="tile__rows">{spoken_rows}</ul></div>
        </div>
      </div>
    </div>
  </section>

  <section class="section" id="journey" aria-labelledby="journey-title">
    <div class="wrap">
      {shead(jn["title"], "journey-title", x["intro"])}
      <ol class="steps">{steps}</ol>
    </div>
  </section>

  <section class="section" id="skills" aria-labelledby="skills-title">
    <div class="wrap">
      {shead(sk["title"], "skills-title")}
      <div class="know">
        <div class="skills">{skillrows}</div>
        <div class="certs"><h3>{cz["title"]}</h3><ul>{certs}</ul></div>
      </div>
    </div>
  </section>

  <section class="section" id="stats" aria-labelledby="stats-title">
    <div class="wrap">
      {shead(stt["title"], "stats-title", with_gh(stt["lead"]))}
      <div class="plots">
        <figure class="plot">
          <figcaption>{with_gh(stt["activity"])}</figcaption>
          <div class="heat" role="img" aria-label="{escape(with_gh(stt["activity_label"]))}">{heatmap(gh["days"], months)}</div>
          <p class="plot__note">{stt["activity_note"]}<span class="heat__key" aria-hidden="true">{stt["less"]}<i class="l0"></i><i class="l1"></i><i class="l2"></i><i class="l3"></i><i class="l4"></i>{stt["more"]}</span></p>
        </figure>
        <figure class="plot">
          <figcaption>{stt["languages"]}</figcaption>
          {lang_bar(gh["languages"], stt["other"], lang)}
          <p class="plot__note">{stt["languages_note"]}</p>
        </figure>
      </div>
    </div>
  </section>

  <section class="section" id="life" aria-labelledby="life-title">
    <div class="wrap">
      {shead(lf["title"], "life-title")}
      <div class="shelf">
        <div class="shelf__head"><div><h3>{sh["name"]}</h3><p>{sh["text"]}</p></div>
          <div class="shelf__nav"><span class="shelf__hint">{sh["hint"]}</span>
            <button class="round" type="button" data-nudge="-1" aria-label="{escape(sh["prev"])}">{SVG["back"]}</button>
            <button class="round" type="button" data-nudge="1" aria-label="{escape(sh["next"])}">{SVG["arrow"]}</button></div></div>
        <div class="shelf__row marquee" data-marquee data-speed="26"><ul class="books" aria-label="{escape(sh["label"])}">{books}</ul></div>
      </div>
      <ul class="hobbies">{hobbies}</ul>
    </div>
  </section>

{night(c, ct["title"], ct["text"])}

</main>"""
    return shell(
        c, title=c["meta"]["title"], description=c["meta"]["description"], path=c["path"], alt_path=c["other_path"], body=body, home="",
        extra_head=f'<script type="application/ld+json">{jsonld}</script>\n', scripts=("main", "pixel"),
    )


# ---------- page d'un projet ----------

def project_page(c, gh, p, prev, nxt, alt_path):
    lang, ui, pr = c["lang"], c["ui"], c["projects"]
    home_url = c["path"]
    repo = gh["public"].get(p.get("repo", ""))

    # boutons : le projet en ligne, puis le code (dépôt relevé sur GitHub, ou lien donné dans le contenu pour un projet d'équipe)
    repo_link = f'{GITHUB}/{p["repo"]}' if repo else p.get("url", "")
    buttons = f'<a class="btn" href="{p["site"]}" rel="noopener">{p.get("site_label") or ui["site"]}{SVG["arrow"]}</a>' if p.get("site") else ""
    line = " btn--line" if buttons else ""
    buttons += f'<a class="btn{line}" href="{repo_link}" rel="noopener">{SVG["github"]}{ui["repo"]}</a>' if repo_link else ""

    cv = p["cover"]
    cover = project_cover(cv, "cover__img", "(min-width: 960px) 600px, 92vw", True)
    cat = pr["cats"][p["cats"][0]]

    award = ""
    if p.get("rank") and p.get("award"):
        rk, aw = p["rank"], p["award"]
        prizes = "".join(f"<li><b>{pz[0]}</b><span>{pz[2]}</span></li>" for pz in rk.get("prizes", []))
        prizes = f'<ul class="award__prizes">{prizes}</ul>' if prizes else ""
        award = (
            f'<section class="award" aria-labelledby="award-title">{pix(rank_icon(rk), 72)}<div class="award__text">'
            f'<h2 class="award__place" id="award-title">{aw.get("place", rk["badge"])}</h2>'
            f'<p class="award__event">{aw["event"]}</p><p class="award__detail">{aw["detail"]}</p></div>{prizes}</section>'
        )

    # les faits que le récit ne donne pas d'emblée ; vide quand ils répéteraient le texte
    facts = '<ul class="hl">' + "".join(f"<li>{t}</li>" for t in p["highlights"]) + "</ul>" if p["highlights"] and not p.get("spotlight") else ""

    # la vidéo d'abord (la meilleure preuve), le récit, puis ma partie
    blocks = []
    if p.get("video"):
        v = p["video"]
        blocks.append(
            f'<figure class="shot"><video controls muted playsinline preload="metadata" poster="{v["poster"]}" '
            f'width="{v["w"]}" height="{v["h"]}" aria-label="{escape(v["alt"])}"><source src="{v["src"]}" type="video/mp4"></video>'
            f'<figcaption>{v["caption"]}</figcaption></figure>'
        )
    blocks += [f'<section class="pp__block"><h2>{title}</h2><p>{text}</p></section>' for title, text in p.get("story", [])]
    if p.get("part"):
        blocks.append(f'<section class="callout"><h2>{ui["my_part"]}</h2><p>{p["part"]}</p></section>')
    if p.get("shot"):
        sh = p["shot"]
        blocks.append(
            f'<figure class="shot shot--framed"><img src="{sh["src"]}" srcset="{srcset(variants(sh["src"], sh["w"]))}" sizes="(min-width: 960px) 700px, 92vw" '
            f'alt="{escape(sh["alt"])}" width="{sh["w"]}" height="{sh["h"]}" loading="lazy" decoding="async"><figcaption>{sh["caption"]}</figcaption></figure>'
        )
    shots = p.get("photos") or ([p["photo"]] if p.get("photo") else [])
    if p.get("gallery"):
        shots = next(it for it in c["experience"]["items"] if it["logo"] == p["gallery"]).get("photos", [])
    if shots:
        blocks.append(
            f'<div class="gallery gallery--{len(shots)}{" gallery--tall" if shots[0]["h"] > shots[0]["w"] else ""}">'
            + "".join(photo(ph["stem"], ph["w"], ph["h"], ph, "(min-width: 960px) 340px, (min-width: 620px) 46vw, 90vw", "shot") for ph in shots) + "</div>"
        )
    if p.get("note"):
        blocks.append(f'<p class="pp__note">{p["note"]}</p>')

    flow = ""
    if p.get("flow"):
        rows = "".join(f"<li><h3>{name}</h3><p class=\"flow__tech\">{tech}</p><p>{text}</p></li>" for name, tech, text in p["flow"])
        flow = f'<section class="flow" aria-labelledby="flow-title"><h2 id="flow-title">{ui["how"]}</h2><ol>{rows}</ol></section>'

    logos = "".join(logo(stem, name, "plogo") for stem, name in p["logos"])
    logos = f'<div class="side__logos">{logos}</div>' if logos else ""
    langs = f'<div class="side__block"><h2>{ui["languages"]}</h2>{lang_bar(repo["languages"], c["stats"]["other"], lang)}</div>' if repo and repo["languages"] else ""
    side = f"""
      <aside class="side">
        <div class="side__block"><h2>{ui["context"]}</h2><p>{p["context"]}</p>{logos}</div>
        <div class="side__block"><h2>{ui["period"]}</h2><p>{p["period"]}</p></div>
        <div class="side__block"><h2>{ui["stack"]}</h2><p>{", ".join(escape(t) for t in p["tags"])}</p></div>
        {langs}
      </aside>"""

    def neighbour(q, label, cls):
        return f'<a class="neigh neigh--{cls}" href="{project_url(c, q)}"><span>{label}</span><strong>{q["name"]}</strong></a>'

    body = f"""<main id="main" class="pp">
  <div class="wrap">
    <a class="back" href="{home_url}#projects">{SVG["back"]}{ui["all_projects"]}</a>
    <div class="pp__head">
      <div class="pp__intro">
        <p class="pp__meta">{cat} · {ui["kinds"][p["kind"]]}{live_tag(c, p)}</p>
        <h1 class="pp__title">{p["name"]}</h1>
        <p class="pp__tagline">{p["tagline"]}</p>
        <p class="pp__sum">{p["desc"]}</p>
        {f'<div class="pp__btns">{buttons}</div>' if buttons else ""}
      </div>
      <div class="cover{cover_kind(cv)}" style="view-transition-name:cover-{p["key"]}">{cover}</div>
    </div>
    {award}
    {facts}
    {flow}
    <div class="pp__grid">
      <div class="pp__main">{"".join(blocks)}</div>{side}
    </div>
    <nav class="pp__nav" aria-label="{escape(ui["all_projects"])}">{neighbour(prev, ui["prev_project"], "prev")}{neighbour(nxt, ui["next_project"], "next")}</nav>
  </div>

{night(c, ui["contact_cta"])}

</main>"""
    return shell(
        c, title=f'{p["name"]} · Ethan Blombou', description=short(p["desc"]), path=project_url(c, p), alt_path=alt_path, body=body, home=home_url, page="project",
    )


def render_404(c):
    ui = c["ui"]
    return f"""<!doctype html>
<html lang="{c["lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>404 · Ethan Blombou</title>
<meta name="robots" content="noindex">
<meta name="theme-color" content="{THEME}">
{ICONS}
<link rel="stylesheet" href="{asset("/assets/css/style.css")}">
</head>
<body class="nf">
<main class="nf__in">
  <p class="nf__code pxname" id="pxname" data-text="404" aria-hidden="true"><span class="pxname__text">404</span></p>
  <h1 class="nf__title">{ui["nf_title"]}</h1>
  <p class="nf__text">{ui["nf_text"]}</p>
  <p><a class="btn btn--accent" href="/">{ui["nf_back"]}{SVG["arrow"]}</a></p>
</main>
<script src="{asset("/assets/js/pixel.js")}" defer></script>
</body>
</html>
"""


def main():
    gh = json.loads((ROOT / "content" / "github.json").read_text(encoding="utf-8"))
    contents = {}
    for lang in ("fr", "en"):
        c = json.loads((ROOT / "content" / f"{lang}.json").read_text(encoding="utf-8"))
        contents[lang] = walk(c, lambda t: nbsp_fr(curly(t))) if lang == "fr" else walk(c, curly)

    # plan du site : la date d'une page ne bouge que si son texte a changé (les numéros de version des fichiers ne comptent pas)
    plan = ROOT / "sitemap.xml"
    dates = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", plan.read_text(encoding="utf-8"))) if plan.exists() else {}
    urls = []

    def write(dest, url, text):
        def bare(s):
            return re.sub(r"\?v=[0-9a-f]{10}", "", s)

        same = dest.exists() and bare(dest.read_text(encoding="utf-8")) == bare(text)
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")
        urls.append((SITE + url, dates.get(SITE + url) if same and SITE + url in dates else date.today().isoformat()))

    for lang, out in (("fr", "index.html"), ("en", "en/index.html")):
        c, other = contents[lang], contents["en" if lang == "fr" else "fr"]
        write(ROOT / out, c["path"], home(c, gh))
        projects = c["projects"]["list"]
        for i, p in enumerate(projects):
            twin = next(q for q in other["projects"]["list"] if q["key"] == p["key"])
            page = project_page(c, gh, p, projects[i - 1], projects[(i + 1) % len(projects)], project_url(other, twin))
            write(ROOT / project_url(c, p).strip("/") / "index.html", project_url(c, p), page)
        print("écrit", out, "et", len(projects), "pages de projet")
    (ROOT / "404.html").write_text(render_404(contents["fr"]), encoding="utf-8")
    plan.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls)
        + "</urlset>\n",
        encoding="utf-8",
    )
    print("écrit 404.html et sitemap.xml")


if __name__ == "__main__":
    main()
