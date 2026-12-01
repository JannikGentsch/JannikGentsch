from common import *
from PIL import ImageDraw, ImageFont

SUNX = 0.485 * W
FONT = '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf'


def line(m, p, q, t):
    SH = 2
    cv2.line(m, (int(p[0] * 4), int(p[1] * 4)), (int(q[0] * 4), int(q[1] * 4)), 255, max(1, int(round(t))), cv2.LINE_AA, SH)


def spray(m, p0, d, L, droop, r, sc=1.0, needles=True, depth=0):
    """fir spray: stem + needles + side shoots"""
    d = np.array(d, np.float32) / np.linalg.norm(d)
    n = max(6, int(L / (7.5 * sc)))
    pts = []
    for i in range(n + 1):
        t = i / n
        p = np.array(p0, np.float32) + d * L * t + np.array([0, 1], np.float32) * droop * L * t * t
        pts.append(p)
    for i in range(n):
        t = i / n
        line(m, pts[i], pts[i + 1], (7 if depth == 0 else 3.5) * sc * (1 - 0.7 * t) + 1)
    for i in range(1, n + 1):
        t = i / n
        p = pts[i]
        tang = pts[min(i + 1, n)] - pts[i - 1]
        tang /= np.linalg.norm(tang) + 1e-6
        if needles:
            for s in (-1, 1):
                for _ in range(1 + (r.random() < 0.35)):
                    ang = s * np.radians(r.uniform(40, 75))
                    c, sn = np.cos(ang), np.sin(ang)
                    v = np.array([tang[0] * c - tang[1] * sn, tang[0] * sn + tang[1] * c])
                    v[1] += 0.25  # needles hang
                    ln = r.uniform(18, 30) * sc * (0.55 + 0.45 * (1 - t) ** 0.3)
                    line(m, p, p + v * ln, 1.5 * sc + 0.6)
        if depth == 0 and i % 3 == 0 and t < 0.93:
            s = 1 if (i // 3) % 2 else -1
            ang = s * np.radians(r.uniform(38, 58))
            c, sn = np.cos(ang), np.sin(ang)
            v = np.array([tang[0] * c - tang[1] * sn, tang[0] * sn + tang[1] * c])
            sl = L * 0.30 * (1 - t) ** 0.6 * r.uniform(0.7, 1.15) + 50 * sc
            spray(m, p, v, sl, droop * 1.4 + 0.12, r, sc * 0.85, needles, depth + 1)
    return pts


def trunk(m):
    r = np.random.default_rng(9)
    ys = np.linspace(-20, H + 20, 40)
    left = [(-60 + r.normal(0, 3), y) for y in ys]
    right = [(250 + y / H * 70 + r.normal(0, 4), y) for y in ys[::-1]]
    poly = np.array(left + right, np.float32)
    tm = poly_mask([poly])
    # root flare
    flare = np.array([(150, H - 300), (420, H + 10), (-60, H + 10)], np.float32)
    tm = np.maximum(tm, poly_mask([flare]) * 1.0)
    return tm


def owl_rgba(S=4):
    w, h = 300, 400
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    P = lambda *pts: [(x * S, y * S) for x, y in pts]
    E = lambda cx, cy, rx, ry: [((cx - rx) * S, (cy - ry) * S), ((cx + rx) * S, (cy + ry) * S)]
    body, wing, disc = (44, 35, 29, 255), (30, 24, 20, 255), (78, 62, 49, 255)
    cx = 150
    d.ellipse(E(cx, 255, 98, 125), fill=body)                          # body
    d.ellipse(E(cx - 78, 250, 44, 110), fill=wing)                    # wings
    d.ellipse(E(cx + 78, 250, 44, 110), fill=wing)
    d.polygon(P((cx - 30, 360), (cx + 30, 360), (cx, 395)), fill=wing)  # tail
    d.ellipse(E(cx, 120, 92, 82), fill=body)                           # head
    d.polygon(P((cx - 86, 80), (cx - 98, 8), (cx - 40, 52)), fill=body)   # ear tufts
    d.polygon(P((cx + 86, 80), (cx + 98, 8), (cx + 40, 52)), fill=body)
    for s in (-1, 1):
        d.ellipse(E(cx + s * 40, 120, 46, 44), fill=disc)               # facial disc
    # chest feathers
    rr = np.random.default_rng(4)
    for row in range(9):
        y = 190 + row * 18
        for k in range(-3, 4):
            x = cx + k * 22 + (row % 2) * 11 + rr.normal(0, 2)
            if (x - cx) ** 2 / 85 ** 2 + (y - 255) ** 2 / 120 ** 2 < 0.6 and rr.random() < 0.6:
                d.line(P((x - 6, y - 3), (x, y + 3), (x + 6, y - 3)), fill=(70, 58, 46, 255), width=int(1.8 * S))
    for s in (-1, 1):
        ex = cx + s * 38
        d.ellipse(E(ex, 118, 25, 25), fill=(20, 14, 10, 255))
        d.ellipse(E(ex, 118, 21, 21), fill=(232, 162, 52, 255))
        d.ellipse(E(ex, 118, 11, 12), fill=(8, 6, 6, 255))
        d.ellipse(E(ex - 6, 111, 4, 4), fill=(255, 245, 220, 255))
    d.polygon(P((cx - 9, 140), (cx + 9, 140), (cx, 168)), fill=(110, 100, 88, 255))  # beak
    for s in (-1, 1):                                                   # talons
        for k in range(3):
            x = cx + s * 30 + (k - 1) * 10
            d.line(P((x, 368), (x + (k - 1) * 3, 386)), fill=(105, 92, 78, 255), width=int(5 * S))
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32) / 255
    tex = fbm(h, w, 6, 4, 3, 66)
    eye = (a[..., 0] > 0.6) & (a[..., 1] > 0.4)
    k = np.where(eye, 1.0, 0.62 + 0.25 * tex)
    a[..., :3] *= k[..., None]
    return a


def sign_rgba():
    S = 2
    w, h = 1000, 470
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # wood planks
    grain = fbm(h * S, w * S, 6, 260, 5, 77)
    knots = fbm(h * S, w * S, 60, 60, 3, 78)
    wood = lerp(hexc('#3b2618'), hexc('#6e4a30'), ss(0.3, 0.75, grain * 0.75 + knots * 0.25))
    planks = np.zeros((h * S, w * S), np.float32)
    for k in range(1, 4):
        y = int(h * S * k / 4)
        planks[y - 3 * S:y + 2 * S] = 1
    wood = wood * (1 - 0.6 * planks[..., None])
    frame = np.zeros((h * S, w * S), np.float32)
    b = 26 * S
    frame[:b] = frame[-b:] = 1
    frame[:, :b] = frame[:, -b:] = 1
    wood = lerp(wood, hexc('#2a1a10') + (grain[..., None] - 0.5) * 0.1, frame * 0.85)
    mask = Image.new('L', (w * S, h * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([(0, 0), (w * S - 1, h * S - 1)], radius=18 * S, fill=255)
    base = Image.fromarray((np.clip(wood, 0, 1) * 255).astype(np.uint8), 'RGB').convert('RGBA')
    base.putalpha(mask)
    im = Image.alpha_composite(im, base)
    d = ImageDraw.Draw(im)
    cream, shadow = (236, 222, 190, 255), (22, 13, 8, 255)

    def ctext(y, txt, size, track=0):
        f = ImageFont.truetype(FONT, size * S)
        tw = sum(d.textlength(ch, font=f) for ch in txt) + track * S * (len(txt) - 1)
        x = (w * S - tw) / 2
        for ch in txt:
            d.text((x + 3 * S, y * S + 3 * S), ch, font=f, fill=shadow)
            d.text((x, y * S), ch, font=f, fill=cream)
            x += d.textlength(ch, font=f) + track * S

    ctext(58, 'WELCOME TO', 64, 10)
    ctext(142, 'TWIN PEAKS', 132, 4)
    ctext(352, 'POPULATION 51,201', 46, 8)
    # carved twin-peak ridge between lines
    def ridge(off, col):
        pts = [(330, 330), (430, 300), (470, 268), (505, 296), (540, 282), (575, 304), (670, 330)]
        d.line([((x + off) * S, (y + off) * S) for x, y in pts], fill=col, width=5 * S, joint='curve')
    ridge(3, shadow)
    ridge(0, cream)
    # little carved firs left & right
    rr = np.random.default_rng(2)
    for cx in (250, 750):
        for k, (dx, hh) in enumerate([(-22, 62), (0, 92), (22, 62)]):
            pts = fir_pts(cx + dx, 334, hh, hh * 0.42, rr, tiers=6, raggy=0.1)
            d.polygon([((x + 3) * S, (y + 3) * S) for x, y in pts], fill=shadow)
            d.polygon([(x * S, y * S) for x, y in pts], fill=cream)
    im = im.resize((w, h), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255


def paste(L, rgba, x0, y0):
    h, w = rgba.shape[:2]
    rgb = np.zeros((H, W, 3), np.float32)
    a = np.zeros((H, W), np.float32)
    xa, ya = max(0, x0), max(0, y0)
    xb, yb = min(W, x0 + w), min(H, y0 + h)
    rgb[ya:yb, xa:xb] = rgba[ya - y0:yb - y0, xa - x0:xb - x0, :3]
    a[ya:yb, xa:xb] = rgba[ya - y0:yb - y0, xa - x0:xb - x0, 3]
    L.over(rgb, a)
    return a


def grass(m, r, x0, x1, n, hmin, hmax, base=H + 15):
    for _ in range(n):
        x = r.uniform(x0, x1)
        hgt = r.uniform(hmin, hmax)
        lean = r.normal(0, 0.35)
        segs = 8
        prev = (x, base)
        for k in range(1, segs + 1):
            t = k / segs
            p = (x + lean * hgt * t * t, base - hgt * t)
            line(m, prev, p, 7 * (1 - t) + 1.2)
            prev = p


def fern(m, r, x, y, L, ang, side=1):
    d = np.array([np.cos(ang), np.sin(ang)], np.float32)
    n = 30
    pts = [np.array([x, y], np.float32) + d * L * (i / n) + np.array([0, 1]) * 0.55 * L * (i / n) ** 2 for i in range(n + 1)]
    for i in range(n):
        line(m, pts[i], pts[i + 1], 4 * (1 - i / n) + 1.2)
    for i in range(2, n):
        t = i / n
        tang = pts[i + 1] - pts[i - 1]
        tang /= np.linalg.norm(tang)
        for s in (-1, 1):
            ang2 = s * np.radians(70)
            c, sn = np.cos(ang2), np.sin(ang2)
            v = np.array([tang[0] * c - tang[1] * sn, tang[0] * sn + tang[1] * c])
            v[1] += 0.35
            ln = L * 0.17 * np.sin(np.pi * min(1, t * 1.1)) + 8
            q = pts[i] + v * ln
            line(m, pts[i], q, 6 * (1 - t) + 2.5)


def foreground():
    L = Layer()
    r = np.random.default_rng(42)
    # --- trunk
    tm = trunk(None)
    bark = fbm(H, W, 140, 9, 5, 900)
    bcol = lerp(hexc('#0d0a09'), hexc('#2b221d'), ss(0.35, 0.7, bark))
    e = rim(tm, 10, SUNX)
    bcol = bcol + (e * 0.45)[..., None] * hexc('#e8996c')
    L.over(bcol, tm)

    # --- branches (needle masks at 4x subpixel via shift=2)
    m = np.zeros((H, W), np.uint8)
    owl_branch = None
    specs = [  # start, dir, length, droop, scale
        ((230, 120), (1, 0.10), 1000, 0.10, 1.15),
        ((235, 470), (1, -0.05), 1050, 0.14, 1.15),
        ((240, 900), (1, -0.12), 1150, 0.12, 1.2),   # owl branch
        ((250, 1300), (1, -0.02), 760, 0.18, 1.1),
        ((255, 1560), (1, 0.05), 650, 0.22, 1.1),
        ((W + 40, -40), (-1, 0.55), 1100, 0.35, 1.25),   # hanging from top right
        ((W + 40, 200), (-1, 0.15), 850, 0.30, 1.15),
    ]
    for k, (p0, dd, Ln, dr, sc) in enumerate(specs):
        pts = spray(m, p0, dd, Ln, dr, r, sc)
        if k == 2:
            owl_branch = pts
    bm = m.astype(np.float32) / 255
    nz = fbm(H, W, 60, 60, 3, 901)
    ncol = lerp(hexc('#0a1110'), hexc('#15211c'), ss(0.2, 0.85, nz))
    e = rim(bm, 6, SUNX)
    ncol = ncol + (e * 0.4)[..., None] * hexc('#e0906a')
    L.over(ncol, bm)

    # --- owl on the branch
    owl = owl_rgba()
    oa = owl[..., 3]
    # owl rim light (right side)
    om = np.pad(oa, 12)
    edge = om * (1 - shift(om, -7, 3))
    edge = cv2.GaussianBlur(edge, (0, 0), 2.5)[12:-12, 12:-12]
    owl[..., :3] = owl[..., :3] + edge[..., None] * hexc('#f0a070') * 0.55
    i = int(len(owl_branch) * 0.44)
    fx, fy = owl_branch[i]
    ox, oy = int(fx - 150), int(fy - 386)
    paste(L, owl, ox, oy)
    # eye glow
    glow = np.zeros((H, W), np.float32)
    for s in (-1, 1):
        cv2.circle(glow, (ox + 150 + s * 38, oy + 118), 22, 1.0, -1)
    glow = cv2.GaussianBlur(glow, (0, 0), 16) * 0.35
    L.over(np.broadcast_to(hexc('#ffb040'), (H, W, 3)).copy(), glow)
    # a few needles over the owl's feet so it sits *in* the branch
    m2 = np.zeros((H, W), np.uint8)
    spray(m2, owl_branch[i - 6], owl_branch[i + 3] - owl_branch[i - 6], 300, 0.08, r, 1.1, True, 1)
    spray(m2, owl_branch[i - 1], (1, 0.25), 220, 0.15, r, 1.0, True, 1)
    bm2 = m2.astype(np.float32) / 255
    L.over(ncol, bm2)

    # --- road sign
    sg = sign_rgba()
    sx, sy = 2560, 1330
    sh, sw = sg.shape[:2]
    # posts
    pm = np.zeros((H, W), np.float32)
    for px in (sx + 170, sx + sw - 230):
        pm = np.maximum(pm, poly_mask([np.array([(px, sy + 40), (px + 62, sy + 40), (px + 66, H + 10), (px - 4, H + 10)], np.float32)]))
    pg = fbm(H, W, 120, 8, 4, 910)
    pcol = lerp(hexc('#1d130c'), hexc('#3c2819'), pg)
    pcol = pcol + (rim(pm, 6, SUNX) * 0.35)[..., None] * hexc('#e0906a')
    L.over(pcol, pm)
    # light the sign: dusk ambient + warm rim on the left edge + darker bottom
    yy = np.linspace(0, 1, sh)[:, None]
    sg[..., :3] = sg[..., :3] * (0.80 - 0.25 * yy)[..., None]
    sa = np.pad(sg[..., 3], 12)
    e = cv2.GaussianBlur(sa * (1 - shift(sa, 8, 0)), (0, 0), 3)[12:-12, 12:-12]
    sg[..., :3] += e[..., None] * hexc('#f2a070') * 0.5
    paste(L, sg, sx, sy)

    # --- grass & ferns along the bottom
    g = np.zeros((H, W), np.uint8)
    grass(g, r, -50, 900, 520, 120, 420)
    grass(g, r, 900, 2400, 420, 50, 190)
    grass(g, r, 2400, W + 50, 620, 120, 380)
    for (x, y, Ln, ang) in [(260, H - 60, 520, -2.4), (300, H - 40, 600, -0.6), (420, H - 20, 420, -1.0),
                            (2700, H - 50, 480, -2.2), (3180, H - 30, 520, -0.8), (3500, H - 40, 600, -0.4),
                            (3050, H - 20, 420, -2.6), (1500, H + 10, 320, -0.7)]:
        fern(g, r, x, y, Ln, ang)
    gm = g.astype(np.float32) / 255
    gcol = lerp(hexc('#070b09'), hexc('#1a2419'), ss(H - 50, H - 380, YY) * 0.8 + 0.2 * fbm(H, W, 20, 20, 2, 920))
    gcol = gcol + (rim(gm, 5, SUNX) * 0.18)[..., None] * hexc('#e0906a')
    L.over(gcol, gm)
    L.save('07_vordergrund_tanne_eule_schild.png', fill=hexc('#0b1211'))
    return L


if __name__ == '__main__':
    foreground()
