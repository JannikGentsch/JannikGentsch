"""Choreography. Each function runs every frame; `t` is seconds since the scene began.
kick, snap, tone, bass, pad come from the song. The film prints this very source while it
runs, and lights up the line that a sound has just set off."""
from math import sin, cos, pi


def ease(t, a=0.0, b=1.0):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def idle(p, t):
    # a point. it listens
    p.dust = 0.7 * ease(t, 0, 5)
    p.curl = 0.06 + 0.20 * p.tone
    p.light(560 + 50 * sin(t * 0.7),
            570 + 40 * cos(t * 0.9))
    if p.hit("tone"):
        p.ring(count=3, speed=11)


def veil(p, t):
    # warmth. it starts to move
    a = t * 0.62
    p.light(560 + 350 * sin(a),
            570 + 240 * sin(a * 2 + 0.6))
    p.emit = 900 + 2600 * p.pad
    p.wake = 0.5
    p.curl = 0.14 + 0.16 * p.pad
    p.drag = 0.96
    if p.every(3.0):
        p.ring(count=2, speed=8)


def thread(p, t):
    # the ground is gone. two lines
    if p.every(0.75):
        p.launch(2, speed=11, spread=0.7)
    p.light(560 + 160 * sin(t * 0.8),
            570 + 90 * sin(t * 1.3))
    p.width = 11.0
    p.twist = 0.16
    p.hcurl = 0.30
    p.curl = 0.18
    p.emit = 500


def weave(p, t):
    # every hit throws a thread
    if p.hit("kick"):
        p.launch(8, speed=20, spread=0.5)
    if p.hit("snap"):
        p.launch(2, speed=14, spread=3.1)
    p.light(560 + 230 * sin(t * 0.9),
            570 + 130 * sin(t * 1.4))
    p.width = 9.0
    p.hcurl = 0.45
    p.curl = 0.25 + 0.4 * p.kick
    p.emit = 700


def cell(p, t):
    # the dust closes around it
    grow = 210 * ease(t, 12, 24) ** 2
    p.shape("cell", size=240 + grow)
    p.form = 0.030 * ease(t, 0, 3)
    p.drag = 0.86
    p.spec = 0.45
    p.turn(0.25 * t, 0.33 * t)
    p.masses(2, radius=330, rate=0.6)
    p.pull = 1.5
    if p.every(0.75):
        p.launch(2, speed=15, spread=3.1)
    p.light(560, 570)


def swarm(p, t):
    # it breaks open
    if p.once(0.0):
        p.burst(speed=26)
        p.ring(count=9, speed=24)
    if p.hit("kick"):
        p.launch(7, speed=25, spread=3.1)
    if p.hit("snap"):
        p.launch(1, speed=18, spread=3.1)
    p.masses(3, radius=290, rate=1.1)
    p.pull = 1.5 + 0.9 * p.bass
    p.spin = 1.5
    p.width = 12.0
    p.hcurl = 0.6
    p.curl = 0.35 + 0.8 * p.kick
    p.light(560 + 200 * sin(t * 2.1),
            570 + 200 * cos(t * 1.7))
    p.emit = 1800


def helix(p, t):
    # what the threads were part of
    p.shape("helix", size=520)
    p.form = 0.055 * ease(t, 0, 2)
    p.drag = 0.80
    p.spec = 0.30 + 0.35 * p.bass
    p.turn(0.15 * sin(t * 0.4), 1.1 * t)
    if p.hit("kick"):
        p.scatter(9 * p.force)
        p.launch(4, speed=24, spread=3.1)
    p.masses(2, radius=380, rate=0.8)
    p.pull = 1.6
    p.spin = 1.6
    p.light(560, 570 + 420 * sin(t * 0.8))


def orbit(p, t):
    # the warmth is back, with a pulse
    p.shape("disc", size=430)
    p.form = 0.040 * ease(t, 0, 2)
    p.drag = 0.84
    p.spec = 0.5
    p.turn(1.05 + 0.2 * sin(t * 0.5), 0.0)
    if p.hit("kick"):
        p.launch(4, speed=21, spread=3.1)
        p.ring(count=1, speed=20)
    p.masses(4, radius=300, rate=0.7)
    p.pull = 1.7
    p.spin = 1.7
    p.width = 10.0
    p.light(560, 570)


def figure(p, t):
    # someone has been listening
    p.shape("figure", size=400)
    p.form = 0.050 * ease(t, 0, 4)
    p.drag = 0.80
    p.curl = 0.10 + 0.25 * p.tone
    p.shed = 500
    p.turn(0.0, 0.35 * sin(t * 0.6))
    p.light(560, 570 - 215 * ease(t, 0, 3))
    p.expose = 1.0 - 0.8 * ease(t, 11.2, 11.9)


def bloom(p, t):
    # all of it. at once
    if p.once(0.0):
        p.burst(speed=32)
        p.launch(90, speed=36, spread=3.14)
        p.ring(count=9, speed=27)
    if p.hit("kick"):
        p.launch(10, speed=30, spread=3.1)
        p.ring(count=2, speed=26)
    if p.hit("snap"):
        p.launch(2, speed=24, spread=3.1)
    p.hdrag = 0.978
    p.gravity = 0.25 * (1 - ease(t, 3, 6))
    p.hcurl = 1.1
    p.curl = 0.45 + 0.9 * p.kick
    p.emit = 2400
    p.light(560 + 60 * sin(t * 5),
            570 + 60 * cos(t * 4))


def many(p, t):
    # it can be anything now
    k = int(t / 3) % 4
    name = ("knot", "cube", "cell", "helix")[k]
    p.shape(name, size=(330, 250, 330, 480)[k])
    p.form = 0.10
    p.drag = 0.72
    p.spec = 0.35 + 0.4 * p.bass
    p.turn(0.9 * t, 1.3 * t)
    if p.hit("kick"):
        p.scatter(12 * p.force)
        p.launch(5, speed=27, spread=3.1)
    p.masses(3, radius=360, rate=1.6)
    p.pull = 1.9
    p.spin = 1.9
    p.width = 12.0
    p.light(560, 570)


def stabs(p, t):
    # each blow takes a piece
    p.shape("cell", size=330 - 12 * t)
    p.form = 0.060
    p.drag = 0.80
    p.spec = 0.8
    p.turn(0.5 * t, 0.7 * t)
    if p.hit("kick"):
        p.scatter(34 * p.force)
        p.ring(count=5, speed=22)
        p.launch(6, speed=26, spread=3.1)
    p.light(560, 570)


def home(p, t):
    # a point. it has heard
    p.form = 0.0
    p.drag = 0.93
    p.curl = 0.10
    p.dust = 1.0 - ease(t, 0, 3.4)
    p.light(560, 570)


TIMELINE = [(0, idle), (12, veil), (36, thread), (48, weave), (72, cell),
            (96, swarm), (120, helix), (144, orbit), (168, figure),
            (180, bloom), (204, many), (228, stabs), (240, home)]
