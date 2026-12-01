"""Preview animations: dolly into depth + lateral parallax pan (1920x1080, 25 fps)."""
import glob, os, subprocess, sys
import numpy as np, cv2
from PIL import Image

OUT = "/home/user/JannikGentsch/twin-peaks-parallax"
files = sorted(glob.glob(os.path.join(OUT, '0*.png')))
# distance camera->layer in AE (50mm camera in a 1920x1080 comp: zoom 2666.7, layer Z + 2666.7)
Z = [None, 13666.7, 10666.7, 7666.7, 6166.7, 4166.7, 2666.7]
FW, FH, FPS = 1920, 1080, 25

full, half = [], []
for f in files:
    a = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32) / 255
    a[..., :3] *= a[..., 3:4]            # premultiply
    full.append(a)
    half.append(cv2.resize(a, (FW, FH), interpolation=cv2.INTER_AREA))


def ease(t):
    return t * t * (3 - 2 * t)


def ffmpeg(path):
    return subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                             '-s', f'{FW}x{FH}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-pix_fmt',
                             'yuv420p', '-crf', '19', '-preset', 'medium', '-movflags', '+faststart', path],
                            stdin=subprocess.PIPE)


def render(frame_fn, n, path):
    p = ffmpeg(path)
    for i in range(n):
        img = frame_fn(i / (n - 1))
        p.stdin.write((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8).tobytes())
    p.stdin.close()
    p.wait()
    print('wrote', path)


def place(idx, s, tx, ty):
    """scale layer idx by s (relative to frame) around target (tx,ty) in 4K coords"""
    if s < 1.8:
        src, k = half[idx], 1.0
        T = (tx / 2, ty / 2)
    else:
        src, k = full[idx], 0.5
        T = (tx, ty)
    sk = s * k
    M = np.float32([[sk, 0, T[0] * k * (1 - s)],
                    [0, sk, T[1] * k * (1 - s)]])
    # maps src p -> p*sk + T*k*(1-s)  (target stays fixed)
    return cv2.warpAffine(src, M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def comp(layers):
    out = layers[0][..., :3].copy()
    for L in layers[1:]:
        out = L[..., :3] + out * (1 - L[..., 3:4])
    return out


TX, TY = 0.585 * 3840, 0.60 * 2160    # dolly target: lodge & falls


def dolly(t):
    c = ease(t) * 1300                # camera z travel (AE units)
    layers = [half[0]]
    for i in range(1, len(files)):
        s = Z[i] / (Z[i] - c) * 1.01
        layers.append(place(i, s, TX, TY))
    return comp(layers)


def pan(t):
    x = (ease(t) - 0.5) * 2           # -1..1
    layers = []
    for i in range(len(files)):
        par = 0 if Z[i] is None else 2666.7 / Z[i]   # parallax factor
        sc = 1.0 + 0.22 * par + 0.01
        dx = -x * 200 * par                         # px in 1080 space
        M = np.float32([[sc * 0.5, 0, FW / 2 * (1 - sc) + dx], [0, sc * 0.5, FH / 2 * (1 - sc)]])
        src = full[i]
        layers.append(cv2.warpAffine(src, M, (FW, FH), flags=cv2.INTER_AREA if sc < 1.2 else cv2.INTER_LINEAR,
                                     borderMode=cv2.BORDER_CONSTANT, borderValue=0) if i else half[0])
    return comp(layers)


if __name__ == '__main__':
    w = sys.argv[1:] or ['dolly', 'pan']
    if 'dolly' in w:
        render(dolly, 8 * FPS, os.path.join(OUT, 'vorschau_kamerafahrt_tiefe.mp4'))
    if 'pan' in w:
        render(pan, 7 * FPS, os.path.join(OUT, 'vorschau_side_scroller.mp4'))
