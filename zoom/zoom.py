#!/usr/bin/env python3
"""An endless zoom, steered by a song.

    pip install numpy scipy numba pillow            (ffmpeg on PATH)
    python zoom.py song.mp3 out.mp4 [--start 84 --end 144] [--jobs 4]
    python zoom.py song.mp3 --stills dir 10 60 110  (seconds)

Every frame depends only on its time, so segments render in parallel.
SECTIONS below is written for this particular song (160 BPM, changes every 12 s)."""
import argparse, os, subprocess, sys, tempfile
ap = argparse.ArgumentParser()
ap.add_argument("song"); ap.add_argument("out", nargs="?", default="zoom.mp4")
ap.add_argument("--start", type=float, default=0); ap.add_argument("--end", type=float); ap.add_argument("--jobs", type=int, default=4)
ap.add_argument("--stills", nargs="+"); ap.add_argument("--part", nargs=3)
args = ap.parse_args()
if args.jobs > 1: os.environ["NUMBA_NUM_THREADS"] = "1"
import numpy as np, numba as nb
from functools import lru_cache
from scipy.ndimage import gaussian_filter, gaussian_filter1d
from scipy.signal import stft
import worlds

W, H, FPS, HZ = 1080, 1920, 30, 200
BEAT, LOG, DOT = 60 / 160, 1.75, 4.5                       # seconds per beat; ln(size ratio of nested worlds); first dot, px
#            from  worlds/s  colour A              colour B              light
SECTIONS = [(0,    .22,   (.16, .22, .95), (.10, .75, 1.0), .75),     # single notes: night blue
            (12,   1 / 12, (1.0, .36, .30), (1.0, .72, .30), .85),    # warm pads: ember, gold
            (36,   1 / 12, (.20, .85, .95), (.75, .95, 1.0), .70),    # thin air: ice
            (48,   1 / 6,  (.50, .20, 1.0), (1.0, .35, .80), .95),    # first drums: violet, pink
            (72,   1 / 12, (.10, .80, .55), (.95, .90, .35), .85),    # pads: green, light gold
            (96,   1 / 3,  (1.0, .13, .22), (1.0, .55, .10), 1.15),   # drop: red, orange
            (120,  1 / 3,  (1.0, .15, .60), (1.0, .62, .25), 1.15),   # magenta creeps in
            (144,  1 / 3,  (.62, .22, 1.0), (.15, .85, .95), 1.05),   # violet, turquoise
            (168,  1 / 16, (.12, .25, .90), (.55, .70, 1.0), .65),    # breath: deep blue
            (180,  2 / 3,  (.05, .75, 1.0), (.95, .25, 1.0), 1.25),   # second drop: electric
            (204,  2 / 3,  (.15, 1.0, .60), (1.0, .85, .20), 1.25),   # acid green, sun
            (228,  1 / 3,  (1.0, .45, .20), (1.0, .20, .50), 1.0),    # stabs: sunset
            (240,  .10,   (.16, .22, .95), (.10, .75, 1.0), .75)]     # home


# ------------------------------------------------------------ listening
def listen(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "44100", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    m = np.frombuffer(raw, np.float32); n = int(len(m) / 44100 * HZ); hop = 44100 // HZ
    f, t, Z = stft(m, 44100, nperseg=2048, noverlap=2048 - hop); P = np.abs(Z)[:, :n]; T = np.arange(n) / HZ
    def level(l, h): e = np.sqrt((P[(f >= l) & (f < h)] ** 2).sum(0)); return np.clip(e / np.percentile(e, 98), 0, 1.3)
    def hits(l, h, decay):
        x = np.log1p(300 * P[(f >= l) & (f < h)]); d = np.r_[0, np.maximum(np.diff(gaussian_filter1d(x, 1, axis=1), axis=1), 0).mean(0)]
        d = np.clip(d - gaussian_filter1d(d, HZ * .3) * 1.15, 0, None); d = np.clip(d / (np.percentile(d, 99.3) + 1e-9), 0, 1); y = np.zeros(n); a = 0.; k = np.exp(-1 / HZ / decay)
        for i in range(n): a = max(a * k, d[i]); y[i] = a
        return gaussian_filter1d(y, 1.2)
    edges = np.geomspace(60, 12000, 17); spec = np.stack([level(a, b) for a, b in zip(edges[:-1], edges[1:])]); spec /= gaussian_filter1d(spec, HZ * 3, axis=1) + .12
    bass = gaussian_filter1d(level(25, 120), 3)
    return dict(T=T, bass=bass, kick=hits(30, 130, .16) * np.clip(bass * 2, 0, 1), snap=hits(2500, 14000, .09), pad=gaussian_filter1d(level(180, 1500), HZ * .25),
                tone=hits(400, 2500, .35), spec=np.clip(gaussian_filter1d(spec, 3, axis=1), 0, 2.5).astype(np.float32), dur=len(m) / 44100)


S = listen(args.song); T = S["T"]; DUR = S["dur"]
at = lambda k, t: float(np.interp(t, T, S[k]))


# ------------------------------------------------------------ the dive
def depth():
    """Worlds passed by time t. Each kick shoves the camera; the average still follows SECTIONS."""
    st = np.array([s[0] for s in SECTIONS]); v = 1.25 * np.array([s[1] for s in SECTIONS])[np.searchsorted(st, T, "right") - 1]
    soft = gaussian_filter1d(v, HZ * .7); drop = np.zeros_like(v)
    for d in (96, 180): i = T >= d; drop = np.maximum(drop, np.where(i, np.exp(-(T - d) / .9), 0)); soft = np.where(np.abs(T - d) < 2.2, np.where(i, v, np.minimum(v, soft)), soft)
    soft *= 1 + 1.4 * np.clip((T - 90) / 6, 0, 1) ** 2 * (T < 96)                                       # riser leans forward
    soft *= 1 + 1.6 * drop; soft *= np.interp(T, [0, 5, 12], [2.2, 1.0, .7]); soft *= np.interp(T, [240, DUR - .3], [1, 0])
    k = S["kick"]; soft *= 1 + 1.1 * (k - gaussian_filter1d(k, HZ * .75)); z = np.cumsum(soft) / HZ
    end = round(z[-1]); return z * end / z[-1], end


Z, LAST = depth(); DEPTH = Z * LOG
PASS = np.interp(np.arange(LAST + 1) + np.log(620 / DOT) / LOG, Z, T, right=DUR)      # when each world fills the frame
_st = np.array([s[0] for s in SECTIONS], float)


def colours(t):
    """Section colours, cross-faded just before each change, so a drop arrives in its own colour."""
    A, B = (np.array([s[i] for s in SECTIONS]) for i in (2, 3)); i = max(np.searchsorted(_st, t + 2.5, "right") - 1, 0); j = max(i - 1, 0); q = np.clip((t + 2.5 - _st[i]) / 2.5, 0, 1); q = q * q * (3 - 2 * q)
    a, b = A[j] * (1 - q) + A[i] * q, B[j] * (1 - q) + B[i] * q; w = .22 * np.sin(t * .5); return a * (1 - abs(w)) + b * abs(w), b


@lru_cache(9)
def world(k):
    seed = 0 if k == LAST else k; t = PASS[k]; hard = 96 <= t < 168 or t >= 180; bag = worlds.HARD if hard else worlds.SOFT
    if seed == 0: return worlds.build(worlds.galaxy, 5)
    R = np.random.default_rng(1000 + seed // len(bag) * 7 + hard); return worlds.build(bag[R.permutation(len(bag))[seed % len(bag)]], seed)


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True)
def splat(img, p, M, ox, oy, ca, sa, S, w, cA, cB, ripple, rate, dz, spin, flowp, spec, snap, snapid, cx, cy):
    """One world: tilt, project, ripple, then smear each point along the zoom."""
    H, W = img.shape[:2]; lim = 1.15 * np.sqrt(cx * cx + cy * cy); nr = len(ripple)
    for i in range(len(p)):
        X, Y, Q = p[i, 0], p[i, 1], p[i, 2]
        x = M[0, 0] * X + M[0, 1] * Y + M[0, 2] * Q; y = M[1, 0] * X + M[1, 1] * Y + M[1, 2] * Q; z = M[2, 0] * X + M[2, 1] * Y + M[2, 2] * Q
        f = 1 / (1 + .38 * z); x = x * f - ox; y = y * f - oy
        u, v = S * (ca * x - sa * y), S * (sa * x + ca * y); r = np.sqrt(u * u + v * v)
        if r > lim: continue
        e = np.log(r + 6.) * rate; j = int(e); a = e - j                      # the kick travels outward through all scales
        q = 1 + (ripple[j] * (1 - a) + ripple[j + 1] * a if j < nr - 1 else 0.); u *= q; v *= q
        if abs(u) > cx + 60 or abs(v) > cy + 60: continue
        h = p[i, 5]; g = p[i, 4] - flowp; g -= np.floor(g)
        b = p[i, 6] * w * f * (.55 + .55 * spec[int(h * 15.99)] + 1.8 * np.exp(-(1 - g) * 9.))
        hh = h * 977. + snapid * .618034; hh -= np.floor(hh); wt = 0.
        if hh < .035: b *= 1 + 9 * snap; wt = .65 * snap
        c = p[i, 3]; c = c * c * (3 - 2 * c)
        R, G, B = [(cA[k] * (1 - c) + cB[k] * c) * (1 - wt) + wt for k in range(3)]
        dx, dy = -u * dz + v * spin, -v * dz - u * spin; n = int(min(max(np.sqrt(dx * dx + dy * dy) / 1.4, 1.), 48.)); b /= n ** .8; o = hh
        for s in range(n):
            k = (s + o) / n - .5; px, py = u + dx * k + cx, v + dy * k + cy; ix, iy = int(np.floor(px)), int(np.floor(py))
            if ix < 0 or iy < 0 or ix >= W - 1 or iy >= H - 1: continue
            fx, fy = px - ix, py - iy; w0, w1, w2, w3 = b * (1 - fx) * (1 - fy), b * fx * (1 - fy), b * (1 - fx) * fy, b * fx * fy
            for q4, yy, xx in ((w0, iy, ix), (w1, iy, ix + 1), (w2, iy + 1, ix), (w3, iy + 1, ix + 1)):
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
            m = (L0[0] + L0[1] + L0[2]) / 3; hot = min(m * .16, .6)            # overexposed light turns white
            for c in range(3):
                e = L0[c] * (1 - hot) + m * hot; v = (1 - np.exp(-1.25 * e)) ** .88 * vg * fade + gr
                out[y, x, c] = int(min(max(v, 0.), 1.) * 255)


GRAIN = np.random.default_rng(3).normal(0, .006, (512, 512)).astype(np.float32)
img = np.zeros((H, W, 3), np.float32); lo = np.zeros((H // 4, W // 4, 3), np.float32); out = np.zeros((H, W, 3), np.uint8)
TURN = np.random.default_rng(11).uniform(0, 2 * np.pi, LAST + 2); WAY = np.random.default_rng(12).choice([-1, 1], LAST + 2)


_y, _x = np.mgrid[:H // 4, :W // 4] * 4. + 2; LR = np.log(np.hypot(_x - W / 2, _y - H / 2) + 12); AN = np.arctan2(_y - H / 2, _x - W / 2)


def haze(t, z, amount):
    """Coloured mist: each radius wears the colour of the world that lives at that scale, so the gradient flows outward."""
    e = np.linspace(2.4, 7.2, 40); c = np.array([sum(colours(np.interp((z - q + np.log(DOT)) / LOG, np.arange(LAST + 1), PASS))) / 2 for q in e])
    m = .55 + .30 * np.sin(2 * AN + 1.6 * LR - .35 * t) + .20 * np.sin(3 * AN - 2.3 * LR + .27 * t + 1) + .12 * np.sin(5 * AN + 4 * LR + .5 * t)
    m = np.clip(m, .05, None) * np.interp(LR, [2.4, 4.5, 6.2, 7.1], [.4, 1, .8, .45]) * .21 * amount
    return np.stack([np.interp(LR, e, c[:, i]) for i in range(3)], -1).astype(np.float32) * m[..., None].astype(np.float32)


def frame(t):
    img[:] = 0; z = float(np.interp(t, T, DEPTH)); dz = float(np.interp(t + .5 / FPS, T, DEPTH) - np.interp(t - .5 / FPS, T, DEPTH)) * .9
    bass, kick, snap, pad, tone = (at(k, t) for k in ("bass", "kick", "snap", "pad", "tone")); beat = t / BEAT
    top = min(int((z - np.log(.5 / DOT)) / LOG), LAST); ks = [k for k in range(max(0, int((z - np.log(9000 / DOT)) / LOG)), top + 1)]
    ang = lambda k: TURN[k] + WAY[k] * (.05 * t + .10 * np.interp(t, T, Z)) + .22 * np.interp(t, T, Z)
    # camera aims at the one point all nested worlds share: here simply every world's own door, at its origin
    ripple = np.interp(t - np.arange(24) * .028, T, S["kick"], left=0).astype(np.float32) * .085 + np.interp(t - np.arange(24) * .028, T, S["tone"], left=0).astype(np.float32) * .010
    spec = np.array([np.interp(t, T, s) for s in S["spec"]], np.float32); sid = int(np.floor(beat * 2)); light = np.interp(t, [s[0] for s in SECTIONS], [s[4] for s in SECTIONS])
    for k in ks:
        Sz = DOT * np.exp(z - k * LOG); p = world(k); a = ang(k); th = .50 * np.sin(t * .13 + k * 1.7) + .10 * WAY[k]; ph = .45 * np.cos(t * .11 + k * 2.3)
        flat = 1 / (1 + (Sz / 2600) ** 2); th, ph = th * flat, ph * flat
        Rx = np.array([[1, 0, 0], [0, np.cos(th), -np.sin(th)], [0, np.sin(th), np.cos(th)]]); Ry = np.array([[np.cos(ph), 0, np.sin(ph)], [0, 1, 0], [-np.sin(ph), 0, np.cos(ph)]])
        w = .62 * light * np.pi * Sz * Sz / len(p); w = w / (1 + w / 2.6) * (1 + 5 * np.exp(-Sz / 14)) * np.clip((9000 - Sz) / 6000, 0, 1) * (.75 + .5 * bass * min(Sz / 300, 1) + .3 * pad)
        if t > 239.5 and k < LAST: w *= np.clip((DUR - .5 - t) / (DUR - 240), 0, 1) ** 1.5
        if k in (0, LAST) and Sz < 60: w *= 1 + .8 * tone
        cA, cB = colours(min(PASS[k] + .5, DUR) if k < LAST else DUR)
        splat(img, p, (Ry @ Rx).astype(np.float32), 0., 0., np.cos(a), np.sin(a), Sz, w, cA.astype(np.float32), cB.astype(np.float32), ripple, 2.6, dz, dz * .10, (beat / 4) % 1, spec, snap, sid, W / 2, H / 2)
    shrink(img, lo); half = lo[::2, ::2]
    g1 = np.stack([gaussian_filter(lo[..., c], 1.6) * .28 + gaussian_filter(lo[..., c], 7, truncate=3) * .26 for c in range(3)], -1)
    g2 = np.stack([gaussian_filter(half[..., c], 22, truncate=2.5) for c in range(3)], -1); glow = (g1 + np.repeat(np.repeat(g2, 2, 0), 2, 1)[:lo.shape[0], :lo.shape[1]] * (.40 + .35 * pad)).astype(np.float32)
    glow += haze(t, z, light * (.45 + .55 * bass + .5 * pad + .25 * kick) * np.interp(t, [0, 6, 239.5, DUR - .5], [0, 1, 1, 0]))
    flash = sum(1.3 * np.exp(-(t - d) * 3.2) for d in (96, 180) if t >= d); mean = float(lo.mean()); E = (1 + flash) / (1 + 1.5 * max(mean - .35, 0)) * (.95 + .12 * kick)
    q = int(t * FPS + .5); develop(img, glow, out, E, 1., GRAIN, q * 73 % 512, q * 151 % 512); return out


# ------------------------------------------------------------ output
def encode(path, a, b):
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                           "-maxrate", "9M", "-bufsize", "18M", "-threads", "2", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(frame(f / FPS).tobytes())
        if (f - a) % 100 == 0: print(os.path.basename(path), f - a, "/", b - a, flush=True)
    ff.stdin.close(); sys.exit(ff.wait())


def main():
    if args.part: encode(args.part[0], int(args.part[1]), int(args.part[2]))
    if args.stills:
        from PIL import Image
        os.makedirs(args.stills[0], exist_ok=True)
        for s in args.stills[1:]: Image.fromarray(frame(float(s))).save(f"{args.stills[0]}/{float(s):07.2f}.png")
        return
    a, b = round(args.start * FPS), round((args.end or DUR) * FPS); tmp = tempfile.mkdtemp(); step = min(300, -((a - b) // args.jobs)); parts = [(f"{tmp}/{i:04d}.mp4", i, min(i + step, b)) for i in range(a, b, step)]; todo = parts[:]; run = []
    while todo or run:                                                                                     # short segments, so all cores stay busy
        while todo and len(run) < args.jobs: p = todo.pop(0); run.append(subprocess.Popen([sys.executable, __file__, args.song, "--part", p[0], str(p[1]), str(p[2])]))
        r = run.pop(0)
        if r.wait(): sys.exit("segment failed")
    open(f"{tmp}/list", "w").write("".join(f"file '{p[0]}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list", "-ss", str(a / FPS), "-i", args.song, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                    "-t", str((b - a) / FPS), "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__": main()
