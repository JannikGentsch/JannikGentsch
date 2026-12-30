"""Point-cloud worlds. Each fits the unit disc and leaves a clearing for the next world.

A generator returns (xyz, mix, along, child): position, colour mix 0..1,
position along its fibre 0..1 (light travels on it), and where the next world sits."""
import numpy as np

TAU = 2 * np.pi
N = 90_000


def polar(r, a, z=0.): return np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, r.shape)], 1)


def iris(R):
    m = R.integers(260, 480); j = R.integers(0, m, N); u = R.random(N) ** .8; r = .15 + .85 * u * (.72 + .28 * R.random(m)[j])
    a = j / m * TAU + .06 * np.sin(r * R.uniform(7, 13) + (R.random(m) * TAU)[j]) + .10 * np.sin(r * 4)
    k = R.random(N) < .16; r[k] = R.choice([.15, .36, .39, .98], k.sum()) + R.normal(0, .004, k.sum()); a[k] = R.random(k.sum()) * TAU
    r[k] *= 1 + .03 * np.sin(a[k] * 9)
    return polar(r, a, .10 * np.sin(r * 5)), r, u, (0, 0)


def galaxy(R):
    n = R.integers(2, 6); u = R.random(N); r = .10 + .9 * u ** .75; arm = R.integers(0, n, N); tw = R.uniform(2.2, 3.6)
    a = arm * TAU / n + np.log(r) * tw + R.normal(0, .20, N) * (R.random(N) ** 1.5)
    k = R.random(N) < .18; a[k] = R.random(k.sum()) * TAU
    return polar(r, a, R.normal(0, .05, N) * (1.2 - r)), np.clip(r + R.normal(0, .15, N), 0, 1), 1 - u, (0, 0)


def lines(R, A, B, n, bow=.12):
    """n points on slightly bowed segments A[i]..B[i], density proportional to length."""
    L = np.linalg.norm(B - A, axis=1); i = R.choice(len(A), n, p=L / L.sum()); u = R.random(n); d = (B - A)[i]
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) * ((R.random(len(A)) - .5) * bow)[i][:, None]
    return A[i] + d * u[:, None] + nrm * np.sin(np.pi * u)[:, None], i, u


def scatter(R, n):
    """Evenly spread points in a disc (best-candidate relaxation)."""
    p = polar(np.sqrt(R.random(n)) * .98, R.random(n) * TAU)[:, :2]
    for _ in range(14):
        d = p[:, None] - p[None]; q = (d ** 2).sum(-1) + 1e-4; p = p + (d / q[..., None] * np.exp(-q * n * .5)[..., None]).sum(1) * .25 / n
        p /= np.maximum(np.linalg.norm(p, axis=1, keepdims=True) / .98, 1)
    return p


def cells(R):
    from scipy.spatial import Voronoi
    s = scatter(R, 95); V = Voronoi(np.vstack([s, polar(np.full(50, 1.25), np.arange(50) / 50 * TAU)[:, :2]]))
    e = np.array([q for q in V.ridge_vertices if -1 not in q]); A, B = V.vertices[e[:, 0]], V.vertices[e[:, 1]]
    ok = (np.linalg.norm(A, axis=1) < 1.1) & (np.linalg.norm(B, axis=1) < 1.1); m = int(N * .62); x, i, u = lines(R, A[ok], B[ok], m, .2)
    x = x + R.normal(0, .0035, x.shape); j = R.integers(0, len(s), N - m); a = R.random(N - m) * TAU; q = R.random(N - m)
    rr = np.where(q < .55, .026, .026 * np.sqrt(R.random(N - m))) * (1 + .5 * R.random(len(s))[j]); rr = np.where(q > .85, .062, rr)
    y = s[j] + np.stack([np.cos(a), np.sin(a)], 1) * (rr * (1 + .12 * np.sin(a * 3 + j)))[:, None]
    c = s[np.argmin(np.linalg.norm(s, axis=1))]; X = np.vstack([x, y])
    return np.c_[X, .12 * np.sin(X[:, 0] * 4) * np.cos(X[:, 1] * 4)], np.r_[.15 + .2 * u, .7 + .3 * q], np.r_[u, q], c


def knot(R):
    p, q = [(2, 5), (3, 7), (3, 8), (4, 9), (5, 7), (2, 9)][R.integers(6)]; f = R.random(N) * TAU; s = R.integers(0, 16, N); w = s / 16 * TAU + f * R.integers(5, 14)
    t = .055 + .03 * np.sin(f * q); r = .66 + .27 * np.cos(q * f / 1.) + t * np.cos(w); z = .27 * np.sin(q * f) + t * np.sin(w)
    return polar(r * 1.0, f * p, z), .5 + .5 * np.sin(q * f), (f / TAU * 4) % 1, (0, 0)


def geodesic(R):
    g = (1 + 5 ** .5) / 2; v = np.array([(a, b * g, 0) for a in (-1, 1) for b in (-1, 1)], float); v = np.vstack([v, v[:, [2, 0, 1]], v[:, [1, 2, 0]]]); v /= np.linalg.norm(v[0])
    from scipy.spatial import ConvexHull
    for _ in range(R.integers(2, 4)):
        T = v[ConvexHull(v).simplices]; m = np.vstack([T[:, 0] + T[:, 1], T[:, 1] + T[:, 2], T[:, 2] + T[:, 0]]); v = np.vstack([v, np.unique(np.round(m / np.linalg.norm(m, axis=1, keepdims=True), 9), axis=0)])
    T = ConvexHull(v).simplices; e = np.unique(np.sort(np.vstack([T[:, :2], T[:, 1:], T[:, [0, 2]]]), 1), axis=0); i = R.integers(0, len(e), N); u = R.random(N)
    x = v[e[i, 0]] * (1 - u)[:, None] + v[e[i, 1]] * u[:, None]; x /= np.linalg.norm(x, axis=1, keepdims=True); k = R.random(N); x[k < .16] = v[R.integers(0, len(v), (k < .16).sum())] + R.normal(0, .006, ((k < .16).sum(), 3))
    sh = np.where(k > .72, .52, 1.); return x * sh[:, None], np.where(k > .72, .9, .5 + .5 * x[:, 2]), u, (0, 0)


def mycelium(R):
    P = []; n = R.integers(7, 12); a = np.arange(n) / n * TAU + R.normal(0, .15, n); x = np.stack([np.cos(a), np.sin(a)], 1) * .13; st = .115
    for g in range(9):
        for s in range(4):                       # wander, drawn outward
            out = np.arctan2(x[:, 1], x[:, 0]); a = a + R.normal(0, .24, len(a)) + .22 * np.sin(out - a); y = x + np.stack([np.cos(a), np.sin(a)], 1) * st / 4 * R.uniform(.7, 1.2, (len(a), 1)); P.append((x, y, np.full(len(a), (g + s / 4) / 9))); x = y
        if len(a) < 900: f = R.uniform(.25, .6, len(a)); x = np.vstack([x, x]); a = np.r_[a - f, a + f]
        keep = R.random(len(a)) < (.96 if g < 4 else .72); x, a = x[keep], a[keep]
    A, B, G = (np.concatenate(z) for z in zip(*P)); L = np.linalg.norm(B - A, axis=1) * (1.5 - G); i = R.choice(len(A), N, p=L / L.sum()); u = R.random(N)
    X = A[i] + (B - A)[i] * u[:, None] + R.normal(0, 1, (N, 2)) * (.008 * (1 - G[i]) ** 2 + .0012)[:, None]
    return np.c_[X, .2 * np.sin(X[:, 0] * 3 + 1) * G[i]], G[i], G[i] + u / 36, (0, 0)


def flower(R):
    m = R.integers(420, 900); i = np.arange(m) + 14; r = np.sqrt(i / i[-1]) * .96; a = i * 2.399963; j = R.integers(0, m, N); b = R.random(N) * TAU; s = .9 / m ** .5 * (.55 + .6 * r)[j]
    q = R.random(N); pe = s * np.where(q < .6, 1, np.where(q < .85, .55, .12)) * (.72 + .28 * np.cos(b * 5 + j))
    X = np.stack([r[j] * np.cos(a[j]) + pe * np.cos(b), r[j] * np.sin(a[j]) + pe * np.sin(b)], 1)
    c = R.integers(8, 40); return np.c_[X, .30 * (r[j] ** 2 - .2)], np.where(q < .6, r[j] * .7, 1), (j / m * 3) % 1, (r[c] * np.cos(a[c]), r[c] * np.sin(a[c]))


def plate(R):
    g = np.linspace(-1, 1, 900); x, y = np.meshgrid(g, g); r = np.hypot(x, y); a = np.arctan2(y, x); n = R.integers(3, 9); k, l = R.uniform(9, 15), R.uniform(17, 26)
    f = np.cos(n * a) * np.sin(k * r) + .8 * np.cos(2 * n * a + 1) * np.cos(l * r); D = (np.exp(-np.abs(f) * 13) + .015) * (r < 1); i = R.choice(D.size, N, p=(D / D.sum()).ravel())
    X = np.stack([x.ravel()[i], y.ravel()[i]], 1) + R.normal(0, .0016, (N, 2)); rr = r.ravel()[i]; return np.c_[X, .10 * f.ravel()[i] + .08 * np.cos(rr * 6)], .5 + .5 * np.sin(rr * 7), rr, (0, 0)


def gates(R):
    m = 15; j = R.integers(0, m, N); n = R.choice([3, 4, 5, 6, 8]); r = (.15 / 1.) * (1 / .15) ** (j / (m - 1)); u = R.random(N); a = u * TAU; s = np.pi / n; tw = R.uniform(.08, .3)
    p = np.cos(s) / np.cos((a % (2 * s)) - s); q = R.random(N); k = q > .7; th = np.where(k, 1 + .13 * R.random(N), 1 + .012 * R.normal(size=N)); a2 = np.where(k, np.round(a / TAU * n * 8) / (n * 8) * TAU, a); p = np.where(k, np.cos(s) / np.cos((a2 % (2 * s)) - s), p)
    return polar(r * p * th, a2 + j * tw, .28 * np.sin(j * .9)), j / m, u, (0, 0)


def network(R):
    s = scatter(R, 210); d = np.linalg.norm(s[:, None] - s[None], axis=-1); o = np.argsort(d, 1)[:, 1:5]; A = np.repeat(s, 4, 0); B = s[o.ravel()]; m = int(N * .6); x, i, u = lines(R, A, B, m, .5)
    j = R.integers(0, len(s), N - m); sz = (.006 + .028 * R.random(len(s)) ** 4)[j]; e = R.random(N - m) < .5; rr = np.where(e, sz, sz * R.random(N - m) ** .5); a = R.random(N - m) * TAU
    X = np.vstack([x + R.normal(0, .001, x.shape), s[j] + np.stack([np.cos(a), np.sin(a)], 1) * rr[:, None]]); h = R.uniform(-.25, .25, len(s)); z = np.r_[h[i // 4] * (1 - u) + h[o.ravel()[i]] * u, h[j]]
    c = np.argmin(np.linalg.norm(s, axis=1)); z -= h[c]; return np.c_[X, z], np.r_[.25 + .3 * u, np.where(e, 1, .8)], np.r_[u, e * .5], s[c]


def rose(R):
    k = R.integers(2, 6); m = 70; j = R.integers(0, m, N); a = R.random(N) * TAU; v = j / m
    r = .15 + (.2 + .65 * v) * np.abs(np.cos(k * a + v * R.uniform(.8, 2.4))) ** (.6 + v) + .02 * v
    return polar(r, a + v * .5, .35 * (v - .5) * np.sin(k * a * 2)), v, (a / TAU * k * 2) % 1, (0, 0)


SOFT = [galaxy, mycelium, iris, flower, cells, rose]
HARD = [gates, knot, network, geodesic, plate, iris, cells, rose, flower]


def build(kind, seed):
    R = np.random.default_rng(seed); x, mix, al, c = kind(R); c = np.array([*c, 0.]); x = x - c      # origin = the door to the next world
    d = np.hypot(x[:, 0], x[:, 1]) + 1e-6; near = d < .165; x[near, :2] *= ((.165 + .02 * (d[near] / .165) ** 6) / d[near])[:, None]
    w = R.gamma(1.6, .62, N); return np.c_[x, mix, al % 1, R.random(N), w].astype(np.float32)
