"""C04 independently sprung X / Z bays. Native CAD in mm.
Guide blocks, return springs, viscous cartridges and buffer stops have independent bodies.
All labelled frame conversions are shared with the playback.
"""

from .trim import *
from OCP.gp import gp_Ax2, gp_Circ
from OCP.TColgp import TColgp_HArray1OfPnt
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeWire
from OCP.BRepOffsetAPI import BRepOffsetAPI_MakePipe
from functools import lru_cache
from OCP.BRepAdaptor import BRepAdaptor_Curve

FLEX = CAD / "suspension"
XR = 143.0
ZR = 172.0
ZS = (-26.0, 10.0)
ZRAX = 45.0
SPRINGS = {"X": (0.95, 11.8, 4.1, 20.0), "Z": (2.0, 14.0, 4.80, 28.0)}


@lru_cache(None)
def coil(which):
    d, D, N, h = SPRINGS[which]
    # Close two end turns, base of wire starts on the seat. Smooth monotonic pitch.
    total = N + 2
    n = math.ceil(total * 22) + 1
    u = np.linspace(0, total, n)
    rise = (
        np.minimum(u, 1.0) * 1.07 * d
        + np.clip(u - 1.0, 0, N) * (h - d - 2.14 * d) / N
        + np.maximum(0.0, u - 1.0 - N) * 1.07 * d
    )
    pts = TColgp_HArray1OfPnt(1, n)
    for i, (a, z) in enumerate(zip(u, rise)):
        pts.SetValue(
            i + 1, P(D * 0.5 * cos(2 * pi * a), D * 0.5 * sin(2 * pi * a), d * 0.50 + z)
        )
    op = GeomAPI_Interpolate(pts, False, 1.0e-7)
    op.Perform()
    c = op.Curve()
    path = BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(c).Edge()).Wire()
    u0 = c.FirstParameter()
    v = c.DN(u0, 1)
    arc = gp_Circ(gp_Ax2(c.Value(u0), gp_Dir(v)), d * 0.5)
    section = BRepBuilderAPI_MakeFace(
        BRepBuilderAPI_MakeWire(BRepBuilderAPI_MakeEdge(arc).Edge()).Wire()
    ).Face()
    s = BRepOffsetAPI_MakePipe(path, section).Shape()
    return check(s, which)


def bay_web():
    # Cut the old common mounting web into three interchangeable independent parts.
    s = common(spine(), box(-73, 77, -52, 146, 10, 85))
    for xx in (-69.0, 69.0):
        for z in [-40.0, 22.0]:
            s = cut(s, ycyl(1.25, 79, 88, xx, z))
    return clean(s)


def bay_cover():
    s = common(rear(), box(-74.6, 85, -55, 149.2, 40, 90))
    for sign in (-1, 1):
        s = fuse(s, box(72.7 if sign == 1 else -74.60, 86.0, -49.4, 1.9, 34.5, 80.0))
        for z in [-40.0, 22.0]:
            x = sign * 69
            s = fuse(s, ycyl(4.1, 86.1, 120.3, x, z))
            s = cut(s, ycyl(1.70, 85, 123, x, z))
            s = cut(s, ycyl(3.0, 119.0, 124, x, z))
    return clean(s)


def tab(x, y, z, w, d, h):
    return zone(x, y, w, d, z - h / 2, z + h / 2, 0.65)


def anchor():
    a = zone(0, 189, 470, 10, -65, 49, 1.0)
    for b in BAYS:
        for x in (-50.0, 50.0):
            for z in (-57.0, 41.0):
                a = cut(a, ycyl(2.2, 182, 195, b + x, z))
                a = cut(a, ycyl(3.85, 190, 195, b + x, z))
        for x in (-29.0, 29.0):
            for z in (-33.0, 16.0):
                a = cut(a, ycyl(1.7, 182, 195, b + x, z))
                a = cut(a, ycyl(2.85, 190.85, 195, b + x, z))
        for x in (-11.0, 11.0):
            a = cut(a, ycyl(1.7, 182, 195, b + x, 20.0))
            a = cut(a, ycyl(2.85, 190.85, 195, b + x, 20.0))
    for x in (-205.0, -171.0, 171.0, 205.0):
        for z in (-32.0, 12.0):
            a = cut(a, ycyl(3.35, 183.0, 195.0, x, z))
            a = cut(a, ycyl(5.5, 183.0, 190.25, x, z))
    return clean(a)


def platform():
    # Each X-guide end support is fixed to the corresponding Z carriage.
    p = zone(0, 157.5, 134.0, 7.0, -50.0, 34.0, 1.45)
    for sign in (1, -1):
        for z in ZS:
            p = fuse(p, tab(sign * 61.5, 144.0, z, 11.0, 20.4, 18.0))
            p = cut(p, xcyl(4.0, 54.0 * sign - 14.0, 54.0 * sign + 14.0, XR, z))
        # Shoulder abuts the X lug at 2.2 mm. Polyurethane pad engages at 1.8 mm.
        p = fuse(p, tab(sign * 46.7, 145.0, -8, 12.0, 19.0, 12.0))
        p = cut(p, xcyl(2.58, sign * 41.35 - 1.50, sign * 41.35 + 1.5, XR, -8.0))
        # Vertical bearing lug with two sleeves and vertical stops.
        p = fuse(p, tab(sign * 41.50, 170.9, -7.0, 29.0, 20.20, 38.0))
        p = cut(p, cyl(6.0, -26.2, 12.2, sign * ZRAX, ZR))
    p = fuse(p, tab(0, 171.0, -30, 17.0, 21.0, 9.0))
    # X damper barrel seat.
    p = fuse(p, tab(0, 150.0, -8.0, 30.0, 9.0, 13.5))
    p = cut(p, xcyl(6.05, -17.0, 17.0, XR, -8.0))
    return clean(p)


def carriage():
    a = zone(0, 128.50, 108, 7.0, -48, 32, 1.1)
    for sign in [-1, 1]:
        for z in ZS:
            a = fuse(a, tab(26.0 * sign, 141.5, z, 20.0, 19.60, 15.0))
            a = cut(a, xcyl(5.55, 26.0 * sign - 11, 26.0 * sign + 11, XR, z))
        for z in [-38.0, 22.0]:
            a = cut(a, ycyl(2.5, 124.0, 133, sign * 32, z))
        a = fuse(a, tab(sign * 35.50, 140.0, -8.0, 6.0, 17.0, 13.0))
    return clean(a)


def zanchor(s, upper):
    x = ZRAX * s
    if upper:
        p = tab(x, 173.3, 40.0, 22, 21.4, 16.0)
        p = cut(p, cyl(4.0, 31.0, 49.0, x, ZR))
        p = cut(p, ycyl(1.65, 175.2, 185, 50 * s, 41.0))
    else:
        p = tab(x, 173.3, -60, 22, 21.4, 10.0)
        p = cut(p, cyl(4.0, -66.0, -53.0, x, ZR))
        p = cut(p, ycyl(1.65, 175.5, 185, 50 * s, -57.0))
    return clean(p)


def stopper(s, upper):
    x = 30.35 * s
    z = 12.75 if upper else -29.0
    p = tab(x, 174.0, z + (4 if upper else -4), 9.0, 20.0, 8.0)
    p = cut(
        p,
        cyl(
            2.62,
            min(z - 0.1, z + 2.3 if upper else z - 2.3),
            max(z + 0.1, z + 2.3 if upper else z - 2.3),
            x,
            172.0,
        ),
    )
    p = cut(p, ycyl(1.25, 177.0, 185.0, 29.0 * s, 16.0 if upper else -33.0))
    return clean(p)


def flex_parts():
    p = []

    def add(n, s, g, col="steel", m="7075", note=""):
        check(s, n)
        p.append(model_item(n, s, g, col, m, 1, note))

    add("D00_LocalWeb", bay_web(), "fixed", "graph")
    add("S05_LocalSkin", bay_cover(), "fixed", "pearl", "PA")
    add("F01_WingCarriage", carriage(), "fixed", "slate")
    add("F02_ZSlide", platform(), "slideZ", "graph")
    for idx, q in enumerate([-1, 1]):
        for j, z in enumerate([-38, 22]):
            add(
                f"F03_Spacer{idx}{j}",
                cut(ycyl(6.1, 86, 125, 32 * q, z), ycyl(3.35, 84, 127, 32 * q, z)),
                "fixed",
                "steel",
            )
            # Smooth reduced thread zone beyond the bearing shoulder.
            add(
                f"F04_Bolt{idx}{j}",
                ycyl(2.43, 78.0, 131.0, 32 * q, z),
                "fixed",
                "dark",
                "steel",
                "M6 grip envelope, head excluded",
            )
        for j, z in enumerate(ZS):
            # Each stack has two X shafts and four sliding sleeves.
            if not idx:
                add(
                    "F05_XGuide" + str(j),
                    xcyl(4.0, -66.6, 66.6, XR, z),
                    "slideZ",
                    "silver",
                    "17-4",
                )
            add(
                f"F06_XBearing{idx}{j}",
                cut(
                    xcyl(5.55, 26 * q - 10, 26 * q + 10, XR, z),
                    xcyl(4.035, 26 * q - 11, 26 * q + 11, XR, z),
                ),
                "fixed",
                "gold",
                "Cu",
            )
            spring = offset(turn(coil("X"), (0, 1, 0), -90 * q), 56 * q, XR, z)
            add(
                f"F07_XSpring{idx}{j}",
                spring,
                "xp" if q > 0 else "xm",
                "amber",
                "SS",
                "D11.8 d0.95 N4.1 free 24 seat 20",
            )
        # Rod, bottom perch, Z spring and two bearings
        for u in (0, 1):
            add(f"F08_Seat{idx}{u}", zanchor(q, bool(u)), "anchor", "slate")
            add(f"F09_Stop{idx}{u}", stopper(q, bool(u)), "anchor", "graph")
            a, b = (12.14, 15.04) if u else (-31.29, -28.40)
            add(
                f"F10_Bump{idx}{u}",
                cyl(2.57, a, b, 30.35 * q, ZR),
                "ztop" if u else "zbot",
                "rubber",
                "rubber",
            )
            z = 3 if u else -17
            add(
                f"F11_ZBearing{idx}{u}",
                cut(
                    cyl(6.0, z - 9, z + 9, q * ZRAX, ZR),
                    cyl(4.035, z - 10, z + 10, q * ZRAX, ZR),
                ),
                "slideZ",
                "gold",
                "Cu",
            )
        add(
            "F12_Rod" + str(idx),
            cyl(4.0, -64.35, 47.55, 45 * q, ZR),
            "anchor",
            "silver",
            "17-4",
        )
        add(
            "F13_Shim" + str(idx),
            cut(cyl(8.85, -55.0, -54.0, 45 * q, ZR), cyl(4.25, -56, -53, 45 * q, ZR)),
            "anchor",
            "copper",
            "steel",
            "Selective 1 mm reference preload shim",
        )
        add(
            "F14_ZSpring" + str(idx),
            offset(coil("Z"), 45 * q, ZR, -54.0),
            "zs",
            "amber",
            "SS",
            "D14 d2 N4.8 installed 28",
        )
        add(
            "F15_XBumper" + str(idx),
            xcyl(2.54, 41.54 * q - 1.24, 41.54 * q + 1.24, XR, -8),
            "bxp" if q > 0 else "bxm",
            "rubber",
            "rubber",
        )
        for j, (xx, zz, large) in enumerate(
            [
                (50, -57, True),
                (50, 41, True),
                (29, -33, False),
                (29, 16, False),
                (11, 20, False),
            ]
        ):
            if large:
                s = fuse(ycyl(1.61, 176.1, 190.0), ycyl(3.45, 190.0, 193.85))
            else:
                s = fuse(ycyl(1.22, 177.4, 190.85), ycyl(2.63, 190.85, 193.78))
            add(
                f"F16_FixedBolt{idx}{j}",
                offset(s, xx * q, 0, zz),
                "anchor",
                "silver",
                "steel",
            )
    # In-line sealed dashpot gauges. They contain real room to telescope.
    s = cut(xcyl(6.0, -20, 17.0, XR, -8.0), xcyl(2.1, -2.0, 18.0, XR, -8.0))
    add(
        "F17_XDashpot",
        s,
        "slideZ",
        "native",
        "envelope",
        "130 Ns/m viscous cartridge target",
    )
    add("F18_XPiston", xcyl(1.97, 7.0, 32.5, XR, -8.0), "fixed", "silver", "steel")
    s = cut(cyl(7.5, -12.0, 27.0, 0.0, ZR), cyl(2.42, -15.0, 6.0, 0.0, ZR))
    s = fuse(s, box(-14.5, 171.0, 12.0, 29.0, 13.0, 16.0))
    for q in (-1, 1):
        s = cut(s, ycyl(1.25, 176.0, 185.0, 11 * q, 20))
    add(
        "F19_ZDashpot",
        clean(s),
        "anchor",
        "native",
        "envelope",
        "285 Ns/m viscous cartridge target",
    )
    add("F20_ZPiston", cyl(2.27, -25.50, -1.5, 0.0, ZR), "slideZ", "silver", "steel")
    return p


def mount_row():
    a = anchor()
    check(a, "F00")
    return [model_item("F00_FixedRail", a, "back", "graph", "7075")]


def moved(p, x, z):
    d = {}
    for a in p:
        n, s, g = [a[j] for j in ("name", "shape", "group")]
        if g == "fixed":
            s = offset(s, x, 0, z)
        elif g in ("slideZ", "bxm", "bxp"):
            s = offset(s, 0, 0, z)
        elif g in ("zs", "xp", "xm", "ztop", "zbot"):
            continue
        d[n] = s
    return d


def test(p, base, save_checks=True):
    # Only hard-part interferences are counted in the end-stop sweep. Bumpers are compliant.
    report = {}

    def idx(n):
        return next((a["group"] for a in p if a["name"] == n), "anchor")

    for label, x, z in [
        ("nominal", 0, 0),
        ("topL", -X_TRAVEL, Z_TRAVEL_UP),
        ("topR", X_TRAVEL, Z_TRAVEL_UP),
        ("bottomL", -X_TRAVEL, -Z_TRAVEL_DN),
        ("bottomR", X_TRAVEL, -Z_TRAVEL_DN),
    ]:
        if label == "nominal":
            d = shapes(p) | shapes(base)
            r = pair_check(d)
        else:
            d = moved(p, x, z) | shapes(base)
            r = pair_check(
                d, lambda a, b: idx(a) == idx(b) or ("Bump" in a or "Bump" in b)
            )
        print(label, r, flush=True)
        report[label] = r
    if save_checks:
        (RES / "suspension_fit.json").write_text(json.dumps(report, indent=1))
    return report


def coil_mesh(q):
    # Display mesh follows the spring centreline. Exact swept solid retained in STEP.
    n = q["name"]
    d, D, N, h = SPRINGS["Z" if n.startswith("F14") else "X"]
    t = np.linspace(0, N + 2, 1 + int((N + 2) * 30))
    a = t * 2 * pi
    z = (
        np.minimum(t, 1.0) * 1.07 * d
        + np.clip(t - 1.0, 0, N) * (h - d - 2.14 * d) / N
        + np.maximum(0.0, t - 1.0 - N) * 1.07 * d
    )
    axis = np.stack([np.cos(a) * D * 0.5, np.sin(a) * D * 0.5, z + d * 0.50], axis=1)
    unit = lambda v: v / np.linalg.norm(v, axis=1)[:, None]
    tangent = unit(np.gradient(axis, axis=0))
    p = unit(np.cross(tangent, [0, 0, 1.0]))
    b = unit(np.cross(tangent, p))
    nside = 12
    theta = 2 * pi * np.arange(nside) / nside
    v = (
        axis[:, None, :]
        + d
        * 0.5
        * (
            np.cos(theta)[None, :, None] * p[:, None, :]
            + np.sin(theta)[None, :, None] * b[:, None, :]
        )
    ).reshape(-1, 3)
    if n.startswith("F14"):
        v += [45 * (1 if n[-1] == "1" else -1), ZR, -54]
    else:
        ss = 1 if n[-2] == "1" else -1
        v = np.stack(
            [ss * (56.0 - v[:, 2]), v[:, 1] + XR, ZS[int(n[-1])] + ss * v[:, 0]], axis=1
        )
    tri = []
    for j in range(len(t) - 1):
        for k in range(nside):
            i = nside * j + k
            ii = nside * j + (k + 1) % nside
            tri.extend([i, ii, ii + nside, i, ii + nside, i + nside])
    return dict(n=n, c=q["color"], g=q["group"], v=v.round(5).ravel().tolist(), t=tri)


def vparts(items):
    return [
        coil_mesh(q) if q["name"].startswith(("F07", "F14")) else obj_parts([q])[0]
        for q in items
    ]


def export_visual():
    (VIEW / "float.json").write_text(
        json.dumps(vparts(flex_parts() + mount_row()), separators=(",", ":"))
    )


def generate():
    p = flex_parts()
    base = mount_row()
    report = test(p, base)
    if any(i["overlap"] for i in report.values()):
        return
    FLEX.mkdir(exist_ok=True, parents=True)
    addparts = p + base
    for a in addparts:
        n = a["name"]
        if n.startswith(
            (
                "D00",
                "S05",
                "F00",
                "F01",
                "F02",
                "F05",
                "F06",
                "F08",
                "F09",
                "F12",
                "F13",
                "F14_ZSpring0",
                "F07_XSpring00",
            )
        ):
            save(FLEX / n, a["shape"])
    write_step(FLEX / "C04_XZ_Cassette.step", list(shapes(p).values()))
    with (RES / "suspension_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "notes"])
        for q in addparts:
            rr = row(q)
            rr[3] = 1 if q in base else 3
            w.writerow(rr)
    (VIEW / "float.json").write_text(
        json.dumps(vparts(addparts), separators=(",", ":"))
    )
    (VIEW / "rack.json").write_text(
        json.dumps(obj_parts(cassette()), separators=(",", ":"))
    )
    (VIEW / "trim.json").write_text(
        json.dumps(obj_parts(covers()), separators=(",", ":"))
    )


if __name__ == "__main__":
    generate()
