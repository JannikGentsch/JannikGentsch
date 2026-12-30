"""Choreography of a fight. Each function runs every frame; `t` is seconds since
the scene began. The renderer prints this very source, with live values, on screen."""
from math import sin, cos, pi


def ease(t, a=0.0, b=1.0):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def void(p, t):
    # two lights. too close to each other
    p.ember(270, 830)
    p.tide(810, 330)
    p.dust = 0.6 * ease(t, 0, 1.5)
    p.curl = 0.16
    p.zoom = 1.0


def wake(p, t):
    # the first one grows blades
    p.form_a = 0.05 * ease(t, 0, 1.2)
    p.ember(330, 790, size=330)
    p.tide(810, 330)
    if p.once(1.0):
        p.roar("ember")
    p.curl = 0.25
    p.zoom = 1.08


def rival(p, t):
    # the second one uncoils
    p.form_a = 0.06
    p.form_b = 0.05 * ease(t, 0, 1.2)
    p.ember(310, 820, size=310)
    p.tide(740, 380, size=390)
    if p.once(1.1):
        p.roar("tide")
    p.curl = 0.25
    p.zoom = 1.04


def circle(p, t):
    # neither blinks
    a = 2.35 + 1.1 * t
    p.form_a = p.form_b = 0.07
    p.ember(540 + 285 * cos(a),
            590 + 285 * sin(a), size=290)
    p.tide(540 - 270 * cos(a),
           590 - 270 * sin(a), size=350)
    p.shed = 500
    p.zoom = 1.0


def clash(p, t):
    # three blows
    s = abs(sin(t * pi / 0.85)) ** 3
    p.form_a = p.form_b = 0.10
    p.ember(250 + 160 * s, 780 - 120 * s,
            size=300, reach=s)
    p.tide(830 - 100 * s, 400 + 70 * s,
           size=360, reach=s)
    for k in (0.43, 1.28, 2.13):
        if p.once(k):
            p.strike(power=0.7 + 0.3 * k)
    p.grip = 0.6
    p.shed = 700
    p.dust = 1.5
    p.zoom = 1.0 + 0.16 * s


def grapple(p, t):
    # locked. faster. no way out
    a = 2.4 + 1.2 * t + 0.4 * t * t
    r = 215 - 60 * ease(t, 0, 2.2)
    p.form_a = p.form_b = 0.13
    p.ember(540 + r * cos(a), 590 + r * sin(a),
            size=340, reach=0.6)
    p.tide(540 - r * cos(a), 590 - r * sin(a),
           size=430, reach=0.5)
    if p.every(0.40):
        p.strike(power=0.45)
    if p.every(0.16):
        p.launch(2, speed=24)
    p.pull = 2.0
    p.shed = 800
    p.dust = 1.7
    p.zoom = 1.0 + 0.18 * ease(t, 0, 2.6)


def breath(p, t):
    # time holds
    p.slow = 0.07
    p.dust = 1.7
    p.form_a = p.form_b = 0.13
    p.expose = 0.55 - 0.25 * ease(t, 0, 0.7)
    p.zoom = 1.32


def rupture(p, t):
    # both of them break
    if p.once(0.0):
        p.shatter(speed=36)
        p.strike(power=3.0)
        p.launch(90, speed=38)
    p.ember(540, 590)
    p.tide(540, 590)
    p.gravity = 0.22
    p.hdrag = 0.972
    p.drag = 0.955
    p.curl = 0.55
    p.zoom = 0.96


def one(p, t):
    # what is left of two is one
    p.form_a = 0.06 * ease(t, 0, 1.6)
    p.form_b = 0.06 * ease(t, 0.5, 2.1)
    p.facing = -pi / 2
    p.ember(540, 600, size=390)
    p.tide(540, 600, size=640)
    p.curl = 0.4 * (1 - ease(t, 0, 1.8))
    if p.once(2.3):
        p.roar("both")
    p.shed = 500
    p.zoom = 0.92 + 0.12 * ease(t, 1.5, 4.0)


TIMELINE = [(0.0, void), (1.7, wake), (3.4, rival), (5.2, circle),
            (7.6, clash), (10.2, grapple), (12.8, breath),
            (13.5, rupture), (15.4, one)]
DURATION = 20.6
BLACK = 19.4
