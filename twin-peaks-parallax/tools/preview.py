#!/usr/bin/env python3
"""
Vorschau-Renderer: projiziert alle Ebenen wie die AE-Kamera (Lochkamera,
Zoom 2666,67 px) und rendert die Kamerafahrt als MP4 bzw. Einzelbilder.

  python3 tools/preview.py stills            -> preview/still_*.png
  python3 tools/preview.py video [W] [fps]   -> preview/twin_peaks_parallax_preview.mp4
  python3 tools/preview.py sheet             -> preview/contact_sheet.png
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

# Kamera-Keyframes (Sekunde, Kameraposition D)  -> identisch mit README-Tabelle
KEYS = [(0, 0), (2, 120), (9, 3600), (15, 8400), (21, 12500), (26, 14800), (30, 15650),
        (32.5, 15990), (34.5, 16040), (38.5, 16095), (42.5, 16450), (45, 16545),
        (47.5, CAM["end"]), (51, CAM["end"])]


def monotone(keys):
    """Monotone kubische Interpolation (Fritsch–Carlson) -> weiche, nie rückwärts laufende Fahrt."""
    xs = [k[0] for k in keys]
    ys = [k[1] for k in keys]
    nk = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(nk - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else (d[i - 1] + d[i]) / 2 for i in range(1, nk - 1)] + [d[-1]]
    m[0] = 0.0
    m[-1] = 0.0
    for i in range(nk - 1):
        if d[i] == 0:
            m[i] = m[i + 1] = 0.0
            continue
        a, b = m[i] / d[i], m[i + 1] / d[i]
        s = a * a + b * b
        if s > 9:
            t = 3 / math.sqrt(s)
            m[i], m[i + 1] = t * a * d[i], t * b * d[i]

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

_PYR = None


def load():
    global _PYR
    if _PYR is not None:
        return _PYR
    pyr = []
    for L in sorted(MAN["layers"], key=lambda L: -L["D"]):
        im = Image.open(os.path.join(ROOT, "png", L["file"] + ".png")).convert("RGBA")
        levels = [im]
        while levels[-1].width > 600:
            p = levels[-1]
            levels.append(p.resize((p.width // 2, p.height // 2), Image.BOX))
        bbox = im.getchannel("A").getbbox()
        if bbox:
            pyr.append((L, levels, bbox))
    _PYR = pyr
    return pyr


def render(c, W=1920):
    H = W * 9 // 16
    unit = W / 1920.0
    out = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    for L, levels, bbox in load():
        d = L["D"] - c
        if d < 2:
            continue
        # Ausgabepixel pro Weltpixel -> Breite der Ebene im Bild
        width_out = L["world_w"] * F / d * unit
        scale = width_out / L["px_w"]               # Ausgabe-px pro Quell-px (Stufe 0)
        lvl = 0
        while lvl + 1 < len(levels) and scale * (2 ** (lvl + 1)) <= 1.0:
            lvl += 1
        src = levels[lvl]
        s = scale * (2 ** lvl)
        # Ausgabe (x,y) -> Quelle
        a = 1 / s
        cx, cy = src.width / 2, src.height / 2
        x0, y0 = cx - (W / 2) * a, cy - (H / 2) * a
        # sichtbarer Inhalt (Alpha-Bounding-Box) -> nur diesen Ausschnitt sampeln
        f = 2 ** lvl
        ox0 = max(0, int(math.floor((bbox[0] / f - x0) / a)) - 1)
        oy0 = max(0, int(math.floor((bbox[1] / f - y0) / a)) - 1)
        ox1 = min(W, int(math.ceil((bbox[2] / f - x0) / a)) + 1)
        oy1 = min(H, int(math.ceil((bbox[3] / f - y0) / a)) + 1)
        if ox1 <= ox0 or oy1 <= oy0:
            continue
        tile = src.transform((ox1 - ox0, oy1 - oy0), Image.AFFINE,
                             (a, 0, x0 + ox0 * a, 0, a, y0 + oy0 * a), resample=Image.BILINEAR)
        out.alpha_composite(tile, (ox0, oy0))
    return out.convert("RGB")


def _frame(args):
    i, fps, W = args
    t = i / fps
    im = render(CAMF(t), W)
    # sanftes Ein-/Ausblenden
    fade = min(1.0, t / 1.2, (DURATION - t) / 1.2)
    if fade < 1:
        im = Image.blend(Image.new("RGB", im.size), im, max(fade, 0))
    return im.tobytes()


def video(W=1920, fps=25):
    H = W * 9 // 16
    nfr = int(DURATION * fps) + 1
    out = os.path.join(ROOT, "preview", "twin_peaks_parallax_preview.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                           "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
                          stdin=subprocess.PIPE)
    with Pool(2, initializer=load) as pool:
        for k, buf in enumerate(pool.imap(_frame, [(i, fps, W) for i in range(nfr)], chunksize=4)):
            ff.stdin.write(buf)
            if k % 100 == 0:
                print(f"frame {k}/{nfr}", flush=True)
    ff.stdin.close()
    ff.wait()
    print("->", out)


def stills():
    times = [0, 8, 14, 20, 26, 29, 31, 34.5, 38.5, 41, 43, 44.5, 47.5]
    for t in times:
        im = render(CAMF(t))
        im.save(os.path.join(ROOT, "preview", f"still_{t:04.1f}s.png"))
        print("still", t, round(CAMF(t)))


def sheet():
    load()
    cols, tw = 5, 370
    th = tw * 9 // 16
    rows = math.ceil(len(_PYR) / cols)
    pad, lab = 14, 34
    S = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + lab + pad) + pad), (24, 24, 24))
    dr = ImageDraw.Draw(S)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
    except OSError:
        font = ImageFont.load_default()
    for i, (L, levels, _bb) in enumerate(_PYR):
        r, cc = divmod(i, cols)
        x, y = pad + cc * (tw + pad), pad + r * (th + lab + pad)
        chk = Image.new("RGB", (tw, th), (200, 200, 200))
        cd = ImageDraw.Draw(chk)
        for yy in range(0, th, 12):
            for xx in range(0, tw, 12):
                if (xx // 12 + yy // 12) % 2:
                    cd.rectangle([xx, yy, xx + 11, yy + 11], fill=(150, 150, 150))
        th_im = levels[-1].resize((tw, th), Image.LANCZOS)
        chk.paste(th_im, (0, 0), th_im)
        S.paste(chk, (x, y))
        dr.text((x, y + th + 4), f"{L['file']}  ·  D={L['D']:.0f}", fill=(235, 235, 235), font=font)
        dr.text((x, y + th + 19), L["title"][:58], fill=(160, 160, 160), font=font)
    S.save(os.path.join(ROOT, "preview", "contact_sheet.png"))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
    if cmd == "video":
        video(int(sys.argv[2]) if len(sys.argv) > 2 else 1920, int(sys.argv[3]) if len(sys.argv) > 3 else 25)
    elif cmd == "sheet":
        sheet()
    else:
        stills()
