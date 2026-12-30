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

    # bird
    sp = R.uniform(-1, 1, n); sp = np.sign(sp) * np.abs(sp) ** .8; fe = np.floor(v * 9) / 9
    def bird(t, p):
        s = np.abs(sp); ph = t * TAU / 1.5; flap = np.sin(ph - s * 1.3); ch = .36 * (1 - s ** 2.2) + .06; X = sp * 1.15 * (1 - .10 * np.abs(flap)); Z = -.30 * s ** 1.6 + (fe - .3) * ch * 1.25 - .10; Y = -.48 * s ** 1.35 * flap + .05 * np.sin(ph) + .02 * np.sin(fe * 20)
        m = w > .80; b = u * 2 - 1; rr = .085 * np.sqrt(np.clip(1 - b * b, 0, 1)); X = np.where(m, rr * np.cos(th), X); Y = np.where(m, rr * np.sin(th) + .05 * np.sin(ph), Y); Z = np.where(m, b * .52 - .05, Z); m = w > .93; X = np.where(m, (v - .5) * .5 * u, X); Y = np.where(m, .05 * np.sin(ph - 1) * u, Y); Z = np.where(m, -.5 - u * .38, Z); return st(X, Y, -Z)
    S["bird"] = bird

    # city: 10 x 10 towers, each one a band of the spectrum
    ix, iz = R.integers(0, 10, (2, n)); hs = .55 + .45 * np.sin(ix * 2.3 + iz * 1.7); bi = np.clip((np.hypot(ix - 4.5, iz - 4.5) * 2.3).astype(int), 0, 15); side = R.integers(0, 4, n); uu = np.where(w < .55, np.round(u), u); cx = np.where(side % 2 == 0, uu, side // 2); cz = np.where(side % 2 == 0, side // 2, uu); hh = np.where((w > .55) & (w < .8), np.floor(q * 5) / 5, np.where(w >= .8, 1., q))
    def city(t, p): H = (.10 + .60 * p.bands[bi]) * hs; return st((ix - 4.5 + (cx - .5) * .60) / 5, .45 - hh * H, (iz - 4.5 + (cz - .5) * .60) / 5)
    S["city"] = city

    # a body: tapered limbs on a skeleton, posed by the beat
    J = dict(torso=("pel", "neck", .135, .165), hips=("hipL", "hipR", .100, .100), head=("skull", "crown", .085, .085), aL=("shL", "elL", .052, .042), bL=("elL", "haL", .040, .026), aR=("shR", "elR", .052, .042), bR=("elR", "haR", .040, .026), lL=("hipL", "knL", .080, .055), mL=("knL", "anL", .054, .034), lR=("hipR", "knR", .080, .055), mR=("knR", "anR", .054, .034), fL=("anL", "toL", .034, .028), fR=("anR", "toR", .034, .028))
    wt = np.array([5.2, 1, 1.9, 1.5, 1.2, 1.5, 1.2, 2.4, 1.9, 2.4, 1.9, .5, .5]); bone = R.choice(13, n, p=wt / wt.sum()); names = list(J); bs = R.uniform(-1, 1, n)
    #        arm L (shoulder, elbow)  arm R   lean  hip  knee L  knee R   (angles from hanging down, outward)
    POSES = np.array([[2.6, .3, .6, 1.4, .10, .10, .1, .7], [1.5, 1.5, 1.5, 1.5, -.05, -.12, .5, .5], [.6, 1.4, 2.6, .3, -.12, -.12, .7, .1], [2.7, -.5, 2.7, -.5, 0, .0, .15, .15], [1.57, 0, .3, 2.2, .18, .16, .0, 1.0], [.9, 2.3, .9, 2.3, .0, .10, .6, .6], [.3, 2.2, 1.57, 0, -.18, -.16, 1.0, .0], [2.2, .9, 2.2, .9, .05, 0, .3, .3]])
    STILL = np.array([.13, .10, .13, .10, 0, 0, .02, .02]); LIFT = np.array([1.95, .25, 1.95, .25, 0, 0, .02, .02])
    def body(t, p):
        if p.mode == "dance": b = p.t / .375; k = int(b); e = min((b - k) / .45, 1); e = e * e * (3 - 2 * e); P = POSES[(k * 3) % 8] * (1 - e) + POSES[(k * 3 + 3) % 8] * e; bob = .05 * np.sin((b - k) * np.pi)
        else: P = STILL * (1 - p.lift) + LIFT * p.lift; bob = .006 * np.sin(p.t * 1.6)
        aL, eL, aR, eR, lean, hip, kL, kR = P; v3 = lambda x, y, z=0.: np.array([x, y, z], float); D = lambda s, a, z=0.: v3(s * np.sin(a), np.cos(a), z); pel = v3(hip * .5, -.02 + .10 * max(min(kL, kR), 0) + bob); neck = pel + v3(np.sin(lean) * .5, -.50 * np.cos(lean)); ax = v3(np.cos(lean), np.sin(lean)); q_ = {}
        q_.update(pel=pel, neck=neck, skull=neck + v3(np.sin(lean) * .1, -.15), crown=neck + v3(np.sin(lean) * .16, -.235, -.01 * p.lift), hipL=pel - v3(.085, -.03), hipR=pel + v3(.085, .03))
        for s, n_, a_, e_ in ((-1, "L", aL, eL), (1, "R", aR, eR)): sh = neck + ax * s * .185 + v3(0, .055); el = sh + D(s, a_, -.08) * .27; q_["sh" + n_] = sh; q_["el" + n_] = el; q_["ha" + n_] = el + D(s, a_ + e_, -.2) * .27
        for s, n_, k_ in ((-1, "L", kL), (1, "R", kR)): hp = q_["hip" + n_]; kn = hp + v3(s * (.03 + .16 * k_), .42 * np.cos(k_ * .5), -.30 * k_); an = kn + v3(s * .02 - s * .05 * k_, .43 * np.cos(k_ * .35), .28 * k_); q_["kn" + n_] = kn; q_["an" + n_] = an; q_["to" + n_] = an + v3(s * .04, .035, -.13)
        A = np.array([q_[J[k][0]] for k in names]); B = np.array([q_[J[k][1]] for k in names]); r0 = np.array([J[k][2] for k in names]); r1 = np.array([J[k][3] for k in names]); d = B - A; L = np.linalg.norm(d, axis=1) + 1e-6; d /= L[:, None]; side = np.tile(ax, (13, 1)); side -= d * (side * d).sum(1)[:, None]; bad = np.linalg.norm(side, axis=1) < .2; side[bad] = [0, 0, 1]; side -= d * (side * d).sum(1)[:, None]; side /= np.linalg.norm(side, axis=1)[:, None]; bi_ = np.cross(d, side); flat = np.ones(13); flat[0] = .62
        s = bs * .5 + .5; j = bone; rr = r0[j] * (1 - s) + r1[j] * s; cap = np.sqrt(np.clip(1 - np.clip((np.abs(bs) - .72) / .28, 0, 1) ** 2, 0, 1)); cap = np.where(j == 2, np.sqrt(1 - bs * bs), cap); ext = np.where(j == 2, .085, np.where(j == 1, .07, .045)); rr = rr * cap * np.where(w < .8, 1, q ** .5); X = A[j] + d[j] * (s * L[j] + bs * ext)[:, None] + side[j] * (rr * np.cos(th))[:, None] + bi_[j] * (rr * np.sin(th) * flat[j])[:, None]; return (X * 1.18 + [0, .02, 0]).astype(np.float32)
    S["body"] = body
    return S
