"""
Backrooms – Depth-Parallax-Assets (Kamerafahrt in die Tiefe)

Ein einziger, durchgehender Backrooms-Gang wird per Raycasting gerendert und
in Tiefenbänder zerschnitten. Jede Ebene enthält nur die Objekte ihres Bandes;
alles hinter dem Schnitt ist transparent. Dadurch passen die Kanten aller
Ebenen in der Startposition der Kamera pixelgenau aufeinander.

Aufruf:  python3 tools/render_layers.py [--w 3840 --h 2160 --ss 2 --out .]
"""
import os
import argparse
import numpy as np
from multiprocessing import Pool
from PIL import Image
from scipy.ndimage import gaussian_filter

# --------------------------------------------------------------------------
# Szene (Maße in Metern, Kamera im Ursprung, Blick in +z, y zeigt nach unten)
# --------------------------------------------------------------------------
TX = 0.70                     # tan(halber horizontaler Bildwinkel) -> ~70°
EYE = 1.55                    # Augenhöhe
CEIL = 2.70                   # Raumhöhe
XL, XR = -2.05, 2.75          # Gangwände (Kamera leicht links der Mitte)
LAMP_X = 0.5 * (XL + XR)      # Lampenreihe in Gangmitte
LAMP_Z0, LAMP_DZ = 1.2, 3.6   # Lampenraster entlang z
DEAD_LAMPS = {5, 9, 14, 21}   # kaputte Leuchten
SIDE_DEPTH = 3.4              # Tiefe der Nebenräume hinter Wandöffnungen
WALL_T = 0.22                 # Wandstärke
FOG = np.array([0.86, 0.80, 0.55])
FOG_DIST = 42.0

# (x0, x1, z0, z1) – raumhohe Säulen
PILLARS = [(-1.90, -1.35, 2.4, 2.95),
           (1.20, 1.75, 7.2, 7.8),
           (-1.35, -0.75, 21.0, 21.6),
           (1.30, 1.90, 30.0, 30.6),
           (-1.50, -0.90, 43.2, 43.8),
           (1.20, 1.80, 57.6, 58.2)]
# (Seite, z0, z1, Höhe) – Durchgänge in den Seitenwänden
OPENINGS = [('L', 5.0, 6.6, 2.15),
            ('R', 10.2, 11.6, 2.15),
            ('R', 18.0, 19.6, 2.15),
            ('L', 26.0, 27.6, 2.15),
            ('R', 36.4, 38.0, 2.15),
            ('L', 49.0, 50.6, 2.15)]
# Querwand mit Tür: (z, x0, x1, Türhöhe)
FRONT = (14.0, -0.45, 0.95, 2.25)

# Ebenen: Band für Objekte/Leuchten, Schnitttiefe (dahinter transparent),
# Ebenen-Tiefe (Position der Karte im 3D-Raum)
LAYERS = {
    '05_vordergrund':   dict(band=(0.0, 4.5),   cut=4.5,  plane=4.5),
    '04_saeulengang':   dict(band=(4.5, 9.0),   cut=9.0,  plane=9.0),
    '02_durchgang':     dict(band=(9.0, 14.3),  cut=14.3, plane=14.0),
    '00_hintergrund':   dict(band=(14.3, 1e9),  cut=None, plane=35.0),
}

INF = 1e9


# --------------------------------------------------------------------------
# Hilfsfunktionen: Rauschen, Kantenglättung
# --------------------------------------------------------------------------
def hash2(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 144665) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    h = h ^ (h >> 16)
    return h.astype(np.float64) / 4294967295.0


def vnoise(x, y, seed):
    xi = np.floor(x)
    yi = np.floor(y)
    xf = x - xi
    yf = y - yi
    xi = xi.astype(np.int64)
    yi = yi.astype(np.int64)
    u = xf * xf * xf * (xf * (xf * 6 - 15) + 10)
    v = yf * yf * yf * (yf * (yf * 6 - 15) + 10)
    a = hash2(xi, yi, seed)
    b = hash2(xi + 1, yi, seed)
    c = hash2(xi, yi + 1, seed)
    d = hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v


def fbm(x, y, fp, seed, octaves=5, freq=1.0, gain=0.5):
    """fBm; Oktaven, die kleiner als der Pixel-Footprint sind, werden ausgeblendet."""
    total = 0.0
    norm = 0.0
    amp = 1.0
    for o in range(octaves):
        wl = 1.0 / freq
        fade = np.clip((wl / np.maximum(fp, 1e-6) - 2.0) / 3.0, 0.0, 1.0)
        n = vnoise(x * freq, y * freq, seed + o * 17)
        total = total + amp * (0.5 + (n - 0.5) * fade)
        norm += amp
        amp *= gain
        freq *= 2.0
    return total / norm


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def line_cov(dist, halfw, fp):
    """Antialiaste Linie: Deckung 0..1 einer Linie der halben Breite halfw."""
    w = np.maximum(halfw, fp * 0.5)
    cov = np.clip((w - dist) / np.maximum(fp, 1e-6) + 0.5, 0.0, 1.0)
    return cov * (halfw / w)


def detail(L, fp):
    return np.clip((L / np.maximum(fp, 1e-6) - 2.0) / 4.0, 0.0, 1.0)


# --------------------------------------------------------------------------
# Materialien
# --------------------------------------------------------------------------
def wallpaper(s, h, fp):
    base = np.array([0.80, 0.71, 0.40])
    P = 0.20
    q = (s / P) % 1.0
    det = detail(P, fp)
    band = np.where(q < 0.5, 1.0, -1.0)
    tone = 1.0 + 0.035 * band * det
    # feine Nadelstreifen
    dq = np.minimum(np.abs(q - 0.5), np.minimum(q, 1.0 - q)) * P
    tone *= 1.0 - 0.12 * line_cov(dq, 0.0025, fp)
    # Rauten-Ornament im dunklen Streifen
    ds = (q - 0.75) * P
    hp = 0.10
    col = np.floor(s / P)
    dh = (((h / hp) + 0.5 * (col % 2)) % 1.0 - 0.5) * hp
    dd = np.abs(ds) + np.abs(dh)
    ring = line_cov(np.abs(dd - 0.022), 0.0022, fp) * detail(0.05, fp)
    dot = line_cov(dd, 0.005, fp) * detail(0.03, fp)
    tone *= 1.0 - (0.09 * ring + 0.07 * dot) * (band < 0)
    # Schmutz / Unregelmäßigkeit
    g = fbm(s * 0.8, h * 0.8, fp * 0.8, 11, 6)
    tone *= 0.86 + 0.28 * g
    c = base[None, :] * tone[:, None]
    # aufsteigende Feuchtigkeit vom Teppich
    tide = 0.18 + 0.45 * smoothstep(0.35, 0.75, fbm(s * 0.45, 3.1, fp * 0.45, 23, 5))
    m = smoothstep(tide + 0.05, tide - 0.05, h)
    tline = np.exp(-((h - tide) / 0.025) ** 2)
    damp = np.array([0.80, 0.74, 0.58])
    c = c * (1.0 - (m * 0.18 + tline * 0.12)[:, None] * (1.0 - damp)[None, :] * 2.2)
    # Wasserflecken / Laufspuren von der Decke
    sv = fbm(s * 0.9, 0.5, fp * 0.9, 31, 4)
    L = np.clip((sv - 0.60) * 5.0, 0.0, 1.0) * (0.6 + 1.0 * fbm(s * 4.0, 1.5, fp * 4.0, 33, 3))
    var = fbm(s * 6.0, h * 2.5, fp * 6.0, 37, 4)
    edge = CEIL - L + 0.25 * (var - 0.5)
    ms = smoothstep(edge - 0.08, edge + 0.30, h) * (L > 0.02) * smoothstep(0.35, 0.65, var + 0.15)
    c = c * (1.0 - 0.15 * ms)[:, None] * np.array([1.0, 0.97, 0.88])[None, :] ** ms[:, None]
    # Sockelleiste
    bb = h < 0.11
    if bb.any():
        bcol = np.array([0.76, 0.69, 0.50]) * (0.94 + 0.12 * fbm(s[bb] * 3, h[bb] * 3, fp[bb] * 3, 51, 3))[:, None]
        c[bb] = bcol
    lip = line_cov(np.abs(h - 0.11), 0.004, fp)
    c *= (1.0 - 0.25 * lip)[:, None]
    shadow = smoothstep(0.16, 0.11, h) * (h >= 0.11)
    c *= (1.0 - 0.18 * shadow)[:, None]
    return c


def trim(s, h, fp):
    base = np.array([0.74, 0.67, 0.47])
    g = fbm(s * 2, h * 2, fp * 2, 61, 4)
    return base[None, :] * (0.9 + 0.2 * g)[:, None]


def ceiling(x, z, fp, corridor, emis_ok):
    gx = (x - (LAMP_X - 0.3)) / 0.6
    gz = z / 0.6
    ix = np.floor(gx).astype(np.int64)
    iz = np.floor(gz).astype(np.int64)
    fx = gx - ix
    fz = gz - iz
    dline = np.minimum(np.minimum(fx, 1 - fx), np.minimum(fz, 1 - fz)) * 0.6
    tbar = line_cov(dline, 0.012, fp)
    th = hash2(ix, iz, 71)
    tone = (0.95 + 0.08 * th) * (0.92 + 0.16 * fbm(x * 14, z * 14, fp * 14, 73, 3))
    c = np.array([0.82, 0.79, 0.63])[None, :] * tone[:, None]
    # Wasserflecken auf einzelnen Platten
    st = hash2(ix, iz, 79) < 0.10
    if st.any():
        cxp = 0.3 + 0.2 * (hash2(ix, iz, 83) - 0.5)
        czp = 0.3 + 0.2 * (hash2(ix, iz, 89) - 0.5)
        r = np.hypot((fx * 0.6 - cxp), (fz * 0.6 - czp))
        rr = 0.10 + 0.12 * hash2(ix, iz, 97) + 0.03 * (fbm(x * 20, z * 20, fp * 20, 101, 2) - 0.5)
        stain = smoothstep(rr, rr - 0.05, r) * 0.18 + np.exp(-((r - rr) / 0.008) ** 2) * 0.25 * detail(0.03, fp)
        stain *= st
        c = c * (1.0 - stain[:, None] * np.array([0.6, 0.8, 1.4])[None, :])
    # fehlende Platte (dunkel)
    miss = (hash2(ix, iz, 107) < 0.012) & (ix != 0)
    c[miss] = np.array([0.10, 0.09, 0.06])
    tb = np.array([0.88, 0.86, 0.77])
    c = c * (1 - tbar[:, None]) + tb[None, :] * tbar[:, None]

    emis = np.zeros(len(x))
    k = np.round((z - LAMP_Z0) / LAMP_DZ).astype(np.int64)
    lz = LAMP_Z0 + k * LAMP_DZ
    panel = corridor & (ix == 0) & (np.abs(z - lz) < 0.6) & (k >= 0)
    if panel.any():
        px = (x - LAMP_X)
        pz = (z - lz)
        edge = np.minimum(0.3 - np.abs(px), 0.6 - np.abs(pz))
        frame = edge < 0.035
        dead = np.isin(k, list(DEAD_LAMPS))
        # Diffusor mit Prismenraster
        grid = 0.94 + 0.06 * (line_cov(np.abs(((pz / 0.1) % 1.0) - 0.5) * 0.1, 0.004, fp) +
                              line_cov(np.abs(((px / 0.1) % 1.0) - 0.5) * 0.1, 0.004, fp))
        lit = panel & ~frame & ~dead
        dark = panel & ~frame & dead
        alu = panel & frame
        c[alu] = np.array([0.70, 0.69, 0.64])
        c[dark] = np.array([0.50, 0.50, 0.46])[None, :] * grid[dark][:, None]
        lit_e = lit & emis_ok
        lit_n = lit & ~emis_ok         # Leuchte außerhalb des Bandes: als "aus" malen
        c[lit_n] = np.array([0.80, 0.79, 0.72])
        soft = smoothstep(0.035, 0.09, edge)
        emis[lit_e] = (0.8 + 0.2 * soft[lit_e]) * grid[lit_e]
    return c, emis


def carpet(x, z, fp):
    base = np.array([0.60, 0.51, 0.29])
    mott = fbm(x * 2.5, z * 2.5, fp * 2.5, 41, 5)
    fib = fbm(x * 70, z * 70, fp * 70, 43, 3)
    stains = fbm(x * 0.32 + 7.3, z * 0.32, fp * 0.32, 47, 4)
    ms = smoothstep(0.55, 0.64, stains)
    edge = np.exp(-((stains - 0.55) / 0.01) ** 2) * detail(0.05, fp)
    tone = (0.86 + 0.28 * mott) * (0.88 + 0.24 * fib)
    c = base[None, :] * tone[:, None]
    c = c * (1.0 - 0.32 * ms - 0.12 * edge)[:, None]
    c = c * np.where(ms[:, None] > 0.5, np.array([0.95, 0.98, 0.92])[None, :], 1.0)
    return c


# --------------------------------------------------------------------------
# Raycaster
# --------------------------------------------------------------------------
def in_band(z, band):
    return (z >= band[0]) & (z < band[1])


def render_strip(args):
    name, y0, y1, Wo, Ho, ss = args
    cfg = LAYERS[name]
    band = cfg['band']
    W = Wo * ss
    Hs = Ho * ss
    TY = TX * Ho / Wo
    py = np.arange(y0 * ss, y1 * ss) + 0.5
    px = np.arange(W) + 0.5
    NX, NY = np.meshgrid((px - W / 2) / (W / 2), (py - Hs / 2) / (Hs / 2))
    dx = (NX * TX).ravel()
    dy = (NY * TY).ravel()
    n = dx.size
    pix = 2.0 * TX / W

    with np.errstate(divide='ignore', invalid='ignore'):
        tw = np.where(dx > 1e-12, XR / dx, np.where(dx < -1e-12, XL / dx, INF))
        tf = np.where(dy > 1e-12, EYE / dy, np.where(dy < -1e-12, (EYE - CEIL) / dy, INF))
    z = np.minimum(np.minimum(tw, tf), INF)
    typ = np.where(tw < tf, 0, np.where(dy > 0, 2, 1))     # 0 Wand, 1 Decke, 2 Boden
    nxv = np.where(typ == 0, -np.sign(dx), 0.0)
    nyv = np.where(typ == 2, -1.0, np.where(typ == 1, 1.0, 0.0))
    nzv = np.zeros(n)
    s = np.where(dx < 0, z + 100.0, z)                     # Tapetenkoordinate
    corridor = np.ones(n, bool)
    is_trim = np.zeros(n, bool)

    # --- Seitenöffnungen ---------------------------------------------------
    for side, z0, z1, hd in OPENINGS:
        if not in_band(np.array(z0), band):
            continue
        sgn = -1.0 if side == 'L' else 1.0
        wx = XL if side == 'L' else XR
        h = EYE - dy * z
        m = (typ == 0) & (np.sign(dx) == sgn) & (z >= z0) & (z <= z1) & (h < hd)
        if not m.any():
            continue
        idx = np.where(m)[0]
        ddx, ddy = dx[idx], dy[idx]
        tx_out = (wx + sgn * WALL_T) / ddx
        hx = EYE - ddy * tx_out
        with np.errstate(divide='ignore', invalid='ignore'):
            tl = np.where(ddy < 0, (EYE - hd) / ddy, INF)
        jamb = tx_out > z1
        lint = ~jamb & (hx > hd)
        through = ~jamb & ~lint
        # Laibung
        j = idx[jamb]
        z[j] = z1
        nxv[j], nyv[j], nzv[j] = 0, 0, -1
        typ[j] = 0
        s[j] = dx[j] * z1 + 500
        is_trim[j] = True
        # Sturz-Unterseite
        l_ = idx[lint]
        z[l_] = tl[lint]
        nxv[l_], nyv[l_], nzv[l_] = 0, 1, 0
        typ[l_] = 0
        s[l_] = tl[lint] + 600
        is_trim[l_] = True
        # in den Nebenraum
        t_ = idx[through]
        xb = wx + sgn * SIDE_DEPTH
        tb = xb / dx[t_]
        tft = tf[t_]
        z[t_] = np.minimum(tb, tft)
        typ[t_] = np.where(tb < tft, 0, np.where(dy[t_] > 0, 2, 1))
        nxv[t_] = np.where(typ[t_] == 0, -sgn, 0.0)
        nyv[t_] = np.where(typ[t_] == 2, -1.0, np.where(typ[t_] == 1, 1.0, 0.0))
        nzv[t_] = 0
        s[t_] = z[t_] + 300
        corridor[t_] = False

    # --- Querwand mit Tür ---------------------------------------------------
    zw, x0, x1, hd = FRONT
    if in_band(np.array(zw), band):
        m = z > zw
        xw = dx * zw
        hw = EYE - dy * zw
        door = (xw > x0) & (xw < x1) & (hw < hd)
        f = m & ~door
        z[f] = zw
        typ[f] = 0
        nxv[f], nyv[f], nzv[f] = 0, 0, -1
        s[f] = xw[f] + 200
        corridor[f] = True
        is_trim[f] = False
        g = m & door
        zt = zw + WALL_T
        xt = dx * zt
        ht = EYE - dy * zt
        inside = (xt > x0) & (xt < x1) & (ht < hd)
        jm = g & ~inside
        if jm.any():
            with np.errstate(divide='ignore', invalid='ignore'):
                t0 = np.where(dx < 0, x0 / dx, INF)
                t1 = np.where(dx > 0, x1 / dx, INF)
                tl = np.where(dy < 0, (EYE - hd) / dy, INF)
            tt = np.stack([t0, t1, tl])
            tt = np.where((tt >= zw - 1e-6) & (tt <= zt + 1e-6), tt, INF)
            which = np.argmin(tt, axis=0)
            tmin = np.min(tt, axis=0)
            jm = jm & (tmin < z)
            z[jm] = tmin[jm]
            typ[jm] = 0
            nxv[jm] = np.where(which[jm] == 0, 1.0, np.where(which[jm] == 1, -1.0, 0.0))
            nyv[jm] = np.where(which[jm] == 2, 1.0, 0.0)
            nzv[jm] = 0
            s[jm] = tmin[jm] + 700
            is_trim[jm] = True
            corridor[jm] = True

    # --- Säulen -------------------------------------------------------------
    for (px0, px1, pz0, pz1) in PILLARS:
        if not in_band(np.array(pz0), band):
            continue
        with np.errstate(divide='ignore', invalid='ignore'):
            ta = np.where(np.abs(dx) > 1e-12, px0 / dx, np.where(px0 <= 0, -INF, INF))
            tb = np.where(np.abs(dx) > 1e-12, px1 / dx, np.where(px1 >= 0, INF, -INF))
        tmin_x = np.minimum(ta, tb)
        tmax_x = np.maximum(ta, tb)
        tnear = np.maximum(tmin_x, pz0)
        tfar = np.minimum(tmax_x, pz1)
        hit = (tnear <= tfar) & (tnear > 0) & (tnear < z)
        if not hit.any():
            continue
        sideface = tmin_x > pz0
        z[hit] = tnear[hit]
        typ[hit] = 0
        sh = hit & sideface
        fr = hit & ~sideface
        nxv[sh] = -np.sign(dx[sh])
        nyv[sh] = 0
        nzv[sh] = 0
        s[sh] = tnear[sh] + 800
        nxv[fr], nyv[fr], nzv[fr] = 0, 0, -1
        s[fr] = dx[fr] * pz0 + 900
        corridor[hit] = True
        is_trim[hit] = False

    # --- Schnitt -------------------------------------------------------------
    cut = cfg['cut']
    alpha = np.ones(n) if cut is None else ((z <= cut) | ~corridor).astype(np.float64)

    # --- Shading --------------------------------------------------------------
    z = np.minimum(z, 600.0)
    Px, Py, Pz = dx * z, dy * z, z
    dl = np.sqrt(dx * dx + dy * dy + 1.0)
    cosi = np.abs(nxv * dx + nyv * dy + nzv) / dl
    fp = z * pix * dl / np.maximum(cosi, 0.08)
    h = EYE - Py

    col = np.zeros((n, 3))
    emis = np.zeros(n)

    wm = typ == 0
    wt = wm & is_trim
    ww = wm & ~is_trim
    if ww.any():
        col[ww] = wallpaper(s[ww], h[ww], fp[ww])
    if wt.any():
        col[wt] = trim(s[wt], h[wt], fp[wt])
    cm = typ == 1
    if cm.any():
        cc, ee = ceiling(Px[cm], Pz[cm], fp[cm], corridor[cm], in_band(Pz[cm], band))
        col[cm] = cc
        emis[cm] = ee
    fm = typ == 2
    if fm.any():
        col[fm] = carpet(Px[fm], Pz[fm], fp[fm])

    # Beleuchtung durch die Leuchtenreihe
    Ly = (EYE - CEIL) + 0.02
    kc = np.round((Pz - LAMP_Z0) / LAMP_DZ).astype(np.int64)
    E = np.zeros(n)
    halo = np.zeros(n)
    for j in range(-3, 4):
        k = kc + j
        valid = (k >= 0) & ~np.isin(k, list(DEAD_LAMPS))
        Lz = LAMP_Z0 + k * LAMP_DZ
        vx, vy, vz = LAMP_X - Px, Ly - Py, Lz - Pz
        d2 = vx * vx + vy * vy + vz * vz
        d = np.sqrt(d2) + 1e-9
        cs = np.clip((nxv * vx + nyv * vy + nzv * vz) / d, 0, 1)
        cl = np.clip((Py - Ly) / d, 0, 1)
        E += valid * cs * (0.3 + 0.7 * cl) / (d2 + 0.9)
        halo += valid * np.exp(-np.sqrt(vx * vx + vz * vz) / 0.9) * (typ == 1)
    light = 0.50 + 1.25 * E + 0.25 * halo

    # Nebenräume: dunkler, nur Streulicht aus dem Gang
    side = ~corridor
    if side.any():
        dist = np.minimum(np.abs(Px - XL), np.abs(Px - XR))
        light[side] *= 0.18 + 0.45 * np.exp(-dist[side] / 1.4)

    # Ambient Occlusion an Kanten
    ao = np.ones(n)
    ao[wm] *= (1 - 0.30 * np.exp(-h[wm] / 0.16)) * (1 - 0.22 * np.exp(-(CEIL - h[wm]) / 0.18))
    dwall = np.minimum(np.abs(Px - XL), np.abs(Px - XR))
    ao[fm] *= 1 - 0.30 * np.exp(-dwall[fm] / 0.25)
    ao[cm] *= 1 - 0.20 * np.exp(-dwall[cm] / 0.25)
    for (px0, px1, pz0, pz1) in PILLARS:
        if not in_band(np.array(pz0), band):
            continue
        ddp = np.hypot(np.maximum(np.maximum(px0 - Px, Px - px1), 0),
                       np.maximum(np.maximum(pz0 - Pz, Pz - pz1), 0))
        ao[fm | cm] *= 1 - 0.35 * np.exp(-ddp[fm | cm] / 0.22)

    rgb = col * (light * ao)[:, None]
    lampcol = np.array([1.0, 0.98, 0.86])
    lit = emis > 0
    rgb[lit] = rgb[lit] * (1 - emis[lit][:, None]) + lampcol[None, :] * (1.15 * emis[lit])[:, None]

    # Dunst / Tiefenverlauf
    fo = 1.0 - np.exp(-np.maximum(z - 2.5, 0) / FOG_DIST)
    rgb = rgb * (1 - fo)[:, None] + FOG[None, :] * fo[:, None]
    emis = emis * (1 - fo)

    # leichte Farbkorrektur (gelbstichig, etwas Kontrast)
    rgb = np.clip(rgb, 0, 1.4)
    rgb = rgb / (1 + 0.18 * rgb) * 1.18
    rgb = np.clip(rgb, 0, 1) ** np.array([1.0, 0.98, 1.06])

    # Supersampling auflösen (straight alpha)
    hs = (y1 - y0)
    def down(a):
        return a.reshape(hs, ss, Wo, ss, *a.shape[2:]).mean(axis=(1, 3))
    a2 = alpha.reshape(hs * ss, W)
    rgb2 = rgb.reshape(hs * ss, W, 3)
    A = down(a2)
    C = down(rgb2 * a2[..., None])
    C = np.where(A[..., None] > 1e-6, C / np.maximum(A[..., None], 1e-6), 0)
    Em = down((emis * alpha).reshape(hs * ss, W))
    return y0, C.astype(np.float32), A.astype(np.float32), Em.astype(np.float32)


def render_layer(name, Wo, Ho, ss, procs=4, strip=60):
    jobs = [(name, y, min(y + strip, Ho), Wo, Ho, ss) for y in range(0, Ho, strip)]
    C = np.zeros((Ho, Wo, 3), np.float32)
    A = np.zeros((Ho, Wo), np.float32)
    E = np.zeros((Ho, Wo), np.float32)
    with Pool(procs) as pool:
        for y0, c, a, e in pool.imap_unordered(render_strip, jobs):
            y1 = y0 + c.shape[0]
            C[y0:y1], A[y0:y1], E[y0:y1] = c, a, e
    return C, A, E


# --------------------------------------------------------------------------
# Dunst ("Wolken") und Staub
# --------------------------------------------------------------------------
def haze_layer(Wo, Ho, seed, kind):
    """Dunstschwaden als "Wolken"-Ebene: fleckig, ohne gleichmäßigen Schleier,
    damit an den Kanten der Raum-Ebenen keine sichtbaren Rechtecke entstehen."""
    yy, xx = np.mgrid[0:Ho, 0:Wo].astype(np.float64)
    x = xx / Wo * (Wo / Ho) * 1.0
    y = yy / Ho
    fp = np.full_like(x, 1e-9)
    warp = fbm(x * 2.0, y * 2.0, fp, seed + 5, 4)
    if kind == 'fern':
        n1 = fbm(x * 1.4 + warp * 0.9, y * 3.5 + warp * 0.3, fp, seed, 6)
        n2 = fbm(x * 3.5 + warp * 0.5, y * 8.0, fp, seed + 9, 5)
        dens = smoothstep(0.48, 0.72, n1) * 0.7 + smoothstep(0.54, 0.76, n2) * 0.4
        prof = 0.45 + 0.55 * np.exp(-((y - 0.58) / 0.25) ** 2)
        alpha = np.clip(dens * prof * 0.42, 0, 0.5)
        col = np.stack([0.95 + 0.0 * x, 0.90 + 0.03 * warp, 0.70 + 0.06 * warp], -1)
    else:
        n1 = fbm(x * 1.2 + warp * 1.1, y * 4.0 + warp * 0.4, fp, seed, 6)
        n2 = fbm(x * 3.0 + 3.0, y * 9.0 + warp * 0.6, fp, seed + 13, 5)
        dens = smoothstep(0.52, 0.78, n1) * 0.75 + smoothstep(0.58, 0.80, n2) * 0.35
        prof = 0.25 + 0.75 * np.exp(-((y - 0.78) / 0.20) ** 2) + 0.35 * np.exp(-((y - 0.15) / 0.12) ** 2)
        alpha = np.clip(dens * prof * 0.38, 0, 0.42)
        col = np.stack([0.97 + 0.0 * x, 0.92 + 0.02 * warp, 0.74 + 0.05 * warp], -1)
    return col.astype(np.float32), alpha.astype(np.float32)


def dust_layer(Wo, Ho, seed=7):
    rng = np.random.default_rng(seed)
    sc = Wo / 3840.0
    acc = np.zeros((Ho, Wo), np.float32)
    N = 1600
    xs = rng.uniform(0, Wo, N)
    ys = rng.uniform(0, Ho, N)
    r = (rng.pareto(2.2, N) + 1.0) * 1.4 * sc
    r = np.minimum(r, 26 * sc)
    b = rng.uniform(0.25, 0.9, N) / np.maximum(r / (2.5 * sc), 1.0) ** 0.8
    for xi, yi, ri, bi in zip(xs, ys, r, b):
        R = int(ri * 3) + 2
        x0, x1 = max(int(xi) - R, 0), min(int(xi) + R + 1, Wo)
        y0, y1 = max(int(yi) - R, 0), min(int(yi) + R + 1, Ho)
        if x0 >= x1 or y0 >= y1:
            continue
        gy, gx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(gx - xi, gy - yi) / ri
        spot = np.where(ri > 8 * sc, smoothstep(1.0, 0.85, d) * 0.55 + smoothstep(1.0, 0.95, d) * 0.2,
                        np.exp(-d * d * 1.5))
        acc[y0:y1, x0:x1] = np.maximum(acc[y0:y1, x0:x1], spot * bi)
    col = np.zeros((Ho, Wo, 3), np.float32)
    col[...] = np.array([1.0, 0.96, 0.82], np.float32)
    return col, np.clip(acc, 0, 1)


# --------------------------------------------------------------------------
def save_rgba(path, C, A):
    img = np.dstack([np.clip(C, 0, 1), np.clip(A, 0, 1)[..., None]])
    Image.fromarray((img * 255 + 0.5).astype(np.uint8), 'RGBA').save(path, optimize=False, compress_level=6)


def save_rgb(path, C):
    Image.fromarray((np.clip(C, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(path, compress_level=6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--w', type=int, default=3840)
    ap.add_argument('--h', type=int, default=2160)
    ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--out', default=os.path.join(os.path.dirname(__file__), '..'))
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    eb = os.path.join(a.out, 'ebenen')
    li = os.path.join(a.out, 'licht')
    os.makedirs(eb, exist_ok=True)
    os.makedirs(li, exist_ok=True)
    k = a.w / 3840.0
    lampcol = np.array([1.0, 0.97, 0.82], np.float32)

    for name in LAYERS:
        if a.only and a.only not in name:
            continue
        print('render', name, flush=True)
        C, A, E = render_layer(name, a.w, a.h, a.ss)
        # kleiner Bloom direkt in der Ebene
        bloom = gaussian_filter(E, 5 * k) * 0.55 + gaussian_filter(E, 18 * k) * 0.25
        C = np.clip(C + bloom[..., None] * lampcol * (A[..., None] > 0), 0, 1)
        save_rgba(os.path.join(eb, f'{name}.png'), C, A)
        # separater Glow (Füllmethode "Addieren") zum Flackern
        G = gaussian_filter(E, 22 * k) * 0.9 + gaussian_filter(E, 80 * k) * 0.7 + gaussian_filter(E, 260 * k) * 0.6
        save_rgb(os.path.join(li, f'{name}_glow.png'), G[..., None] * lampcol)

    if not a.only or 'wolken' in a.only:
        print('render wolken', flush=True)
        C, A = haze_layer(a.w, a.h, 211, 'fern')
        save_rgba(os.path.join(eb, '01_wolken_dunst_fern.png'), C, A)
        C, A = haze_layer(a.w, a.h, 307, 'nah')
        save_rgba(os.path.join(eb, '03_wolken_dunst_nah.png'), C, A)
    if not a.only or 'staub' in a.only:
        print('render staub', flush=True)
        C, A = dust_layer(a.w, a.h)
        save_rgba(os.path.join(eb, '06_staub.png'), C, A)


if __name__ == '__main__':
    main()
