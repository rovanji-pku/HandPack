"""C04 contact and hand exchange rig. Coordinates in mm for construction.
MuJoCo 3.3.7 integration in SI. No weld, equality switch, teleport or commanded hold on payload.
Use python -m handpack.simulate --demo and python -m handpack.qualify.
"""

from .geometry import *
import sys, os, math, time, json, csv
import numpy as np
from xml.etree.ElementTree import Element, SubElement, tostring, indent
import mujoco as mj
import argparse
from .drive import YOKE, GATE, ECC, Drive, CR, ZERO, cam
from dataclasses import dataclass

OUT = RES / "physics"
OUT.mkdir(exist_ok=True)
DT = 0.00025
W = 1
SEAT = 2
PLUG = 4
SOCKET = 8
TABS_BIT = 16
COLLAR = 32
RAIL = 64
WINGS = 128
FORK = 256
DOG = 512
LATCH = 1024
STOP = 2048
HEAD = 4096
HOUSE = 8192
HOOK = 16384
PEG = 32768
CAM = 65536
SLOT = 131072
PROBE = 262144
KEYHEAD = 524288
KEYWALL = 1048576
CODEPIN = 2097152
CODESEAT = 4194304


def vec(v):
    return " ".join("%.10g" % x for x in v)


def mm(v):
    return vec([x * 0.001 for x in v])


def add(p, kind, **kw):
    return SubElement(p, kind, {k: str(v) for k, v in kw.items() if v != None})


colors = dict(
    w="0.29 0.42 0.54 1",
    t="0.07 0.48 0.44 1",
    b="0.2 0.27 0.34 1",
    s="0.70 0.76 0.83 1",
    r="0.91 0.47 0.12 1",
    j="0.6 0.8 0.93 1",
    q="0.86 0.23 0.13 1",
)


def body(p, n, x=0, y=0, z=0):
    return add(p, "body", name=n, pos=mm((x, y, z)))


def inert(b, m, com, d):
    add(b, "inertial", mass=m, pos=mm(com), diaginertia=vec(d))


def joint(b, n, t, a, d=0, k=0, r=None, fr=0):
    return add(
        b,
        "joint",
        name=n,
        type=t,
        axis=vec(a),
        damping=d,
        stiffness=k,
        frictionloss=fr,
        range=vec(r) if r else None,
    )


def geom(b, kind, p, s, bit, mask, col="b", mu=0.16, a=0, n=None, mesh=None):
    return add(
        b,
        "geom",
        type=kind,
        pos=mm(p),
        size=mm(s) if s else None,
        contype=bit,
        conaffinity=mask,
        friction=f"{mu} .0001 .00001",
        rgba=colors[col],
        euler=vec([0, 0, radians(a)]) if a else None,
        name=n,
        mesh=mesh,
    )


def box(b, p, size, bit=0, mask=0, c="b", mu=0.16, a=0, n=None):
    return geom(b, "box", p, [v / 2 for v in size], bit, mask, c, mu, a, n)


def ball(b, p, r, bit, mask, c="s", mu=0.15, n=None):
    return geom(b, "sphere", p, (r,), bit, mask, c, mu, 0, n)


def cyl(b, p, r, h, bit=0, mask=0, c="b", mu=0.16, n=None):
    return geom(b, "cylinder", p, (r, h / 2), bit, mask, c, mu, 0, n)


def rail(b, x, y, z, dx, dy, dz):
    box(b, [x, y, z], [dx, dy, dz], RAIL, WINGS, "b", 0.24)


def build(
    ids=("A",),
    load=None,
    extra_offset=(0, 0),
    step=DT,
    friction=1,
    axial=False,
    clearance=KEY_CLEAR,
    compliant=True,
    prebias=0.0,
):
    root = Element("mujoco", model="HANDPACK_C04_Contact")
    add(
        root,
        "compiler",
        angle="radian",
        inertiafromgeom="false",
        autolimits="true",
        balanceinertia="true",
    )
    add(
        root,
        "option",
        timestep=step,
        gravity="0 0 -9.81",
        integrator="implicitfast",
        solver="Newton",
        iterations=45,
        tolerance="1e-9",
        cone="elliptic",
        impratio="4",
    )
    add(root, "size", memory="32M")
    de = add(root, "default")
    add(de, "geom", solref=".00065 1", solimp=".92 .985 .00012", condim=3, margin="0.0")
    add(de, "joint", solreflimit=".00065 1", solimplimit=".96 .995 .0002")
    assets = add(root, "asset")
    world = add(root, "worldbody")
    gears = add(root, "equality")

    def shaft(name, pos, axis, m):
        b = body(frame, "screw_" + name, *pos)
        q = joint(b, "spin_" + name, "hinge", axis, 1.0e-6, fr=0.00004)
        if name.startswith("gate"):
            q.set("solreffriction", ".00057 1")
            q.set("solimpfriction", ".9998 .9999 .0001 .5 2")
        inert(b, 0.02, (0, 0, 0), [m.J] * 3)
        # Bilateral screw-pair only; neither side is attached to a tool or hand.
        add(
            gears,
            "joint",
            joint1="spin_" + name,
            joint2=name,
            polycoef=vec([0, m.ratio, 0, 0, 0]),
            solref=".00056 1",
            solimp=".998 .9995 .001",
        )

    add(world, "light", pos=".25 -.4 .6", dir="-.4 .6 -1")

    def meshdef(n, pts):
        add(assets, "mesh", name=n, vertex=mm([z for p in pts for z in p]))

    def prism(n, coords, tlo, thi):
        meshdef(n, [(x, y, z) for x, y in coords for z in [tlo, thi]])

    def shell(n, pts, ang):
        meshdef(
            n,
            [
                (r, r * tan, z)
                for r, z in pts
                for tan in (-math.tan(rad(ang)), math.tan(rad(ang)))
            ],
        )

    def mech(b, n, p, a, bit, mask, c, mu):
        geom(b, "mesh", p, None, bit, mask, c, mu, a, None, n)

    # Sloped walls and guide shafts are convex collision components, not hulls over a hole.
    # Circumscribed 12-sided funnel, inradius 5.0 -> 2.57 over 2.43. Pin sphere envelope samples.
    shell("funnel", [(2.57, -7.2), (2.57, -2.43), (5, 0), (5.45, 0), (5.45, -7.2)], 15)
    # Blocking land around the detent bore. Outside its angular window the spring bolt
    # must ride against a steel wall, including during an aborted change.
    shell(
        "blocker", [(33.75, -2.75), (35.95, -2.75), (35.95, 2.75), (33.75, 2.75)], 3.2
    )
    # short compliant seating pads on both coupling faces
    arm = body(world, "wrist", 0, 0, 0)
    inert(arm, 1.0, (0, 0, 0), (0.0014, 0.0014, 0.0014))
    axes = {"x": [1, 0, 0], "y": [0, 1, 0], "z": [0, 0, 1]}
    for k, v in axes.items():
        joint(arm, k, "slide", v, 0)
    for k, v in axes.items():
        joint(arm, "r" + k, "hinge", v, 0)
    cyl(arm, [0, 0, 8], 35.4, 2, 0, 0, "w")
    cyl(arm, [0, 0, 19], 23, 20, 0, 0, "b")
    cyl(arm, [0, 0, 3.46], 22.5, 6.92, 0, 0, "w")
    if clearance >= 0:
        # True convex radial dog and flared mating side walls. The axial seat is separate.
        meshdef(
            "drivekey",
            [
                (x, y, z)
                for w, z in [
                    (KEY_HALF, 0.0),
                    (KEY_HALF, K_TIP_LEAD - K_HEIGHT),
                    (0.93, -K_HEIGHT),
                ]
                for y in (-w, w)
                for x in (
                    (KEY_R0 + K_END_TIP, KEY_R1 - K_END_TIP)
                    if z == -K_HEIGHT
                    else (KEY_R0, KEY_R1)
                )
            ],
        )
        for k in KEYS:
            mech(arm, "drivekey", (0, 0, 0), k, KEYHEAD, KEYWALL, "r", 0.14 * friction)
        for sign in (-1, 1):
            h = KEY_HALF + clearance
            meshdef(
                "wall" + str(sign),
                [
                    (x, y * sign, z)
                    for y, z in [
                        (h, -K_HEIGHT - K_BOTTOM),
                        (h, -K_CHAMFER),
                        (h + K_CHAMFER, 0),
                        (2.58, 0),
                        (2.58, -K_HEIGHT - K_BOTTOM),
                    ]
                    for x in [10.75, 20.25]
                ],
            )
            centre = (KEY_R0 + KEY_R1) / 2
            e = (KEY_R1 - KEY_R0) / 2 + K_END_RELIEF
            r = K_END_RAMP
            meshdef(
                "end" + str(sign),
                [
                    (centre + sign * dx, y, z)
                    for dx, z in [
                        (e, -K_HEIGHT - K_BOTTOM),
                        (e, -r),
                        (e + r, 0),
                        (e + r + 0.70, 0),
                        (e + r + 0.70, -K_HEIGHT - K_BOTTOM),
                    ]
                    for y in (-2.57, 2.57)
                ],
            )
    # Clearances around the additional revision pin. Nominal cylinder, small lead at the tip.
    shell("pinbore", [(1.44, 0), (1.44, 1.80), (2.03, 1.80), (2.03, 0)], 15)
    for a in range(0, 360, 30):
        mech(arm, "pinbore", (*xy(14.05, 27), 0), a, CODESEAT, CODEPIN, "w", 0.15)
    # Combined normal compliance of the 14 probes, with first contact before full seating.
    pad = body(arm, "probe_carriage")
    joint(pad, "compress", "slide", [0, 0, 1], 4, 16000, (-0.00004, 0.00105))
    inert(pad, 0.005, (0, 0, 0), (1.1e-7, 1.1e-7, 1.1e-7))
    ball(pad, (0, 0, 0.3), 1.0, PROBE, SEAT, "r", 0.08)
    for a in [45, 135, 225, 315]:
        x, y = xy(20.8, a)
        ball(arm, (x, y, 1.4), 1.4, W, SEAT, "w", 0.20)
    for s in (-1, 1):
        # cylindrical portion and tapered lead, nominal pin diameter 5
        for z, r in [
            (-1.4, 2.5),
            (-2.6, 2.5),
            (-3.25, 2.08),
            (-4.22, 1.60),
            (-5.0, 1.24),
            (-5.72, 0.68),
        ]:
            ball(arm, (s * PINS, 0, z), r, PLUG, SOCKET, "s", 0.105 * friction)
    # Bearing lands in a three-lug bayonet. Paired contact samples at either end on each pad.
    for a in TABS:
        box(arm, (*xy(25.55, a), 2.06), (7.85, 7.30, 3.15), 0, 0, "w", a=a)
        for delta in [-6.55, 6.55]:
            x, y = xy(27.6, a + delta)
            for z in (1.32, 2.82):
                ball(arm, (x, y, z), 0.83, TABS_BIT, COLLAR, "w", 0.115 * friction)
    # Internal cam shoulder approximation using convex wedge sectors. Arc extends from 16 to 104 deg.
    shell("land", [(24.15, 3.65), (30.9, 3.65), (30.9, 6.68), (24.15, 6.68)], 10)
    # inclined entrance at 16 to 20 degrees. Mirrored at exit of preceding window
    pts = []
    for a, z in [(16, 4.05), (20, 3.65)]:
        for r in (24.15, 30.9):
            for h in [z, 6.68]:
                pts.append((*xy(r, a), h))
    meshdef("slopeR", pts)
    meshdef("slopeL", [(x, -y, z) for x, y, z in pts])
    # stationary rack
    for id in ids:
        ix = TOOLS.index(id)
        x = BAYS[ids.index(id)] if len(ids) > 1 else 0
        frame = world
        if compliant:
            # These are relative translations of TWO separate physical stages, no direct position control.
            carriage = body(world, "z_carriage" + id)
            inert(carriage, Z_MASS, (x, 153, -8), (0.0018, 0.0020, 0.0018))
            zslide = joint(
                carriage,
                "rack_z" + id,
                "slide",
                [0, 0, 1],
                DZ_STAGE,
                KZ_STAGE,
                (-Z_TRAVEL_DN * 0.001, Z_TRAVEL_UP * 0.001),
            )
            zslide.set(
                "springref",
                str(
                    (
                        (load or MASS[ix])
                        + Z_MASS
                        + X_MASS
                        + INTERNAL_MOVING_KG
                        + prebias
                    )
                    * 9.81
                    / KZ_STAGE
                ),
            )
            frame = body(carriage, "floating_frame" + id)
            inert(frame, X_MASS, (x, 66, -5), (0.007, 0.006, 0.008))
            joint(
                frame,
                "rack_x" + id,
                "slide",
                [1, 0, 0],
                DX_STAGE,
                KX_STAGE,
                (-X_TRAVEL * 0.001, X_TRAVEL * 0.001),
            )
        for s in (-1, 1):
            rail(frame, x + s * 49.7, -6, -12.05, 13.4, 68, 6)
            rail(frame, x + s * 59.25, -6, -5.5, 5.9, 68, 17.6)
            rail(frame, x + s * 50, 16, 1.65, 14, 16, 5)
            rail(frame, x + s * 50, 30.25, -5.0, 16, 6, 8)
        # fixed body of rack behind the workpiece
        box(frame, [x, 82, -38], [144, 10, 119], HOUSE, HEAD, "b")
        # Paired gates close ahead of the shoe. They restrain slide-out and yaw.
        for s in (-1, 1):
            key = id + ("_L" if s < 0 else "_R")
            gate = body(frame, "gate" + key, x + 50 * s, -30.3, -5)
            joint(gate, "gate" + key, "slide", [0, 0, 1], 12, 0, (-0.0001, 0.01735))
            inert(gate, 0.04, (0, 0, 0), (4e-6, 4e-6, 4e-6))
            rail(gate, 0, 0, 0, 12, 6, 7.5)
            rail(gate, 0, 12.3, 6.90, 12, 18, 5.5)
            shaft("gate" + key, [x + 50 * s, -30.30, 35], [0, 0, 1], GATE)
        # tangential rack actuator pushes the drive stud. Slot opens toward front (-Y).
        slide = body(frame, "drive" + id, x, 0, 0)
        joint(slide, "drive" + id, "slide", [1, 0, 0], 60, 0, (-0.0113, 0.0113))
        inert(slide, 0.15, (0, 46, 1), (0.0001, 0.0001, 0.0001))
        for s in [-1, 1]:
            box(slide, [s * 5.42, 41, 1.15], [4.0, 8.8, 5.3], FORK, DOG, "r", 0.065)
        box(slide, [0, 48.5, 1.15], [15, 7, 5.3], FORK, DOG, "r")
        shaft("drive" + id, [x, 100, 1.15], [1, 0, 0], YOKE)
        pull = body(frame, "pull" + id, x, 0, 0)
        joint(pull, "pull" + id, "slide", [1, 0, 0], 18, 0, (-0.00045, 0.0044))
        inert(pull, 0.051, (49, 0, 5), (1e-5, 1e-5, 1e-5))
        # Single dog can only pull the plunger out, its spring returns it.
        box(pull, (42.95, 0, 4.5), (3.0, 9, 2.6), HOOK, PEG, "q", 0.075)
        # Crank pin abuts one of the two cheeks of the opening; no direct force on puller.
        for ss in [-1, 1]:
            box(
                pull,
                (61.275 + ss * 1.46, -1.6, 4.8),
                (1.10, 4, 2.6),
                SLOT,
                CAM,
                "q",
                0.08,
            )
        cr = body(frame, "eccentric" + id, x + 63.10, 0, 4.8)
        joint(cr, "ecc" + id, "hinge", [0, 0, 1], 0.00013, 0, (-1.38, 1.38))
        inert(cr, 0.012, (0, 0, 0.6), (ECC.J, ECC.J, ECC.J))
        ball(cr, (0, -2.25, 0), 0.87, CAM, SLOT, "s", 0.08)
        tool = body(world, "tool" + id, x, 0, 0)
        add(tool, "freejoint", name="tool" + id)
        m = (load if load else MASS[ix]) - RING_MASS - 0.01
        d = 0.2 * load / m if load else [0.072, 0.084, 0.106][ix]
        ixz = m * ((0.07 if load else 0.032) ** 2 + 0.45 * d * d)
        inert(
            tool,
            m,
            (extra_offset[0], extra_offset[1], -1000 * d),
            (ixz, ixz, m * 0.0024),
        )
        cyl(tool, (0, 0, -4.5), 22.5, 9, SEAT, W | PROBE, "t", 0.20)
        if clearance >= 0:
            for k in KEYS:
                for sign in (-1, 1):
                    mech(
                        tool,
                        "wall" + str(sign),
                        (0, 0, 0),
                        k,
                        KEYWALL,
                        KEYHEAD,
                        "t",
                        0.14 * friction,
                    )
                    mech(
                        tool,
                        "end" + str(sign),
                        (0, 0, 0),
                        k,
                        KEYWALL,
                        KEYHEAD,
                        "t",
                        0.14 * friction,
                    )
        cyl(tool, (*xy(14.05, 27), 0.45), 0.88, 0.9, CODEPIN, CODESEAT, "t", 0.15)
        cyl(tool, (*xy(14.05, 27), 1.125), 0.48, 0.45, CODEPIN, CODESEAT, "t", 0.15)
        for s in [-1, 1]:
            for a in range(0, 360, 30):
                mech(
                    tool,
                    "funnel",
                    (
                        s * PINS
                        + (0.23 * (1 if cos(rad(a)) > 0 else -1) if s < 0 else 0),
                        0,
                        0,
                    ),
                    a,
                    SOCKET,
                    PLUG,
                    "t",
                    0.105 * friction,
                )
            box(tool, [s * 47, 0, -5.1], [18, 54, 7.8], 0, 0, "t", 0.24)
            for y in (-23.1, 23.1):
                for rx in (47.0, 52.1):
                    ball(tool, (s * rx, y, -5.1), 3.9, WINGS, RAIL, "t", 0.24)
        box(tool, [0, 0, -7.5], [88, 46, 3], 0, 0, "t")
        # Simplified rigid envelopes for generic tools; rack rear beam checked separately.
        cyl(tool, [0, 0, -26], 40, 34, 0, 0, "t")
        dims = [[164.2, 85, 130], [88, 100, 160], [110, 96, 157]][ix]
        z0 = [-56, -59, -122][ix]
        box(
            tool,
            [(0, 0, 8.25)[ix], (-4.5, -28, 16.0)[ix], z0 - dims[2] / 2],
            dims,
            HEAD,
            HOUSE,
            "w",
        )
        if ix == 2:
            box(tool, [12, 15, -90.5], [110, 97, 63], HEAD, HOUSE, "w")
        rotor = body(tool, "collar" + id)
        if axial:
            joint(
                rotor,
                "spring" + id,
                "slide",
                [0, 0, 1],
                200,
                1200000,
                (-0.00022, 0.00004),
            )
        # Free rotation. No programmed limit, angular spring or equality drives this joint.
        joint(rotor, "ring" + id, "hinge", [0, 0, 1], 0.008, 0, None, 0.175 * friction)
        inert(rotor, RING_MASS, (0, 0, 0), (0.000069, 0.000069, 0.000126))
        for a in TABS:
            for da in [30, 50, 70, 90]:
                mech(
                    rotor,
                    "land",
                    [0, 0, 0],
                    a + da,
                    COLLAR,
                    TABS_BIT,
                    "r",
                    0.115 * friction,
                )
            mech(rotor, "slopeL", [0, 0, 0], a, COLLAR, TABS_BIT, "r", 0.115 * friction)
            mech(rotor, "slopeR", [0, 0, 0], a, COLLAR, TABS_BIT, "r", 0.115 * friction)
        # Spherical sample on drive stud with the nominal tangent width.
        ball(rotor, (DX, DY, 1.10), 3.2, DOG, FORK, "r", 0.065)
        # Stop lugs model the edges of a drilled detent hole. Radial pin extends when released.
        for s in [-1, 1]:
            x1, y1 = xyrotate(35, 3.28 * s, -STROKE)
            box(rotor, (x1, y1, 0), (2, 3, 3.8), STOP, LATCH, "r", 0.07, a=-STROKE)
            for j in (9, 15, 21, 27, 33, 39):
                mech(
                    rotor, "blocker", (0, 0, 0), -STROKE + j * s, STOP, LATCH, "r", 0.07
                )
        bolt = body(tool, "pin" + id)
        joint(bolt, "det" + id, "slide", [1, 0, 0], 6, 0, (-0.00004, 0.0033))
        inert(bolt, 0.010, (41, 0, 0), (1e-6, 2e-6, 2e-6))
        box(bolt, (39.43, 0, 0), (11.14, 2.9, 2.9), LATCH, STOP, "q", 0.07)
        ball(bolt, (46.5, 0, 4.5), 1.40, PEG, HOOK, "q", 0.075)
        # the radial pin and ring are siblings, their explicit bit masks enable contact
    indent(root)
    return tostring(root, encoding="unicode")


def rad(a):
    return radians(a)


@dataclass
class Trial:
    dx: float = 0.0
    dy: float = 0.0
    tilt: float = 0.0
    roll: float = 0.0
    yaw: float = 0.0
    mass: float = 0.0
    friction: float = 1.0
    dt: float = DT
    axial: bool = True
    clearance: float = KEY_CLEAR
    floating: bool = True
    compliant: bool = True
    prebias: float = 0.0


class Rig:
    def __init__(self, ids=("A",), cfg=None, debug=False):
        self.cfg = cfg or Trial()
        self.ids = ids
        self.debug = debug
        self.x = {k: BAYS[ids.index(k)] if len(ids) > 1 else 0 for k in ids}
        self.xml = build(
            ids,
            self.cfg.mass,
            step=self.cfg.dt,
            friction=self.cfg.friction,
            axial=self.cfg.axial,
            clearance=self.cfg.clearance,
            compliant=self.cfg.compliant,
            prebias=self.cfg.prebias,
        )
        m = self.m = mj.MjModel.from_xml_string(self.xml)
        d = self.d = mj.MjData(m)
        self.j = {m.joint(i).name: m.jnt_qposadr[i] for i in range(m.njnt)}
        self.v = {m.joint(i).name: m.jnt_dofadr[i] for i in range(m.njnt)}
        self.bot = {k: d.body("tool" + k) for k in ids}
        self.w = d.body("wrist")
        self.target = np.array([self.x[ids[0]], 0.0, 22.0, 0.0, 0.0, 0.0])
        d.qpos[:6] = self.target * np.array([0.001] * 3 + [1] * 3)
        self.forks = {k: DX for k in ids}
        self.gates = {k: 0.0 for k in ids}
        self.det = {k: True for k in ids}
        self.external = {k: np.zeros(6) for k in ids}
        self.motor = {}
        self.audit = []
        self.errS = 0.0
        self.maxtau = 0.0
        self.brake = 0.08
        self.contactlog = []
        self.trace = debug or len(ids) > 1
        for k in ids:
            for key, t in [
                ("spin_drive" + k, YOKE),
                ("spin_gate" + k + "_L", GATE),
                ("spin_gate" + k + "_R", GATE),
                ("ecc" + k, ECC),
            ]:
                self.motor[key] = Drive(t, key)
            d.qpos[self.j["spin_drive" + k]] = YOKE.ratio * DX * 0.001
            d.qpos[self.j["ecc" + k]] = cam(0.00384)
            d.qpos[self.j["drive" + k]] = DX / 1000
            d.qpos[self.j["det" + k]] = 0.0031
            d.qpos[self.j["pull" + k]] = 0.00384
            if self.cfg.axial:
                d.qpos[self.j["spring" + k]] = -0.00015
        self.hook = {k: 0.00384 for k in ids}
        mj.mj_forward(m, d)
        self.log = []
        self.events = []
        self.ii = 0
        self.epoch = 0
        self.phase = "init"
        self.stage = ""
        self.stats = {}
        self.current = ids[0]
        self.checks = []
        self.minz = 0.0
        self.forces = {}
        self.coll = {}
        self.masks = m.geom_contype.copy()
        self.maxn = 0
        self.perf = []
        self.dt = self.cfg.dt

    def get(self, name):
        return self.d.qpos[self.j[name]]

    def angle(self, k=None):
        return math.degrees(self.get("ring" + (k or self.current)))

    def deck(self, k=None):
        k = k or self.current
        return (
            np.array([self.get("rack_x" + k), 0.0, self.get("rack_z" + k)]) * 1000
            if self.cfg.compliant
            else np.zeros(3)
        )

    def gaps(self, k=None):
        return (self.w.xpos - self.bot[k or self.current].xpos) * 1e3

    def inspect(self, k=None):
        k = k or self.current
        return [
            self.d.time,
            self.angle(k),
            self.get("det" + k) * 1e3,
            self.get("drive" + k) * 1e3,
            *self.gaps(k),
            *(self.bot[k].xpos * 1e3),
            *np.rad2deg(self.d.qpos[3:6]),
        ]

    def show(self):
        print(
            self.stage,
            self.current,
            " ".join("%7.3f" % f for f in self.inspect()),
            flush=True,
        )

    def record(self):
        d = self.d
        row = [round(d.time, 6), self.stage, self.current]
        for b in (self.w, *self.bot.values()):
            row += [round(float(i) * 1000, 5) for i in b.xpos] + [
                round(float(i), 7) for i in b.xquat
            ]
        for k in self.ids:
            row += [
                round(self.angle(k), 4),
                round(self.get("drive" + k) * 1e3, 4),
                round(self.get("gate" + k + "_L") * 1e3, 4),
                round(self.get("det" + k) * 1e3, 4),
                round(self.get("spring" + k) * 1e3, 4) if self.cfg.axial else 0.0,
                round(self.get("pull" + k) * 1e3, 4),
            ]
        row += [d.ncon, round(self.get("compress") * 1000, 6)]
        for k in self.ids:
            row.extend(
                [
                    round(self.get(u), 7)
                    for u in [
                        "ecc" + k,
                        "spin_gate" + k + "_L",
                        "spin_gate" + k + "_R",
                        "spin_drive" + k,
                        "gate" + k + "_R",
                    ]
                ]
            )
        for k in self.ids:
            row.extend(np.round(self.deck(k)[[0, 2]], 6).tolist())
        self.log.append(row)

    def verify(self, n, yes, detail):
        self.checks.append([self.current, n, bool(yes), str(detail)])
        if not yes:
            raise RuntimeError(f"[{self.current}] {n} failed: {detail}")

    def phase_to(
        self,
        name,
        duration,
        xyz=None,
        mode="firm",
        fork=None,
        gd=None,
        latch=None,
        rx=None,
        limit=None,
    ):
        self.stage = name
        k = self.current
        d = self.d
        m = self.m
        if latch is not None:
            self.det[k] = latch
        origin = self.target.copy()
        target = origin.copy()
        if xyz != None:
            target[:3] = xyz
        if rx != None:
            target[3:] = np.radians(rx)
        p0 = origin.copy()
        p0[:3] *= 0.001
        du = target - origin
        du[:3] *= 0.001
        fr = self.forks[k]
        df = (fork - fr) if fork != None else 0
        ga = self.gates[k]
        dg = (gd - ga) if gd != None else 0
        if mode == "soft":
            kp = np.array([1700.0, 1700.0, 12500.0, 4.0, 4.0, 2.2])
            kd = np.array([98.0, 98.0, 170.0, 0.18, 0.18, 0.12])
        elif mode == "stiff":
            kp = np.array([310000.0, 310000.0, 330000.0, 600.0, 600.0, 430.0])
            kd = np.array([1240.0, 1240.0, 1350.0, 2.6, 2.6, 2.4])
        else:
            kp = np.array([75000.0, 75000.0, 85000.0, 90.0, 90.0, 105.0])
            kd = np.array([680.0, 680.0, 730.0, 1.17, 1.17, 1.32])
        N = int(round(duration / self.dt))
        ti = d.time
        peak = 0
        force = np.empty(6)
        qs = d.qpos
        vs = d.qvel
        forces = d.qfrc_applied
        v = self.v
        j = self.j
        for a in self.ids:
            d.xfrc_applied[self.bot[a].id, :] = self.external[a]
        pblocks = [
            (
                a,
                j["drive" + a],
                v["drive" + a],
                j["det" + a],
                v["det" + a],
                j["gate" + a + "_L"],
                v["gate" + a + "_L"],
                j["gate" + a + "_R"],
                v["gate" + a + "_R"],
            )
            for a in self.ids
        ]
        ho = self.hook[k]
        dest = 0.00386 if self.det[k] else -0.00021
        for i in range(N):
            t = (i + 1) / N
            v0 = t * t * (3 - 2 * t)
            v1 = 6 * t * (1 - t) / duration
            force = kp * (p0 + du * v0 - qs[:6]) + kd * (du * v1 - vs[:6])
            force[2] += 9.81
            if limit:
                force[2] = max(force[2], -limit)
            forces[:6] = force
            self.forks[k] = fr + df * v0
            self.gates[k] = ga + dg * v0
            self.hook[k] = ho + (dest - ho) * v0
            for a, fi, fv, bi, bv, li, lv, ri, rv in pblocks:
                # Only the tool rack is driven in X. No torque input at collar revolute.
                fm = "spin_drive" + a
                wm = v[fm]
                rm = YOKE.ratio
                goal = self.forks[a] * 0.001
                vel = df * 0.001 * v1 if a == k else 0.0
                requested = (
                    (goal - qs[fi]) * 350000.0 + (vel - vs[wm] / rm) * 3800.0
                ) / rm
                forces[wm] = self.motor[fm].step(requested, vs[wm], self.dt)
                self.errS = max(self.errS, abs(qs[j[fm]] / rm - qs[fi]))
                # Continuous inward spring; only a collision with the powered rack hook can extract the pin.
                forces[bv] = -3.8 - qs[bi] * 420.0 - vs[bv] * 5.0
                hh = "ecc" + a
                he = v[hh]
                desired = cam(self.hook[a])
                hv = (dest - ho) * v1 / (CR * cos(desired)) if a == k else 0.0
                forces[he] = self.motor[hh].step(
                    0.47 * (desired - qs[j[hh]]) + 0.0031 * (hv - vs[he]),
                    vs[he],
                    self.dt,
                )
                goals = self.gates[a] * 0.001
                for label, gi in [("_L", li), ("_R", ri)]:
                    gm = "spin_gate" + a + label
                    gw = v[gm]
                    gg = GATE.ratio
                    vv = dg * 0.001 * v1 if a == k else 0.0
                    tau = (
                        (goals - qs[gi]) * 160000.0 + (vv - vs[gw] / gg) * 2440.0
                    ) / gg
                    forces[gw] = self.motor[gm].step(tau, vs[gw], self.dt)
                    self.errS = max(self.errS, abs(qs[j[gm]] / gg - qs[gi]))
                    # Normally engaged hardware brake/self-lock on fully stopped axes.
                    m.dof_frictionloss[gw] = (
                        0.000035
                        if (a == k and abs(dg) > 0 and not self.motor[gm].disabled)
                        else self.brake
                    )
                if self.cfg.axial:
                    forces[v["spring" + a]] = -180
                if self.cfg.compliant:
                    # Elastomer travel buffers, separate from the return springs and hard shoulders.
                    rz = qs[j["rack_z" + a]]
                    forces[v["rack_z" + a]] = -KZ_STOP * (
                        max(rz - Z_BUMP_UP * 0.001, 0.0)
                        + min(rz + Z_BUMP_DN * 0.001, 0.0)
                    )
                    rxv = qs[j["rack_x" + a]]
                    forces[v["rack_x" + a]] = -80000.0 * (
                        max(0.0, rxv - 0.00180) + min(0.0, rxv + 0.00180)
                    )
            mj.mj_step(m, d)
            if getattr(self, "after_contact", None) is not None:
                self.after_contact()
            if any(forces[v["ring" + a]] != 0 for a in self.ids):
                raise RuntimeError("direct collar drive prohibited")
            self.ii += 1
            self.minz = min(self.minz, self.bot[k].xpos[2] * 1000)
            if self.ii % 20 == 1:
                peak = max(peak, abs(force[2]))
                self.maxn = max(self.maxn, d.ncon)
                if self.trace:
                    pathforces = [0.0] * 6
                    torque = 0.0
                    tmp = np.zeros(6)
                    for h, contact in enumerate(d.contact):
                        b1, b2 = contact.geom
                        pair = self.masks[b1] | self.masks[b2]
                        if pair not in (
                            DOG | FORK,
                            CAM | SLOT,
                            HOOK | PEG,
                            STOP | LATCH,
                            TABS_BIT | COLLAR,
                            WINGS | RAIL,
                        ):
                            continue
                        if not any(
                            m.body(m.geom_bodyid[gi]).name.endswith(k)
                            for gi in contact.geom
                        ):
                            continue
                        mj.mj_contactForce(m, d, h, tmp)
                        pindex = (
                            DOG | FORK,
                            CAM | SLOT,
                            HOOK | PEG,
                            STOP | LATCH,
                            TABS_BIT | COLLAR,
                            WINGS | RAIL,
                        ).index(pair)
                        pathforces[pindex] += tmp[0]
                        if pair == DOG | FORK:
                            F = (
                                contact.frame.reshape(3, 3).T
                                @ tmp[:3]
                                * (1.0 if self.masks[b2] == DOG else -1.0)
                            )
                            bias = contact.pos - self.bot[k].xpos
                            torque += bias[0] * F[1] - bias[1] * F[0]
                    self.contactlog.append(
                        [round(d.time, 6), k, name]
                        + [
                            round(u, 6)
                            for u in [*pathforces, torque, self.get("compress") * 1000]
                        ]
                    )
                    self.audit.append(
                        [round(d.time, 6), a if len(self.ids) == 1 else k, name]
                        + [
                            round(n, 6)
                            for n in (
                                qs[j["spin_drive" + k]],
                                qs[j["drive" + k]] * 1000,
                                qs[j["spin_gate" + k + "_L"]],
                                qs[j["gate" + k + "_L"]] * 1000,
                                qs[j["ecc" + k]],
                                qs[j["pull" + k]] * 1000,
                                qs[j["det" + k]] * 1000,
                                self.angle(),
                                forces[v["ring" + k]],
                                *[
                                    u
                                    for key0 in [
                                        "spin_drive" + k,
                                        "spin_gate" + k + "_L",
                                        "spin_gate" + k + "_R",
                                        "ecc" + k,
                                    ]
                                    for u in (
                                        self.motor[key0].V,
                                        self.motor[key0].i,
                                        self.motor[key0].tau,
                                    )
                                ],
                            )
                        ]
                    )
            if self.ii % int(round(0.02 / self.dt)) == 0:
                self.record()
        self.target = target
        self.events.append(
            dict(
                stage=name,
                tool=k,
                at=round(d.time, 5),
                angle=round(self.angle(), 3),
                gap_mm=np.round(self.gaps(), 4).tolist(),
                xyz_mm=np.round(self.bot[k].xpos * 1000, 4).tolist(),
                peak_Z=round(peak, 2),
            )
        )
        if self.debug:
            self.show()

    def insert(self, k, stop=True):
        self.current = k
        x = self.x[k]
        p = self.phase_to
        t = self.cfg
        if stop:
            self.verify(
                "approach_bound",
                math.hypot(t.dx, t.dy) <= 2.06
                and math.hypot(t.tilt, t.roll) <= 1.05
                and abs(t.yaw) <= 2.05,
                [t.dx, t.dy, t.tilt, t.roll, t.yaw],
            )
        p("approach", 0.22, (x + t.dx, t.dy, 11.0), rx=(t.roll, t.tilt, t.yaw))
        if t.floating:
            # Once on the pilots, follow the *measured wrist*, never the known ideal tool pose.
            p("pilots", 0.768, (x + t.dx, t.dy, 2.95), mode="soft", limit=35)
            for h, dt in [
                (2.05, 0.228),
                (1.35, 0.228),
                (0.7, 0.192),
                (0.12, 0.204),
                (-0.5, 0.192),
                (-1.95, 0.192),
            ]:
                q = self.d.qpos[:6].copy()
                p(
                    "guide",
                    dt,
                    (q[0] * 1000, q[1] * 1000, h),
                    mode="soft",
                    rx=tuple(np.degrees(q[3:])),
                    limit=35,
                )
        else:
            p("guide", 0.53, (x + t.dx, t.dy, -1.95), mode="soft", limit=35)
        p("seat", 0.13, mode="soft", limit=35)
        if stop:
            q = self.gaps()
            self.verify(
                "seated",
                abs(q[2]) < 0.10
                and np.linalg.norm(q[:2]) < 0.25
                and 0.00056 < self.get("compress") < 0.00085,
                q.tolist(),
            )
            self.verify(
                "released_before_turn",
                self.get("det" + k) > 0.00242 and abs(self.angle()) < 1.5,
                self.inspect(),
            )

    def couple(self, k, stop=True):
        self.current = k
        x = self.x[k]
        p = self.phase_to
        p(
            "turn",
            0.36,
            (x, 0.0, -1.75),
            mode="soft",
            fork=-DX - 0.22,
            rx=(0, 0, 0),
            limit=35,
        )
        # A measured angle, not the nominal slide stroke, gates the pawl. At most two 0.1 s corrections.
        for _ in range(2):
            err = STROKE - self.angle()
            if abs(err) < 0.19:
                break
            p(
                "align_lock",
                0.1,
                mode="soft",
                fork=max(-11.28, min(-9.9, self.forks[k] - 0.694 * err)),
                limit=35,
            )
        if stop:
            self.verify("index", abs(self.angle() - 30) < 0.47, self.inspect())
        p("latch", 0.24, mode="soft", latch=False, limit=35)
        if stop:
            self.verify("angle_locked", abs(self.angle() - 30) < 1.1, self.angle())
            self.verify(
                "bolt_inside",
                abs(self.get("det" + k)) < 0.00035,
                self.get("det" + k) * 1000,
            )
        p("clear_fork", 0.055, (x, 0.0, -0.32), mode="soft", fork=-DX)
        if stop:
            self.verify(
                "pre_open",
                abs(self.angle() - 30) < 1.0
                and self.get("det" + k) < 0.00035
                and self.get("compress") > 0.00053,
                self.inspect(),
            )
        p("gate_open", 0.54, (x, 0.0, 0.22), mode="stiff", gd=17.25)
        if stop:
            self.verify(
                "both_open",
                min(self.get("gate" + k + "_L"), self.get("gate" + k + "_R")) > 0.0167,
                self.inspect(),
            )

    def leave(self, k, stop=True):
        self.current = k
        x = self.x[k]
        p = self.phase_to
        p("slide_out", 0.62, (x, -125, 0.22), mode="stiff")
        if stop:
            self.verify("transport", abs(self.gaps(k)[2]) < 0.45, self.gaps(k).tolist())
        p("lift", 0.42, (x, -125, 61), mode="firm")
        p("free_hold", 0.2, mode="firm")
        if stop:
            self.verify("lift60", self.bot[k].xpos[2] > 0.058, self.inspect())
            self.verify("lock_kept", abs(self.angle() - 30) < 1.0, self.angle())

    def deposit(self, k):
        self.current = k
        p = self.phase_to
        x = self.x[k]
        p("lower", 0.45, (x, -125, 0.22), mode="stiff")
        p("slide_in", 0.72, (x, 0.0, 0.22), mode="stiff")
        p("gate_close", 0.54, (x, 0.0, -0.05), mode="stiff", gd=0.0)
        self.verify(
            "both_closed",
            max(self.get("gate" + k + "_L"), self.get("gate" + k + "_R")) < 0.00035,
            self.inspect(),
        )
        self.verify(
            "supported",
            abs(self.bot[k].xpos[2] - 0.001 * self.deck(k)[2]) < 0.0003
            and abs(self.bot[k].xpos[1]) < 0.00065,
            self.inspect(),
        )
        p("pin_out", 0.24, (x, 0.0, -1.65), mode="soft", latch=True)
        self.verify("bolt_out", self.get("det" + k) > 0.00245, self.inspect())
        p("unlock", 0.38, mode="soft", fork=DX + 0.12)
        p("free_wrist", 0.06, mode="soft", fork=DX)
        self.verify("open_angle", abs(self.angle()) < 1.1, self.inspect())
        p("axial_exit", 0.43, (x, 0.0, 23), mode="firm")
        self.verify(
            "released",
            self.gaps()[2] > 22
            and abs(self.bot[k].xpos[2] - 0.001 * self.deck(k)[2]) < 0.0003,
            self.inspect(),
        )

    def demo(self):
        for idx, k in enumerate(self.ids):
            self.current = k
            if idx:
                self.phase_to(
                    "clear_towers", 0.44, (self.target[0], -98.0, 49.0), mode="firm"
                )
                self.phase_to(
                    "empty_transfer", 0.63, (self.x[k], -98.0, 49.0), mode="firm"
                )
                self.phase_to("over_next", 0.44, (self.x[k], 0.0, 23.0), mode="firm")
            self.insert(k)
            self.couple(k)
            self.leave(k)
            self.deposit(k)
        self.verify(
            "stable", not any(q.number for q in self.d.warning), str(self.d.warning)
        )

    def save(self, stem="demo"):
        if self.audit:
            with open(OUT / (stem + "_force.csv"), "w", newline="") as fp:
                a = csv.writer(fp)
                a.writerow(
                    [
                        "t",
                        "id",
                        "phase",
                        "fork_stud_N",
                        "ecc_slot_N",
                        "hook_peg_N",
                        "stop_pin_N",
                        "lug_shoulder_N",
                        "rail_ear_N",
                        "collar_contact_Nm",
                        "probe_mm",
                    ]
                )
                a.writerows(self.contactlog)
            with open(OUT / (stem + "_drive.csv"), "w", newline="") as fp:
                a = csv.writer(fp)
                a.writerow(
                    [
                        "t",
                        "id",
                        "phase",
                        "screw_rad",
                        "slider_mm",
                        "gate_rad",
                        "gate_mm",
                        "ecc_rad",
                        "hook_mm",
                        "bolt_mm",
                        "angle_deg",
                        "ring_direct_Nm",
                    ]
                    + [
                        q + u
                        for q in ["lead", "gateL", "gateR", "cam"]
                        for u in ["_V", "_A", "_Nm"]
                    ]
                )
                a.writerows(self.audit)
            (OUT / (stem + "_electric.json")).write_text(
                json.dumps(
                    dict(
                        max_screw_gap_mm=1000 * self.errS,
                        drives={
                            k: dict(
                                zip(
                                    ["V", "A", "Nm", "rpm", "Wout", "Win", "energy_J"],
                                    a.peak + [a.energy],
                                )
                            )
                            for k, a in self.motor.items()
                        },
                    ),
                    indent=2,
                )
            )
        (OUT / (stem + ".xml")).write_text(self.xml)
        (OUT / (stem + ".json")).write_text(
            json.dumps(
                dict(
                    keys=[
                        "t",
                        "phase",
                        "target",
                        "wrist XYZ mm and quaternion wxyz",
                        "tools same per bay",
                        "angle_deg,slider,gate,detent,axial,pull_mm per bay",
                        "contact_count",
                        "probe_compression_mm",
                        "ecc_rad,gate_left_rad,gate_right_rad,lead_rad,gate_right_m per bay",
                        "independent carriage X/Z mm per bay",
                    ],
                    frames=self.log,
                    events=self.events,
                    checks=self.checks,
                    dt=self.dt,
                    ids=self.ids,
                ),
                ensure_ascii=False,
            )
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true")
    p.add_argument("--offset", nargs=5, type=float, default=[0] * 5)
    p.add_argument("--step", type=float, default=DT)
    p.add_argument("--mass", type=float, default=0.0)
    a = p.parse_args()
    test = Rig(
        TOOLS if a.demo else ("A",),
        Trial(*a.offset, mass=a.mass, dt=a.step, axial=True),
        True,
    )
    start = time.time()
    try:
        test.demo()
    finally:
        test.save("demo" if a.demo else "bench")
        print("time", time.time() - start, "ncon max", test.maxn, "lowest z", test.minz)
