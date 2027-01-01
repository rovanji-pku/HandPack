# Nested wrist seats

[Model index](INDEX.md) · [Arm and tool plates](FAMILIES.md) · [Section and exploded views](https://rovanji-pku.github.io/HandPack/) · [Reference checks](results/ring_checks.json)

An inner land resists inward deflection while an outer cuff limits outward motion. The device shoulder sets depth. Original screws still retain the joint. Slip clearances accommodate assembly and manufacturing differences. There is no interference fit or spring preload.

All dimensions are nominal millimetres. Inside and outside refer to the two faces of the supplier wall.

| Mount | Factory ID / OD | Inner support OD | Outer support ID | Nominal radial gaps inside / outside |
| --- | ---: | ---: | ---: | ---: |
| [T30R](library/tools/T30R/plate.step) · H1(16)-A2, H2, H5 and H7 direct | 30 / 34 | 29.80 | 34.34 | 0.10 / 0.17 |
| [T32R](library/tools/T32R/plate.step) · H1(16) direct, three lobes | 23 / 32 | 22.68 | 32.24 | 0.16 / 0.12 |
| [T26](library/tools/T26/plate.step) · matching Ø34 adapter | 18 / 34 | 17.72 | 34.36 | 0.14 / 0.18 |
| [T26L](library/tools/T26L/plate.step) · matching Ø36 adapter | 19 / 36 | 18.72 | 36.36 | 0.14 / 0.18 |
| [T34](library/tools/T34/plate.step) · TT gauge only | 18 / 48 | 17.66 | 48.40 | 0.17 / 0.20 |

T30R uses a 7.35 mm outer guard around the 8.55 mm post. Five open tool windows line up with the wrist screws. The cable side has a 22 mm interruption around the 12.8 mm opening. [Inspect the driver and exit volumes](library/access/T30R.step).

T32R retains its 8.15 mm outer projection. The new internal land projects 7.25 mm from the bottom of the socket. A 7.5 mm projecting factory stem enters a 7.85 mm cavity before the shoulder seats. The Ø19 central passage stays free. [Inspect the six screws and the cable passage](library/access/T32R.step).

T26 and T26L use the same Ø26 six-hole circle. The different pilots protect the ring wall on the smaller and larger original adapters. Preserve the 14.2 mm and 14.8 mm central openings respectively. The T34 gauge retains its measurement-only status.

## PiPER two-finger gripper

[Retain the converter in 3D](https://rovanji-pku.github.io/HandPack/?hand=agilex-piper-stock-two-finger&handMount=keep&view=plate&mate=1&cut=1) · [Remove it in 3D](https://rovanji-pku.github.io/HandPack/?hand=agilex-piper-stock-two-finger&handMount=direct&view=plate&mate=1&cut=1) · [Four mounting paths](results/piper_support.json)

- [T27](library/tools/T27/plate.step) retains the original converter. A Ø57.40 cup surrounds the rim. Inside it, two 2.85 mm tall ribs follow the annular groove from 65° to 111° and 129° to 295°. The limit screw sits at 120° in the opening between them. Fasten the converter before the end cap.
- [T40G](library/tools/T40G/plate.step) receives the D-shaped nose directly. A Ø23.60 core projects 5.05 mm into the Ø40.38 pocket. The cap shoulder still seats at the lip. The Ø19 opening through the core remains clear in the adapter. Check its alignment with the actual cable route. The four M3 × 14 trial tips stop at R13, 1.20 mm outside the core.
- [R66 T01](../direct/INDEX.md#hands-and-grippers) and [S68 T01](../manual/INDEX.md#t01) use the retained converter. A Ø57.70 guide and a 226° rib follow the outer rim and inner groove. The converter datum is rotated 60° relative to T27. The native artwork and the location of the stop follow the selected plate.

The four paths use ten axial samples each. At ten azimuths per path, three small blocks verify that the inner guide, original part and outer guide have material in the intended order. The visual mesh checks include the six modelled countersunk screws and stop on T27. The assembly faces of T27 and T40G stay at Z = −29 and −35.5 mm.

## Fit evidence

The [seven-position sweep](results/ring_checks.json) uses 12, 8, 5, 3, 1, 0.25 and 0.005 mm of extra axial separation. The stop check advances the original part 0.05 mm past its datum. The comparison uses the mounted solids listed in [the source registrations](catalog/registrations.json). Probe tests check the pilot and the screw access geometry. The cable gauge is a reserved path. Real connector shells, deformation, tolerance extremes and tightening loads still require an actual supported fit trial.

The [S68 T22](../manual/INDEX.md#t22) has a 6.5 mm inner support and a 6.65 mm outer cuff. Its Ø22.3 and Ø32.7 lands leave 0.35 mm radial allowance on the nominal three-lobed wrist. The extra clearance is for a printed fit trial.
