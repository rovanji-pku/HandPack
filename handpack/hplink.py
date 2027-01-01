"""HPLink/1 prototype. Python 3.10+, stdlib. No device discovery, bus writes or power drivers.
The TCP framing has one negotiated tool per physical insertion. A new latch must start
a new session. Commands produce typed previews only. State adapters accept SDK samples.
"""

import json, math, struct
from dataclasses import dataclass

FORMAT = "HPLink/1"
MAX_BYTES = 4096
IDS = {"A": 2200, "B": 6800, "C": 15000}
MODELS = {"A": "PiPER-2F-original", "B": "Dex3-1-R", "C": "Sharpa-W01-R+Flange_B"}
NATIVE = {"A": "CAN11-1M", "B": "Dex3-USB2-DDS", "C": "W01-1000BASE-T"}
UNITS = {"A": "m", "B": "rad", "C": "rad"}
AXES = {
    "A": ("width",),
    "B": (
        "thumb_0",
        "thumb_1",
        "thumb_2",
        "middle_0",
        "middle_1",
        "index_0",
        "index_1",
    ),
    "C": tuple(
        (
            "thumb_CMC_FE thumb_CMC_AA thumb_MCP_FE thumb_MCP_AA thumb_IP "
            "index_MCP_FE index_MCP_AA index_PIP index_DIP "
            "middle_MCP_FE middle_MCP_AA middle_PIP middle_DIP "
            "ring_MCP_FE ring_MCP_AA ring_PIP ring_DIP pinky_CMC "
            "pinky_MCP_FE pinky_MCP_AA pinky_PIP pinky_DIP"
        ).split()
    ),
}
# Screening bounds for offline requests only. They are not rated limits for a robot controller.
# A is the intersection of legacy 70 mm and 100 mm strokes. B and C mirror right-hand URDFs.
BOUNDS = {
    "A": [(0.0, 0.070)],
    "B": [(-1.04719755, 1.04719755), (-1.04719755, 0.61086523), (-1.74532925, 0.0)]
    + [(0.0, 1.57079632), (0.0, 1.74532925)] * 2,
    "C": [
        (-0.1745, 1.9199),
        (-0.3491, 0.3491),
        (-0.5236, 1.3963),
        (-0.3491, 0.3491),
        (0.0, 1.7453),
    ]
    + [(-0.17453293, 1.5708), (-0.3491, 0.3491), (0.0, 1.7453), (0.0, 1.3963)] * 3
    + [
        (0.0, 0.2618),
        (-0.17453293, 1.5708),
        (-0.3491, 0.3491),
        (0.0, 1.7453),
        (0.0, 1.3963),
    ],
}
STATE_TOPIC = "rt/dex3/right/state"
CMD_TOPIC = "rt/dex3/right/cmd"


def require(x, why):
    if not x:
        raise ValueError(why)


def number(x):
    return type(x) in (int, float) and abs(x) < 1e9 and math.isfinite(x)


def identify(ohm):
    if not number(ohm):
        return None
    matches = [k for k, R in IDS.items() if abs(ohm / R - 1.0) <= 0.085 + 1e-12]
    return matches[0] if len(matches) == 1 else None


def profile(k):
    require(type(k) is str and k in IDS, "unknown tool")
    return dict(
        model=MODELS[k],
        transport=NATIVE[k],
        unit=UNITS[k],
        axes=list(AXES[k]),
        id_ohm=IDS[k],
        preview_bounds=BOUNDS[k],
        can_actuate=False,
    )


def vector(k, q, intent=False):
    require(type(q) in (list, tuple) and len(q) == len(AXES[k]), "axis count")
    require(all(number(u) for u in q), "invalid scalar")
    if intent:
        require(all(lo <= x <= hi for x, (lo, hi) in zip(q, BOUNDS[k])), "model bound")
    return list(q)


def sample(k, q, ok, **info):
    require(type(ok) is bool, "invalid status")
    return dict(
        tool=k,
        model=MODELS[k],
        transport=NATIVE[k],
        unit=UNITS[k],
        axes=list(AXES[k]),
        q=vector(k, q),
        ok=ok,
        diagnostic=info,
    )


def piper_feedback(can_id, payload, extended=False, remote=False):
    require(
        can_id == 0x2A8 and not extended and not remote,
        "not a standard PiPER width feedback frame",
    )
    require(type(payload) in (bytes, bytearray) and len(payload) == 8, "CAN DLC")
    um, effort, flags, mode = struct.unpack(">ihBB", payload)
    # pyAgxArm treats mode 1 as angle. No implicit angle-to-width or unknown-mode conversions.
    require(mode == 0, "angle or unknown mode cannot represent width")
    return sample(
        "A",
        [um / 1_000_000],
        (flags & 0x3F) == 0,
        effort_raw=effort,
        status=flags,
        enabled=bool(flags & 64),
        homed=bool(flags & 128),
    )


def piper_layout(width_m, effort_raw=0, enable=False):
    """Offline binary layout, never sent. No reset, calibration or angle bit."""
    vector("A", [width_m], True)
    require(
        type(enable) is bool and type(effort_raw) is int and 0 <= effort_raw <= 32767,
        "effort or enable",
    )
    return 0x159, struct.pack(
        ">iHBB", round(width_m * 1_000_000), effort_raw, int(enable), 0
    )


def field(obj, n):
    v = getattr(obj, n)
    return v() if callable(v) else v


def dex_feedback(topic, state):
    """Accept SDK2 HandState_ properties or accessors. Topic must be the right hand."""
    require(topic == STATE_TOPIC, "Dex3 side or DDS topic")
    motors = field(state, "motor_state")
    require(len(motors) == 7, "Dex3 requires seven motors")
    q = [float(field(m, "q")) for m in motors]
    errors = [int(x) for x in field(state, "error")]
    require(len(errors) == 2, "Dex3 error layout")
    return sample("B", q, not any(errors), error=errors)


def wave_feedback(sdk_result, *, side):
    """Pass the return value of wave.get_joint_position_rad() and the bound hand side."""
    require(side == "right", "W01 side")
    err, values = sdk_result
    require(type(err.code) is int and err.code == 0, "W01 SDK error")
    return sample("C", [float(x) for x in values], True, sdk_code=err.code)


def preview(k, q):
    q = vector(k, q, True)
    if k == "A":
        frame, b = piper_layout(q[0])
        return dict(
            id_hex=hex(frame),
            dlc=len(b),
            data_hex=b.hex(),
            enabled=False,
            field="width_m",
            effort_raw=0,
            transport="CAN11-1M",
        )
    if k == "B":
        return dict(
            topic=CMD_TOPIC,
            type="unitree_hg::msg::dds_::HandCmd_",
            motor_cmd=[dict(index=i, q=x) for i, x in enumerate(q)],
            unbound=["mode", "kp", "kd", "dq", "tau", "watchdog"],
        )
    return dict(
        python_call="wave.set_joint_position",
        q_rad=q,
        side="right",
        unbound=["ControlMode.POSITION", "calibration", "enable", "watchdog"],
    )


def pack(msg):
    body = json.dumps(
        msg, ensure_ascii=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    require(1 <= len(body) <= MAX_BYTES, "frame size")
    return struct.pack(">I", len(body)) + body


def _unique(pairs):
    out = {}
    for k, v in pairs:
        require(k not in out, "duplicate JSON key")
        out[k] = v
    return out


def _finite(x):
    fl = float(x)
    require(math.isfinite(fl), "non-finite number")
    return fl


def unpack(packet):
    require(len(packet) >= 4, "incomplete header")
    n = struct.unpack(">I", packet[:4])[0]
    require(n == len(packet) - 4 and 1 <= n <= MAX_BYTES, "frame length")
    obj = json.loads(
        packet[4:].decode("utf-8"),
        object_pairs_hook=_unique,
        parse_float=_finite,
        parse_constant=_finite,
    )
    require(type(obj) is dict, "expected object")
    return obj


def recv(sock):
    def exact(n):
        s = bytearray()
        while len(s) < n:
            block = sock.recv(n - len(s))
            if not block:
                raise EOFError("interrupted frame")
            s.extend(block)
        return s

    h = exact(4)
    n = struct.unpack(">I", h)[0]
    require(1 <= n <= MAX_BYTES, "frame length")
    return unpack(h + exact(n))


def request(k, generation, seq, op, q=None):
    msg = dict(v=FORMAT, op=op, tool=k, model=MODELS[k], generation=generation, seq=seq)
    if q is not None:
        msg.update(unit=UNITS[k], axes=list(AXES[k]), q=q)
    return msg


@dataclass
class Adapter:
    """New instance per successful docking. generation is assigned by the supervising host."""

    k: str
    generation: int
    last: int = -1
    closed: bool = False

    def __post_init__(self):
        profile(self.k)
        require(
            type(self.generation) is int and 0 < self.generation < 2**63, "generation"
        )

    def handle(self, msg, *, measurement, ohm, locked=True):
        k = self.k
        require(not self.closed, "disconnected")
        if locked is not True or identify(ohm) != k:
            self.closed = True
            raise ValueError("lock or ID changed")
        require(type(msg) is dict, "malformed request")
        op = msg.get("op")
        require(op in ("describe", "read", "preview"), "read/preview ops only")
        fields = {"v", "op", "tool", "model", "generation", "seq"}
        if op == "preview":
            fields.update({"unit", "axes", "q"})
        require(set(msg) == fields, "unexpected fields")
        require(
            msg["v"] == FORMAT and msg["tool"] == k and msg["model"] == MODELS[k],
            "tool binding",
        )
        require(
            type(msg["generation"]) is int and msg["generation"] == self.generation,
            "expired docking",
        )
        seq = msg["seq"]
        require(type(seq) is int and self.last < seq < 2**63, "sequence")
        if op == "describe":
            ans = profile(k)
        else:
            require(
                type(measurement) is dict
                and measurement.get("tool") == k
                and measurement.get("model") == MODELS[k]
                and measurement.get("transport") == NATIVE[k]
                and measurement.get("axes") == list(AXES[k])
                and measurement.get("unit") == UNITS[k],
                "native feedback binding",
            )
            vector(k, measurement.get("q"))
            if op == "read":
                ans = measurement
            else:
                require(measurement.get("ok") is True, "device status")
                require(
                    msg["unit"] == UNITS[k] and msg["axes"] == list(AXES[k]),
                    "axis or unit mismatch",
                )
                ans = preview(k, msg["q"])
        self.last = seq
        return dict(
            v=FORMAT,
            op=op,
            tool=k,
            model=MODELS[k],
            generation=self.generation,
            seq=seq,
            result=ans,
            actuated=False,
        )
