# Build log

[Home](../README.md) · [Mechanical design](mechanics.md) · [Validation](validation.md)

## E66 · Compact axial joint

The [four new lugs](../axial/) put M3 × 16 screws on a Ø65 circle. A captive hex seat on the arm plate takes each thread. Nine arm plates and 31 tool plates use the same axial pattern, including the variants with different support geometry for bare and retained wrists. The [short-key example](../axial/examples/E66_A01_T02_key.step) shows how a driver reaches the first thread under the Dex3 palm.

The [comparison](../axial/comparison.csv) uses the same ideal full-contact criterion as the earlier side-screw joint. For the 3 kg example at 200 mm, the largest of six signed axis cases drops from 1,051.6 to 186.5 N of equal tension per screw on A01 + T02. Actual seating and retention require a supported trial.

[Open the E66 pair](https://rovanji-pku.github.io/HandPack/?system=e66&mate=1&gap=55) to inspect the space under the Dex3 palm. The copper-coloured visual surface omits the mounting bores. The [installation table](../axial/access.csv) distinguishes straight access, pre-inserted screws and devices that cover the heads. The [cutaway](https://rovanji-pku.github.io/HandPack/joint.html?system=e66) follows the same five steps as the [101-position check](../axial/fit/sequence.json). The [offline selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/axial/index.html) includes all 80 plate files and a printable trial pair.

The [assembly short](https://rovanji-pku.github.io/HandPack/axial.html) pairs the bare A01 and T02 plates. The readouts come from the [same transforms](../web/axial-motion.cjs) as the rendered frames. The [motion check](../axial/motion.json) covers the complete ten-body assembly.

[Turn a short key under the Dex3 palm](https://rovanji-pku.github.io/HandPack/joint.html?system=e66&demo=key). Each of the four locations has 101 checked poses including the free return stroke. A [separate alignment study](../axial/alignment.csv) combines lateral error and yaw before the joint is tightened.

The [E66 seat guide](../axial/SEATS.md) shows fifteen actual STEP sections and the changes to the four loading windows. The [fastener check](../axial/fasteners.csv) positions 190 native fastener gauges with the E66 hardware. On T24 the reference hole lies at 30° in the bare wrist frame and 60° in the E66 frame.

The [E66 workshop kit](../axial/README.md#pack-the-plate-library) generates a comparison sheet for every pairing. The generator checks mirrored screw centres, the A4 scale and all 80 plate downloads. The selector and its offline copy now use the same clocked descriptions as the drawings.

## R66 · Round direct joint

[Inspect the pair](https://rovanji-pku.github.io/HandPack/?system=r66&gap=65) or [compare the envelopes](../direct/comparison.jpg). The new joint uses four recessed M3 screws, captured square nuts and a longer key at 30°. A01 and T02 keep a 21 mm stack. The centred diameter falls from 115.37 to 66 mm. Six of the 40 plates need a larger circular rim for the original device.

The [pair sweep](../direct/pairs.csv) covers all 279 nominal combinations. [Device comparisons](../direct/references.csv) record which tests used solids, meshes or surfaces. [Single-station samples](../direct/fit/) let you check nut insertion and the 0.20 mm nominal side clearance. The [contact calculation](../direct/LOADS.md) compares six gravity directions on each pair. The 10° angle results in a high screw tension at first edge lift. Measure joint slip, head indentation and retained force on supported hardware.

The [offline R66 selector](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/index.html) includes all 80 plate files. Its [side screw cutaway](https://rovanji-pku.github.io/HandPack/joint.html) uses the same motion code as the [101-position STEP check](../direct/fit/sequence.json).

## Online 3D library

The [selector](https://rovanji-pku.github.io/HandPack/) reads the automatic and manual catalogues separately. Each device and mount now has a direct link. The page loads its display meshes on demand. The [gallery](../GALLERY.md) shows the available body, series and plate previews.

The device view uses independent visual references. Assembly and plate views retain the CAD coordinates. A bronze reference surface can be shown where a distributable registered part is available. [Display credits](https://rovanji-pku.github.io/HandPack/models.html)

## C05 · Direct and retained wrist adapters

The [automatic plate library](../adapters/) keeps the C04 coupling and parking geometry. Its [device index](../adapters/INDEX.md) records the face, mounting route and evidence per revision. The selector can compare the original ring with a direct route for 28 entries. Use the [full-scale sheets](../adapters/faces.pdf) for a first dimensional check.

- Re-registered ECO62-B and GEN62-B-C4 on the smaller bolt circle. Gave GEN72-B a centre pilot.
- Checked the 5 mm Ruiyan rings both on the hand and separately. Side screws keep the original axial fasteners in place.
- Integrated the O12 pilot and eight external support arcs into [T50O](../adapters/RINGS.md#agibot-omnihand-o12). This shortens the automatic assembly by 2.1 mm with flange 230100169901. T50 and S63 remain available for existing builds.
- Matched the handed WUJI 2.3 screw positions and split the two Sharpa wrist patterns. The O12 and OmniHand Pro use different inserts.
- Checked 96 STEP registrations, 12 mesh registrations and 31 terminal solids at sampled rack heights. Five ROKAE wrists need the R50 option with the current bay. [Review evidence](../adapters/CHECKS.md)

The next bench work is to measure the available thread depth, seat the first metal pair under support, check the cable exit and verify retention through loaded cycles. Signal parts remain volume reservations.

## S68 · Manual plates

The [printed adapter library](../manual/) labels downloads by model and includes full-scale hole templates. Nine arm plates and 31 tool plates share a four-screw joint. The [279-pair test](../manual/pairs.csv) checks that joint independently of the device interface.

The [device index](../manual/INDEX.md) links each mounting option to its evidence. New variants include a separate Ø62 cup for GEN72-B, a direct thin-wall cuff for Ruiyan and handed three-hole mounts for Wuji Hand 2.3. A check against the complete J1-90 model exposed an internal four-hole plate behind the motor. T16 now gauges the housing only. Next, print the keyed strips and measure the clearances with actual hardware.

## C04 · Independent bays and a shorter wrist

![Three tool interfaces on an RM75-B](media/station.jpg)

The first rack held the three receivers on a shared rigid plate. C04 gives each one a spring stage. The entire cassette can yield during seating, so the two gate drives and the collar fork stay aligned with their own tool. The nominal parking pose has both hand backs facing outward. The two-finger gripper presents its fixed mounting side.

| Area | C04 | Next physical check |
| --- | --- | --- |
| Wrist | 48 mm for PiPER and Dex3, 50 mm for W01. Four torque keys and a 30° retaining collar. | Gauge the slot clearance and fastener seating on one metal pair. |
| Dex3 | Short USB path, removable rim cover and the factory isolation unit retained. | Measure the module with both plugs fitted and confirm strain relief. |
| Rack | Separate X/Z travel and damping per receiver. | Measure return error and friction over repeated light docking cycles. |
| Cables | Two guided leads stay attached to the arm. | Check service-loop travel, pull force and fatigue with real cable. |
| Software | Common read and preview interface, synthetic handover tests. | Confirm OEM firmware and native feedback, then test power under a dummy load. |

[Bench checklist](../hardware/bench_checklist.csv) · [Film](media/handpack.mp4) · [Station model](../hardware/HandPack-C04.step)

## C03-E · Engineering iteration

The intermediate design introduced four face keys, a fixed power and data pair, and individual gateways. The mounting stacks measured 66, 67 and 68 mm. The Dex3 carried a separate rear enclosure for spare cable. C04 shortens those stacks by 18, 19 and 18 mm respectively.

## C02-M · First public preview

The [original revision](https://github.com/rovanji-pku/HandPack/tree/83ec60c565405ef15fc2e44ebee875321fc08e51) includes the three-bay concept, contact-driven collar and the earlier generic adapter templates. Its electrical pin assignments differ from C04.
