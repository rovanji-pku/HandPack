"""Run a loopback TCP exchange over 127.0.0.1 with synthetic OEM samples, no fieldbus.
The socket is reused for three successive insertions. A live PHY may of course renegotiate.
"""

import json, socket, struct, sys
from pathlib import Path
from types import SimpleNamespace as Obj
from .hplink import *

ROOT = Path(__file__).resolve().parents[1] / "build"
for _folder in ("results", "design"):
    (ROOT / _folder).mkdir(parents=True, exist_ok=True)


def fixtures():
    return {
        "A": piper_feedback(0x2A8, bytes.fromhex("00 00 9c 40 03 e8 40 00")),
        "B": dex_feedback(
            STATE_TOPIC,
            Obj(
                motor_state=[
                    Obj(q=x) for x in (0.04, -0.05, -0.06, 0.07, 0.08, 0.09, 0.10)
                ],
                error=[0, 0],
            ),
        ),
        "C": wave_feedback(
            (Obj(code=0), [(i + 1) / 100 for i in range(22)]), side="right"
        ),
    }


def loopback():
    readings = fixtures()
    out = []
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.bind(("127.0.0.1", 0))
        server.listen(1)
        server.settimeout(3)
        with socket.create_connection(
            server.getsockname(), timeout=3
        ) as client, server.accept()[0] as peer:
            peer.settimeout(3)
            for num, k in enumerate("ABC", 1):
                dev = Adapter(k, num)
                for seq, op in enumerate(("describe", "read", "preview"), 1):
                    measure = readings[k]
                    req = request(
                        k, num, seq, op, measure["q"] if op == "preview" else None
                    )
                    wire = pack(req)
                    # Deliberately segment header and payload to catch partial-read bugs.
                    for s in (wire[:2], wire[2:11], wire[11:]):
                        client.sendall(s)
                    reply = dev.handle(recv(peer), measurement=measure, ohm=IDS[k])
                    peer.sendall(pack(reply))
                    back = recv(client)
                    assert (
                        back["tool"] == k
                        and not back["actuated"]
                        and back["seq"] == seq
                    )
                    if op == "read":
                        assert back["result"] == measure
                    out.append(dict(request=req, response=back))
                dev.closed = True
    return out


if __name__ == "__main__":
    t = loopback()
    for n in range(0, len(t), 3):
        s = t[n + 1]["response"]["result"]
        print(s["tool"], s["transport"], len(s["q"]), s["unit"], "loopback only")
    (ROOT / "results/hplink_loopback.json").write_text(json.dumps(t, indent=1))
    (ROOT / "design/profiles.json").write_text(
        json.dumps({k: profile(k) for k in IDS}, indent=1)
    )
