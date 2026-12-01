"""Realistic pass: Jupiter with real band structure, the four Galilean moons with craters,
consistent sun light from the upper left, and a surface/occlusion pass for ship and station."""
import sys, os
import numpy as np, cv2
from PIL import Image
from common import fbm, fbm1d, ss, hexc, grad_stops, lerp
from layers import save_rgba, f32, OUT

SUN_L = np.array([-0.55, -0.42, 0.72], f32)
SUN_L /= np.linalg.norm(SUN_L)


# ----------------------------------------------------------------------------- spheres
def render_sphere(size, R, tex, mode, tilt=0.0, atmo=None):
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
    alb = cv2.remap(tex, mu, mv, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    d = x * SUN_L[0] + y * SUN_L[1] + nz * SUN_L[2]
    if mode == 'gas':
        lit = np.clip(d, 0, 1)
        shade = ss(-0.03, 0.10, d) * (lit ** 0.85) * (0.50 + 0.50 * nz ** 0.55)
        tint = lerp(np.array([1.0, 0.80, 0.66], f32), np.array([1, 1, 1], f32), ss(0.0, 0.30, d))
        haze = ((1 - nz) ** 3 * 0.35 * ss(0.0, 0.3, d))[..., None]
        rgb = alb * tint * shade[..., None]
        rgb = rgb * (1 - haze) + hexc('#c8d0dc') * haze * shade[..., None] * 1.6
    else:   # airless rock/ice: Lommel-Seeliger, hard terminator
        ls = np.clip(2 * d / (d + nz + 1e-4), 0, 1.6) * 0.62
        shade = ls * ss(-0.004, 0.02, d)
        rgb = alb * shade[..., None]
    a = np.clip((1 - r) * R + 0.5, 0, 1)
    if atmo is not None:
        side = np.clip((x * SUN_L[0] + y * SUN_L[1]) / np.maximum(r, 1e-4) * 0.9 + 0.35, 0, 1)
        g = np.exp(-np.clip(r - 1, 0, None) / 0.010) * ss(0.985, 1.0, r) * side * 0.55
        rgb = rgb * a[..., None] + hexc(atmo) * (g * (1 - a))[..., None]
        a = np.clip(a + g * (1 - a), 0, 1)
        rgb = rgb / np.maximum(a, 1e-4)[..., None]
    return np.clip(rgb, 0, 1), a


# ----------------------------------------------------------------------------- Jupiter
BANDS = [(-90, '#7f7d79'), (-60, '#8b877f'), (-50, '#a28b74'), (-45, '#cdc2ad'), (-39, '#a07b5e'),
         (-33, '#ddd2bc'), (-27, '#8e6448'), (-22, '#e3d7c0'), (-18, '#e0d2b8'), (-15, '#9a6243'),
         (-10, '#a5704d'), (-7, '#e6dcc8'), (0, '#efe2c4'), (5, '#e8d8b8'), (8, '#ae7754'),
         (13, '#9d6a49'), (18, '#e6dac5'), (26, '#e0d3bc'), (29, '#98705a'), (33, '#d8ccb5'),
         (40, '#a68d77'), (46, '#cbc0ab'), (56, '#958e83'), (90, '#7f7d79')]


def jupiter_map(Hm=3072, Wm=6144):
    rows = np.arange(Hm)
    latd = (rows / (Hm - 1) - 0.5) * 180
    cols = np.array([hexc(c) for _, c in BANDS])
    lats = np.array([l for l, _ in BANDS], f32)
    base = np.stack([np.interp(latd, lats, cols[:, i]) for i in range(3)], -1).astype(f32)
    base *= (0.93 + 0.14 * fbm1d(Hm, 9, 5, 900))[:, None]               # thin sub-bands
    bright = base.mean(-1)
    shear = np.abs(np.gradient(cv2.GaussianBlur(bright[:, None], (1, 0), 6)[:, 0]))
    shear = np.clip(shear / np.percentile(shear, 97), 0, 1)
    X = np.arange(Wm, dtype=f32)[None, :]
    q1 = fbm(Hm, Wm, 46, 190, 6, 901) - 0.5
    q2 = fbm(Hm, Wm, 14, 55, 5, 902) - 0.5
    amp = (0.35 + 1.4 * shear)[:, None]
    dy = (q1 * 34 + q2 * 12) * amp
    dy += 4 * shear[:, None] * np.sin(X / Wm * 2 * np.pi * 46 + q1 * 14 + q2 * 10)   # Kelvin–Helmholtz waves
    Yw = np.clip(rows[:, None] + dy, 0, Hm - 1).astype(np.int32)
    m = base[Yw]
    m *= (1 + 0.10 * (fbm(Hm, Wm, 3, 46, 4, 903) - 0.5) + 0.08 * (q2 * amp))[..., None]
    Yg, Xg = np.mgrid[0:Hm, 0:Wm].astype(f32)
    lat2 = (Yg / (Hm - 1) - 0.5) * 180
    # dark blue-grey festoons on the northern edge of the equatorial zone
    sh = fbm(Hm, Wm, 30, 30, 5, 904)
    fest_noise = cv2.warpAffine(fbm(Hm, Wm, 8, 140, 5, 905), np.float32([[1, 2.2, 0], [0, 1, 0]]), (Wm, Hm),
                                borderMode=cv2.BORDER_REFLECT)
    fest = ss(0.62, 0.78, fest_noise) * ss(-8.0, -6.8, lat2) * ss(-2, -5.5, lat2)
    m = lerp(m, hexc('#6d7582'), cv2.GaussianBlur(fest, (0, 0), 1.5) * 0.45)
    # brown barges (NEB) and white ovals (string of pearls, S. temperate)
    rr = np.random.default_rng(31)
    for _ in range(6):
        cx, cy = rr.uniform(0.25, 0.75) * Wm, (rr.uniform(-15, -12) / 180 + 0.5) * Hm
        e = np.sqrt(((Xg - cx) / 70) ** 2 + ((Yg - cy) / 16) ** 2)
        m = lerp(m, hexc('#6e4632'), ss(1.0, 0.3, e + (sh - 0.5) * 0.5) * 0.45)
    for k in range(9):
        cx, cy = (0.18 + k * 0.075 + rr.normal(0, 0.01)) * Wm, (41 / 180 + 0.5) * Hm
        e = np.sqrt(((Xg - cx) / 46) ** 2 + ((Yg - cy) / 22) ** 2)
        m = lerp(m, hexc('#f1ece2'), ss(1.0, 0.45, e + (sh - 0.5) * 0.4) * 0.65)
        m = lerp(m, hexc('#8b6a55'), ss(1.6, 1.15, e) * ss(0.95, 1.15, e) * 0.35)
    # Great Red Spot with spiral structure and turbulent wake
    c0, r0 = 0.44 * Wm, (22.5 / 180 + 0.5) * Hm
    ex, ey = (Xg - c0) / 300, (Yg - r0) / 92
    e = np.sqrt(ex * ex + ey * ey)
    ang = np.arctan2(ey, ex)
    spiral = 0.5 + 0.5 * np.sin(ang * 1 - e * 9 + sh * 3)
    inner = lerp(hexc('#b5573a'), hexc('#d2845e'), (spiral * 0.6 + e * 0.4)[..., None] * np.ones(3, f32))
    spot = ss(1.0, 0.82, e + (sh - 0.5) * 0.12)
    collar = ss(1.45, 1.05, e) * (1 - spot)
    m = lerp(m, hexc('#efdfc6'), collar * 0.85)
    m = lerp(m, inner, spot)
    wake = ss(0, -1500, Xg - c0) * ss(-400, 0, Xg - c0 + 1500) * np.exp(-((Yg - r0) / 120) ** 2)
    m = lerp(m, m * (0.93 + 0.14 * (q2[..., None] + 0.5)), wake[..., None] * 0.6)
    sat = m.mean(-1, keepdims=True)
    m = sat + (m - sat) * 0.92                                                     # slightly desaturated
    return np.clip(m, 0, 1).astype(f32)


# ----------------------------------------------------------------------------- moons
def craters(Hm, Wm, n, rmin, rmax, seed, bright=0.08):
    rr = np.random.default_rng(seed)
    F = np.zeros((Hm, Wm), f32)
    B = np.zeros((Hm, Wm), f32)
    for _ in range(n):
        u, v = rr.random() * Wm, (0.06 + 0.88 * rr.random()) * Hm
        lat = (v / Hm - 0.5) * np.pi
        r = rmin * (rmax / rmin) ** (rr.random() ** 2.6)
        rx = r / max(np.cos(lat), 0.25)
        cv2.ellipse(F, (int(u * 4), int(v * 4)), (int(rx * 4), int(r * 4)), 0, 0, 360, -0.16, -1, cv2.LINE_AA, 2)
        cv2.ellipse(B, (int(u * 4), int(v * 4)), (int(rx * 4.6), int(r * 4.6)), 0, 0, 360, 0.12,
                    max(1, int(r * 0.25)), cv2.LINE_AA, 2)
        if rr.random() < bright:
            cv2.ellipse(B, (int(u * 4), int(v * 4)), (int(rx * 12), int(r * 12)), 0, 0, 360, 0.18, -1, cv2.LINE_AA, 2)
    return cv2.GaussianBlur(F + B, (0, 0), 0.8)


def moon_map(kind, Hm=1536, Wm=3072):
    s = {'io': 1, 'europa': 2, 'ganymede': 3, 'callisto': 4}[kind]
    n1 = fbm(Hm, Wm, 160, 160, 7, 960 + s)
    n2 = fbm(Hm, Wm, 40, 40, 6, 970 + s)
    n3 = fbm(Hm, Wm, 10, 10, 4, 980 + s)
    latd = (np.arange(Hm) / (Hm - 1) - 0.5)[:, None] * 180
    pole = ss(50, 80, np.abs(latd))
    if kind == 'io':
        m = grad_stops(n1 * 0.7 + n2 * 0.3, [(0, '#b88a44'), (0.35, '#d9c06a'), (0.55, '#e8dc98'), (0.75, '#f3eed2'), (1, '#f8f5e4')])
        m = lerp(m, hexc('#c98a46'), ss(0.58, 0.66, n2) * 0.55)
        rr = np.random.default_rng(5)
        Yg, Xg = np.mgrid[0:Hm, 0:Wm].astype(f32)
        for _ in range(26):
            cx, cy, rad = rr.random() * Wm, (0.15 + 0.7 * rr.random()) * Hm, rr.uniform(6, 26)
            e = np.sqrt(((Xg - cx) / (rad * 1.3)) ** 2 + ((Yg - cy) / rad) ** 2) + (n3 - 0.5) * 0.6
            m = lerp(m, hexc('#a5502c'), ss(5.0, 3.0, e) * ss(1.5, 2.5, e) * 0.5)       # red plume rings
            m = lerp(m, hexc('#24170f'), ss(1.0, 0.6, e))                              # dark caldera
        m = lerp(m, hexc('#8e7a5c'), pole * 0.6)
    elif kind == 'europa':
        m = grad_stops(n1 * 0.6 + n2 * 0.4, [(0, '#9c7a5e'), (0.40, '#c4ad93'), (0.55, '#e0d6c6'), (0.75, '#efe9df'), (1, '#f6f3ee')])
        for sd, cell in [(991, 300), (992, 120), (993, 55), (994, 28)]:
            ridge = 1 - np.abs(fbm(Hm, Wm, cell, cell, 4, sd) * 2 - 1)
            m = lerp(m, hexc('#87583b'), ss(0.962, 0.988, ridge) * 0.7)
        m = m * (1 + craters(Hm, Wm, 25, 3, 14, 995)[..., None] * 0.6)
    elif kind == 'ganymede':
        m = grad_stops(n1 * 0.6 + n2 * 0.4, [(0, '#4d443a'), (0.35, '#5c5247'), (0.55, '#82786a'), (0.75, '#a09687'), (1, '#b9b0a1')])
        grooves = 0.5 + 0.5 * np.sin(cv2.warpAffine(n2, np.float32([[1, 0.5, 0], [0, 1, 0]]), (Wm, Hm)) * 90)
        m = m * (1 + ((grooves - 0.5) * 0.06 * ss(0.5, 0.6, n1))[..., None])
        m = m * (1 + craters(Hm, Wm, 420, 2, 26, 996, bright=0.12)[..., None])
        m = lerp(m, hexc('#cbc7bf'), pole * 0.55)
    else:  # callisto
        m = grad_stops(n1 * 0.5 + n2 * 0.5, [(0, '#3b342d'), (0.5, '#4f463c'), (1, '#6a6052')])
        m = m * (1 + craters(Hm, Wm, 1400, 1.5, 22, 997, bright=0.16)[..., None] * 1.4)
        Yg, Xg = np.mgrid[0:Hm, 0:Wm].astype(f32)
        e = np.sqrt(((Xg - 0.62 * Wm) / 300) ** 2 + ((Yg - 0.45 * Hm) / 220) ** 2)      # Valhalla basin
        m = lerp(m, hexc('#9e9384'), ss(1.0, 0.0, e) * 0.5)
        m = lerp(m, hexc('#7d7366'), (0.5 + 0.5 * np.cos(e * 18)) * ss(3.0, 1.0, e) * 0.18)
    m = m * (0.96 + 0.08 * n3)[..., None]
    return np.clip(m, 0, 1).astype(f32)


def make_bodies():
    rgb, a = render_sphere(4000, 1790, jupiter_map(), 'gas', tilt=np.radians(3), atmo='#cfd8e8')
    save_rgba('05_jupiter.png', rgb, a)
    for kind, fn, size in [('ganymede', '03_mond_ganymed.png', 700), ('europa', '04_mond_europa.png', 700),
                           ('callisto', '07_mond_kallisto.png', 900), ('io', '08_mond_io.png', 900)]:
        rgb, a = render_sphere(size, size * 0.47, moon_map(kind), 'rock')
        save_rgba(fn, rgb, a)


# ----------------------------------------------------------------------------- stars
def stars():
    w, h = 3840, 2160
    r = np.random.default_rng(1)
    img = np.zeros((h, w, 3), f32) + hexc('#010103')
    temps = [hexc('#9db4ff'), hexc('#cad7ff'), hexc('#ffffff'), hexc('#fff4e8'), hexc('#ffd9b2'), hexc('#ffc58f')]
    n = 7000
    mag = r.random(n) ** 6                       # few bright, many faint
    for i in range(n):
        x, y = r.random() * w, r.random() * h
        b = 0.12 + 1.1 * mag[i]
        c = temps[min(5, int(r.random() ** 1.5 * 6))] * b
        rad = 3 + int(5 * mag[i])
        cv2.circle(img, (int(x * 4), int(y * 4)), rad, tuple(float(v) for v in c), -1, cv2.LINE_AA, 2)
    glow = np.where(img.max(-1, keepdims=True) > 0.9, img, 0)
    img = cv2.GaussianBlur(img, (0, 0), 0.55) + cv2.GaussianBlur(glow, (0, 0), 4) * 0.5
    save_rgba('01_sterne_statisch.png', img, np.ones((h, w), f32))


# ----------------------------------------------------------------------------- surface pass for hard surfaces
def surface_pass(fn, seed, panel=60, sun_edge=(-6, -5)):
    p = os.path.join(OUT, fn)
    im = np.asarray(Image.open(p).convert('RGBA')).astype(f32) / 255
    rgb, a = im[..., :3], im[..., 3]
    h, w = a.shape
    rr = np.random.default_rng(seed)
    gh, gw = h // panel + 2, w // (panel * 2) + 2
    grid = rr.random((gh, gw)).astype(f32)
    pan = cv2.resize(grid, (gw * panel * 2, gh * panel), interpolation=cv2.INTER_NEAREST)[:h, :w]
    pan = cv2.GaussianBlur(pan, (0, 0), 2.0)
    seams = np.zeros((h, w), f32)
    seams[::panel, :] = 1
    seams[:, ::panel * 2] = 1
    seams = cv2.GaussianBlur(seams, (0, 0), 0.7)
    lum = rgb.mean(-1)
    hull = ss(0.35, 0.6, lum) * a                         # only on bright hull surfaces
    rgb = rgb * (1 + ((pan - 0.5) * 0.035 - seams * 0.05) * hull)[..., None]
    # ambient occlusion (concave joints & towards object edges)
    ab = cv2.GaussianBlur(a, (0, 0), 28)
    ao = np.clip(0.55 + 0.45 * ab / np.maximum(a, 1e-3), 0, 1)
    rgb = rgb * (0.80 + 0.20 * ao)[..., None]
    # sun-facing edge highlight (upper left) and warm Jupiter bounce light (lower right)
    def sh(m, dx, dy):
        return np.roll(np.roll(m, dy, 0), dx, 1)
    edge_sun = cv2.GaussianBlur(a * (1 - sh(a, -sun_edge[0], -sun_edge[1])), (0, 0), 1.5)
    edge_b = cv2.GaussianBlur(a * (1 - sh(a, sun_edge[0], sun_edge[1])), (0, 0), 2.5)
    rgb = rgb + edge_sun[..., None] * hexc('#fff8ec') * 0.35 + edge_b[..., None] * hexc('#e0a46e') * 0.22
    # a few running lights
    if 'raumschiff' in fn:
        for (x, y, c) in [(0.405, 0.672, '#ff3030'), (0.405, 0.731, '#30ff60'), (0.06, 0.737, '#ffffff')]:
            g = np.zeros((h, w), f32)
            cv2.circle(g, (int(x * w), int(y * h)), 6, 1.0, -1, cv2.LINE_AA)
            g = np.clip(g + cv2.GaussianBlur(g, (0, 0), 14) * 2.5, 0, 1)
            rgb = rgb * (1 - g[..., None]) + hexc(c) * g[..., None]
            a = np.maximum(a, g)
    save_rgba(fn, np.clip(rgb, 0, 1), a)


def interior_light(fn='11_innenraum_fenster_hal.png'):
    """soft light falloff: bright ceiling, darker corners and floor edges, faint bloom around the window"""
    p = os.path.join(OUT, fn)
    im = np.asarray(Image.open(p).convert('RGBA')).astype(f32) / 255
    rgb, a = im[..., :3], im[..., 3]
    h, w = a.shape
    Y, X = np.mgrid[0:h, 0:w].astype(f32)
    u, v = X / w - 0.5, Y / h - 0.5
    vig = 1 - 0.22 * (np.clip(np.sqrt((u * 1.1) ** 2 + (v * 1.4) ** 2) - 0.25, 0, 1) / 0.5) ** 1.6
    top = 1 + 0.05 * ss(0.3, -0.5, v)
    rgb = rgb * (vig * top)[..., None]
    lum = cv2.GaussianBlur((rgb.mean(-1) > 0.93).astype(f32) * a, (0, 0), 40)
    rgb = rgb + lum[..., None] * 0.05
    save_rgba(fn, np.clip(rgb, 0, 1), a)


if __name__ == '__main__':
    w = sys.argv[1:] or ['bodies', 'stars', 'surface']
    if 'bodies' in w:
        make_bodies()
    if 'jup' in w:
        save_rgba('05_jupiter.png', *render_sphere(4000, 1790, jupiter_map(), 'gas', tilt=np.radians(3), atmo='#cfd8e8'))
    if 'stars' in w:
        stars()
    if 'surface' in w:
        surface_pass('09_raumschiff.png', 3, panel=56)
        surface_pass('10_raumstation_rad.png', 4, panel=48, sun_edge=(-5, -6))
        interior_light()
