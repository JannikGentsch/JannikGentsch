#!/usr/bin/env python3
"""
Twin Peaks – Depth Parallax: Ebenen-Generator.

Alle Ebenen liegen in EINEM gemeinsamen 3D-Raum, der exakt der After-Effects-Kamera
entspricht (Comp 1920x1080, Kamera-Preset 50 mm, Zoom = 2666,67 px). Jede Ebene ist eine
flache Karte in Tiefe D (Abstand zur Startposition der Kamera). Daraus ergeben sich
Z-Position und Skalierung für AE automatisch (manifest.json / README).

Ablauf der Fahrt:  Wald -> Stadt -> Fenster des Roadhouse (Portal 1)
                   -> Saal mit Tischen & Bühne -> Spalt im Bühnenvorhang (Portal 2)
                   -> Black Lodge

Portal-Prinzip: Alles hinter einem Portal (Öffnung mit halber Größe Ox, Oy) wird genau so groß
angelegt, dass es (a) durch die Öffnung aus jeder Kameraposition lückenlos zu sehen ist und
(b) nach dem Durchfliegen das Bild füllt:  halbe Breite = max(Ox + 0,36·δ, 16/9·(Oy + 0,2025·δ)),
δ = Abstand hinter dem Portal. Die Wand um das Portal ist größer und verdeckt den Rest.

Begriffe
  D    Tiefe der Ebene (Start-Kamera = 0)
  ref  Kameraposition, an der die Leinwand der Ebene GENAU das Bild füllt
  cd   Kameraposition, aus der die Ebene gezeichnet wird (Pixel-Ebenen: Design-px = Bild-px)
  world-Ebenen werden direkt in Welt-Einheiten gezeichnet.
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SVG_DIR = os.path.join(ROOT, "svg")

F = 8000 / 3                 # AE 50-mm-Kamera bei 1920 px Breite -> Zoom 2666,67 px
KX, KY = 960 / F, 540 / F    # halbe Bildbreite/-höhe pro Einheit Abstand

# --- Stadt / Roadhouse --------------------------------------------------------------
STREET = 90.0                # Kamerahöhe über der Straße
ROAD_HALF = 90.0             # halbe Straßenbreite
DW = 16000.0                 # Fassade + Fenster des Roadhouse (Portal 1)
WIN = (100.0, 40.0)          # halbe Fenstergröße
EYE_IN = 60.0                # Kamerahöhe über dem Saalboden
C_ROOM = DW + 40             # Kamera-Standpunkt "Blick in den Saal" (Design-Ansicht)
PROS_D = DW + 480            # Bühnenportal (Wand mit Bühnenöffnung)
PROS_O = (120.0, 70.0)       # halbe Bühnenöffnung (oben -70, unten +28)
DECK_Y = 28.0                # Bühnenboden unter Augenhöhe
CURT_D = DW + 550            # Lametta-Vorhang mit Spalt (Portal 2)
SLIT_O = (22.0, 55.0)

# --- Black Lodge (maßstäblich verkleinert, Boden = Bühnenboden) -------------------------
LS = 0.28
LEYE = DECK_Y                # = 100 * LS


def LD(old):
    """Lodge-Tiefe aus dem ursprünglichen Lodge-Entwurf (Fenster bei 16000)."""
    return CURT_D + LS * (old - 16000)


CEND = LD(16040)             # Endposition der Kamera
PORTALS = [(DW, WIN), (PROS_D, PROS_O), (CURT_D, SLIT_O)]


def cw(delta, O):
    return max(O[0] + KX * delta, 16 / 9 * (O[1] + KY * delta))


def interior_hw(D):
    """Halbe Leinwandbreite (Welt) einer Ebene hinter den Portalen."""
    return min(cw(D - P, O) for P, O in PORTALS if D > P)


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


def text(x, y, s, size, fill, family="Inter Display, Inter, sans-serif", weight=800, extra=""):
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{family}" font-weight="{weight}" '
            f'font-size="{n(size)}" text-anchor="middle" fill="{fill}" {extra}>{s}</text>')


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
    return (f'<filter id="{fid}" x="-50%" y="-300%" width="200%" height="700%">'
            f'<feGaussianBlur stdDeviation="{n(sd)}"/></filter>')


def radial(gid, color, op0, op1=0.0):
    return (f'<radialGradient id="{gid}"><stop offset="0" stop-color="{color}" stop-opacity="{op0}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="{op1}"/></radialGradient>')


def road(c, y_from, col, dash="#bfae74", dash_op=0.55, ppu=1.0):
    """Straße auf Bodenhöhe STREET. Die Ränder laufen durch den Fluchtpunkt (Bildmitte) ->
    auf jeder Ebene und aus jeder Kameraposition perspektivisch korrekt.
    ppu = Bildpixel (Startansicht) pro Zeichen-Einheit der Ebene."""
    k = ROAD_HALF / STREET
    y1 = c.hh * 1.02
    out = [poly([(-k * y_from, y_from), (k * y_from, y_from), (k * y1, y1), (-k * y1, y1)], col)]
    kd = 1.4 / STREET
    Ld = 32.0
    z_far = STREET * F / (y_from * ppu)
    z_near = STREET * F / (y1 * ppu)
    i = int(z_near // Ld)
    while i * Ld < z_far:
        za, zb = max(i * Ld, z_near), min(i * Ld + Ld * 0.45, z_far)
        if zb > za:
            ya, yb = STREET * F / za / ppu, STREET * F / zb / ppu
            out.append(poly([(-kd * yb, yb), (kd * yb, yb), (kd * ya, ya), (-kd * ya, ya)], dash,
                            f'opacity="{dash_op}"'))
        i += 1
    return out


def sidewalk(c, y_from, col="#2b3337"):
    """Gehwege links/rechts der Straße (ebenfalls fluchtpunkt-korrekt)."""
    y1 = c.hh * 1.02
    k1, k2 = ROAD_HALF / STREET, (ROAD_HALF + 45) / STREET
    out = []
    for s_ in (-1, 1):
        out.append(poly([(s_ * k1 * y_from, y_from), (s_ * k2 * y_from, y_from), (s_ * k2 * y1, y1),
                         (s_ * k1 * y1, y1)], col))
        out.append(poly([(s_ * k1 * y_from, y_from), (s_ * (k1 + 0.04) * y_from, y_from),
                         (s_ * (k1 + 0.04) * y1, y1), (s_ * k1 * y1, y1)], "#3c464a"))
    return out


def mist(c, gy, h, op, col="#dfe8e4"):
    """Weicher Bodennebel entlang der Bodenkante gy(x) derselben Ebene (liegt fast nur ÜBER der
    Kante, damit ihn keine nähere Ebene abschneidet)."""
    xs = [x for x in range(int(-c.hw) - 80, int(c.hw) + 120, 40)]
    top = [(x, gy(x) - h) for x in xs]
    bot = [(x, gy(x) + h * 0.15) for x in reversed(xs)]
    defs = (f'<filter id="mist" x="-20%" y="-200%" width="140%" height="500%">'
            f'<feGaussianBlur stdDeviation="{n(h / 3)}"/></filter>')
    return defs, poly(top + bot, col, f'opacity="{op}" filter="url(#mist)"')


# --- Wald: Baumreihen, die Straße und Blick auf die Stadt frei lassen -------------------
CLEAR = [(-235, 235, 18), (245, 465, 26)]   # (x0, x1, minimale Baumspitze y) in Startansicht


def tree_rows(rng, col, rows, ground_y=None, n_t=5):
    """rows: (y_base, h_min, h_max, gap_min, gap_max, x0, x1). Bäume stehen nur dort, wo der
    Boden (ground_y(x)) höher liegt als ihr Fuß."""
    out = []
    k = ROAD_HALF / STREET
    for yb, hmin, hmax, g0, g1, x0, x1 in sorted(rows):
        x = x0 + rng.uniform(0, g1)
        while x < x1:
            h = rng.uniform(hmin, hmax)
            w = h * rng.uniform(0.34, 0.42)
            y = yb + rng.uniform(-3, 3)
            ok = abs(x) - w / 2 > k * y + 6 and (ground_y is None or ground_y(x) <= y + 2)
            if ok:
                for zx0, zx1, ytop in CLEAR:
                    if x + w / 2 > zx0 and x - w / 2 < zx1 and y - h < ytop:
                        h = y - ytop
                        w = h * 0.4
                if h >= 7:
                    out.append(poly(fir(x, y + 2, h, w, n_t, rng), col))
            x += rng.uniform(g0, g1)
    return out


# --------------------------------------------------------------------------- layer registry
LAYERS = []


def layer(key, title, D, ref=0.0, cd=None, px=3840, group="", hw=None, world=False, dy=0.0):
    if hw is not None:
        ref = D - hw / KX
    if cd is None:
        cd = ref

    def deco(fn):
        LAYERS.append(dict(key=key, title=title, D=D, ref=ref, cd=cd, px=px, build=fn,
                           group=group, world=world, dy=dy))
        return fn
    return deco


class Ctx:
    def __init__(self, L):
        self.D, self.ref, self.cd = L["D"], L["ref"], L["cd"]
        if L["world"]:
            self.hw, self.hh = KX * (self.D - self.ref), KY * (self.D - self.ref)
        else:
            k = (self.D - self.ref) / (self.D - self.cd)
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
            '</linearGradient>' + radial("halo", "#eae5d0", 0.22) + blur_filter("tg", 30))
    b = [rect(-c.hw, -c.hh, 2 * c.hw, 2 * c.hh, "url(#sky)")]
    for _ in range(70):
        x, y = rng.uniform(-960, 960), rng.uniform(-540, -170)
        b.append(circ(x, y, rng.uniform(0.6, 1.5), "#e3ece8", f'opacity="{rng.uniform(0.25, 0.8):.2f}"'))
    b.append(ell(0, 30, 620, 70, "#f2c48a", 'opacity="0.10" filter="url(#tg)"'))
    b.append(ell(0, 25, 300, 34, "#f6d3a0", 'opacity="0.10" filter="url(#tg)"'))
    b.append(circ(-560, -330, 150, "url(#halo)"))
    b.append(circ(-560, -330, 30, "#ece6d2"))
    return defs, b


@layer("mountains", "Berge – die zwei Gipfel", 40000, group="Hintergrund", dy=-10)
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


@layer("ridge", "Ferne Waldkante", 24000, group="Hintergrund", dy=-20)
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


@layer("greatnorthern", "Klippe, Wasserfall & Hotel 'Great Northern'", 20000, group="Hintergrund", dy=-32)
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


@layer("sawmill", "Sägewerk mit Rauch", 19000, group="Hintergrund", dy=-36)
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


# =========================================================================== PERSPEKTIV-BÖDEN
def band(c, lo, hi, eye, cam, nearest=False, world=True):
    """Bodenstreifen [lo, hi] (Tiefen) in Bild-px aus Kamera cam. Liefert Umrechnung u
    (Ebenen-Einheit pro px), Leinwand in px, y_top / y_bot in px."""
    u = (c.D - cam) / F if world else 1.0
    hwp, hhp = c.hw / u, c.hh / u
    y_top = eye * F / (hi - cam) - 2
    if nearest:
        lo = cam + eye * F / (hhp + 4)
    y_bot = eye * F / (lo - cam) + (0 if nearest else 3)
    return u, hwp, hhp, y_top, y_bot


def wrap(u, els):
    return f'<g transform="scale({u:.6f})">{"".join(els)}</g>'


# =========================================================================== BLACK LODGE
def lodge(key, title, old, px=3840):
    D = LD(old)
    return layer(key, title, D, hw=interior_hw(D), cd=CEND, px=px, group="Black Lodge")


@lodge("lodge_back", "Lodge – Rückwand: roter Vorhang", 17200)
def _lback(c):
    defs = pleat_grad("pl", 64) + (
        '<radialGradient id="vig" cx="0" cy="-60" r="1500" gradientUnits="userSpaceOnUse">'
        '<stop offset="0.35" stop-color="#000" stop-opacity="0"/>'
        '<stop offset="1" stop-color="#000" stop-opacity="0.55"/></radialGradient>')
    floor_y = c.ypx(LEYE)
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


def zigzag_floor(c, lo, hi, nearest=False):
    """Zickzack-Boden (schwarz/weiß) in Perspektive, Tiefenbereich [lo, hi]."""
    S, A, P = 44.0 * LS, 22.0 * LS, 50.0 * LS
    cream, black = "#e9e2d4", "#121012"
    _, hwp, hhp, y_top, y_bot = band(c, lo, hi, LEYE, CEND, nearest, world=False)
    b = [rect(-hwp - 5, y_top, 2 * hwp + 10, y_bot - y_top, cream)]

    def tri(v):
        return 4 * abs(v - math.floor(v + 0.5)) - 1

    xmax = (hwp + 10) * (hi - CEND) / F + P
    step = P / 16
    xs = [-xmax + i * step for i in range(int(2 * xmax / step) + 2)]
    hi_c = CEND + LEYE * F / (y_top - 2.5)
    lo_c = CEND + LEYE * F / (y_bot + 2.5)
    k0 = int(math.floor((lo_c - A - CEND) / S)) - 1
    k1 = int(math.ceil((hi_c + A - CEND) / S)) + 1

    def proj(X, z):
        z = min(max(z, lo_c), hi_c)
        d = z - CEND
        return (X * F / d, LEYE * F / d)
    for k in range(k0, k1):
        if k % 2:
            continue
        zk = lambda X: CEND + k * S + A * tri(X / P)
        zk1 = lambda X: CEND + (k + 1) * S + A * tri(X / P)
        if all(zk1(X) <= lo_c for X in xs) or all(zk(X) >= hi_c for X in xs):
            continue
        upper = [proj(X, zk1(X)) for X in xs]
        lower = [proj(X, zk(X)) for X in reversed(xs)]
        b.append(poly(upper + lower, black))
    return b


LFLOOR = [16450, 16650, 16760, 16900, 17050, 17200]


def _mk_lfloor(i):
    lo, hi = LFLOOR[i], LFLOOR[i + 1]

    @lodge(f"lodge_floor{i + 1}", f"Lodge – Zickzack-Boden {i + 1}/5", lo, px=7680 if i < 2 else 3840)
    def _f(c, lo=lo, hi=hi, i=i):
        return "", zigzag_floor(c, LD(lo), LD(hi), nearest=(i == 0))


for _i in reversed(range(5)):
    _mk_lfloor(_i)


@lodge("lodge_venus", "Lodge – Venus-Statue", 16897)
def _venus(c):
    base = LEYE * F / (LD(16900) - CEND)
    cx = 585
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
    base = LEYE * F / (LD(16760) - CEND)
    x = -600
    defs = radial("glow", "#ffcf8a", 0.38) + radial("sh", "#000", 0.45)
    b = [circ(x, -215, 330, "url(#glow)"), ell(x, base, 60, 8, "url(#sh)")]
    b.append(ell(x, base - 4, 36, 7, "#140c0c"))
    b.append(rect(x - 3.5, -175, 7, base - 4 + 175, "#1a1110"))
    b.append(poly([(x - 46, -280), (x + 46, -280), (x + 76, -168), (x - 76, -168)], "#f1e3c6"))
    b.append(ell(x, -168, 76, 9, "#fff4dc"))
    b.append(poly([(x + 10, -280), (x + 46, -280), (x + 76, -168), (x + 22, -168)], "#d9c6a2", 'opacity="0.6"'))
    return defs, b


@lodge("lodge_chairs", "Lodge – zwei Sessel", 16647, px=7680)
def _chairs(c):
    base = LEYE * F / (LD(16650) - CEND)
    defs = radial("sh", "#000", 0.5)
    b = []
    for cx in (-360, 360):
        b.append(ell(cx, base - 2, 175, 16, "url(#sh)"))
        g = []
        rim = 'stroke="#7a1f22" stroke-opacity="0.55" stroke-width="3"'
        g.append(path("M -140 -110 L -140 -300 C -140 -350 -90 -372 0 -372 C 90 -372 140 -350 140 -300 "
                      "L 140 -110 Z", "#241514", rim))
        g.append(path("M -165 -200 L -165 -318 C -165 -346 -140 -356 -118 -340 L -104 -200 Z", "#2b1917"))
        g.append(path("M 165 -200 L 165 -318 C 165 -346 140 -356 118 -340 L 104 -200 Z", "#2b1917"))
        for bx_ in (-60, 0, 60):
            for by_ in (-300, -240):
                g.append(circ(bx_ + (30 if by_ == -240 else 0) - (15 if by_ == -240 else 0), by_, 4.5, "#140b0a"))
        g.append(rect(-120, -140, 240, 64, "#4a2c26", rx=16, extra=rim))
        g.append(rect(-150, -82, 300, 62, "#1f1211", rx=10))
        g.append(rect(-165, -205, 70, 185, "#2e1b19", rx=32, extra=rim))
        g.append(rect(95, -205, 70, 185, "#2e1b19", rx=32, extra=rim))
        g.append(rect(-140, -22, 14, 22, "#0e0808"))
        g.append(rect(126, -22, 14, 22, "#0e0808"))
        b.append(f'<g transform="translate({n(cx)},{n(base)})">{"".join(g)}</g>')
    return defs, b


@lodge("lodge_drapes", "Lodge – Vorhänge vorne (Rahmung)", 16400, px=7680)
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
    d = f"M {n(-W - 5)} {n(-H - 5)} L {n(W + 5)} {n(-H - 5)} L {n(W + 5)} -560 "
    nsw = max(7, int(2 * W / 520))
    span = (2 * W + 10) / nsw
    for i in range(nsw):
        x0 = W + 5 - i * span
        x1 = x0 - span
        d += f"Q {n((x0 + x1) / 2)} -380 {n(x1)} -560 "
    b.append(path(d + "Z", "url(#pv)"))
    return defs, b


# =========================================================================== ROADHOUSE INNEN
def inner(key, title, D, px=3840):
    return layer(key, title, D, hw=interior_hw(D), world=True, px=px, group="Roadhouse innen")


@inner("stage_curtain", "Bühne – Lametta-Vorhang mit Spalt (Portal zur Lodge)", CURT_D, px=7680)
def _curtain(c):
    W, H = c.hw + 2, c.hh + 2
    defs = ('<linearGradient id="tin" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="2.6" y2="0" '
            'spreadMethod="repeat"><stop offset="0" stop-color="#7c828c"/><stop offset="0.3" '
            'stop-color="#d9dde3"/><stop offset="0.45" stop-color="#f4f6f8"/><stop offset="0.6" '
            'stop-color="#aeb3bb"/><stop offset="1" stop-color="#7c828c"/></linearGradient>'
            '<radialGradient id="spot" cx="0" cy="-8" r="80" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#fff6e0" stop-opacity="0.35"/>'
            '<stop offset="1" stop-color="#1a1020" stop-opacity="0.55"/></radialGradient>')
    slit = "M -3 -55 C -7 -20 -15 4 -22 28 L 22 28 C 15 4 7 -20 3 -55 Z"
    full = f"M {n(-W)} {n(-H)} H {n(W)} V {n(H)} H {n(-W)} Z {slit}"
    b = [path(full, "url(#tin)", 'fill-rule="evenodd"'),
         path(full, "url(#spot)", 'fill-rule="evenodd"')]
    # Falten-Schatten am Spalt
    b.append(path("M -3 -55 C -7 -20 -15 4 -22 28 L -30 28 C -20 4 -10 -20 -5 -55 Z", "#000", 'opacity="0.3"'))
    b.append(path("M 3 -55 C 7 -20 15 4 22 28 L 30 28 C 20 4 10 -20 5 -55 Z", "#000", 'opacity="0.3"'))
    return defs, b


def deck_band(c, lo, hi, spot=False):
    u, hwp, hhp, yt, yb = band(c, lo, hi, DECK_Y, C_ROOM)
    els = [rect(-hwp - 5, yt, 2 * hwp + 10, yb - yt, "#3b2619")]
    z = PROS_D
    while z < CURT_D + 6:
        y = DECK_Y * F / (z - C_ROOM)
        if yt - 1 < y < yb + 1:
            els.append(rect(-hwp - 5, y - 0.9, 2 * hwp + 10, 1.8, "#24160e"))
        z += 6
    if spot:
        yc = DECK_Y * F / (CURT_D - 8 - C_ROOM)
        els.append(ell(0, yc, 60 * F / (CURT_D - C_ROOM), 14, "#fff1d0", 'opacity="0.22"'))
    return wrap(u, els)


@inner("stage_deck2", "Bühne – Boden hinten", DW + 520)
def _deck2(c):
    return "", [deck_band(c, DW + 520, CURT_D, spot=True)]


@inner("stage_mic", "Bühne – Mikrofon & Lichtkegel", DW + 517)
def _mic(c):
    base = DECK_Y * (c.D - C_ROOM) / (DW + 520 - C_ROOM)
    x = -32
    b = [poly([(-14, -c.hh - 2), (14, -c.hh - 2), (48, base), (-48, base)], "#fff3d6", 'opacity="0.07"'),
         ell(x, base, 6, 1.1, "#0c0a0a"),
         rect(x - 0.6, -24, 1.2, base + 24, "#0f0c0c"),
         f'<line x1="{x}" y1="-22" x2="{x + 6}" y2="-27" stroke="#0f0c0c" stroke-width="1"/>',
         rect(x + 5, -30, 3.2, 6, "#2c2c30", rx=1.6)]
    return "", b


@inner("stage_deck1", "Bühne – Boden vorne", DW + 485)
def _deck1(c):
    return "", [deck_band(c, PROS_D, DW + 520)]


@inner("proscenium", "Saal – Bühnenwand mit Bühnenöffnung", PROS_D, px=7680)
def _pros(c):
    W, H = c.hw + 2, c.hh + 2
    ox, top, bot = PROS_O[0], -PROS_O[1], DECK_Y
    hole = f"M {-ox} {top} V {bot} H {ox} V {top} Z"
    defs = (blur_filter("nb", 1.6) + radial("sl", "#fff1c9", 0.6)
            + '<linearGradient id="wall" x1="0" y1="-160" x2="0" y2="160" gradientUnits="userSpaceOnUse">'
              '<stop offset="0" stop-color="#0f0a0a"/><stop offset="1" stop-color="#22130f"/></linearGradient>')
    b = [path(f"M {n(-W)} {n(-H)} H {n(W)} V {n(H)} H {n(-W)} Z {hole}", "url(#wall)", 'fill-rule="evenodd"')]
    x = -W
    while x < W:
        b.append(rect(x, -H, 1.2, 2 * H, "#2a1a16", extra='opacity="0.6"'))
        x += 16
    b.append(path(f"M {-ox - 14} {top - 14} H {ox + 14} V {bot} H {-ox - 14} Z {hole}", "#5e1a20",
                  'fill-rule="evenodd"'))
    b.append(rect(-ox - 1.5, top - 1.5, 2 * ox + 3, bot - top + 1.5, "none",
                  extra='stroke="#b08a4a" stroke-width="1.4"'))
    b.append(rect(-ox - 14, top - 14, 2 * ox + 28, bot - top + 14, "none",
                  extra='stroke="#b08a4a" stroke-width="1"'))
    for lx in range(-100, 101, 25):
        b.append(circ(lx, top - 7, 9, "url(#sl)"))
        b.append(circ(lx, top - 7, 2.6, "#fff1c9"))
    # Bühnenkante (Frontseite des Podests) bis zum Saalboden
    b.append(rect(-ox - 14, bot, 2 * ox + 28, EYE_IN - bot + 2, "#2a1a12"))
    b.append(rect(-ox - 14, bot, 2 * ox + 28, 2.4, "#6b4630"))
    b.append(rect(-ox - 14, EYE_IN - 3, 2 * ox + 28, 5, "#120b08"))
    # Lautsprecher
    for s in (-1, 1):
        sx = s * (ox + 33)
        b.append(rect(sx - 16, -24, 32, EYE_IN + 24, "#0b0808", rx=2))
        b.append(circ(sx, -10, 7, "#1d1716"))
        b.append(circ(sx, 14, 11, "#1d1716"))
        b.append(circ(sx, 14, 4, "#2c2422"))
    # Neon über der Bühne
    neon = 'letter-spacing="1.5"'
    b.append(text(0, top - 26, "BANG BANG BAR", 15, "none",
                  extra=f'stroke="#38c6ff" stroke-width="2.4" opacity="0.8" filter="url(#nb)" {neon}'))
    b.append(text(0, top - 26, "BANG BANG BAR", 15, "#e6f8ff", extra=f'stroke="#5ad1ff" stroke-width="0.5" {neon}'))
    return defs, b


def plank_floor(c, lo, hi, nearest=False):
    u, hwp, hhp, yt, yb = band(c, lo, hi, EYE_IN, C_ROOM, nearest)
    els = [rect(-hwp - 5, yt, 2 * hwp + 10, yb - yt, "#36221a")]
    PW = 14.0
    Xmax = (hwp + 10) * EYE_IN / yt
    j = -int(Xmax / PW) - 1
    while j * PW < Xmax:
        if j % 2:
            X0, X1 = j * PW, (j + 1) * PW
            els.append(poly([(X0 * yt / EYE_IN, yt), (X1 * yt / EYE_IN, yt),
                             (X1 * yb / EYE_IN, yb), (X0 * yb / EYE_IN, yb)], "#41291e"))
        j += 1
    return wrap(u, els)


def tables(c, xs, z_floor):
    base = EYE_IN * (c.D - C_ROOM) / (z_floor - C_ROOM)
    defs = radial("cg", "#ff4a3a", 0.55) + radial("sh", "#000", 0.45)
    b = []
    for x in xs:
        b.append(ell(x, base, 34, 3, "url(#sh)"))
        for s in (-1, 1):
            cx = x + s * 23
            bx = cx + s * 6.5
            b.append(rect(cx - 7, base - 17, 14, 2.4, "#2a1a13"))
            b.append(rect(cx - 6, base - 17, 1.4, 17, "#1c110c"))
            b.append(rect(cx + 4.6, base - 17, 1.4, 17, "#1c110c"))
            b.append(rect(bx - 1, base - 35, 2, 19, "#2a1a13", rx=1))
        b.append(rect(x - 1.3, base - 27, 2.6, 27, "#1c110c"))
        b.append(ell(x, base - 0.6, 7, 1.3, "#1c110c"))
        b.append(rect(x - 17, base - 28.5, 34, 2.2, "#3a2519"))
        b.append(ell(x, base - 28.5, 17, 2.2, "#5a3a2a"))
        b.append(circ(x, base - 32, 9, "url(#cg)"))
        b.append(rect(x - 1.4, base - 34, 2.8, 4, "#e2362f", rx=1))
    return defs, b


@inner("room_floor3", "Saal – Holzboden hinten", DW + 400)
def _rf3(c):
    return "", [plank_floor(c, DW + 400, PROS_D)]


@inner("room_tables_far", "Saal – Tische & Stühle hinten", DW + 397)
def _tf(c):
    return tables(c, [-245, -150, -55, 55, 150, 245], DW + 400)


@inner("room_floor2", "Saal – Holzboden Mitte", DW + 330)
def _rf2(c):
    return "", [plank_floor(c, DW + 330, DW + 400)]


@inner("room_tables_near", "Saal – Tische & Stühle vorne", DW + 327)
def _tn(c):
    return tables(c, [-200, -98, 98, 200], DW + 330)


@inner("room_lamps", "Saal – Hängelampen", DW + 230)
def _lamps(c):
    defs = radial("lg", "#ffbf5e", 0.45)
    b = []
    for x in (-130, -45, 45, 130):
        b.append(rect(x - 0.3, -c.hh - 2, 0.6, c.hh - 38, "#0b0807"))
        b.append(poly([(x - 18, 60), (x + 18, 60), (x + 8, -31), (x - 8, -31)], "#ffcf8a", 'opacity="0.05"'))
        b.append(circ(x, -30, 24, "url(#lg)"))
        b.append(poly([(x - 8, -31), (x + 8, -31), (x + 4, -40), (x - 4, -40)], "#b8842c"))
        b.append(ell(x, -31, 8, 1.2, "#ffe7b0"))
    return defs, b


@inner("room_floor1", "Saal – Holzboden vorne", DW + 150)
def _rf1(c):
    return "", [plank_floor(c, DW + 150, DW + 330, nearest=True)]


# =========================================================================== STADT
@layer("roadhouse", "Roadhouse mit Fenster (Portal 1)", DW, hw=364.4, world=True, px=7680, group="Stadt")
def _roadhouse(c):
    FW, top, bot = 300, -170, 130
    wx, wy = WIN
    hole = f"M {-FW} {top} H {FW} V {bot} H {-FW} Z M {-wx} {-wy} V {wy} H {wx} V {-wy} Z"
    defs = ('<linearGradient id="fac" x1="0" y1="-190" x2="0" y2="130" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#2a201c"/><stop offset="1" stop-color="#3b2b25"/></linearGradient>'
            '<radialGradient id="spill" cx="0" cy="0" r="330" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#d0182c" stop-opacity="0.45"/>'
            '<stop offset="1" stop-color="#d0182c" stop-opacity="0"/></radialGradient>'
            + radial("lampglow", "#ffd28c", 0.55) + blur_filter("neonblur", 2.2)
            + f'<clipPath id="facclip"><path d="{hole}" clip-rule="evenodd"/></clipPath>')
    b = [path(hole, "url(#fac)", 'fill-rule="evenodd"'), path(hole, "url(#spill)", 'fill-rule="evenodd"')]
    lines = "".join(rect(x, top, 0.9, bot - top, "#000", extra='opacity="0.2"') for x in range(-FW + 6, FW, 12))
    b.append(f'<g clip-path="url(#facclip)">{lines}</g>')
    b.append(rect(-FW - 12, top - 18, 2 * FW + 24, 20, "#1d1613"))
    b.append(rect(-FW - 12, top, 2 * FW + 24, 2.5, "#120d0b"))
    b.append(path(f"M {-wx - 8} {-wy - 8} H {wx + 8} V {wy + 8} H {-wx - 8} Z "
                  f"M {-wx} {-wy} V {wy} H {wx} V {-wy} Z", "#d6c9ad", 'fill-rule="evenodd"'))
    b.append(rect(-wx - 16, wy + 8, 2 * wx + 32, 6, "#c4b597"))
    b.append(rect(-wx - 16, wy + 14, 2 * wx + 32, 2.5, "#000", extra='opacity="0.35"'))
    ts = 'letter-spacing="2"'
    b.append(text(0, -86, "ROADHOUSE", 26, "none",
                  extra=f'stroke="#ff2d55" stroke-width="4" opacity="0.7" filter="url(#neonblur)" {ts}'))
    b.append(text(0, -86, "ROADHOUSE", 26, "#ffe3ea", extra=f'stroke="#ff4d6d" stroke-width="0.9" {ts}'))
    # Sockel, Tür, Treppe
    b.append(rect(-FW, EYE_IN, 2 * FW, bot - EYE_IN, "#2a2523"))
    b.append(rect(-FW, EYE_IN, 2 * FW, 2, "#3a3431"))
    b.append(circ(-230, -28, 55, "url(#lampglow)"))
    b.append(rect(-262, -14, 64, EYE_IN + 14, "#1a1210"))
    b.append(rect(-256, -8, 52, EYE_IN + 8, "#4a2f22"))
    b.append(rect(-244, 0, 28, 20, "#f0c06a", extra='opacity="0.85"'))
    b.append(rect(-236, -31, 12, 6, "#ffe2a8"))
    for i, (w, col) in enumerate([(80, "#3b3532"), (92, "#35302d"), (104, "#2f2a28")]):
        b.append(rect(-230 - w / 2, EYE_IN + 2 + i * 9.5, w, 10, col))
    b.append(rect(170, -60, 90, 72, "#d6c9ad"))
    b.append(rect(176, -54, 78, 60, "#6b4a2a"))
    b.append(rect(176, -54, 78, 60, "#f0c06a", extra='opacity="0.35"'))
    b.append(rect(214, -54, 2, 60, "#d6c9ad"))
    b.append(rect(176, -25, 78, 2, "#d6c9ad"))
    return defs, b


@layer("town_ground", "Straße vor dem Roadhouse", DW - 10, world=True, group="Stadt")
def _tground(c):
    return "", [rect(-c.hw, STREET, 2 * c.hw, c.hh - STREET, "#1c2326")] + sidewalk(c, STREET) + \
        road(c, STREET, "#262d30", dash_op=0.7, ppu=F / c.D)


@layer("street", "Straßenzeile: Diner, Häuser, Wasserturm", 14500, world=True, px=7680, group="Stadt")
def _street(c):
    rng = random.Random(9)
    st = STREET
    win, dark = "#f2c46d", "#1b2627"
    b = []
    blds = [(-5400, -3800, -120, "#243133"), (-3800, -2900, -210, "#2b393b"), (-2900, -2000, -60, "#223032"),
            (-2000, -1150, -150, "#283637"), (400, 1000, -140, "#2a3839"), (1000, 1650, -260, "#223031"),
            (1650, 2050, -90, "#283637"), (2700, 3600, -170, "#243233"), (3600, 5400, -100, "#223032")]
    for x0, x1, top, col in blds:
        b.append(rect(x0, top, x1 - x0, st - top + 5, col))
        b.append(rect(x0 - 8, top - 12, x1 - x0 + 16, 14, "#182224"))
        yy = top + 26
        while yy < st - 40:
            xx = x0 + 22
            while xx < x1 - 40:
                b.append(rect(xx, yy, 22, 28, win if rng.random() < 0.45 else dark))
                xx += 52
            yy += 54
    # Double R Diner
    b.append(rect(-1150, -40, 750, st + 45, "#2f3c3e"))
    b.append(rect(-1170, -56, 790, 18, "#1c2627"))
    b.append(rect(-1110, -12, 620, 46, win))
    for xx in range(-1110, -490, 62):
        b.append(rect(xx, -12, 6, 46, "#2f3c3e"))
    b.append(rect(-470, 4, 46, st - 4, "#1a1210"))
    b.append(rect(-805, -118, 10, 64, "#141c1d"))
    b.append(rect(-905, -178, 200, 64, "#e8e0cf", rx=10))
    b.append(rect(-893, -166, 176, 40, "#c8202a", rx=7))
    b.append(text(-805, -137, "DOUBLE R", 27, "#fff3e0", extra='letter-spacing="1.5"'))
    # Wasserturm
    tx = 2380
    for lx in (-70, -25, 25, 70):
        b.append(f'<line x1="{tx + lx * 0.7}" y1="-200" x2="{tx + lx * 1.2}" y2="{st}" '
                 f'stroke="#1a2425" stroke-width="7"/>')
    b.append(f'<line x1="{tx - 60}" y1="-40" x2="{tx + 60}" y2="-40" stroke="#1a2425" stroke-width="5"/>')
    b.append(rect(tx - 90, -335, 180, 140, "#2f3e40", rx=12))
    b.append(poly([(tx - 98, -335), (tx, -390), (tx + 98, -335)], "#243234"))
    b.append(text(tx, -255, "TWIN PEAKS", 22, "#c9d2cf", extra='letter-spacing="1"'))
    # Laternen
    defs = radial("lg", "#ffd28c", 0.6)
    for lx in (-330, 330):
        b.append(rect(lx - 3, -150, 6, st + 150, "#141c1d"))
        b.append(circ(lx, -150, 60, "url(#lg)"))
        b.append(circ(lx, -150, 8, "#ffe9b8"))
    b.append(rect(-c.hw, st, 2 * c.hw, c.hh - st, "#1a2023"))
    b.append(rect(-c.hw, st, 2 * c.hw, 4, "#2c3438"))
    b += sidewalk(c, st)
    b += road(c, st, "#252c2f", dash_op=0.7, ppu=F / c.D)
    return defs, b


@layer("trafficlight", "Ampel an der Leitung", 13000, world=True, px=7680, group="Stadt")
def _traffic(c):
    st = STREET
    defs = radial("red", "#ff2a2a", 0.55) + radial("redc", "#ff2a2a", 0.9, 0.0)
    wire = "#0b0f10"
    b = []
    for dy in (0, 12):
        b.append(f'<path d="M {n(-c.hw - 5)} {-280 + dy} L -560 {-265 + dy} Q 0 {-199 + dy} 560 {-265 + dy} '
                 f'L {n(c.hw + 5)} {-280 + dy}" fill="none" stroke="{wire}" stroke-width="2.6"/>')
    for px_ in (-560, 560):
        b.append(rect(px_ - 6, -275, 12, st + 280, "#0d1314"))
        b.append(rect(px_ - 50, -268, 100, 6, "#0d1314"))
    b.append(rect(-1.2, -232, 2.4, 20, wire))
    b.append(circ(0, -200, 48, "url(#red)"))
    b.append(rect(-10, -212, 20, 52, "#101213", rx=3))
    b.append(rect(-12, -212, 24, 3, "#0a0b0b"))
    b.append(circ(0, -200, 5.5, "#ff2e2e"))
    b.append(circ(0, -200, 11, "url(#redc)"))
    b.append(circ(0, -186, 5.5, "#2a2d2c"))
    b.append(circ(0, -172, 5.5, "#2a2d2c"))
    return defs, b


@layer("roadside_far", "Straßenrand: Zaun, Pick-up, Briefkasten", 12000, world=True, px=7680, group="Stadt")
def _roadside_far(c):
    rng = random.Random(31)
    st = STREET
    b = []
    for s_ in (-1, 1):
        x0 = 150
        b.append(rect(s_ * x0 if s_ > 0 else -2600, st - 26, 2450, 3, "#6f7a77"))
        b.append(rect(s_ * x0 if s_ > 0 else -2600, st - 14, 2450, 3, "#6f7a77"))
        x = x0
        while x < 2600:
            b.append(poly([(s_ * x, st), (s_ * x, st - 32), (s_ * (x + 2.5), st - 36), (s_ * (x + 5), st - 32),
                           (s_ * (x + 5), st)], "#8a9592"))
            x += 13
        for _ in range(14):
            bx = s_ * rng.uniform(170, 2500)
            b.append(ell(bx, st - 6, rng.uniform(30, 70), rng.uniform(10, 18), "#1d2f2b"))
    # Pick-up
    tx = -360
    b.append(ell(tx, st, 80, 5, "#000", 'opacity="0.35"'))
    b.append(rect(tx - 75, st - 42, 150, 32, "#5a2d24", rx=6))
    b.append(rect(tx - 58, st - 70, 62, 32, "#5a2d24", rx=8))
    b.append(rect(tx - 50, st - 64, 46, 20, "#9fb4b7", rx=4, extra='opacity="0.45"'))
    b.append(rect(tx - 75, st - 30, 150, 4, "#3d1e18"))
    for wx_ in (tx - 45, tx + 45):
        b.append(circ(wx_, st - 9, 11, "#0d0d0d"))
        b.append(circ(wx_, st - 9, 4.5, "#5b5f60"))
    # Briefkasten
    b.append(rect(168, st - 42, 4, 42, "#1c2426"))
    b.append(rect(158, st - 54, 24, 14, "#3a4a50", rx=6))
    return "", b


@layer("roadside_near", "Straßenrand: Telefonmasten, Bank, Büsche", 10500, world=True, px=7680, group="Stadt")
def _roadside_near(c):
    rng = random.Random(37)
    st = STREET
    b = []
    for x in (-2300, -1250, 1250, 2300, -300, 300):
        b.append(rect(x - 5, -270, 10, st + 270, "#141a1b"))
        b.append(rect(x - 42, -250, 84, 7, "#141a1b"))
        b.append(rect(x - 30, -232, 60, 5, "#141a1b"))
        for ix in (-36, -14, 14, 36):
            b.append(rect(x + ix - 2, -258, 4, 8, "#3a4446"))
    # Bank & Mülleimer
    b.append(rect(-240, st - 22, 64, 5, "#3a2a20"))
    b.append(rect(-240, st - 40, 64, 4, "#3a2a20"))
    b.append(rect(-238, st - 17, 4, 17, "#141a1b"))
    b.append(rect(-182, st - 17, 4, 17, "#141a1b"))
    b.append(rect(210, st - 30, 20, 30, "#1f2a2c", rx=2))
    for s_ in (-1, 1):
        for _ in range(16):
            bx = s_ * rng.uniform(330, 3600)
            r = rng.uniform(26, 60)
            b.append(ell(bx, st - r * 0.4, r, r * 0.55, "#183029"))
    return "", b


def _mk_verge(i, D, seed):
    @layer(f"verge{i}", f"Grünstreifen & Büsche am Straßenrand {i}/3", D, world=True, group="Stadt")
    def _v(c):
        rng = random.Random(seed)
        st = STREET
        k2 = (ROAD_HALF + 45) / STREET
        y1 = c.hh * 1.02
        col = ["#1d2b26", "#1a2823", "#172521"][i - 1]
        b = []
        for s_ in (-1, 1):
            b.append(poly([(s_ * k2 * st, st), (s_ * (c.hw + 5), st), (s_ * (c.hw + 5), y1), (s_ * k2 * y1, y1)], col))
            x = k2 * st + 8
            while x < c.hw:
                r = rng.uniform(14, 34) * (1 + x / 3000)
                b.append(ell(s_ * x, st - r * 0.35, r, r * 0.6, "#15241f"))
                if rng.random() < 0.35:
                    h = rng.uniform(80, 220) * (1 + x / 2500)
                    b.append(poly(fir(s_ * x, st + 2, h, h * 0.36, 5, rng), "#132420"))
                x += rng.uniform(40, 110)
        return "", b


for _i, (_D, _seed) in enumerate(((12300, 41), (11000, 43), (9800, 47)), 1):
    _mk_verge(_i, _D, _seed)


# =========================================================================== WALD
@layer("sign", "Schild 'Welcome to Twin Peaks'", 9000, px=7680, group="Wald")
def _sign(c):
    b = []
    b.append(ground([(430, c.hh), (300, 260), (190, 110), (140, 70), (240, 48), (400, 40), (600, 36),
                     (c.hw + 5, 30)], c.hh, "#23382f"))
    wood, cream = "#5b3b27", "#e3d3ae"
    g = []
    g.append(rect(262, -2, 7, 48, "#3b2616"))
    g.append(rect(440, -2, 7, 48, "#3b2616"))
    g.append(rect(228, -46, 252, 56, wood, rx=3))
    g.append(rect(233, -41, 242, 46, "none", rx=2, extra=f'stroke="{cream}" stroke-width="1.4"'))
    g.append(poly([(244, -10), (258, -32), (266, -22), (276, -36), (292, -10)], "#7d9a8f"))
    g.append(poly([(258, -32), (262, -26), (255, -26)], cream))
    g.append(poly([(276, -36), (280, -30), (272, -30)], cream))
    serif = 'Liberation Serif, serif'
    g.append(text(385, -28, "WELCOME TO", 8.5, cream, serif, 400, 'letter-spacing="1.2"'))
    g.append(text(385, -11, "TWIN PEAKS", 17, cream, serif, 700, 'letter-spacing="0.6"'))
    g.append(text(385, 0.5, "POPULATION 51,201", 6.2, cream, serif, 400, 'letter-spacing="0.8"'))
    b.append(f'<g transform="translate(355,46) scale(0.75) translate(-355,-46)">{"".join(g)}</g>')
    return "", b


@layer("forest_band", "Waldhänge & Baumreihen vor der Stadt", 7000, group="Wald")
def _fband(c):
    rng = random.Random(11)
    col = "#1f3934"
    sw = lambda x: 38 + 0.00005 * x * x
    b = [ground([(-c.hw - 5, sw(-c.hw)), (-600, sw(-600)), (-300, sw(-300)), (0, sw(0)), (300, sw(300)),
                 (600, sw(600)), (c.hw + 5, sw(c.hw))], c.hh, col)]
    # linker Hang
    base_l = lambda x: -50 + (x + 1000) / 440 * 104
    edge = [(-c.hw - 20, base_l(-c.hw - 20))]
    for off, h0, h1 in ((0, 55, 120), (14, 40, 95)):
        x = -c.hw - 20 + rng.uniform(0, 8)
        while x < -575:
            y = base_l(x) + off
            if off == 0:
                edge.append((x, y))
            h = rng.uniform(h0, h1) * (1 - 0.45 * (x + 1000) / 440)
            b.append(poly(fir(x, y + 4, h, h * 0.38, 5, rng), col))
            x += rng.uniform(8, 16)
    edge += [(-560, sw(-560) + 2)]
    b.append(ground(edge, c.hh, col))
    # rechter Hang (lässt das Schild frei)
    base_r = lambda x: 51.5 - (x - 520) / 480 * 91.5
    edge = [(560, c.hh), (500, sw(500) + 2)]
    for off, h0, h1 in ((0, 50, 125), (14, 40, 95)):
        x = 525 + rng.uniform(0, 8)
        while x < c.hw + 20:
            y = base_r(x) + off
            if off == 0:
                edge.append((x, y))
            h = rng.uniform(h0, h1)
            b.append(poly(fir(x, y + 4, h, h * 0.38, 5, rng), col))
            x += rng.uniform(8, 16)
    b.append(ground(edge + [(c.hw + 20, -40)], c.hh, col))
    b += road(c, sw(0) - 0.5, "#212d2b", dash_op=0.4)
    rows = [(44, 14, 30, 6, 12, -960, 960), (54, 18, 40, 6, 12, -960, 960), (66, 24, 52, 7, 13, -960, 960),
            (80, 30, 64, 7, 14, -960, 960), (96, 36, 78, 8, 15, -960, 960), (116, 44, 92, 9, 17, -960, 960),
            (138, 52, 108, 10, 18, -960, 960)]
    b += tree_rows(rng, col, rows, sw)
    d, m = mist(c, sw, 18, 0.18)
    return d, b + [m]


@layer("fog", "Nebelbänke", 5500, group="Wald")
def _fog(c):
    defs = blur_filter("bl", 11)
    b = ['<g filter="url(#bl)">',
         ell(-520, 58, 340, 10, "#e6eeea", 'opacity="0.24"'),
         ell(600, 66, 380, 10, "#e6eeea", 'opacity="0.24"'),
         ell(-260, 92, 360, 9, "#e6eeea", 'opacity="0.16"'),
         ell(330, 88, 330, 9, "#e6eeea", 'opacity="0.16"'),
         "</g>"]
    return defs, b


@layer("firs_back", "Tannen hinten (dichte Reihen)", 5000, group="Wald")
def _firs_back(c):
    rng = random.Random(23)
    col = "#1a332e"
    gy = lambda x: 150 + 0.00006 * x * x
    b = [ground([(x, gy(x)) for x in range(-int(c.hw) - 10, int(c.hw) + 20, 40)], c.hh, col)]
    b += road(c, gy(0) - 0.5, "#212d2b", dash_op=0.4)
    rows = [(160, 40, 110, 8, 16, -960, 960), (182, 50, 140, 9, 18, -960, 960), (190, 180, 330, 16, 30, -960, -470),
            (190, 180, 330, 16, 30, 470, 960), (208, 60, 170, 10, 20, -960, 960), (238, 70, 210, 11, 22, -960, 960),
            (272, 80, 240, 13, 24, -960, 960)]
    b += tree_rows(rng, col, rows, gy, n_t=6)
    d, m = mist(c, gy, 42, 0.17)
    return d, b + [m]


@layer("firs_mid", "Tannen Mitte", 4000, group="Wald")
def _firs_mid(c):
    rng = random.Random(13)
    col = "#16302c"
    gy = lambda x: 318 - 0.00009 * x * x
    b = []
    for x0, x1 in ((-990, -470), (470, 990)):
        for off in (0, 22):
            x = x0 + rng.uniform(0, 30)
            while x < x1:
                h = rng.uniform(330, 560) - off * 3
                b.append(poly(fir(x, gy(x) + off + 4, h, h * 0.32, 7, rng), col))
                x += rng.uniform(34, 64)
    b.append(ground([(x, gy(x)) for x in range(-int(c.hw) - 10, int(c.hw) + 20, 40)], c.hh, col))
    b += road(c, gy(0) - 0.5, "#212d2b", dash_op=0.4)
    rows = [(330, 60, 150, 10, 22, -960, 960), (368, 70, 190, 12, 24, -960, 960), (414, 90, 230, 14, 28, -960, 960)]
    b += tree_rows(rng, col, rows, gy, n_t=6)
    d, m = mist(c, gy, 50, 0.13)
    return d, b + [m]


@layer("firs_mid2", "Tannen halbnah", 3200, group="Wald")
def _firs_mid2(c):
    rng = random.Random(29)
    col = "#122a26"
    gy = lambda x: 410 - 0.00008 * x * x
    b = []
    for x0, x1 in ((-1000, -560), (560, 1000)):
        x = x0 + rng.uniform(0, 30)
        while x < x1:
            h = rng.uniform(420, 660)
            b.append(poly(fir(x, gy(x) + 6, h, h * 0.3, 8, rng), col))
            x += rng.uniform(50, 90)
    b.append(ground([(x, gy(x)) for x in range(-int(c.hw) - 10, int(c.hw) + 20, 40)], c.hh, col))
    b += road(c, gy(0) - 0.5, "#212d2b", dash_op=0.4)
    rows = [(436, 80, 200, 14, 28, -960, 960), (486, 100, 240, 16, 32, -960, 960)]
    b += tree_rows(rng, col, rows, gy, n_t=6)
    d, m = mist(c, gy, 55, 0.1)
    return d, b + [m]


@layer("firs_near", "Tannen nah", 2500, group="Wald")
def _firs_near(c):
    rng = random.Random(17)
    col = "#0e221e"
    b = []
    for x, by, h, w in [(-1040, 600, 1180, 500), (-880, 600, 1000, 400), (-730, 600, 780, 300),
                        (1030, 600, 1220, 520), (880, 600, 940, 380), (720, 600, 700, 270)]:
        b.append(poly(fir(x, by, h, w, 8, rng), col))
    gy = lambda x: 470 - 0.00005 * x * x
    b.append(ground([(x, gy(x)) for x in range(-int(c.hw) - 10, int(c.hw) + 20, 40)], c.hh, col))
    b += road(c, gy(0) - 0.5, "#212d2b", dash_op=0.4)
    rows = [(490, 60, 170, 18, 36, -960, 960), (530, 80, 210, 22, 40, -960, 960)]
    b += tree_rows(rng, col, rows, gy, n_t=6)
    d, m = mist(c, gy, 60, 0.08)
    return d, b + [m]


@layer("fog_front", "Nebelschleier vorne", 1800, group="Wald")
def _fogf(c):
    defs = blur_filter("bl", 13)
    b = ['<g filter="url(#bl)">',
         ell(-460, 396, 520, 14, "#e6eeea", 'opacity="0.2"'),
         ell(500, 384, 480, 13, "#e6eeea", 'opacity="0.17"'),
         ell(0, 408, 640, 14, "#e6eeea", 'opacity="0.14"'),
         "</g>"]
    return defs, b


@layer("foreground", "Vordergrund: Äste & Farne", 1200, group="Wald")
def _fg(c):
    rng = random.Random(19)
    col = "#050e0b"
    b = []
    # hängende Tannenäste oben links und rechts
    def bough(sx, x_root, y_root, length, droop, thick):
        out = []
        steps = 26
        stem_top, stem_bot = [], []
        for i in range(steps + 1):
            t = i / steps
            x = sx * (x_root - t * length)
            y = y_root + droop * t * t
            w = thick * (1 - 0.85 * t)
            stem_top.append((x, y - w / 2))
            stem_bot.append((x, y + w / 2))
        out.append(poly(stem_top + list(reversed(stem_bot)), col))
        for i in range(1, steps):
            t = i / steps
            x = sx * (x_root - t * length)
            y = y_root + droop * t * t
            L = (110 - 70 * t) * rng.uniform(0.75, 1.15)
            wd = (34 - 18 * t) * rng.uniform(0.8, 1.2)
            # herabhängende Nadelbüschel (zwei Lagen)
            out.append(poly([(x - wd, y), (x + wd, y), (x + sx * wd * 0.2, y + L)], col))
            out.append(poly([(x - wd * 0.7, y + L * 0.35), (x + wd * 0.7, y + L * 0.35),
                             (x - sx * wd * 0.3, y + L * 1.15)], col))
            out.append(poly([(x - wd * 0.8, y + 2), (x + wd * 0.8, y + 2), (x, y - L * 0.35)], col))
        return out
    b.append(path(f"M {n(-c.hw - 5)} {n(-c.hh - 5)} L -560 {n(-c.hh - 5)} C -700 -470 -860 -430 {n(-c.hw - 5)} -380 Z", col))
    b += bough(1, c.hw + 5, -470, 560, 70, 26)
    b += bough(-1, c.hw + 5, -400, 420, 90, 22)
    b += bough(-1, c.hw + 5, -545, 700, 40, 20)
    b.append(path(f"M {n(c.hw + 5)} {n(-c.hh - 5)} L 520 {n(-c.hh - 5)} C 640 -480 800 -440 {n(c.hw + 5)} -420 Z", col))
    # Eule auf dem linken Ast
    ox, oy = -566, -322
    owl = [path(f"M {ox - 24} {oy} C {ox - 30} {oy - 40} {ox - 22} {oy - 66} {ox - 14} {oy - 74} "
                f"L {ox - 16} {oy - 84} L {ox - 5} {oy - 77} L {ox + 5} {oy - 77} L {ox + 16} {oy - 84} "
                f"L {ox + 14} {oy - 74} C {ox + 22} {oy - 66} {ox + 30} {oy - 40} {ox + 24} {oy} Z", col),
           poly([(ox - 6, oy - 2), (ox - 2, oy + 22), (ox + 2, oy - 2)], col),
           circ(ox - 8, oy - 60, 4.2, "#e8b54a"), circ(ox + 8, oy - 60, 4.2, "#e8b54a"),
           circ(ox - 8, oy - 60, 1.8, "#050e0b"), circ(ox + 8, oy - 60, 1.8, "#050e0b")]
    b.append(f'<g transform="translate({ox},{oy}) scale(0.8) translate({-ox},{-oy})">' + ''.join(owl) + '</g>')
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
    for f_ in os.listdir(SVG_DIR):
        os.remove(os.path.join(SVG_DIR, f_))
    ordered = sorted(LAYERS, key=lambda L: -L["D"])
    manifest = dict(F=F, camera=dict(start=0.0, window_plane=DW, room_view=C_ROOM, curtain_plane=CURT_D,
                                     end=CEND), layers=[])
    for i, L in enumerate(ordered, 1):
        c = Ctx(L)
        defs, body = L["build"](c)
        body = "".join(body)
        if L["dy"]:
            body = f'<g transform="translate(0,{n(L["dy"])})">{body}</g>'
        pw = L["px"]
        ph = pw * 9 // 16
        fname = f"{i:02d}_{L['key']}"
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{pw}" height="{ph}" '
               f'viewBox="{n(-c.hw)} {n(-c.hh)} {n(2 * c.hw)} {n(2 * c.hh)}">'
               f'<title>{L["title"]}</title><defs>{defs}</defs>{body}</svg>')
        with open(os.path.join(SVG_DIR, fname + ".svg"), "w") as fh:
            fh.write(svg)
        Wworld = 2 * KX * (L["D"] - L["ref"])
        manifest["layers"].append(dict(
            file=fname, key=L["key"], title=L["title"], group=L["group"], D=L["D"], ref=L["ref"],
            px_w=pw, px_h=ph, world_w=Wworld,
            ae_z=L["D"] - F, ae_scale=100 * Wworld / pw))
    with open(os.path.join(ROOT, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=1, ensure_ascii=False)
    print(f"{len(ordered)} Ebenen geschrieben")


if __name__ == "__main__":
    main()
