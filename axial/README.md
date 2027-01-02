# E66 · Axial direct mount

A round wrist with four small ears. Four M3 screws enter from the tool face and tighten directly into hex nuts on the arm plate. The joint uses the same four positions across nine arm plates and 31 tool plates.

![Two E66 pairs and the four axial fasteners lifted out of the centre pair](studio.jpg)

[**Open E66 in 3D ↗**](https://rovanji-pku.github.io/HandPack/?system=e66) · [Offline selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/axial/index.html) · [Select a plate](INDEX.md) · [RM75-B + Dex3-1 STEP](examples/E66_A01_T02.step) · [Exploded assembly](examples/E66_A01_T02_exploded.step) · [Short-key clearance](examples/E66_A01_T02_key.step) · [Load comparison](LOADS.md)

## The change in outline

![Same-scale overhead view of the original S68 and the E66 axial pair](comparison.jpg)

Both pairs take the same RealMan RM75-B wrist and Unitree Dex3-1 right palm. They keep the mounting faces **21 mm apart**. The maximum centred envelope drops from Ø115.37 mm on the S68 pair to **Ø74.30 mm** on E66. The main circle is Ø66 mm. Each ear projects 4.15 mm from that circle and blends into it on two tangent arcs. Screw heads finish 0.35 mm below the local face.

34 plates use the Ø66 body. Three more use a slightly larger body within the same Ø74.30 envelope. A07, A08 and T09 already have a wider perimeter around the native device. Their fasteners fit entirely within the existing Ø102, Ø79 and Ø78 mm bodies respectively. The [size table](sizes.json) separates the base diameter from the maximum envelope.

## Watch a pair open and close

[![Release, lift and reassemble four axial M3 screws](assembly.gif)](https://rovanji-pku.github.io/HandPack/axial.html)

[Play the 7.6-second film](https://rovanji-pku.github.io/HandPack/axial.html) · [MP4](../docs/media/e66.mp4) · [Motion check](motion.json) · [Inspect the palm](https://rovanji-pku.github.io/HandPack/?system=e66&mate=1&gap=55)

The film shows the **bare A01 and T02 plates**. The nut stays in its hexagonal pocket while each screw turns through 6.2 revolutions. The head then lifts straight out. In the reverse sequence the faces meet before the screws enter the nuts. The film draws an external helical profile inside the nominal shank. The STEP check uses smooth major-diameter envelopes. It checks 204 distinct poses of the ten solids across 456 frames. Thread contact and torque are outside the motion model.

## Try one fastening point

[![Left to right, locating boss, receiving pocket and the closed E66 section](fit/sample.jpg)](fit/)

[Play the five-step cutaway](https://rovanji-pku.github.io/HandPack/joint.html?system=e66) or [print the two small samples](fit/). They use 5.07 cm³ of solid material together. The shallow control gives a deliberate wrong orientation to check before making a complete wrist.

## Follow the four screws

![Tool-side counterbores on the left and arm-side nut traps on the right](faces.jpg)

| Shared part | Quantity | Nominal dimensions in mm |
| --- | ---: | --- |
| ISO 4762 socket-head screw | 4 | M3 × 16, pitch 0.5, Ø5.5 × 3 head, 2.5 AF key |
| ISO 4032 full hex nut | 4 | M3, 5.5 across flats, 2.4 thick |
| Screw seat, tool side | 4 | Ø6.20 × 3.35 counterbore, Ø3.50 through |
| Nut pocket, arm side | 4 | 5.85 across flats, floor 6.25 from the joint plane |

The plate interface is Z = 0. The arm is on +Z. Viewed from +Z, the bolt axes lie on a Ø65 circle at 345°, 75°, 165° and 255°. The grip between bearing planes is 12.90 mm. A nominal 16 mm screw passes through the nut and extends 0.70 mm past it, leaving at least 1.65 mm to the arm's back face. Check the thread runout, length tolerance and actual head dimensions.

**Match the two dimples.** The ear at 345° carries a 2.45 mm long hollow register. The other three are 1.50 mm long. All four are Ø6, with a 0.38 mm lead. The long register enters a round pocket. The other three sockets include an extra 0.20 mm relief in both radial directions to accommodate pitch error. Nominal flank clearance is 0.18 mm per side. Axial clearance is 0.25 mm. The longer register stops a quarter-turned pair 0.70 mm before it can seat.

### Alignment with all four pilots

The [120-pose check](alignment.csv) uses fully seated, rigid STEP plates. The tool plate rotates about the joint centre, then shifts laterally. The screws stay on the arm axes. On A01 + T02, a 0.15 mm offset cleared and a 0.25 mm offset fouled in eight directions. A 0.10 mm shift with ±0.10° of yaw cleared in all eight directions. A 0.15 mm shift with 0.20° of yaw blocked in every direction tested. The remaining 38 plates each have a mixed-offset check and a deliberate yaw rejection against a matching half.

At zero offset, the centre of the long pilot moves by `65 × sin(|yaw| / 2)` mm relative to the hole. That consumes the full nominal 0.18 mm allowance at about 0.317°. The STEP pair cleared at ±0.30° and blocked at ±0.35°. A conservative geometric condition for the four pilots is `offset + 65 × sin(|yaw| / 2) < 0.18 mm`. Subtract errors in diameter, position and form before estimating as-built freedom. This describes the seated fit without clamp load. Entry capture, slip under load and robot positioning accuracy are separate measurements.

## Assembly order

1. Choose **E66 on both halves**. Check the actual original wrist, cable exit and revision. The [index](INDEX.md) gives the native rotation from the S68 datum. Recheck the tool frame if the angle changes.
2. Insert the four hex nuts from the arm side before mounting the plate on the robot. The flats prevent rotation. Support each loose nut against its floor until the screw takes up the thread. A temporary assembly fixture can hold the nuts.
3. Follow the sequence on the tool row below. Fit any native nuts that load from the joint face before closing it. Keep them supported too. The screw holes at the rim are independent of the device fasteners.
4. Align the two dimples and bring the faces together by hand. Start every thread before tightening in opposite pairs. If a gap remains, stop and check the clocking and nut seats. Pulling down a wrong orientation with the screws can damage a locating boss.
5. For disassembly, support the tool and reverse the sequence. On a plate-first mount, the original wrist may cover the four screws. Remove the covering device first.

| Code | What goes on first |
| --- | --- |
| nut-first | Load the four common nuts, then attach the arm plate. |
| device-first | Attach the device to the tool plate through the exposed joint face. Check straight access from the hand side before joining. |
| plate-first | Load any required native nuts. Bolt the two E66 plates together before fitting the original flange or hand. Keep the original side holes and cable exits clear. |
| short-key | Use the pre-insertion sequence below for the right Dex3 palm. |
| gauge | Compare dimensions only. This device face has no verified retention. |

### Dex3-1 R · T02

[Try all four screw positions in 3D](https://rovanji-pku.github.io/HandPack/joint.html?system=e66&demo=key) · [Wrench motion check](key_motion.json)

The narrow mounting STEP leaves room behind the screws. The larger visual palm obstructs the straight insertion path. Use [the key assembly](examples/E66_A01_T02_key.step) to inspect access. Its tool is a clearance gauge for a short 2.5 mm AF hex key with an outside leg of at most 8.8 mm and a 45 mm handle.

1. Put all four M3 × 16 screws through the bare T02 plate before mounting the palm. Support the heads. Attach the palm with the native screws.
2. Retract the four tips to 2.70 mm below the joint plane so that the longest register has 0.25 mm to enter. At this position the head ends are 11.70 mm beyond the flat tool face.
3. Mate the plates, advance each screw to its nut, then bring the short key in from the rim. The handle can be re-indexed after each 60° stroke. The nominal screw travel from first contact with the nut to the head seat is 3.10 mm.
4. Confirm the actual key bend and palm clearance on the bench. A long straight driver needs more space.

The interactive exercise shows the final quarter-turn on one screw. After the first 60°, the key lifts by 1.85 mm, leaving the tip 0.65 mm clear of the socket. The handle swings back one hex face before re-engaging for the last 30°. The other screws stay still. The [check](key_check.py) uses the web transforms at 101 positions on each of the four ears. It tests the moving parts against the assembly and confines the complete key to the volumes checked against the mounting STEP and the palm surface.

## Thin wrist walls

[Compare 15 wrist sections](sections.svg) · [What supports the wrist](SEATS.md) · [Check the four interrupted guards](guards.csv)

The original pilots, guide ribs and split supports follow each [native mounting face](../adapters/RINGS.md). Small interruptions clear the new screw or nut paths. Keep the cable orientation indicated for the selected E66 plate. A retained ring and the bare wrist can use different hardware and hole patterns.

## Evidence

- [Sample motion](fit/sequence.json) checks 101 positions of the complete, uncut sample solids against the web animation.
- [Plate checks](checks.json) cover 40 single-solid STEP parts, closed print meshes, tool-side head travel, nut loading, both bearing planes and the device features.
- [All 279 ordered pairs](pairs.csv) check the two halves at the common seat. [Insertion and clocking](paths.csv) test ten gaps, an intentional 0.05 mm overtravel and three incorrect rotations for each plate against its counterpart A01 or T02.
- [Hardware gauges](fasteners.csv) check 190 device fastener positions alongside the E66 screws and nuts. The [wrist trials](wrists.json) and [ring probes](rings.json) check the supports and clearance at the device end.
- [Original part comparisons](references.csv) cover 82 references. A clearance-only record belongs to a neighbouring part. A surface-only record has no solid-intersection or contact result. Nominal intersection threshold is 0.0001 mm³.
- [Access and installation order](access.csv) distinguish the straight path, pre-staged head and short-key approach. A negative clearance for a straight driver means the device covers that path. Follow the listed sequence.
- [Static demand](LOADS.md) compares the same 3 kg, 200 mm load case for both direct joints. Use prints for supported, unpowered fit trials. Measure thread engagement, retained preload, deformation and slip before any loaded use.

The C05 automatic wrist and rack retain their independent mechanical lock. Their electronics are still space reservations. E66 is a fixed mechanical joint. Earlier [R66](../direct/) and [S68](../manual/) pairs remain available for existing builds.

## Pack the plate library

The [offline selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/axial/index.html) contains every E66 plate and can save a full-scale SVG for the selected pair. To collect the parts, ten STEP examples, test pieces and **all 279 A4 sheets** in one ZIP, run `python -m axial.kit` from the repository root with Python and Node.js 20+. It reads the published files directly. The output is `build/HandPack-E66-CAD.zip`.

Print a sheet at 100% on A4, then measure the 100 mm bar. The views face the two devices, so +X points right on the arm plate and left on the tool plate. The sheets show hole centres and selected guides. Check counterbore depth in the STEP files.

## Rebuild

Use the repository root, Python 3.12 and the [CAD dependencies](../direct/requirements.txt). Use Blender 4.5 for the photographs.

```bash
python -m axial.build
python -m axial.verify
python -m axial.alignment
python -m axial.fasteners
python -m axial.sections
python -m axial.driver
python -m axial.loads
python -m axial.build --pair A01 T02 --out build/pair.step
python -m axial.coupon
python -m axial.pack
python -m axial.sequence_check
python -m axial.key_check
python -m axial.local_response
python web/portable.py --system e66
blender -b --factory-startup -P axial/render.py
blender -b --factory-startup -P axial/render.py -- --sample
```

The film uses Node.js 20+, Blender 4.5 and FFmpeg with libx264. Generate the frame table, verify the solid positions, then render and encode. Run the release audit after packaging all downloads.

```bash
node web/axial-motion.cjs
python -m axial.film_check
blender -b --factory-startup --python-exit-code 4 -P axial/film.py
python -m axial.encode
python -m unittest axial.test_release
```

To repeat the optional original-equipment tests, keep manufacturer geometry outside the checkout. Supply the registered STEP and mesh files, full hand assemblies and visual meshes in that order using the [reference conventions](../direct/README.md#verify).

```bash
python -m axial.references PARTS HANDS MESHES
python -m axial.access PARTS HANDS MESHES
python -m axial.wrists PARTS
python -m axial.rings PARTS HANDS MESHES
```
