# Depth Parallax – Twin Peaks

Assets for the assignment "Depth Parallax" (OM Grundlagen der Animation): seven depth layers, 16:9,
each **3840 × 2160 px** (2× headroom for a Full-HD comp of 1920 × 1080).

![Composite](vorschau_komplett.jpg)

## Layers (back → front)

| # | File | Content | Transparent |
|---|------|---------|-------------|
| 01 | `01_hintergrund_himmel.png` | Static horizon/background: dusk sky, stars, sun glow | no (opaque) |
| 02 | `02_wolken.png` | Stratus cloud bands with warm underside light | yes |
| 03 | `03_berge_twin_peaks.png` | The two snow-capped peaks + distant range, atmospheric haze | yes |
| 04 | `04_nebel.png` | Fog bands at the foot of the mountains | yes |
| 05 | `05_wald_hinten_wasserfall_lodge.png` | Far forest slope, rock cliff with waterfall, lodge with lit windows | yes |
| 06 | `06_wald_mitte.png` | Middle row of fir trees (Douglas firs) | yes |
| 07 | `07_vordergrund_tanne_eule_schild.png` | Fir trunk + branches, owl, "Welcome to Twin Peaks" sign, grass/ferns | yes |

The brief asks for: static horizon ✔ · clouds ✔ · at least 3 more layers ✔ (5 more).

PNGs with **straight alpha**. If After Effects asks on import: *Interpret alpha → Straight (Unmatted)*.

## Suggested After Effects setup (camera move into depth)

Comp 1920 × 1080, camera preset **50 mm** (zoom 2666.7, camera at Z = −2666.7).
Each layer is a 3D layer. Scale = 50 % × (2666.7 + Z) / 2666.7, so every layer starts out filling the frame exactly:

| Layer | Position Z | Scale |
|-------|-----------:|------:|
| 01 Sky | – (2D layer, static) | 50 % |
| 02 Clouds | 11000 | 256 % |
| 03 Mountains | 8000 | 200 % |
| 04 Fog | 5000 | 144 % |
| 05 Far forest / waterfall / lodge | 3500 | 116 % |
| 06 Middle forest | 1500 | 78 % |
| 07 Foreground | 0 | 50 % |

Camera move: animate the camera Z from −2666.7 to about **−1350**. The foreground is then enlarged at most ~2×,
which matches the 4K resolution exactly, so nothing pixelates. The target point is roughly the lodge and the waterfall.

Optional extras:
- **Depth of field**: Camera → Depth of Field on, focus distance on the middle forest (~4100), aperture fairly wide.
- **Life in the image**: let clouds (02) and fog (04) drift slowly along X; *Turbulent Displace* on the waterfall;
  let the owl's eyes glow/blink with a mask on layer 07; window flicker in the lodge.
- **Side scroller**: same setup, move the camera along X instead of Z (or keep the layers 2D and move them at
  speeds of roughly 1 : 0.64 : 0.43 : 0.35 : 0.25 : 0.2 from front to back).

## Previews

- `vorschau_kamerafahrt_tiefe.mp4` – test dolly into depth using the values above (8 s, 1080p)
- `vorschau_side_scroller.mp4` – lateral parallax movement (7 s, 1080p)
- `aufbau_ebenen.png` – exploded view of the layer setup
- `vorschau_komplett.jpg` – all layers composited, 3840 × 2160

## Source code

Everything is generated procedurally (Python, NumPy, OpenCV, Pillow), see `quellcode/`.
Order: `back.py` → `forest.py` → `fore.py` → `comp.py` / `anim.py` / `diagram.py`.
The output path is set as `OUT` in `common.py`.
