#!/usr/bin/env python3
"""Black-and-white particle film, played by a song. Second take: three dimensions, a camera, elastic time.

    pip install numpy scipy numba pillow            (ffmpeg on PATH)
    python render.py song.mp3 out.mp4 [--jobs 4]
    python render.py song.mp3 --stills dir 10 60 110  (seconds)

The simulation has memory, so it runs once through the whole song and leaves a checkpoint
every few seconds; workers pick up from those and do the slow part, the light, in parallel."""
import argparse, inspect, os, pickle, re, subprocess, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument("song"); ap.add_argument("out", nargs="?", default="signal.mp4"); ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--stills", nargs="+"); ap.add_argument("--part", nargs=4); ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float)
args = ap.parse_args()
if args.part: os.environ["NUMBA_NUM_THREADS"] = "1"
import numpy as np, numba as nb
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.signal import stft, find_peaks
import scenes, shapes

W, H, FH, FPS, HZ, TAU = 1080, 1920, 1180, 30, 200, 2 * np.pi
ND, NF, NH, DIST, WARM = 170_000, 1_100_000, 300, 1100., 48
rng = np.random.default_rng(7)


# ------------------------------------------------------------ listening
def listen(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    st = np.frombuffer(raw, np.float32).reshape(-1, 2); m = st.mean(1); n = int(len(m) / 44100 * HZ); hop = 44100 // HZ
    f, _, Z = stft(m, 44100, nperseg=2048, noverlap=2048 - hop); P = np.abs(Z)[:, :n]
    def level(l, h): e = np.sqrt((P[(f >= l) & (f < h)] ** 2).sum(0)); return np.clip(e / np.percentile(e, 98), 0, 1.2)
    def onset(l, h):
        x = np.log1p(300 * P[(f >= l) & (f < h)]); d = np.r_[0, np.maximum(np.diff(gaussian_filter1d(x, 1, axis=1), axis=1), 0).mean(0)]
        d = np.clip(d - gaussian_filter1d(d, HZ * .3) * 1.15, 0, None); return np.clip(d / (np.percentile(d, 99.3) + 1e-9), 0, 1)
    def decay(d, tau):
        y = np.zeros(n); a = 0.; k = np.exp(-1 / HZ / tau)
        for i in range(n): a = max(a * k, d[i]); y[i] = a
        return gaussian_filter1d(y, 1.2)
    bass = gaussian_filter1d(level(25, 120), 3); on = dict(kick=onset(30, 130) * np.clip(bass * 2, 0, 1), snap=onset(2500, 14000), tone=onset(400, 2500)); ev = {}
    for k, o in on.items():
        p, _ = find_peaks(gaussian_filter1d(o, 1.5), height=dict(kick=.12, snap=.16, tone=.12)[k], distance=int(HZ * dict(kick=.17, snap=.17, tone=.25)[k])); ev[k] = [(i / HZ, float(o[max(i - 3, 0):i + 4].max())) for i in p]
    e = np.geomspace(60, 12000, 17); spec = np.stack([level(a, b) for a, b in zip(e[:-1], e[1:])]); spec = np.clip(gaussian_filter1d(spec / (gaussian_filter1d(spec, HZ * 3, axis=1) + .12), 3, axis=1), 0, 2.5)
    return dict(T=np.arange(n) / HZ, bass=bass, pad=gaussian_filter1d(level(180, 1500), HZ * .25), kick=decay(on["kick"], .16), snap=decay(on["snap"], .09), tone=decay(on["tone"], .35), spec=spec, ev=ev, wav=st, dur=len(m) / 44100)


S = listen(args.song); DUR = S["dur"]; at = lambda k, t: float(np.interp(t, S["T"], S[k]))


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True, inline="always")
def flow(x, y, z, t):
    s = np.sin(y * .0153 - x * .006 + z * .004 - t * 1.3); q = np.sin(y * .031 + x * .019 - z * .017 + t * 2.1)
    return np.sin(y * .0071 + z * .005 + t * .9) + .7 * s + .45 * q, np.sin(x * .0083 - z * .006 - t * .8) + .27 * s - .27 * q + .5 * np.sin(x * .017 + t * 1.6), np.sin(x * .0077 + y * .0062 + t * .7) + .5 * s - .4 * q


@nb.njit(fastmath=True, parallel=True)
def step_dust(x, xp, v, tg, free, t, dt, curl, drag, form, lock, size, spec, sw, wind, gust):
    dr = drag ** dt
    for i in nb.prange(len(x)):
        X, Y, Z = x[i, 0], x[i, 1], x[i, 2]; xp[i, 0], xp[i, 1], xp[i, 2] = X, Y, Z; ax, ay, az = flow(X, Y, Z, t); ax *= curl; ay *= curl; az *= curl; held = free[i] <= 0
        if held and form > 0:
            b = min(max((tg[i, 1] + 1) * 7.5, 0.), 14.99); j = int(b); g = size * (1 + sw * (spec[j] * (1 - b + j) + spec[j + 1] * (b - j) - .7) * .5)      # each latitude is a frequency
            ax += form * (tg[i, 0] * g - X); ay += form * (tg[i, 1] * g - Y); az += form * (tg[i, 2] * g - Z)
        elif not held: az += wind * .12; ax += gust * X * .0004
        v[i, 0] = (v[i, 0] + ax * dt) * dr; v[i, 1] = (v[i, 1] + ay * dt) * dr; v[i, 2] = (v[i, 2] + az * dt) * dr
        for k in range(3): x[i, k] += v[i, k] * dt
        if held and lock > 0:
            for k in range(3): x[i, k] += (tg[i, k] * size - x[i, k]) * lock
            if lock > .98: v[i, 0] = v[i, 1] = v[i, 2] = 0.
        if free[i] > 0: free[i] -= dt


@nb.njit(fastmath=True, parallel=True)
def step_threads(x, xp, v, age, life, t, dt, curl):
    dr = .975 ** dt
    for i in nb.prange(len(x)):
        if age[i] < life[i]:
            f = flow(x[i, 0], x[i, 1], x[i, 2], t)
            for k in range(3): xp[i, k] = x[i, k]; x[i, k] += (v[i, k] + curl * 1.6 * f[k]) * dt; v[i, k] *= dr
            age[i] += dt


@nb.njit(fastmath=True, inline="always")
def put(b, x, y, w):
    ix, iy = int(np.floor(x)), int(np.floor(y))
    if 0 <= ix < W - 1 and 0 <= iy < H - 1: a, c = x - ix, y - iy; b[iy, ix] += w * (1 - a) * (1 - c); b[iy, ix + 1] += w * a * (1 - c); b[iy + 1, ix] += w * (1 - a) * c; b[iy + 1, ix + 1] += w * a * c


@nb.njit(fastmath=True, inline="always")
def project(C, x, y, z):
    """C: 3x3 view matrix (rows), target, distance, screen centre."""
    x -= C[9]; y -= C[10]; z -= C[11]; d = C[6] * x + C[7] * y + C[8] * z + C[12]
    if d < 60: return 0., 0., 0.
    s = DIST / d; return C[13] + s * (C[0] * x + C[1] * y + C[2] * z), C[14] + s * (C[3] * x + C[4] * y + C[5] * z), s


@nb.njit(fastmath=True)
def splat(b, C, Cp, x, xp, w0, i, h):
    X, Y, s = project(C, x[i, 0], x[i, 1], x[i, 2])
    if s == 0 or X < -60 or X > W + 60 or Y < -60 or Y > H + 60: return
    if abs(x[i, 2] - xp[i, 2]) > 900: X0, Y0, s0 = X, Y, s
    else: X0, Y0, s0 = project(Cp, xp[i, 0], xp[i, 1], xp[i, 2])
    if s0 == 0: X0, Y0 = X, Y
    dx, dy = (X0 - X) * .8, (Y0 - Y) * .8; L = np.sqrt(dx * dx + dy * dy); rad = min(max(s - 1.7, 0.) * 2.2, 9.); n = int(min(max(L / 2.2, 1. + rad), 12.)); w = w0 * min(s ** 1.3, 3.5) * min(max((s - .22) * 3, 0.), 1.) / n * (1 + min(L * .012, .6))
    for k in range(n):
        q = k / n
        if rad > 0: h = (h * 1.6180339 + .37) % 1.; a = h * 6.283; r = rad * np.sqrt((h * 7.13) % 1.); put(b, X + dx * q + r * np.cos(a), Y + dy * q + r * np.sin(a), w)
        else: put(b, X + dx * q, Y + dy * q, w)


@nb.njit(fastmath=True)
def expose(trail, old, C, Cp, dx, dxp, dw, dust, tx, txp, tage, tlife, tw, keep, fz, fr, cx, cy):
    b = np.zeros((H, W), np.float32)
    if dust > .001:
        for i in range(len(dx)): splat(b, C, Cp, dx, dxp, dw[i] * dust, i, (i * .7548777) % 1.)
    for i in range(len(tx)):
        if tage[i] < tlife[i]: q = tage[i] / tlife[i]; splat(b, C, Cp, tx, txp, tw[i] * ((1 - q) ** 1.5 + 3.5 * np.exp(-tage[i] * .4)), i, (i * .7548777) % 1.)
    g = (1 - keep) * 1.7 if fz == 1 and fr == 0 else .42; warp = fz != 1 or fr != 0
    if warp: old[:] = trail
    ca, sa = np.cos(fr) / fz, np.sin(fr) / fz
    for y in range(H):
        for x in range(W):
            if warp:
                X, Y = x - cx, y - cy; X, Y = X * ca - Y * sa + cx, X * sa + Y * ca + cy; ix, iy = int(np.floor(X)), int(np.floor(Y)); p = 0.
                if 0 <= ix < W - 1 and 0 <= iy < H - 1: a, c = X - ix, Y - iy; p = (old[iy, ix] * (1 - a) + old[iy, ix + 1] * a) * (1 - c) + (old[iy + 1, ix] * (1 - a) + old[iy + 1, ix + 1] * a) * c
            else: p = trail[y, x]
            trail[y, x] = p * keep + b[y, x] * g


@nb.njit(fastmath=True)
def kaleido(src, dst, n, cx, cy, turn):
    wedge = np.pi / n
    for y in range(H):
        for x in range(W):
            X, Y = x - cx, y - cy; r = np.sqrt(X * X + Y * Y); a = (np.arctan2(Y, X) + turn) % (2 * wedge); a = 2 * wedge - a if a > wedge else a; a += 1.35 - wedge / 2; X, Y = cx + r * np.cos(a), cy - r * np.sin(a); ix, iy = int(np.floor(X)), int(np.floor(Y)); dst[y, x] = 0.
            if 0 <= ix < W - 1 and 0 <= iy < H - 1: f, g = X - ix, Y - iy; dst[y, x] = ((src[iy, ix] * (1 - f) + src[iy, ix + 1] * f) * (1 - g) + (src[iy + 1, ix] * (1 - f) + src[iy + 1, ix + 1] * f) * g) * min(r / 60, 1.)


@nb.njit(fastmath=True)
def third(src, o):
    for y in range(H // 3):
        for x in range(W // 3):
            s = 0.
            for j in range(3):
                for i in range(3): s += src[y * 3 + j, x * 3 + i]
            o[y, x] = s / 5.


@nb.njit(fastmath=True)
def tear(src, dst, off):
    for y in range(H):
        o = off[y]
        for x in range(W): X = x - o; dst[y, x] = src[y, X] if 0 <= X < W else 0.


@nb.njit(fastmath=True)
def quarter(a, lo):
    for y in range(lo.shape[0]):
        for x in range(lo.shape[1]):
            s = 0.
            for j in range(4):
                for i in range(4): s += a[y * 4 + j, x * 4 + i]
            lo[y, x] = s / 16


@nb.njit(fastmath=True)
def develop(img, glow, out, E, grain, gx, gy, cx, cy, lamp, floor):
    gh, gw = glow.shape; n = len(grain)
    for y in range(H):
        fy = min(max((y - 1.5) / 4, 0.), gh - 1.001); j = int(fy); b = fy - j; edge = min(max((floor - y) / 70, 0.), 1.) ** .7
        if floor > H: edge = 1 - .55 * min(max((y - 1500) / 200, 0.), 1.) * min((floor - H) / 80, 1.)
        for x in range(W):
            fx = min(max((x - 1.5) / 4, 0.), gw - 1.001); i = int(fx); a = fx - i; L = img[y, x] * .85 + (glow[j, i] * (1 - a) + glow[j, i + 1] * a) * (1 - b) + (glow[j + 1, i] * (1 - a) + glow[j + 1, i + 1] * a) * b; d = (x - cx) ** 2 + (y - cy) ** 2; h = lamp * (1.3 * np.exp(-d / 40) + .40 * np.exp(-d / 700) + .12 * np.exp(-d / 14000)) if d < 90000 else 0.
            out[y, x] = int(min(max((1 - np.exp(-L * E * 1.35 / (1 + .36 * L * E)) + h * min(E, 1.) + grain[(y + gy) % n, (x + gx) % n]), 0.), 1.) ** .92 * edge * 255)


# ------------------------------------------------------------ world
SHAPE = shapes.build(ND)


class World:
    """`p` in scenes.py: the song's voices, physical constants, and a few verbs."""
    BASE = dict(curl=.15, drag=.95, dust=1., emit=0, pull=0., spin=0., twist=.2, width=10., hcurl=.2, hdrag=1., form=0., lock=0., spec=0., shed=0, wind=0., expose=1., time=1., tear=0., trail=.42, open=0., mirror=0, echo=0, paper=False, travel=0., unfold=1., grow=1., mode=0, wipe="circle", pace=8, mask="", angle=0., flow=0.)
    SHOW = ("time", "curl", "drag", "form", "pull", "width", "trail", "tear")

    def __init__(s):
        s.x = rng.normal(0, 330, (ND, 3)).astype(np.float32); s.xp = s.x.copy(); s.v = np.zeros((ND, 3), np.float32); s.free = np.zeros(ND, np.float32); s.free[rng.random(ND) < .05] = 1e9; s.dw = (rng.gamma(1.2, .8, ND) * .30).astype(np.float32)
        s.tx, s.txp, s.tv = (np.zeros((NF, 3), np.float32) for _ in range(3)); s.age = np.ones(NF, np.float32); s.life = np.zeros(NF, np.float32); s.tw = np.zeros(NF, np.float32); s.ptr = 0
        s.hx = np.zeros((NH, 3)); s.hv = np.zeros((NH, 3)); s.hage = np.full(NH, 9999.); s.hlife = np.zeros(NH); s.hph = rng.random(NH) * 6.28; s.hsp = np.zeros(NH); s.hrad = rng.uniform(.35, 1.25, NH); s.hid = np.zeros(NH, int)
        s.hw = rng.choice([.08, .3, .5, .75, 1.], NH, p=[.25, .25, .22, .18, .10]); s.htw = rng.uniform(.35, .8, NH); s.c = np.zeros(3); s.goal = np.zeros(3); s.n = 0; s.log = []; s.m = np.zeros((1, 3)); s.mr = 200.; s.frame = 0; s.lt = 0.; s.cloud = "cell"; s.size = 250.; s.fired = (0, -9.)
        s.ptrs = dict(kick=0, snap=0, tone=0); s.count = dict(kick=0, snap=0, tone=0); s.hist = []; s.on = np.zeros(0, int); s.force = 0.; s.flash = 0.; s.yaw = 0.; s.pitch = 0.; s.dist = 1.9; s.roll = 0.; s.cy = 0.; s.op = 0.; s.spin4 = 0.; s.slid = 0.; s.ink = 0.; s.mk = 0.; s.mname = ""; s.wname = "circle"; s.mflow = 0.; s.C = s.Cp = None; s.warp = (1., 0.); s.clock = 0.; s.since = 0.

    # verbs -------------------------------------------------------
    def mark(s):                                                             # remember which line of scenes.py just acted; the first (kicks) wins
        if s.fired[1] < s.t - .1 or (s.first and s.fired[1] < s.t): s.fired = (sys._getframe(2).f_lineno, s.t)
    def light(s, x, y, z): s.goal = np.array([x, y, z], float)
    def once(s, a): return s.prev < a <= s.lt or (a == 0 and s.first)
    def every(s, dt): return int(s.lt / dt + 1e-6) != int(s.prev / dt + 1e-6) or s.first
    def hit(s, kind): s.force = s.now.get(kind, 0.); return kind in s.now
    def shape(s, name, size):
        if name != s.cloud: s.since = s.clock
        s.size = size if name != s.cloud else s.size + (size - s.size) * .25; s.cloud = name
    def clear(s): s.hage[:] = 9999; s.age[:] = 1; s.life[:] = 0
    def feedback(s, zoom, roll): s.warp = (zoom, roll)
    def camera(s, dist=1.1, pitch=0., roll=0., y=0.): s.want = [dist, pitch, roll, y]
    def orbit(s, a): s.turning = a
    def face(s, a): s.look = a
    def masses(s, n, radius, rate): a = np.arange(n) * TAU / n + s.t * rate; s.m = np.stack([250 * np.cos(a), 270 * np.sin(a + .5), 250 * np.sin(a)], 1); s.mr = radius
    def launch(s, n, speed):
        s.mark(); f = .75 + .5 * s.force if s.force else 1.; k = np.arange(n) + .5; ph, th = np.arccos(1 - 2 * k / n), k * 2.39996 + rng.random() * 6.28
        for j, i in enumerate(np.argsort(-(s.hage - s.hlife))[:n]): d = np.array([np.sin(ph[j]) * np.cos(th[j]), np.cos(ph[j]), np.sin(ph[j]) * np.sin(th[j])]) + rng.normal(0, .12, 3); sp = speed * f * rng.uniform(.6, 1.15); s.hx[i] = s.c; s.hv[i] = d / np.linalg.norm(d) * sp; s.hsp[i] = sp; s.hage[i] = 0; s.hlife[i] = rng.uniform(40, 85); s.n = s.n % 999 + 1; s.hid[i] = s.n
    def shell(s, count, speed):
        s.mark(); m = 5200
        for k in range(count): a = rng.random(m) * TAU; e = np.linalg.qr(rng.normal(0, 1, (3, 3)))[0]; wob = 1 + .06 * np.sin(a * 3 + k) + .04 * np.sin(a * 5 - k * 2); u = np.cos(a)[:, None] * e[0] + np.sin(a)[:, None] * e[1]; s.add(s.c + u * 4, u * (speed * (1 - .07 * k) * wob)[:, None], 40, .5)
    def burst(s, speed): s.mark(); d = rng.normal(0, 1, (ND, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); r = speed * rng.random(ND) ** .5; r *= 1 + .3 * np.sin(d[:, 0] * 9 + 3 * d[:, 1]) * np.sin(d[:, 2] * 8); s.x[:] = s.c + rng.normal(0, 6, (ND, 3)); s.v[:] = d * r[:, None]; s.free[:] = np.maximum(s.free, 20); s.flash = 1.6
    def scatter(s, power): s.mark(); i = np.flatnonzero(rng.random(ND) < .28); d = s.x[i] - s.c; d /= np.linalg.norm(d, axis=1, keepdims=True) + 20; s.v[i] += d * (rng.gamma(2, .5, len(i)) * power)[:, None]; s.free[i] = np.maximum(s.free[i], rng.integers(2, 12, len(i)))

    # machinery ---------------------------------------------------
    def add(s, x, v, life, w): k = np.arange(s.ptr, s.ptr + len(x)) % NF; s.ptr = (s.ptr + len(x)) % NF; s.tx[k] = x; s.txp[k] = x; s.tv[k] = v; s.age[k] = 0; s.life[k] = life; s.tw[k] = w
    def view(s):
        cb, sb, ca, sa, cr, sr = np.cos(s.yaw), np.sin(s.yaw), np.cos(s.pitch), np.sin(s.pitch), np.cos(s.roll), np.sin(s.roll); R = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, ca, -sa], [0, sa, ca]]) @ np.array([[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]])
        return np.r_[R.ravel(), 0, s.cy, 0, DIST * s.dist * (1 - .05 * s.kick), 560 - 20 * s.op + 7 * s.bass * np.sin(s.t * 37), 570 + 370 * s.op + 7 * s.bass * np.cos(s.t * 43)]
    def step(s, f):
        t = f / FPS; name, t0 = [(g.__name__, a) for a, g in scenes.TIMELINE if a <= t + 1e-6][-1]; s.name = name; lt = t - t0; s.first = lt < 1 / FPS - 1e-6; s.prev = -1 / FPS if s.first else s.lt; s.t, s.lt = t, lt
        for k, v in s.BASE.items(): setattr(s, k, v)
        for k in ("kick", "snap", "tone", "bass", "pad"): setattr(s, k, at(k, t))
        s.now = {}; s.want = [1.1, 0., 0., 0.]; s.turning = 0.; s.look = None; s.goal = np.zeros(3); s.warp = (1., 0.)
        for k, e in S["ev"].items():
            while s.ptrs[k] < len(e) and e[s.ptrs[k]][0] <= t + .5 / FPS: a, q = e[s.ptrs[k]]; s.ptrs[k] += 1; s.count[k] += 1; s.now[k] = q; s.log = (s.log + [(k, s.count[k], a, q)])[-28:]
        s.bands = np.array([np.interp(t, S["T"], q) for q in S["spec"]]); s.flash *= .8; s.fn = [g for a, g in scenes.TIMELINE if a <= t + 1e-6][-1]; s.fn(s, lt); s.force = 0.; dt = s.dt = float(s.time)
        # the camera leans into each new wish, and jumps when a drop lands
        r = 1. if (s.first and s.open and s.op < .5) else .09; s.dist += (s.want[0] - s.dist) * r; s.pitch += (s.want[1] - s.pitch) * r; s.cy += (s.want[3] - s.cy) * r; d = (s.want[2] - s.roll + np.pi) % TAU - np.pi; s.roll += d * r
        if s.look is None: s.yaw += s.turning
        else: s.yaw += ((s.look - s.yaw + np.pi) % TAU - np.pi) * .08
        s.ink = min(max(s.ink + (1 if s.paper else -1) / s.pace, 0), 1); s.mk = min(max(s.mk + (.1 if s.mask else -.1), 0), 1); s.mname = s.mask or s.mname; s.mflow += s.flow; s.wname = s.wipe if s.ink in (0, 1) or s.first else s.wname
        s.op += (s.open - s.op) * (.5 if s.open else .16); s.Cp = s.C; s.C = s.view(); s.Cp = s.C if s.Cp is None or r == 1 else s.Cp
        old = s.c; s.c = s.c + (s.goal - s.c) * (.12 + .88 * min(lt / 1.2, 1) ** 2); cv = s.c - old; s.clock += dt / FPS; s.slid += s.travel * dt
        if s.emit: i = rng.integers(0, ND, int(s.emit * dt)); s.x[i] = s.c - cv * rng.random((len(i), 1)) + rng.normal(0, 3, (len(i), 3)); s.v[i] = cv * .25 + rng.normal(0, 1.5, (len(i), 3))
        if s.shed: i = rng.integers(0, ND, int(s.shed * dt)); s.free[i] = np.maximum(s.free[i], 34); s.v[i] += rng.normal(0, 1.6, (len(i), 3))
        tg = SHAPE[s.cloud](s.clock, s) if s.form or s.lock else np.zeros((1, 3), np.float32); step_dust(s.x, s.xp, s.v, tg, s.free, t, dt, s.curl, s.drag, s.form, s.lock, s.size, s.bands, s.spec if not s.lock else 0., s.wind, 0.)
        o = np.flatnonzero((np.abs(s.x) > 1100).any(1) & (s.lock == 0)); o = o[rng.random(len(o)) < .12]; s.x[o] = rng.normal(0, 300, (len(o), 3)); s.xp[o] = s.x[o]; s.v[o] = 0
        step_threads(s.tx, s.txp, s.tv, s.age, s.life, t, dt, s.curl); s.heads(t, dt); s.hist = (s.hist + [(s.kick, s.time / 2, len(s.on))])[-61:]; s.frame += 1
    def heads(s, t, dt):
        s.on = on = np.flatnonzero(s.hage < s.hlife)
        if not len(on): return
        x, v = s.hx[on], s.hv[on]; x0, v0 = x.copy(), v.copy(); v = v + np.stack(flow.py_func(x[:, 0], x[:, 1], x[:, 2], t), 1) * s.hcurl * dt
        if s.pull: q = s.m[on % len(s.m)] - x; r = np.linalg.norm(q, axis=1, keepdims=True) + 1; q /= r; v = v + dt * (q * s.pull * np.clip((r - s.mr * s.hrad[on][:, None]) / 90, -1, 1.6) + np.cross(q, np.array([.3, .8, .5])) * s.pull * .75)
        v = v * s.hdrag ** dt if s.hdrag < 1 else v * (1 - .15 * dt + .15 * dt * s.hsp[on] / (np.linalg.norm(v, axis=1) + 1e-6))[:, None]
        x = x + v * dt; s.hx[on], s.hv[on] = x, v; s.hage[on] += dt; m = int(np.ceil(54 * min(dt, 1.3))); L = np.linalg.norm(v, axis=1) + 1e-6; tan = v / L[:, None]; e1 = np.cross(tan, [.31, .77, .56]); e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-6; e2 = np.cross(tan, e1); tw = L * dt * s.twist * s.htw[on]; u = (np.arange(m) + rng.random(m)) / m; ph = s.hph[on][:, None] + u[None] * tw[:, None]; s.hph[on] += tw; U = u[None, :, None]
        mid = x0[:, None] + (x - x0)[:, None] * U + (v - v0)[:, None] * (U * U - U) * .5 * dt; rad = (s.width * s.hw[on] * np.minimum(s.hage[on] / 10, 1))[:, None, None]
        for sg in (-1, 1): o = sg * (np.cos(ph)[..., None] * e1[:, None] + np.sin(ph)[..., None] * e2[:, None]) * rad; s.add((mid + o + rng.normal(0, .35, mid.shape)).reshape(-1, 3), (o * .06 + v[:, None] * .03).reshape(-1, 3), rng.uniform(34, 74, len(on) * m), .42)
        s.hage[on[(np.abs(x) > 1500).any(1)]] = 9999


# ------------------------------------------------------------ light
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); GRAIN = np.random.default_rng(1).normal(0, .010, (512, 512)).astype(np.float32)


class Lens:
    def __init__(s): s.trail, s.a, s.b = (np.zeros((H, W), np.float32) for _ in range(3)); s.out = np.zeros((H, W), np.uint8); s.past = []; s.lo = np.zeros((H // 4, W // 4), np.float32)
    def __call__(s, w):
        cx, cy = w.C[13], w.C[14]; expose(s.trail, s.a, w.C, w.Cp, w.x, w.xp, w.dw, w.dust, w.tx, w.txp, w.age, w.life, w.tw, w.trail, *w.warp, cx, cy); img = s.trail; lx, ly, ls = project(w.C, *w.c); lamp = min(1, w.t * .7) * (.8 + .9 * w.kick) * np.clip((DUR - .3 - w.t) / 1.2, 0, 1) * (ls > 0)
        q = np.zeros((H // 3, W // 3), np.float32); third(img, q); s.past = (s.past + [q])[-27:]
        if w.mirror: kaleido(img, s.a, w.mirror, cx, cy, w.t * .12); img = s.a; lamp *= .0
        if w.echo:
            for k in range(9): j, i = divmod(k, 3); s.a[j * 640:j * 640 + 640, i * 360:i * 360 + 360] = s.past[max(len(s.past) - 1 - (8 - k) * w.echo, 0)]
            img = s.a; lamp = 0.
        if w.tear > 6: r = np.random.default_rng(int(w.t * 15)); cut = np.sort(r.integers(0, H, 13)); off = np.zeros(H, np.int64); [off.__setitem__(slice(a, b), int(r.normal(0, w.tear)) * (r.random() < .6)) for a, b in zip(cut[:-1], cut[1:])]; tear(img, s.b, off); img = s.b
        quarter(img, s.lo); lo = s.lo; glow = sum(gaussian_filter(lo, r, truncate=3) * a for r, a in ((1.5, .24), (6, .20), (22, .20))).astype(np.float32); E = w.expose * (1 + w.flash) / (1 + 1.7 * max(float(lo.mean()) - .20, 0)) * (.95 + .2 * w.kick)
        develop(img, glow, s.out, E, GRAIN, w.frame * 73 % 512, w.frame * 151 % 512, lx, ly, lamp, FH + w.op * 820); return s.out


# ------------------------------------------------------------ hud
def font(sz):
    for f in ("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default(sz)
F17, F13, F12, F28, F90 = font(17), font(14), font(12), font(27), font(92); CW = F17.getlength("0"); SRC = {}; HUB, ROW, TOP0 = 668, 31, 1212
for _, fn in scenes.TIMELINE: ls, n0 = inspect.getsourcelines(fn); SRC[fn.__name__] = [(n0 + i, l.rstrip()) for i, l in enumerate(ls) if l.strip()]
_a = np.clip((260 - np.arange(260)) / 90, 0, 1)[None] * np.clip((720 - np.arange(720)) / 80, 0, 1)[:, None]; SHADE = 1 - .62 * _a     # keeps the readouts legible in front of bright light
ORDER = list(dict.fromkeys(fn.__name__ for _, fn in scenes.TIMELINE)); ALL = [x for k in ORDER for x in SRC[k]]


BLIND = (XX % 90) / 90; TILE = np.random.default_rng(4).permutation(16 * 9).reshape(16, 9).repeat(120, 0).repeat(120, 1)[:H, :W].astype(np.float32) / 144; CHECK = ((YY // 640) + (XX // 360)) % 2


def negative(w):
    """How far each pixel is flipped to black on white: a wipe (all of the frame, in time) crossed with a mask (part of it, in space)."""
    cx, cy = w.C[13], w.C[14]; dx, dy = XX - cx, YY - cy; k = w.ink; clip = lambda a: np.clip(a, 0, 1); q = k
    if 0 < k < 1:
        if w.wname == "circle": q = clip((k ** 1.4 * 1500 - np.hypot(dx, dy)) / 40)
        elif w.wname == "blinds": q = clip((k * 1.7 - XX / W * .7 - BLIND) * 30)
        elif w.wname == "clock": q = clip((k * 1.02 - (np.arctan2(dx, -dy) / TAU) % 1) * 60)
        elif w.wname == "tiles": q = clip((k * 1.1 - TILE) * 14)
        elif w.wname == "slide": q = clip((k * (W + H * .5 + 80) - XX - YY * .5) / 30)
    if w.mk > 0:
        f = w.mflow; n = w.mname
        if n == "half": p = clip(dx * np.cos(w.angle) + dy * np.sin(w.angle) + .5)
        elif n == "rings": r = np.hypot(dx, dy) + 1; p = clip(np.sin(np.log(r) * 5.2 - f) * r * .19 + .5)
        elif n == "fan": r = np.hypot(dx, dy); p = clip(np.sin(np.arctan2(dy, dx) * 6 + f) * r / 6 + .5)
        elif n == "checker": p = (CHECK + int(f)) % 2
        elif n == "bars": p = clip(np.sin((YY + XX * .25) / 230 * np.pi - f) * 73 + .5)
        else: x, y, _ = project(w.C, *w.c); p = clip(250 + 170 * w.kick - np.hypot(XX - x, YY - y) + .5)
        c = clip((w.mk ** 1.4 * 1500 - np.hypot(dx, dy)) / 40) if w.mk < 1 else 1.; q = q * (1 - c) + np.abs(q - p) * c
    return q


def hud(field, w):
    t, lt = w.t, w.lt; op = w.op; TOP = TOP0 + int(op ** 1.5 * 760); HY = FH + int(op * 700); side = 1 - op; full = field.copy(); full[:720, :260] = (full[:720, :260] * SHADE).astype(np.uint8); im = Image.fromarray(full); ov = Image.new("L", (W, H)); d = ImageDraw.Draw(ov); g = lambda a: int(np.clip(a, 0, 1) * 255); y = 34; fade = np.clip(t / 1.5, 0, 1) * np.clip((DUR - .4 - t) / 1.5, 0, 1)
    def row(a, b, al):
        nonlocal y; d.text((32, y), a, g(al), F13); d.text((112, y), b, g(al), F13); y += 22
    row("time", f"{int(t // 60)}:{t % 60:05.2f}", .9); row("bar", f"{int(t / 1.5) + 1:03d}.{int(t / .375) % 4 + 1}", .9); y += 14
    for k in ("kick", "snap", "tone", "bass", "pad"): v = getattr(w, k); row(k, f"{v:.2f}", .35 + .65 * min(v, 1)); d.rectangle([160, y - 14, 160 + 44 * min(v, 1.1), y - 11], fill=g(.35 + .6 * min(v, 1)))
    y += 14; row("heads", f"{len(w.on)}", .85); row("points", f"{int((w.age < w.life).sum())}", .85); y += 14
    for k in w.SHOW: v = float(getattr(w, k)); row(k, f"{v:.3f}", .85 if abs(v - w.BASE[k]) > 1e-9 else .28)
    y += 14
    j = [i for i, (a, _) in enumerate(scenes.TIMELINE) if a <= t + 1e-6][-1]
    for a, fn in scenes.TIMELINE[max(j - 3, 0):j + 7]: row(f"{a // 60}:{a % 60:02d}", fn.__name__, 1 if a == scenes.TIMELINE[j][0] else .26)
    # the code that is running; a sound lights the line it set off
    i0 = next(i for i, l in enumerate(ALL) if l is SRC[w.name][0]); n = len(SRC[w.name]); lines = ALL[i0:i0 + 23]; hot = np.exp(-(t - w.fired[1]) * 5) if t >= w.fired[1] else 0.; act = [i for i in range(min(n, 23)) if re.match(r"\s+p\.", lines[i][1])]; cur = act[int(lt / .75) % len(act)]; typed = lt * 900; ly = None
    if hot > .12: cur = next((i for i in range(min(n, 23)) if lines[i][0] == w.fired[0]), cur)
    for i, (no, l) in enumerate(lines):
        yy = TOP + i * ROW; shown = l
        if i < n: shown = l[:max(0, int(typed))]; typed -= len(l)
        d.text((32, yy + 3), f"{no:3d}", g(.3 if i < n else .11), F13); end = 92 + CW * len(shown); fired = lines[i][0] == w.fired[0] and hot > .12
        if i == cur and shown: q = .55 + .45 * hot if fired else .34; d.rectangle([84, yy - 3, end, yy + 24], fill=g(q)); d.text((88, yy), shown, 0, F17); ly = (end + 8, yy + 11)
        else: d.text((88, yy), shown, g((.92 if i < n else .17) * (.55 if "#" in l else 1)), F17)
        if i < n and shown != l and shown: d.rectangle([end, yy, end + 9, yy + 21], fill=g(.9))
        m = re.match(r"\s+p\.(\w+) = (.*[a-z(].*)", l)
        if m and i < n and shown == l and not isinstance(getattr(w, m[1]), str): tx = f"{getattr(w, m[1]):.3f}"; e2 = end + 18 + F13.getlength(tx); d.rectangle([end + 10, yy, e2, yy + 21], fill=g(.62)); d.text((end + 14, yy + 1), tx, 0, F13); ly = (e2 + 8, yy + 11) if i == cur else ly
    if op > .05:                                                            # full frame: the listing steps aside, the line that acts is set large
        k = next((l for no, l in SRC[w.name] if no == w.fired[0]), None) if hot > .02 else None; nm = f"{w.name}()"[:max(int(lt * 40), 0)]; d.text((60, 1610 + 380 * (1 - op)), nm, g(op), F90)
        if k: yy = 1746; k = k.strip(); q = g(op * (.25 + .75 * hot)); d.rectangle([60, yy - 6, 76 + F28.getlength(k), yy + 40], fill=q); d.text((68, yy), k, 0, F28); d.line([(76 + F28.getlength(k), yy + 17), (HUB, yy + 17), (HUB, HY)] if F28.getlength(k) < 560 else [(HUB, yy - 6), (HUB, HY)], fill=q, width=1); ly = None
    if ly: d.line([ly, (HUB, ly[1]), (HUB, HY)], fill=g(.35 + .4 * hot), width=1)
    P = {i: project(w.C, *w.hx[i]) for i in w.on} if not (w.echo or w.mirror) else {}; vis = [i for i, q in P.items() if q[2] and 0 < q[0] < W and 0 < q[1] < HY - 12]; vis.sort(key=lambda i: w.hage[i])
    for j, i in enumerate(vis[:80]):
        a, b, z = P[i]; z = min(max(5 * z, 3), 14); d.rectangle([a - z, b - z, a + z, b + z], outline=g(.75))
        if w.hage[i] < 16 and j < 14: d.line([(a, b + 5), (HUB, HY)], fill=g(.5 * (1 - w.hage[i] / 16)), width=1)
        if j % 5 == 0 and j < 30: d.text((a + 10, b - 18), f"thread({w.hid[i]:02d})", g(.6), F12)
    cx, cy, z = project(w.C, *w.c)
    if z and not (w.echo or w.mirror): d.rectangle([cx - 16, cy - 16, cx + 16, cy + 16], outline=g(.8)); d.line([(cx, cy + 16), (HUB, HY)], fill=g(.32), width=1)
    for i, (k, c, a, q) in enumerate(w.log[::-1]): d.text((706, TOP + 27 * 24 - i * 24), f"{k}({c:03d})".ljust(11) + f"{int(a // 60)}:{a % 60:05.2f} {q:.2f}", g(max(.13, (.95 if k == 'kick' else .62) - i * .026)), F12)
    # instruments: stereo scope, waveform, voices, spectrum
    x0, x1 = 926, 1048; i = int(t * 44100); z = S["wav"][max(i - 1100, 0):i + 370]; d.rectangle([x0, TOP, x1, TOP + 120], outline=g(.18))
    if len(z) > 60: p = z[::2]; s = p.sum(1) * .5; q = (p[:, 0] - p[:, 1]); d.line([(987 + np.clip(b * 90, -58, 58), TOP + 60 - np.clip(a * 62, -58, 58)) for a, b in zip(s, q)], fill=g(.85), width=1); m = z.mean(1)[::12]; d.line([(x0 + 122 * j / len(m), TOP + 158 - 26 * v) for j, v in enumerate(m)], fill=g(.8), width=1)
    A = np.array(w.hist, float)
    for k, lab in enumerate(("kick", "time", "heads")):
        y0 = TOP + 200 + k * 66; v = A[:, k] / (120 if k == 2 else 1.1); d.text((x0, y0 - 4), lab, g(.5), F12); d.text((x1, y0 - 4), f"{A[-1, k]:.0f}" if k == 2 else f"{A[-1, k]:.2f}", g(.9), F12, anchor="ra")
        if len(v) > 1: d.line([(x0 + 2 * j, y0 + 48 - 32 * min(q, 1)) for j, q in enumerate(v)], fill=g(.8), width=1)
    for j, v in enumerate(w.bands[::-1]): d.rectangle([x0, TOP + 416 + j * 16, x0 + 122 * min(v / 2.2, 1), TOP + 426 + j * 16], fill=g(.25 + .3 * min(v, 2)))
    a, b = np.asarray(im).astype(np.int32), np.asarray(ov).astype(np.int32); m = np.maximum(a, b); 
    if w.ink > 0 or w.mk > 0: q = negative(w); m = m * (1 - q) + (232 - m * .91) * q
    return (m * fade).astype(np.uint8)


# ------------------------------------------------------------ running it
def save(w, path):
    d = {k: v for k, v in w.__dict__.items() if k != "fn"}; live = np.flatnonzero(w.age < w.life); d["_i"] = live
    for k in ("tx", "txp", "tv", "age", "life", "tw"): d[k] = d[k][live]
    pickle.dump((d, rng.bit_generator.state), open(path, "wb"), protocol=4)
def load(path):
    d, st = pickle.load(open(path, "rb")); w = World(); rng.bit_generator.state = st; i = d.pop("_i"); w.age[:] = 1; w.life[:] = 0
    for k in ("tx", "txp", "tv", "age", "life", "tw"): getattr(w, k)[i] = d.pop(k)
    w.__dict__.update(d); return w


def part(path, ck, a, b):
    w, lens = load(ck), Lens(); warm = w.frame
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-maxrate", "9M", "-bufsize", "18M", "-threads", "2", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(warm, b):
        w.step(f); img = lens(w)
        if f >= a: ff.stdin.write(hud(img, w).tobytes())
    ff.stdin.close(); print(os.path.basename(path), "done", flush=True); sys.exit(ff.wait())


def main():
    if args.part: part(args.part[0], args.part[1], int(args.part[2]), int(args.part[3]))
    w = World()
    if args.stills:
        lens = Lens(); os.makedirs(args.stills[0], exist_ok=True); want = {round(float(q) * FPS) for q in args.stills[1:]}; warm = {f - k for f in want for k in range(28)}
        for f in range(round(args.start * FPS), max(want) + 1):
            w.step(f)
            if f in warm: img = lens(w)
            if f in want: Image.fromarray(hud(img, w)).save(f"{args.stills[0]}/{f / FPS:07.2f}.png")
        return
    a0, b0 = round(args.start * FPS), round((args.end or DUR) * FPS); tmp = tempfile.mkdtemp(); step, warm = min(300, -((a0 - b0) // args.jobs)), WARM; parts = [(f"{tmp}/{a:05d}.mp4", f"{tmp}/{a:05d}.pkl", a, min(a + step, b0)) for a in range(a0, b0, step)]; at_ = {max(p[2] - warm, 0): p[1] for p in parts}
    for f in range(max(at_) + 1):
        if f in at_: save(w, at_[f])
        w.step(f)
    print("simulated", flush=True); todo = parts[:]; run = []
    while todo or run:
        while todo and len(run) < args.jobs: p = todo.pop(0); run.append((p, subprocess.Popen([sys.executable, __file__, args.song, "--part", p[0], p[1], str(p[2]), str(p[3])])))
        p, r = run.pop(0)
        if r.wait(): sys.exit("segment failed")
        os.remove(p[1])
    open(f"{tmp}/list", "w").write("".join(f"file '{p[0]}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list", "-ss", str(a0 / FPS), "-i", args.song, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", str((b0 - a0) / FPS), "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__": main()
