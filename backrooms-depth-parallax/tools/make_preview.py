"""
Vorschau-Material zu den Backrooms-Ebenen:
  vorschau/composite_start.png      – alle Ebenen übereinander (Kamera-Startposition)
  vorschau/explosionsansicht.png    – schematischer Ebenen-Aufbau
  vorschau/kamerafahrt_vorschau.mp4 – simulierte Tiefenfahrt (wie AE-Kamera, inkl. Tiefenschärfe)

Die Simulation nutzt exakt die Geometrie aus der AE-Tabelle in README.md:
Jede Ebene liegt auf ihrer Tiefe 'plane' (Meter) und füllt in der Startposition
das Bild. Fährt die Kamera um c Meter vor, wird die Ebene um plane/(plane-c)
um die Bildmitte vergrößert.
"""
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EB = os.path.join(ROOT, 'ebenen')
LI = os.path.join(ROOT, 'licht')
OUT = os.path.join(ROOT, 'vorschau')

# (Datei, Tiefe in m, Glow-Datei oder None)
STACK = [
    ('00_hintergrund', 35.0, '00_hintergrund_glow'),
    ('01_wolken_dunst_fern', 22.0, None),
    ('02_durchgang', 14.0, '02_durchgang_glow'),
    ('03_wolken_dunst_nah', 11.5, None),
    ('04_saeulengang', 9.0, '04_saeulengang_glow'),
    ('05_vordergrund', 4.5, '05_vordergrund_glow'),
    ('06_staub', 3.0, None),
]
FW, FH = 1920, 1080
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
FONTB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def load():
    L = {}
    for name, _, glow in STACK:
        L[name] = Image.open(os.path.join(EB, name + '.png')).convert('RGBA')
        if glow:
            L[glow] = Image.open(os.path.join(LI, glow + '.png')).convert('RGB')
    return L


def composite_start(L):
    w, h = L['00_hintergrund'].size
    base = Image.new('RGBA', (w, h), (0, 0, 0, 255))
    for name, _, _ in STACK:
        base = Image.alpha_composite(base, L[name])
    base.convert('RGB').save(os.path.join(OUT, 'composite_start.png'))
    base.convert('RGB').resize((1920, 1080), Image.LANCZOS).save(os.path.join(OUT, 'composite_start_1080p.jpg'), quality=92)


# ---------------------------------------------------------------- Video
def ease(t):
    return t * t * (3 - 2 * t)


def frame(L, c, focus, flick, vign, rng):
    acc = np.zeros((FH, FW, 3), np.float32)
    for name, plane, glow in STACK:
        d = plane - c
        if d < 0.35:
            continue
        m = plane / d
        im = L[name]
        w, h = im.size
        cw, ch = w / m, h / m
        box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
        fr = im.resize((FW, FH), Image.BILINEAR, box=box)
        # Tiefenschärfe
        if not name.startswith(('01', '03')):
            r = 18.0 * abs(1.0 / d - 1.0 / focus)
            if r > 0.4:
                fr = fr.convert('RGBa').filter(ImageFilter.GaussianBlur(float(r))).convert('RGBA')
        a = np.asarray(fr, np.float32) / 255.0
        op = 1.0
        if name.startswith(('01', '03', '06')):
            op = np.clip((d - 0.6) / 2.5, 0, 1)      # Dunst/Staub vor dem Durchfliegen ausblenden
        al = a[..., 3:4] * op
        acc = acc * (1 - al) + a[..., :3] * al
        if glow:
            g = L[glow].resize((FW, FH), Image.BILINEAR, box=box)
            acc = acc + np.asarray(g, np.float32) / 255.0 * 0.55 * flick.get(glow, 1.0)
    acc = np.clip(acc, 0, 1)
    acc *= vign[..., None]
    acc += rng.normal(0, 0.010, (FH, FW, 1)).astype(np.float32)
    return (np.clip(acc, 0, 1) * 255).astype(np.uint8)


def video(L, seconds=10, fps=25, c_end=17.0):
    n = seconds * fps
    yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
    r = np.hypot((xx - FW / 2) / (FW / 2), (yy - FH / 2) / (FH / 2))
    vign = (1 - 0.35 * np.clip(r - 0.35, 0, 1) ** 1.6).astype(np.float32)
    rng = np.random.default_rng(1)
    path = os.path.join(OUT, 'kamerafahrt_vorschau.mp4')
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{FW}x{FH}', '-r', str(fps), '-i', '-', '-c:v', 'libx264',
                          '-preset', 'slow', '-crf', '25', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path],
                         stdin=subprocess.PIPE)
    frng = np.random.default_rng(5)
    for i in range(n):
        t = i / (n - 1)
        c = c_end * ease(t)
        # Fokus: auf die Tür, nach dem Durchfahren auf den Gang dahinter
        k = np.clip((c - 9.5) / 3.5, 0, 1)
        k = k * k * (3 - 2 * k)
        focus = (1 - k) * max(14.0 - c, 1.0) + k * 18.0
        f2 = 1.0
        if 60 <= i % 90 < 66 or frng.random() < 0.04:
            f2 = frng.uniform(0.0, 0.5)
        flick = {'02_durchgang_glow': f2, '04_saeulengang_glow': 1.0 if frng.random() > 0.02 else 0.4}
        p.stdin.write(frame(L, c, focus, flick, vign, rng).tobytes())
    p.stdin.close()
    p.wait()


# ---------------------------------------------------------- Explosionsansicht
def look_at(eye, target):
    f = target - eye
    f /= np.linalg.norm(f)
    up = np.array([0, -1.0, 0])
    r = np.cross(f, up)
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return r, u, f


def persp_coeffs(dst, src):
    """Koeffizienten für Image.transform(PERSPECTIVE): Zielpunkte -> Quellpunkte."""
    A, B = [], []
    for (x, y), (X, Y) in zip(dst, src):
        A.append([x, y, 1, 0, 0, 0, -X * x, -X * y])
        A.append([0, 0, 0, x, y, 1, -Y * x, -Y * y])
        B += [X, Y]
    return np.linalg.solve(np.array(A, float), np.array(B, float)).tolist()


def explode(L):
    CW, CH = 3200, 1800
    canvas = Image.new('RGBA', (CW, CH), (255, 255, 255, 255))
    dr = ImageDraw.Draw(canvas)
    eye = np.array([-34.0, -14.0, -30.0])
    target = np.array([0.0, 0.0, 17.0])
    r, u, f = look_at(eye, target)
    foc = 2900.0

    def proj(p):
        v = p - eye
        x, y, z = v @ r, v @ u, v @ f
        return (CW * 0.50 + foc * x / z, CH * 0.53 - foc * y / z)

    spacing = 6.0
    pw, ph = 16.0, 9.0
    font = ImageFont.truetype(FONT, 34)
    fontb = ImageFont.truetype(FONTB, 38)
    # Boden-Raster wie auf der Folie
    for i in range(0, 22):
        z0, z1 = i * 2.0 - 7, i * 2.0 - 6
        col = (196, 182, 150, 255) if i % 2 else (246, 240, 228, 255)
        q = [proj(np.array(p)) for p in ([-10, 5.5, z0], [10, 5.5, z0], [10, 5.5, z1], [-10, 5.5, z1])]
        dr.polygon(q, fill=col)
    n = len(STACK)
    labels = []
    for idx in range(n - 1, -1, -1):
        name, plane, _ = STACK[idx]
        zc = (n - 1 - idx) * spacing
        corners3 = [np.array(p) for p in ([-pw / 2, -ph / 2, zc], [pw / 2, -ph / 2, zc],
                                          [pw / 2, ph / 2, zc], [-pw / 2, ph / 2, zc])]
        q = [proj(p) for p in corners3]
        im = L[name]
        w, h = im.size
        co = persp_coeffs(q, [(0, 0), (w, 0), (w, h), (0, h)])
        warped = im.transform((CW, CH), Image.PERSPECTIVE, co, Image.BICUBIC)
        mask = Image.new('L', (CW, CH), 0)
        ImageDraw.Draw(mask).polygon(q, fill=255)
        wa = np.asarray(warped).copy()
        wa[..., 3] = (wa[..., 3].astype(np.float32) * (np.asarray(mask) / 255.0)).astype(np.uint8)
        if name.startswith(('01', '03', '06')):
            # transparente Ebenen etwas sichtbar machen
            tint = Image.new('RGBA', (CW, CH), (255, 255, 255, 0))
            ImageDraw.Draw(tint).polygon(q, fill=(235, 235, 235, 70))
            canvas = Image.alpha_composite(canvas, tint)
        canvas = Image.alpha_composite(canvas, Image.fromarray(wa, 'RGBA'))
        dr = ImageDraw.Draw(canvas)
        dr.line(q + [q[0]], fill=(20, 20, 20, 255), width=4)
        labels.append((q, name, plane))
    # Sichtachse
    p0 = proj(np.array([0, 0, -6.0]))
    p1 = proj(np.array([0, 0, (n - 1) * spacing]))
    steps = 40
    for i in range(steps):
        if i % 2:
            continue
        a = np.array(p0) + (np.array(p1) - np.array(p0)) * i / steps
        b = np.array(p0) + (np.array(p1) - np.array(p0)) * (i + 1) / steps
        dr.line([tuple(a), tuple(b)], fill=(200, 20, 20, 255), width=6)
    # Kamera-Symbol
    cpos = np.array([0, 0, -6.0])
    fr = [proj(cpos + np.array(p)) for p in ([-1.6, -0.9, 2.5], [1.6, -0.9, 2.5], [1.6, 0.9, 2.5], [-1.6, 0.9, 2.5])]
    cp = proj(cpos)
    for pt in fr:
        dr.line([cp, pt], fill=(20, 20, 20, 255), width=3)
    dr.line(fr + [fr[0]], fill=(20, 20, 20, 255), width=3)
    dr.text((cp[0] - 120, cp[1] + 30), 'Kamera', font=fontb, fill=(200, 20, 20, 255))
    # Beschriftungen: Nummern-Marken an den Ebenen + Legende
    desc = {'00': 'statischer Hintergrund / Horizont (endloser Gang)',
            '01': 'Wolken-Ebene: Dunstschwaden fern',
            '02': 'Querwand mit Tür + Seitendurchgang rechts',
            '03': 'Wolken-Ebene: Dunstschwaden nah (Bodennebel)',
            '04': 'Säule + dunkler Nebenraum links',
            '05': 'Vordergrund: Säule links, erste Leuchte',
            '06': 'Staubpartikel (optional, vor der Kamera)'}
    for q, name, plane in labels:
        x, y = q[0]
        num = name[:2]
        dr.ellipse([x - 30, y - 30, x + 30, y + 30], fill=(200, 20, 20, 255))
        dr.text((x, y), num, font=fontb, fill=(255, 255, 255, 255), anchor='mm')
    ly = CH - 60 - 60 * len(STACK)
    dr.rounded_rectangle([36, ly - 50, 1700, ly + 60 * len(STACK) - 10], radius=16,
                         fill=(255, 255, 255, 235), outline=(200, 200, 200, 255), width=2)
    for i, (name, plane, _) in enumerate(STACK):
        yy = ly + i * 60
        dr.ellipse([60, yy - 24, 108, yy + 24], fill=(200, 20, 20, 255))
        dr.text((84, yy), name[:2], font=font, fill=(255, 255, 255, 255), anchor='mm')
        dr.text((130, yy), f'{name}.png  ·  {plane:g} m  ·  {desc[name[:2]]}', font=font,
                fill=(30, 30, 30, 255), anchor='lm')
    dr.text((60, 50), 'Backrooms – Ebenenaufbau für Kamerafahrt in die Tiefe', font=fontb, fill=(200, 20, 20, 255))
    dr.text((60, 100), 'schematisch, gleiche Abstände; echte Tiefen siehe README', font=font, fill=(90, 90, 90, 255))
    canvas.convert('RGB').save(os.path.join(OUT, 'explosionsansicht.png'))


if __name__ == '__main__':
    import sys
    os.makedirs(OUT, exist_ok=True)
    L = load()
    what = sys.argv[1:] or ['composite', 'explode', 'video']
    if 'composite' in what:
        composite_start(L)
    if 'explode' in what:
        explode(L)
    if 'video' in what:
        video(L)
