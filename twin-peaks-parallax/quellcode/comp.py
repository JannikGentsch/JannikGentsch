import sys, os, glob
import numpy as np
from PIL import Image
OUT = "/home/user/JannikGentsch/twin-peaks-parallax"
files = sorted(glob.glob(os.path.join(OUT, '0*.png')))
if len(sys.argv) > 2:
    files = [f for f in files if os.path.basename(f)[:2] in sys.argv[2].split(',')]
base = None
for f in files:
    im = Image.open(f).convert('RGBA')
    base = im if base is None else Image.alpha_composite(base, im)
base = base.convert('RGB')
dst = sys.argv[1]
w = 1920 if 'full' not in dst else base.width
base.resize((w, w * 9 // 16), Image.LANCZOS).save(dst, quality=92)
print(dst, [os.path.basename(f) for f in files])
