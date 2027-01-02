# E66 · What supports the wrist

[Open the selector](https://rovanji-pku.github.io/HandPack/?system=e66) · [Find the exact model](INDEX.md) · [Assembly sequence](README.md#assembly-order) · [Compare the four systems](../adapters/RINGS.md)

Choose the part that stays on the device. Removing a factory ring can change the locating surfaces, fasteners, cable path and installation order. The same four E66 screw positions remain in place on the opposite face.

The green sections below come from the distributed HandPack STEP solids. Each section cuts across the wrist at the printed Z coordinate. Light grey shows the plate outline. Orange shows **where the four screw heads project**. The heads are at a different depth from the section. The dot marks the long pilot. Clock angles are measured about +Z relative to the original S68 device pattern.

[![Fifteen same-scale E66 sections with the four common fasteners marked](sections.svg)](sections.svg)

In a nested seat the inner land limits inward movement and the outer guard limits outward movement. The shoulder sets depth. The original screws retain the device. Leave the designed running clearance. A thin ring should slide between its guides without being squeezed.

## How the screw openings affect the supports

The heads and nuts enter axially. Four plates have raised guards in their path. The [guard check](guards.csv) takes a section through each STEP and samples material every 0.05° at the indicated radius. Each section has four outer segments. The values are angular coverage at that depth.

| E66 | Section Z, mm | Outer guard | Inside the guard |
| --- | ---: | --- | --- |
| A01 | +11.70 | 301.2° at R30 | Full pilot at R7.9 |
| A09 | +11.70 | 305.6° at R32.5 | Full pilot at R7.9 |
| T01 | −11.60 | 300.8° at R29.8 | Continuous 226° rib at R26 from 127° to 353° |
| T07 | −10.80 | 76.0° at R31.5 | Two original outside arcs split at the loading windows |

T01 keeps the stop beside the annular groove. The stop is separate from the 226° rib. The O12 plate T09 has a larger body. It can carry the heads inside its normal envelope. Install its common screws before attaching the original flange.

## Choose a hand

| Device | With original ring or converter | With the removable part off |
| --- | --- | --- |
| PiPER two-finger | [T01](https://rovanji-pku.github.io/HandPack/?system=e66&hand=agilex-piper-two-finger-gripper&handMount=keep&view=plate&mate=1) follows the circular groove | [T31](https://rovanji-pku.github.io/HandPack/?system=e66&hand=agilex-piper-two-finger-gripper&handMount=direct&view=plate&mate=1) has a D-shaped seat and four radial entries |
| Ruiyan H2 A1 and W0611 | [T12](https://rovanji-pku.github.io/HandPack/?system=e66&hand=ruiyan-ry-h2-a1&handMount=keep&view=plate) has two inner rails and a pad at 30° | [T24](https://rovanji-pku.github.io/HandPack/?system=e66&hand=ruiyan-ry-h2-a1&handMount=direct&view=plate) has six pairs of arcs |
| Ruiyan H6 S611 | [T13](https://rovanji-pku.github.io/HandPack/?system=e66&hand=ruiyan-ry-h6-s611&handMount=keep&view=plate) leaves room for a recessed terminal | [T25](https://rovanji-pku.github.io/HandPack/?system=e66&hand=ruiyan-ry-h6-s611&handMount=direct&view=plate) clears the exposed 3.30 mm terminal in a 3.90 mm recess |
| Sharpa Wave W01 R | [T03](https://rovanji-pku.github.io/HandPack/?system=e66&hand=sharpa-wave-w01-r&handMount=keep&view=plate) receives the solid boss on flange B | [T29](https://rovanji-pku.github.io/HandPack/?system=e66&hand=sharpa-wave-w01-r-wrist-a&handMount=direct&view=plate&mate=1) fits wrist A. [T30](https://rovanji-pku.github.io/HandPack/?system=e66&hand=sharpa-wave-w01-r&handMount=direct&view=plate&mate=1) fits wrist B with the opening at 165° |

**OmniHand Pro T23** uses an internal D-shaped support. The original lip and neighbouring shells occupy the space where a circular outside cuff would go. The two Pro trials include a deliberately interfering sleeve as a control.

## What was checked

- [Installed wrist tests](wrists.json) cover 13 mounting cases at 127 axial positions. The H2 and H6 trials include the original rings in place and the exposed palms. Each retained ring blocked all five wrong 60° indexing positions even though its side holes would still line up. Straight lead gauges were 6.70 × 12.70 mm on H2 and 10.80 × 7.80 mm on H6. The Wave and bare PiPER trials also check screw entry and supporting material across the walls.
- [Circular wrist tests](rings.json) cover ten other installations at 80 axial positions. Each material sample uses a 0.15 mm cube. Across two depths the 486 samples check the inside land, original wall and outer guard in that order. Probe positions avoid slots and screw holes.
- [Fastener coexistence](fasteners.csv) checks 190 device fastener locations across 39 of the 40 plates against the four E66 screws and nuts. T16 has no device fastener. The smallest distance between the simplified hardware envelopes is 2.78 mm on A07. This is a metal-to-metal distance between fasteners. It does not measure the remaining plate wall, thread strength or room for a tool. See [tool access](access.csv) for the installation order.
- [Original reference checks](references.csv) distinguish solid comparisons, neighbouring parts and open visual shells. The counts above overlap these references. The [index](INDEX.md) marks drawing-based patterns and measurement gauges.

For a first fit, check both diameters and the local wall shape. Confirm screw lengths, thread depth, plug size and wire bend on the actual revision. Support the assembly through the trial.

## Reproduce

Run from the repository root. The section drawing, guard measurements and fastener checks need only HandPack geometry. The registered wrist trials read manufacturer data locally. Follow the [reference setup](../direct/README.md#verify) and [automatic adapter registrations](../adapters/BUILD.md#reproduce-the-manufacturer-comparisons).

```bash
python -m axial.sections
python -m axial.fasteners
python -m axial.wrists PARTS
python -m axial.rings PARTS HANDS MESHES
```
