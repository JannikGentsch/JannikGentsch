#!/usr/bin/env python3
"""One plant, grown by one song. Every drum hit drives a branch, every note a bloom.

    pip install numpy scipy numba pillow            (ffmpeg on PATH)
    python growth.py song.mp3 out.mp4 [--start 84 --end 144] [--jobs 4]
    python growth.py song.mp3 --stills dir 10 60 110  (seconds)

The whole organism is computed first, each point with its moment of birth; a frame just
shows what has been born. SECTIONS is written for this song (160 BPM, changes every 12 s)."""
import argparse, os, subprocess, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument("song"); ap.add_argument("out", nargs="?", default="growth.mp4")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float); ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--stills", nargs="+"); ap.add_argument("--part", nargs=3)
args = ap.parse_args()
if args.jobs > 1: os.environ["NUMBA_NUM_THREADS"] = "1"
import numpy as np, numba as nb
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.signal import stft, find_peaks

W, H, FPS, HZ, TAU = 1080, 1920, 30, 200, 2 * np.pi
#           from speed zoom  habit       colour A          colour B           light
SECTIONS = [(0,   .22, 950, "sprout",  (.05, .75, .65), (.55, 1.0, .75), .9),    # a seed
            (12,  .30, 680, "fern",    (.15, .80, .35), (.95, .90, .35), 1.0),   # warm pads: ferns
            (36,  .32, 600, "tendril", (.20, .60, 1.0), (.75, .95, 1.0), .9),    # thin air: tendrils
            (48,  .50, 600, "branch",  (.50, .22, 1.0), (1.0, .45, .85), 1.0),   # first drums: branches
            (72,  .42, 440, "blossom", (1.0, .30, .50), (1.0, .78, .55), .95),   # pads: blossoms
            (96,  .85, 600, "coral",   (1.0, .13, .16), (1.0, .60, .12), 1.1),   # drop: coral
            (120, .85, 560, "coral",   (1.0, .35, .08), (1.0, .85, .25), 1.1),
            (144, .75, 500, "fern",    (.90, .15, .65), (.65, .45, 1.0), 1.05),  # pads return
            (168, .35, 270, "tendril", (.12, .30, .95), (.50, .75, 1.0), .85),   # breath: look back
            (180, 1.0, 560, "crystal", (.05, .70, 1.0), (.55, 1.0, .85), 1.15),  # second drop: crystal
            (204, 1.0, 500, "crystal", (.20, .95, .40), (1.0, .95, .30), 1.15),
            (228, .70, 400, "burst",   (1.0, .40, .25), (1.0, .85, .60), 1.05),  # stabs: dandelions
            (240, .20, 90,  "sprout",  (1.0, .80, .55), (1.0, .95, .85), 1.0)]
ST = np.array([s[0] for s in SECTIONS], float)


# ------------------------------------------------------------ listening
def listen(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    m = np.frombuffer(raw, np.float32); n = int(len(m) / 44100 * HZ); hop = 44100 // HZ
    f, _, Z = stft(m, 44100, nperseg=2048, noverlap=2048 - hop); P = np.abs(Z)[:, :n]
    def level(l, h): e = np.sqrt((P[(f >= l) & (f < h)] ** 2).sum(0)); return np.clip(e / np.percentile(e, 98), 0, 1.3)
    def onset(l, h):
        x = np.log1p(300 * P[(f >= l) & (f < h)]); d = np.r_[0, np.maximum(np.diff(gaussian_filter1d(x, 1, axis=1), axis=1), 0).mean(0)]
        d = np.clip(d - gaussian_filter1d(d, HZ * .3) * 1.15, 0, None); return np.clip(d / (np.percentile(d, 99.3) + 1e-9), 0, 1)
    def decay(d, tau):
        y = np.zeros(n); a = 0.; k = np.exp(-1 / HZ / tau)
        for i in range(n): a = max(a * k, d[i]); y[i] = a
        return gaussian_filter1d(y, 1.2)
    bass = gaussian_filter1d(level(25, 120), 3); on = dict(kick=onset(30, 130) * np.clip(bass * 2, 0, 1), snap=onset(2500, 14000), tone=onset(400, 2500))
    ev = []
    for k, o in on.items():
        p, _ = find_peaks(gaussian_filter1d(o, 1.5), height=.10, distance=int(HZ * .09)); ev += [(i / HZ, k, float(o[max(i - 3, 0):i + 4].max())) for i in p]
    return dict(T=np.arange(n) / HZ, bass=bass, pad=gaussian_filter1d(level(180, 1500), HZ * .25), kick=decay(on["kick"], .16), snap=decay(on["snap"], .09), events=sorted(ev), dur=len(m) / 44100)


S = listen(args.song); T, DUR = S["T"], S["dur"]; END = 240.4
at = lambda k, t: float(np.interp(t, T, S[k]))


# ------------------------------------------------------------ the path: an oval spiral, one turn after another
def path():
    v = np.array([s[1] for s in SECTIONS])[np.searchsorted(ST, T, "right") - 1]; v = gaussian_filter1d(v, HZ * .3) * (1 + .9 * (S["kick"] - gaussian_filter1d(S["kick"], HZ * .75))) * (T < END)
    s = np.cumsum(v) / HZ; th = np.linspace(0, TAU * 9, 60000); gap = 1.5; r = (.10 + gap * th / TAU) * (1 + .27 * np.cos(2 * th)); xy = np.stack([r * np.sin(th), -r * np.cos(th)], 1)
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]; hd = np.unwrap(np.arctan2(np.gradient(xy[:, 1]), np.gradient(xy[:, 0]))); room = gap * (1 + .27 * np.cos(2 * th)) * .62
    return s, L, xy, hd, np.minimum(room, r * .9 + .15)


SLEN, _L, _XY, _HD, _ROOM = path()
s_at = lambda t: np.interp(t, T, SLEN)
def on_stem(s): return np.stack([np.interp(s, _L, _XY[:, 0]), np.interp(s, _L, _XY[:, 1])], -1), np.interp(s, _L, _HD), np.interp(s, _L, _ROOM)


# ------------------------------------------------------------ habits: how a sound becomes a limb
class Plant:
    """Collects arcs (start, heading, curvature, length, birth, duration, width, mix, weight) and blooms."""
    def __init__(s): s.arc, s.pts, s.R = [], [], np.random.default_rng(4)
    def seg(s, p, a, k, L, t, d, w, mix, wt=1.):
        s.arc.append((*p, a, k, L, t, d, w, mix, wt)); b = a + k * L; m = a + k * L / 2; c = L * np.sinc(k * L / TAU); return (p[0] + np.cos(m) * c, p[1] + np.sin(m) * c), b

    def branch(s, p, a, L, t, d=5, w=.010, spread=.5, q=.13):
        k = s.R.normal(0, 1.1); p2, b = s.seg(p, a, k, L, t, q, w, 1 - d / 6)
        if d > 1:
            for sg in (-1, 1):
                if s.R.random() < .93: s.branch(p2, b + sg * spread * s.R.uniform(.6, 1.3), L * s.R.uniform(.62, .86), t + q, d - 1, w * .72, spread, q)
        elif s.R.random() < .5: s.dot(p2, .010, t + q)
    def coral(s, p, a, L, t, d=6):
        k = s.R.normal(0, 2.0); p2, b = s.seg(p, a, k, L, t, .09, .006 + .003 * d, .15 + .85 * (1 - d / 6))
        if d > 1:
            n = 3 if d == 5 else 2
            for i in range(n): s.coral(p2, b + (i - (n - 1) / 2) * s.R.uniform(.55, .95) + s.R.normal(0, .12), L * s.R.uniform(.60, .82), t + .09, d - 1)
        else: s.dot(p2, .013, t + .09)
    def crystal(s, p, a, L, t, d=3, side=(1, -1)):
        p2, _ = s.seg(p, a, 0, L, t, .16 * L / .3 + .05, .003 + .002 * d, 1 - d / 3.4)
        if d > 1:
            for f in ((.35, .6, .85) if d == 3 else (.45, .75)):
                q = (p[0] + np.cos(a) * L * f, p[1] + np.sin(a) * L * f)
                for sg in side: s.crystal(q, a + sg * TAU / 6, L * .46 * (1.25 - f * .7), t + .12 * f + .08, d - 1)
        if d == 3: s.dot(p2, .016, t + .3)
    def fern(s, p, a, L, t, sg):
        n = 11; q = p; b = a; d = 1.6 / n
        for i in range(n):
            f = i / n; q, b = s.seg(q, b, sg * (.6 + 9 * f ** 4) / L * .6, L / n, t + i * d, d, .007 * (1 - f) + .002, .15 + .4 * f)
            l = L * .36 * np.sin(np.pi * (f * .86 + .12)) ** .8
            for z in (-1, 1):
                e, c = s.seg(q, b + z * 1.05, -z * 1.6 / (l + .05) * .5, l, t + (i + 1) * d, .5, .0035, .5 + .5 * f)
                for g in np.linspace(.2, .9, 5):
                    m = (q[0] + (e[0] - q[0]) * g, q[1] + (e[1] - q[1]) * g)
                    for y in (-1, 1): s.seg(m, b + z * .8 + y * .75, 0, l * .20 * (1.15 - g), t + (i + 1) * d + g * .5, .25, .0015, .95, .8)
    def tendril(s, p, a, L, t, sg):
        q, b = p, a; n = 12
        for i in range(n): f = i / n; q, b = s.seg(q, b, sg * (.8 + 26 * f ** 2.4) * .45 / L, L * .15 * (1 - .45 * f), t + i * .13, .13, .005 * (1 - f) + .0015, f)
        s.dot(q, .014, t + n * .13)
    def leaf(s, p, a, L, t):
        for z in (-1, 1): s.seg(p, a + z * .62, -z * 1.24 / L, L, t, .9, .002, .7)
        s.seg(p, a, 0, L * .98, t, .8, .003, .3)
        for f in np.linspace(.12, .85, 9):
            for z in (-1, 1): s.seg((p[0] + np.cos(a) * L * f, p[1] + np.sin(a) * L * f), a + z * .75, -z * .8 / L, L * .30 * np.sin(np.pi * f) ** .8, t + f * .8, .4, .0015, .55 + .4 * f, .8)

    # blooms open: every point travels from the heart to its place
    def bloom(s, p, d, t, dur, mix, w): n = len(d); s.pts.append(np.c_[np.full(n, p[0]), np.full(n, p[1]), d, np.broadcast_to(t, n), np.full(n, dur), np.broadcast_to(mix, n), np.broadcast_to(w, n)])
    def dot(s, p, r, t): n = 42; a = s.R.random(n) * TAU; q = r * np.sqrt(s.R.random(n)); s.bloom(p, np.stack([q * np.cos(a), q * np.sin(a)], 1), t, .3, 1., .8)
    def flower(s, p, r, t, k=None):
        k = k or s.R.integers(5, 10); n = int(5200 * (r / .25) ** 1.3); a = s.R.random(n) * TAU; o = s.R.random() * TAU; v = np.floor(s.R.random(n) * 3) / 3; e = s.R.random(n); rim = np.abs(np.cos(k / 2 * (a + v * 1.1))) ** .55
        q = np.where(e < .45, 1, .25 + .75 * s.R.random(n) ** .6) * rim * (1 - .28 * v); a2 = np.where(e < .45, a, np.round(a * 26) / 26 + s.R.normal(0, .004, n))
        s.bloom(p, np.stack([np.cos(a2 + o), np.sin(a2 + o)], 1) * (q * r)[:, None], t + v * .35, 1.7, .15 + .6 * q, .75)
        m = 130; i = np.repeat(np.arange(m), 9); h = r * .20 * np.sqrt(i / m); g = i * 2.399963; s.bloom(p, np.stack([h * np.cos(g), h * np.sin(g)], 1) + s.R.normal(0, r * .006, (m * 9, 2)), t, .8, 1., 1.0)
    def dandelion(s, p, r, t, m=70):
        a = np.arange(m) * 2.399963; l = r * (.72 + .28 * s.R.random(m)); n = int(60 * r / .25) + 20; j = np.repeat(np.arange(m), n); u = s.R.random(m * n)
        s.bloom(p, np.stack([np.cos(a[j]), np.sin(a[j])], 1) * (l[j] * u)[:, None], t, .55, .2 + .6 * u, .55)
        j = np.repeat(np.arange(m), 26); b = s.R.random(len(j)) * TAU; q = r * .055 * s.R.random(len(j)) ** .5; s.bloom(p, np.stack([np.cos(a[j]) * l[j] + q * np.cos(b), np.sin(a[j]) * l[j] + q * np.sin(b)], 1), t, .55, 1., .8)

    def sample(s):
        A = np.array(s.arc); x, y, a, k, L, t, d, w, mix, wt = A.T; n = np.maximum((L * 620 * (.75 + 34 * w)).astype(int), 5); j = np.repeat(np.arange(len(A)), n); N = len(j); u = s.R.random(N); l = L[j] * u
        m = a[j] + k[j] * l / 2; c = l * np.sinc(k[j] * l / TAU); h = a[j] + k[j] * l; o = s.R.uniform(-1, 1, N); o = np.where(s.R.random(N) < .55, np.sign(o), o) * w[j] * (1 - .35 * u) + s.R.normal(0, .0011, N)
        P = np.c_[x[j] + np.cos(m) * c - np.sin(h) * o, y[j] + np.sin(m) * c + np.cos(h) * o, np.zeros((N, 2)), t[j] + d[j] * u, np.full(N, .01), mix[j], wt[j]]
        return np.vstack([P] + s.pts)


def grow():
    """Walk through the song once and let every event leave something behind."""
    g = Plant(); R = g.R; side = 1; last = {}; section = lambda t: SECTIONS[max(np.searchsorted(ST, t, "right") - 1, 0)]
    def root(t, sg, tilt=.95): p, h, room = on_stem(s_at(t)); return tuple(p), h + sg * tilt * R.uniform(.8, 1.15), float(room)
    beats = [(b, "beat", 1.) for b in np.arange(0, END, .75)]                 # the pads have no attack; the bar line sows for them
    for t, kind, x in sorted(S["events"] + beats):
        if t > END - .3: continue
        habit = section(t)[3]; k = (habit, kind)
        if t - last.get(k, -9) < {"kick": .16, "snap": .11, "tone": .20, "beat": 0}[kind]: continue
        last[k] = t; side = -side; p, a, room = root(t, side); n = int(round(t / .75)); bar = kind == "beat" and n % 2 == 0
        if habit == "sprout":
            if kind == "tone": g.leaf(p, a, room * (.45 + .4 * x), t); g.dot(p, .014, t)
            if bar and t < 12: g.tendril(p, a, room * .8, t, side)
        elif habit == "fern":
            if kind == "beat": g.fern(p, a, room * R.uniform(.85, 1.1), t, side)
            if kind == "kick" and t > 100: g.coral(p, a, room * .20, t, 5)
            if kind == "snap" and t > 100: g.tendril(p, a, room * .35, t, side)
        elif habit == "tendril":
            if kind == "beat": g.tendril(p, a, room * R.uniform(.9, 1.3), t, side)
            if kind == "tone": q, _ = g.seg(p, a, side * 1.5, room * .22, t, .2, .002, .6); g.dot(q, .016, t + .2)
            if bar and n % 4 == 0: q, _ = g.seg(p, a, 0, room * .55, t, .6, .003, .3); g.flower(q, room * .30, t + .5)
        elif habit == "branch":
            if kind == "kick": g.branch(p, a, room * .30, t, 6, .014)
            if kind == "snap": g.branch(p, a, room * .17, t, 4, .006)
            if bar: g.fern(p, a, room * .8, t, side)
        elif habit == "blossom":
            if kind == "beat": q, _ = g.seg(p, a, side * .8, room * .55, t, .7, .005, .2); g.flower(q, room * (.44 if bar else .27), t + .6)
            if kind == "beat": g.leaf(p, a + side * .7, room * .5, t + .1)
        elif habit == "coral":
            if kind == "kick": g.coral(p, a, room * (.24 + .06 * x), t, 6)
            if kind == "snap": g.branch(p, a, room * .16, t, 4, .005, .42, .07)
            if bar and n % 4 == 0: q, _ = g.seg(p, a - side * .3, 0, room * .6, t, .2, .005, .5); g.flower(q, room * .28, t + .2)
        elif habit == "crystal":
            if kind == "kick": g.crystal(p, h_snap(a), room * (.75 + .3 * x), t)
            if kind == "snap": g.crystal(p, h_snap(a), room * .34, t, 2)
            if kind == "tone": q, _ = g.seg(p, a, 0, room * .5, t, .1, .002, .7); g.dandelion(q, room * .13, t + .1, 26)
        elif habit == "burst":
            if kind == "kick": q, _ = g.seg(p, a, 0, room * .55, t, .15, .005, .3); g.dandelion(q, room * .42, t + .1)
            if kind == "snap": g.branch(p, a, room * .15, t, 4, .004, .5, .06)
    p, _, room = on_stem(s_at(END)); g.flower(tuple(p), .75, END - .4, 9); g.dandelion(tuple(p), .95, END - .2, 110); g.flower((0., 0.), .16, .2, 6)
    P = g.sample(); n = int(SLEN[-1] * 3000); s = R.random(n) * SLEN[-1]; q, h, _ = on_stem(s); st = R.integers(0, 6, n)   # the stem: six strands, twisted
    wd = .016 + .016 * np.clip(s / 30, 0, 1); o = np.sin(st / 6 * TAU + s * 9) * wd + R.normal(0, .0012, n); born = np.interp(s, SLEN + np.arange(len(T)) * 1e-9, T)
    P = np.vstack([P, np.c_[q, -np.sin(h) * o, np.cos(h) * o, born, np.full(n, 2.2), .5 + .5 * np.cos(st / 6 * TAU + s * 9), np.full(n, .8)]])
    P = P[np.argsort(P[:, 4])]; N = len(P); return np.c_[P, s_at(P[:, 4]), R.random(N)].astype(np.float32)      # .. 8 = stem length at birth, 9 = random


def h_snap(a): return np.round(a / (TAU / 12)) * TAU / 12


def cached():
    """The plant takes seconds to grow; parallel workers share it through a file."""
    f = os.environ.get("GROWTH_CACHE")
    if f and os.path.exists(f): return np.load(f, mmap_mode="r")
    P = grow()
    if f: np.save(f, P)
    return P


P = cached(); BORN = np.array(P[:, 4])


# ------------------------------------------------------------ light and camera
def _lut():
    t = np.arange(0, DUR + 1, .1); out = np.zeros((len(t), 2, 3))
    for c in (0, 1):
        K = np.array([s[4 + c] for s in SECTIONS])
        for i, q in enumerate(t): j = max(np.searchsorted(ST, q, "right") - 1, 0); m = np.clip((q - ST[j]) / 3, 0, 1); m = m * m * (3 - 2 * m); m = 1 if j in (0, 5, 9) else m; d = .5 + .5 * np.sin(q * .55); out[i, c] = K[max(j - 1, 0)] * (1 - m) + K[j] * m
    return out.astype(np.float32)


LUT = _lut()
def _camera():
    """Rides behind the growing tip, growth pointing up; leans back in the breath; at the end sees everything."""
    p, h, _ = on_stem(SLEN); kt = [0, 10, 14, 36, 48, 70, 76, 95.7, 97, 120, 144, 166, 171, 179.6, 181, 204, 227, 229, 242, DUR]; kz = [1100, 820, 680, 600, 600, 560, 440, 400, 610, 560, 500, 480, 270, 235, 570, 500, 450, 420, 77, 74]
    z = np.exp(gaussian_filter1d(np.interp(T, kt, np.log(kz)), HZ * .35)); w = np.interp(T, [0, 229, 242], [0, 0, 1]); w = w * w * (3 - 2 * w); wb = .30 * np.interp(T, [168, 173, 179.4, 181], [0, 1, 1, 0]); w = gaussian_filter1d(np.maximum(w, wb), HZ * .3)
    c = np.stack([gaussian_filter1d(p[:, i], HZ * .5, mode="nearest") for i in (0, 1)], 1); up = -np.pi / 2 - gaussian_filter1d(h, HZ * 3.0, mode="nearest"); goal = np.round(up[int(235 * HZ)] / np.pi) * np.pi; r = np.interp(T, [226, 242], [0, 1]); r = r * r * (3 - 2 * r)
    a = up * (1 - r) + goal * r; a = a + np.interp(T, [0, 14], [-.6, 0]); seen = p[T < END]; mid = (seen.min(0) + seen.max(0)) / 2; ww = np.clip((T - 220) * 9, 0, 1)[:, None]; return np.c_[c * (1 - w[:, None]) + mid * w[:, None] * ww, np.log(z), a, w]


CAM = _camera()
SP_R = np.random.default_rng(8); _sn = 26000; _st = np.sort(SP_R.choice(len(T), _sn, p=(lambda q: q / q.sum())(.06 + S["snap"] + .5 * S["bass"]))) / HZ                 # spores leave with the hats
_sp, _sh, _sr = on_stem(s_at(_st) - SP_R.random(_sn) * 1.2); SPORE = np.c_[_sp + SP_R.normal(0, .22, (_sn, 2)), SP_R.normal(0, .10, (_sn, 2)), _st, SP_R.uniform(2, 7, _sn), SP_R.random(_sn), SP_R.gamma(1.5, 1.6, _sn)].astype(np.float32)


@nb.njit(fastmath=True)
def draw(img, P, n, t, cx, cy, z, ca, sa, oy, mx, my, mz, lut, wave, wrate, tip, sway, hot, old, w0, snap, sid):
    H, W = img.shape[:2]
    for i in range(n):
        b = P[i, 4]; age = t - b
        if age < 0: continue
        x, y = P[i, 0] - cx, P[i, 1] - cy; X, Y = z * (ca * x - sa * y) + W / 2, z * (sa * x + ca * y) + oy; mg = 60 + z * .8
        if X < -mg or Y < -mg or X > W + mg or Y > H + mg: continue
        q = age / P[i, 5]; q = 1. if q >= 1 else 1 - (1 - q) ** 3                      # opening
        x += P[i, 2] * q; y += P[i, 3] * q
        x += sway * np.sin(P[i, 1] * 2.6 + t * 1.1 + P[i, 0]); y += sway * np.cos(P[i, 0] * 2.3 - t * .9 + P[i, 1])
        X, Y = z * (ca * x - sa * y) + W / 2, z * (sa * x + ca * y) + oy
        e = (tip - P[i, 8]) * wrate; j = int(e); f = e - j; k = wave[j] * (1 - f) + wave[j + 1] * f if 0 <= j < len(wave) - 1 else 0.   # each kick runs back down the plant
        g = P[i, 7] * w0 * (old + (1 - old) * np.exp(-age * .09)) * (1 + 1.5 * k); fresh = np.exp(-age * 5.) * hot; g *= 1 + 2.5 * fresh
        h = P[i, 9] * 977 + sid * .618034; h -= np.floor(h); wt = .55 * fresh
        if h < .025: g *= 1 + 8 * snap; wt = max(wt, .6 * snap)
        m = P[i, 6]; m = m * m * (3 - 2 * m); l = min(int(b * 10), len(lut) - 1)
        R, G, B = [(lut[l, 0, c] * (1 - m) + lut[l, 1, c] * m) * (1 - wt) + wt for c in range(3)]
        dx, dy = mx + (X - W / 2) * mz, my + (Y - oy) * mz; s = int(min(max(np.sqrt(dx * dx + dy * dy) / 2.2, 1.), 10.)); g /= s
        for r in range(s):
            u = (r + h) / s - .5; px, py = X + dx * u, Y + dy * u; ix, iy = int(np.floor(px)), int(np.floor(py))
            if ix < 0 or iy < 0 or ix >= W - 1 or iy >= H - 1: continue
            fx, fy = px - ix, py - iy
            for q4, yy, xx in ((g * (1 - fx) * (1 - fy), iy, ix), (g * fx * (1 - fy), iy, ix + 1), (g * (1 - fx) * fy, iy + 1, ix), (g * fx * fy, iy + 1, ix + 1)):
                img[yy, xx, 0] += q4 * R; img[yy, xx, 1] += q4 * G; img[yy, xx, 2] += q4 * B


@nb.njit(fastmath=True)
def shrink(img, lo):
    for Y in range(lo.shape[0]):
        for X in range(lo.shape[1]):
            for c in range(3):
                s = 0.
                for j in range(4):
                    for i in range(4): s += img[Y * 4 + j, X * 4 + i, c]
                lo[Y, X, c] = s / 16


@nb.njit(fastmath=True)
def develop(img, glow, out, E, fade, grain, gx, gy):
    H, W = img.shape[:2]; gh, gw = glow.shape[:2]; N = len(grain)
    for y in range(H):
        fy = min(max((y - 1.5) / 4, 0.), gh - 1.001); j = int(fy); b = fy - j
        for x in range(W):
            fx = min(max((x - 1.5) / 4, 0.), gw - 1.001); i = int(fx); a = fx - i; d = ((x - W / 2) / W) ** 2 + ((y - H / 2) / H) ** 2; vg = 1 - .75 * d; gr = grain[(y + gy) % N, (x + gx) % N]
            L0 = [(img[y, x, c] * .8 + (glow[j, i, c] * (1 - a) + glow[j, i + 1, c] * a) * (1 - b) + (glow[j + 1, i, c] * (1 - a) + glow[j + 1, i + 1, c] * a) * b) * E for c in range(3)]
            m = (L0[0] + L0[1] + L0[2]) / 3; hot = min(m * .14, .55)
            for c in range(3): out[y, x, c] = int(min(max(((1 - np.exp(-1.25 * (L0[c] * (1 - hot) + m * hot))) ** .88 * vg + gr) * fade, 0.), 1.) * 255)


GRAIN = np.random.default_rng(3).normal(0, .006, (512, 512)).astype(np.float32); OY = H * .36
img = np.zeros((H, W, 3), np.float32); lo = np.zeros((H // 4, W // 4, 3), np.float32); out = np.zeros((H, W, 3), np.uint8); _y, _x = np.mgrid[:H // 4, :W // 4] * 4. + 2


TIP = np.random.default_rng(2).normal(0, 1, (900, 2))


def frame(t):
    img[:] = 0; cam = lambda q: np.array([np.interp(q, T, CAM[:, i]) for i in range(5)]); cx, cy, lz, a, w = cam(t); q0, q1 = cam(t - .22 / FPS), cam(t + .22 / FPS); kick, bass, pad, snap = (at(k, t) for k in ("kick", "bass", "pad", "snap"))
    z = np.exp(lz) * (1 + .018 * kick * (1 - w)); ca, sa = np.cos(a), np.sin(a); d = (q0 - q1)[:2]; mx, my = z * (ca * d[0] - sa * d[1]), z * (sa * d[0] + ca * d[1]); oy = OY * (1 - w) + H * .5 * w; tip = float(s_at(t))
    rate = 5 + 25 * w; ts = t - np.arange(200) * .02; wave = np.interp(ts, T, S["kick"], left=0).astype(np.float32); light = np.interp(t, ST, [s[6] for s in SECTIONS]); old = .42 + .50 * w
    w0 = 1.9 * light * (z / 560) ** 1.15 * (.80 + .35 * bass + .15 * pad); n = int(np.searchsorted(BORN, t)); sid = int(t / .1875)
    draw(img, P, n, t, cx, cy, z, ca, sa, oy, mx, my, q1[2] - q0[2], LUT, wave, 50 / rate, tip, .006 + .010 * bass, 1., old, w0, snap, sid)
    i0, i1 = np.searchsorted(SPORE[:, 4], [t - 7, t]); Q = SPORE[i0:i1]; age = t - Q[:, 4]; ok = age < Q[:, 5]; Q, age = Q[ok].copy(), age[ok]                           # spores drift
    if len(Q):
        l = age / Q[:, 5]; Q[:, :2] += Q[:, 2:4] * age[:, None] + .05 * np.stack([np.sin(age * 1.3 + Q[:, 6] * 40), np.cos(age * 1.1 + Q[:, 6] * 30)], 1); D = np.zeros((len(Q), 10), np.float32)
        D[:, :2] = Q[:, :2]; D[:, 4] = Q[:, 4]; D[:, 5] = .01; D[:, 6] = Q[:, 6]; D[:, 7] = Q[:, 7] * np.sin(np.pi * l) * 1.6; D[:, 8] = -99; D[:, 9] = Q[:, 6]
        for ox, oy2 in ((0, 0), (1.2, 0), (0, 1.2)): draw(img, D, len(D), t, cx - ox / z, cy - oy2 / z, z, ca, sa, oy, mx, my, 0., LUT, wave, 1., 0., 0., 0., 1., .62 * light * max(z / 560, .35), snap, sid)
    bud = np.zeros((900, 10), np.float32); bp, _, _ = on_stem(s_at(min(t, END))); g = TIP * (.010 + .010 * kick) * (560 / z) ** .5; bud[:, :2] = bp + g; bud[:, 4] = t - .02; bud[:, 5] = .01; bud[:, 6] = .9; bud[:, 7] = .5 + .8 * kick; bud[:, 8] = -99
    draw(img, bud, 900, t, cx, cy, z, ca, sa, oy, mx, my, 0., LUT, wave, 1., 0., 0., .7, 1., .9 * min(t, 1), 0., sid)                          # the bud: where the song is right now
    shrink(img, lo); half = lo[::2, ::2]
    glow = np.stack([gaussian_filter(lo[..., c], 1.6) * .28 + gaussian_filter(lo[..., c], 7, truncate=3) * .28 for c in range(3)], -1); g2 = np.stack([gaussian_filter(half[..., c], 24, truncate=2.5) for c in range(3)], -1)
    glow = glow + np.repeat(np.repeat(g2, 2, 0), 2, 1)[:lo.shape[0], :lo.shape[1]] * (.50 + .35 * pad)
    # mist: the colour of now around the tip, fading into the colour of what came before
    r = np.hypot(_x - W / 2, (_y - oy) * .8); U, V = _x - W / 2, _y - oy; m = .6 + .28 * np.sin(U * .0045 + V * .0021 - .31 * t) * np.cos(V * .0036 - .17 * t) + .22 * np.sin(U * -.003 + V * .0058 + .23 * t); k = np.clip(r / 950, 0, 1)[..., None]; c0, c1 = (LUT[int(max(t - q, 0) * 10)].mean(0) for q in (0, 16))
    glow = (glow + (c0 * (1 - k) + c1 * k) * (np.clip(m, .1, None) * np.exp(-r / 900))[..., None] * .26 * light * (.4 + .6 * bass + .5 * pad + .2 * kick) * min(t / 5, 1)).astype(np.float32)
    flash = sum(.9 * np.exp(-(t - d) * 3.2) for d in (96, 180) if t >= d); E = (1 + flash) / (1 + 1.5 * max(float(lo.mean()) - .38, 0)) * (.95 + .12 * kick); q = int(t * FPS + .5)
    develop(img, glow, out, E, np.clip(t / 1.0, 0, 1) * np.clip((DUR - .15 - t) / 1.6, 0, 1), GRAIN, q * 73 % 512, q * 151 % 512); return out


# ------------------------------------------------------------ output
def encode(path, a, b):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                           "-maxrate", "9M", "-bufsize", "18M", "-threads", "2", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b): ff.stdin.write(frame(f / FPS).tobytes())
    ff.stdin.close(); print(os.path.basename(path), "done", flush=True); sys.exit(ff.wait())


def main():
    if args.part: encode(args.part[0], int(args.part[1]), int(args.part[2]))
    if args.stills:
        from PIL import Image
        os.makedirs(args.stills[0], exist_ok=True)
        for s in args.stills[1:]: Image.fromarray(frame(float(s))).save(f"{args.stills[0]}/{float(s):07.2f}.png")
        return
    a, b = round(args.start * FPS), round((args.end or DUR) * FPS); tmp = tempfile.mkdtemp(); step = min(300, -((a - b) // args.jobs)); parts = [(f"{tmp}/{i:04d}.mp4", i, min(i + step, b)) for i in range(a, b, step)]; todo = parts[:]; run = []
    env = dict(os.environ, GROWTH_CACHE=f"{tmp}/plant.npy"); np.save(f"{tmp}/plant.npy", P)
    while todo or run:
        while todo and len(run) < args.jobs: p = todo.pop(0); run.append(subprocess.Popen([sys.executable, __file__, args.song, "--part", p[0], str(p[1]), str(p[2])], env=env))
        if run.pop(0).wait(): sys.exit("segment failed")
    open(f"{tmp}/list", "w").write("".join(f"file '{p[0]}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list", "-ss", str(a / FPS), "-i", args.song, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-t", str((b - a) / FPS), "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__": main()
