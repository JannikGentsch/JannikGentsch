from common import *
from PIL import ImageDraw

SUNX = 0.485 * W


def tree_mask(specs, seed, ratio=0.34, raggy=0.25):
    r = np.random.default_rng(seed)
    polys = [fir_pts(x, by, h, h * ratio * (0.85 + 0.3 * r.random()), r, raggy=raggy) for x, by, h in specs]
    return poly_mask(polys)


def shade_trees(m, dark, light, haze_col, haze, rim_d, rim_col, rim_k, seed, tex_scale=18):
    n = fbm(H, W, tex_scale, tex_scale, 3, seed)
    col = lerp(hexc(dark), hexc(light), ss(0.3, 0.8, n) * 0.6)
    col = lerp(col, hexc(haze_col), haze)
    if rim_d:
        e = rim(m, rim_d, SUNX)
        col = col + (e * rim_k)[..., None] * hexc(rim_col)
    return col


def row_specs(x0, x1, base_fn, hmin, hmax, spacing, r, skip=None, jitter_y=20):
    specs = []
    x = x0
    while x < x1:
        h = hmin + (hmax - hmin) * r.random() ** 1.3
        by = base_fn(x) + r.random() * jitter_y
        if not (skip and skip(x, by)):
            specs.append((x, by, h))
        x += spacing * (0.5 + r.random())
    return specs


def forest_far():
    L = Layer()
    r = np.random.default_rng(101)
    xs = np.arange(W)
    nz = fbm1d(W, 500, 5, 102)
    left = 0.632 + (nz - 0.5) * 0.04
    right = 0.640 + (nz - 0.5) * 0.035
    plateau = 0.600
    t_l = ss(0.47 * W, 0.51 * W, xs)
    t_r = ss(0.70 * W, 0.74 * W, xs)
    T = (left * (1 - t_l) + plateau * t_l) * (1 - t_r) + right * t_r
    T = T * H
    Tf = lambda x: T[int(np.clip(x, 0, W - 1))]

    CL, CR, CT, CB = 0.598 * W, 0.705 * W, 0.603 * H, 0.775 * H   # cliff box
    LL, LR = 0.515 * W, 0.618 * W                                  # lodge zone

    def skip_cliff(x, by):
        return CL - 20 < x < CR + 20 and CT - 10 < by < CB + 30

    # ground fill
    gpoly = [np.array([(x, T[min(int(x), W - 1)] + 25) for x in range(0, W + 8, 8)] + [(W, H), (0, H)], np.float32)]
    gm = poly_mask(gpoly)
    gt = fbm(H, W, 30, 30, 4, 103)
    gcol = lerp(hexc('#1f2d36'), hexc('#2f4148'), gt)
    gcol = lerp(gcol, hexc('#7f8199'), ss(0.95 * H, 0.60 * H, YY) * 0.55)
    L.over(gcol, gm)

    # rows of trees going down the hill, back (hazy) to front
    nrows = 8
    for i in range(nrows):
        off = i * 48
        f = i / (nrows - 1)
        hmin, hmax = 55 + 25 * f, 135 + 60 * f

        def skip(x, by, off=off):
            if skip_cliff(x, by):
                return True
            if i == 0 and LL < x < LR:
                return r.random() < 0.85
            return False
        specs = row_specs(-40, W + 40, lambda x: Tf(x) + off, hmin, hmax, 22, r, skip, 25)
        m = tree_mask(specs, 200 + i, ratio=0.32)
        col = shade_trees(m, '#16232b', '#2c3f45', '#8a87a0', 0.55 - 0.25 * f, 3, '#e8a080', 0.12, 300 + i, 10)
        L.over(col, m)

    # --- cliff with waterfall ---
    r2 = np.random.default_rng(7)
    ys = np.linspace(CT, CB + 40, 18)
    edge_l = [(CL - (y - CT) * 0.18 + r2.normal(0, 18) * (y > CT + 5), y) for y in ys]
    edge_r = [(CR + (y - CT) * 0.12 + r2.normal(0, 18) * (y > CT + 5), y) for y in ys[::-1]]
    top = [(x, CT + r2.normal(0, 2.5)) for x in np.linspace(CL + 10, CR - 10, 12)]
    cm = poly_mask([np.array(edge_l + edge_r + top[::-1], np.float32)])
    iso = fbm(H, W, 50, 50, 5, 401)
    crk = fbm(H, W, 220, 7, 5, 402)
    ledge = fbm(H, W, 9, 140, 4, 405)
    rock = lerp(hexc('#24232b'), hexc('#4d4752'), ss(0.3, 0.75, iso))
    rock = rock * (1 - 0.45 * ss(0.62, 0.72, crk))[..., None] * (1 - 0.25 * ss(0.6, 0.75, ledge))[..., None]
    rock = lerp(rock, hexc('#7e7a92'), 0.28 + 0.3 * ss(CT + 200, CB + 40, YY))
    L.over(rock, cm)
    # waterfall
    fx = 0.652 * W
    tw = 60 + (YY - CT) / (CB - CT) * 70
    inside = ss(tw / 2 + 6, tw / 2 - 6, np.abs(XX - fx + (YY - CT) * 0.02)) * (YY > CT - 4) * (YY < CB + 10)
    streak = fbm(H, W, 160, 3, 5, 403)
    wa = inside * np.clip(0.55 + (streak - 0.5) * 2.2, 0, 1)
    wcol = lerp(hexc('#9aa6bf'), hexc('#f1eef5'), ss(0.4, 0.8, streak))
    L.over(wcol, wa)
    # lip highlight & river glint on plateau
    lip = np.exp(-((YY - CT) / 5) ** 2) * ss(80, 30, np.abs(XX - fx)) * 0.9
    L.over(hexc('#e8e4f0'), lip)
    # mist at the base
    mist = np.zeros((H, W), np.float32)
    for _ in range(40):
        mx = fx + r2.normal(0, 140)
        my = CB + r2.normal(-10, 35)
        cv2.circle(mist, (int(mx), int(my)), int(40 + r2.random() * 90), float(0.3 + 0.4 * r2.random()), -1)
    mist = cv2.GaussianBlur(mist, (0, 0), 45) * (0.6 + 0.6 * fbm(H, W, 60, 60, 3, 404))
    L.over(hexc('#dcdbe6'), np.clip(mist * 1.6, 0, 0.92))

    # --- lodge on the plateau (warm lit windows) ---
    lodge(L, 0.519 * W, 0.6015 * H, 0.094 * W)

    # trees in front of the cliff foot
    specs = row_specs(CL - 100, CR + 120, lambda x: CB + 60, 70, 150, 26, r, None, 30)
    m = tree_mask(specs, 501, ratio=0.32)
    L.over(shade_trees(m, '#131f26', '#26363d', '#8a87a0', 0.25, 3, '#e8a080', 0.12, 502, 10), m)
    L.save('05_wald_hinten_wasserfall_lodge.png', fill=hexc('#2a3840'))
    return L


def lodge(L, x0, by, w):
    S = 4
    cw, ch = int(w + 40), 230
    img = Image.new('RGBA', (cw * S, ch * S), (0, 0, 0, 0))
    glow = Image.new('L', (cw * S, ch * S), 0)
    d = ImageDraw.Draw(img)
    g = ImageDraw.Draw(glow)
    base = ch - 20
    wood = (72, 56, 48, 255)
    wood2 = (58, 45, 40, 255)
    roof = (36, 34, 42, 255)
    win = (255, 204, 122, 255)
    rr = np.random.default_rng(5)

    def P(*pts):
        return [(px * S, py * S) for px, py in pts]

    def wing(xa, xb, hb, hr, hip=True, rows=2):
        top = base - hb
        d.rectangle(P((xa, top), (xb, base)), fill=wood)
        # plank lines
        for yy in range(int(top) + 6, int(base), 6):
            d.line(P((xa, yy), (xb, yy)), fill=wood2, width=S)
        ov = 6
        if hip:
            d.polygon(P((xa - ov, top), (xb + ov, top), (xb - hr * 0.9, top - hr), (xa + hr * 0.9, top - hr)), fill=roof)
        else:
            mid = (xa + xb) / 2
            d.polygon(P((xa - ov, top), (xb + ov, top), (mid, top - hr)), fill=roof)
        for rw in range(rows):
            wy = top + 8 + rw * 16
            if wy + 8 > base - 4:
                break
            for wx in np.arange(xa + 6, xb - 8, 13):
                if rr.random() < 0.78:
                    d.rectangle(P((wx, wy), (wx + 6, wy + 8)), fill=win)
                    g.rectangle(P((wx - 2, wy - 2), (wx + 8, wy + 10)), fill=255)
                else:
                    d.rectangle(P((wx, wy), (wx + 6, wy + 8)), fill=(30, 28, 32, 255))

    ox = 20
    wing(ox, ox + w * 0.36, 44, 22, True, 2)
    wing(ox + w * 0.62, ox + w, 44, 22, True, 2)
    wing(ox + w * 0.30, ox + w * 0.70, 66, 46, False, 3)
    # chimneys
    for cx in (ox + w * 0.18, ox + w * 0.82):
        d.rectangle(P((cx, base - 80), (cx + 8, base - 50)), fill=(60, 50, 50, 255))
    # porch / foundation
    d.rectangle(P((ox - 4, base - 4), (ox + w + 4, base + 6)), fill=(40, 36, 38, 255))
    img = img.resize((cw, ch), Image.LANCZOS)
    glow = glow.resize((cw, ch), Image.LANCZOS)
    arr = np.asarray(img).astype(np.float32) / 255
    rgb, a = arr[..., :3], arr[..., 3]
    haze = np.array([0.55, 0.53, 0.62], np.float32)
    lit = (rgb[..., 0] > 0.8)[..., None]
    rgb = np.where(lit, rgb, rgb * 0.75 + haze * 0.25)
    gl = cv2.GaussianBlur(np.asarray(glow).astype(np.float32) / 255, (0, 0), 6) * 0.5
    X0, Y0 = int(x0 - ox), int(by - base)
    full_rgb = np.zeros((H, W, 3), np.float32)
    full_a = np.zeros((H, W), np.float32)
    full_rgb[Y0:Y0 + ch, X0:X0 + cw] = rgb
    full_a[Y0:Y0 + ch, X0:X0 + cw] = a
    gfull = np.zeros((H, W), np.float32)
    gfull[Y0:Y0 + ch, X0:X0 + cw] = gl
    L.over(np.broadcast_to(hexc('#ffb866'), (H, W, 3)).copy(), np.clip(gfull * (1 - full_a), 0, 1) * 0.6)
    L.over(full_rgb, full_a)
    # smoke from chimneys
    sm = np.zeros((H, W), np.float32)
    for cx in (ox + w * 0.18, ox + w * 0.82):
        sx, sy = X0 + cx + 4, Y0 + base - 82
        for k in range(26):
            cv2.circle(sm, (int(sx + k * 7 + np.sin(k * 0.5) * 8), int(sy - k * 9)), 8 + k, 0.10, -1)
    sm = cv2.GaussianBlur(sm, (0, 0), 10)
    L.over(hexc('#c9c3cf'), np.clip(sm, 0, 0.45))


def forest_mid():
    L = Layer()
    r = np.random.default_rng(601)
    xs = np.arange(W)
    nz = fbm1d(W, 600, 5, 602)
    base = (0.855 + (nz - 0.5) * 0.05) * H
    Bf = lambda x: base[int(np.clip(x, 0, W - 1))]

    gpoly = [np.array([(x, base[min(int(x), W - 1)] + 30) for x in range(0, W + 8, 8)] + [(W, H), (0, H)], np.float32)]
    gm = poly_mask(gpoly)
    gt = fbm(H, W, 40, 40, 4, 603)
    L.over(lerp(hexc('#101a1e'), hexc('#1e2c2f'), gt), gm)

    def hfun(x):
        u = x / W
        big = max(ss(0.36, 0.20, u), ss(0.78, 0.92, u))
        small = ss(0.55, 0.62, u) * ss(0.74, 0.68, u)
        return big, small

    layers_cfg = [  # offset, haze, scale, spacing
        (-30, 0.45, 0.75, 46),
        (0, 0.28, 0.9, 52),
        (40, 0.12, 1.0, 60),
        (90, 0.0, 1.1, 70),
    ]
    for j, (off, hz, sc, sp) in enumerate(layers_cfg):
        specs = []
        x = -80
        while x < W + 80:
            big, small = hfun(x)
            lo = 140 + 420 * big
            hi = 300 + 700 * big
            lo, hi = lo * (1 - 0.55 * small), hi * (1 - 0.65 * small)
            h = (lo + (hi - lo) * r.random() ** 1.2) * sc
            specs.append((x, Bf(x) + off + r.random() * 30, h))
            x += sp * (0.5 + r.random()) * (0.6 + 1.2 * big)
        m = tree_mask(specs, 700 + j, ratio=0.30, raggy=0.35)
        col = shade_trees(m, '#0d171b', '#22343a', '#6d7388', hz, 5, '#d98a6e', 0.22, 800 + j, 22)
        L.over(col, m)
    L.save('06_wald_mitte.png', fill=hexc('#14201f'))
    return L


if __name__ == '__main__':
    import sys
    w = sys.argv[1:] or ['far', 'mid']
    if 'far' in w: forest_far()
    if 'mid' in w: forest_mid()
