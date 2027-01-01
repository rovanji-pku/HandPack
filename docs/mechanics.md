# Mechanical interface

[Home](../README.md) · [Full assembly](../hardware/HandPack-C02M.step) · [Adapter profiles](../hardware/profiles.json)

![HandPack with the three tools stored on a bench fixture](media/station.jpg)

## What stays the same

The wrist plate, three-lug collar, alignment pins, dock rails and contact locations stay the same across all three tools. A tool slides out through the front of the bay. This leaves room for fingers that extend beyond the collar diameter.

| Feature | Nominal geometry |
| --- | --- |
| Mating datum | Z = 0 mm. Positive Z toward the arm. Positive Y into the rack |
| Master and tool plate | 9 mm each, 18 mm together before device adapters |
| Collar | 72 mm outside diameter, three entry windows spaced 120° apart |
| Drive stud | 40.5 mm offset, 30° rotation, 20.96 mm transverse travel |
| Alignment | Two 5 mm tapered pins on 31 mm centers. One 5.14 mm bore and one 5.14 × 5.60 mm slot |
| Common bolt pattern | Four M4 holes on a 35.5 mm pitch circle, starting at 45° |
| Tool shoe | 112 mm across the ears. The 72 mm collar does not define the full swept envelope |
| Rack | 156 mm bay pitch. Outer envelope about 473 × 174 × 117 mm including rear spacers, before tools |

## Device plates

![The four mounting patterns in the common mating frame](media/adapters.svg)

All XY coordinates use the same assembled view from the arm. Match the device datum before flipping a part for machining. The complete mounting-face separation is 45 mm for PiPER, 43 mm for Dex3-1 and 44 mm for Wave.

| Device | Device pattern | Evidence |
| --- | --- | --- |
| RM75-B | Six M4 on Ø49, index at +45° in this view | Manufacturer drawing RM001001. The 4 mm thread depth makes screw reach important |
| PiPER | Six positions on Ø27 with the original converter | Mesh shows 3.4 mm clearance holes. Check M3 on the actual converter |
| Dex3-1 R | 30 × 10 mm rectangle | Manufacturer STEP shows four Ø2.50 bores. Confirm thread, depth and orientation |
| Wave W01 R | Four positions on Ø50 with the original flange | Mesh shows Ø6.6 holes and a central boss. Check the 31.7 × 2.35 mm relief |

## Generate another adapter

Install the CAD dependencies in a clean Python 3.12 environment and run the generator from the repository root.

```bash
python -m pip install -r requirements-cad.txt
python -m handpack.adapters
```

Copy one object from [profiles.json](../hardware/profiles.json) into a separate JSON file with a new ID. Use `pcd`, `count` and `angle` for a bolt circle or `xy` for a hole list. Set `side` to `arm` or `tool`. Select `clear` for recessed clearance holes or `tap` for the device-side tapped pattern. Enter the cable direction in degrees in `exit`.

```bash
python -m handpack.adapters --spec my_plate.json
```

The generator checks minimum webs, neighboring holes and the cable groove. Verify the connector, the screw reach and the wrist envelope with a gauge. The additional pattern presets are starting points.

## Rebuild the assembly

```bash
python -m handpack.coupler
python -m handpack.dock
python -m handpack.trim
python -m handpack.adapters
python -m handpack.assemblies
python -m handpack.assembly_step
```

Generated geometry goes into `build/cad/`. The published STEP contains the exchange mechanism, covers and device plates. The manufacturer arm and hands appear in the film. The screw threads, motor envelopes, springs and contact cartridges are at the design stage.

## What the next prototype needs to settle

Measure the collar preload before fitting a hand. The model uses about 180 N of total axial spring force and approximately 0.04 mm before the metal shoulder carries additional load. A stationary gate needs effective holding torque at the spindle. The model uses 0.08 N·m per gate. Test it with the drive unpowered and the payload restrained.
