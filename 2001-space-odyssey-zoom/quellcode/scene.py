"""Single source of truth for the 2001 zoom scene.

Screen = 1920x1080 comp. Every layer is described by where it sits ON SCREEN at the start
(centre x/y and width in comp pixels) and by its distance D from the camera (AE units).
AE camera: 50 mm preset, zoom ZM = 2666.7, start position z = -ZM.
"""
ZM = 2666.7
FW, FH = 1920, 1080
DUR = 16.0                 # seconds
D_TARGET = 16000.0         # Jupiter
ZOOM_END = 9.0             # final magnification of Jupiter
C_END = D_TARGET * (1 - 1 / ZOOM_END)   # camera travel

# name, file, D (None = static 2D), (cx, cy, screen_width)
LAYERS = [
    ('Sterne', '01_sterne_statisch.png', None, (960, 540, 1920)),
    ('Milchstrasse + Sonne', '02_milchstrasse_sonne.png', 40000.0, (960, 540, 1920)),
    ('Ganymed', '03_mond_ganymed.png', 22000.0, (960, 172, 34)),
    ('Europa', '04_mond_europa.png', 19000.0, (960, 280, 26)),
    ('Jupiter', '05_jupiter.png', D_TARGET, (960, 540, 240)),
    ('Io', '06_mond_io.png', 14800.0, (960, 384, 30)),
    ('Monolith', '07_monolith.png', 13500.0, (1101, 612, None)),   # width from file aspect, height 150
    ('Raumschiff', '08_raumschiff.png', 6500.0, (960, 540, 1920)),
    ('Raumstation', '09_raumstation_rad.png', 4200.0, (960, 540, 1920)),
    ('Innenraum + HAL', '10_innenraum_fenster_hal.png', ZM, (960, 540, 1920)),
    ('Sessel', '11_sessel_vordergrund.png', 2000.0, (960, 540, 1920)),
]
MONOLITH_SCREEN_H = 150


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def cam_travel(t_sec):
    """camera z-travel: Jupiter's magnification grows exponentially (constant perceived zoom speed)"""
    e = ease(t_sec / DUR)
    return D_TARGET * (1 - ZOOM_END ** (-e))
