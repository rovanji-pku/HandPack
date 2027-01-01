"""HandPack C02 common conventions. Dimensions in mm, degrees; Z toward arm, +Y into bay."""

from math import sin, cos, radians, pi
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "build"
CAD = ROOT / "cad"
RES = ROOT / "results"
VIEW = ROOT / "viewer"
for d in (CAD, RES, VIEW):
    d.mkdir(exist_ok=True, parents=True)
PITCH = 156
BAYS = (-PITCH, 0, PITCH)
TOOLS = ("A", "B", "C")
# A: parallel gripper, B: tripod gripper, C: dexterous hand envelope
MASS = (
    1.10,
    1.25,
    1.90,
)  # rounded detachable masses incl. shoe, adapter, ring and hand
LABELS = ("Parallel", "Tripod", "Dexterous")
RING_MASS = 0.151
STROKE = 30.0
RDRIVE = 40.5
DX = RDRIVE * sin(radians(STROKE / 2))
DY = RDRIVE * cos(radians(STROKE / 2))
PINS = 15.5
R_BOLT = 17.75
BOLT = (45, 135, 225, 315)
TABS = (0, 120, 240)
LUG_ANG = 9.5
WIN = 16.0
TIP = 6.4
BORE = 8.75


def xy(r, ang):
    a = radians(ang)
    return r * cos(a), r * sin(a)


# Nominal paired geometry: three anti-pullout contacts centered around R27.
# Tool owner: rectangular support ears, 56 mm from axis, y +/- 27 mm.
# Rack rails at x=43..56.3 mm. Head-tool transition OD <=84 mm near rail.
def xyrotate(x, y, a):
    t = radians(a)
    return x * cos(t) - y * sin(t), x * sin(t) + y * cos(t)


def world(x, y, z):
    return [x, y, z]
