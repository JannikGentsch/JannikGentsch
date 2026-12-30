#!/usr/bin/env python3
"""Particle film renderer: simulation -> light -> HUD -> sound -> mp4.

    pip install numpy scipy numba pillow      (ffmpeg on PATH)
    python render.py out.mp4 [--seed 7]
    python render.py --stills dir 60 120 200  (PNG frames only)
"""
import argparse, inspect, os, re, subprocess, tempfile
import numpy as np
import numba as nb
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, zoom
import scenes

W, H, FH, FPS = 1080, 1920, 1180, 30
ND, NF, NH = 170_000, 1_100_000, 260      # dust, thread points, thread heads
AMBER = (255, 176, 84)
ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default="moth.mp4")
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--stills", nargs="+")
args = ap.parse_args()
rng = np.random.default_rng(args.seed)


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True, inline="always")
def flow(x, y, t):
    """Divergence-free drift: curl of a few travelling sine waves."""
    u = (np.sin(y * .0071 + t * .9) + .7 * np.sin(y * .0153 - x * .006 - t * 1.3)
         + .45 * np.sin(y * .031 + x * .019 + t * 2.1))
    v = (np.sin(x * .0083 - t * .8) + .7 * .39 * np.sin(y * .0153 - x * .006 - t * 1.3)
         - .45 * .61 * np.sin(y * .031 + x * .019 + t * 2.1)
         + .5 * np.sin(x * .017 + t * 1.6))
    return u, v


@nb.njit(fastmath=True, parallel=True)
def step_dust(x, v, tgt, free, t, curl, drag, form, grav, wake, cx, cy, cvx, cvy):
    for i in nb.prange(len(x)):
        fx, fy = flow(x[i, 0], x[i, 1], t)
        ax, ay = curl * fx, curl * fy + grav * .3
        if form > 0 and free[i] <= 0:
            ax += form * (tgt[i, 0] - x[i, 0]); ay += form * (tgt[i, 1] - x[i, 1])
        if wake > 0:
            dx, dy = x[i, 0] - cx, x[i, 1] - cy
            g = wake * np.exp(-(dx * dx + dy * dy) / 9000.) * .18
            ax += g * cvx - g * dx * .05; ay += g * cvy - g * dy * .05
        v[i, 0] = (v[i, 0] + ax) * drag; v[i, 1] = (v[i, 1] + ay) * drag
        x[i, 0] += v[i, 0]; x[i, 1] += v[i, 1]
        if free[i] > 0: free[i] -= 1


@nb.njit(fastmath=True, parallel=True)
def step_threads(x, v, age, life, t, curl):
    for i in nb.prange(len(x)):
        if age[i] < life[i]:
            fx, fy = flow(x[i, 0], x[i, 1], t)
            x[i, 0] += v[i, 0] + curl * 1.6 * fx
            x[i, 1] += v[i, 1] + curl * 1.6 * fy
            v[i, 0] *= .975; v[i, 1] *= .975
            age[i] += 1


@nb.njit(fastmath=True, inline="always")
def put(b, x, y, w):
    ix, iy = int(np.floor(x)), int(np.floor(y))
    if 0 <= ix < W - 1 and 0 <= iy < FH - 1:
        a, c = x - ix, y - iy
        b[iy, ix] += w * (1 - a) * (1 - c); b[iy, ix + 1] += w * a * (1 - c)
        b[iy + 1, ix] += w * (1 - a) * c; b[iy + 1, ix + 1] += w * a * c


@nb.njit(fastmath=True, parallel=True)
def splat(bufs, dx, dv, dw, tx, tage, tlife, tw):
    T = len(bufs); bufs[:] = 0
    for k in nb.prange(T):
        b = bufs[k]
        for i in range(k * len(dx) // T, (k + 1) * len(dx) // T):
            for s in range(4):              # motion blur: four samples per step
                put(b, dx[i, 0] - dv[i, 0] * s * .25, dx[i, 1] - dv[i, 1] * s * .25, dw[i] * .25)
        for i in range(k * len(tx) // T, (k + 1) * len(tx) // T):
            if tage[i] < tlife[i]:
                q = tage[i] / tlife[i]
                put(b, tx[i, 0], tx[i, 1], tw[i] * ((1 - q) ** 1.5 + 3.5 * np.exp(-tage[i] * .4)))


# ------------------------------------------------------------ the moth
def moth_cloud(n):
    """Draw one wing pair as a density map, sample points from it, mirror them."""
    S = 4; im = Image.new("L", (360 * S, 520 * S)); d = ImageDraw.Draw(im)
    def curve(pts):
        P = np.array(pts, float); out = []; m = len(P)
        for i in range(m):
            a, b, c, e = P[i - 1], P[i], P[(i + 1) % m], P[(i + 2) % m]
            for u in np.linspace(0, 1, 16, endpoint=False):
                out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - e) * u * u + (3 * b - a - 3 * c + e) * u ** 3))
        return np.array(out)
    def wing(pts, root, eye, nv):
        nonlocal im, d
        c = curve(pts); L = Image.new("L", im.size); q = ImageDraw.Draw(L)
        poly = lambda k: [tuple(z * S) for z in (np.array(root) + (c - root) * k)]
        q.polygon(poly(1), fill=60)
        for k, f, w in ((1, 255, 9), (.93, 120, 4), (.80, 210, 7), (.76, 95, 3), (.42, 150, 5)):
            q.line(poly(k) + poly(k)[:1], fill=f, width=w)
        for i in np.linspace(0, len(c) - 1, nv).astype(int):
            q.line([tuple(np.array(root) * S), tuple(c[i] * S)], fill=165, width=4)
        ex, ey, r = eye
        for rr, f in ((r, 255), (r * .76, 25), (r * .5, 235), (r * .24, 10)):
            q.ellipse([(ex - rr) * S, (ey - rr) * S, (ex + rr) * S, (ey + rr) * S], fill=f)
        im = Image.fromarray(np.maximum(np.asarray(im), np.asarray(L))); d = ImageDraw.Draw(im)
    wing([(8, 215), (60, 262), (150, 290), (215, 345), (200, 420), (140, 470), (85, 440), (40, 350)], (8, 225), (128, 372, 25), 15)
    wing([(6, 190), (60, 120), (170, 62), (300, 30), (345, 52), (318, 130), (280, 205), (205, 255), (100, 250), (30, 232)], (6, 205), (196, 150, 27), 19)
    d.ellipse([-15 * S, 165 * S, 15 * S, 240 * S], fill=255)
    d.ellipse([-11 * S, 225 * S, 11 * S, 350 * S], fill=235)
    d.ellipse([-11 * S, 145 * S, 11 * S, 172 * S], fill=255)
    a = np.array([(4 + 62 * u ** .8, 150 - 92 * u + 26 * u * u) for u in np.linspace(0, 1, 40)])
    d.line([tuple(z * S) for z in a], fill=255, width=7)
    for i in range(6, 38):                  # feathered antennae
        l = 11 * np.sin(np.pi * i / 40)
        d.line([tuple(a[i] * S), (a[i][0] * S + l * S, a[i][1] * S + 3 * S)], fill=200, width=3)
        d.line([tuple(a[i] * S), (a[i][0] * S - l * .6 * S, a[i][1] * S - l * S)], fill=200, width=3)
    D = np.asarray(im, float) ** 1.35
    k = rng.choice(D.size, n, p=(D / D.sum()).ravel())
    y, x = np.divmod(k, D.shape[1])
    pts = np.stack([(x + rng.random(n)) / S, (y + rng.random(n)) / S - 230], 1) * 1.28
    pts[:, 0] *= rng.choice([-1, 1], n)
    return pts.astype(np.float32)


# ------------------------------------------------------------ world
class World:
    """`p` in scenes.py: physical constants plus a few verbs."""
    BASE = dict(curl=.2, drag=.95, dust=.7, emit=0, wake=0., pull=0., spin=0., twist=.2, width=8.,
                hcurl=0., hdrag=1., gravity=0., form=0., flap=0., moth_y=700., shed=0)

    def __init__(s):
        s.x = np.stack([rng.normal(560, 260, ND), rng.normal(590, 230, ND)], 1).astype(np.float32)
        s.v = np.zeros((ND, 2), np.float32); s.free = np.zeros(ND, np.int32)
        s.dw = (rng.gamma(1.2, .8, ND)).astype(np.float32); s.cloud = moth_cloud(ND)
        s.tx = np.zeros((NF, 2), np.float32); s.tv = np.zeros((NF, 2), np.float32)
        s.age = np.ones(NF, np.float32); s.life = np.zeros(NF, np.float32); s.tw = np.zeros(NF, np.float32)
        s.ptr = 0
        s.hx = np.zeros((NH, 2)); s.hv = np.zeros((NH, 2)); s.hage = np.full(NH, 9999.); s.hlife = np.zeros(NH)
        s.hph = rng.random(NH) * 6.28; s.hsp = np.zeros(NH); s.hrad = rng.uniform(.35, 1.25, NH); s.hid = np.zeros(NH, int)
        s.hw = rng.choice([.08, .3, .5, .75, 1.0], NH, p=[.25, .25, .22, .18, .10]); s.htw = rng.uniform(.35, .8, NH)
        s.c = np.array([560., 590.]); s.cv = np.zeros(2); s.n = 0; s.log = []; s.events = []
        s.m = np.zeros((1, 2)); s.mr = 200.; s.frame = 0

    # verbs -------------------------------------------------------
    def light(s, x, y):
        q = np.array([x, y], float); k = .35 if s.lt < .4 else 1.0   # glide in between scenes
        q = s.c + (q - s.c) * k; s.cv = q - s.c; s.c = q
    def once(s, at): return s.lt_prev < at <= s.lt or (at == 0 and s.first)
    def every(s, dt): return int(s.lt / dt) != int(s.lt_prev / dt)
    def launch(s, n, speed, spread):
        idx = np.argsort(-(s.hage - s.hlife))[:n]
        for j, i in enumerate(idx):
            a = (j % 2) * np.pi + rng.uniform(-spread, spread) * (.5 if spread > 3 else .45)
            sp = speed * rng.uniform(.55, 1.15)
            if n > 40: a = 2 * np.pi * j / n + rng.normal(0, .04)
            s.hx[i] = s.c; s.hv[i] = np.array([np.cos(a), np.sin(a)]) * sp
            s.hsp[i] = sp; s.hage[i] = 0; s.hlife[i] = rng.uniform(50, 95); s.n = s.n % 999 + 1; s.hid[i] = s.n
            if j < 12: s.note("spark", s.n, s.hx[i])
        s.events.append((s.frame, "launch", n))
    def ring(s, count, speed):
        m = 5200
        for k in range(count):
            a = rng.random(m) * 2 * np.pi; wob = 1 + .07 * np.sin(a * 3 + k) + .04 * np.sin(a * 5 - k * 2)
            u = np.stack([np.cos(a), np.sin(a) * .93], 1)
            s.add(s.c + u * 4, u * (speed * (1 - .085 * k) * wob)[:, None], 40, .55 if k else 1.0)
        s.note("ring", count, s.c); s.events.append((s.frame, "ring", count))
    def burst(s, speed):
        a = rng.random(ND) * 2 * np.pi; r = speed * rng.random(ND) ** .6
        cell = 1 + .32 * np.sin(a * 7 + 3 * np.sin(r * .5)) * np.sin(r * .8)
        s.x[:] = s.c + rng.normal(0, 6, (ND, 2)); s.v[:] = np.stack([np.cos(a), np.sin(a)], 1) * (r * cell)[:, None]
        s.note("burst", 0, s.c); s.events.append((s.frame, "burst", 1))
    def cut(s):
        s.life *= 0; s.hage[:] = 9999; s.v *= .1; s.x[:] = np.stack([rng.normal(560, 170, ND), rng.normal(560, 150, ND)], 1)
        s.note("cut", 0, s.c); s.events.append((s.frame, "cut", 1))
    def masses(s, n, radius, rate):
        a = np.arange(n) * 2 * np.pi / n + s.t * rate
        s.m = np.stack([560 + 230 * np.cos(a), 590 + 250 * np.sin(a * 1.0 + .5)], 1); s.mr = radius

    # machinery ---------------------------------------------------
    def note(s, what, i, q): s.log.append((f"{what}({i:02d})", int(q[0]), int(q[1])))
    def add(s, x, v, life, w):
        k = np.arange(s.ptr, s.ptr + len(x)) % NF; s.ptr = (s.ptr + len(x)) % NF
        s.tx[k] = x; s.tv[k] = v; s.age[k] = 0; s.life[k] = life; s.tw[k] = w

    def step(s, scene, t, lt):
        s.first = lt < 1 / FPS - 1e-6; s.t, s.lt, s.lt_prev = t, lt, lt - 1 / FPS
        if s.first: s.note(scene.__name__, 0, s.c)
        for k, v in s.BASE.items(): setattr(s, k, v)
        scene(s, lt)
        # dust
        if s.emit:
            i = rng.integers(0, ND, int(s.emit)); u = rng.random((len(i), 1))
            s.x[i] = s.c - s.cv * u + rng.normal(0, 3, (len(i), 2)); s.v[i] = s.cv * .25 + rng.normal(0, 1.5, (len(i), 2))
        if s.shed:
            i = rng.integers(0, ND, int(s.shed)); s.free[i] = 50; s.v[i] += rng.normal(0, 2.2, (len(i), 2)) + [0, 3]
        th = s.flap * 1.12; side = np.abs(s.cloud[:, 0])
        tgt = np.stack([560 + s.cloud[:, 0] * np.cos(th), s.moth_y + s.cloud[:, 1] - side * np.sin(th) * .22], 1).astype(np.float32)
        step_dust(s.x, s.v, tgt, s.free, t, s.curl, s.drag, s.form, s.gravity, s.wake, *s.c, *s.cv)
        if s.form == 0:
            o = np.flatnonzero((np.abs(s.x[:, 0] - 540) > 640) | (np.abs(s.x[:, 1] - 590) > 690))
            o = o[rng.random(len(o)) < .12]
            s.x[o] = np.stack([rng.normal(560, 260, len(o)), rng.normal(590, 230, len(o))], 1); s.v[o] = 0
        step_threads(s.tx, s.tv, s.age, s.life, t, s.curl)
        # heads: steer, move, spin out two strands
        on = np.flatnonzero(s.hage < s.hlife); s.on = on
        if len(on):
            x, v = s.hx[on], s.hv[on]; x0 = x.copy(); s.hv0 = s.hv.copy()
            f = np.array([flow.py_func(a, b, t) for a, b in x]); v = v + f * s.hcurl
            if s.pull:
                q = s.m[on % len(s.m)] - x; r = np.linalg.norm(q, axis=1, keepdims=True) + 1; q /= r
                R = s.mr * s.hrad[on][:, None]
                v = v + q * s.pull * np.clip((r - R) / 90, -1, 1.6) + np.stack([-q[:, 1], q[:, 0]], 1) * s.spin * .8
            v[:, 1] += s.gravity
            if s.hdrag < 1: v *= s.hdrag
            else: v *= (.85 + .15 * s.hsp[on] / (np.linalg.norm(v, axis=1) + 1e-6))[:, None]
            x = x + v; s.hx[on], s.hv[on] = x, v; s.hage[on] += 1
            m = 54; u = (np.arange(m) + rng.random(m)) / m
            L = np.linalg.norm(v, axis=1) + 1e-6; nrm = np.stack([-v[:, 1], v[:, 0]], 1) / L[:, None]
            tw = L * s.twist * s.htw[on]; ph = s.hph[on][:, None] + u[None] * tw[:, None]; s.hph[on] += tw
            U = u[None, :, None]; bend = (v - s.hv0[on])[:, None] * (U * U - U) * .5   # round off the corners
            mid = x0[:, None] + (x - x0)[:, None] * U + bend
            opening = np.minimum(s.hage[on] / 10, 1)[:, None]
            for sg in (-1, 1):
                o = sg * np.sin(ph) * s.width * s.hw[on][:, None] * opening
                X = mid + nrm[:, None] * o[..., None] + rng.normal(0, .35, mid.shape)
                V = nrm[:, None] * (o * .07)[..., None] + v[:, None] * .03
                s.add(X.reshape(-1, 2), V.reshape(-1, 2), rng.uniform(40, 85, X.shape[0] * m), .42)
            gone = on[(s.hage[on] >= s.hlife[on]) | (np.abs(s.hx[on, 0] - 540) > 700) | (np.abs(s.hx[on, 1] - 590) > 760)]
            for i in gone[:3]: s.note("fade", s.hid[i], s.hx[i])
            s.hage[gone] = 9999
        s.frame += 1


# ------------------------------------------------------------ light
class Lens:
    def __init__(s):
        s.b = np.zeros((nb.get_num_threads(), FH, W), np.float32); s.trail = np.zeros((FH, W), np.float32)
        yy = np.arange(FH); s.fade = np.clip((FH - yy) / 60, 0, 1)[:, None] ** .7
        s.gy, s.gx = np.mgrid[:FH, :W].astype(np.float32)
    def __call__(s, w, keep):
        splat(s.b, w.x, w.v, w.dw * w.dust * .30, w.tx, w.age, w.life, w.tw)
        s.trail = s.trail * keep + s.b.sum(0); L = s.trail * (1 - keep) * 1.7
        lo = L.reshape(FH // 4, 4, W // 4, 4).mean((1, 3))
        glow = zoom(sum(gaussian_filter(lo, r) * a for r, a in ((1.5, .24), (6, .20), (22, .22))), 4, order=1)
        E = 1 / (1 + 1.6 * max(float(lo.mean()) - .25, 0))                # the eye adapts
        img = 1 - np.exp(-(L * .85 + glow) * 1.15 * E)
        img = np.clip(img + rng.normal(0, .010, img.shape), 0, 1) ** .92 * s.fade
        rgb = np.repeat(img[..., None], 3, 2)
        d2 = (s.gx - w.c[0]) ** 2 + (s.gy - w.c[1]) ** 2
        halo = (1.3 * np.exp(-d2 / 40) + .40 * np.exp(-d2 / 700) + .13 * np.exp(-d2 / 14000)) * w.lamp
        rgb += halo[..., None] * np.array([1, .70, .36]) * (1 + .15 * np.sin(w.t * 40))
        return np.clip(rgb, 0, 1)


# ------------------------------------------------------------ hud
def font(sz, bold=False):
    for f in (f"/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-{'Bold' if bold else 'Regular'}.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default(sz)
F17, F13, F12 = font(17), font(14), font(12)
CW = F17.getlength("0")
SRC = {}
for _, fn in scenes.TIMELINE:
    ls, n0 = inspect.getsourcelines(fn); SRC[fn.__name__] = [(n0 + i, l.rstrip()) for i, l in enumerate(ls) if l.strip()]
ALL = [x for _, fn in scenes.TIMELINE for x in SRC[fn.__name__]]
HUB, ROW, TOP = 668, 31, 1212


class Hud:
    def __init__(s): s.hist = []; s.path = []
    def __call__(s, img, w, name, t, lt, spd):
        im = Image.fromarray((img * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
        wh = lambda a: (255, 255, 255, int(a * 255))
        dim = lambda c: tuple(int(v * c[3] / 255) for v in c[:3])      # PIL text ignores alpha
        am = lambda a: AMBER + (int(a * 255),)
        s.hist.append((spd, len(w.on), w.curl)); s.path.append(tuple(w.c))
        # telemetry
        y = 34
        def row(a, b, al, c=wh):
            nonlocal y; d.text((32, y), a, dim(c(al)), F13); d.text((122, y), b, dim(c(al)), F13); y += 24
        row("time", f"{t:05.2f}", .9); row("frame", f"{w.frame:03d}", .9); y += 20
        row("heads", f"{len(w.on)}", .85); row("points", f"{int((w.age < w.life).sum())}", .85); row("speed", f"{spd:.2f}", .85); y += 20
        for k in ("curl", "drag", "pull", "spin", "twist", "width", "gravity", "form", "flap"):
            v = getattr(w, k); row(k, f"{v:+.3f}", .85 if abs(v - w.BASE[k]) > 1e-9 else .28)
        y += 20
        for t0, fn in scenes.TIMELINE:
            on = fn.__name__ == name; row(f"{t0:05.2f}", fn.__name__, 1 if on else .28, am if on else wh)
        # code: the running function on top, what comes next below
        i0 = next(i for i, l in enumerate(ALL) if l is SRC[name][0]); n = len(SRC[name]); lines = ALL[i0:i0 + 22]
        act = [i for i in range(n) if re.match(r"\s+(p\.|if)", lines[i][1])]
        cur = act[int(lt / .22) % len(act)]; typed = lt * 700
        for i, (no, l) in enumerate(lines):
            yy = TOP + i * ROW; al = (.92 if i < n else .20)
            if i < n:
                shown = l[:max(0, int(typed))]; typed -= len(l)
            else: shown = l
            d.text((32, yy + 3), f"{no:3d}", dim(wh(.3 if i < n else .12)), F13)
            if "#" in l: al *= .55
            if i == cur: d.rectangle([84, yy - 3, 92 + CW * len(shown), yy + 24], fill=wh(.92)); d.text((88, yy), shown, (0, 0, 0, 255), F17)
            else: d.text((88, yy), shown, dim(wh(al)), F17)
            end = 92 + CW * len(shown)
            if i < n and shown != l and shown: d.rectangle([end, yy, end + 9, yy + 21], fill=wh(.9))
            g = re.match(r"\s+p\.(\w+) = (.*[a-z(].*)", l)
            if g and i < n and shown == l:
                tx = f"{getattr(w, g[1]):.3f}"; d.rectangle([end + 10, yy, end + 18 + F13.getlength(tx), yy + 21], fill=am(.85))
                d.text((end + 14, yy + 1), tx, (0, 0, 0, 255), F13); end += 20 + F13.getlength(tx)
            if i == cur: d.line([(end + 8, yy + 11), (HUB, yy + 11), (HUB, FH)], fill=wh(.55), width=1)
        # leaders and markers
        cx, cy = w.c; vis = [i for i in w.on if 0 < w.hx[i, 0] < W and 0 < w.hx[i, 1] < FH - 12]
        for j, i in enumerate(vis[:60]):
            a, b = w.hx[i]; d.rectangle([a - 5, b - 5, a + 5, b + 5], outline=wh(.75))
            if j < 16: d.line([(a, b + 5), (HUB, FH)], fill=wh(.27), width=1)
            if j % 5 == 0: d.text((a + 10, b - 18), f"spark({w.hid[i]:02d})", dim(wh(.6)), F12)
        if w.lamp > .05:
            d.rectangle([cx - 16, cy - 16, cx + 16, cy + 16], outline=am(.9 * min(w.lamp, 1))); d.line([(cx, cy + 16), (HUB, FH)], fill=am(.45), width=1)
        if name == "moth":
            hw = 440 * np.cos(w.flap * 1.12) + 24; a = min(lt / .6, 1) * .5
            for sx in (-1, 1):
                for yy, sy in ((w.moth_y - 330, 1), (w.moth_y + 325, -1)):
                    X = 560 + sx * hw; d.line([(X - sx * 22, yy), (X, yy), (X, yy + sy * 22)], fill=wh(a), width=1)
        # log
        for i, (a, b, c) in enumerate(w.log[-28:][::-1]):
            d.text((712, TOP + 27 * 24 - i * 24), f"{a:<11}{b:4d} {c:4d}", dim(wh(max(.12, .8 - i * .026))), F12)
        # instruments
        x0, x1 = 926, 1048; P = np.array(s.path[-50:]); q = (P - [560, 560]) * .14 + [987, TOP + 60]
        d.rectangle([x0, TOP, x1, TOP + 120], outline=wh(.16))
        if len(q) > 1: d.line([tuple(z) for z in q], fill=am(.9), width=2)
        for z in w.hx[w.on][:160]:
            a, b = (z - 560) * .1 + [987, TOP + 60]
            if x0 < a < x1 and TOP < b < TOP + 120: d.rectangle([a, b, a + 1, b + 1], fill=wh(.8))
        A = np.array(s.hist[-61:], float)
        for k, lab in enumerate(("speed", "heads", "curl")):
            y0 = TOP + 160 + k * 74; z = A[:, k]; z = z / (np.array(s.hist)[:, k].max() + 1e-6)
            d.text((x0, y0 - 4), lab, dim(wh(.5)), F12); d.text((x1, y0 - 4), f"{A[-1, k]:.1f}", dim(wh(.9)), F12, anchor="ra")
            if len(z) > 1: d.line([(x0 + 2 * i, y0 + 52 - 34 * v) for i, v in enumerate(z)], fill=wh(.8), width=1)
        col = img[::20, :, 0].mean(1); col = col / max(col.max(), .05)
        for i, v in enumerate(col): d.line([(x0, TOP + 400 + i * 4.6), (x0 + 122 * v, TOP + 400 + i * 4.6)], fill=wh(.55), width=2)
        return np.asarray(im)


# ------------------------------------------------------------ sound
def sound(track, events, path, sr=44100):
    """Everything heard is derived from what the simulation did."""
    n = int(scenes.DURATION * sr); T = np.arange(n) / sr; ft = np.arange(len(track)) / FPS
    A = np.array(track); lerp = lambda k: np.interp(T, ft, A[:, k])
    spd, heads, flap, bright = (lerp(k) for k in range(4)); starts = [a for a, _ in scenes.TIMELINE]
    env = np.interp(T, [0, .05, 1.1, 2.5, 4.2, 6.1, 7.95, 8.0, 8.7, 8.75, 10.4, 12, 14.8, 14.95, 15],
                    [0, .3, .4, .55, .65, .9, 1., 0, 0, 1, .5, .55, .75, .9, 0])
    noise = rng.normal(0, 1, (2, n + sr))
    def band(z, lo, hi):
        F = np.fft.rfft(z); f = np.fft.rfftfreq(z.shape[-1], 1 / sr)
        return np.fft.irfft(F / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), z.shape[-1])
    out = np.zeros((2, n)); beat = 9 + 10 * np.clip(heads / 90, 0, 1)
    fl = .55 + .45 * np.sin(2 * np.pi * np.cumsum(beat) / sr)       # wingbeat tremor
    f0 = 36.7 * (1 + .010 * np.sin(T * 1.3)); ph = 2 * np.pi * np.cumsum(f0) / sr
    out += .34 * env * np.sin(ph + .5 * np.sin(ph * 2))
    for k, det in ((3, .997), (4, 1.004), (6, 1.002)):
        out += env * fl * .10 * np.stack([np.sin(ph * k * det), np.sin(ph * k / det)])
    out += env * fl * np.clip(spd / 12, 0, 1) * band(noise, 90, 420)[:, :n] * .55
    out += env * np.clip(heads / 90, 0, 1) * band(noise[::-1], 1200, 5000)[:, :n] * .05
    def hit(at, amp, f, dur, nz=0.):
        i = int(at * sr); m = min(int(dur * sr), n - i)
        if m <= 0: return
        u = np.arange(m) / sr; e = np.exp(-u * 5 / dur) * np.minimum(u * 900, 1)
        out[:, i:i + m] += amp * e * np.sin(2 * np.pi * (f * u + f * .16 * (1 - np.exp(-u * 18))))
        if nz: out[:, i:i + m] += nz * e * band(noise[:, :m], 80, 2600) * np.exp(-u * 2)
    for a in starts[1:5] + starts[7:]: hit(a, .42, 41, 1.1, .16)
    hit(8.7, .95, 34, 2.4, 1.1)
    for k, f in enumerate((146.8, 220, 293.7, 440)):                # the shape: an open D
        a = np.interp(T, [10.4 + k * .35, 12.3 + k * .2, 14.8, 14.95], [0, 1, 1, 0])
        out += a * .045 * (.45 + .55 * flap) * np.stack([np.sin(2 * np.pi * f * T), np.sin(2 * np.pi * f * 1.003 * T)])
    fl_edge = np.flatnonzero((np.diff(np.sign(np.diff(A[:, 2]))) < 0) & (A[1:-1, 2] > .8))
    for i in fl_edge:
        if i / FPS > 12: hit(i / FPS, .20, 58, .35, .30)            # each downstroke
    pent = [587, 659, 880, 988, 1175, 1319, 1760]
    for fr, kind, c in events:                                      # each thread: a tick
        if kind == "launch":
            f = pent[rng.integers(7)]; i = int(fr / FPS * sr); m = min(int(.12 * sr), n - i); u = np.arange(m) / sr; g = rng.random()
            out[:, i:i + m] += np.array([[g], [1 - g]]) * .07 * np.exp(-u * 45) * np.sin(2 * np.pi * f * u)
        if kind == "ring": hit(fr / FPS, .35, 55, .8, .2)
    i = int(8.7 * sr); gate = np.ones(n); gate[int(8.0 * sr):i] = np.exp(-np.arange(i - int(8.0 * sr)) / sr * 60)
    gate[int(scenes.BLACK * sr):] = np.exp(-np.arange(n - int(scenes.BLACK * sr)) / sr * 14)
    out = np.tanh(out * gate * 1.15); out *= .89 / np.abs(out).max()
    from scipy.io import wavfile
    wavfile.write(path, sr, (out.T * 32767).astype(np.int16))


# ------------------------------------------------------------ main
def main():
    w, lens, hud, track = World(), Lens(), Hud(), []
    N = round(scenes.DURATION * FPS); want = None
    if args.stills:
        os.makedirs(args.stills[0], exist_ok=True); want = {int(i) for i in args.stills[1:]}; N = max(want) + 1
    else:
        tmp = tempfile.mkdtemp(); silent, wav = f"{tmp}/v.mp4", f"{tmp}/a.wav"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    for f in range(N):
        t = f / FPS; t0, fn = [z for z in scenes.TIMELINE if z[0] <= t + 1e-6][-1]; name = fn.__name__
        w.step(fn, t, t - t0)
        w.lamp = min(1, t * 2) * (2.0 if name == "moth" else 1.0)
        if name == "bloom" and t - t0 < .2: w.lamp = 3
        if name == "hush" and f and t - t0 < 1 / FPS: lens.trail[:] = 0
        full = np.zeros((H, W, 3)); full[:FH] = lens(w, {"idle": .8, "touch": .72, "moth": .35, "gather": .5}.get(name, .5))
        spd = float(np.linalg.norm(w.v, axis=1).mean() + (np.linalg.norm(w.hv[w.on], axis=1).mean() * .3 if len(w.on) else 0))
        track.append((spd, len(w.on), w.flap, full[:FH, :, 0].mean()))
        fr = hud(full, w, name, t, t - t0, spd)
        if t >= scenes.BLACK: fr = np.zeros_like(fr)
        if want is None: ff.stdin.write(fr.tobytes())
        elif f in want: Image.fromarray(fr).save(f"{args.stills[0]}/{f:03d}.png")
        if f % 60 == 0: print(f, "/", N, name, flush=True)
    if want is None:
        ff.stdin.close(); ff.wait(); sound(track, w.events, wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__":
    main()
