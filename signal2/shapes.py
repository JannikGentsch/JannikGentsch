"""Things the dust can become. Each entry is f(t, p) -> (N, 3) points, about one unit in size, y down."""
import numpy as np, numba as nb
TAU = 2 * np.pi


def build(n):
    R = np.random.default_rng(3); u, v, w, q = R.random((4, n)); S = {}; st = lambda *a: np.stack(a, 1).astype(np.float32); still = lambda c: (lambda t, p: c); g3 = R.normal(0, 1, (n, 3)); th = v * TAU
    # membrane: veins and holes, with a core
    ph = np.arccos(1 - 2 * u); r = np.where(w < .72, 1., np.where(w < .9, .55, .95 * q ** .5)); d = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], 1)
    f = np.abs(np.sin(d[:, 0] * 5 + 2 * np.sin(d[:, 1] * 4)) + np.sin(d[:, 1] * 6 + 2 * np.sin(d[:, 2] * 4)) + np.sin(d[:, 2] * 5 + 1)); keep = R.random(n) < np.exp(-f * 2.6) + .1; i = np.where(keep, np.arange(n), R.choice(np.flatnonzero(keep), n))
    S["cell"] = still(((d * r[:, None])[i] + g3 * .004).astype(np.float32))
    a = u * TAU; tb = .10 * np.sqrt(np.where(w < .7, 1, w)); b = np.floor(v * 14) / 14 * TAU + a * 9; rr = .68 + .28 * np.cos(7 * a) + tb * np.cos(b); S["knot"] = still(st(rr * np.cos(2 * a), .42 * np.sin(7 * a) + tb * np.sin(b), rr * np.sin(2 * a)) * 1.25)
    y = 2 * u - 1; a = y * 7.5 + np.where(v < .5, 0, np.pi); k = w > .62; yq = np.round(y * 30) / 30; l = 2 * q - 1; S["helix"] = still(st(np.where(k, .34 * np.cos(yq * 7.5) * l, .34 * np.cos(a)), np.where(k, yq, y), np.where(k, .34 * np.sin(yq * 7.5) * l, .34 * np.sin(a))) + (g3 * np.where(k, .003, .014)[:, None]).astype(np.float32))
    g = np.linspace(-1, 1, 6); c = g[R.integers(0, 6, (n, 3))]; c[np.arange(n), R.integers(0, 3, n)] = R.uniform(-1, 1, n); S["cube"] = still((c * .8 + g3 * .003).astype(np.float32))

    # gyro: nested rings with ticks. at unfold=0 they all lie edge-on in one line
    gk = R.choice(10, n, p=(np.arange(10) + 4) / (np.arange(10) + 4).sum()); gr0 = .16 + gk * .095; gt = np.where(w < .62, th, np.floor(v * (24 + gk * 8)) / (24 + gk * 8) * TAU); gd = np.where(w < .62, np.where(q < .5, 0, .016), .016 + .045 * u * (1 + (np.floor(v * (24 + gk * 8)) % 4 == 0)))
    def gyro(t, p):
        r = (gr0 + gd) * (.75 + .25 * p.unfold) * (1 + .10 * p.bands[gk + 2] * p.unfold); X, Y, Z = r * np.cos(gt), 0 * r, r * np.sin(gt); wrap = lambda q: (q + np.pi) % TAU - np.pi; ra = (.35 + .07 * gk) * (1 - 2 * (gk % 2)); t0 = p.since; a = p.unfold * (wrap(.35 + gk * .31 + t0 * ra) + (t - t0) * ra); b = p.unfold * (wrap(gk * .7 + t0 * .23) + (t - t0) * .23); Y, Z = Y * np.cos(a) - Z * np.sin(a), Y * np.sin(a) + Z * np.cos(a); X, Y = X * np.cos(b) - Y * np.sin(b), X * np.sin(b) + Y * np.cos(b); return st(X, Y, Z) + (g3 * .002).astype(np.float32)
    S["gyro"] = gyro

    # chladni: sand on a sounding plate, gathering where nothing moves
    fld = lambda x, y, a, b: np.cos(a * np.pi * x) * np.cos(b * np.pi * y) - np.cos(b * np.pi * x) * np.cos(a * np.pi * y); MODES = [(1, 3), (2, 5), (3, 4), (1, 6), (4, 7), (3, 8), (5, 6), (2, 9)]; CH = []
    for a, b in MODES:
        x, y = R.uniform(-1, 1, (2, n * 8)); k = np.flatnonzero(R.random(n * 8) < np.exp(-(fld(x, y, a, b) / .07) ** 2))[:int(n * .72)]; k = R.choice(k, int(n * .72)); k = k[np.argsort(np.floor(np.argsort(np.argsort(x[k])) / len(k) * 40) * 4 + y[k])]; gx, gy = R.uniform(-1, 1, (2, n - len(k))); m = R.random(len(gx)) < .5; gx = np.where(m, np.round(gx * 14) / 14, gx); gy = np.where(m, gy, np.round(gy * 14) / 14); CH.append((np.r_[x[k], gx], np.r_[y[k], gy], np.r_[np.zeros(len(k)), fld(gx, gy, a, b)]))
    def chladni(t, p): x, y, h = CH[int(p.mode) % 8]; return st(x, .16 * h * np.sin(t * TAU / 1.5), y)
    S["chladni"] = chladni

    # hopf: linked circles filling space, turning through each other; grow draws them
    lat = R.choice(5, n, p=[.10, .16, .22, .26, .26]); fn = np.array([6, 12, 18, 24, 30])[lat]; hp = np.floor(v * fn) / fn * TAU; ht = np.array([.35, .75, 1.15, 1.55, 1.95])[lat]
    def hopf(t, p):
        ps = np.minimum(u, p.grow * 1.02) * TAU; a, b = np.cos(ht / 2), np.sin(ht / 2); f = hp + t * .25; x1, x2, x3, x4 = a * np.cos(ps + f), a * np.sin(ps + f), b * np.cos(ps), b * np.sin(ps); c = t * .22; x1, x4 = x1 * np.cos(c) - x4 * np.sin(c), x1 * np.sin(c) + x4 * np.cos(c); k = 1 / (1.06 - x4); X, Y, Z = x1 * k, x2 * k, x3 * k; r = np.sqrt(X * X + Y * Y + Z * Z) + 1e-6; g = 1.15 * np.tanh(r * .62) / r; return st(X * g, Z * g, Y * g) + (g3 * .0022).astype(np.float32)
    S["hopf"] = hopf

    # harmonograph: a family of swinging curves; the ratios change with mode
    RAT = [(2, 3, 5), (3, 4, 2), (3, 5, 4), (5, 6, 3), (4, 7, 2), (5, 8, 3), (3, 7, 5), (2, 5, 3)]; fam = np.floor(v * 26) / 26
    def harmon(t, p): a, b, c = RAT[int(p.mode) % 8]; s = u * TAU; k = 1 - .34 * fam; return st(k * np.sin(a * s + fam * .9 + t * .23), k * np.sin(b * s + t * .31), k * np.sin(c * s + fam * 1.4 - t * .19)) * .92 + (g3 * .002).astype(np.float32)
    S["harmon"] = harmon

    # tesseract
    C = np.array([[x, y, z, k] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1) for k in (-1, 1)], float); E = [(a, b) for a in range(16) for b in range(a + 1, 16) if np.abs(C[a] - C[b]).sum() == 2]; ed = np.array(E)[R.integers(0, 32, n)]; P4 = C[ed[:, 0]] + (C[ed[:, 1]] - C[ed[:, 0]]) * u[:, None]; m = w > .9; P4[m] *= (np.floor(q[m] * 5) / 5)[:, None]
    def tess(t, p):
        x, y, z, k = P4.T; a, b = p.spin4, p.spin4 * .61; x, k = x * np.cos(a) - k * np.sin(a), x * np.sin(a) + k * np.cos(a); y, z = y * np.cos(b) - z * np.sin(b), y * np.sin(b) + z * np.cos(b); y, k = y * np.cos(b) - k * np.sin(b), y * np.sin(b) + k * np.cos(b); f = 1.35 / (2.6 - k); return st(x * f, y * f, z * f) + (g3 * .004).astype(np.float32)
    S["tesseract"] = tess

    # strange attractor (Aizawa); points run along it
    @nb.njit
    def aizawa(m):
        o = np.empty((m, 3), np.float32); x, y, z = .1, 0., 0.
        for i in range(m + 2000):
            dx = (z - .7) * x - 3.5 * y; dy = 3.5 * x + (z - .7) * y; dz = .6 + .95 * z - z ** 3 / 3 - (x * x + y * y) * (1 + .25 * z) + .1 * z * x ** 3; x += dx * .004; y += dy * .004; z += dz * .004
            if i >= 2000: o[i - 2000] = x, z - .6, y
        return o
    AZ = aizawa(700_000); ai = R.integers(0, 700_000, n); S["attractor"] = lambda t, p: AZ[(ai + int(t * 260)) % 700_000] * .82

    # galaxy
    gr = R.gamma(1.6, .22, n).clip(.02, 1.25); arm = np.floor(v * 3) * TAU / 3 + np.log(gr + .06) * 2.7 + R.normal(0, .10 + .22 * w, n); gz = R.normal(0, .03, n) + np.where(gr < .2, R.normal(0, .07, n), 0)
    S["galaxy"] = lambda t, p: st(gr * np.cos(arm + t * .35 / (gr + .35)), gz, gr * np.sin(arm + t * .35 / (gr + .35)))

    # tunnel: seen from inside, sliding past
    tz = u * 3600; ring = np.round(tz / 150) * 150; m1 = w < .72; tz = np.where(m1, ring, tz); tt = np.where(m1, th, np.floor(v * 12) / 12 * TAU)
    def tunnel(t, p):
        z = (tz - p.slid) % 3600; k = np.minimum((np.abs((tt / TAU * 32) % 32 - 16)).astype(int), 15); r = 1 + .45 * p.bands[k] * p.spec * np.sin(tz * .01) ** 2 + .12 * np.sin(tt * 3 + tz * .004); bend = ((z - 300) / 3300) ** 2
        return st(r * np.cos(tt + z * .0006) + bend * .8 * np.sin(t * .6), r * np.sin(tt + z * .0006) + bend * .7 * np.cos(t * .47), (z - 420) / 420)
    S["tunnel"] = tunnel

    # silk: one woven band, twisting through itself
    su, sv = u * 2 - 1, v * 2 - 1; sv = np.where(w < .50, np.round(sv * 9) / 9, np.where(w < .62, np.sign(sv), sv)); su = np.where((w > .62) & (w < .86), np.round(su * 36) / 36, su)
    def silk(t, p):
        tw = 1.5 * np.sin(su * 1.7 + t * .45) + su * 1.6 + t * .15; wd = .40 * (1 - .55 * su ** 4) * (1 + .15 * np.sin(su * 7 - t * 2)); cy_ = .30 * np.sin(su * 2.9 - t * 1.05) + .05 * np.sin(su * 9 + sv * 2 - t * 2.1); cz = .34 * np.cos(su * 2.3 + t * .6); return st(1.12 * su + .1 * np.sin(sv * 2 + t), cy_ + sv * wd * np.cos(tw), cz + sv * wd * np.sin(tw)) + (g3 * .002).astype(np.float32)
    S["silk"] = silk

    # crystal: a sphere of triangles around a bright core; unfold drives the facets apart and turns them
    G = (1 + 5 ** .5) / 2; V = np.array([[-1, G, 0], [1, G, 0], [-1, -G, 0], [1, -G, 0], [0, -1, G], [0, 1, G], [0, -1, -G], [0, 1, -G], [G, 0, -1], [G, 0, 1], [-G, 0, -1], [-G, 0, 1]]); V /= np.linalg.norm(V[0]); FC = [(a, b, c) for a in range(12) for b in range(a + 1, 12) for c in range(b + 1, 12) if max(np.linalg.norm(V[a] - V[b]), np.linalg.norm(V[b] - V[c]), np.linalg.norm(V[a] - V[c])) < 1.1]
    T3 = []
    for a, b, c in FC: a, b, c = V[a], V[b], V[c]; T3 += [(a, b, c)]
    T3 = np.array(T3); cen = T3.mean(1); nor = cen / np.linalg.norm(cen, axis=1)[:, None]; fi = R.integers(0, 20, n); i0 = R.integers(0, 3, n); lay = np.where(w < .74, 0, np.where(w < .94, 1, 2)); A_, B_, C_ = T3[fi, i0], T3[fi, (i0 + 1) % 3], T3[fi, (i0 + 2) % 3]; e_ = A_ + (B_ - A_) * u[:, None]; s1 = np.where(q < .42, .004 * w, np.where(q < .72, np.floor(v * 3) / 3 * .75, v ** .5))[:, None]; loc = (e_ - cen[fi]) * (1 - s1) * .97; fo, fc = nor[fi], cen[fi]; tw_ = R.uniform(-1, 1, 20)[fi]; far = R.uniform(.7, 1.25, 20)[fi]
    def crystal(t, p):
        o = p.unfold; ang = (o * 2.2 * tw_ + (lay == 1) * .5)[:, None]; L = loc * np.cos(ang) + np.cross(fo, loc) * np.sin(ang); tip = (o * 1.3 * tw_)[:, None]; k = np.cross(fo, [.36, .48, .8]); k /= np.linalg.norm(k, axis=1)[:, None]; L = L * np.cos(tip) + np.cross(k, L) * np.sin(tip) + k * (k * L).sum(1)[:, None] * (1 - np.cos(tip)); sc = np.array([.74, .36, .13])[lay]; push = 1 + o * far * np.array([1., 1.5, .4])[lay]; return ((fc * push[:, None] + L) * sc[:, None] + g3 * .0022).astype(np.float32)
    S["crystal"] = crystal

    # columns: 10 x 10 bars, each one a band of the spectrum
    ix, iz = R.integers(0, 10, (2, n)); hs = .55 + .45 * np.sin(ix * 2.3 + iz * 1.7); bi = np.clip((np.hypot(ix - 4.5, iz - 4.5) * 2.3).astype(int), 0, 15); side = R.integers(0, 4, n); uu = np.where(w < .55, np.round(u), u); cx = np.where(side % 2 == 0, uu, side // 2); cz = np.where(side % 2 == 0, side // 2, uu); hh = np.where((w > .55) & (w < .8), np.floor(q * 5) / 5, np.where(w >= .8, 1., q))
    def columns(t, p): H = (.10 + .60 * p.bands[bi]) * hs; return st((ix - 4.5 + (cx - .5) * .60) / 5, .45 - hh * H, (iz - 4.5 + (cz - .5) * .60) / 5)
    S["columns"] = columns

    return S
