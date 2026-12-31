"""Choreography, second take. `t` is seconds since the scene began; kick, snap, tone, bass
and pad come from the song. Now there is a camera, and time itself can be played."""
from math import sin, cos, pi


def ease(t, a=0.0, b=1.0):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def idle(p, t):
    # a point. it listens
    p.dust = 1.5 * ease(t, 0, 4)
    p.shape("galaxy", size=760)
    p.form = 0.007 * ease(t, 1, 8)
    p.curl = 0.12 + 0.25 * p.tone
    p.drag = 0.92
    p.camera(dist=1.6 - 0.9 * ease(t, 2, 12),
             pitch=0.9)
    p.orbit(0.004)
    if p.hit("tone"):
        p.shell(count=2, speed=12)


def gyro(p, t):
    # a line. then it opens
    p.shape("gyro", size=360)
    p.unfold = ease(t, 0.5, 5)
    p.form = 0.07
    p.drag = 0.78
    p.face(0.5 * sin(t * 0.5))
    p.camera(dist=1.2 - 0.6 * ease(t, 5, 11),
             pitch=0.5 * ease(t, 4, 10))


def chladni(p, t):
    # sound, drawn in sand
    p.paper = t > 6
    p.pace = 18
    p.mode = 1 + int(t / 2.4)
    p.shape("chladni", size=390)
    p.form = 0.09
    p.drag = 0.76
    p.dust = 1.3
    p.orbit(0.007)
    p.light(0, -140 + 40 * sin(t * 2.1), 0)
    p.camera(dist=1.25 - 0.3 * ease(t, 6, 12),
             pitch=0.55 + 0.75 * ease(t, 3, 11))
    if p.every(1.5):
        p.shell(count=1, speed=9)


def echo(p, t):
    # the ground is gone. it falls inward
    p.feedback(zoom=0.955, roll=0.022)
    p.trail = 0.90
    p.dust = 0.5
    if p.every(0.75):
        p.launch(5, speed=15)
    p.light(230 * sin(t * 1.1),
            260 * cos(t * 0.8), 0)
    p.width = 14.0
    p.orbit(0.01)


def weave(p, t):
    # every bar another chord, every hit a thread
    p.paper = 6 <= t < 9
    p.wipe = "clock"
    p.mode = int(t / 1.5)
    p.shape("harmon", size=400)
    p.form = 0.10
    p.drag = 0.70
    p.dust = 1.3
    p.orbit(0.012 + 0.03 * p.kick)
    p.camera(dist=1.15 - 0.35 * ease(t, 6, 12),
             roll=0.25 * sin(t * 0.5))
    if p.hit("kick"):
        p.launch(5, speed=22)
        p.scatter(7 * p.force)
    if p.hit("snap"):
        p.launch(1, speed=15)

def storm(p, t):
    # chaos, but it has a shape
    if t >= 6:
        p.mask = "half"
    p.angle = t * 0.7
    p.shape("attractor", size=330)
    p.form = 0.10
    p.drag = 0.70
    p.orbit(0.014 + 0.05 * p.kick)
    p.camera(dist=1.35 - 0.6 * ease(t, 4, 12),
             pitch=0.4 * sin(t * 0.6))
    if p.hit("kick"):
        p.scatter(13 * p.force)
        p.launch(5, speed=20)


def hopf(p, t):
    # quiet. every circle is linked with every other
    p.paper = 6 <= t < 11
    p.pace = 18
    p.shape("hopf", size=430)
    p.grow = ease(t, 0, 8)
    p.form = 0.06
    p.drag = 0.78
    p.dust = 1.2
    p.orbit(0.007)
    p.camera(dist=1.35 - 0.55 * ease(t, 3, 12),
             pitch=0.9 - 0.9 * ease(t, 2, 12),
             roll=0.25 * sin(t * 0.5))
    if p.every(1.5):
        p.launch(2, speed=8)


def fold(p, t):
    # four dimensions. it winds itself up
    n = int(t / 3) if t < 6 else int(t / 1.5)
    p.paper = n % 2 == 1 and t < 10.5
    p.wipe = "slide"
    p.spin4 = 0.4 * t + 0.09 * t * t
    p.shape("tesseract",
            size=420 - 400 * ease(t, 10, 11.9))
    p.form = 0.16
    p.drag = 0.62
    p.orbit(0.006 + 0.004 * t)
    p.camera(dist=1.3 - 0.4 * ease(t, 0, 11),
             roll=0.9 * ease(t, 5, 12))


def swarm(p, t):
    # it breaks open
    p.paper = 4.5 <= t < 7.5
    p.wipe = "blinds"
    p.open = 1.0
    if p.once(0.0):
        p.burst(speed=30)
        p.launch(60, speed=34)
    if p.hit("kick"):
        p.launch(9, speed=28)
    if p.hit("snap"):
        p.launch(2, speed=20)
    p.masses(3, radius=300, rate=1.1)
    p.pull = 1.5 + 0.9 * p.bass
    p.curl = 0.35 + 0.8 * p.kick
    p.emit = 1500
    p.light(260 * sin(t * 2.1), 300 * cos(t * 1.7),
            260 * cos(t * 2.1))
    p.orbit(0.022)
    p.camera(dist=1.0 - 0.3 * sin(t * 1.05))


def ink(p, t):
    # the same light, seen from behind
    p.paper = t < 5.7
    if p.once(0.0):
        p.clear()
    p.shape("galaxy", size=560)
    p.form = 0.09
    p.dust = 2.4
    p.drag = 0.72
    p.orbit(0.012)
    p.camera(dist=1.2 - 0.5 * ease(t, 0, 6),
             pitch=1.15 - 0.10 * t)
    if p.hit("kick"):
        p.scatter(7 * p.force)
        p.launch(1, speed=24)


def nine(p, t):
    # it remembers its last second
    p.mask = "checker"
    p.flow = p.every(1.5)
    p.open = 1.0
    p.echo = 3
    if p.once(0.0):
        p.clear()
    k = int(t / 0.75) % 4
    p.shape(("crystal", "cell", "silk", "cube")[k],
            size=420)
    p.unfold = 0.3 + 0.7 * p.kick
    p.form = 0.14
    p.drag = 0.66
    p.orbit(0.03)
    p.camera(dist=1.1, pitch=0.6)
    if p.hit("kick"):
        p.launch(3, speed=26)


def tunnel(p, t):
    # inside its own voice
    if t > 3:
        p.mask = "rings"
    p.flow = 0.05 + 0.22 * p.kick
    p.open = 1.0
    p.shape("tunnel", size=420)
    p.lock = ease(t, 0, 1.2)
    p.spec = 0.8
    p.travel = 15 + 34 * p.kick
    p.dust = 2.6
    p.face(0.22 * sin(t * 0.7))
    p.camera(dist=0.35, pitch=0.16 * sin(t * 0.9),
             roll=0.35 * t)
    p.light(150 * sin(t * 1.6), 150 * cos(t * 1.6), 900)
    if p.hit("kick"):
        p.launch(3, speed=24)
    p.width = 14.0


def mirror(p, t):
    # one thread is enough for a cathedral
    if t >= 6:
        p.mask = "fan"
    p.flow = 0.03
    p.open = 1.0
    p.mirror = 8 if t < 6 else 12
    p.shape("knot" if t < 6 else "crystal", size=460)
    p.unfold = 0.35 + 0.65 * p.kick
    p.form = 0.05
    p.drag = 0.80
    p.orbit(0.018)
    p.camera(dist=0.9 + 0.35 * sin(t * 1.05), roll=0.15 * t)
    if p.hit("kick"):
        p.launch(7, speed=26)
        p.scatter(8 * p.force)
    p.masses(2, radius=280, rate=1.0)
    p.pull = 1.6


def silk(p, t):
    # the warmth is back. one long breath
    if t >= 4.5:
        p.mask = "bars"
    p.flow = 0.025
    p.shape("silk", size=400)
    p.form = 0.11
    p.drag = 0.68
    p.dust = 1.5
    p.shed = 700
    p.wind = 5.0
    p.orbit(0.009)
    p.camera(dist=1.3 - 0.5 * sin(t * pi / 12),
             pitch=0.5 * cos(t * 0.52),
             roll=0.3 * sin(t * 0.52))
    p.light(400 * cos(t * 1.05), -190,
            400 * sin(t * 1.05))
    if p.hit("kick"):
        p.shell(count=1, speed=13)


def stutter(p, t):
    # time only moves when it is hit
    p.paper = int(t / 3) % 2 == 1
    p.wipe = "tiles"
    p.time = 0.05 + 1.9 * max(p.kick, 0.6 * p.snap)
    p.tear = 90 * p.snap
    p.shape("helix", size=620)
    p.form = 0.08
    p.drag = 0.76
    p.orbit(0.030 * p.time)
    p.camera(dist=0.85, roll=0.5 * sin(t * 0.5))
    if p.hit("kick"):
        p.scatter(16 * p.force)
        p.launch(7, speed=26)


def core(p, t):
    # closed. something in there is awake
    p.shape("crystal", size=430)
    p.unfold = 0.07 * p.tone + 0.16 * ease(t, 7, 11.8)
    p.form = 0.06 * ease(t, 0, 3)
    p.drag = 0.78
    p.shed = 250
    p.orbit(0.007)
    p.camera(dist=1.5 - 0.8 * ease(t, 2, 11.8),
             pitch=0.3 * sin(t * 0.5))
    if p.hit("tone"):
        p.shell(count=1, speed=7)
    p.expose = 1.0 - 0.75 * ease(t, 11.2, 11.9)


def bloom(p, t):
    # all of it. at once
    p.open = 1.0
    if p.once(0.0):
        p.burst(speed=38)
        p.launch(130, speed=40)
        p.shell(count=6, speed=30)
    # then hold your breath
    held = ease(t, 0.9, 1.4) - ease(t, 2.6, 3.0)
    p.time = 1.0 - 0.97 * held
    p.paper = 0.9 <= t < 2.8
    p.orbit(0.010 + 0.055 * held)
    p.camera(dist=1.1 - 0.45 * held, pitch=0.5 * held)
    p.hdrag = 0.985
    p.hcurl = 0.9
    if p.hit("kick") and t > 3:
        p.launch(12, speed=30)
        p.shell(count=2, speed=26)


def facets(p, t):
    # it comes apart, bar by bar, and holds
    b = (t / 1.5) % 1
    p.paper = t >= 4.5 and b < 0.6
    p.shape("crystal", size=430)
    p.unfold = ease(b, 0, 0.18) - ease(b, 0.6, 0.95)\
        + 0.25 * p.kick
    p.form = 0.30
    p.drag = 0.50
    p.dust = 1.6
    p.curl = 0.05
    p.shed = 350
    p.orbit(0.014)
    p.camera(dist=1.15 - 0.12 * p.kick,
             pitch=0.5 * sin(t * 0.7),
             roll=0.4 * sin(t * 0.5))
    if p.hit("kick"):
        p.shell(count=1, speed=22)
        p.launch(2, speed=24)


def columns(p, t):
    # sixteen voices, a hundred columns
    p.mask = "half"
    p.angle = pi / 2 + 0.5 * sin(t * 1.05)
    p.open = 1.0
    p.shape("columns", size=620)
    p.form = 0.24
    p.dust = 2.4
    p.drag = 0.56
    p.orbit(0.016)
    p.camera(dist=1.25 - 0.45 * ease(t, 0, 6),
             pitch=0.95 - 0.55 * ease(t, 0, 6), y=-60)
    p.light(420 * sin(t * 2), -300, 420 * cos(t * 2))
    if p.hit("kick"):
        p.launch(1, speed=26)


def paper(p, t):
    # drawn, not lit
    p.paper = True
    p.open = 1.0
    p.mirror = 6
    p.shape("attractor", size=430)
    p.form = 0.10
    p.drag = 0.70
    p.orbit(0.03)
    p.camera(dist=0.8 + 0.3 * cos(t * 1.05), roll=0.3 * t)
    if p.hit("kick"):
        p.launch(8, speed=28)
        p.scatter(12 * p.force)


def abyss(p, t):
    # falling outward now
    p.mask = "rings"
    p.flow = -0.06 - 0.2 * p.kick
    p.open = 1.0
    p.feedback(zoom=1.05 + 0.05 * p.kick, roll=-0.02)
    p.trail = 0.88
    p.dust = 0.5
    p.shape("tesseract", size=230)
    p.spin4 = 1.6 * t
    p.form = 0.16
    p.drag = 0.62
    p.orbit(0.02)
    if p.hit("kick"):
        p.launch(6, speed=22)


def many(p, t):
    # it can be anything now
    k = int(t / 0.75) % 8
    p.shape(("chladni", "knot", "harmon", "cube", "gyro",
             "helix", "hopf", "crystal")[k], size=430)
    p.unfold = 0.5 + 0.5 * p.kick
    p.paper = k % 4 >= 2
    p.wipe = ("tiles", "slide",
              "clock", "blinds")[k // 2]
    p.form = 0.30
    p.drag = 0.50
    p.dust = 1.6
    p.orbit(0.02)
    p.tear = 60 * p.snap
    p.camera(dist=1.1 - 0.15 * p.kick, pitch=0.5)
    p.mode = 4
    if p.hit("kick"):
        p.launch(2, speed=28)


def stabs(p, t):
    # each blow shakes loose a memory
    p.open = 1.0
    p.paper = 3 <= t < 6 or t >= 9
    p.wipe = "blinds"
    p.mask = "lens"
    k = int(t / 3) % 4
    p.shape(("cell", "silk", "crystal", "tesseract")[k],
            size=(400, 400, 430, 300)[k])
    p.spin4 = 0.9 * t
    p.unfold = 0.15 + 0.8 * (sin(t * 2.1) > 0)
    p.form = 0.10
    p.drag = 0.74
    p.dust = 1.3
    p.orbit(0.008 + 0.06 * p.kick)
    p.camera(dist=1.05 - 0.3 * p.kick, pitch=0.3,
             roll=0.12 * t)
    p.tear = 110 * p.kick
    if p.hit("kick"):
        p.scatter(30 * p.force)
        p.shell(count=3, speed=26)
        p.launch(6, speed=30)


def home(p, t):
    # it closes. a line, a point. it has heard
    p.paper = t < 1.2
    p.pace = 40
    p.shape("gyro", size=360)
    p.unfold = 1.0 - ease(t, 0.6, 2.6)
    p.form = 0.12
    p.drag = 0.68
    p.face(0.0)
    p.camera(dist=1.1)
    p.dust = 1.0 - ease(t, 2.4, 3.8)


TIMELINE = [(0, idle), (12, gyro), (24, chladni), (36, echo), (48, weave), (60, storm), (72, hopf), (84, fold),
            (96, swarm), (108, ink), (114, nine), (120, tunnel), (132, mirror), (144, silk), (156, stutter), (168, core),
            (180, bloom), (186, facets), (195, columns), (201, paper), (207, abyss), (213, many), (225, nine), (228, stabs), (240, home)]
