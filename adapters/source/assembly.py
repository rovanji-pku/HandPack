"""Build a coupled C05 stack from the same definitions as the individual files."""

from library import *
import argparse


def core():
    items = common_parts()
    pose = assemble(items, "locked")
    out = []
    for q in items:
        v = dict(q, shape=pose[q["name"]])
        if q["group"] in ("probes", "pads", "contact"):
            v.update(name="ENV_" + q["name"], group="signal", mat="envelope")
        out.append(v)
    return out


def opts(name):
    if name == "R50":
        return item("R50_shoulder", riser(), "option", "pilot")
    if name == "S63":
        return item("S63_O12", spacer(), "option", "pilot")
    raise ValueError(name)


def sub(k):
    s = family(k)
    p = stage(s)
    return (arm_components if s["side"] == "arm" else module_parts)(s, p)


def write_groups(table, path):
    ass = Assembly()
    r = ass.group("HandPack / " + path.stem)
    n = 0
    for title, parts in table.items():
        h = ass.group(title)
        ass.inst(r, h)
        for p in parts:
            ass.inst(h, ass.part(p["name"], p["shape"], p["color"]))
            n += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    ass.write(path)
    actual = readstep(path)
    assert BRepCheck_Analyzer(actual).IsValid() and solids(actual) == n
    return n


def stack(arm, tool, path, options=()):
    assert family(arm)["side"] == "arm" and family(tool)["side"] == "tool"
    if "R50" in options and arm != "A50":
        raise ValueError("R50 requires A50")
    if "S63" in options and tool != "T50":
        raise ValueError("S63 requires T50")
    table = {arm: sub(arm), "C04 locked coupling": core(), tool: sub(tool)}
    if options:
        table["Options"] = [opts(n) for n in options]
    bodies = {
        label + " / " + a["name"]: a["shape"]
        for label, parts in table.items()
        for a in parts
    }
    assert len(bodies) == sum(len(l) for l in table.values())
    result = pair_check(bodies, eps=0.00005)
    assert not result["overlap"], result
    result.update(
        arm=arm, tool=tool, options=list(options), solid_count=write_groups(table, path)
    )
    return result


def examples():
    d = LIB / "examples"
    d.mkdir(exist_ok=True)
    common = core()
    write_groups({"C04 coupling": common}, d / "core.step")
    # The web packer consumes these mesh descriptions before publication.
    layers = {"core": common, "S63": [opts("S63")], "R50": [opts("R50")]}
    for n, parts in layers.items():
        (d / (n + ".json")).write_text(
            json.dumps(obj_parts(parts), separators=(",", ":"))
        )
    (d / "colors.json").write_text(json.dumps(COLS))
    report = []
    for a, b, options in [
        ("A49", "T38", []),
        ("A27", "T40G", []),
        ("A50", "T18W", ["R50"]),
        ("A49", "T50O", []),
        ("A49", "T50", ["S63"]),
        ("A49", "T38P", []),
    ]:
        name = "-".join([a, *options, b])
        report.append(stack(a, b, d / (name + ".step"), options))
        print(name, report[-1]["solid_count"], flush=True)
    (RES / "examples.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arm", nargs="?", choices=[x for x in REGISTRY if x.startswith("A")])
    p.add_argument(
        "tool", nargs="?", choices=[x for x in REGISTRY if x.startswith("T")]
    )
    p.add_argument("--output", type=Path)
    p.add_argument("--r50", action="store_true")
    p.add_argument("--s63", action="store_true")
    q = p.parse_args()
    if not q.arm and not q.output:
        examples()
    else:
        if not q.arm or not q.tool or not q.output:
            p.error("Specify an arm, a tool and --output")
        print(
            stack(
                q.arm,
                q.tool,
                q.output,
                [n for n, b in [("R50", q.r50), ("S63", q.s63)] if b],
            )
        )
