#!/usr/bin/env python3
"""A flight through a song. The land is its spectrogram; the horizon is its future.

    pip install numpy scipy numba pillow            (ffmpeg on PATH)
    python terrain.py song.mp3 out.mp4 [--start 84 --end 144] [--jobs 4]
    python terrain.py song.mp3 --stills dir 10 60 110  (seconds)

Across: frequency, treble in the valley, bass in the walls; left and right channel on their own side.
Ahead: time. Land that has not sounded yet lies low and dark, and rises when its moment comes.
SECTIONS is written for this song (160 BPM, changes every 12 s)."""
import argparse, os, subprocess, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument("song"); ap.add_argument("out", nargs="?", default="terrain.mp4")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float); ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--stills", nargs="+"); ap.add_argument("--part", nargs=3)
args = ap.parse_args()
if args.jobs > 1: os.environ["NUMBA_NUM_THREADS"] = "1"
import numpy as np, numba as nb
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter1d
from scipy.signal import stft

W, H, FPS, HZ = 1080, 1920, 30, 200
ROW, BANDS, WIDE, NOW, FAR, F = 60 / 160 / 4, 128, 2.0, 3.0, 46., 900.     # a ridge every 16th note; half width; distance of "now"; view; focal px
#           from speed cam.h pitch  low colour         high colour        light
SECTIONS = [(0,   1.0, .95,   0,  (.10, .20, .75), (.25, .80, 1.0), .8),     # before dawn
            (12,  1.1, 1.15,  0,  (.10, .45, .55), (1.0, .75, .45), .95),    # pads: first light
            (36,  1.1, .85,   0,  (.15, .40, .90), (.80, .95, 1.0), .85),    # thin air
            (48,  1.5, 1.15,  0,  (.35, .12, .95), (1.0, .45, .85), 1.0),    # first drums
            (72,  1.2, 1.5,  60,  (.05, .50, .45), (.75, 1.0, .50), .9),     # pads: the drop is already on the horizon
            (96,  2.2, 1.45,  0,  (.95, .08, .12), (1.0, .65, .15), 1.1),    # first drop: fire
            (120, 2.2, 1.6,  20,  (1.0, .10, .45), (1.0, .70, .35), 1.1),
            (144, 2.0, 1.9,  40,  (.55, .12, .95), (.30, .90, 1.0), 1.05),   # pads return
            (168, 1.1, 3.6, 260,  (.08, .18, .80), (.55, .75, 1.0), .85),    # breath: climb, look ahead
            (180, 2.7, 1.45,  0,  (.05, .45, 1.0), (.90, .35, 1.0), 1.15),   # second drop: electric
            (204, 2.7, 1.65,  20,  (.05, .75, .45), (1.0, .90, .25), 1.15),
            (228, 2.0, 1.4,   0,  (1.0, .25, .20), (1.0, .75, .50), 1.0),    # stabs
            (240, 1.0, 1.1,   0,  (.12, .20, .70), (.80, .90, 1.0), .8)]     # into the dark sun
ST = np.array([s[0] for s in SECTIONS], float)


# ------------------------------------------------------------ listening
def listen(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    st = np.frombuffer(raw, np.float32).reshape(-1, 2); m = st.mean(1); n = int(len(m) / 44100 * HZ); hop = 44100 // HZ
    f, _, Z = stft(m, 44100, nperseg=2048, noverlap=2048 - hop); P = np.abs(Z)[:, :n]
    def level(l, h): e = np.sqrt((P[(f >= l) & (f < h)] ** 2).sum(0)); return np.clip(e / np.percentile(e, 98), 0, 1.3)
    def hits(l, h, tau):
        x = np.log1p(300 * P[(f >= l) & (f < h)]); d = np.r_[0, np.maximum(np.diff(gaussian_filter1d(x, 1, axis=1), axis=1), 0).mean(0)]
        d = np.clip(d - gaussian_filter1d(d, HZ * .3) * 1.15, 0, None); d = np.clip(d / (np.percentile(d, 99.3) + 1e-9), 0, 1); y = np.zeros(n); a = 0.; k = np.exp(-1 / HZ / tau)
        for i in range(n): a = max(a * k, d[i]); y[i] = a
        return gaussian_filter1d(y, 1.2)
    bass = gaussian_filter1d(level(25, 120), 3); edges = np.geomspace(60, 12000, 17); spec = np.stack([level(a, b) for a, b in zip(edges[:-1], edges[1:])]); spec /= gaussian_filter1d(spec, HZ * 3, axis=1) + .12
    # the land: one row per 16th note, both channels, 32 Hz .. 11 kHz
    fz = np.geomspace(11000, 32, BANDS); rows = int(len(m) / 44100 / ROW) + 1; land = []
    for c in (0, 1):
        g, t, Y = stft(st[:, c], 44100, nperseg=8192, noverlap=8192 - 1024); Y = np.abs(Y); lo = np.sqrt(fz * np.r_[fz[1:], fz[-1] * .955]); i0 = np.searchsorted(g, lo); i1 = np.maximum(np.searchsorted(g, fz * 1.024), i0 + 1)
        E = np.stack([Y[a:b].max(0) for a, b in zip(i0, i1)]) * (fz[:, None] / 300) ** .42; E = gaussian_filter1d(E, .8, axis=0); tr = (np.arange(rows) + .5) * ROW
        land.append(np.stack([np.interp(tr, t, maximum_filter1d(e, 3)) for e in E]))
    land = np.array(land); land /= np.percentile(land, 99.4); dB = np.clip(1 + 20 * np.log10(land + 1e-6) / 42, 0, 1.15)
    return dict(T=np.arange(n) / HZ, bass=bass, kick=hits(30, 130, .16) * np.clip(bass * 2, 0, 1), snap=hits(2500, 14000, .09), tone=hits(400, 2500, .3), pad=gaussian_filter1d(level(180, 1500), HZ * .25),
                spec=np.clip(gaussian_filter1d(spec, 3, axis=1), 0, 2.5), land=dB, dur=len(m) / 44100)


S = listen(args.song); T, DUR = S["T"], S["dur"]
at = lambda k, t: float(np.interp(t, T, S[k]))


# ------------------------------------------------------------ the land and the road through it
def table(i, sig=1.0): v = np.array([s[i] for s in SECTIONS])[np.searchsorted(ST, T, "right") - 1]; return gaussian_filter1d(v.astype(float), HZ * sig, mode="nearest")
_v = table(1, .35) * (1 + .7 * (S["kick"] - gaussian_filter1d(S["kick"], HZ * .75))); ROAD = np.cumsum(_v) / HZ                      # distance travelled by the "now" line
CAMH, PITCH = table(2, 1.4), table(3, 1.6)
_e = S["land"]; _x = np.linspace(0, 1, BANDS); TALL = .16 + 1.35 * _x ** 1.3 + 1.9 * _x ** 3.4                                           # treble whispers, bass towers
HGT = (gaussian_filter(_e, (0, .6, .55)) ** 1.9 * .75 + gaussian_filter(_e, (0, 1.5, 3)) ** 2 * .55) * TALL[None, :, None]
HGT = np.ascontiguousarray(np.pad(HGT, ((0, 0), (0, 0), (0, 700)), constant_values=0).transpose(0, 2, 1)).astype(np.float32); GLOW = np.ascontiguousarray(np.pad(gaussian_filter(_e, (0, .7, .4)) ** 3, ((0, 0), (0, 0), (0, 700))).transpose(0, 2, 1)).astype(np.float32)
NR = HGT.shape[1]; RT = ((np.arange(NR) + .5) * ROW).astype(np.float64); RZ = np.where(RT < DUR, np.interp(RT, T, ROAD), ROAD[-1] + (RT - DUR) * 1.0)
_bass = gaussian_filter1d(S["bass"], HZ * .8); MASS = np.interp(RT, T, _bass, right=0).astype(np.float32)


def _lut():
    q = np.arange(0, DUR + 80, .1); out = np.zeros((len(q), 2, 3), np.float32)
    for c in (0, 1):
        K = np.array([s[4 + c] for s in SECTIONS])
        for i, t in enumerate(q): j = max(np.searchsorted(ST, t, "right") - 1, 0); m = np.clip((t - ST[j]) / 3, 0, 1); m = 1 if j in (0, 5, 9) else m * m * (3 - 2 * m); out[i, c] = K[max(j - 1, 0)] * (1 - m) + K[j] * m
    return out


LUT = _lut()


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True)
def fly(img, zb, HG, GL, RT, RZ, MASS, lut, t, zc, xc, ch, hor, roll, r0, r1, wave, kick, fog, light, share, adv):
    """Front to back, ridge by ridge. ybuf remembers the skyline so far, so hills hide what is behind them."""
    H, W = img.shape[:2]; ybuf = np.full(W, float(H)); ypre = np.full(W, float(H)); ynew = np.zeros(W + 1); hh = np.zeros(W + 1); ee = np.zeros(W + 1); nl = len(lut)
    for r in range(r0, r1):
        d = RZ[r] - zc
        if d < .22: continue
        age = t - RT[r]; b = 1 / (1 + np.exp(-age * 26)); rise = .62 + .38 * b + (.30 * np.exp(-age * 5.5) * np.sin(min(age * 14, 3.1416)) if age > 0 else 0.)
        now = np.exp(-(age * 9) ** 2) if age < 0 else np.exp(-age * 7); past = np.exp(-max(age, 0) * .30)
        w = (RZ[r] - zc - NOW) / 7.5; k = int(w * 24) if w > 0 else int(-w * 24); wv = wave[k] if 0 <= k < len(wave) else 0.      # kicks run along the valley both ways
        q = lut[min(int(RT[r] * 10), nl - 1)]; major = 1.0 if r % 4 == 0 else .52; fg = 1 - np.exp(-d / 15.); near = min(max((d - .3) / 1.1, 0.), 1.); far = min(max((FAR - d) / 14, 0.), 1.)
        for c in range(W + 1):
            x = (c - W / 2) * d / F + xc; s = 1 if x > 0 else 0; u = abs(x) / WIDE; edge = 0.
            if u >= .9995: edge = u - .9995; u = .9995
            p = u * (BANDS - 1); i = int(p); a = p - i; h = HG[s, r, i] * (1 - a) + HG[s, r, i + 1] * a; e = GL[s, r, i] * (1 - a) + GL[s, r, i + 1] * a
            if edge > 0: k2 = 1 / (1 + edge * edge * 1.2); h = h * k2 + MASS[r] * (1 - k2) * (2.1 + .70 * np.sin(x * 1.9 + RZ[r] * .55) + .45 * np.sin(x * 4.3 - RZ[r] * 1.1) + .22 * np.sin(x * 9.1 + RZ[r] * 2.3)); e *= k2
            h *= rise; hh[c] = h; ee[c] = e; ynew[c] = hor + roll * (c - W / 2) + F * (ch - h) / d
        gap = F * ch / (d * d) * (RZ[min(r + 1, len(RZ) - 1)] - RZ[r]); dens = min(gap / 5., 1.) ** .8
        for c in range(W):
            y = ynew[c]; top = ybuf[c]
            if y < top:
                m = min(hh[c] / 2.0, 1.); m = m ** .7; e = ee[c]; cr = [q[0, j] * (1 - m) + q[1, j] * m for j in range(3)]
                # the slope between this ridge and the last one
                ya, yb = max(int(np.ceil(y)), 0), min(int(np.ceil(top)), H); du = d / F * (BANDS - 1) / WIDE; x = (c - W / 2) * d / F + xc; p = abs(x) / WIDE * (BANDS - 1) / 4; fr = abs(p - np.round(p)) * 4; ln = max(0., 1 - fr / max(du, .10)) * min(.9 / du * .12, 1.) if p < 32 else 0.
                face = min(max((ypre[c] - y) / (gap + 2.) - .7, 0.), 2.); fill = ((.024 + .075 * face) * (.35 + .65 * b) + ln * .30 * (.25 + .75 * b * past) + e * .22 * b * past + .50 * now * (.3 + e)) * near * light
                for yy in range(ya, yb):
                    v = min(max((yy - y) / 90., 0.), 1.); g = fill * (1 - .55 * v)
                    for j in range(3): img[yy, c, j] += share * (g * cr[j] * (1 - fg * .8) + fog[j] * fg * .055 * (.5 + light))
                    zb[yy, c] = d
                # the ridge itself, drawn as a span so steep walls stay unbroken
                y2 = ynew[c + 1]; lo, hi = min(y, y2), max(y, y2); hi = min(hi, top); lo = max(lo, -2.); L = hi - lo
                if L > 260: L = 260.; lo = hi - L
                mb = min(F * abs(ch - hh[c]) / (d * d) * adv, 60.); lo -= mb / 2; hi = min(hi + mb / 2, top + 1); soft = 1 / (1 + mb * .30)      # smeared by the flight itself
                g = (major * (.10 + .20 * m + .95 * e) * (.42 + .58 * b * (.45 + .55 * past)) + now * (1.5 + 2.2 * e) + wv * (.25 + .9 * e + .3 * m) * (.35 + .65 * b)) * dens * near * far * light * (1 - fg * .55) * share * 1.9
                wt = min(.85 * now + .25 * wv * e, .9); g = g * soft / (1 + L * .16); L = max(hi - lo, .5); n = int(L) + 1
                for s in range(n):
                    yf = lo + L * (s + .5) / n; iy = int(np.floor(yf)); a = yf - iy
                    if 0 <= iy < H - 1:
                        for j in range(3): col = cr[j] * (1 - wt) + wt; img[iy, c, j] += g * (1 - a) * col; img[iy + 1, c, j] += g * a * col
                ybuf[c] = y
            ypre[c] = y
    return ybuf


@nb.njit(fastmath=True)
def sky(img, ybuf, hor, roll, sx, sy, R, spec, cA, cB, t, pad, kick, bass, light, share, corona):
    """A dark sun with the spectrum for a corona, and curtains of light that breathe with the pads."""
    H, W = img.shape[:2]
    for c in range(W):
        yb = min(max(int(np.ceil(ybuf[c])), 0), H); x = c - W / 2
        for y in range(yb):
            hz = hor + roll * x; up = max((hz - y) / H, 0.); dx, dy = c - sx, y - sy; r = np.sqrt(dx * dx + dy * dy) + 1e-3; q = r / R; v = .16 * np.exp(-up * 9) * (.6 + .8 * bass); w = 0.
            if q < 1: v *= max(q * 4 - 3, 0.) * .3
            else:
                a = abs(np.arctan2(dx, -dy)) / 3.14159 * 15; i = min(int(a), 14); f = a - i; f = f * f * (3 - 2 * f); e = spec[i] * (1 - f) + spec[i + 1] * f; ray = .82 + .18 * np.sin(np.arctan2(dy, dx) * 23 + 3 * np.sin(t * .21)) * np.sin(np.arctan2(dy, dx) * 41 - t * .33)
                w = corona * (.62 * np.exp(-(q - 1) * 5.2 / (.35 + .75 * e)) * ray + .10 * np.exp(-(q - 1) * .9) * (1 + kick))
                g = x * .0052 + .9 * np.sin(up * 7 + t * .23 + x * .002); s = np.sin(g * 2.1 + t * .11) * .5 + .5; s2 = np.sin(g * 5.3 - t * .19 + 1.7) * .5 + .5; cur = (s ** 5 + .6 * s2 ** 7) * np.exp(-((up - .30 - .06 * np.sin(x * .006 + t * .17)) / .16) ** 2) * (.75 + .25 * np.sin(x * .11 + 2.5 * np.sin(g * 3)))
                v += cur * pad * .34
            rim = np.exp(-((r - R) / 2.6) ** 2) * (1.1 + 1.6 * kick) * corona; m = min(max(up * 2.2, 0.), 1.)
            for j in range(3): img[y, c, j] += share * light * (v * ((cB[j] * .5 + cA[j] * .6) * (1 - m) + cA[j] * m) + w * (cB[j] * .75 + .25) + rim * (cB[j] * .35 + .65))


@nb.njit(fastmath=True)
def sparks(img, zb, P, t, zc, xc, ch, hor, roll, cA, cB, blur, snap, light):
    """Dust thrown up at the now-line: x, height, z, vx, vh, vz, birth, life, weight, random."""
    H, W = img.shape[:2]
    for i in range(len(P)):
        a = t - P[i, 6]
        if a < 0 or a > P[i, 7]: continue
        h = P[i, 1] + P[i, 4] * a - .32 * a * a; d = P[i, 2] + P[i, 5] * a - zc
        if d < .35 or h < 0: continue
        x = P[i, 0] + P[i, 3] * a + .05 * np.sin(a * 2 + P[i, 9] * 50) - xc; X = W / 2 + x * F / d; Y = hor + roll * (X - W / 2) + F * (ch - h) / d; k = blur / d; dx, dy = (X - W / 2) * k, (Y - hor) * k
        n = int(min(max(np.sqrt(dx * dx + dy * dy) / 1.5, 1.), 24.)); q = a / P[i, 7]; g = P[i, 8] * light * (1 - q) * min(a * 12, 1.) * min(2.2 / d, 1.6) * (1 + 5 * snap * (P[i, 9] < .08)) / n ** .7; m = P[i, 9]
        for s in range(n):
            u = (s + .5) / n - .5; px, py = X + dx * u, Y + dy * u; ix, iy = int(np.floor(px)), int(np.floor(py))
            if ix < 0 or iy < 0 or ix >= W - 1 or iy >= H - 1 or zb[iy, ix] < d - .25: continue
            fx, fy = px - ix, py - iy
            for j in range(3):
                e = g * (cB[j] * .7 + .3 if m < .5 else cA[j] * .5 + .5 * cB[j]); img[iy, ix, j] += e * (1 - fx) * (1 - fy); img[iy, ix + 1, j] += e * fx * (1 - fy); img[iy + 1, ix, j] += e * (1 - fx) * fy; img[iy + 1, ix + 1, j] += e * fx * fy


@nb.njit(fastmath=True)
def stars(img, ybuf, P, t, hor, roll, sx, sy, R, snap, sid, light):
    H, W = img.shape[:2]
    for i in range(len(P)):
        X = P[i, 0] * W; Y = hor - P[i, 1] * H + roll * (X - W / 2); ix, iy = int(X), int(Y)
        if ix < 0 or iy < 0 or ix >= W - 1 or iy >= H - 1 or Y > ybuf[ix] - 2 or (X - sx) ** 2 + (Y - sy) ** 2 < R * R * 1.02: continue
        h = P[i, 3] * 977 + sid * .618034; h -= np.floor(h); g = P[i, 2] * light * (.6 + .4 * np.sin(t * (1 + 3 * P[i, 3]) + P[i, 3] * 90)) * (1 + (9 * snap if h < .10 else 0.)); fx, fy = X - ix, Y - iy
        for j in range(3): e = g * (.8 + .2 * (j == 2)); img[iy, ix, j] += e * (1 - fx) * (1 - fy); img[iy, ix + 1, j] += e * fx * (1 - fy); img[iy + 1, ix, j] += e * (1 - fx) * fy; img[iy + 1, ix + 1, j] += e * fx * fy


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
            L0 = [(img[y, x, c] * .9 + (glow[j, i, c] * (1 - a) + glow[j, i + 1, c] * a) * (1 - b) + (glow[j + 1, i, c] * (1 - a) + glow[j + 1, i + 1, c] * a) * b) * E for c in range(3)]
            m = (L0[0] + L0[1] + L0[2]) / 3; hot = min(m * .14, .55)
            for c in range(3): out[y, x, c] = int(min(max(((1 - np.exp(-1.25 * (L0[c] * (1 - hot) + m * hot))) ** .88 * vg + gr) * fade, 0.), 1.) * 255)


# ------------------------------------------------------------ frames
R0 = np.random.default_rng(5); GRAIN = R0.normal(0, .006, (512, 512)).astype(np.float32); STARS = np.c_[R0.random(1500), R0.random(1500) * .62, R0.gamma(.8, .55, 1500), R0.random(1500)]
def _sparks(n=130000):
    w = .02 + S["snap"] ** 1.5 + .7 * S["kick"] ** 2 * S["bass"]; b = np.sort(R0.choice(len(T), n, p=w / w.sum())) / HZ; s = R0.choice([0, 1], n); u = R0.random(n) ** .7; r = np.clip((b / ROW).astype(int), 0, NR - 1); h = HGT[s, r, (u * (BANDS - 1)).astype(int)]
    v = R0.gamma(2, .28, n); return np.c_[(s * 2 - 1) * u * WIDE, h, np.interp(b, T, ROAD), R0.normal(0, .16, n), v, R0.normal(.25, .25, n), b, R0.uniform(.8, 3, n), R0.gamma(1.5, .55, n), R0.random(n)]
SPARK = _sparks()
img = np.zeros((H, W, 3), np.float32); zb = np.zeros((H, W), np.float32); lo = np.zeros((H // 4, W // 4, 3), np.float32); out = np.zeros((H, W, 3), np.uint8)


def frame(t):
    img[:] = 0; kick, bass, snap, pad, tone = (at(k, t) for k in ("kick", "bass", "snap", "pad", "tone")); light = float(np.interp(t, ST, [s[6] for s in SECTIONS])); sub = 1; q = LUT[int(t * 10)]; ahead = LUT[int((t + 6) * 10)]; fog = (q[0] * .45 + ahead[0] * .4 + ahead[1] * .25)
    wave = np.interp(t - np.arange(160) / 24 * .9, T, S["kick"], left=0).astype(np.float32); end = np.interp(t, [229, DUR - .4], [0, 1]); end = end * end
    spec = np.array([np.interp(t, T, s) for s in S["spec"]]); radius = (150 + 14 * bass + 10 * kick) * (1 + 9.0 * end ** 1.6); corona = np.interp(t, [0, 4, 11, DUR - 2.0, DUR - .2], [0, .35, .8, 1, 0]) * (.75 + .5 * bass)
    adv = float(np.interp(t + .02, T, ROAD) - np.interp(t - .02, T, ROAD)) / .04 / FPS * .5
    for i in range(sub):
        s = t; z = float(np.interp(s, T, ROAD)) - NOW; xc = .42 * np.sin(s * .23) + .20 * np.sin(s * .41 + 1); roll = -.055 * np.cos(s * .23) - .02 * np.cos(s * .41 + 1); ch = float(np.interp(s, T, CAMH)) + .05 * np.sin(s * .7); hor = H * .46 - float(np.interp(s, T, PITCH)) + 9 * kick
        r0, r1 = np.searchsorted(RZ, [z + .2, z + FAR]); zb[:] = 1e9; yb = fly(img, zb, HGT, GLOW, RT, RZ, MASS, LUT, s, z, xc, ch, hor, roll, r0, r1, wave, kick, fog, light * min(t / 2.5, 1) * np.clip((243 - t) / 2.5, 0, 1), 1 / sub, adv)
        sx, sy = W / 2 - xc * 14, hor - 345 + 300 * end; sky(img, yb, hor, roll, sx, sy, radius, spec, ahead[0], ahead[1], s, pad, kick, bass, light, 1 / sub, corona)
    speed = adv; stars(img, yb, STARS, t, hor, roll, sx, sy, radius, snap, int(t / .1875), .55 * min(t / 3, 1) * (1 - end)); a, b = np.searchsorted(SPARK[:, 6], [t - 3, t]); sparks(img, zb, SPARK[a:b], t, z, xc, ch, hor, roll, q[0], q[1], speed, snap, 1.9 * light)
    shrink(img, lo); half = lo[::2, ::2]; glow = np.stack([gaussian_filter(lo[..., c], 1.6) * .22 + gaussian_filter(lo[..., c], 7, truncate=3) * .22 for c in range(3)], -1); g2 = np.stack([gaussian_filter(half[..., c], 22, truncate=2.5) for c in range(3)], -1); glow = (glow + np.repeat(np.repeat(g2, 2, 0), 2, 1)[:lo.shape[0], :lo.shape[1]] * (.32 + .22 * pad)).astype(np.float32)
    flash = sum(1.0 * np.exp(-(t - d) * 3.2) for d in (96, 180) if t >= d); E = 1.65 * (1 + flash) / (1 + 1.4 * max(float(lo.mean()) - .30, 0)) * (.95 + .12 * kick); n = int(t * FPS + .5)
    develop(img, glow, out, E, np.clip(t / 1.2, 0, 1) * np.clip((DUR - .1 - t) / 1.2, 0, 1), GRAIN, n * 73 % 512, n * 151 % 512); return out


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
    while todo or run:
        while todo and len(run) < args.jobs: p = todo.pop(0); run.append(subprocess.Popen([sys.executable, __file__, args.song, "--part", p[0], str(p[1]), str(p[2])]))
        if run.pop(0).wait(): sys.exit("segment failed")
    open(f"{tmp}/list", "w").write("".join(f"file '{p[0]}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list", "-ss", str(a / FPS), "-i", args.song, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-t", str((b - a) / FPS), "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__": main()
