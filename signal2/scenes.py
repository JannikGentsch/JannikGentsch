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
    p.camera(dist=1.6 - 0.9 * ease(t, 2, 12), pitch=0.9)
    p.orbit(0.004)
    if p.hit("tone"):
        p.shell(count=2, speed=12)


def eye(p, t):
    # it opens
    p.lid = ease(t, 0.5, 3) - ease(t, 11.4, 12)
    p.pupil = 0.24 + 0.22 * p.pad
    p.shape("eye", size=430)
    p.form = 0.06
    p.drag = 0.80
    p.face(0.5 * sin(t * 0.5))
    p.camera(dist=1.15 - 0.55 * ease(t, 6, 12))


def jelly(p, t):
    # what it sees first: something warm
    p.shape("jelly", size=360)
    p.form = 0.07
    p.drag = 0.78
    p.orbit(0.008)
    p.light(0, -120 + 40 * sin(t * 2.1), 0)
    p.camera(dist=1.25, pitch=0.5 - 0.8 * ease(t, 2, 11))
    if p.every(1.5):
        p.shell(count=1, speed=9)


def echo(p, t):
    # the ground is gone. it falls inward
    p.feedback(zoom=0.955, roll=0.022)
    p.trail = 0.90
    p.dust = 0.5
    if p.every(0.75):
        p.launch(5, speed=15)
    p.light(230 * sin(t * 1.1), 260 * cos(t * 0.8), 0)
    p.width = 14.0
    p.orbit(0.01)


def weave(p, t):
    # every hit throws a thread
    if p.hit("kick"):
        p.launch(9, speed=22)
    if p.hit("snap"):
        p.launch(2, speed=15)
    p.light(240 * sin(t * 0.9), 140 * sin(t * 1.4),
            300 * cos(t * 0.7))
    p.emit = 900
    p.hcurl = 0.5
    p.curl = 0.25 + 0.5 * p.kick
    p.orbit(0.012)
    p.camera(dist=1.1, roll=0.25 * sin(t * 0.5))


def storm(p, t):
    # chaos, but it has a shape
    p.shape("attractor", size=330)
    p.form = 0.10
    p.drag = 0.70
    p.orbit(0.014 + 0.05 * p.kick)
    p.camera(dist=1.35 - 0.6 * ease(t, 4, 12),
             pitch=0.4 * sin(t * 0.6))
    if p.hit("kick"):
        p.scatter(13 * p.force)
        p.launch(5, speed=20)


def tree(p, t):
    # quiet. something grows
    p.grow = ease(t, 0, 10)
    p.shape("tree", size=560)
    p.form = 0.045
    p.drag = 0.82
    p.light(0, 380 - 520 * p.grow, 0)
    p.orbit(0.007)
    p.camera(dist=0.75 + 0.55 * ease(t, 0, 9), pitch=-0.15)
    if p.every(1.5):
        p.launch(2, speed=8)


def fold(p, t):
    # four dimensions. it winds itself up
    p.spin4 = 0.4 * t + 0.09 * t * t
    p.shape("tesseract", size=420 - 400 * ease(t, 10, 11.9))
    p.form = 0.16
    p.drag = 0.62
    p.orbit(0.006 + 0.004 * t)
    p.camera(dist=1.3 - 0.4 * ease(t, 0, 11),
             roll=0.9 * ease(t, 5, 12))


def swarm(p, t):
    # it breaks open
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
    p.paper = True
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
    p.open = 1.0
    p.echo = 3
    k = int(t / 0.75) % 4
    p.shape(("knot", "cell", "bird", "cube")[k], size=420)
    p.form = 0.14
    p.drag = 0.66
    p.orbit(0.03)
    if p.hit("kick"):
        p.launch(3, speed=26)


def tunnel(p, t):
    # inside its own voice
    p.open = 1.0
    p.shape("tunnel", size=420)
    p.lock = ease(t, 0, 1.2)
    p.spec = 0.8
    p.travel = 15 + 34 * p.kick
    p.dust = 2.6
    p.face(0.22 * sin(t * 0.7))
    p.camera(dist=0.35, pitch=0.16 * sin(t * 0.9), roll=0.35 * t)
    p.light(150 * sin(t * 1.6), 150 * cos(t * 1.6), 900)
    if p.hit("kick"):
        p.launch(3, speed=24)
    p.width = 14.0


def mirror(p, t):
    # one thread is enough for a cathedral
    p.open = 1.0
    p.mirror = 8 if t < 6 else 12
    p.shape("knot", size=460)
    p.form = 0.05
    p.drag = 0.80
    p.orbit(0.018)
    p.camera(dist=0.9 + 0.35 * sin(t * 1.05), roll=0.15 * t)
    if p.hit("kick"):
        p.launch(7, speed=26)
        p.scatter(8 * p.force)
    p.masses(2, radius=280, rate=1.0)
    p.pull = 1.6


def bird(p, t):
    # the warmth is back. it has wings
    p.shape("bird", size=440)
    p.form = 0.13
    p.drag = 0.64
    p.shed = 700
    p.wind = -9.0
    p.face(0.7 * sin(t * 0.52))
    p.camera(dist=1.2, pitch=0.62 + 0.25 * sin(t * 0.8),
             roll=0.3 * sin(t * 0.52))
    p.dust = 1.7
    p.light(130 * sin(t * 2.1), 0, 520)
    if p.every(0.75):
        p.launch(1, speed=12)


def stutter(p, t):
    # time only moves when it is hit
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


def figure(p, t):
    # someone has been listening
    p.pose("still", raise_=ease(t, 8, 11.5))
    p.shape("body", size=430)
    p.form = 0.06 * ease(t, 0, 3)
    p.drag = 0.78
    p.shed = 300
    p.face(0.7 * sin(t * 0.45))
    p.light(0, -165, 0)
    p.camera(dist=1.35 - 0.75 * ease(t, 3, 11.8),
             y=-150 * ease(t, 3, 11))
    p.expose = 1.0 - 0.8 * ease(t, 11.2, 11.9)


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
    p.orbit(0.010 + 0.055 * held)
    p.camera(dist=1.1 - 0.45 * held, pitch=0.5 * held)
    p.hdrag = 0.985
    p.hcurl = 0.9
    if p.hit("kick") and t > 3:
        p.launch(12, speed=30)
        p.shell(count=2, speed=26)


def dance(p, t):
    # the body has understood
    p.pose("dance")
    p.shape("body", size=420)
    p.form = 0.22
    p.drag = 0.56
    p.dust = 1.5
    p.light(0, -150, 0)
    p.shed = 2200
    p.orbit(0.012)
    p.camera(dist=1.05 - 0.12 * p.kick, pitch=0.2 * sin(t))
    if p.hit("kick"):
        p.shell(count=2, speed=20)
        p.launch(1, speed=24)


def city(p, t):
    # sixteen voices, a hundred towers
    p.open = 1.0
    p.shape("city", size=620)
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
    p.shape(("jelly", "knot", "bird", "cube", "eye",
             "helix", "cell", "body")[k], size=430)
    p.pose("dance")
    p.paper = 4 <= k
    p.form = 0.30
    p.drag = 0.50
    p.dust = 1.6
    p.orbit(0.02)
    p.tear = 60 * p.snap
    p.camera(dist=1.0 - 0.15 * p.kick)
    if p.hit("kick"):
        p.launch(2, speed=28)


def stabs(p, t):
    # each blow takes a piece
    p.open = 1.0
    p.shape("cell", size=400 - 14 * t)
    p.form = 0.06
    p.drag = 0.80
    p.spec = 0.8
    p.orbit(0.006 + 0.05 * p.kick)
    p.camera(dist=1.0 - 0.3 * p.kick, roll=0.12 * t)
    p.tear = 120 * p.kick
    if p.hit("kick"):
        p.scatter(36 * p.force)
        p.shell(count=5, speed=24)
        p.launch(8, speed=30)


def home(p, t):
    # it closes. it has heard
    p.lid = 1.0 - ease(t, 0.8, 2.4)
    p.pupil = 0.2
    p.shape("eye", size=400)
    p.form = 0.10
    p.drag = 0.70
    p.face(0.0)
    p.camera(dist=1.1)
    p.dust = 1.0 - ease(t, 2.0, 3.8)


TIMELINE = [(0, idle), (12, eye), (24, jelly), (36, echo), (48, weave), (60, storm), (72, tree), (84, fold),
            (96, swarm), (108, ink), (114, nine), (120, tunnel), (132, mirror), (144, bird), (156, stutter), (168, figure),
            (180, bloom), (186, dance), (195, city), (201, paper), (207, abyss), (213, many), (225, nine), (228, stabs), (240, home)]
