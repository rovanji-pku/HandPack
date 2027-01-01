# Nested wrist seats

[Model index](INDEX.md) · [Arm and tool plates](FAMILIES.md) · [Section and exploded views](https://rovanji-pku.github.io/HandPack/) · [Reference checks](results/ring_checks.json)

The first update addresses the original Ruiyan wrist inserts. An inner land resists inward deflection while an outer cuff limits outward motion. The device shoulder sets depth. Original screws still retain the joint. Slip clearances accommodate assembly and manufacturing differences. There is no interference fit or spring preload.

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

## Fit evidence

The [seven-position sweep](results/ring_checks.json) uses 12, 8, 5, 3, 1, 0.25 and 0.005 mm of extra axial separation. The stop check advances the original part 0.05 mm past its datum. The comparison uses the mounted solids listed in [the source registrations](catalog/registrations.json). Probe tests check the pilot and the screw access geometry. The cable gauge is a reserved path. Real connector shells, deformation, tolerance extremes and tightening loads still require an actual supported fit trial.

The [S68 T22](../manual/INDEX.md#t22) has a 6.5 mm inner support and a 6.65 mm outer cuff. Its Ø22.3 and Ø32.7 lands leave 0.35 mm radial allowance on the nominal three-lobed wrist. The extra clearance is for a printed fit trial.
