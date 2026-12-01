from common import *

SUN = (0.485 * W, 0.60 * H)


def sky():
    t = YY / H
    stops = [(0, '#0d1128'), (0.18, '#1d2447'), (0.36, '#3e4470'), (0.48, '#7a6683'),
             (0.56, '#c07f78'), (0.63, '#e7a070'), (0.72, '#f4c286'), (1.0, '#f7d6a0')]
    col = grad_stops(t, stops)
    d = np.sqrt(((XX - SUN[0]) / W) ** 2 + ((YY - SUN[1]) / H * 0.6) ** 2)
    glow = np.exp(-(d / 0.10) ** 2) * 0.55 + np.exp(-(d / 0.30) ** 2) * 0.25
    col = col + glow[..., None] * hexc('#ffcf96') * 0.6
    # stars
    r = np.random.default_rng(3)
    n = 2600
    sx = r.random(n) * W
    sy = (r.random(n) ** 1.6) * H * 0.45
    stars = np.zeros((H, W), np.float32)
    br = r.random(n) ** 3
    for x, y, b in zip(sx, sy, br):
        cv2.circle(stars, (int(x), int(y)), 1 if b < 0.85 else 2, float(0.3 + 0.7 * b), -1, cv2.LINE_AA)
    stars = cv2.GaussianBlur(stars, (0, 0), 0.8) * ss(0.45 * H, 0.05 * H, YY)
    col = col + stars[..., None] * 0.8
    grain = (fbm(H, W, 3, 3, 1, 9) - 0.5) * 0.02
    col = col + grain[..., None]
    save_rgba('01_hintergrund_himmel.png', col, np.ones((H, W), np.float32))
    return col


def clouds():
    L = Layer()
    for k, (yc, ww, amp, cxs, seed) in enumerate([(0.13, 0.07, 1.0, 1100, 11), (0.27, 0.06, 0.9, 900, 12),
                                                  (0.40, 0.05, 0.85, 700, 13), (0.50, 0.035, 0.7, 520, 14)]):
        band = np.exp(-((YY / H - yc) / ww) ** 2)
        n = fbm(H, W, cxs / 4.5, cxs, 7, seed)
        d = n * 1.25 * band * amp
        a = ss(0.42, 0.75, d)
        a = cv2.GaussianBlur(a, (0, 0), 2)
        blur = cv2.GaussianBlur(a, (0, 0), 14)
        under = np.clip((blur - shift(blur, 0, -40)) * 3.0, 0, 1)  # bottom edges
        top = np.clip((blur - shift(blur, 0, 40)) * 2.0, 0, 1)
        warm = ss(0.05, 0.55, YY / H)
        base = lerp(hexc('#2a2f52'), hexc('#7c6a86'), warm)
        litc = lerp(hexc('#b78aa0'), hexc('#ffb987'), warm)
        col = lerp(base, litc, np.clip(under * 1.2 + 0.15 * (1 - top), 0, 1))
        sun_d = np.sqrt(((XX - SUN[0]) / W) ** 2 + ((YY - SUN[1]) / H) ** 2)
        col = col + (np.exp(-(sun_d / 0.25) ** 2) * 0.25)[..., None] * hexc('#ffc890')
        L.over(col, a * (0.92 - 0.05 * k))
    L.save('02_wolken.png', fill=hexc('#7c6a86'))
    return L


def ridge_line():
    x = np.arange(W) / W
    k = 1.25
    p1 = 0.300 + k * np.abs(x - 0.375) ** 1.08
    p2 = 0.335 + k * 1.05 * np.abs(x - 0.605) ** 1.08
    base = np.full_like(x, 0.60)
    r = np.minimum(np.minimum(p1, p2), base)
    peakiness = ss(0.60, 0.30, r)
    det = (fbm1d(W, 260, 7, 21) - 0.5) * 0.045 * (0.35 + peakiness)
    det += (fbm1d(W, 40, 4, 22) - 0.5) * 0.008
    return (r + det) * H, p2 - p1


def mountains():
    L = Layer()
    # far range
    x = np.arange(W) / W
    far = 0.505 + (fbm1d(W, 360, 7, 31) - 0.5) * 0.15 + 0.02 * np.cos(x * 6.0)
    far = far * H
    af = np.clip(YY - far[None, :] + 0.5, 0, 1)
    gf = fbm(H, W, 140, 120, 6, 32)
    farcol = lerp(hexc('#6d6f93'), hexc('#a99ab0'), ss(0.40 * H, 0.62 * H, YY))
    farcol = farcol + ((gf - 0.5) * 0.08)[..., None]
    sn = ss(0.55, 0.7, gf + ss(0.49 * H, 0.40 * H, YY) * 0.5) * ss(0.48 * H, 0.42 * H, YY)
    farcol = lerp(farcol, hexc('#c9b6c4'), sn * 0.6)
    L.over(farcol, af)

    ry, dom1 = ridge_line()
    a = np.clip(YY - ry[None, :] + 0.5, 0, 1)
    depth = YY - ry[None, :]
    # radial gullies around each apex (domain mapped noise)
    TW, TH = 6000, 2400
    tex = fbm(TH, TW, 170, 60, 7, 41)
    tex2 = fbm(TH, TW, 500, 260, 5, 43)
    warpn = (fbm(H, W, 300, 300, 4, 44) - 0.5)
    def radial(px, py, k):
        th = np.arctan2(XX - px, YY - py + 1)
        rr = np.sqrt((XX - px) ** 2 + (YY - py) ** 2)
        th = th + warpn * 0.9 * ss(0, 400, rr)
        mu = ((th / np.pi + 1) * 0.5 * TW * 0.9 + k * 300).astype(np.float32)
        mv = (rr * 0.9 + 30 + warpn * 200).astype(np.float32)
        g = cv2.remap(tex, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        g2 = cv2.remap(tex2, mu, mv, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        return g, g2
    g1, h1 = radial(0.375 * W, 0.30 * H, 0)
    g2_, h2 = radial(0.605 * W, 0.335 * H, 1)
    wsel = ss(-0.05, 0.05, dom1)[None, :]          # 1 -> left peak dominant
    D = wsel > 0.5
    V = fbm(H, W, 200, 45, 6, 45)
    G = (g1 * wsel + g2_ * (1 - wsel)) * 0.65 + V * 0.35
    G2 = h1 * wsel + h2 * (1 - wsel)
    Gs = cv2.GaussianBlur(G, (0, 0), 2.5)
    gx = (Gs - shift(Gs, 6)) * 6
    px = (0.375 * W * wsel + 0.605 * W * (1 - wsel))
    lit_face = wsel * ss(-40, 160, XX - px) + (1 - wsel) * ss(40, -160, XX - px)
    steep = ss(0.62 * H, 0.38 * H, YY)
    light = np.clip(0.22 + 0.45 * lit_face + gx * (0.3 + 0.7 * steep) + (G2 - 0.5) * 0.5, 0, 1)
    rock = lerp(hexc('#1f2540'), hexc('#6a5a70'), light)
    # snow
    alt = ss(0.53 * H, 0.31 * H, YY)
    sn = ss(0.56, 0.66, G * 0.5 + alt * 0.8 + (G2 - 0.5) * 0.35 - np.clip(depth / H, 0, 1) * 0.5)
    snow = lerp(hexc('#5d6890'), hexc('#f4d2c6'), np.clip(light * 1.25, 0, 1))
    col = lerp(rock, snow, sn)
    # ridge rim light
    rimm = ss(10, 0, depth) * a * (0.4 + 0.6 * lit_face)
    col = col + rimm[..., None] * hexc('#ffbe90') * 0.5
    # tree line texture on lower slopes
    tl = ss(0.50 * H, 0.60 * H, YY) * ss(0.45, 0.6, G2)
    col = lerp(col, hexc('#2c3550'), tl * 0.5)
    # atmospheric haze
    haze = ss(0.40 * H, 0.66 * H, YY)
    col = lerp(col, hexc('#a39cb3'), haze * 0.75)
    L.over(col, a)
    L.save('03_berge_twin_peaks.png', fill=hexc('#6d6f93'))
    return L


def fog(name, bands, seed, color_top='#d9c3c0', color_bot='#a9aabd', maxa=0.85):
    L = Layer()
    tot = np.zeros((H, W), np.float32)
    for i, (yc, ww, cx) in enumerate(bands):
        band = np.exp(-((YY / H - yc) / ww) ** 2)
        n = fbm(H, W, cx / 6, cx, 7, seed + i)
        tot = np.maximum(tot, ss(0.30, 0.85, n * 1.4 * band))
    tot = cv2.GaussianBlur(tot, (0, 0), 6) * maxa
    col = lerp(hexc(color_top), hexc(color_bot), ss(0.45 * H, 0.95 * H, YY))
    sun_d = np.sqrt(((XX - SUN[0]) / W) ** 2 + ((YY - SUN[1]) / H) ** 2)
    col = col + (np.exp(-(sun_d / 0.2) ** 2) * 0.18)[..., None] * hexc('#ffc890')
    L.over(col, tot)
    L.save(name, fill=hexc(color_bot))
    return L


if __name__ == '__main__':
    import sys
    which = sys.argv[1:] or ['sky', 'clouds', 'mountains', 'fog']
    if 'sky' in which: sky()
    if 'clouds' in which: clouds()
    if 'mountains' in which: mountains()
    if 'fog' in which:
        fog('04_nebel.png', [(0.585, 0.035, 1400), (0.66, 0.04, 1100)], 51)
