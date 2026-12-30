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

    # eye: iris fibres, pupil rim, lids; whatever the lid covers gathers along its edge
    fib = np.floor(v * 190) / 190 * TAU + R.normal(0, .004, n); rad = u ** .8; kind = w; ex = R.uniform(-1.35, 1.35, n); ey = R.uniform(-1, 1, n); lash = np.floor(q * 46) / 46 * 2.5 - 1.25
    def eye(t, p):
        lid, pu = p.lid, p.pupil; ro = .60; r = pu + (ro - pu) * rad; a = fib + .10 * np.sin(rad * 9 + fib * 6); X = r * np.cos(a); Y = r * np.sin(a); Z = -.10 * (1 - rad)
        m = kind > .60; X = np.where(m, pu * np.cos(th), X); Y = np.where(m, pu * np.sin(th), Y); m = kind > .66; X = np.where(m, ro * np.cos(th), X); Y = np.where(m, ro * np.sin(th), Y)
        edge = lambda x: .74 * lid * np.clip(1 - (x / 1.35) ** 2, 0, 1) ** .8; m = kind > .72; X = np.where(m, ex, X); s = np.sign(ey); Y = np.where(m, s * edge(ex), Y); m = kind > .84; Y = np.where(m, Y + s * .035 * np.floor(1 + 4 * q) * (.4 + lid), Y); e = edge(X); Y = np.where(kind <= .72, np.clip(Y, -e, e), Y)
        m = kind > .93; h = rad * (.13 + .10 * lid); X = np.where(m, lash * (1 + h * .7), X); Y = np.where(m, -edge(lash) - h, Y); return st(X, Y, np.where(kind <= .72, Z, .16 * X * X))
    S["eye"] = eye

    # jellyfish
    ten = R.integers(0, 22, n); ta = ten / 22 * TAU; tl = u ** .8
    def jelly(t, p):
        beat = np.sin(t * TAU / 1.5); sq = 1 + .16 * beat; rr = np.sin(u * 1.75) * .62 * (1 + (sq - 1) * u ** 2 * 1.6); rib = np.where(v < .55, np.floor(v / .55 * 28) / 28 * TAU, th); X = rr * np.cos(rib); Z = rr * np.sin(rib); Y = -.62 * np.cos(u * 1.75) * (1.05 - .1 * beat) - .1
        m = w > .52; ph = tl * 7 - t * 2.6 + ten; R0 = .56 * (1 + (sq - 1)) * (1 - .35 * tl); X = np.where(m, R0 * np.cos(ta) + .07 * tl * np.sin(ph), X); Z = np.where(m, R0 * np.sin(ta) + .07 * tl * np.cos(ph * .8), Z); Y = np.where(m, tl * 1.25, Y)
        m = w > .88; ph = tl * 9 - t * 3 + np.floor(v * 4); rr = .10 + .10 * np.sin(tl * 24 + t * 2); X = np.where(m, rr * np.cos(np.floor(v * 4) * 1.57 + q) + .06 * np.sin(ph), X); Z = np.where(m, rr * np.sin(np.floor(v * 4) * 1.57 + q), Z); Y = np.where(m, -.3 + tl * 1.15, Y); return st(X, Y - .15, Z)
    S["jelly"] = jelly

    # tree
    seg = []
    def branch(o, d, L, lv, b0):
        e = o + d * L; seg.append((o, e, lv, b0, b0 + 1 / 9)); 
        if lv < 8:
            for _ in range(2 if lv else 3): k = d + R.normal(0, .42 if lv else .3, 3); k[1] -= .12; k /= np.linalg.norm(k); branch(e, k, L * R.uniform(.70, .84), lv + 1, b0 + 1 / 9)
    branch(np.array([0, .95, 0.]), np.array([0, -1., 0]), .46, 0, 0.); A, B = np.array([s[0] for s in seg]), np.array([s[1] for s in seg]); lv = np.array([s[2] for s in seg]); b0 = np.array([s[3] for s in seg]); pr = np.linalg.norm(B - A, axis=1) * (1.55 ** -lv + .10); j = R.choice(len(seg), n, p=pr / pr.sum())
    trunk = .036 * .62 ** lv[j]; TP = A[j] + (B - A)[j] * u[:, None] + g3 * trunk[:, None] * .6; TB = b0[j] + u / 9
    def tree(t, p): X = TP.copy(); h = np.clip(.95 - X[:, 1], 0, 2); X[:, 0] += .035 * h ** 2 * np.sin(t * 1.3 + X[:, 1] * 2); m = TB > p.grow * 1.05; X[m] = [0, .95, 0]; X[m] += g3[m] * [.35, .01, .35]; return X.astype(np.float32)
    S["tree"] = tree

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

    # whale: head at +x, swimming; grooves along the belly, flukes, long fins
    ws = u ** .9; line = w < .50; wa = np.where(line, np.floor(v * 34) / 34 * TAU, th); part = q
    prof = lambda s: .245 * np.clip(s / .30, 0, 1) ** .42 * np.clip((1.02 - s) / .72, 0, 1) ** 1.25 + .012
    def whale(t, p):
        ph = t * TAU / 3; swim = lambda s: .16 * np.clip(s - .25, 0, 1) ** 1.5 * np.sin(ph - s * 2.6) * 2.2 + .02 * np.sin(ph); r = prof(ws); X = 1.05 - 2 * ws; low = np.clip(np.sin(wa), 0, 1); Y = r * np.sin(wa) * (.92 + .16 * low * (ws < .45)) + swim(ws); Z = r * np.cos(wa) * .95
        m = part > .80; k = v * 2 - 1; c = u ** .7; edge = np.where(w < .5, np.round(c * 5) / 5, c); X = np.where(m, -.86 - .30 * np.abs(k) ** 1.5 - .20 * (1 - edge) * (1 - np.abs(k) ** 1.7), X); Y = np.where(m, swim(1.) + .10 * np.abs(k) * np.sin(ph - 3.4), Y); Z = np.where(m, k * .42, Z)
        m = part > .88; sd = np.where(v < .5, -1, 1); k = (v * 2) % 1; X = np.where(m, .44 - .34 * k - .15 * (edge - .5) * (1 - k ** 3), X); Y = np.where(m, .13 + .20 * k + .16 * k * np.sin(ph * .5 + .6), Y); Z = np.where(m, sd * (.20 + .46 * k), Z)
        m = part > .955; k = u; X = np.where(m, 1.03 - .52 * k, X); Y = np.where(m, .02 + .10 * np.sin(k * 2.6) + swim(.0), Y); Z = np.where(m, sd * prof(.01 + .26 * k) * .97, Z); m = part > .99; X = np.where(m, .50, X); Y = np.where(m, .035, Y); Z = np.where(m, sd * .238, Z); return st(X, Y, Z) + (g3 * .0025).astype(np.float32)
    S["whale"] = whale

    # flower: four whorls of petals that open one after the other; bud at unfold=0
    wh = R.choice(4, n, p=[.16, .22, .29, .33]); num = np.array([5, 6, 8, 9])[wh]; pet = np.floor(v * num); pa = pet / num * TAU + wh * .55; kind2 = R.random(n); across = R.uniform(-1, 1, n); across = np.where(kind2 < .42, np.round(across * 4.5) / 4.5, np.where(kind2 < .62, np.sign(across), across)); pl = np.array([.52, .72, .94, 1.12])[wh]; uu2 = u ** .85
    def flower(t, p):
        o = np.clip(p.unfold * 1.45 - .15 * (3 - wh), 0, 1.08); o = o * o * (3 - 2 * np.minimum(o, 1)); A0 = .62 + .35 * o; B0 = -1.45 + 2.35 * o; B0 = np.where(np.abs(B0) < .05, .05, B0); L = pl * uu2; aa = A0 + B0 * uu2; r = .035 + pl * (np.cos(A0) - np.cos(aa)) / B0; h = pl * (np.sin(aa) - np.sin(A0)) / B0
        wid = pl * .36 * np.sin(np.pi * np.clip(uu2, 0, 1) ** .75) ** .8 * across * (1.05 - .15 * o); an = pa + (1 - o) * uu2 * .9; r2 = r - .5 * wid * wid / (np.abs(r) + .16) * (1.3 - .7 * o); X = r2 * np.cos(an) - wid * np.sin(an); Z = r2 * np.sin(an) + wid * np.cos(an); Y = -h - .10 * (across ** 2) * uu2 * o
        m = kind2 > .93; k = np.floor(v * 40) * 2.39996; sr = .22 * np.sqrt((np.floor(v * 40) + .5) / 40) * (.4 + .6 * p.unfold); s_ = np.where(w > .5, 1., uu2); X = np.where(m, sr * np.cos(k) * s_, X); Z = np.where(m, sr * np.sin(k) * s_, Z); Y = np.where(m, -.34 * s_, Y)
        m = kind2 > .965; k = u; X = np.where(m, .05 * np.sin(k * 3 + t * .6) * k, X); Z = np.where(m, .015 * np.cos(th), Z); Y = np.where(m, k * 1.5, Y); return st(X, Y + .30, Z) + (g3 * .003).astype(np.float32)
    S["flower"] = flower

    # city: 10 x 10 towers, each one a band of the spectrum
    ix, iz = R.integers(0, 10, (2, n)); hs = .55 + .45 * np.sin(ix * 2.3 + iz * 1.7); bi = np.clip((np.hypot(ix - 4.5, iz - 4.5) * 2.3).astype(int), 0, 15); side = R.integers(0, 4, n); uu = np.where(w < .55, np.round(u), u); cx = np.where(side % 2 == 0, uu, side // 2); cz = np.where(side % 2 == 0, side // 2, uu); hh = np.where((w > .55) & (w < .8), np.floor(q * 5) / 5, np.where(w >= .8, 1., q))
    def city(t, p): H = (.10 + .60 * p.bands[bi]) * hs; return st((ix - 4.5 + (cx - .5) * .60) / 5, .45 - hh * H, (iz - 4.5 + (cz - .5) * .60) / 5)
    S["city"] = city

    return S
