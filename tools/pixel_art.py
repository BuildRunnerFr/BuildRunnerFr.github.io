#!/usr/bin/env python3
"""Dessine les deux décors en pixels du site, et les écrit dans assets/.

  python3 tools/pixel_art.py

- assets/pixel-cloud.svg   : le fond tramé derrière les couvertures des projets
- assets/pixel-horizon.svg : la mer, le soleil et le phare au-dessus du pied de page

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


if __name__ == "__main__":
    for name, text in (("pixel-cloud.svg", cloud()), ("pixel-horizon.svg", horizon())):
        path = ROOT / "assets" / name
        path.write_text(text, encoding="utf-8")
        print(f"{name} : {len(text) // 1024} Ko")
