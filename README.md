<div align="center">
  <h1>HandPack</h1>
  <strong>One wrist for different hands. The rack turns the lock.</strong>
  <br><br>
  <a href="https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/docs/media/handpack.mp4"><img width="100%" src="docs/media/exchange.gif" alt="A RealMan arm picks up a parallel gripper, a three-finger hand and a five-finger hand. Each tool moves after leaving its bay."></a>
  <br>
  <sub>C04 &nbsp;·&nbsp; Mechanical design preview &nbsp;·&nbsp; Rendered from a contact simulation</sub>
  <br><br>
  <a href="https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/docs/media/handpack.mp4"><b>Watch the 13-second film ↗</b></a>
  &nbsp; · &nbsp;
  <a href="https://rovanji-pku.github.io/HandPack/"><b>Open the 3D selector ↗</b></a>
  &nbsp; · &nbsp;
  <a href="GALLERY.md"><b>All arms &amp; hands</b></a>
  &nbsp; · &nbsp;
  <a href="hardware/HandPack-C04.step"><b>C04 assembly STEP</b></a>
  &nbsp; · &nbsp;
  <a href="#run-a-swap"><b>Run a swap</b></a>
  &nbsp; · &nbsp;
  <a href="docs/progress.md"><b>Build log</b></a>
  &nbsp; · &nbsp;
  <a href="axial/"><b>Axial adapters</b></a>
</div>

## Explore a device

[**Browse the 3D library ↗**](https://rovanji-pku.github.io/HandPack/library.html) · [Automatic pairs](https://rovanji-pku.github.io/HandPack/) · [E66 axial](https://rovanji-pku.github.io/HandPack/?system=e66) · [中文选型](https://rovanji-pku.github.io/HandPack/?lang=zh)

Pick an arm and a hand. Rotate a reference model, open the wrist, or compare a direct mount with the original adapter. **Share** gives you a link to that combination and an [embed code for your own site](https://rovanji-pku.github.io/HandPack/embed.html).

<table>
<tr>
<td width="25%" align="center"><a href="https://rovanji-pku.github.io/HandPack/?arm=realman-rm75-b&amp;view=device"><img src="docs/thumbs/device-rm-352.webp" alt="RealMan seven-axis robot" width="154"><br><b>RM75-B</b></a><br><sub>Move the arm</sub></td>
<td width="25%" align="center"><a href="https://rovanji-pku.github.io/HandPack/?hand=unitree-dex3-1-standalone-right&amp;view=device"><img src="docs/thumbs/device-unitree-277.webp" alt="Unitree three-finger hand" width="154"><br><b>Dex3-1</b></a><br><sub>Move three fingers</sub></td>
<td width="25%" align="center"><a href="https://rovanji-pku.github.io/HandPack/?hand=wuji-wuji-hand-2-3&amp;handMount=direct&amp;view=device"><img src="docs/thumbs/device-wuji-777.webp" alt="WUJI Hand 2.3" width="154"><br><b>WUJI Hand 2.3</b></a><br><sub>Compare left and right</sub></td>
<td width="25%" align="center"><a href="https://rovanji-pku.github.io/HandPack/?arm=agilex-piper&amp;hand=agilex-piper-stock-two-finger&amp;handMount=direct&amp;view=pair&amp;gap=65&amp;mate=1"><img src="docs/thumbs/device-piper-10.webp" alt="AgileX parallel gripper" width="154"><br><b>PiPER</b></a><br><sub>Inspect the wrist</sub></td>
</tr>
</table>

Every [C05](adapters/INDEX.md), [E66](axial/INDEX.md), [R66](direct/INDEX.md) and [S68](manual/INDEX.md) index entry has its own online view. **Device** shows an independent visual reference where available. **Plate** and **Assembly** use the HandPack geometry. The fit label identifies what was checked. [Model sources and licences](https://rovanji-pku.github.io/HandPack/models.html)

## Choose a starting point

| I want to… | Start here | Download |
| --- | --- | --- |
| Fit a hand to the automatic changer | [C05 adapter library](adapters/) · [Model index](adapters/INDEX.md) | [Offline selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/adapters/index.html) · [A4 fit sheets](adapters/faces.pdf) |
| See a robot pick up and return a hand | [C04 rack and coupling](#how-the-lock-works) · [Simulation](#run-a-swap) | [Rack STEP](hardware/HandPack-C04.step) · [Film](docs/media/handpack.mp4) |
| Join a pair with four axial screws | [E66 plates](axial/) · [Model index](axial/INDEX.md) | [Offline E66 selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/axial/index.html) · [STEP](axial/cad/) · [Print files](axial/print/) |
| Match existing R66 hardware | [R66 direct plates](direct/) · [Model index](direct/INDEX.md) | [Offline R66 selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/index.html) · [Print files](direct/print/) |
| Match existing S68 hardware | [S68 manual plates](manual/) · [Model index](manual/INDEX.md) | [Manual selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/manual/index.html) · [Print files](manual/print/) |

## Why change hands?

A parallel gripper can lift a box. Three fingers can wrap around a bottle. A five-finger hand can shift an object within its grasp. HandPack explores how a single arm could pick the appropriate hand for each part of a task.

The robot returns a hand to an empty bay. The bay supports it, releases a spring pin and turns the collar. The wrist withdraws and moves to the next hand. Every tool uses the same mating face and parking rails. Only the device plate, short harness and local electronics change.

## C05 · Fit the automatic wrist

[![A complete automatic wrist on the left and four removable device plates on the right](adapters/studio.jpg)](adapters/)

Two hands with the same bolt circle can need different plates. A factory ring can hide another pattern, reverse the screw direction or carry a breakaway mechanism. [C05](adapters/) lets you choose the face that stays on your hardware.

The catalogue lists **128 model and revision entries from 22 brands**. For 28 entries you can [compare direct mounting with a retained adapter](adapters/ROUTES.md). Eight arm designs and 29 tool designs, including fit gauges, share the C04 automatic interface. The [reference checks](adapters/CHECKS.md) cover selected wrist parts, adapter rings and housings. The film above shows the original C04 rack.

Try [RM75-B with a Revo 2 cuff](adapters/library/examples/A49-T38.step) or [PiPER with a direct gripper mount](adapters/library/examples/A27-T40G.step). Signal and power components in C05 reserve space for future electronics.

[Find a device](adapters/INDEX.md) · [Browse shared plates](adapters/FAMILIES.md) · [Assembly guide](adapters/ASSEMBLY.md) · [Export a custom STEP](adapters/BUILD.md#export-a-custom-pair)

## E66 · Four small ears on a round wrist

[![Original corner plates and the E66 axial pair at the same scale](axial/comparison.jpg)](axial/)

The four screws enter from the tool face. Each head sits 0.35 mm below the surface. The usual Ø66 plate extends just 4.15 mm at each ear. The RM75-B and Dex3-1 R pair keeps its **21 mm** mounting distance. A longer hollow locator marks the correct orientation.

<p align="center">
  <a href="https://rovanji-pku.github.io/HandPack/axial.html"><img src="axial/assembly.gif" width="534" alt="Four screws unthread, the round E66 ear plates separate, then the hollow pilots guide the plates back together."></a><br>
  <a href="https://rovanji-pku.github.io/HandPack/axial.html"><b>Watch the 7.6-second assembly and inspect the clearances ↗</b></a> &nbsp; · &nbsp; <a href="https://rovanji-pku.github.io/HandPack/media/e66.mp4">MP4</a>
</p>

Pick an E66 arm plate and tool plate. All 279 pairings passed the common-face geometry check. The [index](axial/INDEX.md) covers 88 mounting choices, including measurement-only gauges. Check the [assembly order](axial/README.md#assembly-order) first. On the Dex3 palm, the screws go into the tool plate before the palm is installed.

[**Open the assembly in 3D ↗**](https://rovanji-pku.github.io/HandPack/?system=e66&gap=72) · [Try the short key under a Dex3 palm](https://rovanji-pku.github.io/HandPack/joint.html?system=e66&demo=key) · [Inside one screw](https://rovanji-pku.github.io/HandPack/joint.html?system=e66) · [Print a 5.07 cm³ test pair](axial/fit/)

[Model index](axial/INDEX.md) · [Assembled STEP](axial/examples/E66_A01_T02.step) · [Exploded STEP](axial/examples/E66_A01_T02_exploded.step) · [3 kg load study](axial/LOADS.md) · [Original wrist checks](axial/references.csv)

<details>
<summary>Earlier R66 direct mount with inclined side screws</summary>

[![The original corner fasteners on the left and the new round interface on the right](direct/comparison.jpg)](direct/)

Move the four fasteners to the edge and the RM75-B / Dex3-1 pair fits a **66 mm circle** at the same 21 mm face spacing. Four keyed tongues locate the halves. Recessed M3 button-head screws approach at 10° and seat against captive square nuts. Choose R66 on both sides. Keep existing S68 plates together as a separate system.

[Explore the assembly in 3D](https://rovanji-pku.github.io/HandPack/?system=r66&gap=72) · [Offline selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/index.html) · [Inside one screw](https://rovanji-pku.github.io/HandPack/joint.html) · [Print one fastening point](direct/fit/) · [Round plate index](direct/INDEX.md) · [Hardware and assembly](direct/) · [Assembled STEP](direct/examples/R66_A01_T02.step) · [Exploded STEP](direct/examples/R66_A01_T02_exploded.step) · [Pair checks](direct/pairs.csv)

For an initial fit check, the [two small R66 samples](direct/fit/) use 6.96 cm³ of solid material together. The [3 kg static screen](direct/LOADS.md) shows how the 10° screw angle raises the pressure at the nut and screw seats. Keep printed tests supported.

</details>

## How the thin wrist fits

[![Ruiyan H2 and H6 inner rails, clocking pads and outer cups](adapters/retained.svg)](adapters/RINGS.md)

The factory ring sits between the blue cup and the green supports. The fasteners hold it against a flat shoulder. The shape follows the original port, leaving room for the lead. Turn the H2 by one screw pitch and the side holes still align, but the inner supports prevent the joint from seating.

[Compare 15 E66 wrist sections](axial/SEATS.md) · [Match plate numbers across systems](adapters/RINGS.md#choose-the-wrist-before-the-plate) · [See the wrist sections and fits](adapters/RINGS.md) · [Compare PiPER options](https://rovanji-pku.github.io/HandPack/?hand=agilex-piper-stock-two-finger&handMount=keep&view=plate&mate=1&gap=45)

<details>
<summary>Original S68 manual adapters with corner bolts</summary>

[![RM75-B and Dex3-1 joined, PiPER and Wave W01 exploded, and the nested Ruiyan wrist cuff](manual/studio.jpg)](manual/)

For a fixed setup, choose one arm plate and one tool plate. Four M4 screws join them. Keep the arm plate when you change grippers. The **S68** joint works independently of the automatic rack and leaves wiring to the device.

The [device index](manual/INDEX.md) lists each wrist, hand and gripper by model. Choose a [bare wrist or a retained factory adapter](manual/#bare-wrist-or-factory-adapter). An inner pilot and an outer cuff support thin wrist walls.

**9 arm plates × 31 tool plates** passed the [279-pair check](manual/pairs.csv) at the shared joint. See the evidence for [arms](manual/arm-step.csv), [bare wrists](manual/bare-wrists.csv), [inner mounts](manual/palm-step.csv) and [factory interfaces](manual/references.csv). The index marks measurement-only gauges. Physical fit and load capacity remain open.

[Find your arm](manual/INDEX.md#arms) · [Find your hand or gripper](manual/INDEX.md#hands-and-grippers) · [RM75-B + Dex3-1 STEP](manual/RealMan_RM75-B__Unitree_Dex3-1_Right__S68.step) · [Save the offline 3D selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/manual/index.html)

</details>

## What changed in C04

<img src="docs/media/hands.jpg" alt="All three tools parked in the same orientation. The backs of both hands face out and the thumbs point into the rack." width="100%">

**A shorter wrist.** The common coupling stays 18 mm thick. The complete stack measures 48–50 mm between the arm and hand mounting faces. A small removable cover on the Dex3 flange holds the proposed USB isolator envelope. The cable coil on the back of the hand is gone.

| Tool | Mounting faces | Tool-side link | CAD |
| --- | ---: | --- | --- |
| AgileX PiPER two-finger gripper | 48 mm | Classic CAN | [Plate](hardware/adapters/N01_PiPER_2F.step) · [Stack](hardware/modules/RM75B_PiPER_2F.step) |
| Unitree Dex3-1 right | 48 mm | USB 2.0 through the factory isolation module | [Plate](hardware/adapters/N02_Dex3_1_R.step) · [Stack](hardware/modules/RM75B_Dex3_1_R.step) |
| Sharpa Wave W01 right with factory flange | 50 mm | Dedicated Gigabit Ethernet | [Plate](hardware/adapters/N03_Wave_W01_R.step) · [Stack](hardware/modules/RM75B_Wave_W01_R.step) |

<table>
  <tr>
    <td width="50%"><img width="100%" src="docs/media/springs.jpg" alt="Rear spring carriage with its cover removed"></td>
    <td width="50%"><img width="100%" src="docs/media/cables.jpg" alt="Two flexible leads routed through padded guides along three arm links"></td>
  </tr>
  <tr>
    <td valign="top"><b>Independent bays</b><br>Each receiver can move 2.2 mm to either side, 3 mm down and 0.75 mm up. Its fork, gates and drive move together. <a href="hardware/Independent-stage.step">Stage STEP</a></td>
    <td valign="top"><b>Two cables stay on the arm</b><br>Padded straps hold guides on links 2, 4 and 6. Power and Ethernet slide in separate channels as the arm bends. <a href="hardware/Arm-dressing.step">Cable route STEP</a></td>
  </tr>
</table>

## How the lock works

![The wrist enters the tool plate, a fork moves the collar, and the spring pin seats](docs/media/lock.svg)

1. Two tapered pins guide the wrist into a round bore and a relieved slot. Four radial keys engage the mating face and carry torque.
2. A lead screw drives a fork about 21 mm. The fork pushes the collar stud through 30° while the hand and electrical contacts stay aligned.
3. Three lugs retain the tool axially. A spring pin blocks reverse rotation. The gates open once the tool is secure.

[Mechanical drawings and fit assumptions](docs/mechanics.md) · [RM75-B wrist plate](hardware/adapters/M01_RM75B.step) · [Contact map](hardware/trunk.csv)

## Run a swap

Use Python 3.12. The CPU model runs without a robot or vendor SDK.

```bash
git clone https://github.com/rovanji-pku/HandPack.git
cd HandPack
python -m pip install -r requirements.txt
python -m handpack.simulate --offset 0.6 -0.25 0.32 -0.12 0.6
```

The last phase is `axial_exit`. Inspect `build/results/physics/bench_force.csv` for the fork force and collar torque. To compare rigid and compliant bays, run `python -m handpack.everyday`.

## What the C04 tests show

| Question | Result |
| --- | --- |
| Can every tool use each bay? | [All nine pairings](evidence/physics/permutations.csv) completed pickup, lift and return. |
| Does the spring stage reduce seating force? | In [15 matched pairs](evidence/physics/everyday.csv), median peak axial force fell from 27.3 to 21.1 N. Median peak lateral force rose slightly, from 8.6 to 8.9 N. |
| Does the cable route clear the arm? | Across [1,307 sampled poses](evidence/wire_check.json), the closest modeled jacket-to-arm clearance was 2.76 mm. |
| What happens on a failed handover? | The [combined model](evidence/physics/co_simulation.json) blocked pickup on a wrong ID or lost heartbeat, and blocked release with voltage still present. |

The exchange uses MuJoCo contact dynamics and offline RM75-B inverse kinematics. The film adds joint motion from each hand's model after the tool clears the bay. The hand gestures illustrate movement. The video is time-compressed and shows no live hardware.

**Current status.** HPLink/1 provides a common software interface for status and command previews. The transceivers remain device-specific. The CAD reserves their space. PCB layout, connector fit, thermal testing, loaded cycling and live end-to-end communication are still open.

[Validation and reproduction](docs/validation.md) · [Electrical design](docs/electrical.md) · [Bench checklist](hardware/bench_checklist.csv) · [Model sources](docs/credits.md)

## Add a hand

For a direct adapter, [add the device pattern](manual/#add-a-device), then check [E66 alignment and screw access](axial/#assembly-order) in the selected device orientation. Use the [R66 side screws](direct/#key-geometry) or [S68 corner bolts](manual/) only with the matching earlier joint.

For an automatic tool, [add a C05 plate or reuse a family](adapters/BUILD.md#add-a-device).

Keep the common keys, contact insert and parking ears. Start with a dimensioned mounting face and a photo of the cable exit. Include the hand revision, side, voltage range and protocol in an [adapter proposal](https://github.com/rovanji-pku/HandPack/issues/new).

[Previous public design · C02-M](https://github.com/rovanji-pku/HandPack/tree/83ec60c565405ef15fc2e44ebee875321fc08e51)
