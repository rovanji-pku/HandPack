"""HP14 interface contract and executable safety supervisor, no real I/O.
Follows simulated mechanics at 5 ms sample intervals. Cable coding is a design choice.
This is never a command to a robot or a replacement for a safety-rated controller.
"""

from .geometry import *
import csv, json, math
from dataclasses import dataclass, replace

ALL = ("A", "B", "C")
# Per-hand replaceable, passive D-keyed harness. NO hot live insertion.
TOOLS_E = {
    "A": dict(
        model="PiPER 2F + stock flange",
        adapter="PiPER_2F",
        code=1000,
        volts=24.0,
        sample_A=2.0,
        profile="AGX_CAN",
        pairs=["CAN_H / CAN_L", "CAN_REF / NC", "NC / NC", "NC / NC"],
        routing="Supplier hand controller required if raw gripper is not a documented CAN node. Verify actual power and pinout.",
    ),
    "B": dict(
        model="Unitree Dex3-1 R",
        adapter="Dex3_1_R",
        code=3300,
        volts=26.0,
        sample_A=10.0,
        profile="USB2",
        pairs=["USB D+ / D-", "VBUS 5V / USB_GND", "NC / NC", "NC / NC"],
        routing="USB2 through the original controller and a switched USB host. Do not tie USB VBUS to motor power. Design bus 26 V for the 24 to 58 V variant only.",
    ),
    "C": dict(
        model="Sharpa Wave W01 R",
        adapter="Wave_W01_R",
        code=10000,
        volts=24.0,
        sample_A=4.0,
        profile="1000BASE_T",
        pairs=[
            "BI_DA+ / BI_DA-",
            "BI_DB+ / BI_DB-",
            "BI_DC+ / BI_DC-",
            "BI_DD+ / BI_DD-",
        ],
        routing="Four matched pairs, use factory W01 cable and a validated 1 Gb/s insert. Peak current requires OEM verification.",
    ),
}


@dataclass
class Feedback:
    tool: str
    code_voltage: float
    driver: str
    locked: bool = True
    angle: float = 30.0
    bolt_mm: float = 0.0
    seat_mm: float = 0.68
    rated: bool = False
    isolated: bool = True
    tool_clear: bool = True
    oc: bool = False
    enabled: bool = True
    estop: bool = False
    watchdog: bool = True
    contact_ok: bool = True
    bus_v: float = 0.0
    amps: float = 0.0
    brakes: bool = True
    parked: bool = False
    motion_idle: bool = True


def adc(R):
    return 3.3 * R / (4700.0 + R)


def decode(v):
    if not (0.06 < v < 3.24):
        return None
    r = v * 4700 / (3.3 - v)
    return next((k for k, t in TOOLS_E.items() if abs(r / t["code"] - 1) < 0.085), None)


def healthy(x):
    return bool(
        x.watchdog
        and not x.estop
        and x.contact_ok
        and not x.oc
        and x.brakes
        and x.locked
        and abs(x.angle - 30) < 1.15
        and -0.15 <= x.bolt_mm < 0.40
        and 0.46 <= x.seat_mm <= 0.98
        and x.tool in TOOLS_E
        and decode(x.code_voltage) == x.tool
        and TOOLS_E[x.tool]["profile"] == x.driver
        and x.rated
    )


def may_unlock(x):
    # Absolute residual current/voltage checks refer to the tool connector, isolated host side.
    return (
        x.motion_idle
        and x.isolated
        and x.parked
        and x.brakes
        and abs(x.bus_v) < 1
        and abs(x.amps) < 0.05
        and not x.enabled
        and x.watchdog
        and not x.estop
    )


class Supervisor:
    def __init__(self):
        self.state = "COLD"
        self.stable = 0
        self.key = None
        self.history = []
        self.since = 0

    def sample(self, x, ms):
        old = self.state
        if (
            not x.enabled
            or not x.tool_clear
            or not healthy(x)
            or (self.key is not None and self.key != x.tool)
        ):
            self.state = "COLD"
            self.key = None
            self.stable = 0
        elif self.state == "COLD":
            self.key = x.tool
            if abs(x.bus_v) < 1.0 and x.isolated:
                self.stable += 1
                if self.stable >= 6:
                    self.state = "CHECK"
                    self.since = ms
            else:
                self.stable = 0
        elif self.state == "CHECK":
            if not x.isolated or abs(x.bus_v) >= 1.0:
                self.state = "INHIBIT"
            elif ms - self.since >= 15:
                self.state = "PRECHARGE"
                self.since = ms
        elif self.state == "PRECHARGE":
            ref = TOOLS_E[self.key]["volts"]
            if x.bus_v > ref * 1.04 or ms - self.since > 170:
                self.state = "INHIBIT"
            elif x.bus_v > 0.95 * ref:
                self.state = "RUN"
        elif self.state == "RUN" and not (
            0.93 * TOOLS_E[self.key]["volts"]
            < x.bus_v
            < 1.045 * TOOLS_E[self.key]["volts"]
        ):
            self.state = "INHIBIT"
        if old != self.state:
            self.history.append([round(ms, 1), self.state, self.key])
        return self.state


def build():
    out = RES / "power"
    out.mkdir(exist_ok=True)
    (out / "profiles.json").write_text(json.dumps(TOOLS_E, indent=2))
    with (out / "harness.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Slot", "X_mm", "Y_mm", "A", "B", "C"])
        for r in csv.DictReader(open(RES / "contacts.csv", encoding="utf-8-sig")):
            i = int(r["ID"][1:])
            if i < 4 or i > 11:
                z = [r["signal"]] * 3
            else:
                z = [
                    v["pairs"][(i - 4) // 2].split(" / ")[i % 2]
                    for v in TOOLS_E.values()
                ]
            w.writerow([r["ID"], r["X"], r["Y"], *z])
    rows = list(csv.DictReader(open(RES / "physics/demo_force.csv")))
    drive = list(csv.DictReader(open(RES / "physics/demo_drive.csv")))
    sup = Supervisor()
    v = 0.0
    C = 0.00047
    R = 22.0
    power = []
    tests = []
    states = {i: 0 for i in TOOLS_E}
    cold = []
    last = ""
    for r, d in zip(rows, drive, strict=True):
        assert r["t"] == d["t"]
        k = r["id"]
        cfg = TOOLS_E[k]
        t = float(r["t"])
        a = float(d["angle_deg"])
        dep = float(d["bolt_mm"])
        hold = r["phase"] in ("lift", "free_hold", "lower")
        isoh = sup.state not in ("PRECHARGE", "RUN")
        # in-silico control exercise only. "rated" represents a test fixture, NOT physical validation.
        x = Feedback(
            k,
            adc(cfg["code"]),
            cfg["profile"],
            angle=a,
            bolt_mm=dep,
            seat_mm=float(r["probe_mm"]),
            rated=True,
            enabled=hold,
            isolated=isoh,
            bus_v=v,
            tool_clear=hold,
        )
        state = sup.sample(x, t * 1000)
        source = cfg["volts"] if state in ("PRECHARGE", "RUN") else 0
        v = (
            source + (v - source) * math.exp(-0.005 / (R * C))
            if state != "RUN"
            else float(source)
        )
        if state == "RUN":
            states[k] += 1
        if r["phase"] == "pin_out":
            cold.append(may_unlock(replace(x, enabled=False, parked=True)))
        if state == "RUN":
            assert healthy(x) and hold
        power.append(
            [
                t,
                k,
                r["phase"],
                state,
                round(v, 4),
                round(x.seat_mm, 4),
                round(a, 4),
                dep,
            ]
        )
    assert all(cold) and cold and min(states.values()) >= 80, (states, cold[:1])
    for k in ALL:
        cfg = TOOLS_E[k]
        for R0 in [0.98, 1, 1.02]:
            for Rpull in [0.99, 1.01]:
                for noise in [-0.008, 0.008]:
                    sensed = (
                        3.3 * cfg["code"] * R0 / (4700 * Rpull + cfg["code"] * R0)
                        + noise
                    )
                    assert decode(sensed) == k
        x = Feedback(k, adc(cfg["code"]), cfg["profile"], rated=True)
        for case, arg in [
            ("unverified", dict(rated=False)),
            ("open_id", dict(code_voltage=3.3)),
            ("short_id", dict(code_voltage=0)),
            (
                "wrong_id",
                dict(code_voltage=adc(TOOLS_E[ALL[(ALL.index(k) + 1) % 3]]["code"])),
            ),
            ("wrong_driver", dict(driver="mismatch")),
            ("half_turn", dict(angle=16)),
            ("bolt_block", dict(bolt_mm=2.0)),
            ("no_seat", dict(seat_mm=0.13)),
            ("stop", dict(estop=True)),
            ("linkloss", dict(watchdog=False)),
            ("overcurrent", dict(oc=True)),
            ("one_broken_pin", dict(contact_ok=False)),
            ("not_locked", dict(locked=False)),
            ("brake", dict(brakes=False)),
        ]:
            y = replace(x, **arg)
            sw = Supervisor()
            sw.state = "RUN"
            sw.key = k
            assert sw.sample(y, 5) == "COLD"
            tests.append([k, case, True])
        parked = replace(x, enabled=False, parked=True)
        for case, y in [
            ("residual_voltage", replace(parked, bus_v=2)),
            ("residual_current", replace(parked, amps=0.12)),
            ("not_parked", replace(parked, parked=False)),
            ("main_contactor_closed", replace(parked, isolated=False)),
        ]:
            assert not may_unlock(y)
            tests.append([k, case, True])
    with open(out / "sequence.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "t",
                "tool",
                "mechanics",
                "state",
                "V_RC",
                "probe_mm",
                "collar_deg",
                "bolt_mm",
            ]
        )
        w.writerows(power)
    # 24/26V harness electrical budget. Each polarity has two spring contacts in parallel.
    loss = []
    for k, c in TOOLS_E.items():
        I = c["sample_A"]
        Rpar = 0.010 * 0.015 / (0.010 + 0.015)
        Rwire = 0.0333 * 0.40
        loss.append(
            dict(
                tool=k,
                V=c["volts"],
                I_example=I,
                highest_pin_A=round(0.6 * I, 3),
                drop_V=round(I * (2 * Rpar + Rwire), 4),
                contacts_W=round(I**2 * 2 * Rpar, 4),
                wire_W=round(I**2 * Rwire, 4),
                id_V=round(adc(c["code"]), 4),
                precharge_peak_A=round(c["volts"] / 22, 4),
                one_charge_J=round(0.5 * C * c["volts"] ** 2, 4),
            )
        )
    summary = dict(
        RC_seconds=R * C,
        off_to_under_1_V_ms=1000 * R * C * math.log(26.0),
        code_corner_cases=36,
        states=states,
        cold_unlock_samples=len(cold),
        tests=tests,
        history=sup.history,
        loss=loss,
    )
    (out / "verification.json").write_text(json.dumps(summary, indent=1))
    print(states, len(tests), sup.history)


if __name__ == "__main__":
    build()
