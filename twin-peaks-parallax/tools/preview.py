#!/usr/bin/env python3
"""
Vorschau-Renderer: projiziert alle Ebenen wie die AE-Kamera (Lochkamera, Zoom 2666,67 px)
und rendert die Kamerafahrt – statisch oder mit allen Animationen.

  python3 tools/preview.py stills                 -> preview/still_*.png
  python3 tools/preview.py video  [W] [fps]       -> preview/twin_peaks_parallax_preview.mp4
  python3 tools/preview.py anim   [W] [fps]       -> preview/twin_peaks_parallax_animiert.mp4
  python3 tools/preview.py sheet                  -> preview/contact_sheet.png
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAN = json.load(open(os.path.join(ROOT, "manifest.json")))
F = MAN["F"]
CAM = MAN["camera"]

# Kamera-Keyframes (Sekunde, Kameraposition D) -> identisch mit README und AE-Skript
KEYS = [(0, 0), (2, 120), (9, 3600), (15, 8400), (21, 12500), (26, 14800), (30, 15650),
        (32.5, 15990), (34.5, 16040), (38.5, 16095), (42.5, 16450), (45, 16545),
        (47.5, CAM["end"]), (51, CAM["end"])]


def tangents(keys):
    """Fritsch–Carlson: Steigungen für eine monotone kubische Kurve (nie rückwärts)."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    nk = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(nk - 1)]
    m = [0.0] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, nk - 1)] + [0.0]
    for i in range(nk - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    return m


def monotone(keys):
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    m = tangents(keys)
    nk = len(xs)

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(j for j in range(nk - 1) if xs[j] <= x)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        h00 = 2 * t ** 3 - 3 * t ** 2 + 1
        h10 = t ** 3 - 2 * t ** 2 + t
        h01 = -2 * t ** 3 + 3 * t ** 2
        h11 = t ** 3 - t ** 2
        return h00 * ys[i] + h10 * h * m[i] + h01 * ys[i + 1] + h11 * h * m[i + 1]
    return f


CAMF = monotone(KEYS)
DURATION = KEYS[-1][0]


def track_value(tr, t):
    k = tr["keys"]
    if t <= k[0][0]:
        return k[0][1]
    if t >= k[-1][0]:
        return k[-1][1]
    for (t0, v0), (t1, v1) in zip(k, k[1:]):
        if t0 <= t < t1:
            if tr["interp"] == "hold":
                return v0
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return k[-1][1]


def layer_state(L, t):
    st = dict(D=L["D"], x=0.0, y=0.0, opacity=100.0)
    for tr in L.get("tracks", []):
        st["D" if tr["prop"] == "z" else tr["prop"]] = track_value(tr, t)
    return st


# --------------------------------------------------------------------------- Bilder laden
_SCENE = {}


def load(scene="static"):
    """Lädt die Ebenen, zugeschnitten auf ihren sichtbaren Inhalt, mit Mipmaps."""
    if scene in _SCENE:
        return _SCENE[scene]
    entries = MAN["layers"] if scene == "static" else MAN["anim_layers"]
    out = []
    for L in entries:
        im = Image.open(os.path.join(ROOT, L["dir"], L["file"] + ".png")).convert("RGBA")
        bbox = im.getchannel("A").getbbox()
        if not bbox:
            continue
        levels = [im.crop(bbox)]
        im.close()
        while levels[-1].width > 300 and levels[-1].height > 8:
            p = levels[-1]
            levels.append(p.resize((max(1, p.width // 2), max(1, p.height // 2)), Image.BOX))
        out.append((L, levels, bbox))
    _SCENE[scene] = out
    return out


def render(t, scene="static", W=1920, c=None):
    H = W * 9 // 16
    unit = W / 1920.0
    if c is None:
        c = CAMF(t)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    items = []
    for L, levels, bbox in load(scene):
        st = layer_state(L, t) if scene != "static" else dict(D=L["D"], x=0.0, y=0.0, opacity=100.0)
        items.append((st["D"], L, levels, bbox, st))
    items.sort(key=lambda it: -it[0])
    for D, L, levels, bbox, st in items:
        d = D - c
        if d < 2 or st["opacity"] <= 0.5:
            continue
        sc_world = F / d * unit                      # Ausgabe-px pro Welt-Einheit
        scale = L["world_w"] * sc_world / L["px_w"]   # Ausgabe-px pro Quell-px
        mx = W / 2 + st["x"] * sc_world               # Bildposition der Leinwandmitte
        my = H / 2 + st["y"] * sc_world
        lvl = 0
        while lvl + 1 < len(levels) and scale * (2 ** (lvl + 1)) <= 1.0:
            lvl += 1
        src = levels[lvl]
        fct = 2 ** lvl
        s = scale * fct
        a = 1 / s
        ox = (L["px_w"] / 2 - bbox[0]) / fct          # Leinwandmitte in Stufen-Koordinaten
        oy = (L["px_h"] / 2 - bbox[1]) / fct
        X0 = max(0, int(math.floor(mx - ox * s)) - 1)
        Y0 = max(0, int(math.floor(my - oy * s)) - 1)
        X1 = min(W, int(math.ceil(mx + (src.width - ox) * s)) + 1)
        Y1 = min(H, int(math.ceil(my + (src.height - oy) * s)) + 1)
        if X1 <= X0 or Y1 <= Y0:
            continue
        tile = src.transform((X1 - X0, Y1 - Y0), Image.AFFINE,
                             (a, 0, (X0 - mx) * a + ox, 0, a, (Y0 - my) * a + oy),
                             resample=Image.BILINEAR)
        if st["opacity"] < 99.5:
            o = st["opacity"] / 100
            tile.putalpha(tile.getchannel("A").point(lambda v: int(v * o)))
        out.alpha_composite(tile, (X0, Y0))
    return out.convert("RGB")


# --------------------------------------------------------------------------- Video
def _frame(args):
    i, fps, W, scene = args
    t = i / fps
    im = render(t, scene, W)
    fade = min(1.0, t / 1.2, (DURATION - t) / 1.2)
    if fade < 1:
        im = Image.blend(Image.new("RGB", im.size), im, max(fade, 0))
    return im.tobytes()


def _init(scene):
    load(scene)


def video(scene="static", W=1920, fps=25, workers=3):
    H = W * 9 // 16
    nfr = int(DURATION * fps) + 1
    name = "twin_peaks_parallax_preview.mp4" if scene == "static" else "twin_peaks_parallax_animiert.mp4"
    out = os.path.join(ROOT, "preview", name)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    with Pool(workers, initializer=_init, initargs=(scene,)) as pool:
        for k, buf in enumerate(pool.imap(_frame, [(i, fps, W, scene) for i in range(nfr)], chunksize=4)):
            ff.stdin.write(buf)
            if k % 100 == 0:
                print(f"frame {k}/{nfr}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("->", out)


STILLS = [0, 14, 26, 34.5, 43, 47.5]


def stills():
    for f_ in os.listdir(os.path.join(ROOT, "preview")):
        if f_.startswith("still_"):
            os.remove(os.path.join(ROOT, "preview", f_))
    for t in STILLS:
        render(t).save(os.path.join(ROOT, "preview", f"still_{t:04.1f}s.png"))


def sheet():
    items = sorted(load("static"), key=lambda it: -it[0]["D"])
    cols, tw = 5, 370
    th = tw * 9 // 16
    rows = math.ceil(len(items) / cols)
    pad, lab = 14, 34
    S = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad), (24, 24, 24))
    dr = ImageDraw.Draw(S)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for i, (L, levels, bbox) in enumerate(items):
        r, cc = divmod(i, cols)
        x, y = pad + cc * (tw + pad), pad + r * (th + lab + pad)
        chk = Image.new("RGB", (tw, th), (200, 200, 200))
        cd = ImageDraw.Draw(chk)
        for yy in range(0, th, 12):
            for xx in range(0, tw, 12):
                if (xx // 12 + yy // 12) % 2:
                    cd.rectangle([xx, yy, xx + 11, yy + 11], fill=(150, 150, 150))
        k = L["px_w"] / tw
        full = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        small = levels[0].resize((max(1, round(levels[0].width / k)), max(1, round(levels[0].height / k))), Image.BOX)
        full.paste(small, (round(bbox[0] / k), round(bbox[1] / k)))
        chk.paste(full, (0, 0), full)
        S.paste(chk, (x, y))
        dr.text((x, y + th + 4), f"{L['file']}  ·  D={L['D']:.0f}", fill=(235, 235, 235), font=font)
        dr.text((x, y + th + 19), L["title"][:52], fill=(160, 160, 160), font=font)
    S.save(os.path.join(ROOT, "preview", "contact_sheet.png"))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
    W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
    fps = int(sys.argv[3]) if len(sys.argv) > 3 else 25
    if cmd == "video":
        video("static", W, fps)
    elif cmd == "anim":
        video("anim", W, fps)
    elif cmd == "sheet":
        sheet()
    else:
        stills()
