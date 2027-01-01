"""Sequence integration experiment. Actual MuJoCo seat / stroke / latch data gate an
illustrative supply and a simulated OEM acknowledgement. No field device is contacted.
This separated trace has its own time axis and is never substituted into the mechanical movie.
"""

from .simulate import Rig, Trial, OUT
from .interlocks import Monitor, Input, IDS, NATIVE, MODELS
from .loopback import fixtures
from .hplink import Adapter, pack, unpack, request
from .geometry import TOOLS
import math, csv, json, sys


class Station(Rig):
    def __init__(self, k, fault=None):
        self.mon = None
        self.telemetry = []
        self.dem = None
        self.orderly = False
        self.failure = fault
        self.control = None
        self.reading = fixtures()[k]
        self.seq = 0
        super().__init__((k,), Trial(0.60, -0.25, 0.32, -0.12, 0.60))

    def poll(self):
        k = self.current
        t = round(self.d.time * 1000)
        if self.mon.last == t:
            return
        state = self.mon.state
        a = t - self.mon.entered
        V = I = Vo = 0.0
        ack = False
        closed = state in ("BOOT", "PROVE", "READY", "STOP", "LOCAL_BLEED")
        hand = state in ("PROVE", "READY", "STOP")
        if state == "PRE":
            V = 26.0 * (1.0 - math.exp(-a / 72.6))
            I = 26.0 / 33.0 * math.exp(-a / 72.6)
        if closed:
            V = 25.7
            I = 0.33
            ack = state != "BOOT" or a >= 1500
        if hand:
            Vo = 24.0 if k == "A" else 25.4
            I = 0.8
        if state == "LOCAL_BLEED":
            Vo = 25.5 * math.exp(-a / 115.0)
        if state == "DRAIN":
            V = 25.7 * math.exp(-a / 103.4)
        comp = self.get("compress") * 1000
        op = IDS[k]
        injected = False
        if self.failure == "wrong_id" and state == "BOOT":
            op = 1000
            injected = True
        if self.failure == "no_voltage_decay" and state == "DRAIN":
            V = 2.0
            injected = True
        if self.failure == "lost_heartbeat" and state == "PROVE":
            ack = False
            injected = True
        pos = self.bot[k].xpos * 1000 - self.deck()
        seated = bool(comp > 0.40 and abs(self.gaps()[2]) < 0.3)
        if not seated:
            op = 0
        # Two independent gates are read, neither inferred from the commanded opening.
        left = bool(self.get("gate" + k + "_L") < 0.00035)
        right = bool(self.get("gate" + k + "_R") < 0.00035)
        support = bool(abs(pos[2]) < 0.3 and abs(pos[1]) < 0.65 and abs(pos[0]) < 0.6)
        m = Input(
            ohm=op,
            bus_V=V,
            total_A=I,
            outlet_V=Vo if hand or closed else None,
            angle_deg=float(self.angle()),
            seated=seated,
            pawl_in=bool(abs(self.get("det" + k)) < 0.00035),
            supported=support,
            gate_left_closed=left,
            gate_right_closed=right,
            precharge_ok=bool(state == "PRE" and a >= 280),
            main_feedback=closed,
            handshake=MODELS[k] if ack else "",
            native=NATIVE[k] if hand else "",
            telemetry_ok=bool(hand and (state != "PROVE" or a >= 180)),
            data_off=not ack,
            tool_quiet=bool(state == "STOP" and a >= 80),
            unload=self.orderly,
            outlet_inhibited=state == "LOCAL_BLEED",
        )
        self.dem = d = self.mon.sample(t, m)
        if d.ready:
            self.seq += 1
            z = request(k, 1, self.seq, "read")
            report = unpack(
                pack(
                    self.control.handle(
                        unpack(pack(z)),
                        measurement=self.reading,
                        ohm=op,
                        locked=seated and m.pawl_in,
                    )
                )
            )
            assert not report["actuated"] and report["result"]["tool"] == k
        self.telemetry.append(
            dict(
                tool=k,
                t_ms=t,
                stage=self.stage,
                state=d.state,
                ring_deg=m.angle_deg,
                press_mm=comp,
                gateL=left,
                gateR=right,
                pawl_in=m.pawl_in,
                supported=support,
                main=d.main,
                outlet=d.outlet,
                ready=d.ready,
                release=d.can_release,
                bus=V,
                port=m.outlet_V,
                reason=d.reason,
            )
        )
        if d.state == "FAULT":
            raise RuntimeError("electric veto / " + d.reason)

    def record(self):
        super().record()
        if self.mon is not None:
            self.poll()

    def phase_to(self, name, *args, **kw):
        if name == "gate_open":
            self.mon = Monitor(self.current)
            self.control = Adapter(self.current, 1)
            for i in range(300):
                super().phase_to("wait_ready", 0.020, mode="soft")
                if self.dem and self.dem.ready:
                    break
            if not self.dem or not self.dem.ready:
                raise RuntimeError("gate veto")
        if name == "pin_out":
            self.orderly = True
            for i in range(500):
                super().phase_to("wait_cold", 0.020, mode="stiff")
                if self.dem and self.dem.can_release:
                    break
            if not self.dem or not self.dem.can_release:
                raise RuntimeError("pin veto")
            self.control.closed = True
        return super().phase_to(name, *args, **kw)


def one(item):
    k, fault = item
    r = Station(k, fault)
    why = ""
    try:
        r.demo()
    except RuntimeError as e:
        why = str(e)
    rows = r.telemetry
    dst = OUT / ("joint_" + k + ("_" + fault if fault else "") + ".csv")
    with dst.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    seq = list(dict.fromkeys(v["state"] for v in rows))
    case = dict(
        k=k,
        injected=fault,
        states=seq,
        reason=why,
        elapsed_s=round(r.d.time, 4),
        messages=r.seq,
        released=any(t["release"] for t in rows),
        gate_open=any(t["stage"] == "gate_open" for t in rows),
    )
    print(case, flush=True)
    case["pass"] = bool(
        (not why and seq[-1] == "REMOVED" and case["released"] and case["gate_open"])
        if not fault
        else (
            why.startswith("electric veto")
            and not case["released"]
            and (fault == "no_voltage_decay" or not case["gate_open"])
        )
    )
    return case


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=3) as ex:
        a = list(
            ex.map(
                one,
                [(k, None) for k in TOOLS]
                + [
                    ("A", "wrong_id"),
                    ("B", "lost_heartbeat"),
                    ("C", "no_voltage_decay"),
                ],
            )
        )
    (OUT / "co_simulation.json").write_text(json.dumps(a, indent=2))
    assert all(g["pass"] for g in a)
