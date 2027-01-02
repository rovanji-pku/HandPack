# Nested wrist seats

[Model index](INDEX.md) · [Arm and tool plates](FAMILIES.md) · [Section and exploded views](https://rovanji-pku.github.io/HandPack/) · [Reference checks](results/ring_checks.json)

An inner land resists inward deflection while an outer cuff limits outward motion. The device shoulder sets depth. Original screws still retain the joint. Slip clearances accommodate assembly and manufacturing differences. There is no interference fit or spring preload.

## Choose the wrist before the plate

Use the model and the part left on the hand together. **Read plate IDs within their system.** For example, T24 on the automatic wrist retains an H2 A1 factory ring, while T24 on the direct joint fits the same hand after removal. E66, R66 and S68 use the same device suffixes. Fit both halves of one system together.

E66 keeps the inner supports. Small openings in the raised guards of A01, A09, T01 and T07 admit the axial nuts or screw heads. Some device features rotate about +Z to leave room at the rim. Check the [E66 angle and assembly order](../axial/INDEX.md) for each mounting state. The reference reports below cover the systems named in each report. See [15 E66 sections and support checks](../axial/SEATS.md), [E66 reference checks](../axial/references.csv) and [fastener access](../axial/access.csv) for the axial joint.

| Hand and revision | Original part on the hand | C05 automatic | E66 / R66 / S68 direct |
| --- | --- | --- | --- |
| Ruiyan H1(16) | Ø36 ring | T26L | T20 |
| Ruiyan H1(16) | Exposed three-lobed stem | T32R | T22 |
| H1(16)-A2, H2 or H5 | Ø34 ring | T26 | T11 |
| H1(16)-A2, H2, H5 or H7 | Exposed Ø34 socket | T30R | T21 |
| H7 TT | Ø48 coupler | T34 · gauge | T14 |
| H2 A1 or W0611 | Original 5 mm ring | T24 | T12 |
| H2 A1 or W0611 | Ring removed | T24D | T24 |
| H6 S611 | Original 5 mm ring | T20 | T13 |
| H6 S611 | Ring removed | T20D | T25 |
| PiPER two-finger | Converter installed | T27 | T01 |
| PiPER two-finger | Exposed D-shaped nose | T40G | T31 |
| Wave W01 R | Exposed A / B wrist | T40A / T40B | T29 / T30 |
| Wave W01 R | Original B flange | T50 | T03 |
| OmniHand O12 | 230100169901 installed | T50O or T50 + S63 | T09 |
| OmniHand Pro 2025 L or R | D-shaped wrist | T38P | T23 |
| Revo 2 Basic | Exposed Ø38 stem | T38 | T05 |
| Revo 2 Advanced (Pro) / Touch | Exposed Ø38 stem | T38 | T06 |

[Choose an automatic plate](INDEX.md) · [Choose an E66 plate](../axial/INDEX.md) · [Match an existing R66 plate](../direct/INDEX.md) · [Match an existing S68 plate](../manual/INDEX.md)

## Circular wrists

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

## Ruiyan H2 and H6 with the original ring

[H2 automatic](https://rovanji-pku.github.io/HandPack/?hand=ruiyan-ry-h2-a1&handMount=keep&view=plate) · [H2 axial](https://rovanji-pku.github.io/HandPack/?system=e66&hand=ruiyan-ry-h2-a1&handMount=keep&view=plate) · [H2 round](https://rovanji-pku.github.io/HandPack/?system=r66&hand=ruiyan-ry-h2-a1&handMount=keep&view=plate) · [Nine installation checks](results/retained_rings.json)

![Section through the three inner supports and the outer cup at 0.60 mm depth](retained.svg)

Keep the 5 mm factory ring on the palm. Keep its axial fasteners installed. The outer cup surrounds the ring while two straight rails and a short curved pad enter the irregular opening. The rails back the two flats. The curved pad stops a wrong orientation that would still align the six side holes.

| Retained wrist | C05 | E66 / R66 / S68 | Inner faces | Rail depth | Clear lead gauge |
| --- | --- | --- | --- | ---: | --- |
| H2 A1 and W0611 | [T24](library/tools/T24/plate.step) | [T12](../manual/INDEX.md#t12) | Y = ±9 | 3.60 | 6.70 × 12.70 |
| H6 S611 | [T20](library/tools/T20/plate.step) | [T13](../manual/INDEX.md#t13) | X = ±7 | 2.35 | 10.80 × 7.80 |

**Orient the opening first.** Looking along −Z, the round end points toward +X on H2 and +Y on H6 in the C05, R66 and S68 frames. E66 rotates the device by 30°, placing the rounded end at 30° on T12 and 120° on T13. The rail coordinates above are local to the device. The H6 terminal starts about 1.7 mm below the exposed face. The short rails pass on either side. The 1.85 mm curved pad follows the relief in the end of the opening. If a cap blocks a pad, stop and check the ring revision.

The straight rails leave 0.18 mm per side on C05 and 0.35 mm on the printed plates. The cups leave 0.175 and 0.35 mm respectively. The new Ø14 and Ø11.2 bores include a chamfered rectangular lead window. The gauges check a straight corridor to 4.25 mm into H2 and 1.50 mm into H6. Measure the plug, wire bend and strain relief separately.

Seat the parts without force. The six radial holes sit 2.2 mm from the face. Verify that the original Ø2.05 features accept M2.5 threads. The 6 mm trial screw has 1.85 mm of nominal entry. Check thread depth before choosing the production screw.

## Ruiyan H2 and H6 after ring removal

[H2 A1](https://rovanji-pku.github.io/HandPack/?system=r66&hand=ruiyan-ry-h2-a1&handMount=direct&view=plate) · [H2 W0611](https://rovanji-pku.github.io/HandPack/?hand=ruiyan-ry-h2-w0611&handMount=direct&view=plate) · [H6 S611](https://rovanji-pku.github.io/HandPack/?system=r66&hand=ruiyan-ry-h6-s611&handMount=direct&view=plate) · [Seating and offset checks](results/palm_guides.json)

![R66 for H2, with the original ring on the left and after removal on the right](h2-seats.jpg)

**H2 A1 and W0611.** On the left, R66 T12 fits the original ring. On the right, R66 T24 reaches the palm directly. Six inner arcs enter the spaces between the screw bosses. The outside widens toward the palm, so each guard opens gradually toward its tip. The printed seat spreads over the exposed rim while keeping the original 1.4 mm step height.

![Automatic H6 plates, T20 on the left and T20D on the right](h6-seats.jpg)

**H6 S611.** T20 retains the ring. T20D receives the exposed connector. Four short arcs fit inside the wrist at 58°, 122°, 238° and 302°. Each has a corresponding support outside. Two more outer pads limit lateral movement. The inner arcs continue through the recess to a solid root. The terminal is 3.30 mm proud of the seat. The recess is 3.65 mm deep on C05 and 3.90 mm on the printed parts.

| Bare face | Automatic | E66 / R66 / S68 | Inner depth | Radial clearance at the inner arc, metal / print | Axial holes |
| --- | --- | --- | ---: | ---: | --- |
| H2 A1 or W0611 | [T24D](library/tools/T24D/plate.step) | [T24](../manual/INDEX.md#t24) | 3.65 | 0.20 / 0.35 | 6 × M2.5 on Ø24, first at 30° |
| H6 S611 | [T20D](library/tools/T20D/plate.step) | [T25](../manual/INDEX.md#t25) | 1.08 | 0.20 / 0.35 | 6 × M2 on Ø20, first at 0° |

On E66 T24 and T25 add 30° to the tabulated native angles, including the hole pattern. Keep the four common screws at their E66 positions.

All nine installations in the earlier study use the exposed original STEP components, including the H6 terminal. The [check](source/palm_check.py) samples ten axial positions, checks the screw-core paths and tests lateral offsets in ±X and ±Y before inserting the screws. Offsets of 0.08 mm cleared the guides. A 0.95 mm offset produced an interference in every direction. These two samples describe the bare wrist at nominal dimensions. Measure clearance, thread engagement and the connector on a physical unit.

## PiPER two-finger gripper

[Retain the converter in 3D](https://rovanji-pku.github.io/HandPack/?hand=agilex-piper-stock-two-finger&handMount=keep&view=plate&mate=1&cut=1) · [Remove it in 3D](https://rovanji-pku.github.io/HandPack/?hand=agilex-piper-stock-two-finger&handMount=direct&view=plate&mate=1&cut=1) · [Four mounting paths](results/piper_support.json)

- [T27](library/tools/T27/plate.step) retains the original converter. A Ø57.40 cup surrounds the rim. Inside it, two 2.85 mm tall ribs follow the annular groove from 65° to 111° and 129° to 295°. The limit screw sits at 120° in the opening between them. Fasten the converter before the end cap.
- [T40G](library/tools/T40G/plate.step) receives the D-shaped nose directly. A Ø23.60 core projects 5.05 mm into the Ø40.38 pocket. The cap shoulder still seats at the lip. The Ø19 opening through the core remains clear in the adapter. Check its alignment with the actual cable route. The four M3 × 14 trial tips stop at R13, 1.20 mm outside the core.
- [E66 T01](https://rovanji-pku.github.io/HandPack/?system=e66&hand=agilex-piper-two-finger-gripper&handMount=keep&view=plate&mate=1), [R66 T01](../direct/INDEX.md#hands-and-grippers) and [S68 T01](../manual/INDEX.md#t01) use the retained converter. A Ø57.70 guide and a 226° rib follow the outer rim and inner groove. The converter datum is rotated 60° relative to T27. The native artwork and the location of the stop follow the selected plate.

The four paths use ten axial samples each. At ten azimuths per path, three small blocks verify that the inner guide, original part and outer guide have material in the intended order. The visual mesh checks include the six modelled countersunk screws and stop on T27. The assembly faces of T27 and T40G stay at Z = −29 and −35.5 mm.

The matching arm-side [A40G](library/arms/A40G/plate.step) retains the original 10.5 mm converter. Four 64° arcs surround the outside of that converter. The D pilot enters its centre. Leave the four intervening windows clear for the original countersinks. The [trial envelope](library/access/A40G.step) has a 90° head with Ø6 maximum diameter and 14 mm overall length. The smaller cylinder inside the tap represents thread engagement. Verify the head, actual thread and seat depth before choosing a fastener.

For [E66 T31](https://rovanji-pku.github.io/HandPack/?system=e66&hand=agilex-piper-two-finger-gripper&handMount=direct&view=plate&mate=1), [R66 T31](https://rovanji-pku.github.io/HandPack/?system=r66&hand=agilex-piper-two-finger-gripper&handMount=direct&view=plate&mate=1) or [S68 T31](../manual/INDEX.md#t31), remove the original converter. A Ø23.30 core enters the nose. The cup opens to Ø40.70 and has a flat at X = −18.35. Its shoulder is 6.50 mm above the plate. Check the four M3 × 14 positions with the cap fully seated.

## Sharpa Wave W01

[Wrist A](https://rovanji-pku.github.io/HandPack/?hand=sharpa-wave-w01-right-wrist-a&handMount=direct&view=plate&mate=1&gap=45) · [Wrist B](https://rovanji-pku.github.io/HandPack/?hand=sharpa-wave-w01-right-wrist-b&handMount=direct&view=plate&mate=1&gap=45) · [Socket checks](results/socket_checks.csv)

| Right wrist | Automatic | E66 / R66 / S68 | Native axes, degrees from +X before E66 rotation |
| --- | --- | --- | --- |
| A, remove flange A | [T40A](library/tools/T40A/plate.step) | [T29](../manual/INDEX.md#t29) | 0, 60, 120, 240, 300 |
| B, remove flange B | [T40B](library/tools/T40B/plate.step) | [T30](../manual/INDEX.md#t30) | 18, 72, 108, 252, 288, 342 |

The exposed socket has a Ø26 opening inside a nominal Ø40 rim. Both pilots reach 5.40 mm. C05 uses Ø25.56 inside a Ø40.36 cup, with a Ø22 through bore in the plate. The three direct systems use Ø25.26 inside Ø40.70 with a Ø21.60 bore. Wrist B leaves two 5.40 mm reliefs at ±Y aligned with the factory slots. Point the side opening toward −X in the unrotated frame.

On [E66 wrist B](https://rovanji-pku.github.io/HandPack/?system=e66&hand=sharpa-wave-w01-r&handMount=direct&view=plate&mate=1), T30 rotates by −15°. The opening points to 165°, the reliefs to 75° and 255°, and the six radial screw axes to 3°, 57°, 93°, 237°, 273° and 327°. T29 stays at 0°.

The radial axes sit 3.50 mm below the seating face. The nominal M4 × 12 envelope enters the original hole by 5.30 mm and clears the C05 pilot by 1.92 mm radially. Confirm the original threads, tip clearance and cable position. The plate alone clears a 16.8 × 4.6 straight exit gauge. The solid boss on retained flange B uses a pocket instead of an internal pilot. Keep [T03](../manual/INDEX.md#t03) with that version.

The [socket report](results/socket_checks.csv) covers ten C05, R66 and S68 configurations at 12 insertion positions each. Nominal mesh checks use a 0.0001 mm³ interference threshold. Separate probes sample the material on both sides of each wall, the original bores, screw-head seats and straight driver paths. This test uses the registered end parts. The loaded hand, connector and wire bend need bench measurements.

## AGIBOT OmniHand O12

[Inspect the one-piece seat](https://rovanji-pku.github.io/HandPack/?hand=agibot-omnihand-o12&handMount=nested&view=plate) · [RM75-B assembly](library/examples/A49-T50O.step) · [Rim and screw gauges](library/access/T50O.step) · [Checks](results/o12_skirt.json)

The 6.50 mm skirt on factory flange 230100169901 measures Ø63.4 inside and Ø69 outside. The Ø62.96 pilot on T50O seats against the floor of the recess. Eight 30° outer arcs have a common inside diameter of 69.40 and project 5.80 mm. Together they leave 0.22 mm inside, 0.20 mm outside and 0.40 mm under the rim.

1. Fasten T50O to the automatic carrier first. The eight openings between arcs clear the rear screw heads and a straight Ø6.5 access gauge.
2. Place the original flange over the pilot. Seat by hand. Omit the S63 spacer.
3. Inspect the four original counterbores and verify M6 engagement. The 20 mm trial screw starts at the measured shoulder 10.70 mm down, giving 9.30 mm of nominal entry into the 12.40 mm stack. Confirm thread runout and the actual head profile before tightening.

| RM75-B with retained O12 | Adapter stack beyond the carrier | Arm face to flange seat |
| --- | ---: | ---: |
| [T50O with integral pilot](library/tools/T50O/plate.step) | 12.40 | 54.90 |
| [T50 with S63 spacer](library/examples/A49-S63-T50.step) | 14.50 | 57.00 |

For [E66 T09](https://rovanji-pku.github.io/HandPack/?system=e66&hand=agibot-omnihand-o12-adapter-230100169901&handMount=keep&view=plate) or [R66 or S68 T09](../manual/INDEX.md#t09), keep the Ø62.70 pilot and Ø69.70 outer cup together. The original flange accepts the same four axes. The 25 mm screw gauge runs through a 5 mm nut and finishes 2.60 mm short of the shared joint. E66 keeps the S68 device orientation. R66 rotates it by −45°. The [three insertions](results/o12_skirt.json) use ten axial samples each, plus a deliberate 0.05 mm overtravel.

The [T38O](library/tools/T38O/plate.step) option replaces the original adapter. Its evidence comes from the removed male part. A matching female wrist model is still needed to confirm the fit.

## OmniHand Pro 2025 and enclosed wrists

The Pro wrist has a Ø38.2 opening with a flat toward +Y. [T38P](library/tools/T38P/plate.step) and [T23](../manual/INDEX.md#t23) locate it internally. Two pin pockets 45 mm apart and four M4 side paths set the orientation. Follow the pin positions on the specific hand.

The apparent Ø52 outside land sits behind a noncircular 1 mm lip and inside the stock shells. The [six installed checks](results/pro_wrist.json) use the left and right references and five adjacent parts on each hand. Seven insertion positions per system cleared the selected parts. A trial sleeve from Ø52.30 to Ø58 intersects the front lip. Starting the same sleeve 1.2 mm inside the wrist still hits the outer shells. The design leaves the outside clear. The checks include the Ø7 head approach, a positive head stop and access for the direct joint fasteners.

Revo 2 presents an enclosed terminal face. Its stepped outside cuff and lead pocket leave the connector available. The retained Wave flange B has a solid centre boss, so its socket receives that boss. For the exposed Wave A and B wrists, use the segmented guides above. The OEM mating state determines which surfaces can actually take a guide.

## Fit evidence

The [seven-position sweep](results/ring_checks.json) uses 12, 8, 5, 3, 1, 0.25 and 0.005 mm of extra axial separation. The stop check advances the original part 0.05 mm past its datum. The comparison uses the mounted solids listed in [the source registrations](catalog/registrations.json). Probe tests check the pilot and the screw access geometry. The cable gauge is a reserved path. Real connector shells, deformation, tolerance extremes and tightening loads still require an actual supported fit trial.

The [S68 T22](../manual/INDEX.md#t22) has a 6.5 mm inner support and a 6.65 mm outer cuff. Its Ø22.3 and Ø32.7 lands leave 0.35 mm radial allowance on the nominal three-lobed wrist. The extra clearance is for a printed fit trial.
