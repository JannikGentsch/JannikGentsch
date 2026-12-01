import numpy as np, cv2, os
from PIL import Image

W, H = 3840, 2160
OUT = "/home/user/JannikGentsch/2001-space-odyssey-zoom"
os.makedirs(OUT, exist_ok=True)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def hexc(h):
    h = h.lstrip('#')
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def vnoise(h, w, cy, cx, r):
    cy, cx = max(1, int(cy)), max(1, int(cx))
    gh = h // cy + 4
    gw = w // cx + 4
    g = r.random((gh, gw)).astype(np.float32)
    up = cv2.resize(g, (gw * cx, gh * cy), interpolation=cv2.INTER_CUBIC)
    return up[cy:cy + h, cx:cx + w]


def fbm(h, w, cy, cx, octaves, seed, gain=0.5):
    r = np.random.default_rng(seed)
    tot = np.zeros((h, w), np.float32)
    amp, norm = 1.0, 0.0
    for _ in range(octaves):
        if cy < 1 and cx < 1:
            break
        tot += amp * vnoise(h, w, cy, cx, r)
        norm += amp
        amp *= gain
        cy /= 2
        cx /= 2
    return tot / norm


def fbm1d(n, cell, octaves, seed, gain=0.5):
    return fbm(1, n, 1, cell, octaves, seed, gain)[0]


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def grad_stops(t, stops):
    t = np.asarray(t, np.float32)
    pos = [s[0] for s in stops]
    cols = np.array([hexc(s[1]) for s in stops])
    out = np.stack([np.interp(t, pos, cols[:, i]) for i in range(3)], -1)
    return out.astype(np.float32)


class Layer:
    """premultiplied RGBA accumulator"""

    def __init__(self):
        self.P = np.zeros((H, W, 3), np.float32)
        self.A = np.zeros((H, W), np.float32)

    def over(self, color, alpha):
        a = alpha[..., None]
        c = color if np.ndim(color) == 3 else np.asarray(color, np.float32)[None, None, :]
        self.P = c * a + self.P * (1 - a)
        self.A = alpha + self.A * (1 - alpha)

    def rgb(self, fill=(0, 0, 0)):
        a = self.A[..., None]
        out = np.where(a > 1e-4, self.P / np.maximum(a, 1e-4), np.asarray(fill, np.float32))
        return np.clip(out, 0, 1)

    def save(self, name, fill=(0, 0, 0)):
        save_rgba(name, self.rgb(fill), self.A)


def save_rgba(name, rgb, alpha):
    rgb = np.clip(rgb, 0, 1)
    rgba = np.dstack([rgb, np.clip(alpha, 0, 1)])
    img = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), 'RGBA')
    img.save(os.path.join(OUT, name), optimize=False, compress_level=6)
    print('saved', name)


def shift(m, dx, dy=0):
    out = np.zeros_like(m)
    h, w = m.shape[:2]
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    out[yd, xd] = m[ys, xs]
    return out


def rim(mask, d, lightx=0.5 * W, dy=-0.5):
    """edge facing the light (light at screen x = lightx, slightly above)."""
    dyy = int(round(d * dy))
    from_right = mask * (1 - shift(mask, -d, -dyy))   # neighbour on right outside
    from_left = mask * (1 - shift(mask, d, -dyy))
    sel = (XX < lightx).astype(np.float32)
    e = from_right * sel + from_left * (1 - sel)
    return cv2.GaussianBlur(e, (0, 0), max(1, d * 0.4))


def fir_pts(cx, by, h, w, r, tiers=None, trunk=0.05, raggy=0.25):
    if tiers is None:
        tiers = int(np.clip(h / (w * 0.16), 6, 28))
    hc = h * 0.94
    top = by - h
    sides = []
    for side in (-1, 1):
        pts = []
        for i in range(1, tiers + 1):
            f = (i / tiers) ** 0.92
            ty = top + f * hc + r.normal(0, hc / tiers * 0.15)
            hw = w / 2 * f ** 0.85 * (0.75 + 0.5 * r.random())
            step = hc / tiers
            iy = ty - step * (0.55 + 0.3 * r.random())
            ihw = hw * (0.35 + 0.2 * r.random())
            pts.append((cx + side * ihw, iy))
            # ragged tip
            mx = cx + side * (ihw + hw) / 2
            pts.append((mx + side * r.normal(0, hw * raggy * 0.3), (iy + ty) / 2 + r.normal(0, step * 0.1)))
            pts.append((cx + side * hw, ty))
        tw = w * trunk
        pts.append((cx + side * tw, by - step * 0.3))
        pts.append((cx + side * tw, by))
        sides.append(pts)
    left, right = sides
    poly = [(cx, top)] + left + right[::-1]
    return np.array(poly, np.float32)


def fill_polys(mask, polys, val=1.0):
    SH = 3
    pp = [np.round(p * (1 << SH)).astype(np.int32) for p in polys]
    m8 = (mask * 255).astype(np.uint8) if mask.dtype != np.uint8 else mask
    cv2.fillPoly(m8, pp, int(val * 255), lineType=cv2.LINE_AA, shift=SH)
    return m8


def poly_mask(polys):
    m = np.zeros((H, W), np.uint8)
    fill_polys(m, polys)
    return m.astype(np.float32) / 255


def lerp(a, b, t):
    t = np.asarray(t, np.float32)
    if t.ndim == 2:
        t = t[..., None]
    return a + (b - a) * t
