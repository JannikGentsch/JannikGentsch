#!/usr/bin/env python3
"""Black-and-white particle film, played by a song.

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
import scenes

W, H, FH, FPS, HZ, TAU = 1080, 1920, 1180, 30, 200, 2 * np.pi
ND, NF, NH, CX, CY = 170_000, 1_100_000, 300, 560., 570.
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


# ------------------------------------------------------------ shapes the dust can remember
def clouds():
    R = np.random.default_rng(3); n = ND; u, v, w = R.random((3, n)); out = {}
    ph = np.arccos(1 - 2 * u); th = v * TAU; r = np.where(w < .72, 1., np.where(w < .9, .55, .95 * R.random(n) ** .5)); d = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], 1)
    f = np.abs(np.sin(d[:, 0] * 5 + 2 * np.sin(d[:, 1] * 4)) + np.sin(d[:, 1] * 6 + 2 * np.sin(d[:, 2] * 4)) + np.sin(d[:, 2] * 5 + 1)); keep = R.random(n) < np.exp(-f * 2.6) + .10       # membrane: veins and holes
    i = np.where(keep, np.arange(n), R.choice(np.flatnonzero(keep), n)); out["cell"] = (d * r[:, None])[i] + R.normal(0, .004, (n, 3))
    a = u * TAU; t = .10 * np.sqrt(np.where(w < .7, 1, w)); b = np.floor(v * 14) / 14 * TAU + a * 9; rr = .68 + .28 * np.cos(7 * a / 1) + t * np.cos(b); out["knot"] = np.stack([rr * np.cos(2 * a + 0), .42 * np.sin(7 * a) + t * np.sin(b), rr * np.sin(2 * a)], 1) * 1.25
    y = 2 * u - 1; s = np.where(v < .5, 0, np.pi); a = y * 7.5 + s; x = .34 * np.cos(a); z = .34 * np.sin(a); k = w > .62; q = np.round(y * 30) / 30; l = 2 * R.random(n) - 1; x = np.where(k, .34 * np.cos(q * 7.5) * l, x); z = np.where(k, .34 * np.sin(q * 7.5) * l, z); y = np.where(k, q, y)
    out["helix"] = np.stack([x, y, z], 1) + R.normal(0, 1, (n, 3)) * np.where(k, .003, .016)[:, None]
    g = np.linspace(-1, 1, 6); c = g[R.integers(0, 6, (n, 3))]; j = R.integers(0, 3, n); c[np.arange(n), j] = R.uniform(-1, 1, n); out["cube"] = c + R.normal(0, .004, (n, 3))
    r = np.where(w < .6, (np.floor(u * 22) + 1) / 22, np.sqrt(u)); out["disc"] = np.stack([r * np.cos(th), .05 * np.sin(r * 14) * np.ones(n), r * np.sin(th)], 1) + R.normal(0, .004, (n, 3))
    # a standing figure, drawn once and scattered
    im = Image.new("L", (400, 800)); D = ImageDraw.Draw(im); D.ellipse([168, 30, 232, 112], fill=255); D.polygon([(186, 105), (214, 105), (218, 134), (268, 152), (276, 200), (256, 330), (258, 420), (142, 420), (144, 330), (124, 200), (132, 152), (182, 134)], fill=230)
    for sg in (-1, 1): D.line([(200 + sg * 66, 168), (200 + sg * 84, 290), (200 + sg * 78, 415)], fill=200, width=25, joint="curve"); D.line([(200 + sg * 31, 405), (200 + sg * 33, 590), (200 + sg * 35, 765)], fill=215, width=45); D.ellipse([200 + sg * 36 - 24, 748, 200 + sg * 36 + 24, 782], fill=200)
    A = np.asarray(im, float) / 255; soft = gaussian_filter(A, 5); edge = np.clip(1 - np.abs(soft - .5) * 2.4, 0, 1); M = (A > .1) * .28 + edge * 1.3; k = R.choice(M.size, n, p=(M / M.sum()).ravel()); yy, xx = np.divmod(k, 400); depth = .13 * np.sqrt(np.clip(soft.ravel()[k], 0, 1))
    out["figure"] = np.stack([(xx + R.random(n) - 200) / 400, (yy + R.random(n) - 400) / 400, depth * R.choice([-1, 1], n)], 1)
    return {k: v.astype(np.float32) for k, v in out.items()}


CLOUD = clouds()


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True, inline="always")
def flow(x, y, t):
    s = np.sin(y * .0153 - x * .006 - t * 1.3); q = np.sin(y * .031 + x * .019 + t * 2.1)
    return np.sin(y * .0071 + t * .9) + .7 * s + .45 * q, np.sin(x * .0083 - t * .8) + .27 * s - .27 * q + .5 * np.sin(x * .017 + t * 1.6)


@nb.njit(fastmath=True, parallel=True)
def step_dust(x, v, cl, free, t, curl, drag, form, grav, wake, cx, cy, cvx, cvy, size, ax_, ay_, spec, sw):
    ca, sa, cb, sb = np.cos(ax_), np.sin(ax_), np.cos(ay_), np.sin(ay_)
    for i in nb.prange(len(x)):
        fx, fy = flow(x[i, 0], x[i, 1], t); ax, ay = curl * fx, curl * fy + grav * .3
        if form > 0 and free[i] <= 0:
            X, Y, Z = cl[i, 0], cl[i, 1], cl[i, 2]; b = min(max((Y + 1) * 7.5, 0.), 14.99); j = int(b); g = 1 + sw * (spec[j] * (1 - b + j) + spec[j + 1] * (b - j) - .7) * .5     # each latitude is a frequency
            X, Z = X * cb + Z * sb, Z * cb - X * sb; Y, Z = Y * ca - Z * sa, Y * sa + Z * ca; f = size / (1 + .28 * Z)
            ax += form * (CX + X * f * g - x[i, 0]); ay += form * (CY + Y * f * (.75 + .25 * g) - x[i, 1])
        if wake > 0: dx, dy = x[i, 0] - cx, x[i, 1] - cy; g = wake * np.exp(-(dx * dx + dy * dy) / 9000.) * .18; ax += g * cvx - g * dx * .05; ay += g * cvy - g * dy * .05
        v[i, 0] = (v[i, 0] + ax) * drag; v[i, 1] = (v[i, 1] + ay) * drag; x[i, 0] += v[i, 0]; x[i, 1] += v[i, 1]
        if free[i] > 0: free[i] -= 1


@nb.njit(fastmath=True, parallel=True)
def step_threads(x, v, age, life, t, curl):
    for i in nb.prange(len(x)):
        if age[i] < life[i]: fx, fy = flow(x[i, 0], x[i, 1], t); x[i, 0] += v[i, 0] + curl * 1.6 * fx; x[i, 1] += v[i, 1] + curl * 1.6 * fy; v[i, 0] *= .975; v[i, 1] *= .975; age[i] += 1


@nb.njit(fastmath=True, inline="always")
def put(b, x, y, w):
    ix, iy = int(np.floor(x)), int(np.floor(y))
    if 0 <= ix < W - 1 and 0 <= iy < FH - 1: a, c = x - ix, y - iy; b[iy, ix] += w * (1 - a) * (1 - c); b[iy, ix + 1] += w * a * (1 - c); b[iy + 1, ix] += w * (1 - a) * c; b[iy + 1, ix + 1] += w * a * c


@nb.njit(fastmath=True)
def expose(trail, dx, dv, dw, dust, tx, tage, tlife, tw, keep, lo):
    b = np.zeros((FH, W), np.float32)
    for i in range(len(dx)):
        for s in range(4): put(b, dx[i, 0] - dv[i, 0] * s * .25, dx[i, 1] - dv[i, 1] * s * .25, dw[i] * dust * .25)
    for i in range(len(tx)):
        if tage[i] < tlife[i]: q = tage[i] / tlife[i]; put(b, tx[i, 0], tx[i, 1], tw[i] * ((1 - q) ** 1.5 + 3.5 * np.exp(-tage[i] * .4)))
    g = (1 - keep) * 1.7
    for y in range(FH):
        for x in range(W): trail[y, x] = trail[y, x] * keep + b[y, x] * g; lo[y // 4, x // 4] += trail[y, x] / 16


@nb.njit(fastmath=True)
def develop(trail, glow, out, E, grain, gx, gy, cx, cy, lamp):
    gh, gw = glow.shape; n = len(grain)
    for y in range(FH):
        fy = min(max((y - 1.5) / 4, 0.), gh - 1.001); j = int(fy); b = fy - j; edge = min((FH - y) / 60, 1.) ** .7
        for x in range(W):
            fx = min(max((x - 1.5) / 4, 0.), gw - 1.001); i = int(fx); a = fx - i; L = trail[y, x] * .85 + (glow[j, i] * (1 - a) + glow[j, i + 1] * a) * (1 - b) + (glow[j + 1, i] * (1 - a) + glow[j + 1, i + 1] * a) * b
            d = (x - cx) ** 2 + (y - cy) ** 2; h = lamp * (1.3 * np.exp(-d / 40) + .40 * np.exp(-d / 700) + .12 * np.exp(-d / 14000)) if d < 90000 else 0.
            out[y, x] = int(min(max((1 - np.exp(-L * 1.2 * E) + h * min(E, 1.) + grain[(y + gy) % n, (x + gx) % n]), 0.), 1.) ** .92 * edge * 255)


# ------------------------------------------------------------ world
class World:
    """`p` in scenes.py: the song's voices, physical constants, and a few verbs."""
    BASE = dict(curl=.15, drag=.95, dust=1., emit=0, wake=0., pull=0., spin=0., twist=.2, width=8., hcurl=.2, hdrag=1., gravity=0., form=0., spec=0., shed=0, expose=1.)

    def __init__(s):
        s.x = np.stack([rng.normal(CX, 260, ND), rng.normal(CY, 230, ND)], 1).astype(np.float32); s.v = np.zeros((ND, 2), np.float32); s.free = np.zeros(ND, np.int32); s.free[rng.random(ND) < .07] = 10 ** 8; s.dw = (rng.gamma(1.2, .8, ND) * .30).astype(np.float32)
        s.tx = np.zeros((NF, 2), np.float32); s.tv = np.zeros((NF, 2), np.float32); s.age = np.ones(NF, np.float32); s.life = np.zeros(NF, np.float32); s.tw = np.zeros(NF, np.float32); s.ptr = 0
        s.hx = np.zeros((NH, 2)); s.hv = np.zeros((NH, 2)); s.hage = np.full(NH, 9999.); s.hlife = np.zeros(NH); s.hph = rng.random(NH) * 6.28; s.hsp = np.zeros(NH); s.hrad = rng.uniform(.35, 1.25, NH); s.hid = np.zeros(NH, int); s.hline = np.zeros(NH, int)
        s.hw = rng.choice([.08, .3, .5, .75, 1.], NH, p=[.25, .25, .22, .18, .10]); s.htw = rng.uniform(.35, .8, NH); s.c = np.array([CX, CY]); s.cv = np.zeros(2); s.n = 0; s.log = []; s.m = np.zeros((1, 2)); s.mr = 200.; s.frame = 0; s.lt = 0.; s.cloud = "cell"; s.size = 250.; s.rot = (0., 0.)
        s.fired = (0, -9.); s.ptrs = dict(kick=0, snap=0, tone=0); s.count = dict(kick=0, snap=0, tone=0); s.hist = []; s.path = []; s.on = np.zeros(0, int); s.force = 0.; s.flash = 0.

    # verbs -------------------------------------------------------
    def mark(s):                                                             # remember which line of scenes.py just acted; the first (kicks) wins
        if s.fired[1] < s.t - .1 or (s.first and s.fired[1] < s.t): s.fired = (sys._getframe(2).f_lineno, s.t)
    def light(s, x, y): q = s.c + (np.array([x, y], float) - s.c) * (.12 + .88 * min(s.lt / 1.5, 1) ** 2); s.cv = q - s.c; s.c = q
    def once(s, a): return s.prev < a <= s.lt or (a == 0 and s.first)
    def every(s, dt): return int(s.lt / dt + 1e-6) != int(s.prev / dt + 1e-6) or s.first
    def hit(s, kind): s.force = s.now.get(kind, 0.); return kind in s.now
    def shape(s, name, size): s.cloud = name; s.size += (size - s.size) * .25
    def turn(s, a, b): s.rot = (a, b)
    def masses(s, n, radius, rate): a = np.arange(n) * TAU / n + s.t * rate; s.m = np.stack([CX + 230 * np.cos(a), CY + 250 * np.sin(a + .5)], 1); s.mr = radius
    def launch(s, n, speed, spread):
        s.mark(); f = .75 + .5 * s.force if s.force else 1.
        for j, i in enumerate(np.argsort(-(s.hage - s.hlife))[:n]):
            a = TAU * j / n + rng.normal(0, .04) if n > 40 else (j % 2) * np.pi + rng.uniform(-spread, spread) * (.5 if spread > 3 else .45); sp = speed * f * rng.uniform(.55, 1.15)
            s.hx[i] = s.c; s.hv[i] = np.array([np.cos(a), np.sin(a)]) * sp; s.hsp[i] = sp; s.hage[i] = 0; s.hlife[i] = rng.uniform(40, 85); s.n = s.n % 999 + 1; s.hid[i] = s.n; s.hline[i] = s.fired[0]
    def ring(s, count, speed):
        s.mark(); m = 5200
        for k in range(count): a = rng.random(m) * TAU; wob = 1 + .07 * np.sin(a * 3 + k) + .04 * np.sin(a * 5 - k * 2); u = np.stack([np.cos(a), np.sin(a) * .96], 1); s.add(s.c + u * 4, u * (speed * (1 - .085 * k) * wob)[:, None], 40, .45 if k else .85)
    def burst(s, speed):
        s.mark(); a = rng.random(ND) * TAU; r = speed * rng.random(ND) ** .6; r = r * (1 + .32 * np.sin(a * 7 + 3 * np.sin(r * .5)) * np.sin(r * .8)); s.x[:] = s.c + rng.normal(0, 6, (ND, 2)); s.v[:] = np.stack([np.cos(a), np.sin(a)], 1) * r[:, None]; s.flash = 1.6
    def scatter(s, power):
        s.mark(); i = np.flatnonzero(rng.random(ND) < .30); d = s.x[i] - s.c; d /= np.linalg.norm(d, axis=1, keepdims=True) + 20; s.v[i] += d * (rng.gamma(2, .5, len(i)) * power)[:, None]; s.free[i] = np.maximum(s.free[i], rng.integers(2, 12, len(i)))

    # machinery ---------------------------------------------------
    def add(s, x, v, life, w): k = np.arange(s.ptr, s.ptr + len(x)) % NF; s.ptr = (s.ptr + len(x)) % NF; s.tx[k] = x; s.tv[k] = v; s.age[k] = 0; s.life[k] = life; s.tw[k] = w
    def step(s, f):
        t = f / FPS; s.name, t0 = [(g.__name__, a) for a, g in scenes.TIMELINE if a <= t + 1e-6][-1]; lt = t - t0; s.first = lt < 1 / FPS - 1e-6; s.prev = -1 / FPS if s.first else s.lt; s.t, s.lt = t, lt
        for k, v in s.BASE.items(): setattr(s, k, v)
        for k in ("kick", "snap", "tone", "bass", "pad"): setattr(s, k, at(k, t))
        s.now = {}
        for k, e in S["ev"].items():
            while s.ptrs[k] < len(e) and e[s.ptrs[k]][0] <= t + .5 / FPS: a, q = e[s.ptrs[k]]; s.ptrs[k] += 1; s.count[k] += 1; s.now[k] = q; s.log = (s.log + [(k, s.count[k], a, q)])[-28:]
        sp = np.array([np.interp(t, S["T"], q) for q in S["spec"]]); s.bands = sp; s.flash *= .8; getattr(scenes, s.name)(s, lt); s.force = 0.
        if s.emit: i = rng.integers(0, ND, int(s.emit)); s.x[i] = s.c - s.cv * rng.random((len(i), 1)) + rng.normal(0, 3, (len(i), 2)); s.v[i] = s.cv * .25 + rng.normal(0, 1.5, (len(i), 2))
        if s.shed: i = rng.integers(0, ND, int(s.shed)); s.free[i] = np.maximum(s.free[i], 45); s.v[i] += rng.normal(0, 1.8, (len(i), 2)) - [0, 1.5]
        step_dust(s.x, s.v, CLOUD[s.cloud], s.free, t, s.curl, s.drag, s.form, s.gravity, s.wake, *s.c, *s.cv, s.size, *s.rot, sp, s.spec)
        o = np.flatnonzero((np.abs(s.x[:, 0] - 540) > 640) | (np.abs(s.x[:, 1] - 590) > 690)); o = o[rng.random(len(o)) < .12]; s.x[o] = np.stack([rng.normal(CX, 260, len(o)), rng.normal(CY, 230, len(o))], 1); s.v[o] = 0
        step_threads(s.tx, s.tv, s.age, s.life, t, s.curl); s.heads(t); s.hist = (s.hist + [(s.kick, s.pad, len(s.on))])[-61:]; s.path = (s.path + [tuple(s.c)])[-50:]; s.frame += 1
    def heads(s, t):
        s.on = on = np.flatnonzero(s.hage < s.hlife)
        if not len(on): return
        x, v = s.hx[on], s.hv[on]; x0, v0 = x.copy(), v.copy(); v = v + np.stack(flow.py_func(x[:, 0], x[:, 1], t), 1) * s.hcurl
        if s.pull: q = s.m[on % len(s.m)] - x; r = np.linalg.norm(q, axis=1, keepdims=True) + 1; q /= r; v = v + q * s.pull * np.clip((r - s.mr * s.hrad[on][:, None]) / 90, -1, 1.6) + np.stack([-q[:, 1], q[:, 0]], 1) * s.spin * .8
        v[:, 1] += s.gravity; v = v * s.hdrag if s.hdrag < 1 else v * (.85 + .15 * s.hsp[on] / (np.linalg.norm(v, axis=1) + 1e-6))[:, None]
        x = x + v; s.hx[on], s.hv[on] = x, v; s.hage[on] += 1; m = 54; u = (np.arange(m) + rng.random(m)) / m; L = np.linalg.norm(v, axis=1) + 1e-6; nrm = np.stack([-v[:, 1], v[:, 0]], 1) / L[:, None]; tw = L * s.twist * s.htw[on]; ph = s.hph[on][:, None] + u[None] * tw[:, None]; s.hph[on] += tw; U = u[None, :, None]
        mid = x0[:, None] + (x - x0)[:, None] * U + (v - v0)[:, None] * (U * U - U) * .5
        for sg in (-1, 1): o = sg * np.sin(ph) * s.width * s.hw[on][:, None] * np.minimum(s.hage[on] / 10, 1)[:, None]; X = mid + nrm[:, None] * o[..., None] + rng.normal(0, .35, mid.shape); V = nrm[:, None] * (o * .07)[..., None] + v[:, None] * .03; s.add(X.reshape(-1, 2), V.reshape(-1, 2), rng.uniform(34, 74, len(on) * m), .42)
        s.hage[on[(np.abs(x[:, 0] - 540) > 700) | (np.abs(x[:, 1] - 590) > 760)]] = 9999


# ------------------------------------------------------------ light
GRAIN = np.random.default_rng(1).normal(0, .010, (512, 512)).astype(np.float32)
KEEP = dict(idle=.8, veil=.74, cell=.45, helix=.4, orbit=.45, figure=.5, many=.3, stabs=.4, home=.8)


class Lens:
    def __init__(s): s.trail = np.zeros((FH, W), np.float32); s.out = np.zeros((FH, W), np.uint8)
    def __call__(s, w):
        lo = np.zeros((FH // 4, W // 4), np.float32); expose(s.trail, w.x, w.v, w.dw, w.dust, w.tx, w.age, w.life, w.tw, KEEP.get(w.name, .5), lo); glow = sum(gaussian_filter(lo, r) * a for r, a in ((1.5, .24), (6, .20), (22, .22))).astype(np.float32)
        E = w.expose * (1 + w.flash) / (1 + 1.6 * max(float(lo.mean()) - .25, 0)) * (.92 + .2 * w.kick); lamp = min(1, w.t * .7) * (.8 + .9 * w.kick) * np.clip((DUR - .3 - w.t) / 1.2, 0, 1); develop(s.trail, glow, s.out, E, GRAIN, w.frame * 73 % 512, w.frame * 151 % 512, *w.c, lamp); return s.out


# ------------------------------------------------------------ hud
def font(sz):
    for f in ("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default(sz)
F17, F13, F12 = font(17), font(14), font(12); CW = F17.getlength("0"); SRC = {}; HUB, ROW, TOP = 668, 31, 1212
for _, fn in scenes.TIMELINE: ls, n0 = inspect.getsourcelines(fn); SRC[fn.__name__] = [(n0 + i, l.rstrip()) for i, l in enumerate(ls) if l.strip()]
_a = np.clip((260 - np.arange(260)) / 90, 0, 1)[None] * np.clip((720 - np.arange(720)) / 80, 0, 1)[:, None]; SHADE = 1 - .62 * _a     # keeps the readouts legible in front of bright light
ALL = [x for _, fn in scenes.TIMELINE for x in SRC[fn.__name__]]


def hud(field, w):
    t, lt = w.t, w.lt; full = np.zeros((H, W), np.uint8); full[:FH] = field; full[:720, :260] = (full[:720, :260] * SHADE).astype(np.uint8); im = Image.fromarray(full); ov = Image.new("L", (W, H)); d = ImageDraw.Draw(ov); g = lambda a: int(np.clip(a, 0, 1) * 255); y = 34; fade = np.clip(t / 1.5, 0, 1) * np.clip((DUR - .4 - t) / 1.5, 0, 1)
    def row(a, b, al):
        nonlocal y; d.text((32, y), a, g(al), F13); d.text((112, y), b, g(al), F13); y += 22
    row("time", f"{int(t // 60)}:{t % 60:05.2f}", .9); row("bar", f"{int(t / 1.5) + 1:03d}.{int(t / .375) % 4 + 1}", .9); y += 14
    for k in ("kick", "snap", "tone", "bass", "pad"): v = getattr(w, k); row(k, f"{v:.2f}", .35 + .65 * min(v, 1)); d.rectangle([160, y - 14, 160 + 44 * min(v, 1.1), y - 11], fill=g(.35 + .6 * min(v, 1)))
    y += 14; row("heads", f"{len(w.on)}", .85); row("points", f"{int((w.age < w.life).sum())}", .85); y += 14
    for k in ("curl", "drag", "form", "spec", "pull", "width"): v = getattr(w, k); row(k, f"{v:.3f}", .85 if abs(v - w.BASE[k]) > 1e-9 else .28)
    y += 14
    for a, fn in scenes.TIMELINE: row(f"{a // 60}:{a % 60:02d}", fn.__name__, 1 if fn.__name__ == w.name else .26)
    # the code that is running; a sound lights the line it set off
    i0 = next(i for i, l in enumerate(ALL) if l is SRC[w.name][0]); n = len(SRC[w.name]); lines = ALL[i0:i0 + 22]; hot = np.exp(-(t - w.fired[1]) * 5) if t >= w.fired[1] else 0.; act = [i for i in range(min(n, 22)) if re.match(r"\s+p\.", lines[i][1])]; cur = act[int(lt / .75) % len(act)]; typed = lt * 700; ly = None
    if hot > .12: cur = next((i for i in range(min(n, 22)) if lines[i][0] == w.fired[0]), cur)
    for i, (no, l) in enumerate(lines):
        yy = TOP + i * ROW; shown = l
        if i < n: shown = l[:max(0, int(typed))]; typed -= len(l)
        d.text((32, yy + 3), f"{no:3d}", g(.3 if i < n else .11), F13); end = 92 + CW * len(shown); fired = lines[i][0] == w.fired[0] and hot > .12
        if i == cur and shown: q = .55 + .45 * hot if fired else .34; d.rectangle([84, yy - 3, end, yy + 24], fill=g(q)); d.text((88, yy), shown, 0, F17); ly = (end + 8, yy + 11)
        else: d.text((88, yy), shown, g((.92 if i < n else .17) * (.55 if "#" in l else 1)), F17)
        if i < n and shown != l and shown: d.rectangle([end, yy, end + 9, yy + 21], fill=g(.9))
        m = re.match(r"\s+p\.(\w+) = (.*[a-z(].*)", l)
        if m and i < n and shown == l: tx = f"{getattr(w, m[1]):.3f}"; e2 = end + 18 + F13.getlength(tx); d.rectangle([end + 10, yy, e2, yy + 21], fill=g(.62)); d.text((end + 14, yy + 1), tx, 0, F13); ly = (e2 + 8, yy + 11) if i == cur else ly
    if ly: d.line([ly, (HUB, ly[1]), (HUB, FH)], fill=g(.35 + .4 * hot), width=1)
    vis = [i for i in w.on if 0 < w.hx[i, 0] < W and 0 < w.hx[i, 1] < FH - 12]; vis.sort(key=lambda i: w.hage[i])
    for j, i in enumerate(vis[:80]):
        a, b = w.hx[i]; d.rectangle([a - 5, b - 5, a + 5, b + 5], outline=g(.75))
        if w.hage[i] < 16 and j < 14: d.line([(a, b + 5), (HUB, FH)], fill=g(.5 * (1 - w.hage[i] / 16)), width=1)
        if j % 5 == 0 and j < 30: d.text((a + 10, b - 18), f"thread({w.hid[i]:02d})", g(.6), F12)
    cx, cy = w.c; d.rectangle([cx - 16, cy - 16, cx + 16, cy + 16], outline=g(.8)); d.line([(cx, cy + 16), (HUB, FH)], fill=g(.32), width=1)
    for i, (k, c, a, q) in enumerate(w.log[::-1]): d.text((706, TOP + 27 * 24 - i * 24), f"{k}({c:03d})".ljust(11) + f"{int(a // 60)}:{a % 60:05.2f} {q:.2f}", g(max(.13, (.95 if k == 'kick' else .62) - i * .026)), F12)
    # instruments: stereo scope, waveform, voices, spectrum
    x0, x1 = 926, 1048; i = int(t * 44100); z = S["wav"][max(i - 1100, 0):i + 370]; d.rectangle([x0, TOP, x1, TOP + 120], outline=g(.18))
    if len(z) > 60: p = z[::2]; s = p.sum(1) * .5; q = (p[:, 0] - p[:, 1]); d.line([(987 + np.clip(b * 90, -58, 58), TOP + 60 - np.clip(a * 62, -58, 58)) for a, b in zip(s, q)], fill=g(.85), width=1); m = z.mean(1)[::12]; d.line([(x0 + 122 * j / len(m), TOP + 158 - 26 * v) for j, v in enumerate(m)], fill=g(.8), width=1)
    A = np.array(w.hist, float)
    for k, lab in enumerate(("kick", "pad", "heads")):
        y0 = TOP + 200 + k * 66; v = A[:, k] / (120 if k == 2 else 1.1); d.text((x0, y0 - 4), lab, g(.5), F12); d.text((x1, y0 - 4), f"{A[-1, k]:.0f}" if k == 2 else f"{A[-1, k]:.2f}", g(.9), F12, anchor="ra")
        if len(v) > 1: d.line([(x0 + 2 * j, y0 + 48 - 32 * min(q, 1)) for j, q in enumerate(v)], fill=g(.8), width=1)
    for j, v in enumerate(w.bands[::-1]): d.rectangle([x0, TOP + 416 + j * 16, x0 + 122 * min(v / 2.2, 1), TOP + 426 + j * 16], fill=g(.25 + .3 * min(v, 2)))
    a, b = np.asarray(im).astype(np.int32), np.asarray(ov).astype(np.int32); m = np.maximum(a, b); return (m * fade).astype(np.uint8)


# ------------------------------------------------------------ running it
def save(w, path):
    d = {k: v for k, v in w.__dict__.items()}; live = np.flatnonzero(w.age < w.life); d["_i"] = live
    for k in ("tx", "tv", "age", "life", "tw"): d[k] = d[k][live]
    pickle.dump((d, rng.bit_generator.state), open(path, "wb"), protocol=4)
def load(path):
    d, st = pickle.load(open(path, "rb")); w = World(); rng.bit_generator.state = st; i = d.pop("_i"); w.age[:] = 1; w.life[:] = 0
    for k in ("tx", "tv", "age", "life", "tw"): getattr(w, k)[i] = d.pop(k)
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
        lens = Lens(); os.makedirs(args.stills[0], exist_ok=True); want = {round(float(q) * FPS) for q in args.stills[1:]}; warm = {f - k for f in want for k in range(12)}
        for f in range(max(want) + 1):
            w.step(f)
            if f in warm: img = lens(w)
            if f in want: Image.fromarray(hud(img, w)).save(f"{args.stills[0]}/{f / FPS:07.2f}.png")
        return
    a0, b0 = round(args.start * FPS), round((args.end or DUR) * FPS); tmp = tempfile.mkdtemp(); step, warm = min(300, -((a0 - b0) // args.jobs)), 14; parts = [(f"{tmp}/{a:05d}.mp4", f"{tmp}/{a:05d}.pkl", a, min(a + step, b0)) for a in range(a0, b0, step)]; at_ = {max(p[2] - warm, 0): p[1] for p in parts}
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
