"""Choreography. Each function runs every frame; `t` is seconds since the
scene began. The renderer prints this very source, with live values, on screen."""
from math import sin, cos, pi


def ease(t, a=0.0, b=1.0):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def idle(p, t):
    # a point of light, waiting
    p.curl = 0.10
    p.drag = 0.94
    p.dust = 0.5 * ease(t)
    p.light(560 + 14 * sin(t * 5),
            590 + 10 * cos(t * 4))


def touch(p, t):
    # it moves. the dust notices
    a = 2.2 * ease(t, 0.0, 1.4) * pi
    p.light(560 + 330 * sin(a),
            590 - 190 * sin(a * 1.5))
    p.emit = 2600
    p.wake = 0.55
    p.curl = 0.22
    p.drag = 0.955
    p.dust = 0.8


def weave(p, t):
    # threads leave the light in pairs
    if p.every(0.055) and t < 1.1:
        p.launch(2, speed=17, spread=0.5)
    if p.once(0.75):
        p.ring(count=5, speed=13)
    p.light(560 - 150 * sin(t * 2.4),
            590 + 60 * sin(t * 3.1))
    p.twist = 0.20
    p.width = 8.0
    p.hcurl = 0.55
    p.curl = 0.30
    p.emit = 900


def orbit(p, t):
    # three hidden masses bend them
    if p.every(0.10):
        p.launch(2, speed=20, spread=3.1)
    p.masses(3, radius=250, rate=0.9)
    p.pull = 1.5 * ease(t, 0, 0.8)
    p.spin = 1.25
    p.twist = 0.15
    p.width = 11.0
    p.hcurl = 0.35
    p.curl = 0.42
    p.light(560 + 210 * cos(t * 2.0),
            590 + 210 * sin(t * 2.0))
    p.emit = 1300


def swarm(p, t):
    # too many threads to count
    if p.every(0.07):
        p.launch(4, speed=25, spread=3.1)
    if p.once(0.05) or p.once(0.95):
        p.ring(count=7, speed=19)
    p.masses(4, radius=330, rate=1.7)
    p.pull = 1.7 + 0.9 * sin(t * 6)
    p.spin = 1.7
    p.twist = 0.24
    p.width = 13.0
    p.hcurl = 0.95
    p.curl = 0.75
    p.light(560 + 90 * sin(t * 9),
            590 + 90 * cos(t * 7))
    p.emit = 2200


def hush(p, t):
    # cut every thread. listen
    if p.once(0.0):
        p.cut()
    p.curl = 0.05
    p.drag = 0.90
    p.dust = 0.35
    p.light(560, 560)


def bloom(p, t):
    # everything at once
    if p.once(0.0):
        p.burst(speed=30)
        p.launch(84, speed=34, spread=3.14)
        p.ring(count=9, speed=24)
    p.hdrag = 0.972
    p.gravity = 0.30
    p.twist = 0.0
    p.width = 1.5
    p.curl = 0.60
    p.drag = 0.95
    p.dust = 1.0
    p.light(560, 560)


def gather(p, t):
    # the dust remembers a shape
    p.form = 0.022 * ease(t, 0, 1.5)
    p.drag = 0.88
    p.curl = 0.55 * (1 - ease(t, 0, 1.6))
    p.flap = 0.25
    p.width = 1.5
    p.moth_y = 700
    p.dust = 1.0
    p.light(560, 560 - 330 * ease(t, 0, 1.4))


def moth(p, t):
    # and goes back to the light
    p.form = 0.085
    p.drag = 0.74
    p.curl = 0.10
    p.flap = 0.5 - 0.5 * cos(t * 7.5)
    p.moth_y = 700 - 330 * ease(t, 1.1, 2.9)
    p.shed = 260
    p.dust = 1.0
    p.light(560, 230)


TIMELINE = [(0.0, idle), (1.1, touch), (2.5, weave), (4.2, orbit),
            (6.1, swarm), (8.0, hush), (8.7, bloom), (10.4, gather),
            (12.0, moth)]
DURATION = 15.4
BLACK = 14.95
