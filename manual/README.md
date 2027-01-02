# HandPack S68

For a round joint with small ears and axial screws, see [E66](../axial/). [R66](../direct/) uses inclined side screws. S68 remains available for users with existing corner plates. Use two halves of the same joint.

[**Pair manual plates online ↗**](https://rovanji-pku.github.io/HandPack/?system=s68) · [Browse S68 devices](https://rovanji-pku.github.io/HandPack/library.html?system=s68) · [GitHub gallery](../GALLERY.md#manual-arms)

**One plate per wrist. One plate per tool. Four screws between them.**

![Teal and ivory S68 plates in three configurations](studio.jpg)

*Left to right — RM75-B + Dex3-1 R, PiPER + Sharpa Wave W01 R, and the direct Ruiyan T21 wrist cuff. The render shows the plates and shared hardware.*

[Arms](INDEX.md#arms) · [Hands and grippers](INDEX.md#hands-and-grippers) · [Model list CSV](models.csv) · [Print files](print/) · [STEP files](cad/) · [RM75-B + Dex3-1 assembly](RealMan_RM75-B__Unitree_Dex3-1_Right__S68.step) · [Pair checks](pairs.csv) · [Automatic HandPack](../README.md)

S68 is a manual, mechanical interface for bench experiments. An arm plate can stay on the wrist while you swap tool plates with a hex key. Each device keeps its own cable and electronics. The automatic rack uses a separate coupling.

**Preview status** — The [pair matrix](pairs.csv) covers the shared joint. The [device checks](references.csv) test the indicated factory interfaces separately. Use these prints for unloaded, supported fit checks with the robot powered off. Physical fit, fatigue life and payload capacity have yet to be measured.

## Choose a pair

1. Find the wrist and tool in the [index](INDEX.md). Check whether the factory flange stays on. Several revisions share one part.
2. For the interactive selector, [save the standalone HTML](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/manual/index.html) and open it locally in a current browser. It includes the 3D preview, printable files and STEP models. Select your exact revision to save a file named for it. The repository keeps one file per shared plate.
3. Download the **1:1 hole templates** from the selector. Print the SVG on A4 at actual size. Measure the 100 mm bar, then place each printed face against its device. Check the pilot, pin, bolt circle and cable exit separately. The Revo2 spokes indicate radial axes.
4. Print the [arm strip](print/fit-arm.stl) and [tool strip](print/fit-tool.stl) first. These preserve the full 68 mm locator spacing and use two sets of the common hardware. Both faces should touch by hand before any screws are tightened.

| Example | Arm plate | Tool plate | Check first |
| --- | --- | --- | --- |
| RealMan RM75-B × Unitree Dex3-1 R | [RM75-B · A01](print/Arm_RealMan_RM75-B_RM65_ECO63_ECO65_RML63_RX75_RX75S_A01.stl) | [Dex3-1 R · T02](print/Tool_Unitree_Dex3-1_Right_T02.stl) | Two palm locating holes and side cable slot |
| AgileX PiPER × Sharpa Wave W01 R | [PiPER · A03](print/Arm_AgileX_PiPER_PiPER-H_L_X_A03.stl) | [Wave W01 R · T03](print/Tool_Sharpa_Wave_W01_Right_T03.stl) | Bare joint 6 and retained Sharpa flange B |
| UR5e × BrainCo Revo2 Pro | [UR5e · A05](print/Arm_Franka_FR3_FP3_Panda_UR3e_5e_10e_16e_ROKAE_CR7_12_18_SR3_SR5_ZR6_JAKA_K1_A05.stl) | [Revo2 Pro · T06](print/Tool_BrainCo_Revo2_Pro_Touch_T06.stl) | Shoulder depth and radial driver access |

Use the **Check** column to see what was compared for each model. STEP rows link to physical interface geometry comparisons. A mesh or drawing check can establish the positions of holes while leaving the thread type or available depth open. Rows marked **Gauge** are for measurement only.

| Gauge | Reason |
| --- | --- |
| [Unitree Dex5-1](INDEX.md#t04) | The four Ø7 lands are dimensioned in plan. Their projection needs a depth measurement. |
| [Ruiyan J1-110](INDEX.md#t15) | The asymmetric bores match the detached rear cover. Confirm availability in the final assembly. |
| [Ruiyan J1-90](INDEX.md#t16) | The four-hole plate is 42 mm inside the motor assembly. A plain cup checks the Ø49.4 housing and provides no retention. |
| [Robotiq / TESOLLO](INDEX.md#t17) | The A50 pattern requires the manufacturer's through-hole coupling. Check its exact version. |
| [BrainCo RevoTron](INDEX.md#t18) | Hole centers and corner access were checked on the two connector meshes. Plug clearance is open. |
| [Ruiyan J1-120](INDEX.md#t19) | Four guide ribs locate the base plate. The source leaves the actuator interface unresolved. |

## Arm seats

The [wrist gauges](arm-gauges.csv) cover each arm entry. Models sharing a plate also share a nominal gauge. The [mesh measurements](mesh-axes.csv) report the pitch and spacing of circular boundaries in individual source meshes. A visible circle may be a counterbore. Measure thread size and depth separately.

The [STEP comparison](arm-step.csv) checks 30 manufacturer wrist solids against the published plates. The [datums](arm-datums.json) specify the source file, solid index and seating frame. Force-sensing versions that present raised pads seat on those pads, 0.50 mm above the background face. GEN72-B uses the larger cup without a dowel. ECO62-B and GEN62-B-C4 both show an Ø41 bolt circle in STEP. Check the exact hardware before relying on the ECO2 drawing in the ECO62 folder.

| Wrist | Profile | Feature on the printed face |
| --- | --- | --- |
| RealMan Ø49 | [A01](INDEX.md#a01) | Ø17.3 pilot and a shallow cup over the Ø57 rim |
| RealMan Ø41 | [A02](INDEX.md#a02) | Ø9.3 pilot, 1.3 mm reach. Confirm the drawing revision |
| RealMan GEN72-B | [A09](INDEX.md#a09) | Ø62.7 cup, no pin in this revision |
| PiPER / NERO | [A03](INDEX.md#a03) / [A04](INDEX.md#a04) | Raised pads, 1.5 mm above the plate. Verify the bare reducer and travel stop |
| Franka, UR e-Series, ROKAE and JAKA | [A05](INDEX.md#a05) | Ø30.8 pilot, 2.4 mm reach |
| AGIBOT G2 / FR3 v2 | [A06](INDEX.md#a06) | Shorter 1.3 mm pilot and side index |
| UR20 / UR30 and large ROKAE wrists | [A07](INDEX.md#a07) | Ø49.3 pilot and six M8 clearance holes |
| UFACTORY xArm | [A08](INDEX.md#a08) | Four main holes, two auxiliary holes and a Ø6 index pocket |

## Bare wrist or factory adapter

Look at the hardware on the hand before choosing a plate. The selector can switch between the two mounting states on the same Ruiyan model. Use **View face** to see the device side. The two paths use different screws.

| Device | Bare wrist | With the factory part in place |
| --- | --- | --- |
| Ruiyan RY-H1 (16) | [T22](INDEX.md#t22) · Ø32 stem, six radial holes | [T20](INDEX.md#t20) · Ø36 flange |
| Ruiyan RY-H1 (16) A2, H2, H5 | [T21](INDEX.md#t21) · Ø34 socket, five radial holes | [T11](INDEX.md#t11) · Ø34 adapter |
| Ruiyan RY-H7 | [T21](INDEX.md#t21) · Ø34 socket, five radial holes | [T14](INDEX.md#t14) · Ø48 TT adapter |
| Ruiyan RY-H2 A1 / W0611 | [T24](INDEX.md#t24) · six axial screws | [T12](INDEX.md#t12) · six radial screws |
| Ruiyan RY-H6 S611 | [T25](INDEX.md#t25) · six axial screws | [T13](INDEX.md#t13) · six radial screws |
| Wuji Hand 2.1 / 2.2 | [T26](INDEX.md#t26) · square pattern | [T08](INDEX.md#t08) · slotted flange |
| Wuji Hand 2.3 | [Right T27](INDEX.md#t27) or [left T28](INDEX.md#t28) · three holes | [T08](INDEX.md#t08) · slotted flange |
| AGIBOT OmniHand Pro 2025 L / R | [T23](INDEX.md#t23) · Ø38.2 socket and two pins | [T09](INDEX.md#t09) only for flange 230100169901 |

**T21.** Slide five plain M3 nuts into the open pockets at the tip of the Ø29.3 post. Keep the flats against the guide walls. Align the port with the split in the outer cuff. The 2 mm wrist wall sits between the post and the Ø34.7 seat. The wider opening clears the connector housing. Fit the radial screws through the five scallops. A tip must pass the nut and stay outside the Ø18 cable passage. Verify countersink depth and screw length on the actual wrist.

**T22.** Slide the original H1(16) three-lobed stem into the annular slot. The Ø22.3 inner support now reaches 6.5 mm along the Ø23 inside wall. The Ø32.7 outer cuff reaches 6.65 mm. Nominal radial running clearance is 0.35 mm per side. Keep the Ø19 cable passage clear. Seat by hand, then start the six radial screws from the outside. Confirm the thread and depth on the original part. The shoulders limit deflection. The screws retain the wrist.

**T23.** Load four M4 nuts into the D-shaped post, align the two pin pockets and insert the hand. Follow the positions of the four factory radial holes. Check screw and plug reach with the hand supported.

**T12 and T13.** Leave the axial screws that retain the original 5 mm ring in place. The printed cuff uses a second set of six radial holes. Their axes sit 2.2 mm from the exposed face. Confirm M2.5 threads in the Ø2.05 features and check actual depth before inserting a screw. The 4.15 mm radial grip gives 1.85 mm nominal entry with a 6 mm screw. Align the rounded end of the keyed port with +X on T12 or +Y on T13 before lowering the cuff. Two straight rails and a tapered pad fit inside the port. See the [terminal and seating checks](../adapters/RINGS.md#ruiyan-h2-and-h6-with-the-original-ring).

**T24 through T28.** Remove the external flange and keep the factory inner mount where fitted. T24 uses six M2.5 positions on Ø24. On T24, six inner arcs fit between the screw bosses. T25 clears the central projection with a deep relief and four short internal guides. Both have [tapered external supports](../adapters/RINGS.md#ruiyan-h2-and-h6-after-ring-removal). T26 uses four holes at the corners of an 18.032 mm square. On T27 and T28, the single upper hole changes sides. The [inner face tests](palm-step.csv) check the axial bores and the material around each bore. Reproduce with `python -m manual.palm_fit /path/to/step` and the source files in [face-datums.json](face-datums.json).

The [bare wrist checks](bare-wrists.csv) use the wrist component extracted from each full hand STEP. The [registration table](wrist_fit.py) records the component index, origin and clocking. Run `python -m manual.wrist_fit /path/to/assemblies` with the STEP files named after the first CSV column plus `.step`. The test checks six axial positions, radial bore paths and a positive seating stop. Loose wiring, thread strength and the rest of the moving hand require separate checks.

**T29 through T31.** T29 uses the five side holes on the exposed Wave W01 right wrist A. T30 uses the six on wrist B, with two additional reliefs at ±Y. Both leave the cable side at −X. T31 receives the D-shaped PiPER nose after removing the original converter. Check the [native interfaces](../adapters/RINGS.md#sharpa-wave-w01) and [socket measurements](../adapters/results/socket_checks.csv). Retained flange B still uses T03. The PiPER converter still uses T01.

## Orientation and reference frames

The [mount checks](reference.py) and [bare-wrist checks](wrist_fit.py) place each original component with rotations and translation. Both objects can then be expressed in a positive-depth inspection frame. [Tripod tests](test_frames.py) verify that the installed source transforms preserve handedness and put the depth axis along −Z. The Wave and PiPER comparisons use separately registered right-handed mesh frames.

The exposed [PiPER and NERO wrist tests](wrist-mesh.csv) compare five original arm meshes with both S68 and R66. Each check uses seven approach positions, a 0.05 mm seating test and six shaft probes. The R66 rows include the inclined bit approach. Run `python -m manual.wrist_mesh /path/to/parts` with the [C05 filenames](../adapters/catalog/mesh_registrations.json).

## Seats for thin rims

Each ring seats axially against a flat shoulder. A pilot on the inside and a cup on the outside limit sideways movement. Nominal radial clearance is 0.35 mm per side. Screws supply retention. The lips have lead-in bevels and do not squeeze the factory ring during assembly.

| Factory part retained | Plate | Pilot OD | Cup ID | Detail |
| --- | --- | ---: | ---: | --- |
| Ruiyan RY-H1 (16) | [T20](INDEX.md#t20) | 18.3 | 36.7 | Original Ø36 ring |
| Ruiyan RY-H1 (16) A2, H2, H5 | [T11](INDEX.md#t11) | 17.3 | 34.7 | Smaller shoulder, same six screws |
| Ruiyan RY-H2 A1 / W0611 | [T12](INDEX.md#t12) | 17.3 across rails | 30.7 | 3.6 mm engagement, rounded end +X |
| Ruiyan RY-H6 S611 | [T13](INDEX.md#t13) | 13.3 across rails | 25.7 | 2.35 mm engagement, rounded end +Y |
| Ruiyan RY-H7 TT | [T14](INDEX.md#t14) | 17.3 | 48.7 | Eight axial paths |
| AGIBOT 230100169901 | [T09](INDEX.md#t09) | 62.7 | 69.7 | Shoulder seats inside the recess, with 0.4 mm under the lip |

PiPER uses an internal arc through 226° of its groove and a continuous outer lip. The W01 pilot is solid, so T03 clears it with a recess and guides the four mounting ears with separate arcs. Revo2 uses a two-step outer sleeve and a pocket behind the enclosed terminal face. Keep the cable plenum free for the plugs.

For each [reference STEP](references.csv), the model is placed 0.005 mm off the nominal face. An axial probe checks each indicated hole. A separate 0.05 mm overtravel must intersect the seating surface. This catches a false pass from a floating model. Download the original files through the [index](INDEX.md), name them as in the reference column and run `python -m manual.reference /path/to/reference/files`. The repository distributes the measurements and our plates only.

## Assemble the joint

| Common hardware | Quantity | Nominal size |
| --- | ---: | --- |
| Fully threaded socket-head screw | 4 | M4 × 20, 0.7 pitch, 3 mm hex drive |
| Flat washer under head | 4 | Ø4.3 ID × Ø9 OD × 0.8 |
| Plain hex nut | 4 | M4, 7 across flats, 3.2 high |

**Print.** STL units are mm. The meshes are oriented for the bed. Start with 0.2 mm layers and four perimeters for a fit sample. Inspect bridges over recesses in the slicer and add removable support where needed. Clear the nut wells, flatten any first-layer lip and measure the holes. Adjust hole compensation locally to preserve pitch.

**Mount each half.** Seat the four M4 nuts at the bottom of the arm's rear hex pockets before the wrist covers them. The pockets prevent rotation. Hold the nuts against the seats during assembly, especially on A07. Use the native hardware in the [index](INDEX.md) and the length rules below. Keep all device hardware below the shared face. Support the tool and route its lead clear of the joint.

**Join.** Match the two raised rings to the round and elongated sockets. Bring the faces together. Insert the four screws with washers from the tool side, start all four by hand and snug them evenly in a cross pattern. Stop if the faces rock or the plastic deforms. Support the tool before undoing any screws.

### Size the device screws

- **Socket head into a tapped device.** Subtract the listed plate grip from the under-head length to get nominal entry at a flat face. On A01 an M4 × 10 gives 3.5 mm nominal entry. Check the actual blind depth, tap and end clearance first. On T04, add the projection height to entry if the tap starts at the raised land.
- **Through the factory flange into a nut.** Place the specified nut in the central group of hex pockets on the joint face. Measure from the factory screw seat to the printed device face, including washers. Add the distance from the printed seat to the joint plane, normally 10 mm or 16.9 mm on T09. The remaining gap from the screw tip to the joint must be positive and smaller than the nut setback in the index. Account for countersunk head length where applicable.
- **Radial sleeve.** T05 and T06 use four M3 × 8 screws from the sides. The flat seats at R24.6 give 2.4 mm nominal engagement into a centered Ø38 stem. Check that actual entry remains under 3 mm and the shoulder seats fully.

If the original screw heads, plugs, dowels or driver cannot clear the housing, revise the device face before mounting. No OEM torque specification or automatic coupling load result transfers to a printed S68 plate.

## Interface dimensions

STEP uses the assembled coordinate system. Look from the arm toward the tool along −Z. The shared plane is Z = 0. Angles increase counterclockwise from +X. Values are in mm.

| Feature | Geometry |
| --- | --- |
| Shared fasteners | Ø4.6 through at X = ±34, Y = ±34 |
| Arm keys | Two hollow Ø10 rings at Y = +34, projecting 1.55 with a tapered lead |
| Tool seats | Ø10.65 × 2 deep at X = −34. At X = +34 the pocket has 0.8 extra length along X |
| Nut seats | 7.4 across flats, bottom at Z = +5. Screw ends at +9.2 with the specified washer |
| Device faces | Arm +11, A03 / A04 +12.5, A07 +14. Tool −10 before any sleeve or raised seat |

The relieved pocket accommodates small pitch errors. The two plain corners block a quarter or half turn. The common joint has no electrical contacts.

## Add a device

Start from the nearest entry in [catalog.json](catalog.json). Provide the hardware revision, a public source and the face being measured. Use `pattern` for pitch diameter, count and start angle, or `coords` for explicit XY centers. Record the through bore, optional pin pockets and native fastener mode. Keep the shared features in [parts.py](parts.py) fixed.

Run from the repository root with Python 3.12.

```bash
python -m pip install -r requirements-cad.txt
python -m manual.build
python -m manual.verify
python -m manual.arm_fit
python -m manual.pack
python -m unittest manual.test_catalog
```

For the optional wrist checks, use `python -m manual.arm_step /path/to/step` and `python -m manual.mesh_axes /path/to/meshes`. Use the local filenames in the CSVs. The printed pilots are on the device side. On a plate with features on both faces, support the plate body in the slicer and verify that the first layer spans a stable base.

For the [surface checks](surface-checks.csv) install Shapely and manifold3d, then run `python -m manual.surface_fit /path/to/meshes`. These tests use the original [C04 models](../docs/credits.md) and the Franka and BrainCo meshes listed in the device index. A blank overlap field means the vendor mesh is open. The corner clearance test still measures projected distance to a 9 mm head and washer envelope and a 4 mm driver envelope over the first 35.2 mm beyond the head.

The build writes STEP and STL for every plate and two test strips. Verification reads the files back, checks single solids and closed meshes, probes the modeled fastener seats and sweeps all pairings with Open CASCADE solid intersections. The [matrix](pairs.csv) records overlap volumes. The acceptance threshold is 0.0001 mm³. Rotating T02 against A01 by 90°, 180° and 270° produces 91.4, 182.8 and 91.4 mm³ of interference. Device bodies, cables and print distortion are outside this common-joint test.

The browser uses [Three.js and OrbitControls](web/THREE-LICENSE.txt) with local mesh buffers. Edit [the template and scripts](web/) and run `python -m manual.pack` to regenerate the standalone HTML. To recreate the studio image, run `blender -b --factory-startup -P manual/render.py` with Blender 4.5 after packing the viewer.
