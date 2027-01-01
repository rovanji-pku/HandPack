"""Inner guides on retained rings and exposed wrist sockets.

For Ruiyan's 5 mm rings, the exposed face is Z=0 and the hand extends along -Z. The round end of the
opening faces +X on the H2 and +Y on the H6. The straight rails and the
tapered end pad bear on three distinct parts of the inner edge. Keeping the
other side open leaves the original cable path clear.
"""

from math import radians, cos, sin
from .kernel import (
    check,
    box,
    rot,
    rev,
    offset,
    clean,
    cut,
    zone,
    fuse,
    common,
    extrude,
)


def flat_rail(p):
    """A lead-in on the free edge, with full width at the datum."""
    a, b = p["inside"], p["outside"]
    h = p["reach"]
    w = p["width"] / 2
    assert b - a >= 1 and w >= 2.5
    # Bridge the small mouth chamfer on the printed seat.
    profile = [
        (a, 0.42),
        (a, -h + 0.20),
        (a + 0.20, -h),
        (b - 0.24, -h),
        (b, -h + 0.24),
        (b, 0.42),
    ]
    guide = extrude([(-w, y, z) for y, z in profile], (2 * w, 0, 0))
    plan = zone(0, (a + b) / 2, 2 * w, b - a, -h - 0.2, 0.7, 0.18)
    return check(clean(common(guide, plan)), "straight backing")


def end_pad(p):
    """Three sloping sections follow the narrowing round end of the port."""
    inset = p["crown_relief"]
    # The outer arc is centred 2.6 mm off the wrist axis. The shoulder faired
    # into the bottom of the original slot narrows with increasing depth.
    seat = rev(
        [
            (4.85, 0.42),
            (7.2 - inset, 0.42),
            (7.2 - inset, -0.35),
            (7.06 - inset, -0.84),
            (6.77 - inset, -1.55),
            (6.45 - inset, -1.85),
            (5.08, -1.85),
            (4.85, -1.62),
        ],
        49,
    )
    return check(offset(rot(seat, -24.5), x=2.6), "tapered backing")


def rails(p):
    rail = flat_rail(p)
    return [rot(s, p["angle"]) for s in (rail, rot(rail, 180), end_pad(p))]


def reinforce(s, p, z, back, reflect=None):
    """Leave the specified plug window through the full plate thickness."""
    for item in rails(p):
        pad = reflect(item) if reflect else item
        s = fuse(s, offset(pad, z=z))
    w, h = p["opening"]
    z0, z1 = sorted((z, back))
    s = cut(s, zone(0, 0, w, h, z0 - 0.6, z1 + 0.6, 0.38))
    return clean(s)


def outlines(p):
    """Plan at the original datum, in the right-handed assembly frame."""

    def octagon(x, y, w, h, c):
        a, b = w / 2, h / 2
        return [
            (x + u, y + v)
            for u, v in [
                (-a + c, -b),
                (a - c, -b),
                (a, -b + c),
                (a, b - c),
                (a - c, b),
                (-a + c, b),
                (-a, b - c),
                (-a, -b + c),
            ]
        ]

    def rotate(pts):
        a = radians(p["angle"])
        return [
            (round(x * cos(a) - y * sin(a), 5), round(x * sin(a) + y * cos(a), 5))
            for x, y in pts
        ]

    h = p["outside"] - p["inside"]
    y = p["inside"] + h / 2
    sides = [rotate(octagon(0, v, p["width"], h, 0.18)) for v in [y, -y]]
    theta = [radians(-24.5 + i * 49 / 24) for i in range(25)]
    arc = [
        (2.6 + r * cos(a), r * sin(a))
        for r, seq in [(4.85, theta), (7.2 - p["crown_relief"], reversed(theta))]
        for a in seq
    ]
    return dict(pads=sides + [rotate(arc)], window=octagon(0, 0, *p["opening"], 0.38))


def post_segments(post, bore):
    """Pilot arcs with a 0.30 mm tip lead. Profile starts at a small embedded heel."""
    r = bore / 2
    out = post["od"] / 2
    h = post["depth"]
    assert out - r > 1.6 and h > 1
    section = [
        (r, 0.30),
        (r, -h + 0.24),
        (r + 0.24, -h),
        (out - 0.30, -h),
        (out, -h + 0.30),
        (out, 0.30),
    ]
    return [rot(rev(section, span), start) for start, span in post["arcs"]]


def bare_socket(s, post, bore, z, mirror=None):
    """Add a supported nose. Two reliefs follow the split at ±Y on Wave B."""
    for part in post_segments(post, bore):
        s = fuse(s, offset(mirror(part) if mirror else part, z=z))
    if post["split"]:
        w = post["split"]
        for sign in (-1, 1):
            relief = box(-w / 2, 16, -8, w, 18, 8.05)
            q = rot(relief, 90 * (1 - sign))
            s = cut(s, offset(mirror(q) if mirror else q, z=z))
    return clean(s)


def palm_guides(profile):
    """Inner segments avoid screw bosses. Tapered guards clear the widening palm."""
    a, b = profile["radii"]
    h = profile["inner_depth"]
    span = profile["inner_span"]
    heel = profile["root"]
    inner = rev(
        [
            (a, heel),
            (a, -h + 0.18),
            (a + 0.18, -h),
            (b - 0.20, -h),
            (b, -h + 0.20),
            (b, heel),
        ],
        span,
    )
    for t in profile["inner_angles"]:
        yield rot(inner, t - span / 2)
    h = profile["outer_depth"]
    r = profile["outer_radius"]
    span = profile["outer_span"]
    for t, start, slope in profile["outer"]:
        end = start + slope * h
        assert r - end > 1.5
        guard = rev(
            [
                (start, 0.28),
                (start, 0),
                (end - 0.18 * slope, -h + 0.18),
                (end + 0.18, -h),
                (r - 0.32, -h),
                (r, -h + 0.32),
                (r, 0.28),
            ],
            span,
        )
        yield rot(guard, t - span / 2)


def guide_palm(s, cage, z, reflect=None):
    for item in palm_guides(cage):
        q = reflect(item) if reflect else item
        s = fuse(s, offset(q, z=z))
    return clean(s)


def palm_outlines(p):
    """Plan at 0.50 mm into the wrist. Guide axes remain in the assembly frame."""

    def arc(t, span, r1, r2):
        ticks = [radians(t + span * (i / 12 - 0.5)) for i in range(13)]
        return [
            (round(r * cos(a), 5), round(r * sin(a), 5))
            for r, angles in [(r1, ticks), (r2, reversed(ticks))]
            for a in angles
        ]

    return [arc(t, p["inner_span"], *p["radii"]) for t in p["inner_angles"]] + [
        arc(t, p["outer_span"], base + 0.5 * slope, p["outer_radius"])
        for t, base, slope in p["outer"]
    ]
