import glob, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

OUT = "/home/user/JannikGentsch/twin-peaks-parallax"
files = sorted(glob.glob(os.path.join(OUT, '0*.png')))
labels = ['01 Himmel (statisch)', '02 Wolken', '03 Berge – Twin Peaks', '04 Nebel',
          '05 Wald hinten + Wasserfall + Lodge', '06 Wald Mitte', '07 Vordergrund: Tanne, Eule, Schild']
CW, CH = 1920, 1080
bg = np.zeros((CH, CW, 3), np.float32)
yy = np.linspace(0, 1, CH)[:, None, None]
bg[:] = np.array([0.93, 0.92, 0.90]) * (1 - yy * 0.08)
canvas = bg.copy()
tw, th = 760, 428
quad_rel = np.float32([[0, 0], [500, 70], [500, 70 + 300], [0, th]])
x0, y0, dx, dy = 40, 70, 118, 70
font = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-SemiBold.otf', 21)
font_b = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 30)
font_s = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Regular.otf', 20)
label_pos = []
for i, f in enumerate(files):
    im = np.asarray(Image.open(f).convert('RGBA').resize((tw, th), Image.LANCZOS)).astype(np.float32) / 255
    a = im[..., 3:4]
    plane = im[..., :3] * a + np.array([1, 1, 1]) * (1 - a)       # transparent -> white
    pa = np.clip(a[..., 0] + 0.35, 0, 1) if i else np.ones((th, tw), np.float32)
    src = np.float32([[0, 0], [tw, 0], [tw, th], [0, th]])
    dst = quad_rel + np.float32([x0 + i * dx, y0 + i * dy])
    M = cv2.getPerspectiveTransform(src, dst)
    wp = cv2.warpPerspective(plane, M, (CW, CH), flags=cv2.INTER_AREA)
    wa = cv2.warpPerspective(pa, M, (CW, CH), flags=cv2.INTER_LINEAR)[..., None]
    canvas = wp * wa + canvas * (1 - wa)
    label_pos.append(dst)
img = Image.fromarray((np.clip(canvas, 0, 1) * 255).astype(np.uint8))
d = ImageDraw.Draw(img)
for i, dst in enumerate(label_pos):
    d.line([tuple(p) for p in dst] + [tuple(dst[0])], fill=(20, 20, 20), width=2)
for i, dst in enumerate(label_pos):
    tx, ty = dst[1]
    lx, ly = 1500, 150 + i * 92
    d.line([(tx, ty), (lx - 12, ly + 12)], fill=(200, 30, 30), width=2)
    d.ellipse([tx - 5, ty - 5, tx + 5, ty + 5], fill=(200, 30, 30))
    d.text((lx, ly), labels[i], font=font, fill=(20, 20, 20))
z = ['2D-Ebene, statisch', 'Z 11000 · Skal. 256 %', 'Z 8000 · Skal. 200 %', 'Z 5000 · Skal. 144 %', 'Z 3500 · Skal. 116 %', 'Z 1500 · Skal. 78 %', 'Z 0 · Skal. 50 %']
for i in range(7):
    d.text((1500, 150 + i * 92 + 28), f'AE: {z[i]}', font=font_s, fill=(120, 120, 120))
d.text((1500, 60), 'Twin Peaks – Ebenenaufbau', font=font_b, fill=(200, 30, 30))
# camera
cx, cy = x0 + 6 * dx + 560, y0 + 6 * dy + 260
d.line([(x0 + 250, y0 + 200), (cx, cy)], fill=(200, 30, 30), width=3)
d.polygon([(cx, cy), (cx + 70, cy - 25), (cx + 70, cy + 40)], outline=(20, 20, 20), width=3)
d.text((cx - 10, cy + 50), 'Kamera', font=font_s, fill=(20, 20, 20))
img.save(os.path.join(OUT, 'aufbau_ebenen.png'))
print('ok')
