"""Removable cosmetic skin. Kept separate from the load path. All bays use same cheek pair."""

from .dock import *

SHELL = CAD / "trim"


def cheek():
    outline = [
        (-49, -20),
        (-49, 53),
        (-47, 60),
        (-40, 65),
        (-21, 65),
        (-14, 62),
        (2, 37),
        (11, 31),
        (77.5, 31),
        (77.5, -20),
    ]
    inside = [
        (-46.5, -26),
        (-46.5, 52),
        (-44.5, 58),
        (-39, 62.8),
        (-21.6, 62.8),
        (-15.8, 60),
        (0, 35),
        (10, 28.7),
        (79, 28.7),
        (79, -26),
    ]
    # half shells open underneath for removal
    outer = extrude([(38.65, y, z) for y, z in outline], (36.55, 0, 0))
    outer = fillet(
        outer,
        3.4,
        lambda x, y, z: abs(y - 77.5) > 0.01
        and (abs(x - 75.2) < 0.003 or abs(x - 38.65) < 0.003)
        and z > -19,
    )
    s = cut(outer, extrude([(40.45, y, z) for y, z in inside], (32.6, 0, 0)))
    # Front cutout passes the carrier shoulder & plunger, even while the arm is carrying it.
    s = cut(s, box(30, -54, -10.65, 31, 83, 18.25))
    # RM75-B link 7 has a non-circular cable boss. Leave a service window above the shelf.
    s = cut(s, box(30, -47.2, 16.3, 11.82, 62, 47.0))
    s = cut(s, box(25, -55, 20, 16.85, 9, 44.0))
    for y, lo in [(-16, 62.35), (16, 62.35), (49, 65.15)]:
        s = fuse(s, xcyl(4.2, lo, 74.0, y, 1))
        s = cut(s, xcyl(1.73, lo - 0.3, 76, y, 1))
        s = cut(s, xcyl(2.99, 72.85, 76, y, 1))
    # rearwards vent grid, open slots, radius 1.15
    for i in range(6):
        yy = 13 + i * 6
        slot = tile(74, yy, 16, 8, 2.3, 11)
        for z in (10.5, 21.5):
            slot = fuse(slot, xcyl(1.15, 70, 78, yy, z))
        s = cut(s, slot)
    # light-pipe recess
    s = cut(s, box(44.8, -51, 15.0, 22, 4.5, 3.25))
    return clean(s)


def header():
    s = tile(0, 61.5, 25.5, 76.6, 32, 11)
    s = fillet(s, 2.25, lambda x, y, z: y < 77.49)
    s = cut(s, box(-35, 47.7, 16, 70, 26.8, 12.8))
    s = cut(s, box(-21.0, 45.0, 23.4, 42.0, 3.0, 3.35))
    # Through screws into tapped spine; bosses integral with top cover
    for x in [-28, 28]:
        s = fuse(s, ycyl(3.5, 47, 75.4, x, 25.65))
        s = cut(s, ycyl(1.75, 45, 78.1, x, 25.65))
        s = cut(s, ycyl(2.8, 44, 47.5, x, 25.65))
    return clean(s)


def rear():
    # two bent-shell return lips leave top and lower rear-fastener windows.
    s = box(-236.5, 86, -51.5, 473, 36, 84)
    s = fillet(s, 4.8, lambda x, y, z: y > 86.01)
    s = cut(s, box(-233.8, 85, -48.9, 467.6, 34.5, 78.8))
    # rear rails / six pairs of post access windows
    for b in BAYS:
        for dx in [-32, 32]:
            for z in [-38, 22]:
                s = cut(s, ycyl(7.35, 84, 123, b + dx, z))
        # service slot for signal and motor supply
        s = cut(s, box(b - 18, 118, -29, 36, 5, 12))
    # rear attachment to the four datum standoffs
    for x in [-223, 223]:
        for z in [-42, 21]:
            s = fuse(s, ycyl(5.2, 86.1, 120, x, z))
            s = cut(s, ycyl(1.8, 85, 124, x, z))
            s = cut(s, ycyl(3.0, 119.4, 124, x, z))
    return clean(s)


def covers():
    p = []

    def a(name, s, c="pearl", m="PA", note=""):
        p.append(model_item(name, check(s, name), "fixed", c, m, 1, note))

    r = cheek()
    for k, letter in [(1, "R"), (-1, "L")]:
        a("S01_Cheek" + letter, mirror(r, k), note="Gate shroud with cable relief")
        a(
            "S02_Light" + letter,
            mirror(box(44.96, -49.1, 15.14, 21.68, 2.45, 2.97), k),
            "lightbar",
            "POM",
            "Bay indicator",
        )
        # flush screw-head facsimiles
        for j, (y, lo) in enumerate([(-16, 62.45), (16, 62.45), (49, 65.25)]):
            pin = fuse(xcyl(1.48, lo, 73.2, y, 1), xcyl(2.70, 72.9, 74.9, y, 1))
            pin = cut(pin, ycyl(0.6, y - 3, y + 3, 74.8, 1))
            a(
                "m3_" + letter + str(j),
                mirror(pin, k),
                "graph",
                "steel",
                "M3 low profile, grip length only",
            )
    a("S03_Bridge", header(), note="Upper bridge")
    a(
        "S04_BridgeLens",
        box(-20.90, 45.37, 23.52, 41.8, 2.07, 3.12),
        "glass",
        "POM",
        "Status window",
    )
    return p


def run():
    SHELL.mkdir(exist_ok=True, parents=True)
    p = covers()
    sd = rear()
    check(sd, "S05")
    write_parts(p, SHELL / "parts")
    save(SHELL / "parts/S05_AftPanel", sd)
    d = cassette()
    b = spine()
    result = {}
    # Stage checks intentionally avoid recomputing existing inner contacts.
    for label, ll, go in [
        ("park", False, False),
        ("travel", True, True),
        ("lock", True, False),
    ]:
        test = at(d, ll, go) | shapes(p) | {"D00": b, "S05": sd}
        checkme = set(shapes(p)) | {"S05"}
        result[label] = pair_check(
            test, lambda a, b: a not in checkme and b not in checkme
        )
        print(label, result[label], flush=True)
    (RES / "trim.json").write_text(json.dumps(result, indent=2))
    (VIEW / "trim.json").write_text(
        json.dumps(
            obj_parts(p + [model_item("S05_AftPanel", sd, "back", "pearl", "PA")]),
            separators=(",", ":"),
        )
    )
    with (RES / "trim_bom.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "group", "material", "qty", "cm3", "g", "notes"])
        for q in p:
            q["qty"] = 3
            w.writerow(row(q))
        w.writerow(
            row(
                model_item(
                    "S05_AftPanel", sd, "back", "pearl", "PA", 1, "Rear service cover"
                )
            )
        )
    write_step(
        SHELL / "Cabin.step",
        [sd, b] + [offset(v, x) for x in BAYS for v in (at(d) | shapes(p)).values()],
    )
    write_step(
        SHELL / "SkinOnly.step",
        [sd] + [offset(v, x) for x in BAYS for v in shapes(p).values()],
    )
    assert not any(t["overlap"] for t in result.values())


if __name__ == "__main__":
    run()
