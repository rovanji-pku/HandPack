# HandPack C05 · Automatic wrist adapters

[**Pair devices in 3D ↗**](https://rovanji-pku.github.io/HandPack/) · [Browse all C05 devices](https://rovanji-pku.github.io/HandPack/library.html) · [GitHub gallery](../GALLERY.md#automatic-arms)

One arm plate, one tool plate and the same [C04 coupling](../hardware/HandPack-C04.step) in between. Choose the mounting face you can actually see on your device.

[![A coupled OmniHand Pro wrist beside the Wuji 2.3 plate, W01 B receiver, RealMan adapter seat and Revo 2 cuff](studio.jpg)](FAMILIES.md)

[**Save the offline 3D selector**](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/adapters/index.html) · [Arms](INDEX.md#arms) · [Hands and grippers](INDEX.md#hands-and-grippers) · [Direct vs. retained](ROUTES.md) · [A4 gauge book](faces.pdf) · [CSV](models.csv)

The catalogue has **128 model and revision entries across 22 brands**. Eight arm designs and 29 tool designs, including gauges, share the automatic interface. Twenty-eight entries offer both mounting routes. Six entries identify interfaces that still need a drawing. Four routes provide measurement gauges only. The [R66 round](../direct/) and [S68 classic](../manual/) plates each use a separate direct joint.

## Support both sides of the wrist

The [nested seats](RINGS.md) follow the inside and outside surfaces of the original Ruiyan rings. T30R adds a slotted outer guard around the five-hole post. T32R supports the inside of the three-lobed wrist. The original Ø34 and Ø36 accessories share six screw centres but need different inner and outer registers. Choose T26 or T26L by the measured ring.

## Keep the ring or remove it?

**Retain** uses the named factory ring, converter or adapter. Some rings mount to the new plate first. Others stay on the hand and use side screws.

**Direct** replaces the specified outer component. Keep the inner wrist, connector and any parts named in the [assembly notes](ASSEMBLY.md). Check which functions you lose when removing a compliant or breakaway adapter.

| Tool | With factory part | Direct | Change in nominal reach |
| --- | --- | --- | ---: |
| BrainCo Revo 2 Basic | [T49](FAMILIES.md#t49) + RMQN01001 | [T38](FAMILIES.md#t38) | 13.85 mm shorter |
| WUJI Hand 2.3 | [T50](FAMILIES.md#t50) + 5 mm slotted flange | [T23W](FAMILIES.md#t23w) | 7 mm shorter |
| Ruiyan RY-H2-A1 | [T24](FAMILIES.md#t24) around the original ring | [T24D](FAMILIES.md#t24d) | 5.8 mm shorter |
| AgileX PiPER two-finger | [T27](FAMILIES.md#t27) + converter | [T40G](FAMILIES.md#t40g) | 4 mm shorter |
| Sharpa Wave W01 right, wrist B | [T50](FAMILIES.md#t50) + flange B | [T40B](FAMILIES.md#t40b) | 2.03 mm shorter |

Each comparison ends at the same device datum and uses nominal geometry. [Full table and assumptions](ROUTES.md)

## Find your parts

1. [Open the online selector](https://rovanji-pku.github.io/HandPack/) or save [index.html](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/adapters/index.html) and open it locally in a current browser. The English and Chinese interface, 3D meshes and file downloads work offline. Manufacturer links need a connection.
2. Search for your exact arm and hand. Choose a route for each and inspect the **plate** and **exploded** views. Check the contact shoulder, pin direction, screw access and cable exit. On some ROKAE wrists, the selector adds a [52 mm riser](library/options/R50_shoulder.step) for bay clearance.
3. Download both plate STEP files and any listed option. A module STEP shows one side of the assembly. Use the [plate index](FAMILIES.md) to browse the same files on GitHub.
4. Print the [interface sheets](faces.pdf) at actual size and measure the 100 mm bar. Check the hardware with the tool supported and power disconnected. The STL files show nominal shapes in millimetres. The [printable manual system](../manual/) is the place to start for a hand-fastened joint.

## Open an assembled example

| Reference stack | STEP | What to inspect |
| --- | --- | --- |
| RealMan RM75-B + BrainCo Revo 2 | [A49 · T38](library/examples/A49-T38.step) | Stem enters the cuff and the plate thickness |
| PiPER + PiPER two-finger | [A27 · T40G](library/examples/A27-T40G.step) | Direct mount on both sides |
| ROKAE CR12 + WUJI 2.1 or 2.2 | [A50 · R50 · T18W](library/examples/A50-R50-T18W.step) | Raised wrist and the square inner pattern |
| RealMan RM75-B + OmniHand O12 | [A49 · T50O](library/examples/A49-T50O.step) | One-piece [skirt support](RINGS.md#agibot-omnihand-o12) |
| RealMan RM75-B + OmniHand O12 | [A49 · T50 · S63](library/examples/A49-S63-T50.step) | Spacer under the retained flange |
| RealMan RM75-B + OmniHand Pro 2025 | [A49 · T38P](library/examples/A49-T38P.step) | D-flat, side threads and paired locators |

These STEP assemblies contain HandPack parts in the locked position. Original wrists and hands stay with their manufacturers. To export a different pair, use the [CAD build commands](BUILD.md).

## What has been checked

The [reference checks](CHECKS.md) cover 96 STEP registrations and 12 mesh registrations. The [232-row matrix](results/pairings.csv) describes the common side and separation of the arm and tool modules. The [C04 film and simulation](../README.md#run-a-swap) cover the original three-tool rack. Physical fit, screw retention, loaded cycling and device-level electrical operation remain open.

Teal and orange signal parts reserve packaging space. Each tool keeps its own connector and short harness. The two leads stay on the arm. Power conversion, transceivers and pin assignments need a separate design for each device.

[Assembly guide](ASSEMBLY.md) · [Evidence and limits](CHECKS.md) · [Rebuild and extend](BUILD.md) · [Project history](../docs/progress.md)
