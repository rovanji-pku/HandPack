"""Build connection schedules, cross-reference OEM terminal designations and static power checks.
This is a harness design register. It is not an electrical schematic or PCB netlist.
"""

import csv, json, math, itertools
from pathlib import Path
from .hplink import IDS, identify, AXES
from .interlocks import CAP

ROOT = Path(__file__).resolve().parents[1] / "build"
for _folder in ("results", "design"):
    (ROOT / _folder).mkdir(parents=True, exist_ok=True)
OUT = ROOT / "design"


def write(path, names, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(names)
        w.writerows(rows)


def loom():
    pads = {
        p["ID"]: p
        for p in csv.DictReader(
            (ROOT.parent / "evidence/contacts.csv").open(encoding="utf-8-sig")
        )
    }
    # Terminal order per T568B. The two half-flanges share frame coordinates.
    RJ = [1, 2, 3, 6, 4, 5, 7, 8]
    PHY = [74, 73, 78, 80, 79, 81, 84, 85]
    colours = [
        "white/orange",
        "orange",
        "white/green",
        "green",
        "blue",
        "white/blue",
        "white/brown",
        "brown",
    ]
    base = {
        1: (
            "P",
            "P+",
            "red 2.50 mm2 split A",
            "+26_A",
            "branch sense -> protected input",
        ),
        3: (
            "P",
            "P+",
            "red 2.50 mm2 split B",
            "+26_B",
            "branch sense -> protected input",
        ),
        12: ("P", "P-", "black 2.50 mm2 split A", "0_A", "return sense -> power star"),
        14: ("P", "P-", "black 2.50 mm2 split B", "0_B", "return sense -> power star"),
        2: ("P", "pilot+", "white 0.14 mm2", "ID+", "floating R-ID P2 to P13 only"),
        13: ("P", "pilot-", "grey 0.14 mm2", "ID-", "floating R-ID P2 to P13 only"),
    }
    for j in range(8):
        sig = "ABCD"[j // 2] + ("+" if j % 2 == 0 else "-")
        base[j + 4] = (
            "N",
            "8P8C." + str(RJ[j]),
            colours[j],
            "BI_D" + sig,
            "line -> M0 magnetics -> UCM P2-" + str(PHY[j]),
        )
    rows = []
    for i in range(1, 15):
        k = "P" + str(i)
        v = pads[k]
        rows.append((k, v["X"], v["Y"], float(v["radius"]) * 2, *base[i]))
    assert sorted(base) == list(range(1, 15)) and sorted(RJ) == list(range(1, 9))
    write(
        OUT / "trunk.csv",
        [
            "contact",
            "x_mm",
            "y_mm",
            "barrel_OD_mm",
            "jacket",
            "controller",
            "core",
            "net",
            "tool termination",
        ],
        rows,
    )
    local = []
    sig = []

    def put(k, from_, to, net, action, ref):
        local.append([k, from_, to, net, action, ref])

    for pin, line in enumerate(
        (
            "RS485_A yellow",
            "RS485_B white",
            "DIO1 red",
            "DIO2 black",
            "GND green",
            "0/12/24 V blue",
        ),
        1,
    ):
        put(
            "M",
            "RM wrist " + str(pin),
            "NC",
            line,
            "Keep OEM cap. No external backfeed",
            "RM-I/O",
        )
    for n, signal in [
        ("large upper", "+24_REG"),
        ("large lower", "0_GRIP"),
        ("small left", "CANH"),
        ("small right", "CANL"),
    ]:
        a = {
            "+24_REG": "A regulator OUT+",
            "0_GRIP": "A regulator RTN",
            "CANH": "ISO1042DWV.7",
            "CANL": "ISO1042DWV.6",
        }
        put(
            "A",
            a[signal],
            "J6 equivalent " + n,
            signal,
            "replicate OEM J6 keyed face to stock cable. Check continuity first",
            "AGX-M/AGX-F",
        )
    for pos, net in [("upper", "PWR+"), ("lower", "PWR-")]:
        put(
            "B",
            "B switched output " + net,
            "OEM power pigtail " + pos,
            net,
            "use OEM lead; labels per drawing",
            "UT-P",
        )
    for i, net in enumerate(["5V", "D-", "D+", "GND"], 1):
        put(
            "B",
            "OEM isolation DEVICE " + net,
            "OEM USB harness row " + str(i) + " from top",
            net,
            "short OEM USB lead with restored pair geometry and strain relief",
            "UT-U",
        )
    for pin, fr, net in [
        (1, "TPS2553DBV.6", "5V"),
        (2, "UCM P1-5", "D-"),
        (3, "UCM P1-3", "D+"),
        (4, "USB_H_GND", "GND"),
    ]:
        put(
            "B",
            fr,
            "OEM isolator HOST USB2 " + net,
            net,
            "USB-A logical " + str(pin) + " if fitted; verify actual plug",
            "UT-I",
        )
    for pin in [1, 2, 8, 9]:
        net = "W+" if pin < 3 else "W-"
        put(
            "C",
            "C protected output " + net,
            "W01 external " + str(pin),
            net,
            "connect both same-polarity wires; one power source",
            "SW61",
        )
    WAVE = [10, 12, 7, 6, 5, 4, 11, 3]
    MDIPHY = [1, 2, 4, 5, 7, 8, 10, 11]
    for i, (p, q) in enumerate(zip(WAVE, MDIPHY)):
        net = "MDI" + str(i // 2) + ("_P" if i % 2 == 0 else "_N")
        put(
            "C",
            "DP83867IR VQFN48." + str(q) + " -> M1 magnetics",
            "W01 external " + str(p),
            net,
            "OEM wrist lead only. Confirm continuity and magnetics on custom termination",
            "SW61/TI-DP",
        )
    assert len({x[2] for x in local if x[0] == "C"}) == 12
    write(
        OUT / "native_harness.csv",
        ["module", "from", "to", "net", "condition", "reference"],
        local,
    )

    def conn(k, x, y, s, note):
        sig.append([k, x, y, s, note])

    for i, p in enumerate(PHY):
        conn(
            "all",
            "UCM E P2-" + str(p),
            "isolating magnetics M0 to HP P" + str(i + 4),
            "ETH0_MDI" + str(i // 2) + ("P" if i % 2 == 0 else "N"),
            "100 ohm balanced; no PoE",
        )
    for x, y, s in [
        ("P1-53", 2, "CAN1_TX"),
        ("P1-51", 3, "CAN1_RX"),
        ("3V3", 1, "VCC1"),
        ("DGND", 4, "GND1"),
        ("CAN isolated 5V", 8, "VCC2"),
        ("CAN isolated GND", 5, "GND2"),
    ]:
        conn(
            "A",
            "UCM " + x if x.startswith("P") else x,
            "ISO1042 DWV8." + str(y),
            s,
            "VCC1 follows 3.3 V IO rail. VCC2 side referenced to GRIP return",
        )
    conn(
        "A",
        "ISO1042.5",
        "0_GRIP",
        "CAN_REF",
        "tie at device return; separately isolate logic power if galvanic separation needed",
    )
    for x, y, s in [
        ("5V_HOST", 1, "VBUS supply"),
        ("DGND", 2, "GND"),
        ("USB_EN", 3, "EN active high"),
        ("FAULT_N", 4, "open drain to logic"),
        ("R_ILIM", 5, "select by module load"),
        ("VBUS_HOST", 6, "switched 5 V"),
    ]:
        conn("B", x, "TPS2553 DBV6." + str(y), s, "no backfeed to processor")
    conn(
        "B",
        "VBUS_HOST",
        "UCM P1-1",
        "USB2_VBUS_DET",
        "sense only, condition per carrier reference",
    )
    for p, q, n in [
        (41, 33, "RD0"),
        (43, 34, "RD1"),
        (45, 35, "RD2"),
        (47, 36, "RD3"),
        (53, 38, "RX_CTL"),
        (55, 32, "RXC"),
        (59, 28, "TD0"),
        (61, 27, "TD1"),
        (63, 26, "TD2"),
        (65, 25, "TD3"),
        (67, 37, "TX_CTL"),
        (69, 29, "TXC"),
        (68, 16, "MDC"),
        (70, 17, "MDIO"),
    ]:
        conn(
            "C",
            "UCM P2-" + str(p),
            "DP83867IR VQFN48." + str(q),
            "ENET1_" + n,
            "rev 1.1 target. TD0 via P2-59 only, leave P2-60 free. Check straps and MDIO levels",
        )
    conn(
        "C",
        "25 MHz reference",
        "DP83867IR VQFN48.15",
        "XI",
        "clock circuit per datasheet",
    )
    conn(
        "C",
        "supervised PHY reset",
        "DP83867IR VQFN48.43",
        "RESET_N",
        "hold until rails and clock stable",
    )
    conn("C", "11 kohm 1% to GND", "DP83867IR VQFN48.12", "RBIAS", "external bias")
    write(
        OUT / "transceivers.csv",
        ["variant", "endpoint_1", "endpoint_2", "signal", "constraint"],
        sig,
    )
    write(
        OUT / "joint_order.csv",
        ["type", "index", "axis", "unit"],
        [
            (k, i, x, "m" if k == "A" else "rad")
            for k in IDS
            for i, x in enumerate(AXES[k])
        ],
    )
    write(
        OUT / "device_ports.csv",
        ["type", "datum", "x_mm", "y_mm", "z_mm", "direction", "status"],
        [
            [
                "M",
                "M01 P cable jacket centre",
                -4.28,
                -38.5,
                14.0,
                "-Y",
                "preformed M08 termination",
            ],
            [
                "M",
                "M01 N cable jacket centre",
                4.43,
                -38.5,
                14.0,
                "-Y",
                "preformed M08 termination",
            ],
            ["A", "H01 stepped exit", -39.0, 0, -24.9, "-X", "below rail and shroud"],
            [
                "A",
                "AGX elbow reaches towards flange",
                -29.10,
                0,
                -42.75,
                "+X",
                "estimate from visual mesh. Adjustable plug needed",
            ],
            ["B", "H01 rear exit", 0, 35.05, -18.825, "+Y", "short harness in saddle"],
            [
                "B",
                "palm cable window centre",
                0,
                0,
                -29,
                "+Z",
                "nominal route only. No OEM cable datum",
            ],
            [
                "B",
                "isolator clearance centre",
                0,
                41.65,
                -16.35,
                "+Y",
                "30 x 12 x 9 geometry budget including terminals. Measure first.",
            ],
            ["C", "H01 front exit", 0, -39, -19.625, "-Y", "design"],
            [
                "C",
                "W01 wrist plug nose",
                0,
                -18.94,
                -41.50,
                "+Y",
                "estimate from visual mesh. Verify OEM plug and insertion depth",
            ],
        ],
    )


def electrical():
    out = []
    events = []
    # Bounding hot copper loop at 70 C, 3% strand length allowance.
    wire = 2 * 3 * 0.0175 * (1 + 0.00393 * (70 - 20)) * 1.03 / 2.5
    # Ohm, positive and return summed. 8 mOhm per contact at end of service.
    # Two parallel on each side. No credit for the cable shield.
    paired = 0.008
    main = 0.012
    fanout = 0.010
    local = 0.018
    trunk = wire + paired + main + fanout
    vs = 25.74
    for k, load, desc in [
        ("A", 50, "24V regulated peak"),
        ("B", 10, "10A maximum"),
        ("C", 100, "average"),
        ("C", 180, "10ms peak"),
    ]:
        cap = CAP[k]
        # Upper feed at cap is conservative for estimating V and resulting constant-power current.
        vbus = vs - trunk * cap
        vo = 24.0 if k == "A" else vbus - local * cap
        i = 10 if k == "B" else load / vo
        supply = (load / 0.88 / vbus if k == "A" else i) + 1.0
        assert (
            supply <= cap and vo >= dict(A=23.76, B=24.0, C=18.0)[k] and vbus >= 24.35
        )
        out.append(
            [
                k,
                desc,
                cap,
                round(supply, 4),
                round(vbus, 4),
                round(vo, 4),
                round(i, 4),
                round(cap * cap * wire, 4),
                round(cap * cap * paired, 4),
                round(cap * 2 / 3, 4),
                round(cap * cap * (main + fanout + local), 4),
            ]
        )
    write(
        OUT / "power.csv",
        [
            "model",
            "condition",
            "feed_ceiling_A",
            "bounded_feed_A",
            "min_bus_V",
            "min_port_V_or_setpoint",
            "native_A",
            "cable_W_at_ceiling",
            "4_contacts_W_at_ceiling",
            "worst_leg_A_at_2to1",
            "other_series_W_at_ceiling",
        ],
        out,
    )
    for resist in [4, 6, 8, 12, 20, float("inf")]:
        for second in [4, 8, 12]:
            g = 0 if math.isinf(resist) else 1 / resist
            j = 11 * g / (g + 1 / second)
            l = 11 - j
            events.append(
                [
                    resist,
                    second,
                    round(j, 4),
                    round(l, 4),
                    round(11 / (g + 1 / second), 3),
                    round(11**2 / (g + 1 / second) / 1000, 4),
                    (
                        "REJECT"
                        if max(j, l) > 7.5 or max(resist, second) > 8
                        else "in budget"
                    ),
                ]
            )
    write(
        ROOT / "results/sharing.csv",
        [
            "R1_mohm",
            "R2_mohm",
            "I1_A",
            "I2_A",
            "drop_mV",
            "loss_W_one_polarity",
            "target",
        ],
        events,
    )
    # 4.70k pull-up ratiometric ADC. +/-1% ID, +/-1% Rref, +/-12 counts full-scale and up to 2 ohms lead loop.
    adc = []
    for k, R in list(IDS.items()) + [
        ("old-1", 1000),
        ("old-2", 3300),
        ("old-3", 10000),
    ]:
        for e, bias, lead, delta in itertools.product(
            [0.99, 1.01], [0.99, 1.01], [0.0, 2.0], [-12, 12]
        ):
            rd = R * e + lead
            cnt = round(4095 * rd / (rd + 4700 * bias)) + delta
            re = 4700 * cnt / (4095 - cnt)
            tag = identify(re)
            assert tag == (k if k in IDS else None)
            adc.append([k, R, e, bias, lead, delta, cnt, round(re, 3), tag or "REJECT"])
    write(
        ROOT / "results/id_corners.csv",
        [
            "module",
            "R_nominal",
            "R_factor",
            "pullup_factor",
            "lead_ohm",
            "error_count",
            "code",
            "R_est",
            "result",
        ],
        adc,
    )
    cap = 0.00220
    # Pre-charge model is an example. DC/DC EN remains low while the branch charges.
    detail = {
        "line_length_m": 3,
        "power_mm2": 2.5,
        "wire_loop_ohm": wire,
        "loop_before_local_ohm": trunk,
        "hot_single_contact_mohm_max": 8,
        "trip_branch_A": 7.5,
        "pair_spread_ratio_max": 2,
        "precharge_ohm": 33,
        "example_bus_cap_F": cap,
        "max_inrush_A": 26.26 / 33,
        "time_to_0p6V_delta_ms": 1000 * 33 * cap * math.log(26.26 / 0.6),
        "discharge_ohm": 47,
        "discharge_to_1V_ms": 1000 * 47 * cap * math.log(26.26),
        "stored_J": 0.5 * cap * 26.26**2,
        "discharge_initial_W": 26.26**2 / 47,
        "A_converter_loss_at_88pct_W": 50 / 0.88 - 50,
        "B_storage_turns": 0,
        "B_short_harness": "trim after measuring real connectors; retain the OEM isolator",
    }
    (ROOT / "results/power_budget.json").write_text(json.dumps(detail, indent=2))
    return out


if __name__ == "__main__":
    loom()
    for r in electrical():
        print(r)
