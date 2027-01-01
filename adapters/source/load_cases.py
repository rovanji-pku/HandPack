"""Static loads at the arm mounting face. This computes demand, not strength."""

from assembly import *
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
import numpy as np

G = 9.80665
TOOL_KG = 3.0
COM = np.array([0.0, 0.0, -200.0])


def terms(items):
    total = np.zeros(4)
    for q in items:
        if q["group"] == "signal" or q["mat"] == "envelope":
            continue
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(q["shape"], props)
        kg = abs(props.Mass()) * DENSITY[q["mat"]] * 1.0e-6 * q.get("qty", 1)
        total += kg * np.array([1, *props.CentreOfMass().Coord()])
    return total


def main():
    vals = {
        k: terms(sub(k))
        for k in REGISTRY
        if family(k)["style"] not in ["gauge", "housing"]
    }
    common = terms(core())
    options = {k: terms([opts(k)]) for k in ["S63", "R50"]}
    rows = []
    for a in [k for k in vals if k.startswith("A")]:
        for t in [k for k in vals if k.startswith("T")]:
            for height in ["", "R50"] if a == "A50" else [""]:
                for ring in ["", "S63"] if t == "T50" else [""]:
                    fixed = vals[a] + vals[t] + common
                    for k in [height, ring]:
                        if k:
                            fixed += options[k]
                    pos = plane_z(family(a)) + (52 if height else 0)
                    first = (
                        fixed[1:]
                        + TOOL_KG * COM
                        - (fixed[0] + TOOL_KG) * np.array([0.0, 0.0, pos])
                    )
                    for i, k in enumerate("XYZ"):
                        for sign in [1, -1]:
                            acc = sign * G * np.eye(3)[i]
                            force = (fixed[0] + TOOL_KG) * acc
                            moment = np.cross(first * 0.001, acc)
                            rows.append(
                                [
                                    a,
                                    t,
                                    height,
                                    ring,
                                    k + ("+" if sign == 1 else "-"),
                                    *np.round(
                                        [pos, fixed[0], TOOL_KG, *force, *moment], 6
                                    ),
                                ]
                            )
    with (RES / "static_demand.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "arm",
                "tool",
                "arm_option",
                "tool_option",
                "gravity",
                "arm_face_z_mm",
                "modeled_hardware_kg",
                "load_kg",
                "Fx_N",
                "Fy_N",
                "Fz_N",
                "Mx_Nm",
                "My_Nm",
                "Mz_Nm",
            ]
        )
        w.writerows(rows)
    assert all(
        np.allclose(np.array(a[-6:]), -np.array(b[-6:]))
        for a, b in zip(rows[::2], rows[1::2])
    )
    print(len(rows), "signed gravity cases")


if __name__ == "__main__":
    main()
