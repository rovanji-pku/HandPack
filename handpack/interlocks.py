"""C04 supervisory logic, reference only. All outputs are requests to a bench model.
There is no fieldbus, relay or motor driver here. Physical release is an independent interlock.
"""

from dataclasses import dataclass, replace
import math, json, csv, itertools
from pathlib import Path
from .hplink import IDS, NATIVE, MODELS, identify, number, require

ROOT = Path(__file__).resolve().parents[1] / "build"
for _folder in ("results", "design"):
    (ROOT / _folder).mkdir(parents=True, exist_ok=True)
CAP = {"A": 3.6, "B": 11.0, "C": 8.6}
RANGE = {"A": (23.76, 24.24), "B": (24.0, 27.2), "C": (18.0, 27.2)}


@dataclass(frozen=True)
class Input:
    ohm: float
    bus_V: float = 0.0
    outlet_V: float = 0.0
    total_A: float = 0.0
    supply_V: float = 26.0
    seated: bool = True
    angle_deg: float = 30.0
    pawl_in: bool = True
    supported: bool = True
    gate_left_closed: bool = True
    gate_right_closed: bool = True
    interlock_ok: bool = True
    current_share_ok: bool = True
    precharge_ok: bool = False
    main_feedback: bool = False
    handshake: str = ""
    native: str = ""
    telemetry_ok: bool = False
    peer_age_ms: float = 0.0
    data_off: bool = True
    unload: bool = False
    tool_quiet: bool = False
    outlet_inhibited: bool = False


@dataclass(frozen=True)
class Demand:
    state: str
    precharge: bool = False
    main: bool = False
    gateway_net: bool = False
    outlet: bool = False
    ready: bool = False
    can_release: bool = False
    reason: str = ""


class Monitor:
    """Stateful sequence. Departure requires lock proof and robot-side safety logic.
    The only path that allows release is a cold, supported change initiated from READY.
    A fault always removes electrical permissions and never authorizes a mechanical release.
    """

    def __init__(self, k):
        require(k in IDS, "tool")
        self.k = k
        self.state = "COLD"
        self.last = None
        self.entered = 0.0
        self.since = None
        self.reason = ""
        self.proved = False

    def stop(self, reason):
        self.state = "FAULT"
        self.reason = reason
        return Demand("FAULT", reason=reason)

    def _to(self, state, t):
        self.state = state
        self.entered = t
        self.since = None

    def dwell(self, ok, t, duration):
        if not ok:
            self.since = None
            return False
        if self.since is None:
            self.since = t
        return t - self.since >= duration

    def sample(self, t, x):
        if self.state == "FAULT":
            return Demand("FAULT", reason=self.reason)
        if (
            not number(t)
            or t < 0
            or (self.last is not None and not 0 < t - self.last <= 20)
        ):
            return self.stop("sampling gap")
        self.last = t
        k = self.k
        active = self.state in ("PROVE", "READY", "STOP", "LOCAL_BLEED") or (
            self.state == "BOOT" and bool(x.handshake)
        )
        if not all(
            number(n)
            for n in (x.bus_V, x.total_A, x.supply_V, x.peer_age_ms, x.angle_deg)
        ):
            return self.stop("invalid measurement")
        if active and not number(x.outlet_V):
            return self.stop("invalid output measurement")
        if not all(
            type(getattr(x, n)) is bool
            for n, typ in Input.__annotations__.items()
            if typ is bool
        ):
            return self.stop("invalid switch")
        if x.peer_age_ms < 0 or x.bus_V < -0.1 or (active and x.outlet_V < -0.1):
            return self.stop("invalid polarity/time")
        if not x.interlock_ok:
            return self.stop("interlock")
        if (
            self.state in ("PROVE", "READY", "STOP", "LOCAL_BLEED")
            and not x.current_share_ok
        ):
            return self.stop("current share")
        if (
            not (25.74 <= x.supply_V <= 26.26)
            or x.bus_V > 27.2
            or (active and x.outlet_V > RANGE[k][1])
        ):
            return self.stop("over/undervoltage")
        if x.total_A > CAP[k] or x.total_A < -0.05:
            return self.stop("overcurrent/regeneration")
        ok = (
            identify(x.ohm) == k
            and x.seated
            and abs(x.angle_deg - 30.0) <= 1.0
            and x.pawl_in
        )
        dock = x.supported and x.gate_left_closed and x.gate_right_closed
        cold = (
            not x.main_feedback
            and abs(x.bus_V) < 1
            and abs(x.total_A) < 0.05
            and x.data_off
        )
        # Local rail is measured while the gateway is still alive. No reading across a dead PHY.
        # Hardware output inhibit must persist through loss and restoration of control power.
        s = self.state
        elapsed = t - self.entered
        if s == "COLD":
            if not cold:
                return self.stop("live before lock")
            if self.dwell(ok and dock and not x.unload, t, 80.0):
                self._to("PRE", t)
        elif s == "RELEASE":
            if not dock or not cold or not x.unload or not self.proved:
                return self.stop("change interrupted")
            if not x.seated:
                self._to("REMOVED", t)
        elif s == "REMOVED":
            if not cold:
                return self.stop("live after change")
        elif not ok:
            return self.stop("tool ID or mechanical lock")
        elif s == "PRE":
            if (
                not dock
                or x.unload
                or x.main_feedback
                or x.total_A > 1.0
                or not x.data_off
            ):
                return self.stop("precharge path")
            if elapsed > 1500:
                return self.stop("precharge timeout")
            if self.dwell(x.precharge_ok and abs(x.bus_V - x.supply_V) <= 0.6, t, 20.0):
                self._to("BOOT", t)
        elif s == "DRAIN":
            if not dock or not x.unload or not self.proved:
                return self.stop("unsupported")
            if elapsed > 5000:
                return self.stop("residual voltage")
            if self.dwell(cold, t, 100.0):
                self._to("RELEASE", t)
        else:
            if x.bus_V < 24.35 or (
                not x.main_feedback and (s != "BOOT" or elapsed > 40)
            ):
                return self.stop("bus or main feedback")
            if s in ("BOOT", "PROVE") and (not dock or x.unload):
                return self.stop("startup aborted")
            if x.handshake and x.handshake != MODELS[k]:
                return self.stop("gateway identity")
            fresh = (
                x.handshake == MODELS[k]
                and 0 <= x.peer_age_ms <= 100
                and not x.data_off
            )
            if s == "BOOT":
                if (active and x.outlet_V >= 1) or x.total_A > 1.0:
                    return self.stop("unintended outlet")
                if elapsed > 60000:
                    return self.stop("gateway timeout")
                if self.dwell(
                    x.current_share_ok and x.main_feedback and fresh, t, 50.0
                ):
                    self._to("PROVE", t)
            elif not fresh:
                return self.stop("gateway stale")
            elif x.native and x.native != NATIVE[k]:
                return self.stop("native identity")
            elif s == "PROVE":
                if elapsed > 30000:
                    return self.stop("device timeout")
                valid = (
                    RANGE[k][0] <= x.outlet_V <= RANGE[k][1]
                    and x.native == NATIVE[k]
                    and x.telemetry_ok
                )
                if self.dwell(valid, t, 100.0):
                    self._to("READY", t)
            elif s == "LOCAL_BLEED":
                if not dock or not x.unload or elapsed > 5000:
                    return self.stop("local discharge timeout or support")
                if self.dwell(abs(x.outlet_V) < 1 and x.outlet_inhibited, t, 100.0):
                    self.proved = True
                    self._to("DRAIN", t)
            elif s in ("READY", "STOP"):
                if not (
                    RANGE[k][0] <= x.outlet_V <= RANGE[k][1]
                    and x.native == NATIVE[k]
                    and x.telemetry_ok
                ):
                    return self.stop("device lost")
                if x.unload and not dock:
                    return self.stop("unload off rack")
                if s == "READY" and x.unload:
                    self._to("STOP", t)
                elif s == "STOP":
                    if not x.unload or elapsed > 3000:
                        return self.stop("stop timeout")
                    if self.dwell(x.tool_quiet, t, 50.0):
                        self._to("LOCAL_BLEED", t)
        s = self.state
        return Demand(
            s,
            s == "PRE",
            s in ("BOOT", "PROVE", "READY", "STOP", "LOCAL_BLEED"),
            s in ("BOOT", "PROVE", "READY", "STOP", "LOCAL_BLEED"),
            s in ("PROVE", "READY", "STOP"),
            s == "READY",
            s == "RELEASE",
        )


def example(k, mode="normal"):
    r = Monitor(k)
    a = Input(ohm=IDS[k])
    trace = []
    last = None
    volt = {"A": 24.0, "B": 25.15, "C": 25.3}[k]
    for t in range(0, 4001, 10):
        dt = t - r.entered
        s = r.state
        x = a
        if s == "PRE":
            x = replace(
                a,
                precharge_ok=dt >= 260,
                bus_V=26 * (1 - math.exp(-dt / 60)),
                total_A=0.85 * math.exp(-dt / 60),
            )
        if s in ("BOOT", "PROVE", "READY", "STOP", "LOCAL_BLEED"):
            x = replace(
                a,
                main_feedback=True,
                data_off=False,
                handshake=MODELS[k],
                total_A=0.4,
                bus_V=25.8,
            )
        if s in ("PROVE", "READY", "STOP"):
            x = replace(
                x, native=NATIVE[k], telemetry_ok=True, outlet_V=volt, total_A=1.8
            )
        if s == "READY":
            x = replace(
                x,
                supported=dt > 180,
                gate_left_closed=dt > 180,
                gate_right_closed=dt > 180,
                unload=dt > 250,
            )
        if s == "STOP":
            x = replace(x, unload=True, tool_quiet=True)
        if s == "LOCAL_BLEED":
            x = replace(
                x,
                unload=True,
                outlet_inhibited=True,
                outlet_V=volt * math.exp(-dt / 115.0),
            )
            if mode == "local_hot":
                x = replace(x, outlet_V=2.1)
            if mode == "no_inhibit":
                x = replace(x, outlet_inhibited=False)
        if s == "DRAIN":
            x = replace(a, unload=True, bus_V=26 * math.exp(-dt / 103.4))
        if s == "RELEASE":
            x = replace(a, unload=True, pawl_in=dt <= 50, seated=dt <= 120)
        if s == "REMOVED":
            x = replace(a, ohm=0.0, unload=True, seated=False, pawl_in=False)
        if s == "READY" and dt == 50:
            changes = {
                "lost_id": {"ohm": 0.0},
                "wrong_hand": {"native": "unknown"},
                "stale": {"peer_age_ms": 120.0},
                "over_A": {"total_A": CAP[k] + 0.01},
                "reverse": {"total_A": -0.2},
                "bus_low": {"bus_V": 23.9},
                "bus_high": {"bus_V": 27.3},
                "unlock": {"pawl_in": False},
                "angle": {"angle_deg": 26.0},
                "flat": {"seated": False},
                "drop_link": {"telemetry_ok": False},
                "bad_main": {"main_feedback": False},
                "hotplug": {"unload": True},
                "imbalance": {"current_share_ok": False},
                "wrong_gateway": {"handshake": "other"},
            }
            x = replace(x, **changes.get(mode, {}))
        if mode == "residual" and s == "DRAIN":
            x = replace(x, bus_V=1.2)
        if mode == "legacy":
            x = replace(x, ohm={"A": 1000, "B": 3300, "C": 10000}[k])
        if mode == "no_ack" and s == "PRE":
            x = replace(x, precharge_ok=False)
        if mode == "supply_bad":
            x = replace(x, supply_V=28.0)
        d = r.sample(t, x)
        if d.can_release:
            assert (
                x.data_off
                and not x.main_feedback
                and max(x.bus_V, x.outlet_V) < 1
                and abs(x.total_A) < 0.05
            )
        if d.state != last:
            trace.append(
                dict(
                    tool=k,
                    mode=mode,
                    ms=t,
                    bus=round(x.bus_V, 3),
                    native=round(x.outlet_V, 3),
                    **d.__dict__
                )
            )
            last = d.state
        if d.state in ("REMOVED", "FAULT"):
            break
    return trace


MODES = (
    "normal",
    "lost_id",
    "wrong_hand",
    "stale",
    "over_A",
    "reverse",
    "bus_low",
    "bus_high",
    "unlock",
    "angle",
    "flat",
    "drop_link",
    "bad_main",
    "hotplug",
    "imbalance",
    "wrong_gateway",
    "residual",
    "legacy",
    "no_ack",
    "supply_bad",
    "local_hot",
    "no_inhibit",
)


def prove():
    full = []
    for k, m in itertools.product(IDS, MODES):
        q = example(k, m)
        full += q
        if m == "normal":
            assert q[-1]["state"] == "REMOVED" and any(x["ready"] for x in q)
        else:
            assert not any(x["can_release"] for x in q)
            assert q[-1]["state"] == {
                "residual": "DRAIN",
                "legacy": "COLD",
                "local_hot": "LOCAL_BLEED",
                "no_inhibit": "LOCAL_BLEED",
            }.get(m, "FAULT"), (m, q[-1])
    with (ROOT / "results/interlocks.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as h:
        w = csv.DictWriter(h, fieldnames=list(full[0]))
        w.writeheader()
        w.writerows(full)
    print("synthetic paths", len(IDS) * len(MODES))


if __name__ == "__main__":
    prove()
