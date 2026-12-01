"""Preview renderer that uses exactly the AE camera model from scene.py.
Also checks the resolution of every layer: source pixels per screen pixel while it is visible."""
import os, sys, subprocess, math
import numpy as np, cv2
from PIL import Image
import scene as S

OUT = "/home/user/JannikGentsch/2001-space-odyssey-zoom"


def load():
    layers = []
    for name, fn, D, (cx, cy, sw) in S.LAYERS:
        im = np.asarray(Image.open(os.path.join(OUT, fn)).convert('RGBA')).astype(np.float32) / 255
        im[..., :3] *= im[..., 3:4]
        fh, fw = im.shape[:2]
        if sw is None:
            sw = S.MONOLITH_SCREEN_H * fw / fh
        pyr = [im]
        while min(pyr[-1].shape[:2]) > 64:
            pyr.append(cv2.pyrDown(pyr[-1]))
        layers.append(dict(name=name, fn=fn, D=D, cx=cx, cy=cy, sw=sw, fw=fw, fh=fh, pyr=pyr,
                           min_ratio=1e9, max_m=1.0))
    return layers


def load_overlays():
    out = []
    for name, fn, blend, keys, pulse in S.OVERLAYS:
        im = np.asarray(Image.open(os.path.join(OUT, fn)).convert('RGBA')).astype(np.float32) / 255
        im[..., :3] *= im[..., 3:4]
        out.append(dict(name=name, img=im, blend=blend, keys=keys, pulse=pulse))
    return out


def overlays(out, t, ovs, scale):
    OW, OH = out.shape[1], out.shape[0]
    for o in ovs:
        op = S.overlay_opacity(o['keys'], t, o['pulse']) / 100
        if op <= 0:
            continue
        sp = S.EYE_SCALE / 100 * scale
        h, w = o['img'].shape[:2]
        M = np.float32([[sp, 0, OW / 2 - w / 2 * sp], [0, sp, OH / 2 - h / 2 * sp]])
        wp = cv2.warpAffine(o['img'], M, (OW, OH), flags=cv2.INTER_AREA, borderValue=0)
        if o['blend'] == 'add':
            out = out + wp[..., :3] * op
        else:
            out = wp[..., :3] * op + out * (1 - wp[..., 3:4] * op)
    return np.clip(out, 0, 1)


def frame(layers, c, scale=1.0, stats=False):
    OW, OH = int(S.FW * scale), int(S.FH * scale)
    out = np.zeros((OH, OW, 3), np.float32)
    for L in layers:
        if L['D'] is None:
            m = 1.0
        else:
            dist = L['D'] - c
            if dist < 30:
                continue
            m = L['D'] / dist
        sp = L['sw'] * m / L['fw'] * scale              # screen px per source px
        ccx = (S.FW / 2 + (L['cx'] - S.FW / 2) * m) * scale
        ccy = (S.FH / 2 + (L['cy'] - S.FH / 2) * m) * scale
        hw, hh = L['fw'] * sp / 2, L['fh'] * sp / 2
        if ccx + hw < 0 or ccx - hw > OW or ccy + hh < 0 or ccy - hh > OH:
            continue
        k = int(np.clip(math.floor(math.log2(1 / sp)) if sp < 1 else 0, 0, len(L['pyr']) - 1))
        src = L['pyr'][k]
        f = 2 ** k
        M = np.float32([[sp * f, 0, ccx - L['fw'] / 2 * sp], [0, sp * f, ccy - L['fh'] / 2 * sp]])
        wp = cv2.warpAffine(src, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        a = wp[..., 3:4]
        out = wp[..., :3] + out * (1 - a)
        if stats and L['D'] is not None and float(a.sum()) > 400 * scale * scale:
            L['min_ratio'] = min(L['min_ratio'], 1 / sp * scale)
            L['max_m'] = max(L['max_m'], m)
    return np.clip(out, 0, 1)


def video(layers, path, fps=25, sub=3):
    n = int(S.DUR * fps)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{S.FW}x{S.FH}', '-r', str(fps), '-i', '-', '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
                          '-crf', '18', '-preset', 'medium', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    for i in range(n + 1):
        acc = np.zeros((S.FH, S.FW, 3), np.float32)
        for j in range(sub):                         # motion blur: 180 deg shutter
            t = (i + (j / sub - 0.5) * 0.5) / fps
            acc += frame(layers, S.cam_travel(max(0, t)), stats=(j == sub // 2))
        acc = overlays(acc / sub, i / fps, OVS, 1.0) * sub
        p.stdin.write((acc / sub * 255 + 0.5).astype(np.uint8).tobytes())
        if i % 50 == 0:
            print('frame', i, flush=True)
    p.stdin.close()
    p.wait()


if __name__ == '__main__':
    layers = load()
    OVS = load_overlays()
    what = sys.argv[1:] or ['stills', 'video']
    if 'stills' in what:
        for t, nm in [(0, 'vorschau_start.jpg'), (S.DUR, 'vorschau_ende.jpg')]:
            img = overlays(frame(layers, S.cam_travel(t), scale=2.0), t, OVS, 2.0)
            Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, nm), quality=93)
        strip = []
        for t in np.linspace(0, S.DUR, 8):
            strip.append(overlays(frame(layers, S.cam_travel(t), scale=0.25), t, OVS, 0.25))
        sheet = np.vstack([np.hstack(strip[:4]), np.hstack(strip[4:])])
        Image.fromarray((sheet * 255).astype(np.uint8)).save(os.path.join(OUT, 'vorschau_ablauf.jpg'), quality=92)
    if 'video' in what:
        video(layers, os.path.join(OUT, 'vorschau_zoom_2001.mp4'))
        print('\nresolution check (source px per screen px at the largest visible magnification):')
        for L in layers:
            if L['D'] is not None:
                print(f"  {L['name']:22s} max zoom {L['max_m']:5.2f}x   ratio {L['min_ratio']:.2f}")
