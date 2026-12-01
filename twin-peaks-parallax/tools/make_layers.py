#!/usr/bin/env python3
"""
Twin Peaks – Depth Parallax: Ebenen-Generator.

Alle Ebenen werden in EINEM gemeinsamen 3D-Raum definiert, der exakt der
After-Effects-Kamera entspricht (Comp 1920x1080, Kamera-Preset 50 mm,
Zoom = 2666,67 px). Jede Ebene ist eine flache Karte in Tiefe D (Abstand
zur Startposition der Kamera). Daraus ergeben sich Z-Position und Skalierung
für AE automatisch (siehe manifest.json / README).

Begriffe
  D    Tiefe der Ebene (Weltkoordinate entlang der Kameraachse, Start-Kamera = 0)
  ref  Kameraposition, an der die Leinwand der Ebene GENAU das Bild füllt
  cd   Kameraposition, aus der die Ebene "gezeichnet" wird (Design-Pixel = Bildpixel 1920x1080)

Ausgabe: svg/*.svg + manifest.json
"""
import json
import math
import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG_DIR = os.path.join(ROOT, "svg")

F = 8000 / 3            # AE 50-mm-Kamera bei 1920 px Breite -> Zoom 2666,67 px
DW = 16000.0            # Ebene des roten Fensters (Portal in die Black Lodge)
WIN_HW, WIN_HH = 200.0, 112.5   # halbe Fenstergröße in Welt-Einheiten (16:9)
R = DW - WIN_HW * F / 960       # Kameraposition, an der das Fenster das Bild füllt
CEND = DW + 40          # Endposition der Kamera (in der Lodge)
EYE = 100.0             # Augenhöhe der Kamera über dem Lodge-Boden
STREET = 450.0          # Augenhöhe der Kamera über der Straße der Stadt


# --------------------------------------------------------------------------- helpers
def n(v):
    s = f"{v:.2f}"
    s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def pts(p):
    return " ".join(f"{n(x)},{n(y)}" for x, y in p)


def poly(p, fill, extra=""):
    return f'<polygon points="{pts(p)}" fill="{fill}" {extra}/>'


def rect(x, y, w, h, fill, rx=0, extra=""):
    r = f' rx="{n(rx)}"' if rx else ""
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{r} fill="{fill}" {extra}/>'


def circ(x, y, r, fill, extra=""):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{fill}" {extra}/>'


def ell(x, y, rx, ry, fill, extra=""):
    return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(rx)}" ry="{n(ry)}" fill="{fill}" {extra}/>'


def path(d, fill, extra=""):
    return f'<path d="{d}" fill="{fill}" {extra}/>'


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def fir(x, by, h, w, n_t=6, rng=None, trunk=0.07):
    """Minimalistische Douglasie: gestapelte Dreiecke + Stamm."""
    top = by - h
    crown = h * (1 - trunk)
    right = []
    for i in range(1, n_t + 1):
        yi = top + crown * i / n_t
        wi = w / 2 * (0.22 + 0.78 * i / n_t)
        if rng:
            wi *= rng.uniform(0.88, 1.12)
        right.append((x + wi, yi))
        if i < n_t:
            right.append((x + wi * 0.45, yi))
    tw = max(w * 0.045, 0.6)
    right += [(x + tw, top + crown), (x + tw, by)]
    left = [(2 * x - px, py) for px, py in reversed(right)]
    return [(x, top)] + right + left


def ground(points, bottom, fill, extra=""):
    p = list(points) + [(points[-1][0], bottom), (points[0][0], bottom)]
    return poly(p, fill, extra)


def pleat_grad(gid, period, dark="#55060b", mid="#a3121b", hi="#d8303a"):
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="0" '
            f'x2="{n(period)}" y2="0" spreadMethod="repeat">'
            f'<stop offset="0" stop-color="{dark}"/><stop offset="0.28" stop-color="{mid}"/>'
            f'<stop offset="0.46" stop-color="{hi}"/><stop offset="0.58" stop-color="{mid}"/>'
            f'<stop offset="0.85" stop-color="#7a0a12"/><stop offset="1" stop-color="{dark}"/>'
            f'</linearGradient>')


def blur_filter(fid, sd):
    return (f'<filter id="{fid}" x="-50%" y="-50%" width="200%" height="200%">'
            f'<feGaussianBlur stdDeviation="{n(sd)}"/></filter>')


def radial(gid, color, op0, op1=0.0):
    return (f'<radialGradient id="{gid}"><stop offset="0" stop-color="{color}" stop-opacity="{op0}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="{op1}"/></radialGradient>')


def road(c, y_from, col, dash="#bfae74", dash_op=0.55, half=300.0, cam=0.0):
    """Straße auf Bodenhöhe STREET. Ränder laufen durch den Fluchtpunkt (Bildmitte) ->
    auf jeder Ebene und aus jeder Kameraposition perspektivisch korrekt."""
    k = half / STREET
    y1 = c.hh + 5
    out = [poly([(-k * y_from, y_from), (k * y_from, y_from), (k * y1, y1), (-k * y1, y1)], col)]
    kd = 5.0 / STREET
    Ld = 140.0
    z_far = STREET * F / y_from
    z_near = STREET * F / y1
    i = int(z_near // Ld)
    while i * Ld < z_far:
        za, zb = max(i * Ld, z_near), min(i * Ld + Ld * 0.45, z_far)
        if zb > za:
            ya, yb = STREET * F / za, STREET * F / zb
            out.append(poly([(-kd * yb, yb), (kd * yb, yb), (kd * ya, ya), (-kd * ya, ya)], dash,
                            f'opacity="{dash_op}"'))
        i += 1
    return out


# --------------------------------------------------------------------------- layer registry
LAYERS = []


def layer(key, title, D, ref=0.0, cd=0.0, px=3840, group=""):
    def deco(fn):
        LAYERS.append(dict(key=key, title=title, D=D, ref=ref, cd=cd, px=px, build=fn, group=group))
        return fn
    return deco


class Ctx:
    def __init__(self, L):
        self.D, self.ref, self.cd = L["D"], L["ref"], L["cd"]
        k = (self.D - self.ref) / (self.D - self.cd)
        self.k = k
        self.hw, self.hh = 960 * k, 540 * k

    def ypx(self, world_y):
        """Welt-y (an dieser Tiefe) -> Design-Pixel."""
        return world_y * F / (self.D - self.cd)


# =========================================================================== HINTERGRUND
@layer("sky", "Himmel – statischer Horizont", 60000, group="Hintergrund")
def _sky(c):
    rng = random.Random(1)
    defs = ('<linearGradient id="sky" x1="0" y1="-540" x2="0" y2="540" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#09151b"/><stop offset="0.30" stop-color="#142c35"/>'
            '<stop offset="0.47" stop-color="#2f5357"/><stop offset="0.535" stop-color="#7b978f"/>'
            '<stop offset="0.58" stop-color="#a5b9b0"/><stop offset="1" stop-color="#b6c6be"/>'
            '</linearGradient>' + radial("halo", "#eae5d0", 0.22))
    b = [rect(-c.hw, -c.hh, 2 * c.hw, 2 * c.hh, "url(#sky)")]
    for _ in range(70):
        x, y = rng.uniform(-960, 960), rng.uniform(-540, -170)
        b.append(circ(x, y, rng.uniform(0.6, 1.5), "#e3ece8", f'opacity="{rng.uniform(0.25, 0.8):.2f}"'))
    b.append(circ(-560, -330, 150, "url(#halo)"))
    b.append(circ(-560, -330, 30, "#ece6d2"))
    return defs, b


@layer("mountains", "Berge – die zwei Gipfel", 40000, group="Hintergrund")
def _mountains(c):
    lit, shade, side = "#4b6c69", "#36524f", "#42625f"
    snow_l, snow_s = "#e2e9e4", "#b3c3be"
    b = []
    # rechter Berg (hinten)
    rpk = (300, -232)
    right = [(-60, 60), (40, 0), (120, -60), (210, -150), rpk, (400, -170), (520, -122),
             (680, -92), (840, -44), (1000, -12), (1000, 220), (-60, 220)]
    b.append(poly(right, lit))
    b.append(poly([rpk, (400, -170), (520, -122), (680, -92), (840, -44), (1000, -12), (1000, 220), (430, 220)], shade))
    # linker Berg (vorne)
    lpk = (-330, -262)
    left = [(-1000, -24), (-800, -92), (-640, -150), (-470, -205), lpk, (-230, -180), (-120, -95),
            (-20, -18), (70, 46), (70, 220), (-1000, 220)]
    b.append(poly(left, lit))
    b.append(poly([lpk, (-230, -180), (-120, -95), (-20, -18), (70, 46), (70, 220), (-190, 220)], shade))
    b.append(poly([(-640, -150), (-800, -92), (-1000, -24), (-1000, 220), (-560, 220)], side))

    def cap(pk, lp, rp, fac_x_at, depth):
        L = lerp(pk, lp, depth)
        Rr = lerp(pk, rp, depth)
        ys = (L[1] + Rr[1]) / 2
        jag = [lerp(Rr, L, t) for t in (0.2, 0.4, 0.6, 0.8)]
        jag = [(x, y + (10 if i % 2 == 0 else -4)) for i, (x, y) in enumerate(jag)]
        full = [pk, Rr] + jag + [L]
        out = [poly(full, snow_l)]
        fx = fac_x_at
        shade_pts = [pk, Rr] + [p for p in jag if p[0] > fx] + [(fx, ys + 6)]
        out.append(poly(shade_pts, snow_s))
        return out
    b += cap(rpk, (210, -150), (400, -170), 318, 0.42)
    b += cap(lpk, (-470, -205), (-230, -180), -316, 0.45)
    b.append(rect(-c.hw, 210, 2 * c.hw, c.hh - 210, "#3e5b58"))
    return "", b


@layer("clouds", "Wolken", 30000, group="Hintergrund")
def _clouds(c):
    col, under = "#dce5e0", "#b9c8c2"
    clouds = [(-700, -150, 380, 24), (-250, -188, 300, 20), (130, -118, 430, 26), (540, -176, 260, 18),
              (-960, -70, 330, 22), (-320, -392, 230, 16), (360, -330, 330, 18), (780, -92, 260, 20),
              (-560, -270, 200, 14)]
    b = []
    for x, y, w, h in clouds:
        b.append(rect(x, y + h * 0.35, w, h * 0.65, under, rx=h * 0.33, extra='opacity="0.9"'))
        b.append(rect(x, y, w, h * 0.8, col, rx=h * 0.4, extra='opacity="0.95"'))
        b.append(rect(x + w * 0.18, y - h * 0.55, w * 0.42, h * 0.8, col, rx=h * 0.4, extra='opacity="0.95"'))
    return "", b


@layer("ridge", "Ferne Waldkante", 24000, group="Hintergrund")
def _ridge(c):
    rng = random.Random(4)
    col = "#587671"
    base = lambda x: 30 - 26 * (x / 960) ** 2
    b = []
    xs = [(-c.hw - 20, base(-c.hw - 20))]
    x = -c.hw - 20
    while x < c.hw + 20:
        xs.append((x, base(x)))
        b.append(poly(fir(x, base(x) + 2, rng.uniform(14, 34), rng.uniform(9, 15), 4, rng), col))
        x += rng.uniform(6, 11)
    xs.append((c.hw + 20, base(c.hw + 20)))
    b.append(ground(xs, c.hh, col))
    return "", b


@layer("greatnorthern", "Klippe, Wasserfall & Hotel 'Great Northern'", 20000, group="Hintergrund")
def _gn(c):
    rng = random.Random(5)
    b = []
    b.append(ground([(-c.hw, 46), (-300, 47), (0, 45), (400, 47), (c.hw, 44)], c.hh, "#44615c"))
    cliff = [(-c.hw, -42), (-860, -46), (-700, -42), (-560, -34), (-472, -27), (-447, -24),
             (-440, 52), (-c.hw, 52)]
    b.append(poly(cliff, "#3c5854"))
    b.append(poly([(-472, -27), (-447, -24), (-440, 52), (-476, 52)], "#314a47"))
    # Wasserfall
    b.append(rect(-470, -26, 20, 78, "#e7efec"))
    for xx in (-466, -460, -455):
        b.append(rect(xx, -24, 1.2, 74, "#c6d6d2"))
    b.append(ell(-460, 51, 44, 7, "#e7efec", 'opacity="0.7"'))
    b.append(rect(-560, 50, 300, 3.5, "#8fb0ab"))
    # Hotel
    body = "#263837"
    b.append(rect(-770, -64, 250, 30, body))
    b.append(poly([(-775, -64), (-740, -80), (-560, -80), (-515, -64)], "#1f2f2e"))
    b.append(poly([(-700, -80), (-680, -94), (-660, -80)], "#1f2f2e"))
    b.append(poly([(-610, -80), (-590, -94), (-570, -80)], "#1f2f2e"))
    for row in (-58, -48, -40):
        x = -762
        while x < -528:
            if rng.random() < 0.72:
                b.append(rect(x, row, 3, 4, "#f1c86f"))
            x += 7
    return "", b


@layer("sawmill", "Sägewerk mit Rauch", 19000, group="Hintergrund")
def _saw(c):
    rng = random.Random(6)
    b = []
    b.append(ground([(170, 54), (300, 51), (600, 49), (c.hw, 42)], c.hh, "#3a5450"))
    b.append(ell(270, 57, 72, 4, "#6c8985"))
    for i in range(9):
        b.append(rect(220 + i * 11, 55.5, 7, 1.6, "#2a3b39"))
    stack = "#233534"
    b.append(rect(600, -74, 12, 126, stack))
    b.append(rect(632, -56, 10, 108, stack))
    smoke = [(606, -86, 8, .8), (614, -102, 11, .72), (628, -118, 14, .64), (648, -132, 16, .56),
             (674, -142, 18, .48), (704, -149, 19, .4), (736, -152, 18, .3)]
    for x, y, r, o in smoke:
        b.append(circ(x, y, r, "#c9d3cf", f'opacity="{o}"'))
    for x, y, r, o in [(637, -66, 6, .7), (644, -78, 8, .55), (656, -88, 10, .4)]:
        b.append(circ(x, y, r, "#c9d3cf", f'opacity="{o}"'))
    hall = "#2d4140"
    b.append(poly([(350, 52), (350, 14), (455, -8), (560, 14), (560, 52)], hall))
    b.append(poly([(560, 52), (560, 24), (660, 30), (660, 52)], "#283a39"))
    b.append(poly([(330, 52), (395, 18), (400, 21), (338, 52)], "#283a39"))
    for x in range(362, 552, 14):
        if rng.random() < 0.7:
            b.append(rect(x, 32, 6, 5, "#f0c46a"))
    return "", b


# =========================================================================== BLACK LODGE
# (liegt HINTER dem roten Fenster und ist immer von der Fassade verdeckt)
def lodge(key, title, D, px=3840):
    return layer(key, title, D, ref=R, cd=CEND, px=px, group="Black Lodge")


@lodge("lodge_back", "Lodge – Rückwand: roter Vorhang", 17200)
def _lback(c):
    defs = pleat_grad("pl", 64) + (
        '<radialGradient id="vig" cx="0" cy="-60" r="1500" gradientUnits="userSpaceOnUse">'
        '<stop offset="0.35" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity="0.55"/></radialGradient>')
    floor_y = c.ypx(EYE)
    hem = [(-c.hw, floor_y + 34)]
    x = -c.hw
    i = 0
    while x <= c.hw:
        hem.append((x, floor_y + 30 + (6 if i % 2 else 0)))
        x += 32
        i += 1
    top = [(c.hw, -c.hh), (-c.hw, -c.hh)]
    b = [poly(hem + [(c.hw, floor_y + 34)] + top, "url(#pl)")]
    b.append(rect(-c.hw, -c.hh, 2 * c.hw, floor_y + 40 + c.hh, "url(#vig)"))
    return defs, b


def floor_strip(c, lo, hi, nearest=False):
    """Zickzack-Boden (schwarz/weiß) in Perspektive, für Tiefenbereich [lo, hi]."""
    S, A, P = 44.0, 22.0, 50.0
    cream, black = "#e9e2d4", "#121012"
    y_top = EYE * F / (hi - CEND) - 2
    if nearest:
        lo = CEND + EYE * F / (c.hh + 4)
    y_bot = EYE * F / (lo - CEND) + (0 if nearest else 3)
    b = [rect(-c.hw - 5, y_top, 2 * c.hw + 10, y_bot - y_top, cream)]

    def tri(u):
        return 4 * abs(u - math.floor(u + 0.5)) - 1

    xmax = (c.hw + 10) * (hi - CEND) / F + P
    step = P / 16
    xs = [-xmax + i * step for i in range(int(2 * xmax / step) + 2)]
    Z0 = CEND
    k0 = int(math.floor((lo - A - Z0) / S)) - 1
    k1 = int(math.ceil((hi + A - Z0) / S)) + 1

    hi_c = CEND + EYE * F / y_top
    lo_c = CEND + EYE * F / y_bot

    def proj(X, z):
        z = min(max(z, lo_c), hi_c)
        d = z - CEND
        return (X * F / d, EYE * F / d)
    for k in range(k0, k1):
        if k % 2:
            continue
        zk = lambda X: Z0 + k * S + A * tri(X / P)
        zk1 = lambda X: Z0 + (k + 1) * S + A * tri(X / P)
        # komplett außerhalb?
        if all(zk1(X) <= lo_c for X in xs) or all(zk(X) >= hi_c for X in xs):
            continue
        upper = [proj(X, zk1(X)) for X in xs]
        lower = [proj(X, zk(X)) for X in reversed(xs)]
        b.append(poly(upper + lower, black))
    return b


FLOOR = [16450, 16650, 16760, 16900, 17050, 17200]


def _mk_floor(i):
    lo, hi = FLOOR[i], FLOOR[i + 1]

    @lodge(f"lodge_floor{i + 1}", f"Lodge – Zickzack-Boden {i + 1}/5", lo)
    def _f(c, lo=lo, hi=hi, i=i):
        return "", floor_strip(c, lo, hi, nearest=(i == 0))


for _i in reversed(range(5)):
    _mk_floor(_i)


@lodge("lodge_venus", "Lodge – Venus-Statue", 16897)
def _venus(c):
    base = EYE * F / (16900 - CEND)
    cx = 560
    ped_h = 105
    pt = base - ped_h
    defs = radial("sh", "#000", 0.45)
    body = ("M -4 28 C -14 34 -26 38 -34 46 C -40 52 -40 62 -36 70 L -30 72 "
            "C -28 90 -28 110 -22 128 C -30 140 -40 156 -42 176 C -44 220 -40 262 -46 300 "
            "L 48 300 C 44 262 46 224 42 190 C 40 170 36 150 26 134 C 24 116 26 100 30 84 "
            "C 36 80 42 72 40 62 C 38 50 26 42 12 32 L 10 28 Z")
    drape = ("M -41 168 C -12 150 18 138 40 152 C 44 190 44 250 48 300 L -46 300 "
             "C -40 262 -44 220 -41 168 Z")
    folds = ["M -38 196 C -10 180 20 172 42 182", "M -40 232 C -6 214 24 206 44 216",
             "M -42 268 C -20 252 10 246 46 254", "M -10 300 C -6 270 4 240 18 220"]
    marble, shade = "#e8e1d4", "#c7bdac"
    g = [path(body, marble), circ(4, 16, 14, marble), circ(13, 5, 7, marble), path(drape, "#dad1c1")]
    g += [f'<path d="{d}" fill="none" stroke="{shade}" stroke-width="3" stroke-linecap="round"/>' for d in folds]
    g.append(path("M 26 134 C 36 150 40 170 42 190 C 44 224 44 262 48 300 L 30 300 "
                  "C 28 250 30 200 22 150 Z", "#000", 'opacity="0.12"'))
    g.append(path("M 30 84 C 36 80 42 72 40 62 C 38 50 26 42 12 32 C 22 52 26 70 22 100 Z", "#000",
                  'opacity="0.1"'))
    b = [ell(cx, base, 95, 10, "url(#sh)")]
    b.append(f'<g transform="translate({n(cx)},{n(pt - 300)})">{"".join(g)}</g>')
    b.append(rect(cx - 56, pt, 112, ped_h, "#d9d1c2"))
    b.append(rect(cx - 66, pt - 8, 132, 12, "#ebe4d7"))
    b.append(rect(cx - 66, base - 12, 132, 12, "#cfc6b5"))
    b.append(rect(cx, pt + 4, 56, ped_h - 16, "#000", extra='opacity="0.12"'))
    return defs, b


@lodge("lodge_lamp", "Lodge – Stehlampe", 16757)
def _lamp(c):
    base = EYE * F / (16760 - CEND)
    x = -600
    defs = radial("glow", "#ffcf8a", 0.38) + radial("sh", "#000", 0.45)
    b = [circ(x, -215, 330, "url(#glow)"), ell(x, base, 60, 8, "url(#sh)")]
    b.append(ell(x, base - 4, 36, 7, "#140c0c"))
    b.append(rect(x - 3.5, -175, 7, base - 4 + 175, "#1a1110"))
    b.append(poly([(x - 46, -280), (x + 46, -280), (x + 76, -168), (x - 76, -168)], "#f1e3c6"))
    b.append(ell(x, -168, 76, 9, "#fff4dc"))
    b.append(poly([(x + 10, -280), (x + 46, -280), (x + 76, -168), (x + 22, -168)], "#d9c6a2", 'opacity="0.6"'))
    return defs, b


@lodge("lodge_chairs", "Lodge – zwei Sessel", 16647)
def _chairs(c):
    base = EYE * F / (16650 - CEND)
    defs = radial("sh", "#000", 0.5)
    b = []
    for cx in (-360, 360):
        b.append(ell(cx, base - 2, 175, 16, "url(#sh)"))
        g = []
        rim = 'stroke="#7a1f22" stroke-opacity="0.55" stroke-width="3"'
        g.append(rect(-140, -335, 280, 230, "#241514", rx=46, extra=rim))           # Rückenlehne
        g.append(rect(-160, -330, 54, 120, "#2b1917", rx=26))                        # Ohren
        g.append(rect(106, -330, 54, 120, "#2b1917", rx=26))
        g.append(rect(-120, -140, 240, 64, "#4a2c26", rx=16, extra=rim))            # Sitz
        g.append(rect(-150, -82, 300, 62, "#1f1211", rx=10))                         # Sockel
        g.append(rect(-165, -205, 70, 185, "#2e1b19", rx=32, extra=rim))            # Armlehnen
        g.append(rect(95, -205, 70, 185, "#2e1b19", rx=32, extra=rim))
        g.append(rect(-140, -22, 14, 22, "#0e0808"))
        g.append(rect(126, -22, 14, 22, "#0e0808"))
        b.append(f'<g transform="translate({n(cx)},{n(base)})">{"".join(g)}</g>')
    return defs, b


@lodge("lodge_drapes", "Lodge – Vorhänge vorne (Rahmung)", 16400)
def _drapes(c):
    defs = pleat_grad("pl", 120) + pleat_grad("pv", 80, dark="#3e0408", mid="#86101a", hi="#b91f29")
    W, H = c.hw, c.hh
    left = (f"M {n(-W - 5)} {n(-H - 5)} L -820 {n(-H - 5)} C -760 -600 -600 -120 -700 210 "
            f"C -790 520 -860 900 -900 {n(H + 5)} L {n(-W - 5)} {n(H + 5)} Z")
    right = (f"M {n(W + 5)} {n(-H - 5)} L 820 {n(-H - 5)} C 760 -600 600 -120 700 210 "
             f"C 790 520 860 900 900 {n(H + 5)} L {n(W + 5)} {n(H + 5)} Z")
    b = [path(left, "url(#pl)"), path(right, "url(#pl)")]
    b.append(path(left, "#000", 'opacity="0.18"'))
    b.append(path(right, "#000", 'opacity="0.18"'))
    # Volant oben mit Bögen
    sw = []
    x = W + 5
    d = f"M {n(-W - 5)} {n(-H - 5)} L {n(W + 5)} {n(-H - 5)} L {n(W + 5)} -560 "
    nsw = 7
    span = (2 * W + 10) / nsw
    for i in range(nsw):
        x0 = W + 5 - i * span
        x1 = x0 - span
        d += f"Q {n((x0 + x1) / 2)} -380 {n(x1)} -560 "
    d += "Z"
    b.append(path(d, "url(#pv)"))
    return defs, b


@layer("window_curtains", "Rote Vorhänge im Fenster", DW + 15, ref=R, cd=R, px=3840, group="Black Lodge")
def _wcurt(c):
    defs = pleat_grad("pl", 90) + pleat_grad("pv", 60, dark="#3e0408", mid="#86101a", hi="#b91f29")
    W, H = c.hw + 5, c.hh + 5
    left = f"M {n(-W)} {n(-H)} L -165 {n(-H)} C -175 -150 -205 250 -250 {n(H)} L {n(-W)} {n(H)} Z"
    right = f"M {n(W)} {n(-H)} L 165 {n(-H)} C 175 -150 205 250 250 {n(H)} L {n(W)} {n(H)} Z"
    b = [path(left, "url(#pl)"), path(right, "url(#pl)")]
    d = f"M {n(-W)} {n(-H)} L {n(W)} {n(-H)} L {n(W)} -470 "
    nsw = 5
    span = 2 * W / nsw
    for i in range(nsw):
        x0 = W - i * span
        d += f"Q {n(x0 - span / 2)} -380 {n(x0 - span)} -470 "
    b.append(path(d + "Z", "url(#pv)"))
    return defs, b


# =========================================================================== STADT
@layer("roadhouse", "Roadhouse mit rotem Fenster (Portal)", DW,
       ref=DW - (2750 / 540) * (DW - R), cd=R, px=7680, group="Stadt")
def _roadhouse(c):
    # Design-Pixel: 1 px = 0,2083 Welt-Einheiten; Fensteröffnung = ±960 x ±540
    FW, top, bot = 3600, -2450, 2300
    defs = ('<linearGradient id="fac" x1="0" y1="-2500" x2="0" y2="2300" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#2a201c"/><stop offset="1" stop-color="#3b2b25"/></linearGradient>'
            '<radialGradient id="spill" cx="0" cy="0" r="2700" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#d0182c" stop-opacity="0.5"/>'
            '<stop offset="1" stop-color="#d0182c" stop-opacity="0"/></radialGradient>'
            + radial("lampglow", "#ffd28c", 0.55)
            + blur_filter("neonblur", 38)
            + f'<clipPath id="facclip"><path d="M {-FW} {top} H {FW} V {bot} H {-FW} Z '
              f'M -960 -540 V 540 H 960 V -540 Z" clip-rule="evenodd"/></clipPath>')
    hole = f"M {-FW} {top} H {FW} V {bot} H {-FW} Z M -960 -540 V 540 H 960 V -540 Z"
    b = [path(hole, "url(#fac)", 'fill-rule="evenodd"'),
         path(hole, "url(#spill)", 'fill-rule="evenodd"')]
    lines = "".join(rect(x, top, 10, bot - top, "#000", extra='opacity="0.2"')
                    for x in range(-FW + 90, FW, 180))
    b.append(f'<g clip-path="url(#facclip)">{lines}</g>')
    # Dachkante
    b.append(rect(-FW - 110, -2688, 2 * FW + 220, 250, "#1d1613"))
    b.append(rect(-FW - 110, -2460, 2 * FW + 220, 22, "#120d0b"))
    # Fensterrahmen
    frame = "M -1060 -640 H 1060 V 640 H -1060 Z M -960 -540 V 540 H 960 V -540 Z"
    b.append(path(frame, "#d6c9ad", 'fill-rule="evenodd"'))
    b.append(rect(-1180, 640, 2360, 90, "#c4b597"))
    b.append(rect(-1180, 730, 2360, 30, "#000", extra='opacity="0.35"'))
    # Neon-Schriftzug
    txt = ('font-family="Inter Display, Inter, sans-serif" font-weight="800" font-size="560" '
           'text-anchor="middle" letter-spacing="30"')
    b.append(f'<text x="0" y="-1500" {txt} fill="none" stroke="#ff2d55" stroke-width="70" '
             f'opacity="0.75" filter="url(#neonblur)">ROADHOUSE</text>')
    b.append(f'<text x="0" y="-1500" {txt} fill="#ffe3ea" stroke="#ff4d6d" stroke-width="16">ROADHOUSE</text>')
    # Tür links + Lampe
    b.append(circ(-2750, 850, 650, "url(#lampglow)"))
    b.append(rect(-3120, 1000, 740, 1300, "#1a1210"))
    b.append(rect(-3040, 1080, 580, 1220, "#4a2f22"))
    b.append(rect(-2900, 1180, 300, 260, "#f0c06a", extra='opacity="0.85"'))
    b.append(rect(-2800, 830, 100, 60, "#ffe2a8"))
    # kleines Fenster rechts
    b.append(rect(2060, -440, 900, 760, "#d6c9ad"))
    b.append(rect(2120, -380, 780, 640, "#6b4a2a"))
    b.append(rect(2120, -380, 780, 640, "#f0c06a", extra='opacity="0.35"'))
    b.append(rect(2500, -380, 20, 640, "#d6c9ad"))
    b.append(rect(2120, -70, 780, 20, "#d6c9ad"))
    return defs, b


@layer("town_ground", "Straße vor dem Roadhouse", DW - 10, group="Stadt")
def _tground(c):
    y = c.ypx(STREET)
    return "", [rect(-c.hw, y, 2 * c.hw, c.hh - y, "#1c2326")] + road(c, y, "#262d30", dash_op=0.7)


@layer("street", "Straßenzeile: Diner, Häuser, Wasserturm", 14500, px=7680, group="Stadt")
def _street(c):
    rng = random.Random(9)
    st = c.ypx(STREET)       # 82,8 px
    win, dark = "#f2c46d", "#1b2627"
    b = []
    # Häuser links
    houses_l = [(-c.hw - 10, -820, 18, "#243133"), (-820, -700, 34, "#2b393b"), (-700, -560, 8, "#223032")]
    houses_r = [(160, 330, 28, "#2a3839"), (330, 500, -4, "#223031"), (500, 600, 40, "#283637"),
                (780, c.hw + 10, 22, "#243233")]
    for x0, x1, top, col in houses_l + houses_r:
        b.append(rect(x0, top, x1 - x0, st - top + 2, col))
        b.append(rect(x0 - 2, top - 3, x1 - x0 + 4, 4, "#182224"))
        for yy in range(int(top) + 8, int(st) - 12, 12):
            xx = x0 + 6
            while xx < x1 - 9:
                b.append(rect(xx, yy, 5, 6, win if rng.random() < 0.45 else dark))
                xx += 12
    # Double R Diner
    dx0, dx1 = -540, -160
    b.append(rect(dx0, 46, dx1 - dx0, st - 46 + 2, "#2f3c3e"))
    b.append(rect(dx0 - 6, 41, dx1 - dx0 + 12, 6, "#1c2627"))
    b.append(rect(dx0 + 14, 56, dx1 - dx0 - 28, 15, win))
    for xx in range(dx0 + 14, dx1 - 14, 22):
        b.append(rect(xx, 56, 2, 15, "#2f3c3e"))
    b.append(rect(-232, 58, 20, st - 58, "#1a1210"))
    b.append(rect(-302, 4, 3, 38, "#141c1d"))
    b.append(rect(-350, -18, 100, 24, "#e8e0cf", rx=4))
    b.append(rect(-346, -14, 92, 16, "#c8202a", rx=3))
    b.append('<text x="-300" y="-2.3" font-family="Inter Display, Inter, sans-serif" font-weight="800" '
             'font-size="11.5" text-anchor="middle" fill="#fff3e0" letter-spacing="0.6">DOUBLE R</text>')
    # Wasserturm
    tx = 690
    for lx in (-30, -10, 10, 30):
        b.append(f'<line x1="{tx + lx * 0.6}" y1="10" x2="{tx + lx * 1.15}" y2="{n(st)}" '
                 f'stroke="#1a2425" stroke-width="2.4"/>')
    b.append(f'<line x1="{tx - 30}" y1="45" x2="{tx + 30}" y2="45" stroke="#1a2425" stroke-width="1.6"/>')
    b.append(rect(tx - 38, -44, 76, 56, "#2f3e40", rx=5))
    b.append(poly([(tx - 42, -44), (tx, -66), (tx + 42, -44)], "#243234"))
    b.append('<text x="690" y="-12" font-family="Inter Display, Inter, sans-serif" font-weight="800" '
             'font-size="9" text-anchor="middle" fill="#c9d2cf" letter-spacing="0.5">TWIN PEAKS</text>')
    # Laternen
    defs = radial("lg", "#ffd28c", 0.6)
    for lx in (-160, 160):
        b.append(rect(lx - 1, 10, 2, st - 10, "#141c1d"))
        b.append(circ(lx, 10, 18, "url(#lg)"))
        b.append(circ(lx, 10, 2.6, "#ffe9b8"))
    # Straße
    b.append(rect(-c.hw, st, 2 * c.hw, c.hh - st, "#1a2023"))
    b.append(rect(-c.hw, st, 2 * c.hw, 1.5, "#2c3438"))
    b += road(c, st, "#252c2f", dash_op=0.7)
    return defs, b


@layer("trafficlight", "Ampel an der Leitung", 13000, px=7680, group="Stadt")
def _traffic(c):
    st = c.ypx(STREET)
    defs = radial("red", "#ff2a2a", 0.55) + radial("redc", "#ff2a2a", 0.9, 0.0)
    wire = "#0b0f10"
    b = []
    for dy in (0, 9):
        b.append(f'<path d="M {n(-c.hw - 5)} {-196 + dy} L -620 {-186 + dy} Q 0 {-100 + dy} 620 {-186 + dy} '
                 f'L {n(c.hw + 5)} {-196 + dy}" fill="none" stroke="{wire}" stroke-width="1.3"/>')
    for px in (-620, 620):
        b.append(rect(px - 2.5, -205, 5, st + 205 + 2, "#0d1314"))
        b.append(rect(px - 22, -192, 44, 3, "#0d1314"))
    b.append(rect(-0.6, -143, 1.2, 10, wire))
    b.append(circ(0, -122, 42, "url(#red)"))
    b.append(rect(-9, -134, 18, 48, "#101213", rx=2.5))
    b.append(rect(-11, -134, 22, 3, "#0a0b0b"))
    b.append(circ(0, -122, 5.2, "#ff2e2e"))
    b.append(circ(0, -122, 10, "url(#redc)"))
    b.append(circ(0, -109, 5.2, "#2a2d2c"))
    b.append(circ(0, -96, 5.2, "#2a2d2c"))
    return defs, b


# =========================================================================== WALD
@layer("sign", "Schild 'Welcome to Twin Peaks'", 9000, px=7680, group="Wald")
def _sign(c):
    b = []
    b.append(ground([(430, c.hh), (300, 260), (190, 110), (140, 70), (240, 48), (400, 40), (600, 36), (c.hw + 5, 30)], c.hh, "#23382f"))
    wood, cream = "#5b3b27", "#e3d3ae"
    b.append(rect(262, -2, 7, 48, "#3b2616"))
    b.append(rect(440, -2, 7, 48, "#3b2616"))
    b.append(rect(228, -46, 252, 56, wood, rx=3))
    b.append(rect(233, -41, 242, 46, "none", rx=2, extra=f'stroke="{cream}" stroke-width="1.4"'))
    b.append(poly([(244, -10), (258, -32), (266, -22), (276, -36), (292, -10)], "#7d9a8f"))
    b.append(poly([(258, -32), (262, -26), (255, -26)], cream))
    b.append(poly([(276, -36), (280, -30), (272, -30)], cream))
    serif = 'font-family="Liberation Serif, serif" text-anchor="middle"'
    b.append(f'<text x="385" y="-28" {serif} font-size="8.5" letter-spacing="1.2" fill="{cream}">WELCOME TO</text>')
    b.append(f'<text x="385" y="-11" {serif} font-weight="700" font-size="17" letter-spacing="0.6" fill="{cream}">TWIN PEAKS</text>')
    b.append(f'<text x="385" y="0.5" {serif} font-size="6.2" letter-spacing="0.8" fill="{cream}">POPULATION 51,201</text>')
    return "", b


@layer("forest_band", "Waldhänge links & rechts", 7000, group="Wald")
def _fband(c):
    rng = random.Random(11)
    col = "#1f3934"
    b = []
    # linke Masse (lässt das Diner frei)
    base_l = lambda x: -50 + (x + 1000) / 440 * 150
    x = -c.hw - 20
    edge = [(-c.hw - 20, base_l(-c.hw - 20))]
    while x < -575:
        y = base_l(x)
        edge.append((x, y))
        h = rng.uniform(50, 115) * (1 - 0.5 * (x + 1000) / 440)
        b.append(poly(fir(x, y + 4, h, h * 0.36, 5, rng), col))
        x += rng.uniform(14, 24)
    edge += [(-560, 100), (-420, 112)]
    b.append(ground(edge, c.hh, col))
    # rechte Masse (lässt das Schild frei)
    base_r = lambda x: 95 - (x - 520) / 480 * 135
    x = 525
    edge = [(560, c.hh), (470, 115)]
    while x < c.hw + 20:
        y = base_r(x)
        edge.append((x, y))
        b.append(poly(fir(x, y + 4, rng.uniform(45, 120), rng.uniform(26, 44), 5, rng), col))
        x += rng.uniform(14, 26)
    b.append(ground(edge + [(c.hw + 20, -40)], c.hh, col))
    # Senke unten mit kleinen Tannen am Rand
    sw = lambda x: 106 + 0.00004 * x * x
    for x0, x1 in ((-560, -150), (150, 500)):
        x = x0
        while x < x1:
            h = rng.uniform(14, 34)
            b.append(poly(fir(x, sw(x) + 3, h, h * 0.4, 4, rng), col))
            x += rng.uniform(9, 17)
    b.append(ground([(-c.hw, sw(-c.hw)), (-480, sw(-480)), (0, sw(0)), (480, sw(480)), (c.hw, sw(c.hw))],
                    c.hh, col))
    b += road(c, sw(0) + 1, "#2b3a37", dash_op=0.45)
    return "", b


@layer("fog", "Nebelbänke", 5500, group="Wald")
def _fog(c):
    defs = blur_filter("bl", 14)
    b = ['<g filter="url(#bl)">',
         ell(-520, 52, 320, 11, "#e6eeea", 'opacity="0.26"'),
         ell(620, 64, 360, 12, "#e6eeea", 'opacity="0.26"'),
         ell(-300, 150, 380, 12, "#e6eeea", 'opacity="0.18"'),
         ell(360, 140, 340, 12, "#e6eeea", 'opacity="0.18"'),
         "</g>"]
    return defs, b


@layer("firs_mid", "Tannen Mitte", 4000, group="Wald")
def _firs_mid(c):
    rng = random.Random(13)
    col = "#16302c"
    b = []
    for x, by, h, w in [(-940, 250, 560, 170), (-860, 270, 480, 150), (-780, 240, 520, 160),
                        (-700, 262, 430, 140), (-618, 250, 380, 118)]:
        b.append(poly(fir(x, by, h, w, 7, rng), col))
    for x, by, h, w in [(606, 250, 390, 130), (690, 262, 470, 150), (780, 245, 540, 165),
                        (870, 268, 470, 150), (950, 250, 570, 175)]:
        b.append(poly(fir(x, by, h, w, 7, rng), col))
    b.append(ground([(-c.hw - 5, 230), (-560, 250), (-300, 300), (0, 318), (300, 300),
                     (560, 248), (c.hw + 5, 228)], c.hh, col))
    b += road(c, 318, "#223230", dash_op=0.4)
    return "", b


@layer("firs_near", "Tannen nah", 2500, group="Wald")
def _firs_near(c):
    rng = random.Random(17)
    col = "#0e221e"
    b = []
    for x, by, h, w in [(-1040, 600, 1180, 500), (-880, 600, 1000, 400)]:
        b.append(poly(fir(x, by, h, w, 8, rng), col))
    for x, by, h, w in [(1030, 600, 1220, 520), (800, 600, 760, 300)]:
        b.append(poly(fir(x, by, h, w, 8, rng), col))
    b.append(ground([(-c.hw - 5, 420), (-400, 450), (0, 470), (400, 452), (c.hw + 5, 418)], c.hh, col))
    b += road(c, 470, "#18221f", dash_op=0.3)
    return "", b


@layer("fog_front", "Nebelschleier vorne", 1800, group="Wald")
def _fogf(c):
    defs = blur_filter("bl", 22)
    b = ['<g filter="url(#bl)">',
         ell(-420, 420, 520, 26, "#e6eeea", 'opacity="0.26"'),
         ell(480, 395, 480, 22, "#e6eeea", 'opacity="0.22"'),
         ell(0, 470, 700, 30, "#e6eeea", 'opacity="0.2"'),
         "</g>"]
    return defs, b


@layer("foreground", "Vordergrund: Äste & Farne", 1200, group="Wald")
def _fg(c):
    rng = random.Random(19)
    col = "#050e0b"
    b = []
    # hängende Äste oben links und rechts
    def bough(sx, y0, reach, drop):
        out = [poly([(sx * (c.hw + 5), -c.hh - 5), (sx * (c.hw + 5), y0),
                     (sx * (c.hw - reach), y0 + drop), (sx * (c.hw - reach - 10), y0 + drop - 10),
                     (sx * (c.hw + 5), -c.hh - 5)], col)]
        cnt = int(reach / 24)
        for i in range(cnt):
            t = i / cnt
            x = sx * (c.hw - 10 - t * reach)
            yy = y0 + t * drop
            L = rng.uniform(40, 95) * (1 - t * 0.6)
            out.append(poly([(x, yy - 2), (x - sx * 10, yy + L), (x - sx * 18, yy)], col))
        return out
    b += bough(-1, -470, 530, 40)
    b += bough(1, -380, 360, 70)
    b += bough(1, -540, 620, 10)
    # Farne unten
    def fern(x0, y0, length, ang, side):
        d = []
        segs = 12
        for i in range(segs + 1):
            t = i / segs
            a = math.radians(ang) + side * t * 0.9
            d.append((x0 + math.cos(a) * length * t, y0 - math.sin(a) * length * t))
        out = [poly([(x0 - 3, y0), *d, (x0 + 3, y0)], col)]
        for i in range(1, segs):
            px, py = d[i]
            L = length * 0.22 * (1 - i / segs)
            out.append(poly([(px, py), (px - L * 0.3, py - L), (px + 4, py)], col))
            out.append(poly([(px, py), (px + L, py - L * 0.2), (px, py + 4)], col))
        return out
    for x0, ln, ang, sd in [(-900, 260, 70, -1), (-760, 220, 110, 1), (-620, 180, 60, -1),
                            (-980, 200, 40, -1), (700, 220, 110, 1), (560, 170, 70, -1), (820, 240, 95, 1)]:
        b += fern(x0, c.hh + 5, ln, ang, sd * 0.6)
    b.append(ground([(-c.hw - 5, 470), (-500, 500), (0, 532), (500, 498), (c.hw + 5, 466)], c.hh + 5, col))
    return "", b


# --------------------------------------------------------------------------- write
def main():
    os.makedirs(SVG_DIR, exist_ok=True)
    ordered = sorted(LAYERS, key=lambda L: -L["D"])
    manifest = dict(F=F, camera=dict(start=0.0, window_fill=R, window_plane=DW, end=CEND), layers=[])
    for i, L in enumerate(ordered, 1):
        c = Ctx(L)
        defs, body = L["build"](c)
        pw = L["px"]
        ph = pw * 9 // 16
        fname = f"{i:02d}_{L['key']}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw}" height="{ph}" '
               f'viewBox="{n(-c.hw)} {n(-c.hh)} {n(2 * c.hw)} {n(2 * c.hh)}">'
               f'<title>{L["title"]}</title><defs>{defs}</defs>{"".join(body)}</svg>')
        with open(os.path.join(SVG_DIR, fname + ".svg"), "w") as fh:
            fh.write(svg)
        Wworld = 1920 / F * (L["D"] - L["ref"])
        manifest["layers"].append(dict(
            file=fname, key=L["key"], title=L["title"], group=L["group"], D=L["D"], ref=L["ref"],
            px_w=pw, px_h=ph, world_w=Wworld,
            ae_z=L["D"] - F, ae_scale=100 * Wworld / pw))
    with open(os.path.join(ROOT, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)
    print(f"{len(ordered)} Ebenen geschrieben")


if __name__ == "__main__":
    main()
