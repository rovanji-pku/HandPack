"""Independent solid-intersection gauges and tolerance allocation. No trusted rating implied."""

from .coupler import *


def main():
    a = readstep(CORE / "parts/W01_wrist.step")
    b = readstep(CORE / "parts/T01_hub.step")
    rows = []
    for dz, ang in [
        (6.4, 0),
        (2.5, 0),
        (2, 0),
        (1.35, 0),
        (0.7, 0),
        (0.4, 0),
        (0.05, 0),
        (0, 0),
        (0, 0.05),
        (0, -0.05),
        (0, 0.06),
        (0, -0.06),
        (0, 0.12),
        (0, -0.12),
        (0, 180),
        (0.70, 180),
    ]:
        inter = volume(common(offset(rot(a, ang), 0, 0, dz), b))
        rows.append([dz, ang, inter])
        print("gauge", dz, ang, inter, flush=True)
        if abs(ang) <= 0.05:
            assert inter < 1e-6
        if abs(ang) >= 0.06:
            assert inter > 1.0e-6
    with (RES / "brep_fit.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["gap_mm", "yaw_deg", "overlap_mm3"])
        w.writerows(rows)
    # Effective gap allocation in final ground state, referenced to face and pilot centres.
    # Only display the nominal and the guaranteed envelope for an uncocked, centered insertion.
    out = []
    import itertools

    for dw, ds, ew, et in itertools.product(
        (-0.004, 0.004), (-0.004, 0.004), (-0.003, 0.003), (-0.003, 0.003)
    ):
        n = KEY_HALF + dw / 2
        d = KEY_HALF + KEY_CLEAR + ds / 2
        shift = ew - et
        out.append([2 * n, 2 * d, ew, et, d - n - shift, d - n + shift])
    assert (
        min(min(u[-2:]) for u in out) > 0.0099999
        and max(max(u[-2:]) for u in out) < 0.0300001
    )
    with (RES / "flank_budget.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "key_width",
                "slot_width",
                "male_tangential",
                "female_tangential",
                "gap1",
                "gap2",
            ]
        )
        w.writerows(out)
    span = 2 * math.degrees(
        math.asin((KEY_HALF + KEY_CLEAR) / math.hypot(KEY_R1, KEY_HALF))
        - math.atan2(KEY_HALF, KEY_R1)
    )
    # Back pin section. Allow for the radial relief and a chamfer at each end.
    r = 1.498
    x = 1.24
    area = 2 * (x * math.sqrt(r * r - x * x) + r * r * math.asin(x / r))
    reaction = 16000 / DRIVE_R
    summary = dict(
        shaft_clear=0.07,
        nominal_angular_deadband_deg=span,
        friction_excluded=True,
        tangential_allowance_per_flank=[0.010, 0.030],
        straight_face_mm=K_HEIGHT - K_CHAMFER - K_TIP_LEAD,
        blind_bottom_mm=K_BOTTOM,
        one_pin_N=reaction,
        diamond_area_mm2=area,
        one_dowel_shear_MPa=reaction / area,
        one_H_dowel_bearing_MPa=reaction / (2 * x * 3.23),
        PCD72_pins_shear_MPa=16000 / (36 * area),
        width_final_tolerance_mm=0.004,
        centreline_mm=0.003,
    )
    (RES / "geometry_budget.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
