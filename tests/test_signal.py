"""Offline conformance tests. No vendor driver or attached robot required."""

import unittest, sys, math, socket, struct, json, random, csv
from pathlib import Path
from types import SimpleNamespace as Obj

ROOT = Path(__file__).resolve().parents[1]

from handpack.hplink import *
from handpack.interlocks import Monitor, Input, MODES, example
from handpack.readers import serve_one, can_sample, read_dex, read_wave
from handpack.loopback import fixtures, loopback
from xml.etree import ElementTree as ET


class Signals(unittest.TestCase):
    def bad(self, f, *args, **kwargs):
        with self.assertRaises(ValueError):
            f(*args, **kwargs)

    def test_loopback_three_sessions(self):
        r = loopback()
        self.assertEqual(len(r), 9)
        self.assertFalse(any(y["response"]["actuated"] for y in r))

    def test_id(self):
        for k, R in IDS.items():
            for r in [0.915, 1, 1.085]:
                self.assertEqual(identify(r * R), k)
        for n in [0, 1000, 3300, 10000, 1e14, True, None, float("nan"), float("inf")]:
            self.assertIsNone(identify(n))

    def test_piper_frame(self):
        n, b = piper_layout(0.040, 1000, True)
        self.assertEqual((n, b.hex()), (345, "00009c4003e80100"))
        msg = can_sample(
            struct.pack("=IB3x8s", 0x2A8, 8, bytes.fromhex("00009c40ffffc000"))
        )
        self.assertEqual(msg["q"], [0.04])
        self.assertEqual(msg["diagnostic"]["effort_raw"], -1)
        self.assertTrue(msg["diagnostic"]["homed"] and msg["diagnostic"]["enabled"])
        for flag in range(256):
            v = piper_feedback(0x2A8, b[:6] + bytes((flag, 0)))
            self.assertEqual(v["ok"], (flag & 63) == 0)

    def test_piper_embedded_modes(self):
        for mid in [0x159, 0x2B8, 0x800002A8, 0x200002A8, 0x400002A8]:
            self.bad(can_sample, struct.pack("=IB3x8s", mid, 8, b"\0" * 8))
        for mode in (1, 2, 255):
            self.bad(piper_feedback, 0x2A8, bytes(7) + bytes((mode,)))
        self.bad(piper_feedback, 0x2A8, bytes(7))
        self.bad(piper_layout, 0.10, 10)
        self.bad(piper_layout, 0.03, -10)

    def test_dex_subscriber(self):
        q = [0.1, -0.2, -0.3, 0.4, 0.5, 0.6, 0.7]
        state = Obj(motor_state=[Obj(q=x) for x in q], error=[0, 0])
        result = read_dex(Obj(Read=lambda t: state))
        self.assertEqual(result["q"], q)
        self.assertEqual(result["axes"][3:5], ["middle_0", "middle_1"])
        self.bad(dex_feedback, "rt/dex3/left/state", state)
        self.bad(dex_feedback, "rt/dex5/right/state", state)
        state.error = [1, 0]
        self.assertFalse(dex_feedback(STATE_TOPIC, state)["ok"])
        with self.assertRaises(TimeoutError):
            read_dex(Obj(Read=lambda t: None))

    def test_wave_serial(self):
        wave = Obj(
            is_hand_ready=lambda: True,
            get_device_info=lambda: ("sn", "right"),
            get_joint_position_rad=lambda: (Obj(code=0), [0.0] * 22),
        )
        self.assertEqual(
            len(
                read_wave(wave, expected_serial="sn", identify_device=lambda x: x)["q"]
            ),
            22,
        )
        self.bad(read_wave, wave, expected_serial="xx", identify_device=lambda x: x)
        self.bad(
            read_wave,
            wave,
            expected_serial="sn",
            identify_device=lambda x: ("sn", "left"),
        )
        self.bad(wave_feedback, (Obj(code=2), [0] * 22), side="right")
        self.bad(wave_feedback, (Obj(code=0), [0] * 21), side="right")

    def test_message_guard(self):
        for k in IDS:
            vals = fixtures()[k]

            def attempt(**patch):
                a = Adapter(k, 2)
                msg = request(k, 2, 6, "preview", vals["q"])
                return a.handle({**msg, **patch}, measurement=vals, ohm=IDS[k])

            for x in [
                dict(unit="mm"),
                dict(q=[]),
                dict(q=[True] * len(vals["q"])),
                dict(q=[1e99] * len(vals["q"])),
                dict(seq=True),
                dict(generation=1),
                dict(tool=None),
                dict(axes=[]),
                dict(model="unknown"),
                dict(v="HPLink/2"),
                dict(q=[float("nan")] * len(vals["q"])),
                dict(q=[-8] * len(vals["q"])),
                dict(enable=True),
                dict(op="write"),
            ]:
                self.bad(attempt, **x)
            self.assertFalse(attempt()["actuated"])

    def test_stream(self):
        for blob in [
            b"",
            bytes(4),
            struct.pack(">I", 8000),
            b"\0\0\0\1[]",
            b"\0\0\0\2[]",
        ]:
            self.bad(unpack, blob)
        for d in [b'{"a":NaN}', b'{"a":2,"a":1}', b'{"b":1e400}']:
            self.bad(unpack, struct.pack(">I", len(d)) + d)
        self.bad(pack, {"note": "a" * 4100})

    def test_generation(self):
        dev = Adapter("B", 12)
        req = request("B", 12, 1, "read")
        st = fixtures()
        self.bad(dev.handle, req, measurement=st["A"], ohm=6800)
        self.assertEqual(
            dev.handle(req, measurement=st["B"], ohm=6800)["result"]["tool"], "B"
        )
        self.bad(dev.handle, req, measurement=st["B"], ohm=6800)
        self.bad(dev.handle, req, measurement=st["B"], ohm=15000)
        self.assertTrue(dev.closed)

    def test_transport_reader(self):
        for k in IDS:
            a, b = socket.socketpair()
            with a, b:
                a.settimeout(1)
                b.settimeout(1)
                a.sendall(pack(request(k, 4, 1, "read")))
                serve_one(
                    b, Adapter(k, 4), lambda: fixtures()[k], lambda: (4, True, IDS[k])
                )
                self.assertEqual(recv(a)["result"], fixtures()[k])

    def test_mid_read_change(self):
        a, b = socket.socketpair()
        with a, b:
            a.sendall(pack(request("C", 4, 1, "read")))
            seq = iter([4, 5])
            u = Adapter("C", 4)
            self.bad(
                serve_one,
                b,
                u,
                lambda: fixtures()["C"],
                lambda: (next(seq), True, 15000),
            )
            self.assertTrue(u.closed)

    def test_interlocks(self):
        for k in IDS:
            for m in MODES:
                rows = example(k, m)
                if m == "normal":
                    self.assertEqual(
                        [a["state"] for a in rows],
                        [
                            "COLD",
                            "PRE",
                            "BOOT",
                            "PROVE",
                            "READY",
                            "STOP",
                            "LOCAL_BLEED",
                            "DRAIN",
                            "RELEASE",
                            "REMOVED",
                        ],
                    )
                else:
                    self.assertFalse(any(a["can_release"] for a in rows))

    def test_invalid_sample(self):
        s = Monitor("C")
        for t in [0, 10, 30, 40, 80]:
            d = s.sample(t, Input(ohm=15000))
        self.assertEqual(d.state, "FAULT")
        self.assertFalse(d.main or d.can_release)

    def test_unpowered_no_remote_measurement(self):
        s = Monitor("B")
        self.assertEqual(s.sample(0, Input(ohm=6800, outlet_V=None)).state, "COLD")

    def test_common_trunk(self):
        with (ROOT / "hardware/trunk.csv").open(encoding="utf-8-sig") as h:
            r = list(csv.DictReader(h))
        self.assertEqual(len(r), 14)
        self.assertEqual({x["jacket"] for x in r}, {"P", "N"})
        self.assertEqual(
            [x["controller"] for x in r[3:11]],
            ["8P8C." + str(j) for j in [1, 2, 3, 6, 4, 5, 7, 8]],
        )


if __name__ == "__main__":
    unittest.main()
