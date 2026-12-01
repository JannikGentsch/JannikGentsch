import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw
from common import fbm, fbm1d, ss, hexc, grad_stops, lerp

OUT = "/home/user/JannikGentsch/2001-space-odyssey-zoom"
f32 = np.float32


class Cv:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.P = np.zeros((h, w, 3), f32)
        s.A = np.zeros((h, w), f32)

    def grid(s):
        Y, X = np.mgrid[0:s.h, 0:s.w].astype(f32)
        return X, Y

    def over(s, color, alpha, x0=0, y0=0):
        """composite colour (HxWx3 or rgb) with alpha onto region starting at x0,y0 (clipped)"""
        h, w = alpha.shape
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(s.w, x0 + w), min(s.h, y0 + h)
        if xa >= xb or ya >= yb:
            return
        a = alpha[ya - y0:yb - y0, xa - x0:xb - x0, None]
        c = color[ya - y0:yb - y0, xa - x0:xb - x0] if np.ndim(color) == 3 else np.asarray(color, f32)
        P = s.P[ya:yb, xa:xb]
        P *= (1 - a)
        P += c * a
        A = s.A[ya:yb, xa:xb]
        A *= (1 - a[..., 0])
        A += a[..., 0]

    def save(s, name, fill=(0, 0, 0)):
        a = s.A[..., None]
        rgb = np.where(a > 1e-4, s.P / np.maximum(a, 1e-4), np.asarray(fill, f32))
        save_rgba(name, rgb, s.A)


def save_rgba(name, rgb, a):
    arr = np.dstack([np.clip(rgb, 0, 1), np.clip(a, 0, 1)])
    Image.fromarray((arr * 255 + 0.5).astype(np.uint8), 'RGBA').save(os.path.join(OUT, name), compress_level=6)
    print('saved', name, arr.shape[1], 'x', arr.shape[0], flush=True)


def polymask(h, w, polys, sh=3):
    m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round(np.asarray(p, f32) * (1 << sh)).astype(np.int32) for p in polys], 255,
                 lineType=cv2.LINE_AA, shift=sh)
    return m.astype(f32) / 255


def rrect(x0, y0, x1, y1, r, n=12):
    pts = []
    for cx, cy, a0 in [(x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)]:
        for k in range(n + 1):
            a = np.radians(a0 + 90 * k / n)
            pts.append((cx + r * np.cos(a), cy + r * np.sin(a)))
    return np.array(pts, f32)


def color(h, w, c):
    return np.broadcast_to(hexc(c), (h, w, 3)).copy()


# ----------------------------------------------------------------------------- spheres
def sphere(size, R, tex, L=(-0.35, -0.8, 0.48), tilt=0.0, term=(-0.03, 0.10), limb=0.35,
           atmo=None, atmo_w=0.02, amb=0.0):
    c = size / 2
    Y, X = np.mgrid[0:size, 0:size].astype(f32)
    x, y = (X + 0.5 - c) / R, (Y + 0.5 - c) / R
    r = np.sqrt(x * x + y * y)
    nz = np.sqrt(np.clip(1 - r * r, 0, 1))
    ct, st = np.cos(tilt), np.sin(tilt)
    xr, yr = x * ct + y * st, -x * st + y * ct
    lat = np.arcsin(np.clip(yr, -1, 1))
    lon = np.arctan2(xr, np.maximum(nz, 1e-4))
    Hm, Wm = tex.shape[:2]
    mu = ((lon / np.pi + 0.5) * (Wm - 1)).astype(f32)
    mv = ((lat / np.pi + 0.5) * (Hm - 1)).astype(f32)
    alb = cv2.remap(tex, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    Lv = np.array(L, f32) / np.linalg.norm(L)
    d = x * Lv[0] + y * Lv[1] + nz * Lv[2]
    shade = ss(term[0], term[1], d) * (0.12 + 0.88 * np.clip(d, 0, 1) ** 0.8)
    shade *= (1 - limb) + limb * nz ** 0.5
    rgb = alb * (shade + amb)[..., None]
    a = np.clip((1 - r) * R + 0.5, 0, 1)
    if atmo is not None:
        lit = np.clip((x * Lv[0] + y * Lv[1]) / np.maximum(r, 1e-4) * 0.8 + 0.4, 0, 1)
        g = np.exp(-np.clip(r - 1, 0, None) / atmo_w) * (r > 0.97) * lit
        g *= ss(0.97, 1.0, r)
        ga = np.clip(g * 0.85, 0, 1)
        rgb = rgb * a[..., None] + hexc(atmo) * (ga * (1 - a))[..., None] + hexc(atmo) * (ga * a * 0.25)[..., None]
        a = np.clip(a + ga * (1 - a), 0, 1)
        rgb = rgb / np.maximum(a, 1e-4)[..., None]
    return np.clip(rgb, 0, 1), a


def jupiter_map(Hm=3072, Wm=6144):
    rows = np.arange(Hm)
    latd = (rows / Hm - 0.5) * 180
    prof = fbm1d(Hm, 18, 5, 501)
    b = 0.55 + 0.30 * np.sin(np.radians(latd) * 24 + 0.9 * np.sin(np.radians(latd) * 7)) + 0.5 * (prof - 0.5)
    b += 0.25 * np.exp(-(latd / 6) ** 2)                     # bright equatorial zone
    b -= 0.25 * (np.exp(-((latd - 12) / 4) ** 2) + np.exp(-((latd + 13) / 4) ** 2))   # main belts
    bandcol = grad_stops(np.clip(b, 0, 1), [(0, '#6e432c'), (0.28, '#9a6a47'), (0.48, '#c79d76'),
                                             (0.66, '#e3cfae'), (0.85, '#f1e8d8'), (1, '#f7f2e8')])
    pole = ss(55, 85, np.abs(latd))[:, None] * 0.75
    bandcol = bandcol * (1 - pole) + hexc('#8a8273') * pole
    warp = (fbm(Hm, Wm, 21, 225, 7, 502) - 0.5) * 51 + (fbm(Hm, Wm, 42, 51, 6, 505) - 0.5) * 33
    Ym = np.clip(rows[:, None] + warp, 0, Hm - 1).astype(np.int32)
    m = bandcol[Ym]
    m *= (0.90 + 0.20 * fbm(Hm, Wm, 6, 60, 5, 503))[..., None]
    Y, X = np.mgrid[0:Hm, 0:Wm].astype(f32)
    # great red spot
    r0, c0 = (19 / 180 + 0.5) * Hm, 0.58 * Wm
    sw = (fbm(Hm, Wm, 30, 30, 5, 506) - 0.5) * 0.25
    e = np.sqrt(((X - c0) / 278) ** 2 + ((Y - r0) / 72) ** 2) + sw
    spot = ss(1.0, 0.75, e)
    collar = ss(1.45, 1.1, e) * (1 - spot)
    m = lerp(m, hexc('#efe1c8'), collar * 0.8)
    m = lerp(m, lerp(hexc('#c97b52'), hexc('#a8452e'), ss(0.8, 0.2, e)), spot)
    # white ovals
    rr = np.random.default_rng(7)
    for _ in range(7):
        oc, orow = rr.uniform(0.3, 0.75) * Wm, (rr.uniform(30, 40) / 180 + 0.5) * Hm
        eo = np.sqrt(((X - oc) / 51) ** 2 + ((Y - orow) / 24) ** 2)
        m = lerp(m, hexc('#f6f1e6'), ss(1.0, 0.6, eo) * 0.9)
    return np.clip(m, 0, 1).astype(f32)


def moon_map(kind, Hm=1024, Wm=2048):
    n1 = fbm(Hm, Wm, 120, 120, 6, 600 + len(kind))
    n2 = fbm(Hm, Wm, 30, 30, 5, 610 + len(kind))
    if kind == 'io':
        m = grad_stops(n1, [(0, '#c08a34'), (0.45, '#e0c766'), (0.7, '#efe3a2'), (1, '#f6f0c8')])
        spots = ss(0.72, 0.78, n2)
        m = lerp(m, hexc('#c4602a'), ss(0.62, 0.7, n2) * (1 - spots) * 0.7)
        m = lerp(m, hexc('#2e2118'), spots)
    elif kind == 'europa':
        m = grad_stops(n1, [(0, '#a88a6e'), (0.45, '#cbbba6'), (0.7, '#e2d8ca'), (1, '#f0ebe3')])
        for s, cx in [(620, 260), (621, 90), (622, 40)]:
            rn = fbm(Hm, Wm, cx, cx, 5, s)
            ridge = 1 - np.abs(rn * 2 - 1)
            m = lerp(m, hexc('#7f4f33'), ss(0.955, 0.985, ridge) * 0.75)
    else:  # ganymede
        m = grad_stops(n1, [(0, '#4e463e'), (0.45, '#7b7166'), (0.65, '#a59a89'), (1, '#cfc6b5')])
        m = lerp(m, hexc('#c9c0b0'), ss(0.55, 0.62, n2) * 0.5)
        rr = np.random.default_rng(3)
        for _ in range(60):
            cv2.circle(m, (int(rr.random() * Wm), int(rr.random() * Hm)), int(2 + rr.random() * 7),
                       tuple(float(v) for v in hexc('#eee8dc')), -1, cv2.LINE_AA)
    return np.clip(m, 0, 1).astype(f32)


def make_planets():
    L = (-0.40, -0.55, 0.73)
    size, R = 4000, 1790
    rgb, a = sphere(size, R, jupiter_map(), L, tilt=np.radians(3), term=(-0.04, 0.16), limb=0.45,
                    atmo='#f2d8b4', atmo_w=0.018)
    save_rgba('05_jupiter.png', rgb, a)
    for kind, fname in [('ganymede', '03_mond_ganymed.png'), ('europa', '04_mond_europa.png'), ('io', '07_mond_io.png')]:
        rgb, a = sphere(600, 285, moon_map(kind), L, term=(-0.02, 0.06), limb=0.25)
        save_rgba(fname, rgb, a)


# ----------------------------------------------------------------------------- background
def stars():
    w, h = 3840, 2160
    r = np.random.default_rng(1)
    base = np.zeros((h, w, 3), f32) + hexc('#020308')
    buf = np.zeros((h, w, 3), f32)
    cols = [hexc('#a9bcff'), hexc('#ffffff'), hexc('#fff0d6'), hexc('#ffd7a8')]
    for _ in range(11000):
        x, y = r.random() * w, r.random() * h
        b = r.random() ** 4
        c = cols[r.integers(0, 4)] * (0.25 + 0.9 * b)
        cv2.circle(buf, (int(x * 4), int(y * 4)), int(4 + 6 * b), tuple(float(v) for v in c), -1, cv2.LINE_AA, 2)
    glow = np.zeros_like(buf)
    for _ in range(160):
        x, y = r.random() * w, r.random() * h
        c = cols[r.integers(0, 4)]
        cv2.circle(glow, (int(x), int(y)), 3, tuple(float(v) for v in c), -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(glow, (0, 0), 5) * 2.2 + glow
    img = base + cv2.GaussianBlur(buf, (0, 0), 0.6) + glow
    save_rgba('01_sterne_statisch.png', img, np.ones((h, w), f32))


def milkyway():
    w, h = 3840, 2160
    C = Cv(w, h)
    X, Y = C.grid()
    # band from lower left to upper right
    p0, p1 = np.array([-0.1 * w, 0.95 * h]), np.array([1.1 * w, 0.20 * h])
    dvec = (p1 - p0) / np.linalg.norm(p1 - p0)
    nrm = np.array([-dvec[1], dvec[0]])
    dist = (X - p0[0]) * nrm[0] + (Y - p0[1]) * nrm[1]
    along = (X - p0[0]) * dvec[0] + (Y - p0[1]) * dvec[1]
    band = np.exp(-(dist / (0.13 * h)) ** 2) * (0.6 + 0.4 * np.sin(along / w * 2.5 + 1))
    cl = fbm(h, w, 260, 260, 7, 701)
    dust = ss(0.5, 0.68, fbm(h, w, 90, 220, 6, 702)) * np.exp(-(dist / (0.06 * h)) ** 2)
    glow = np.clip(band * (0.35 + 0.9 * cl) - dust * 0.5 * band, 0, 1)
    col = lerp(hexc('#7d86b8'), hexc('#e6cfb0'), ss(0.3, 0.9, cl * band))
    C.over(col, glow * 0.32)
    # micro stars inside the band
    r = np.random.default_rng(2)
    n = 60000
    xs, ys = r.random(n) * w, r.random(n) * h
    dd = (xs - p0[0]) * nrm[0] + (ys - p0[1]) * nrm[1]
    keep = r.random(n) < np.exp(-(dd / (0.12 * h)) ** 2)
    st = np.zeros((h, w), f32)
    np.add.at(st, (ys[keep].astype(int), xs[keep].astype(int)), r.random(keep.sum()) * 0.8 + 0.2)
    st = np.clip(cv2.GaussianBlur(st, (0, 0), 0.6) * 1.4, 0, 1)
    C.over(color(h, w, '#f2f0ff'), st * 0.85)
    # the sun, aligned above the moons
    sx, sy = 0.10 * w, 0.14 * h
    d = np.sqrt((X - sx) ** 2 + (Y - sy) ** 2)
    core = ss(14, 6, d)
    halo = np.exp(-d / 40) * 0.9 + np.exp(-d / 160) * 0.45 + np.exp(-d / 600) * 0.18
    ang = np.arctan2(Y - sy, X - sx)
    rays = (np.abs(np.cos(ang * 3 + 0.3)) ** 1500) * np.exp(-d / 90) * 0.7    # short 6-point diffraction spikes
    streak = np.exp(-((Y - sy) / 3) ** 2) * np.exp(-np.abs(X - sx) / 260) * 0.35
    sa = np.clip(core + halo + rays * 0.55 + streak, 0, 1)
    scol = lerp(hexc('#ffd9a0'), hexc('#ffffff'), np.clip(core + np.exp(-d / 60), 0, 1))
    C.over(scol, sa)
    C.save('02_milchstrasse_sonne.png', fill=hexc('#7d86b8'))


def monolith():
    """1:4:9 slab seen straight on. Large file, because the camera flies into it until it fills the frame."""
    fw, fh, mg = 2400, 5400, 10
    w, h = fw + 2 * mg, fh + 2 * mg
    C = Cv(w, h)
    X, Y = C.grid()
    u, v = (X - mg) / fw, np.clip((Y - mg) / fh, 0, 1)
    m = polymask(h, w, [[(mg, mg), (mg + fw, mg), (mg + fw, mg + fh), (mg, mg + fh)]])
    # deep black with a faint glossy sheen (reflections of Jupiter and the sun)
    sheen = (np.exp(-((u - 0.30 - v * 0.22) / 0.10) ** 2) * 0.045
             + np.exp(-((u - 0.74 + v * 0.08) / 0.045) ** 2) * 0.022)
    warm = np.exp(-((v - 0.55) / 0.35) ** 2) * np.exp(-((u - 0.5) / 0.4) ** 2) * 0.018
    fc = lerp(hexc('#101015'), hexc('#020203'), v ** 0.7) + sheen[..., None] * hexc('#c8c4d8') + warm[..., None] * hexc('#e0a070')
    fc = fc * (0.97 + 0.03 * fbm(h, w, 400, 400, 3, 77))[..., None]
    C.over(fc, m)
    # thin edge highlights: top edge lit by the sun above, sides very faint
    edge = np.zeros((h, w), f32)
    cv2.line(edge, (mg * 4, mg * 4), ((mg + fw) * 4, mg * 4), 1.0, 4 * 10, cv2.LINE_AA, 2)
    for x, b in ((mg, 0.55), (mg + fw, 0.12)):          # sun from the upper left
        cv2.line(edge, (x * 4, mg * 4), (x * 4, (mg + fh) * 4), b, 4 * 8, cv2.LINE_AA, 2)
    edge = cv2.GaussianBlur(edge, (0, 0), 3) * ss(1.0, 0.0, v * 1.3 + 0.0) ** 0.5
    C.over(color(h, w, '#b4b4c2'), np.clip(edge * 1.3, 0, 1) * m)
    C.save('06_monolith.png', fill=hexc('#050506'))


# ----------------------------------------------------------------------------- ship (8K)
def ship():
    w, h = 7680, 4320
    C = Cv(w, h)
    S = 2
    Ls, Hs, ys = 3050, 900, 640          # strip length/height, spine centre line
    im = Image.new('RGBA', (Ls * S, Hs * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda *p: [(x * S, y * S) for x, y in p]
    hull, hull2, dark, mid = (214, 212, 204, 255), (180, 178, 172, 255), (70, 72, 80, 255), (140, 140, 140, 255)

    def box(x0, x1, hh, col=hull, panels=True, win=False):
        d.rectangle(P((x0, ys - hh / 2), (x1, ys + hh / 2)), fill=col)
        d.rectangle(P((x0, ys - hh / 2), (x1, ys - hh / 2 + 10)), fill=(236, 235, 230, 255))
        d.rectangle(P((x0, ys + hh / 2 - 18), (x1, ys + hh / 2)), fill=(120, 120, 122, 255))
        if panels:
            for xx in np.arange(x0 + 40, x1 - 10, 70):
                d.line(P((xx, ys - hh / 2 + 10), (xx, ys + hh / 2 - 18)), fill=(165, 164, 158, 255), width=2 * S)
            d.line(P((x0, ys), (x1, ys)), fill=(170, 168, 162, 255), width=2 * S)
        if win:
            for xx in np.arange(x0 + 30, x1 - 40, 46):
                d.rectangle(P((xx, ys - 20), (xx + 20, ys - 6)), fill=(40, 44, 55, 255))

    # engine section (left end)
    d.polygon(P((0, ys - 120), (90, ys - 150), (90, ys + 150), (0, ys + 120)), fill=dark)
    for k in (-1, 0, 1):
        d.polygon(P((0, ys + k * 95 - 40), (-0, ys + k * 95 + 40), (60, ys + k * 95 + 26), (60, ys + k * 95 - 26)), fill=(30, 30, 34, 255))
    box(90, 520, 300, panels=True)
    box(520, 600, 190, col=hull2, panels=False)
    # truss with tanks
    tx0, tx1 = 600, Ls - 560
    for yy in (ys - 48, ys + 48):
        d.rectangle(P((tx0, yy - 8), (tx1, yy + 8)), fill=mid)
    step = 70
    for i, xx in enumerate(np.arange(tx0, tx1 - step, step)):
        a, b = (ys - 48, ys + 48) if i % 2 == 0 else (ys + 48, ys - 48)
        d.line(P((xx, a), (xx + step, b)), fill=(120, 120, 124, 255), width=5 * S)
        d.line(P((xx, ys - 48), (xx, ys + 48)), fill=(130, 130, 134, 255), width=4 * S)
    for cx in (800, 1180):
        for sgn in (-1, 1):
            yc = ys + sgn * 118
            d.rounded_rectangle(P((cx - 150, yc - 62), (cx + 150, yc + 62)), radius=60 * S, fill=hull)
            d.rounded_rectangle(P((cx - 150, yc - 62), (cx + 150, yc - 40)), radius=20 * S, fill=(238, 237, 232, 255))
            d.rounded_rectangle(P((cx - 150, yc + 38), (cx + 150, yc + 62)), radius=20 * S, fill=(128, 128, 130, 255))
            d.line(P((cx, yc + sgn * -62), (cx, ys + sgn * 48)), fill=mid, width=6 * S)
    box(1500, 1780, 160, win=False)
    box(2020, 2240, 140)
    # neck into the sphere
    box(Ls - 560, Ls, 200, win=True)
    # antenna mast + dish
    mx = Ls - 430
    d.rectangle(P((mx - 10, ys - 100 - 330), (mx + 10, ys - 100)), fill=mid)
    d.rectangle(P((mx - 80, ys - 440), (mx + 80, ys - 418)), fill=hull2)
    for k, dx in enumerate((-120, 0, 120)):
        cxd, cyd = mx + dx, ys - 520
        rx, ry = (95, 70) if k == 1 else (60, 44)
        d.ellipse(P((cxd - rx, cyd - ry), (cxd + rx, cyd + ry)), fill=(230, 229, 224, 255))
        d.ellipse(P((cxd - rx * 0.75, cyd - ry * 0.65), (cxd + rx * 0.8, cyd + ry * 0.8)), fill=(160, 160, 158, 255))
        d.line(P((cxd, cyd), (cxd + rx * 0.4, cyd - ry * 0.9)), fill=(90, 90, 95, 255), width=3 * S)
        d.line(P((cxd, cyd + ry * 0.6), (mx, ys - 430)), fill=mid, width=5 * S)
    im = im.resize((Ls, Hs), Image.LANCZOS)
    st = np.asarray(im).astype(f32) / 255
    yy = np.linspace(0, 1, Hs)[:, None, None]
    st[..., :3] *= 0.80 + 0.25 * (1 - yy)
    # place strip: right end (Ls, ys) at sphere centre, rotated so it runs down-left
    sc = np.array([0.36 * w, 0.70 * h])
    al = np.radians(5.7)
    R = np.array([[np.cos(al), np.sin(al)], [-np.sin(al), np.cos(al)]], f32)
    t = sc - R @ np.array([Ls - 40, ys], f32)
    M = np.hstack([R, t[:, None]]).astype(f32)
    # premultiply for clean warping
    pm = st.copy()
    pm[..., :3] *= pm[..., 3:4]
    wp = cv2.warpAffine(pm, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
    a = wp[..., 3]
    rgb = wp[..., :3] / np.maximum(a, 1e-4)[..., None]
    C.over(rgb, a)
    del wp, rgb
    # command sphere
    Rr = int(0.055 * w)
    Hm, Wm = 512, 1024
    tex = np.zeros((Hm, Wm, 3), f32) + hexc('#e4e2da')
    tex *= (0.93 + 0.1 * fbm(Hm, Wm, 30, 30, 3, 801))[..., None]
    for k in range(1, 12):
        cv2.line(tex, (0, int(Hm * k / 12)), (Wm, int(Hm * k / 12)), (0.72, 0.72, 0.70), 2, cv2.LINE_AA)
    for k in range(1, 24):
        cv2.line(tex, (int(Wm * k / 24), int(Hm * 0.08)), (int(Wm * k / 24), int(Hm * 0.92)), (0.74, 0.74, 0.72), 2, cv2.LINE_AA)
    for k in range(6):   # windows facing right (lon ~ +60..+85 deg)
        u0 = (np.radians(52 + k * 6) / np.pi + 0.5) * Wm
        cv2.rectangle(tex, (int(u0), int(Hm * 0.47)), (int(u0 + Wm * 0.022), int(Hm * 0.53)), (0.10, 0.12, 0.17), -1, cv2.LINE_AA)
    srgb, sa = sphere(2 * Rr + 8, Rr, tex, (-0.55, -0.42, 0.72), term=(-0.08, 0.25), limb=0.3, amb=0.05)
    C.over(srgb, sa, int(sc[0] - Rr - 4), int(sc[1] - Rr - 4))
    C.save('09_raumschiff.png', fill=hexc('#d4d2ca'))


# ----------------------------------------------------------------------------- station wheel (8K)
def station():
    w, h = 7680, 4320
    C = Cv(w, h)
    X, Y = C.grid()
    cx, cy, a, b = 1.02 * w, -0.16 * h, 0.56 * w, 0.50 * h
    dx, dy = (X - cx) / a, (Y - cy) / b
    rho = np.sqrt(dx * dx + dy * dy)
    th = np.arctan2(dy, dx)
    L = np.array([-0.45, -0.55, 0.70], f32)
    L /= np.linalg.norm(L)
    # spokes (drawn first, behind ring)
    sp = np.zeros((h, w), np.uint8)
    for ang in (0.655 * np.pi, 0.885 * np.pi):
        p = (cx + a * 0.90 * np.cos(ang), cy + b * 0.90 * np.sin(ang))
        cv2.line(sp, (int(cx * 4), int(cy * 4)), (int(p[0] * 4), int(p[1] * 4)), 255, 150, cv2.LINE_AA, 2)
    spm = sp.astype(f32) / 255
    sedge = cv2.GaussianBlur(spm, (0, 0), 12)
    scol = lerp(hexc('#55565c'), hexc('#d9d8d2'), np.clip(sedge * 1.2 - 0.2, 0, 1))
    C.over(scol, spm)
    # inner face (darker) + outer hull
    inner = ss(0.865, 0.875, rho) * ss(0.925, 0.915, rho)
    C.over(color(h, w, '#3a3b42') * (0.8 + 0.3 * ss(0.87, 0.92, rho))[..., None], inner)
    q = np.clip((rho - 0.92) / 0.085, 0, 1)
    hullm = ss(0.917, 0.923, rho) * ss(1.008, 1.002, rho)
    nout = np.stack([dx / a, dy / b], -1)
    nout /= np.linalg.norm(nout, axis=-1, keepdims=True) + 1e-9
    ph2 = q * np.pi * 0.85 - 0.15
    N = np.stack([nout[..., 0] * np.sin(ph2), nout[..., 1] * np.sin(ph2), np.cos(ph2)], -1)
    diff = np.clip(N @ L, 0, 1)
    tex = 0.92 + 0.12 * fbm(h, w, 40, 40, 3, 901)
    hc = (0.25 + 0.85 * diff) * tex
    hcol = hexc('#e8e7e1') * hc[..., None]
    # segment joints and window rows
    seg = np.abs(((th / (2 * np.pi)) * 48) % 1 - 0.5)
    hcol *= (1 - 0.45 * ss(0.47, 0.495, seg))[..., None]
    for qc in (0.35, 0.62):
        rowm = ss(0.035, 0.02, np.abs(q - qc))
        wins = ss(0.30, 0.26, np.abs(((th / (2 * np.pi)) * 420) % 1 - 0.5))
        lit = (fbm(h, w, 200, 200, 1, 902 + int(qc * 10)) > 0.35).astype(f32)
        wcol = lerp(hexc('#202631'), hexc('#fff1c8'), lit)
        hcol = lerp(hcol, wcol, rowm * wins)
    C.over(hcol, hullm)
    # warm window glow bloom
    C.save('10_raumstation_rad.png', fill=hexc('#cfcec8'))


# ----------------------------------------------------------------------------- interior (6K)
def interior():
    w, h = 5760, 3240
    C = Cv(w, h)
    X, Y = C.grid()
    fx0, fy0, fx1, fy1 = 0.075 * w, 0.065 * h, 0.925 * w, 0.875 * h
    ox0, oy0, ox1, oy1 = 0.20 * w, 0.15 * h, 0.80 * w, 0.78 * h
    full = np.ones((h, w), f32)
    # front wall (everything), then ceiling / floor / side walls
    wall = lerp(hexc('#f1f0ea'), hexc('#d9d8d1'), np.clip((Y - fy0) / (fy1 - fy0), 0, 1))
    C.over(wall, full)
    ceil = polymask(h, w, [[(0, 0), (w, 0), (fx1, fy0), (fx0, fy0)]])
    cc = color(h, w, '#fbfbf7')
    # luminous ceiling grid (one-point perspective)
    grid = np.zeros((h, w), f32)
    for k in range(0, 17):
        t = k / 16
        cv2.line(grid, (int(t * w * 4), 0), (int((fx0 + t * (fx1 - fx0)) * 4), int(fy0 * 4)), 1.0, 10, cv2.LINE_AA, 2)
    for t in (0.35, 0.62, 0.82):
        yy = fy0 * t
        xl, xr = fx0 * t, w - (w - fx1) * t
        cv2.line(grid, (int(xl * 4), int(yy * 4)), (int(xr * 4), int(yy * 4)), 1.0, 10, cv2.LINE_AA, 2)
    cc = lerp(cc, hexc('#c9c9c3'), grid)
    C.over(cc, ceil)
    floor = polymask(h, w, [[(0, h), (w, h), (fx1, fy1), (fx0, fy1)]])
    fcol = lerp(hexc('#3a3a40'), hexc('#1c1c21'), np.clip((Y - fy1) / (h - fy1), 0, 1))
    refl = np.exp(-((X - 0.5 * w) / (0.28 * w)) ** 2) * np.exp(-(np.clip(Y - fy1, 0, None) / (0.06 * h))) * 0.35
    fcol = fcol + refl[..., None] * hexc('#9aa4c0')
    flines = np.zeros((h, w), f32)
    for k in range(0, 13):
        t = k / 12
        cv2.line(flines, (int(t * w * 4), int(h * 4)), (int((fx0 + t * (fx1 - fx0)) * 4), int(fy1 * 4)), 1.0, 6, cv2.LINE_AA, 2)
    fcol = lerp(fcol, hexc('#55555c'), flines * 0.5)
    C.over(fcol, floor)
    for side in (0, 1):
        if side == 0:
            poly = [(0, 0), (fx0, fy0), (fx0, fy1), (0, h)]
        else:
            poly = [(w, 0), (fx1, fy0), (fx1, fy1), (w, h)]
        m = polymask(h, w, [poly])
        sc = lerp(hexc('#c9c8c1'), hexc('#e3e2dc'), np.clip(np.abs(X - (0 if side == 0 else w)) / fx0, 0, 1))
        ln = np.zeros((h, w), f32)
        for t in np.linspace(0.12, 0.92, 7):
            if side == 0:
                p, q = (0, t * h), (fx0, fy0 + t * (fy1 - fy0))
            else:
                p, q = (w, t * h), (fx1, fy0 + t * (fy1 - fy0))
            cv2.line(ln, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), 1.0, 6, cv2.LINE_AA, 2)
        C.over(lerp(sc, hexc('#a9a8a2'), ln * 0.6), m)
    # corner occlusion along the front wall edges
    edge = np.zeros((h, w), f32)
    cv2.rectangle(edge, (int(fx0), int(fy0)), (int(fx1), int(fy1)), 1.0, 6)
    C.over(color(h, w, '#8d8c86'), cv2.GaussianBlur(edge, (0, 0), 18) * 0.5)
    # window frame (bevel) and opening
    bw = 0.028 * h
    outer = polymask(h, w, [rrect(ox0 - bw, oy0 - bw, ox1 + bw, oy1 + bw, 0.07 * h)])
    sh = cv2.GaussianBlur(outer, (0, 0), 30)
    C.over(color(h, w, '#6e6d68'), np.clip(sh - outer, 0, 1) * 0.45)
    bev = lerp(hexc('#fdfdfb'), hexc('#bdbcb6'), np.clip((Y - (oy0 - bw)) / (oy1 - oy0 + 2 * bw), 0, 1))
    C.over(bev, outer)
    gasket = polymask(h, w, [rrect(ox0 - 10, oy0 - 10, ox1 + 10, oy1 + 10, 0.045 * h)])
    C.over(color(h, w, '#17171b'), gasket)
    hole = polymask(h, w, [rrect(ox0, oy0, ox1, oy1, 0.04 * h)])
    C.A *= (1 - hole)
    C.P *= (1 - hole)[..., None]
    # --- HAL panel (left) and display panel (right) on the front wall
    pw, ph = 0.064 * w, 0.36 * h
    for side in (0, 1):
        pcx = (fx0 + ox0 - bw) / 2 if side == 0 else (fx1 + ox1 + bw) / 2
        py0 = 0.27 * h
        frame = polymask(h, w, [rrect(pcx - pw / 2 - 14, py0 - 14, pcx + pw / 2 + 14, py0 + ph + 14, 30)])
        C.over(lerp(hexc('#d8d9de'), hexc('#7d7f86'), np.clip((Y - py0) / ph, 0, 1)), frame)
        panel = polymask(h, w, [rrect(pcx - pw / 2, py0, pcx + pw / 2, py0 + ph, 22)])
        C.over(color(h, w, '#0c0c0f'), panel)
        if side == 0:
            ex, ey, er = pcx, py0 + ph * 0.34, pw * 0.36
            d = np.sqrt((X - ex) ** 2 + (Y - ey) ** 2) / er
            ring = ss(1.06, 1.0, d) * ss(0.86, 0.9, d)
            C.over(lerp(hexc('#5a5c62'), hexc('#202125'), np.clip((Y - ey + er) / (2 * er), 0, 1)), ring)
            lens = ss(0.9, 0.86, d)
            lcol = grad_stops(np.clip(d / 0.88, 0, 1), [(0, '#fff3b0'), (0.10, '#ffc23a'), (0.22, '#ff3a14'),
                                                        (0.55, '#b00808'), (0.85, '#3d0000'), (1, '#140000')])
            hl = np.exp(-(((X - (ex - er * 0.3)) / (er * 0.22)) ** 2 + ((Y - (ey - er * 0.38)) / (er * 0.12)) ** 2))
            lcol = lcol + hl[..., None] * 0.5
            C.over(lcol, lens)
            bloom = np.exp(-np.clip(d - 0.5, 0, None) * 2.6) * (1 - lens) * panel * 0.35
            C.over(color(h, w, '#ff2a10'), bloom)
            # speaker grille
            gr = np.zeros((h, w), f32)
            for k in range(9):
                yk = py0 + ph * (0.70 + k * 0.026)
                cv2.line(gr, (int((pcx - pw * 0.3) * 4), int(yk * 4)), (int((pcx + pw * 0.3) * 4), int(yk * 4)), 1.0, 14, cv2.LINE_AA, 2)
            C.over(color(h, w, '#3a3b40'), gr * panel)
            plate = polymask(h, w, [rrect(pcx - pw * 0.38, py0 + ph * 0.06, pcx + pw * 0.38, py0 + ph * 0.12, 6)])
            C.over(lerp(hexc('#c8cad0'), hexc('#7b7d84'), np.clip((Y - py0 - ph * 0.06) / (ph * 0.06), 0, 1)), plate)
        else:
            r = np.random.default_rng(11)
            for k in range(3):
                sy0 = py0 + ph * (0.08 + k * 0.30)
                sy1 = sy0 + ph * 0.24
                sx0, sx1 = pcx - pw * 0.38, pcx + pw * 0.38
                scr = polymask(h, w, [rrect(sx0, sy0, sx1, sy1, 8)])
                C.over(lerp(hexc('#0a1830'), hexc('#123a66'), np.clip((Y - sy0) / (sy1 - sy0), 0, 1)), scr)
                gl = np.zeros((h, w), f32)
                xs = np.linspace(sx0 + 20, sx1 - 20, 40)
                ysg = sy0 + (sy1 - sy0) * (0.55 + 0.25 * np.sin(xs / 25 + k) * r.uniform(0.5, 1))
                pts = np.stack([xs, ysg], 1) * 4
                cv2.polylines(gl, [pts.astype(np.int32)], False, 1.0, 12, cv2.LINE_AA, 2)
                for j in range(4):
                    yl = sy0 + (sy1 - sy0) * (0.15 + j * 0.08)
                    cv2.line(gl, (int((sx0 + 25) * 4), int(yl * 4)), (int((sx0 + 25 + r.uniform(60, 220)) * 4), int(yl * 4)), 0.8, 10, cv2.LINE_AA, 2)
                C.over(color(h, w, '#7fe0ff'), np.clip(gl, 0, 1) * scr)
    C.save('11_innenraum_fenster_hal.png', fill=hexc('#e9e8e2'))


# ----------------------------------------------------------------------------- red chairs (4K)
def bez(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


def chairs():
    """two low, wavy 60s lounge chairs in profile, facing the window"""
    w, h = 3840, 2160
    C = Cv(w, h)
    X, Y = C.grid()
    for side in (0, 1):
        bx0, bx1, by0, by1 = 0.02 * w, 0.25 * w, 0.715 * h, 0.985 * h

        def P(u, v):
            x = bx0 + u * (bx1 - bx0)
            return np.array([x if side == 0 else w - x, by0 + v * (by1 - by0)], f32)
        out = np.vstack([
            bez(P(0.12, 0.03), P(0.03, 0.10), P(-0.02, 0.40), P(0.02, 0.62)),     # back, outer
            bez(P(0.02, 0.62), P(0.05, 0.80), P(0.02, 0.95), P(0.12, 1.0)),       # down to base
            bez(P(0.12, 1.0), P(0.40, 1.0), P(0.65, 1.0), P(0.86, 1.0)),          # floor
            bez(P(0.86, 1.0), P(1.02, 0.97), P(1.03, 0.70), P(0.93, 0.56)),       # front roll
            bez(P(0.93, 0.56), P(0.85, 0.48), P(0.62, 0.62), P(0.42, 0.58)),      # seat
            bez(P(0.42, 0.58), P(0.30, 0.55), P(0.30, 0.25), P(0.24, 0.07)),      # backrest inner
            bez(P(0.24, 0.07), P(0.21, 0.0), P(0.16, 0.0), P(0.12, 0.03)),        # top roll
        ])
        m = polymask(h, w, [out])
        dist = cv2.distanceTransform((m > 0.5).astype(np.uint8), cv2.DIST_L2, 5).astype(f32)
        vol = np.clip(dist / 90, 0, 1)
        top = np.clip(1 - (Y - by0) / (by1 - by0), 0, 1)
        base = lerp(hexc('#3e0408'), hexc('#d01722'), (0.30 + 0.70 * vol ** 0.55) * (0.45 + 0.55 * top))
        # highlight on upward-facing rolls
        up = np.clip(cv2.Sobel(cv2.GaussianBlur(m, (0, 0), 6), cv2.CV_32F, 0, 1, ksize=5) * 0.05, 0, 1)
        base = base + (up * m)[..., None] * hexc('#ff9a9a') * 0.6
        # floor shadow
        sh = np.exp(-((Y - by1) / 10) ** 2) * ss(bx1 - bx0, 0, np.abs((X if side == 0 else w - X) - (bx0 + bx1) / 2) * 1.6)
        C.over(color(h, w, '#0a0a0c'), np.clip(sh * 0.7, 0, 1))
        C.over(base, m)
    C.save('12_sessel_vordergrund.png', fill=hexc('#a80f19'))


# ----------------------------------------------------------------------------- HAL eye (2D overlay)
def hal_eye():
    """two layers: 12 = chrome bezel + dark glass lens, 13 = the red light (blend mode: Add)"""
    S = 1600
    c, R = S / 2, 500.0                 # R = lens radius
    Y, X = np.mgrid[0:S, 0:S].astype(f32)
    r = np.sqrt((X - c) ** 2 + (Y - c) ** 2)
    ang = np.arctan2(Y - c, X - c)
    aa = lambda rad: np.clip(rad - r + 0.5, 0, 1)
    # --- base: bezel ring, black rim, dark lens, specular reflection
    C = Cv(S, S)
    bez_t = np.clip((r - R * 0.96) / (R * 0.16), 0, 1)
    metal = 0.30 + 0.35 * np.cos(ang + 2.2) ** 2 + 0.25 * np.sin(bez_t * np.pi)
    metal = metal * (0.92 + 0.08 * fbm(S, S, 3, 90, 3, 11))
    C.over(np.stack([metal * 0.36, metal * 0.37, metal * 0.40], -1), aa(R * 1.14))
    C.over(color(S, S, '#050505'), aa(R * 1.0))
    lens = lerp(hexc('#1c0303'), hexc('#060000'), np.clip(r / R, 0, 1))
    C.over(lens, aa(R * 0.96))
    hl = np.exp(-(((X - (c - 0.38 * R)) / (0.30 * R)) ** 2 + ((Y - (c - 0.46 * R)) / (0.13 * R)) ** 2))
    hl2 = np.exp(-(((X - (c + 0.45 * R)) / (0.07 * R)) ** 2 + ((Y - (c + 0.40 * R)) / (0.05 * R)) ** 2))
    C.over(color(S, S, '#ffffff'), np.clip(hl * 0.30 + hl2 * 0.18, 0, 1) * aa(R * 0.96))
    C.save('13_hal_auge_linse.png', fill=(0.05, 0.05, 0.05))
    # --- light: emissive lens + bloom (premultiplied colour stored as rgb/alpha)
    t = np.clip(r / (R * 0.96), 0, 1)
    core = grad_stops(t, [(0, '#fff6c8'), (0.05, '#ffd860'), (0.12, '#ff9a1a'), (0.22, '#ff2c10'),
                          (0.50, '#d00808'), (0.80, '#7a0000'), (1.0, '#3a0000')])
    inside = aa(R * 0.96)
    bloom = (np.exp(-np.clip(r - R * 0.9, 0, None) / (0.16 * R)) * 0.55
             + np.exp(-np.clip(r - R * 0.9, 0, None) / (0.45 * R)) * 0.18) * ss(c, c * 0.82, r)
    bloom *= 0.30 + 0.70 * ss(R * 1.0, R * 1.18, r)          # only a faint red sheen on the chrome ring
    emis = core * inside[..., None] + hexc('#ff1a0a') * (bloom * (1 - inside))[..., None]
    a = np.clip(emis.max(-1), 0, 1)
    save_rgba('14_hal_auge_leuchten.png', emis / np.maximum(a, 1e-4)[..., None], a)


if __name__ == '__main__':
    which = sys.argv[1:] or ['eye', 'planets', 'stars', 'milky', 'mono', 'ship', 'station', 'interior', 'chairs']
    for k, fn in [('eye', hal_eye), ('planets', make_planets), ('stars', stars), ('milky', milkyway), ('mono', monolith),
                  ('ship', ship), ('station', station), ('interior', interior), ('chairs', chairs)]:
        if k in which:
            fn()
