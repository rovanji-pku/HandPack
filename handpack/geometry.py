"""HandPack C04 common conventions. Dimensions in mm, degrees; Z toward arm, +Y into bay."""

from math import sin, cos, radians, pi
from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[1]
ROOT = PACKAGE / "build"
CAD = ROOT / "cad"
RES = ROOT / "results"
VIEW = ROOT / "viewer"
for d in (CAD, RES, VIEW, RES / "fits", ROOT / "design"):
    d.mkdir(exist_ok=True, parents=True)
# Each cassette rides on its own pair of guided stages. X is lateral; Z is insertion.
# The slider spring constants are totals for parallel elements, SI for MuJoCo.
KX_STAGE = 4800.0
KZ_STAGE = 24000.0
DX_STAGE = 130.0
DZ_STAGE = 285.0
X_TRAVEL = 2.20
Z_TRAVEL_DN = 3.0
Z_TRAVEL_UP = 0.75
Z_BUMP_UP = 0.14
Z_BUMP_DN = 2.4
KZ_STOP = 136000.0
Z_MASS = 0.69
X_MASS = 2.00
INTERNAL_MOVING_KG = 0.02 * 3 + 0.04 * 2 + 0.15 + 0.051 + 0.012
PITCH = 156
BAYS = (-PITCH, 0, PITCH)
TOOLS = ("A", "B", "C")
# A: parallel gripper, B: tripod gripper, C: dexterous hand envelope
MASS = (
    1.60,
    1.85,
    2.40,
)  # conservative detachable masses including smart tool cartridges
DRIVE_R = 19.2
DRIVE_ANGLES = (21.0, 201.0)
POD_ANGLES = (45.0, 225.0)
KEYS = (69.0, 111.0, 249.0, 291.0)
KEY_HALF = 1.75
KEY_CLEAR = 0.020
KEY_R0 = 11.1
KEY_R1 = 19.9
K_HEIGHT = 2.5
K_TIP_LEAD = 0.70
K_CHAMFER = 0.58
K_BOTTOM = 0.25
K_END_RAMP = 0.35
K_END_RELIEF = 0.35
K_END_TIP = 0.70
ARM_H = 10.0
POD_H = 14.5
END_H = (5.5, 5.5, 7.5)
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
