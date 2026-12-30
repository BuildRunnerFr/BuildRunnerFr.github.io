#!/usr/bin/env python3
"""Dessine les décors et les scènes en pixels du site, et les écrit dans assets/.

  python3 tools/pixel_art.py

- assets/pixel-cloud.svg   : le fond tramé derrière les couvertures des projets
- assets/pixel-horizon.svg : la mer, le soleil et le phare au-dessus du contact
- assets/pixel-nodehop.svg, pixel-slidebank.svg, pixel-amnesia.svg, pixel-tac.svg : les scènes des projets, posées sur le fond tramé

Tout est calculé ici (aucune image extérieure) : chaque décor est une grille de cases,
et les cases voisines de même couleur sont regroupées pour garder des fichiers légers.
"""
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PAPER = "#ffffff"
SOFT = "#eeecff"
LIGHT = "#c9c5ff"
MID = "#9d95fb"
ACCENT = "#5b4ff0"
DEEP = "#3a2fb8"
NIGHT = "#211c5c"
DARK = "#14122e"
SUN = "#ffd27a"
SUN_2 = "#ffb86b"

# trame ordonnée 4 × 4 : pour passer d'une couleur à l'autre sans dégradé
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dither(x, y, t):
    """True si la case (x, y) prend la deuxième couleur, pour un mélange t entre 0 et 1."""
    return t > (BAYER[y % 4][x % 4] + 0.5) / 16


def svg(grid, cell, background=None, aspect="xMidYMid slice"):
    """Grille de couleurs (None = vide) → SVG, une forme par couleur, les cases voisines fusionnées."""
    rows, cols = len(grid), len(grid[0])
    paths = {}
    for y, row in enumerate(grid):
        x = 0
        while x < cols:
            color = row[x]
            start = x
            while x < cols and row[x] == color:
                x += 1
            if color and color != background:
                paths.setdefault(color, []).append(f"M{start * cell} {y * cell}h{(x - start) * cell}v{cell}h-{(x - start) * cell}z")
    w, h = cols * cell, rows * cell
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" preserveAspectRatio="{aspect}" shape-rendering="crispEdges">']
    if background:
        out.append(f'<rect width="{w}" height="{h}" fill="{background}"/>')
    for color, d in paths.items():
        out.append(f'<path fill="{color}" d="{"".join(d)}"/>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def noise_field(cols, rows, seed, scale):
    """Bruit lisse entre 0 et 1 : des valeurs au hasard sur une grille large, adoucies entre les points."""
    rnd = random.Random(seed)
    gw, gh = cols // scale + 3, rows // scale + 3
    pts = [[rnd.random() for _ in range(gw)] for _ in range(gh)]

    def smooth(t):
        return t * t * (3 - 2 * t)

    field = []
    for y in range(rows):
        fy, iy = math.modf(y / scale)
        iy = int(iy)
        line = []
        for x in range(cols):
            fx, ix = math.modf(x / scale)
            ix = int(ix)
            a, b = pts[iy][ix], pts[iy][ix + 1]
            c, d = pts[iy + 1][ix], pts[iy + 1][ix + 1]
            sx, sy = smooth(fx), smooth(fy)
            line.append((a + (b - a) * sx) * (1 - sy) + (c + (d - c) * sx) * sy)
        field.append(line)
    return field


def cloud():
    """Fond des couvertures : des nappes violettes tramées sur un fond très clair."""
    cols, rows = 160, 100
    big = noise_field(cols, rows, 7, 34)
    small = noise_field(cols, rows, 21, 11)
    grid = []
    for y in range(rows):
        line = []
        for x in range(cols):
            v = big[y][x] * 0.78 + small[y][x] * 0.22
            v = (v - 0.34) / 0.42          # recentre : une bonne moitié du fond reste claire
            if v <= 0:
                line.append(SOFT)
            elif v < 0.5:
                line.append(LIGHT if dither(x, y, v * 2) else SOFT)
            elif v < 1:
                line.append(MID if dither(x, y, (v - 0.5) * 2) else LIGHT)
            else:
                line.append(ACCENT if dither(x, y, min(1, (v - 1) * 2.4)) else MID)
        grid.append(line)
    return svg(grid, 6, background=SOFT)


def horizon():
    """Pied de page : le ciel qui se teinte, le soleil à demi couché, une île et son phare, la mer qui fonce."""
    cols, rows = 320, 44
    sea = 26                               # première rangée de mer
    sun_x, sun_r = 176, 10
    grid = [[None] * cols for _ in range(rows)]

    # ciel : du blanc vers le violet clair, en trame
    for y in range(sea):
        t = max(0.0, (y - 6) / (sea - 6))
        for x in range(cols):
            glow = max(0.0, 1 - abs(x - sun_x) / 90) * 0.25      # un peu plus de couleur autour du soleil
            v = t * 1.25 + glow * t
            if v < 0.62:
                grid[y][x] = SOFT if dither(x, y, v / 0.62) else None
            else:
                grid[y][x] = LIGHT if dither(x, y, min(1, (v - 0.62) / 0.75)) else SOFT

    # quelques nuages plats
    for cx, cy, half in ((52, 9, 13), (238, 13, 16), (118, 17, 9), (292, 7, 8)):
        for dy, shrink in ((0, 4), (1, 0), (2, 2)):
            for x in range(cx - half + shrink, cx + half - shrink):
                if 0 <= x < cols:
                    grid[cy + dy][x] = PAPER if dy < 2 else SOFT

    # soleil : un demi-disque posé sur la ligne d'horizon
    for y in range(sea - sun_r, sea):
        for x in range(sun_x - sun_r, sun_x + sun_r + 1):
            d = math.hypot(x - sun_x + 0.5, y - sea + 0.5)
            if d <= sun_r:
                grid[y][x] = SUN_2 if d > sun_r - 1.6 and dither(x, y, 0.5) else SUN

    # mer : du violet vif au bleu nuit, par bandes tramées, puis la couleur du pied de page
    bands = [ACCENT, DEEP, NIGHT, DARK]
    depth = rows - sea
    for y in range(sea, rows):
        t = (y - sea) / (depth - 2) * (len(bands) - 1)
        i = min(len(bands) - 2, int(t))
        f = min(1.0, t - i)
        for x in range(cols):
            grid[y][x] = bands[i + 1] if dither(x + y // 2, y, f) else bands[i]
    for x in range(cols):
        grid[rows - 1][x] = DARK

    # reflet du soleil : des traits clairs qui se raréfient
    rnd = random.Random(4)
    for y in range(sea, sea + 9):
        spread = sun_r - 1 - (y - sea) // 2
        for x in range(sun_x - spread, sun_x + spread + 1):
            if rnd.random() < 0.62 - (y - sea) * 0.055 and (x + y) % 2 == 0:
                grid[y][x] = SUN if y < sea + 3 else LIGHT
    # quelques crêtes de vagues
    for _ in range(46):
        y = rnd.randrange(sea + 1, rows - 5)
        x = rnd.randrange(0, cols - 6)
        for k in range(rnd.randrange(2, 6)):
            grid[y][x + k] = MID if y < sea + 6 else ACCENT

    # île basse, à gauche du soleil
    base = 122
    profile = [1, 1, 2, 2, 3, 3, 3, 4, 4, 4, 5, 5, 5, 5, 4, 4, 4, 3, 3, 3, 3, 2, 2, 2, 1, 1, 1, 1]
    for k, height in enumerate(profile):
        for y in range(sea - height, sea + 1):
            grid[y][base + k] = DARK
    # phare : une tour rayée, une lanterne allumée
    lx, top = base + 11, sea - 5 - 11
    for y in range(top + 3, sea - 4):
        stripe = ((y - top) // 3) % 2 == 0
        for x in (lx, lx + 1, lx + 2):
            grid[y][x] = PAPER if stripe else ACCENT
    for x in range(lx - 1, lx + 4):
        grid[top + 2][x] = DARK                 # galerie
    for x in (lx, lx + 1, lx + 2):
        grid[top + 1][x] = SUN                  # lanterne
        grid[top][x] = DARK                     # toit
    grid[top - 1][lx + 1] = DARK
    # faisceau, vers la gauche, en pointillé
    for k in range(1, 15):
        if k % 2:
            grid[top + 1][lx - 1 - k] = SUN
    # deux oiseaux
    for bx, by in ((206, 8), (215, 11)):
        for dx in (0, 1, 3, 4):
            grid[by][bx + dx] = NIGHT
        grid[by + 1][bx + 2] = NIGHT

    return svg(grid, 6, aspect="xMidYMax slice")


# ---------- scènes des projets ----------
# Une grille de 84 × 52 cases transparente : ses cases ont la taille de celles du fond tramé, qui reste visible derrière.
COLS, ROWS = 84, 52
INK = "#0b0d0e"


class Scene:
    def __init__(self):
        self.grid = [[None] * COLS for _ in range(ROWS)]
        self.extra = []                    # morceaux animés, ajoutés tels quels

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if 0 <= xx < COLS and 0 <= yy < ROWS:
                    self.grid[yy][xx] = color

    def box(self, x, y, w, h, fill, line=INK, round_=True):
        """Un rectangle plein, cerné d'une case d'encre ; les coins sont rabotés."""
        self.rect(x, y, w, h, line)
        self.rect(x + 1, y + 1, w - 2, h - 2, fill)
        if round_:
            for cx, cy in ((x, y), (x + w - 1, y), (x, y + h - 1), (x + w - 1, y + h - 1)):
                self.grid[cy][cx] = None

    def shade(self, x, y, w, h, color, amount):
        """Une ombre tramée."""
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                if dither(xx, yy, amount):
                    self.grid[yy][xx] = color

    def draw(self, x, y, rows, colors):
        for dy, row in enumerate(rows):
            for dx, ch in enumerate(row):
                if ch in colors:
                    self.grid[y + dy][x + dx] = colors[ch]

    def svg(self, style=""):
        text = svg(self.grid, 10)
        head, rest = text.split("\n", 1)
        head = head.replace(f"0 0 {COLS * 10} {ROWS * 10}", f"0 0 {COLS * 10} 525")
        return head + "\n" + (f"<style>{style}</style>\n" if style else "") + rest.replace("</svg>", "".join(self.extra) + "</svg>")


def arc(x0, x1, base, height, step=2):
    """Une route en pointillé qui monte puis redescend, une case sur deux."""
    pts = []
    for x in range(x0, x1 + 1):
        t = (x - x0) / (x1 - x0)
        pts.append((x, round(base - height * (1 - (2 * t - 1) ** 2))))
    line = [pts[0]]                        # on comble les marches pour garder un écart régulier
    for x, y in pts[1:]:
        px, py = line[-1]
        while abs(y - py) > 1:
            py += 1 if y > py else -1
            line.append((px, py))
        line.append((x, y))
    return line[::step], line


def traveller(line, seconds, body):
    """Un objet qui suit la route case par case, puis attend : il s'arrête si le visiteur préfère moins de mouvement."""
    values = ";".join(f"{x * 10} {y * 10}" for x, y in line)
    n = len(line)
    times = ";".join(f"{0.08 + 0.62 * i / (n - 1):.4f}" for i in range(n))
    first, last = f"{line[0][0] * 10} {line[0][1] * 10}", f"{line[-1][0] * 10} {line[-1][1] * 10}"
    return (
        f'<g class="go"><animateTransform attributeName="transform" type="translate" calcMode="discrete" dur="{seconds}s" repeatCount="indefinite" '
        f'values="{first};{values};{last}" keyTimes="0;{times};1"/>{body}</g>'
    )


def floor(s, y, x0=5, x1=79):
    """Le sol : un trait d'encre, puis une trame qui s'efface."""
    s.rect(x0, y, x1 - x0, 1, INK)
    for k in range(1, 4):
        for x in range(x0 + k * 2, x1 - k * 2):
            if dither(x, y + k, 0.66 - k * 0.16):
                s.grid[y + k][x] = MID


def nodehop():
    """Le portable dort, la route passe le travail à une machine qui reste allumée."""
    s = Scene()
    dots, line = arc(24, 63, 15, 8)
    for x, y in dots:
        s.grid[y][x] = ACCENT
    # le portable : écran éteint, capot qui se ferme
    s.box(10, 21, 28, 17, NIGHT)
    s.shade(12, 23, 24, 13, DARK, 0.5)
    s.rect(6, 38, 36, 3, INK)
    s.rect(7, 38, 34, 2, LIGHT)
    s.rect(20, 38, 8, 1, MID)
    s.draw(17, 25, ["llll....", "...l....", "..l.....", ".l...lll", "llll...l", "......l.", ".....lll"], {"l": LIGHT})
    # la machine toujours allumée : trois étages, leurs voyants, et l'agent qui travaille en haut
    for y, h in ((15, 11), (25, 9), (33, 9)):
        s.box(50, y, 26, h, PAPER, round_=False)
        s.rect(51, y + h - 2, 24, 1, SOFT)
        if h == 9:
            s.rect(53, y + 3, 9, 1, LIGHT)
            s.rect(53, y + 5, 6, 1, LIGHT)
        s.rect(72, y + 3, 2, 2, SUN if h == 11 else ACCENT)
        s.rect(68, y + 3, 2, 2, ACCENT)
    s.rect(52, 17, 14, 7, NIGHT)
    s.draw(54, 18, ["a.........", ".a........", "..a.......", ".a........", "a..lllll.."], {"a": SUN, "l": LIGHT})
    floor(s, 41)
    s.extra.append(traveller(line, 5, '<path fill="#0b0d0e" d="M-20 -20h50v50h-50z"/><path fill="#ffd27a" d="M-10 -10h30v30h-30z"/>'))
    s.extra.append('<path class="led" fill="#ffffff" d="M719 179h22v22h-22z"/>')
    return s.svg(".led{animation:b 1.2s steps(1) infinite}@keyframes b{50%{opacity:0}}@media (prefers-reduced-motion:reduce){.led{animation:none;opacity:0}.go{display:none}}")


def slidebank():
    """Une banque au milieu d'un cercle qui arrête les attaques."""
    s = Scene()
    cx, cy, rad = 41.5, 25.5, 22.5
    for y in range(ROWS):                  # l'intérieur du cercle, plus clair
        for x in range(COLS):
            if math.hypot(x - cx, y - cy) < rad - 1:
                s.grid[y][x] = PAPER
    n = 52
    for k in range(n):
        a = 2 * math.pi * k / n
        x, y = round(cx + rad * math.cos(a)), round(cy + rad * math.sin(a))
        if 0 <= y < ROWS:
            s.grid[y][x] = ACCENT
    # le fronton, les colonnes, les marches
    for k in range(9):
        s.rect(40 - k * 2, 11 + k, 4 + k * 4, 1, INK)
        if k > 1:
            s.rect(42 - k * 2, 11 + k, k * 4, 1, ACCENT)
    s.rect(23, 20, 38, 2, INK)
    s.rect(24, 20, 36, 1, LIGHT)
    s.draw(38, 14, ["..####..", ".#oooo#.", ".#oooo#.", ".#oooo#.", "..####.."], {"#": INK, "o": SUN})
    for k in range(4):
        x = 26 + k * 9
        s.box(x, 22, 5, 14, SOFT, round_=False)
        s.rect(x + 3, 23, 1, 12, LIGHT)
    s.rect(24, 36, 36, 1, INK)
    s.rect(22, 37, 40, 3, INK)
    s.rect(23, 37, 38, 2, LIGHT)
    s.rect(24, 37, 36, 1, PAPER)
    # les attaques, arrêtées net au bord
    for x, y, dx, dy in ((13, 12, -1, -1), (8, 27, -1, 0), (14, 40, -1, 1), (69, 11, 1, -1), (74, 24, 1, 0), (69, 39, 1, 1)):
        s.rect(x, y, 3, 3, INK)
        s.rect(x + 1, y + 1, 1, 1, SUN)
        for k in range(1, 4):
            tx, ty = x + 1 + dx * (1 + k * 2), y + 1 + dy * (1 + k * 2)
            if 0 <= tx < COLS and 0 <= ty < ROWS:
                s.grid[ty][tx] = DEEP if k < 3 else MID
    return s.svg()


def amnesia():
    """Deux rayons de magasin : le carton part de celui qui en a trop vers celui qui en manque."""
    s = Scene()
    dots, line = arc(25, 59, 14, 7)
    for x, y in dots:
        s.grid[y][x] = ACCENT

    def shelf(x0, holes):
        s.box(x0, 15, 32, 27, PAPER, round_=False)
        s.rect(x0 + 1, 16, 30, 25, SOFT)
        for row in range(3):
            base = 23 + row * 8
            s.rect(x0, base, 32, 1, INK)
            for col in range(5):
                if (row, col) in holes:
                    continue
                x = x0 + 2 + col * 6
                color = (ACCENT, MID, DEEP)[(row * 2 + col) % 3]
                s.box(x, base - 5, 5, 5, color, round_=False)
                s.rect(x + 2, base - 4, 1, 2, PAPER)

    shelf(6, {(0, 3)})
    shelf(46, {(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 0), (2, 1), (2, 4)})
    floor(s, 42, 3, 81)
    s.extra.append(traveller(line, 5, '<path fill="#0b0d0e" d="M-20 -20h50v50h-50z"/><path fill="#ffd27a" d="M-10 -10h30v30h-30z"/><path fill="#ffffff" d="M0 -10h10v20h-10z"/>'))
    return s.svg("@media (prefers-reduced-motion:reduce){.go{display:none}}")


def stamp(rows, colors, x0, y0):
    """Un petit dessin de cases, placé autour du point qui se déplace."""
    d = {}
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in colors:
                d.setdefault(colors[ch], []).append(f"M{(x + x0) * 10} {(y + y0) * 10}h10v10h-10z")
    return "".join(f'<path fill="{color}" d="{"".join(parts)}"/>' for color, parts in d.items())


def tac():
    """Un commentaire sous une vidéo, le robot au milieu, et la lettre qui arrive en message privé."""
    s = Scene()
    dots, line = arc(17, 67, 10, 7)
    for x, y in dots:
        s.grid[y][x] = ACCENT
    # à gauche, la vidéo et ses commentaires
    s.box(8, 13, 19, 29, NIGHT)
    s.rect(10, 15, 15, 13, ACCENT)
    s.draw(15, 18, ["w....", "www..", "wwww.", "wwwww", "wwww.", "www..", "w...."], {"w": PAPER})
    for y, color, w in ((30, MID, 8), (34, SUN, 5), (38, MID, 7)):
        s.rect(10, y, 2, 2, color)
        s.rect(13, y, w, 1, LIGHT)
    # le commentaire qui compte sort de l'écran
    s.box(18, 30, 15, 8, PAPER)
    s.rect(20, 32, 10, 1, ACCENT)
    s.rect(20, 34, 6, 1, LIGHT)
    s.draw(19, 37, ["#oo#", "#o#.", "##.."], {"#": INK, "o": PAPER})
    # le robot
    s.rect(42, 19, 1, 5, INK)
    s.box(41, 17, 3, 3, SUN, round_=False)
    s.box(36, 23, 13, 11, ACCENT)
    s.rect(35, 27, 1, 3, INK)
    s.rect(49, 27, 1, 3, INK)
    s.rect(38, 25, 9, 7, NIGHT)
    s.draw(38, 25, [".........", "..o...o..", "..o...o..", ".........", "..o...o..", "...ooo...", "........."], {"o": SUN})
    s.box(38, 33, 9, 7, LIGHT, round_=False)
    s.rect(40, 35, 5, 1, ACCENT)
    s.rect(40, 37, 3, 1, MID)
    s.rect(39, 40, 2, 2, INK)
    s.rect(44, 40, 2, 2, INK)
    # à droite, le message privé et son lien
    s.box(57, 13, 19, 29, PAPER)
    s.rect(58, 14, 17, 5, SOFT)
    s.rect(60, 15, 3, 3, ACCENT)
    s.rect(64, 16, 7, 1, MID)
    s.rect(58, 19, 17, 1, LIGHT)
    s.rect(59, 22, 9, 4, SOFT)
    s.rect(61, 24, 5, 1, MID)
    s.rect(61, 28, 13, 8, ACCENT)
    s.draw(62, 29, [".www...www.", "w...w.w...w", "w..wwwww..w", "w...w.w...w", ".www...www."], {"w": PAPER})
    s.rect(64, 39, 5, 1, LIGHT)
    s.box(72, 11, 6, 6, SUN)
    floor(s, 42, 3, 81)
    s.extra.append(traveller(line, 5, stamp(["#########", "##ooooo##", "#o#ooo#o#", "#oo###oo#", "#ooooooo#", "#########"], {"#": INK, "o": SUN}, -4, -2)))
    return s.svg("@media (prefers-reduced-motion:reduce){.go{display:none}}")


if __name__ == "__main__":
    dessins = (("pixel-cloud.svg", cloud()), ("pixel-horizon.svg", horizon()), ("pixel-nodehop.svg", nodehop()), ("pixel-slidebank.svg", slidebank()), ("pixel-amnesia.svg", amnesia()), ("pixel-tac.svg", tac()))
    for name, text in dessins:
        path = ROOT / "assets" / name
        path.write_text(text, encoding="utf-8")
        print(f"{name} : {len(text) // 1024} Ko")
