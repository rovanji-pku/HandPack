"""Small indexed triangle files for the online viewer. All dimensions in mm."""

from pathlib import Path
import gzip, hashlib, json, struct
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
ASSETS = SITE / "meshes"


def mesh(v, f, name, group, color, **meta):
    return dict(
        v=np.asarray(v).reshape(-1, 3),
        t=np.asarray(f).reshape(-1, 3),
        n=name,
        g=group,
        c=color,
        **meta
    )


def encode(layers, scale):
    payload = bytearray()
    manifest = []
    for p in layers:
        v = np.asarray(p["v"], dtype="float64").reshape(-1, 3)
        f = np.asarray(p["t"], dtype="int64").reshape(-1, 3)
        assert np.isfinite(v).all() and f.shape[0] and 0 <= f.min() and f.max() < len(v)
        assert np.max(np.abs(v)) * scale < 32766
        a = np.rint(v * scale).astype("<i2")
        index = 2 if len(v) < 65536 else 4
        rec = {k: p[k] for k in p if k not in ["v", "t"]}
        rec.update(v=len(v), t=len(f), offset=len(payload), width=index)
        payload += a.tobytes()
        if len(payload) % 4:
            payload += b"\x00\x00"
        rec["faces"] = len(payload)
        payload += f.astype("<u2" if index == 2 else "<u4").tobytes()
        if len(payload) % 4:
            payload += b"\x00\x00"
        manifest.append(rec)
    meta = json.dumps(
        {"scale": scale, "parts": manifest}, separators=(",", ":"), ensure_ascii=False
    ).encode()
    meta += b" " * (-len(meta) % 4)
    return gzip.compress(
        b"HP01" + struct.pack("<I", len(meta)) + meta + payload,
        compresslevel=6,
        mtime=0,
    )


def asset(k, entries, scale=300):
    ASSETS.mkdir(exist_ok=True, parents=True)
    z = encode(entries, scale)
    name = k + ".hpm"
    (ASSETS / name).write_bytes(z)
    return [name, hashlib.sha256(z).hexdigest()[:10], len(z)]
