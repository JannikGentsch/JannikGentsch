"""Single source of truth for the 2001 zoom scene.

Screen = 1920x1080 comp. Every layer is described by where it sits ON SCREEN at the start
(centre x/y and width in comp pixels) and by its distance D from the camera (AE units).
AE camera: 50 mm preset, zoom ZM = 2666.7, start position z = -ZM.
"""
ZM = 2666.7
FW, FH = 1920, 1080
DUR = 20.0                 # seconds (comp length)
T_MOVE = 15.0              # camera move; then black + HAL eye
D_TARGET = 15000.0         # Monolith – the camera flies into it
ZOOM_END = 44.0            # final magnification of the monolith (front face fills the frame)
C_END = D_TARGET * (1 - 1 / ZOOM_END)   # camera travel

# name, file, D (None = static 2D), (cx, cy, screen_width)
LAYERS = [
    ('Sterne', '01_sterne_statisch.png', None, (960, 540, 1920)),
    ('Milchstrasse + Sonne', '02_milchstrasse_sonne.png', 40000.0, (960, 540, 1920)),
    ('Ganymed', '03_mond_ganymed.png', 24000.0, (1500, 430, 36)),
    ('Europa', '04_mond_europa.png', 19500.0, (640, 330, 26)),
    ('Jupiter', '05_jupiter.png', 16000.0, (960, 540, 240)),
    ('Monolith', '06_monolith.png', D_TARGET, (960, 540, None)),   # width from file aspect
    ('Kallisto', '07_mond_kallisto.png', 12000.0, (1250, 700, 42)),
    ('Io', '08_mond_io.png', 9000.0, (760, 420, 48)),
    ('Raumschiff', '09_raumschiff.png', 6500.0, (960, 540, 1920)),
    ('Raumstation', '10_raumstation_rad.png', 4200.0, (960, 540, 1920)),
    ('Innenraum + HAL', '11_innenraum_fenster_hal.png', ZM, (960, 540, 1920)),
    ('Sessel', '12_sessel_vordergrund.png', 2000.0, (960, 540, 1920)),
]
MONOLITH_SCREEN_H = 110


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def cam_travel(t_sec):
    """camera z-travel: the monolith's magnification grows exponentially (constant perceived zoom speed)"""
    e = ease(t_sec / T_MOVE)
    return D_TARGET * (1 - ZOOM_END ** (-e))


# --- HAL eye: 2D overlays in the centre once the monolith fills the frame (~13.5 s)
EYE_FILE_LENS_D = 1000      # lens diameter in the PNG (px)
EYE_SCREEN_LENS_D = 380     # lens diameter on screen (comp px)
EYE_SCALE = 100.0 * EYE_SCREEN_LENS_D / EYE_FILE_LENS_D
PULSE_START, PULSE_PERIOD = 16.2, 2.4
# name, file, blend, opacity keyframes (s, %), pulse after PULSE_START
OVERLAYS = [
    ('HAL Auge – Linse', '13_hal_auge_linse.png', 'normal', [(14.0, 0), (14.6, 100)], False),
    ('HAL Auge – Leuchten', '14_hal_auge_leuchten.png', 'add',
     [(14.6, 0), (14.9, 60), (15.0, 15), (15.15, 80), (15.3, 40), (16.2, 100)], True),
]


def overlay_opacity(keys, t, pulse):
    import math
    if pulse and t > PULSE_START:
        return 88 + 12 * math.cos(2 * math.pi * (t - PULSE_START) / PULSE_PERIOD)
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)
    return keys[-1][1]
