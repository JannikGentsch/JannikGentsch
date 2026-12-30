#!/usr/bin/env python3
"""Two abstract beings fight. Simulation -> light -> HUD -> sound -> mp4.

    pip install numpy scipy numba pillow      (ffmpeg on PATH)
    python render.py duel.mp4 [--seed 7]
    python render.py --stills dir 60 120 200  (PNG frames only, quick)
    python render.py --sound duel.wav         (soundtrack only)
"""
import argparse, inspect, os, re, subprocess, tempfile
import numpy as np
import numba as nb
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter
import scenes

W, H, FH, FPS = 1080, 1920, 1180, 30
NB, NF, NH = 130_000, 900_000, 240        # dust per being, thread points, thread heads
WARM, COLD = (255, 170, 80), (110, 180, 255)
TINT = np.array([[1.0, .62, .30], [.34, .66, 1.0]], np.float32)
BLADES, FANGS = 11, 7
ap = argparse.ArgumentParser()
ap.add_argument("out", nargs="?", default="duel.mp4")
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--stills", nargs="+")
ap.add_argument("--sound")
args = ap.parse_args()
rng = np.random.default_rng(args.seed)


# ------------------------------------------------------------ kernels
@nb.njit(fastmath=True, inline="always")
def flow(x, y, t):
    """Divergence-free-ish drift from a few travelling sine waves."""
    s = np.sin(y * .0153 - x * .006 - t * 1.3); q = np.sin(y * .031 + x * .019 + t * 2.1)
    return (np.sin(y * .0071 + t * .9) + .7 * s + .45 * q,
            np.sin(x * .0083 - t * .8) + .27 * s - .27 * q + .5 * np.sin(x * .017 + t * 1.6))


@nb.njit(fastmath=True, parallel=True)
def step_dust(x, v, tgt, free, t, curl, drag, form, grav, dt):
    dr = drag ** dt
    for i in nb.prange(len(x)):
        fx, fy = flow(x[i, 0], x[i, 1], t)
        ax, ay = curl * fx, curl * fy + grav * .3
        d = dr
        if form > 0 and free[i] <= 0:
            ax += form * (tgt[i, 0] - x[i, 0]); ay += form * (tgt[i, 1] - x[i, 1])
            d = (.95 - 2.4 * form) ** dt            # the harder it is held, the calmer it sits
        v[i, 0] = (v[i, 0] + ax * dt) * d; v[i, 1] = (v[i, 1] + ay * dt) * d
        x[i, 0] += v[i, 0] * dt; x[i, 1] += v[i, 1] * dt
        if 0 < free[i] < 9000: free[i] -= dt


@nb.njit(fastmath=True, parallel=True)
def step_threads(x, v, age, life, t, curl, dt):
    for i in nb.prange(len(x)):
        if age[i] < life[i]:
            fx, fy = flow(x[i, 0], x[i, 1], t)
            x[i, 0] += (v[i, 0] + curl * 1.6 * fx) * dt; x[i, 1] += (v[i, 1] + curl * 1.6 * fy) * dt
            v[i, 0] *= .975; v[i, 1] *= .975; age[i] += dt


@nb.njit(fastmath=True, parallel=True)
def ember_shape(out, kind, k, u, v, cx, cy, S, face, reach, c):
    """Radial: a gyroscope of rings, and blades that turn to strike."""
    for i in nb.prange(len(out)):
        if kind[i] == 0:
            rel = (k[i] - (BLADES - 1) / 2) / (BLADES / 2) * np.pi
            front = np.exp(-rel * rel * .7)
            L = S * (.72 if k[i] % 2 else 1.0) * (1 + .75 * reach * front) * (1 + .05 * np.sin(c * 3 + k[i]))
            a0 = face + rel * (1 - .6 * reach * front)
            sg = 1. if rel > 0 else (-1. if rel < 0 else .4)
            a = a0 + sg * .75 * (1 - .8 * reach * front) * u[i] ** 2 + .16 * np.sin(c * 2.2 + k[i] * 1.7 - u[i] * 3) * u[i]
            w = S * .105 * (1 - u[i]) ** .8 * min(u[i] * 7, 1.)
            r = L * (.13 + .87 * u[i]) - abs(v[i]) * S * .05
            out[i, 0] = cx + np.cos(a) * r - np.sin(a) * v[i] * w
            out[i, 1] = cy + np.sin(a) * r + np.cos(a) * v[i] * w
        else:
            j = k[i]; R = S * (.17 + .055 * j) * (1 + .02 * v[i])
            a = u[i] * 2 * np.pi; X, Y = np.cos(a) * R, np.sin(a) * R
            th = c * (1.1 + .5 * j) + j * 1.3; Z = Y * np.sin(th); Y = Y * np.cos(th)
            tl = j * .9 + c * .4
            out[i, 0] = cx + X * np.cos(tl) - Y * np.sin(tl) + Z * .12; out[i, 1] = cy + X * np.sin(tl) + Y * np.cos(tl)


@nb.njit(fastmath=True, inline="always")
def spine(u, cx, cy, S, face, reach, c):
    a = face + 1.9 + u * 2 * np.pi * 1.45 + c * .35
    R = S * (.24 + .52 * u)
    x, y = cx + np.cos(a) * R, cy + np.sin(a) * R * .9
    h = min(max((.30 - u) / .30, 0.), 1.); h = h * h * (3 - 2 * h)
    d = S * (.62 + .16 * reach) * (1 - u * 1.6); sw = S * .10 * np.sin(c * 2.6 - u * 9)
    hx, hy = cx + np.cos(face) * d - np.sin(face) * sw, cy + np.sin(face) * d + np.cos(face) * sw
    wv = S * .035 * np.sin(u * 26 - c * 5)
    return x + (hx - x) * h + np.cos(a) * wv, y + (hy - y) * h + np.sin(a) * wv


@nb.njit(fastmath=True, parallel=True)
def tide_shape(out, kind, k, u, v, cx, cy, S, face, reach, c):
    """Serpentine: ribs around a coiling spine, a fin, and a jaw of tendrils."""
    for i in nb.prange(len(out)):
        q = u[i] if kind[i] < 2 else 0.
        x, y = spine(q, cx, cy, S, face, reach, c); x2, y2 = spine(q + .004, cx, cy, S, face, reach, c)
        tx, ty = x2 - x, y2 - y; n = np.sqrt(tx * tx + ty * ty) + 1e-6; tx /= n; ty /= n
        rho = S * .085 * min(.55 + q * 3, 1.) * (1 - q) ** .6
        if kind[i] == 0:                                      # rib: a circle seen at an angle
            o, l = np.cos(v[i]) * rho, np.sin(v[i]) * rho * .32
        elif kind[i] == 1:                                    # dorsal fin
            o = rho * (1 + 1.5 * v[i]); l = rho * 1.3 * v[i] * v[i]
        else:                                                 # jaw
            rel = (k[i] - (FANGS - 1) / 2) / ((FANGS - 1) / 2)
            a = rel * (.55 + .75 * reach) ; L = S * .30 * (1.15 - .3 * abs(rel)) * u[i]
            a += -rel * .9 * u[i] ** 2 + .12 * np.sin(c * 6 + k[i] * 2 - u[i] * 4) * u[i]
            w = S * .022 * (1 - u[i]) * v[i]
            l = -(np.cos(a) * L - np.sin(a) * w); o = np.sin(a) * L + np.cos(a) * w + rel * rho * .8
        out[i, 0] = x + tx * l + ty * o; out[i, 1] = y + ty * l - tx * o


@nb.njit(fastmath=True, inline="always")
def put(b, x, y, w):
    ix, iy = int(np.floor(x)), int(np.floor(y))
    if 0 <= ix < W - 1 and 0 <= iy < FH - 1:
        a, c = x - ix, y - iy
        b[iy, ix] += w * (1 - a) * (1 - c); b[iy, ix + 1] += w * a * (1 - c)
        b[iy + 1, ix] += w * (1 - a) * c; b[iy + 1, ix + 1] += w * a * c


@nb.njit(fastmath=True, parallel=True)
def splat(bufs, dx, dv, dw, dust, tx, tage, tlife, tw, tc, z, ox, oy, dt):
    T = len(bufs); n = len(dx) // 2
    for k in nb.prange(T):
        bufs[k] = 0
        for team in range(2):
            b = bufs[k, team]
            for i in range(team * n + k * n // T, team * n + (k + 1) * n // T):
                X, Y = (dx[i, 0] - 540) * z + 540 + ox, (dx[i, 1] - 590) * z + 590 + oy
                for s in range(4):
                    q = s * .25 * z * dt; put(b, X - dv[i, 0] * q, Y - dv[i, 1] * q, dw[i] * dust * .25)
        for i in range(k * len(tx) // T, (k + 1) * len(tx) // T):
            if tage[i] < tlife[i]:
                q = tage[i] / tlife[i]
                put(bufs[k, tc[i]], (tx[i, 0] - 540) * z + 540 + ox, (tx[i, 1] - 590) * z + 590 + oy,
                    tw[i] * ((1 - q) ** 1.5 + 3.5 * np.exp(-tage[i] * .4)))


@nb.njit(fastmath=True, parallel=True)
def gather_light(trail, bufs, keep, lo):
    T = len(bufs)
    for y in nb.prange(FH):
        for c in range(2):
            for x in range(W):
                s = 0.
                for k in range(T): s += bufs[k, c, y, x]
                trail[c, y, x] = trail[c, y, x] * keep + s * (1 - keep) * 1.7
    for Y in nb.prange(FH // 4):
        for c in range(2):
            for X in range(W // 4):
                s = 0.
                for j in range(4):
                    for i in range(4): s += trail[c, Y * 4 + j, X * 4 + i]
                lo[c, Y, X] = s / 16


@nb.njit(fastmath=True, parallel=True)
def develop(img, trail, glow, E, grain, gx, gy, lights, tint):
    """Film response: exposure curve per colour channel, halos, grain, vignette."""
    gh, gw = glow.shape[1:]; n = len(grain)
    for y in nb.prange(FH):
        fy = min(max((y - 1.5) / 4, 0.), gh - 1.001); j = int(fy); b = fy - j
        edge = min((FH - y) / 60, 1.) ** .7
        for x in range(W):
            fx = min(max((x - 1.5) / 4, 0.), gw - 1.001); i = int(fx); a = fx - i
            L = np.zeros(2, np.float32)
            for c in range(2):
                g = glow[c]
                L[c] = (trail[c, y, x] * .85 + (g[j, i] * (1 - a) + g[j, i + 1] * a) * (1 - b) + (g[j + 1, i] * (1 - a) + g[j + 1, i + 1] * a) * b) * E
            gr = grain[(y + gy) % n, (x + gx) % n]
            for c in range(3):
                e = L[0] * tint[0, c] + L[1] * tint[1, c] + .12 * (L[0] + L[1])
                for l in range(len(lights)):
                    lx, ly, pw, sz = lights[l, 0], lights[l, 1], lights[l, 2], lights[l, 3]
                    if pw > .003:
                        d = ((x - lx) ** 2 + (y - ly) ** 2) / sz
                        if d < 90000: e += pw * (2.2 * np.exp(-d / 40) + .5 * np.exp(-d / 700) + .14 * np.exp(-d / 14000)) * lights[l, 4 + c]
                img[y, x, c] = min(max((1 - np.exp(-e * 1.2) + gr), 0.), 1.) ** .92 * edge


# ------------------------------------------------------------ world
def body(kind_p, limbs, ribs):
    """Per-particle address inside a being: which part, which limb, where on it."""
    kind = rng.choice(len(kind_p), NB, p=kind_p); return kind, rng.integers(0, limbs, NB), rng.random(NB), rng.uniform(-1, 1, NB)


class World:
    """`p` in scenes.py: physical constants plus a few verbs."""
    BASE = dict(curl=.12, drag=.95, dust=1., shed=0, form_a=0., form_b=0., pull=0., hdrag=1., gravity=0.,
                slow=1., expose=1., zoom=1., grip=.17, facing=None)
    SHOW = ("form_a", "form_b", "pull", "curl", "shed", "gravity", "slow", "expose", "zoom")

    def __init__(s):
        n = 2 * NB
        s.x = np.stack([rng.normal(540, 270, n), rng.normal(590, 280, n)], 1).astype(np.float32)
        s.v = np.zeros((n, 2), np.float32); s.tgt = s.x.copy(); s.free = np.zeros(n, np.float32)
        s.free[rng.random(n) < .10] = 9999                       # some dust never joins anyone
        s.dw = (rng.gamma(1.2, .8, n) * .22).astype(np.float32)
        # ember: 0 blades, 1 rings
        k, l, u, v = body((.80, .20), BLADES, 0); r = rng.random(NB)
        l = np.where(k == 1, l % 4, l); u = np.where(k == 0, u ** .8, u)
        v = np.where((k == 0) & (r < .38), np.sign(v) * (1 - .05 * rng.random(NB)), v)
        rib = (k == 0) & (r > .38) & (r < .80); u = np.where(rib, (np.floor(u * 34) + .12 * rng.random(NB)) / 34, u)
        s.A = (k, l, u, v)
        # tide: 0 ribs, 1 fin, 2 jaw
        k, l, u, v = body((.70, .18, .12), FANGS, 0); r = rng.random(NB)
        v = np.where(k == 0, v * np.pi, np.where(k == 1, np.abs(v), v))
        u = np.where((k == 0) & (r < .75), (np.floor(u * 130) + .15 * rng.random(NB)) / 130, u)
        u = np.where(k == 1, (np.floor(u * 64) + .5 * rng.random(NB) * (1 - v)) / 64 * .93 + .03, u)
        s.B = (k, l, np.minimum(u, .995), v)
        s.tx = np.zeros((NF, 2), np.float32); s.tv = np.zeros((NF, 2), np.float32); s.tc = np.zeros(NF, np.int64)
        s.age = np.ones(NF, np.float32); s.life = np.zeros(NF, np.float32); s.tw = np.zeros(NF, np.float32); s.ptr = 0
        s.hx = np.zeros((NH, 2)); s.hv = np.zeros((NH, 2)); s.hage = np.full(NH, 9999.); s.hlife = np.zeros(NH)
        s.hph = rng.random(NH) * 6.28; s.hsp = np.zeros(NH); s.hid = np.zeros(NH, int); s.hc = np.zeros(NH, int)
        s.hw = rng.choice([.08, .3, .5, .75, 1.], NH, p=[.3, .25, .2, .15, .1]); s.htw = rng.uniform(.35, .8, NH)
        s.pa, s.pb = np.array([270., 830.]), np.array([810., 330.]); s.sa, s.sb, s.ra, s.rb = 300., 350., 0., 0.
        s.la, s.lb = s.pa.copy(), s.pb.copy(); s.fa = np.arctan2(-500, 540); s.clock = 0.
        s.n = 0; s.log = []; s.events = []; s.frame = 0; s.z = 1.; s.shake = 0.; s.off = np.zeros(2); s.flash = 0.; s.fx = np.array([540., 590.])

    # verbs -------------------------------------------------------
    def once(s, at): return s.lt_prev < at <= s.lt or (at == 0 and s.first)
    def every(s, dt): return int(s.lt / dt) != int(s.lt_prev / dt)
    def ember(s, x, y, size=300, reach=0.): s.goal_a = (x, y, size, reach)
    def tide(s, x, y, size=350, reach=0.): s.goal_b = (x, y, size, reach)
    def launch(s, n, speed):
        idx = np.argsort(-(s.hage - s.hlife))[:n]
        for j, i in enumerate(idx):
            c = j % 2; a = 2 * np.pi * j / n + rng.normal(0, .05) if n > 8 else rng.random() * 6.28
            sp = speed * rng.uniform(.5, 1.15); s.spawn(i, (s.la, s.lb)[c] if n <= 8 else s.fx, a, sp, c, rng.uniform(40, 85))
        s.events.append((s.frame, "launch", n))
    def spawn(s, i, at, a, sp, c, life):
        s.hx[i] = at; s.hv[i] = np.array([np.cos(a), np.sin(a)]) * sp; s.hsp[i] = sp; s.hage[i] = 0; s.hlife[i] = life; s.hc[i] = c
        s.n = s.n % 999 + 1; s.hid[i] = s.n
    def ring(s, at, count, speed, c, w=.6):
        m = 5200
        for k in range(count):
            a = rng.random(m) * 2 * np.pi; wob = 1 + .06 * np.sin(a * 3 + k) + .03 * np.sin(a * 7 - k * 2)
            u = np.stack([np.cos(a), np.sin(a)], 1); s.add(at + u * 6, u * (speed * (1 - .09 * k) * wob)[:, None], 38, w * (1.6 if k == 0 else 1), c if c < 2 else k % 2)
    def roar(s, who):
        for c, nm in enumerate(("ember", "tide")):
            if who in (nm, "both"):
                s.ring((s.la, s.lb)[c], 6, 21, c, .8); s.note("roar", c, (s.la, s.lb)[c])
        s.shake = max(s.shake, 9.); s.events.append((s.frame, "roar", {"ember": 0, "tide": 1, "both": 2}[who]))
    def strike(s, power):
        """Blades meet: sparks, shock ring, and dust torn out of both bodies."""
        q = (s.pa + s.pb) / 2 if s.lt > 0 else np.array([540., 590.]); s.fx = q
        d = s.x - q; r2 = (d ** 2).sum(1); near = np.flatnonzero((r2 < (190 * power ** .5) ** 2) & (s.free < 9000) & (rng.random(len(d)) < .55))
        u = d[near] / (np.sqrt(r2[near])[:, None] + 1); s.v[near] += u * (rng.gamma(2, 7, len(near)) * power)[:, None] + rng.normal(0, 4, (len(near), 2))
        s.free[near] = rng.uniform(10, 45, len(near))
        s.ring(q, 3 + int(3 * power), 17 + 7 * power, 2, .5 * min(power, 1.4))
        if power < 2:
            ax = np.arctan2(*(s.pb - s.pa)[::-1]) + np.pi / 2
            for j, i in enumerate(np.argsort(-(s.hage - s.hlife))[:int(26 * power)]):
                s.spawn(i, q, ax + (j % 2) * np.pi + rng.normal(0, .75), rng.uniform(12, 40) * (.7 + .4 * power), j // 2 % 2, rng.uniform(9, 30))
        s.shake = max(s.shake, 26 * power ** .6); s.flash = min(1.1 * power, 2.6); s.note("strike", int(len(near) / 1000), q)
        s.events.append((s.frame, "strike", power))
    def shatter(s, speed):
        n = len(s.x); a = rng.random(n) * 2 * np.pi; r = speed * rng.random(n) ** .6
        r = r * (1 + .32 * np.sin(a * 7 + 3 * np.sin(r * .5)) * np.sin(r * .8))
        s.x[:] = np.array([540, 590]) + rng.normal(0, 6, (n, 2)); s.v[:] = np.stack([np.cos(a), np.sin(a)], 1) * r[:, None]
        s.note("shatter", 0, (540, 590))

    # machinery ---------------------------------------------------
    def note(s, what, i, q): s.log.append((f"{what}({i:02d})", int(q[0]), int(q[1])))
    def add(s, x, v, life, w, c):
        k = np.arange(s.ptr, s.ptr + len(x)) % NF; s.ptr = (s.ptr + len(x)) % NF
        s.tx[k] = x; s.tv[k] = v; s.age[k] = 0; s.life[k] = life; s.tw[k] = w; s.tc[k] = c
    def cam(s, q): return (np.asarray(q) - [540, 590]) * s.z + [540, 590] + s.off

    def step(s, scene, t, lt):
        s.first = lt < 1 / FPS - 1e-6; s.lt_prev = -1 / FPS if s.first else s.lt; s.t, s.lt = t, lt
        if s.first: s.note(scene.__name__, 0, (540, 590))
        for k, v in s.BASE.items(): setattr(s, k, v)
        s.goal_a, s.goal_b = (*s.pa, s.sa, s.ra), (*s.pb, s.sb, s.rb)
        scene(s, lt); dt = s.slow; s.clock += dt / FPS; g = 1 - (1 - s.grip) ** dt
        s.pa += (np.array(s.goal_a[:2]) - s.pa) * g; s.pb += (np.array(s.goal_b[:2]) - s.pb) * g
        s.sa += (s.goal_a[2] - s.sa) * .1 * dt; s.sb += (s.goal_b[2] - s.sb) * .1 * dt
        s.ra += (s.goal_a[3] - s.ra) * max(g, .3 * dt); s.rb += (s.goal_b[3] - s.rb) * max(g, .3 * dt)
        want = s.facing if s.facing is not None else np.arctan2(*(s.pb - s.pa)[::-1]) if np.linalg.norm(s.pb - s.pa) > 60 else s.fa
        s.fa += ((want - s.fa + np.pi) % (2 * np.pi) - np.pi) * .3 * dt; fb = s.fa if s.facing is not None else s.fa + np.pi
        ember_shape(s.tgt[:NB], *s.A, *s.pa, s.sa, s.fa, s.ra, s.clock); tide_shape(s.tgt[NB:], *s.B, *s.pb, s.sb, fb, s.rb, s.clock)
        s.la = s.pa.copy(); head = np.array(spine(0., *s.pb, s.sb, fb, s.rb, s.clock)); m = min(s.form_b / .05, 1.)
        s.lb = s.lb + ((s.pb * (1 - m) + head * m) - s.lb) * max(.35 * dt, g)
        if s.shed:
            i = rng.integers(0, 2 * NB, int(s.shed * dt)); i = i[s.free[i] < 9000]; s.free[i] = 40; s.v[i] += rng.normal(0, 3, (len(i), 2))
        for f, a in ((s.form_a, slice(0, NB)), (s.form_b, slice(NB, 2 * NB))):
            step_dust(s.x[a], s.v[a], s.tgt[a], s.free[a], t, s.curl, s.drag, f, s.gravity, dt)
        o = np.flatnonzero((np.abs(s.x[:, 0] - 540) > 760) | (np.abs(s.x[:, 1] - 590) > 800)); o = o[rng.random(len(o)) < .1]
        s.x[o] = np.stack([rng.normal(540, 270, len(o)), rng.normal(590, 280, len(o))], 1); s.v[o] = 0
        step_threads(s.tx, s.tv, s.age, s.life, t, s.curl, dt); s.heads(t, dt)
        s.shake *= .86; s.off = rng.normal(0, 1, 2) * s.shake * dt; s.flash *= .72; s.z += (s.zoom - s.z) * .14
        s.mass = [float((s.free[a] <= 0).mean() / .9) if f > 0 else 0. for f, a in ((s.form_a, slice(0, NB)), (s.form_b, slice(NB, None)))]
        s.frame += 1

    def heads(s, t, dt):
        s.on = on = np.flatnonzero(s.hage < s.hlife)
        if not len(on): return
        x, v = s.hx[on], s.hv[on]; x0, v0 = x.copy(), v.copy()
        v = v + np.array([flow.py_func(a, b, t) for a, b in x]) * .5 * dt
        if s.pull:
            q = np.where((s.hc[on] == 0)[:, None], s.pb, s.pa) - x; r = np.linalg.norm(q, axis=1, keepdims=True) + 1; q /= r
            v = v + (q * s.pull * np.clip((r - 210) / 90, -1, 1.6) + np.stack([-q[:, 1], q[:, 0]], 1) * 1.4) * dt
        v[:, 1] += s.gravity * dt; v *= s.hdrag ** dt
        x = x + v * dt; s.hx[on], s.hv[on] = x, v; s.hage[on] += dt
        m = max(int(54 * dt), 4); u = (np.arange(m) + rng.random(m)) / m; L = np.linalg.norm(v, axis=1) + 1e-6
        nrm = np.stack([-v[:, 1], v[:, 0]], 1) / L[:, None]; tw = L * .22 * s.htw[on] * dt
        ph = s.hph[on][:, None] + u[None] * tw[:, None]; s.hph[on] += tw; U = u[None, :, None]
        mid = x0[:, None] + (x - x0)[:, None] * U + (v - v0)[:, None] * (U * U - U) * .5
        for sg in (-1, 1):
            o = sg * np.sin(ph) * 11 * s.hw[on][:, None] * np.minimum(s.hage[on] / 10, 1)[:, None]
            X = mid + nrm[:, None] * o[..., None] + rng.normal(0, .35, mid.shape); V = nrm[:, None] * (o * .07)[..., None] + v[:, None] * .03
            s.add(X.reshape(-1, 2), V.reshape(-1, 2), rng.uniform(22, 60, len(on) * m), .40, np.repeat(s.hc[on], m))
        s.hage[on[(np.abs(x[:, 0] - 540) > 760) | (np.abs(x[:, 1] - 590) > 800)]] = 9999


# ------------------------------------------------------------ light
class Lens:
    def __init__(s):
        s.b = np.zeros((nb.get_num_threads(), 2, FH, W), np.float32); s.trail = np.zeros((2, FH, W), np.float32)
        s.lo = np.zeros((2, FH // 4, W // 4), np.float32); s.img = np.zeros((FH, W, 3), np.float32)
        s.grain = rng.normal(0, .009, (1024, 1024)).astype(np.float32); s.E = 1.
    def __call__(s, w, keep):
        splat(s.b, w.x, w.v, w.dw, w.dust, w.tx, w.age, w.life, w.tw, w.tc, w.z, *w.off, w.slow); gather_light(s.trail, s.b, keep, s.lo)
        glow = np.stack([sum(gaussian_filter(l, r) * a for r, a in ((1.5, .24), (6, .20), (22, .24))) for l in s.lo]).astype(np.float32)
        s.E = w.expose / (1 + 1.0 * max(float(s.lo.sum(0).mean()) - .22, 0))
        k = w.lamp * w.expose; pa, pb, pf = w.cam(w.la), w.cam(w.lb), w.cam(w.fx)
        lights = np.array([[*pa, .9 * k, 1.4, 1, .62, .28], [*pb, .9 * k, 1.0, .30, .64, 1], [*pf, w.flash, 14, 1, .95, .92]], np.float32)
        develop(s.img, s.trail, glow, s.E, s.grain, *rng.integers(0, 1024, 2), lights, TINT); return s.img


# ------------------------------------------------------------ hud
def font(sz):
    for f in ("/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Regular.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "DejaVuSansMono.ttf"):
        try: return ImageFont.truetype(f, sz)
        except OSError: pass
    return ImageFont.load_default(sz)
F17, F13, F12 = font(17), font(14), font(12); CW = F17.getlength("0")
SRC = {}
for _, fn in scenes.TIMELINE:
    ls, n0 = inspect.getsourcelines(fn); SRC[fn.__name__] = [(n0 + i, l.rstrip()) for i, l in enumerate(ls) if l.strip()]
ALL = [x for _, fn in scenes.TIMELINE for x in SRC[fn.__name__]]
HUB, ROW, TOP = 668, 31, 1212


class Hud:
    def __init__(s): s.hist = []; s.path = []
    def track(s, w, spd): s.hist.append((spd, len(w.on), np.linalg.norm(w.pa - w.pb))); s.path.append((*w.la, *w.lb))
    def __call__(s, img, w, name, t, lt):
        im = Image.fromarray((img * 255).astype(np.uint8)); d = ImageDraw.Draw(im, "RGBA")
        wh = lambda a: (255, 255, 255, int(a * 255)); wa = lambda a: WARM + (int(a * 255),); co = lambda a: COLD + (int(a * 255),)
        def text(xy, tx, c, f, **k): d.text(xy, tx, tuple(int(v * c[3] / 255) for v in c[:3]), f, **k)   # PIL text ignores alpha
        y = 34
        def row(a, b, c):
            nonlocal y; text((32, y), a, c, F13); text((122, y), b, c, F13); y += 24
        row("time", f"{t:05.2f}", wh(.9)); row("frame", f"{w.frame:03d}", wh(.9)); y += 16
        for nm, c, m in (("ember", wa, w.mass[0]), ("tide", co, w.mass[1])):     # share of its dust a being still holds
            row(nm, f"{min(m, 1) * 100:3.0f}%", c(1)); d.rectangle([32, y, 182, y + 5], fill=c(.18)); d.rectangle([32, y, 32 + 150 * min(m, 1), y + 5], fill=c(1)); y += 20
        y += 10
        for k in w.SHOW: v = getattr(w, k); row(k, f"{v:+.3f}" if k != "shed" else f"{v:d}", wh(.85 if abs(v - w.BASE[k]) > 1e-9 else .28))
        y += 16
        for t0, fn in scenes.TIMELINE: row(f"{t0:05.2f}", fn.__name__, wh(1 if fn.__name__ == name else .28))
        # code
        i0 = next(i for i, l in enumerate(ALL) if l is SRC[name][0]); n = len(SRC[name]); lines = ALL[i0:i0 + 22]
        act = [i for i in range(min(n, 22)) if re.match(r"\s+(p\.|if)", lines[i][1])]; cur = act[int(lt / .22) % len(act)]; typed = lt * 700
        for i, (no, l) in enumerate(lines):
            yy = TOP + i * ROW; al = .92 if i < n else .20; shown = l
            if i < n: shown = l[:max(0, int(typed))]; typed -= len(l)
            text((32, yy + 3), f"{no:3d}", wh(.3 if i < n else .12), F13); c = wh(al * (.55 if "#" in l else 1))
            if i < n and "ember" in l: c = wa(al)
            if i < n and "tide" in l: c = co(al)
            if i == cur: d.rectangle([84, yy - 3, 92 + CW * len(shown), yy + 24], fill=wh(.92)); d.text((88, yy), shown, (0, 0, 0), F17)
            else: text((88, yy), shown, c, F17)
            end = 92 + CW * len(shown)
            if i < n and shown != l and shown: d.rectangle([end, yy, end + 9, yy + 21], fill=wh(.9))
            g = re.match(r"\s+p\.(\w+) = (.*[a-z(].*)", l)
            if g and i < n and shown == l:
                k = g[1]; tx = f"{getattr(w, k):.3f}"; d.rectangle([end + 10, yy, end + 18 + F13.getlength(tx), yy + 21], fill=wh(.55)); d.text((end + 14, yy + 1), tx, (0, 0, 0), F13); end += 20 + F13.getlength(tx)
            if i == cur: d.line([(end + 8, yy + 11), (HUB, yy + 11), (HUB, FH)], fill=wh(.55), width=1)
        # markers
        j = 0
        for i in w.on[:90]:
            a, b = w.cam(w.hx[i])
            if 0 < a < W and 0 < b < FH - 12:
                d.rectangle([a - 4, b - 4, a + 4, b + 4], outline=(wa, co)[w.hc[i]](.8)); j += 1
                if j < 12: d.line([(a, b + 4), (HUB, FH)], fill=wh(.20), width=1)
                if j % 7 == 0: text((a + 10, b - 18), f"spark({w.hid[i]:02d})", wh(.6), F12)
        if w.lamp > .05:
            for q, c in ((w.cam(w.la), wa), (w.cam(w.lb), co)):
                a, b = q; d.rectangle([a - 17, b - 17, a + 17, b + 17], outline=c(.9)); d.line([(a, b + 17), (HUB, FH)], fill=c(.5), width=1)
        for i, (a, b, c) in enumerate(w.log[-28:][::-1]): text((712, TOP + 27 * 24 - i * 24), f"{a:<12}{b:4d} {c:4d}", wh(max(.12, .8 - i * .026)), F12)
        # instruments
        x0, x1 = 926, 1048; d.rectangle([x0, TOP, x1, TOP + 120], outline=wh(.16)); P = np.array(s.path[-45:])
        if len(P) > 1:
            for c, a in ((wa, 0), (co, 2)): d.line([tuple(z) for z in np.clip((P[:, a:a + 2] - [540, 590]) * .1, -58, 58) + [987, TOP + 60]], fill=c(.95), width=2)
        full = np.array(s.hist, float); A = full[-61:]
        for k, lab in enumerate(("speed", "sparks", "distance")):
            y0 = TOP + 160 + k * 74; z = A[:, k] / (full[:, k].max() + 1e-6)
            text((x0, y0 - 4), lab, wh(.5), F12); text((x1, y0 - 4), f"{A[-1, k]:.0f}", wh(.9), F12, anchor="ra")
            if len(z) > 1: d.line([(x0 + 2 * i, y0 + 52 - 34 * v) for i, v in enumerate(z)], fill=wh(.8), width=1)
        col = img[:FH:20].mean(1); top = max(col.max(), .05)
        for i, (r, _, b) in enumerate(col / top):
            for q, v, c in ((0, r, wa), (2, b, co)): d.line([(x0, TOP + 400 + i * 4.6 + q), (x0 + 122 * v, TOP + 400 + i * 4.6 + q)], fill=c(.75), width=1)
        return np.asarray(im)


# ------------------------------------------------------------ sound
def sound(track, events, path, sr=44100):
    """A low score in D. Every hit, roar and spark comes from the simulation's event log."""
    n = int(scenes.DURATION * sr); T = np.arange(n) / sr; A = np.array(track); ft = np.arange(len(A)) / FPS
    spd, sparks = (np.interp(T, ft, A[:, k]) for k in range(2)); st = {f.__name__: a for a, f in scenes.TIMELINE}
    R = np.random.default_rng(1); noise = R.normal(0, 1, (2, n + sr)); dry = np.zeros((2, n)); wet = np.zeros((2, n)); cl = lambda x: np.clip(x, 0, 1)
    def band(z, lo, hi):
        F = np.fft.rfft(z); f = np.fft.rfftfreq(z.shape[-1], 1 / sr); return np.fft.irfft(F / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4), z.shape[-1])
    def place(at, z, send=.3):
        i = int(at * sr); m = min(z.shape[-1], n - i)
        if m > 0: dry[:, i:i + m] += z[..., :m]; wet[:, i:i + m] += z[..., :m] * send
    def sub(amp, f0, f1, dur, k=7.):                              # pitch falls away under your feet
        u = np.arange(int(dur * sr)) / sr; f = f1 + (f0 - f1) * np.exp(-u * k); ph = 2 * np.pi * np.cumsum(f) / sr
        return np.tanh(np.sin(ph) * 2.2) * amp * np.exp(-u * 4 / dur) * np.minimum(u * 500, 1) * np.minimum((dur - u) * 20, 1)
    def drum(amp, f=52):
        u = np.arange(int(.9 * sr)) / sr; i = R.integers(0, sr // 2); skin = band(noise[:, i:i + len(u)], 60, 900) * np.exp(-u * 26) * .8
        return amp * (sub(1., f * 2.6, f, .9, 26) + skin)
    def brass(amp, dur, root=36.71, notes=(1, 1.4983, 2, 3)):     # the big low horn
        u = np.arange(int(dur * sr)) / sr; out = np.zeros((2, len(u))); e = np.minimum(u * 14, 1) * np.exp(-u * 2.6 / dur) * np.minimum((dur - u) * 8, 1)
        for q in notes:
            for d in (-.006, -.002, .003, .007):
                f = root * q * (1 + d); pan = .5 + d * 55
                for h in range(1, 15):
                    if f * h > 1500: break
                    o = np.sin(2 * np.pi * f * h * u + R.random() * 6.28) / h * np.exp(-h * (.10 + .5 * u / dur)) / q ** .4
                    out[0] += o * (1 - pan); out[1] += o * pan
        return np.tanh(out * e * .9) * amp
    def growl(amp, dur, f):
        u = np.arange(int(dur * sr)) / sr; w = 2 * np.pi * np.cumsum(f * (1 + .5 * np.exp(-u * 3) - .25 * u / dur)) / sr
        z = np.sin(w + 3.2 * np.sin(w * .5 + 2 * np.sin(2 * np.pi * 23 * u)) * np.exp(-u * 1.5)) * (.6 + .4 * np.sin(2 * np.pi * 17 * u))
        return np.tanh(z * 2) * amp * np.sin(np.pi * np.minimum(u / dur, 1) ** .5) ** 1.2
    # bed: D0/D1 drone, saturated so small speakers still hear its overtones
    env = np.interp(T, [0, 1.7, 5.2, 7.6, 10.2, 12.75, 12.8, 13.5, 13.55, 15.4, 17.5, 19.4, 20.4], [.15, .45, .6, .75, .8, 1.15, 0, 0, .8, .55, 1., 1., 0])
    ph = 2 * np.pi * np.cumsum(36.71 * (1 + .006 * np.sin(T * .9))) / sr; trem = .65 + .35 * np.sin(2 * np.pi * np.cumsum(5 + 9 * cl(sparks / 90)) / sr)
    dry += env * (.46 * np.sin(ph) + .20 * np.sin(ph * .75 + .4 * np.sin(ph * .5)))
    dry += np.tanh(np.stack([np.sin(ph * 2 * d) + .7 * np.sin(ph * 3 / d) + .5 * np.sin(ph * 4 * d) for d in (.998, 1.003)]) * 1.4) * env * trem * .10
    dry += band(noise, 40, 260)[:, :n] * env * cl(spd / 14) * trem * .55
    # drums: slow heart, then a march, then a stampede
    for k in range(4): place(1.7 + k * .9, drum(.45 + .06 * k, 44), .5)
    for k in range(8):
        at = 5.2 + k * .3; place(at, drum(.75 if k % 4 == 0 else .38 + .04 * k, 46 if k % 4 == 0 else 60), .35)
    for k in range(13): place(7.6 + k * .2125, drum(.7 if k % 4 == 2 else .34, 48 if k % 4 == 2 else 64), .3)
    at, gap, k = 10.2, .2, 0
    while at < 12.75: place(at, drum((.75 if k % 4 == 0 else .42) + .1 * (at - 10.2), 46 if k % 4 == 0 else 66), .25); at += gap; gap = max(gap * .955, .085); k += 1
    for k, a in enumerate((17.7, 18.3, 18.6, 18.9, 19.1, 19.25)): place(a, drum(.6 + .07 * k, 44), .5)
    # horns: D, D, Bb, C ... D
    for a, amp, dur, root in ((3.4, .38, 2., 36.71), (5.2, .42, 2.4, 29.14), (8.03, .55, 1.0, 36.71), (8.88, .55, 1.0, 34.65), (9.73, .62, 1.0, 32.70),
                              (10.2, .45, 1.3, 29.14), (11.5, .5, 1.3, 32.70), (13.5, .85, 3.2, 36.71), (17.7, .75, 1.9, 29.14)): place(a, brass(amp, dur, root), .6)
    # events
    for fr, kind, q in events:
        a = fr / FPS
        if kind == "strike":
            big = q > 2; place(a, sub(.55 + .35 * min(q, 2), 120 if big else 95, 23 if big else 30, 4.0 if big else .6 + 1.1 * q, 3.2 if big else 9), .4)
            u = np.arange(int((2.6 if big else .8) * sr)) / sr; place(a, band(noise[:, :len(u)], 40, 2600 if big else 1500) * np.exp(-u * (2.2 if big else 9)) * .5 * min(q, 1.6), .7)
            for f in (311, 523, 741, 1187): place(a, np.sin(2 * np.pi * f * u) * np.exp(-u * 11) * .035 * min(q, 1.2), 1.)   # blade on scale
        if kind == "roar":
            for c in ((0,), (1,), (0, 1))[q]: place(a, growl(.42, 1.5 + .3 * c, (58, 41)[c]), .7)
            place(a, sub(.5, 80, 29, 1.6), .4)
        if kind == "launch" and q < 9:
            u = np.arange(int(.1 * sr)) / sr; g = R.random(); place(a, np.array([[g], [1 - g]]) * .035 * np.exp(-u * 50) * np.sin(2 * np.pi * R.choice([294, 349, 440, 587]) * u), .8)
    # risers into the first blow and into the silence
    for a, b, amp in ((6.4, 8.03, .22), (11.0, 12.8, .5)):
        i, j = int(a * sr), int(b * sr); u = np.linspace(0, 1, j - i); w = 2 * np.pi * np.cumsum(55 * 2 ** (u * 1.5)) / sr
        dry[:, i:j] += amp * u ** 2.5 * (np.tanh(3 * np.sin(w)) * .35 + band(noise[:, i:j], 100, 3000) * .5)
    # choir: D minor rising out of the wreck, turning major when the two are one
    for k, (f, a) in enumerate(((73.42, 15.2), (110, 15.6), (146.8, 16.1), (174.6, 16.5), (185.0, 17.7), (220, 17.0), (293.7, 17.7))):
        e = np.interp(T, [a, a + 1.0, 19.35, 19.6], [0, 1, 1, 0]) * (np.interp(T, [17.5, 17.9], [1, 0]) if k == 3 else 1)
        for ch in (0, 1):
            for d in (-.004, .001, .005):
                w = 2 * np.pi * f * (1 + d * (1 if ch else -1)) * T + .10 * np.sin(2 * np.pi * (4.6 + k * .13) * T); z = (np.sin(w) + .45 * np.sin(2 * w) + .22 * np.sin(3 * w)) * e * .030 * (1 + .8 * cl((T - 17.7) * 2))
                dry[ch] += z; wet[ch] += z * .8
    place(19.4, sub(1., 90, 24, 1.15, 5), .3)
    # a very large room
    m = int(3.2 * sr); u = np.arange(m) / sr; ir = band(R.normal(0, 1, (2, m)), 45, 2200) * np.exp(-u * 2.1); ir /= np.sqrt((ir ** 2).sum(1, keepdims=True)); N = n + m
    out = dry + .55 * np.fft.irfft(np.fft.rfft(wet, N) * np.fft.rfft(ir, N), N)[:, :n]
    g = np.ones(n); i, j = int(12.8 * sr), int(13.5 * sr); g[i:j] = np.maximum(np.exp(-np.arange(j - i) / sr * 9), 0); g[j - int(.12 * sr):j] = 0
    g *= np.interp(T, [0, .02, 20.0, 20.55], [0, 1, 1, 0]); out = band(out, 21, 15000) * g
    # duck the room under the great blows, then drive the bus
    out = np.tanh(out * .95); out *= .92 / np.abs(out).max(); wavfile.write(path, sr, (out.T * 32767).astype(np.int16))


# ------------------------------------------------------------ main
def main():
    w, lens, hud, track = World(), Lens(), Hud(), []
    N = round(scenes.DURATION * FPS); want = None; near = lambda f: True
    if args.stills:
        os.makedirs(args.stills[0], exist_ok=True); want = {int(i) for i in args.stills[1:]}; N = max(want) + 1; warm = {f - k for f in want for k in range(7)}; near = lambda f: f in warm
    elif args.sound: near = lambda f: False
    else:
        tmp = tempfile.mkdtemp(); silent, wav = f"{tmp}/v.mp4", f"{tmp}/a.wav"
        ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", silent], stdin=subprocess.PIPE)
    full = np.zeros((H, W, 3), np.float32)
    for f in range(N):
        t = f / FPS; t0, fn = [z for z in scenes.TIMELINE if z[0] <= t + 1e-6][-1]; name = fn.__name__
        w.step(fn, t, max(t - t0, 0)); w.lamp = min(1, t * .8) * (0. if name == "rupture" else min(1, (t - t0) / 2) if name == "one" else 1.)
        spd = float(np.linalg.norm(w.v, axis=1).mean()); track.append((spd, len(w.on))); hud.track(w, spd)
        if near(f):
            if name == "rupture" and w.first: lens.trail[:] = 0
            full[:FH] = lens(w, {"void": .8, "breath": .85, "rupture": .5}.get(name, .42)); fr = hud(full, w, name, t, t - t0)
            if t >= scenes.BLACK: fr = np.zeros_like(fr)
            if want is None: ff.stdin.write(fr.tobytes())
            elif f in want: Image.fromarray(fr).save(f"{args.stills[0]}/{f:03d}.png")
        if f % 60 == 0: print(f, "/", N, name, flush=True)
    if args.sound: sound(track, w.events, args.sound)
    elif want is None:
        ff.stdin.close(); ff.wait(); sound(track, w.events, wav)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", silent, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "256k",
                        "-movflags", "+faststart", args.out], check=True)


if __name__ == "__main__":
    main()
