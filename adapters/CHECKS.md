# What the model checks establish

[Device index](INDEX.md) · [Assembly](ASSEMBLY.md) · [Repeat the checks](BUILD.md)

The [model table](models.csv) links each choice to its sources. Counts refer to different things. One hand can have two mounting configurations. A shared factory adapter can serve several models. A reference check covers the selected geometry in the stated orientation.

## Evidence labels

| Label | Evidence |
| --- | --- |
| STEP | A referenced solid or a closed surface shell has been registered to the plate. This can be an adapter, wrist, palm base or terminal link. |
| MESH | A watertight manufacturer mesh has been registered to the plate. Thread details can be missing from a visual model. |
| PROFILE | A mating profile was reconstructed from a drawing or compared against the adapter it would replace. |
| SURFACE | The visible surfaces support measurements. There is no solid contact result for that wrist. |
| DRAWING | A dimensioned reference gives the proposed pattern. |
| PATTERN | A named standard or integration note supports the candidate. Check the entire physical face. |
| GAUGE | Measurement only. Some of these checks include an original solid, but retention or the exposed attachment plane is unresolved. |
| HOLD | No device plate released. A revision, interface drawing or mounting datum is missing. |

## 1. Device contact

[96 STEP cases](results/native_geometry.csv) · [STEP placements and sources](catalog/registrations.json) · [12 mesh cases](results/mesh_geometry.csv) · [Mesh placements and sources](catalog/mesh_registrations.json)

A registration records the source, file digest, local origin, orientation and the solids used. The comparison preserves handedness. It translates a reference 0.005 mm away from the seat to avoid coincident Boolean faces. A second position moves it 0.050 mm past the seat. Each case must have less than 0.0001 mm³ of intended-pose overlap and more than 0.020 mm³ of material at overtravel. That second test detects an unloaded gap.

Cylindrical probes test the specified hole paths at the stated core or clearance diameter. A larger probe must also meet surrounding stock. A ray passing through free space cannot count as a hole. The STEP check uses radial expansions of 0.733 mm, then 0.400 or 1.000 mm if a coincident edge makes the Boolean ambiguous. The mesh check increases the diameter by 1.70 mm. Each probe needs more than 0.005 mm³ of surrounding stock for STEP or 0.010 mm³ for mesh. The housing-only T49G case has zero bore probes by design.

The [profile checks](results/profile_checks.json) compare T38O and T38I against sections of their original **male** adapters. Original female hand cavities are absent from those comparisons. The two drawing gauges use the pictured Revo 1 and RH56 dimensions. A clean comparison leaves connector, real thread and assembly-order checks open.

## 2. Plate, fasteners and rack

| Check | Scope |
| --- | --- |
| [Inside and outside supports](results/ring_checks.json) | Ten original wrist or ring references at seven insertions and a positive stop. Driver and cable passages on T30R and T32R. [Seat dimensions](RINGS.md) |
| [H2 and H6 after ring removal](results/palm_guides.json) | Six or four internal sectors, a flared outside, a positive stop, ten approach positions and eight lateral offset cases for each of nine installations. |
| [Retained H2 and H6](results/retained_rings.json) | Three original wrist assemblies across C05, R66 and S68. Nine insertion steps each, a positive stop, five wrong rotations, side screw access and a cable window. |
| [PiPER groove](results/piper_support.json) | Converted and bare gripper faces, rib and cup material probes, the stop and six mounting screws. |
| [Wave and PiPER sockets](results/socket_checks.csv) | Ten mounting paths, 120 insertion positions and material tests on both sides of the original wall. Includes the arm-side [A40G countersink gauges](library/access/A40G.step). |
| [OmniHand Pro](results/pro_wrist.json) | Six native solids per hand at seven positions on C05, R66 and S68. A separate sleeve test detects interference at the front lip and behind it. |
| [O12 skirt](results/o12_skirt.json) | The same retained 230100169901 reference fits C05 T50O and both T09 plates at ten insertion positions. Hardware gauges verify the four axial head paths and the rear access windows. The T50 with S63 and the T50O entries count as two registration cases for one file. |
| [Module geometry](results/library.json) | Single-solid plates, STEP round trip and within-module material intersections. |
| [Driver access](results/access.csv) | Thirteen plates with separate [inspection solids](library/access/). Smooth shanks and straight drivers check seats and approach within the plate. T23W shows the right-hand subset. |
| [Station](results/station_checks.json) | Each complete side module against the locked C04 coupling and receiver. Threshold 0.00005 mm³. |
| [Exchange path](results/exchange_path.csv) | 891 module poses against the C04 receiver. Sixteen samples cover sliding out to −125 mm with the gates open and five more cover the lift. The arm-side modules and R50 also use eight closed-gate axial samples. The test checks the added parts at discrete positions. |
| [Module matrix](results/pairings.csv) | Eight arm modules × 29 tool modules. Reports face span and a separating distance along Z. Includes gauges. These 232 rows reuse the common-side checks. |
| [Locked examples](results/examples.json) | Six complete CAD stacks, with all cross-part intersections checked and the exported STEP assemblies imported again. |
| [Wrist housings](results/wrist_clearance.json) | Thirty-one registered terminal solids tested against the C04 receiver at axial offsets 0, 6, 16, 32 and 48 mm. The extra 0.005 mm registration gap applies. |
| [Riser](results/riser.json) | The Ø88 shoulder cylinder intersects both stock cheeks. R50 adds 52 mm and clocks the wrist 22.5°. The raised case clears the cylinder test. |

CR7, CR12 and CR18 touch the rail in the short installation. SR3 and ZR6 touch the cheeks. All five clear the sampled positions with R50. A complete robot needs additional checks of its upstream links, cable loops, neighbouring tools, the approach between samples and the actual locking sequence. See the [C04 contact simulation](../docs/validation.md) for the original rack experiment.

### Findings that change the hardware choice

- The ECO62 folder contains a drawing labelled ECO2. The ECO62-B and GEN62-B-C4 solids show the smaller Ø41 circle. GEN72-B has a centre recess and no visible peripheral dowel bore.
- The CR20-20 figure and model show six cores on Ø80. The accompanying text describes four M8 holes. Match the actual wrist before drilling.
- The Wuji 2.3 outer plate has more openings than one side uses. Left and right wrists need different three-hole subsets.
- The RY-J1-0102-90 four-hole pattern is 42 mm behind the end of the motor housing. T49G checks the outside only.
- H2-A1, H2-W0611 and H6 use axial screws to retain their original rings. The retained version uses the independent radial holes. Both the isolated rings and the installed wrist pieces were tested.
- The Linker Hand L20 Lite reference has Ø3.4 bores. It cannot receive the T49 M4 shanks as drawn.

## 3. Three-axis load demand

[Signed gravity cases](results/static_demand.csv) · [Calculation](source/load_cases.py)

The screening case puts **3 kg of tool and workpiece** at (0, 0, −200 mm) relative to the common coupling. For each of the six signed axis directions, the script adds the masses and first moments of modelled HandPack solids, then evaluates the wrench about the arm-side attachment plane. Gravity is 9.80665 m/s². The 1,404 rows include R50 and S63 options where applicable and exclude measurement gauges. A retained factory part belongs in the 3 kg allowance. Use a fresh load case if the measured centre of mass, base plane or mass differs.

| Case | Modelled hardware | Total force | Bending about Y under +X gravity |
| --- | ---: | ---: | ---: |
| Tool and workpiece at the coupling, without the changer | — | 29.42 N | −5.88 N·m |
| A49 + T38 at the wrist face | 0.875 kg | 38.00 N | −6.64 N·m |
| A50 + R50 + T18W at the wrist face | 1.073 kg | 39.94 N | −8.66 N·m |

These are static requirements. Electrical envelopes, missing hardware, free leads, external harness pull and dynamic motion are outside this calculation. No plate has a verified working load. Confirm the robot’s flange limits, fastener engagement, preload, radial pullout, key bearing, deflection, fatigue and a supported proof test on the exact hardware before lifting.

## 4. Signal path

C05 retains the two external arm leads and the geometry of the C04 contact insert. The coloured volumes reserve room for power, communications, termination and local routing. The model index assigns no working transceiver, voltage, pin map or protocol. Plan isolation, cold mating, inrush protection, wire bend radius and thermal paths per device. The [C04 software preview](../docs/electrical.md) documents a separate experiment.
