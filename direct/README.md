# R66 · Round direct adapters

For a new direct assembly with four recessed axial screws, see [E66](../axial/). Use R66 on both sides of an existing side-screw build.

The matching arm and tool plates meet on a flat circular face. Four keyed tongues enter the tool plate. Four recessed side screws draw the plates together. Nothing turns at the wrist during installation.

![Closed joint on the left, separated R66 joint in the centre, nested cuff on the right](studio.jpg)

[Save offline HTML](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/index.html) · [Open the interactive pair](https://rovanji-pku.github.io/HandPack/?system=r66&gap=72) · [Find a model](INDEX.md) · [STEP plates](cad/) · [Fit meshes](print/) · [Assembly](examples/R66_A01_T02.step) · [Exploded STEP](examples/R66_A01_T02_exploded.step) · [Checks](checks.json)

Use **Explode** to back out the four screws and separate the plates. Select **Section** to look into the sockets. **Face view** produces a full-size comparison sheet for the selected native hole patterns.

[Try RM75-B with a left WUJI Hand 2.3](https://rovanji-pku.github.io/HandPack/?system=r66&arm=realman-rm75-b&hand=wuji-hand-2-3-l&handMount=direct&view=pair&mate=1&gap=55). **Mating part** shows original interface surfaces in bronze where a matching registered visual is available. The device bodies remain independent previews. The [orientation tests](../manual/test_frames.py) preserve the original handedness.

## At the workbench

Save [one HTML file](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/index.html) and open it in a recent WebGL browser. It includes all 40 R66 plate types, their 80 STEP and STL files, the 1:1 face sheet generator and the [five-step cutaway](fit/). Select **See inside one screw** to open the cutaway and get the sample ZIP. File extraction works offline. **Share** creates a public viewer link. Manufacturer previews and external documentation are available on the website.

## How much smaller?

![Same-scale view of the S68 four corners and R66 circular pair on a RealMan wrist and Dex3 palm](comparison.jpg)

The left pair uses S68. The right pair uses R66. Both take RM75-B and Dex3-1 R. The maximum centred envelope changes from Ø115.37 to Ø66 mm. The flat mounting planes are still 21 mm apart. The R66 screws finish inside the cylindrical skin.

34 of 40 plate types fit the Ø66 envelope. Wider native features set the remaining diameters. A07 uses Ø102 for a six-hole Ø80 wrist, A08 uses Ø79 for the outer xArm holes, and A09 uses Ø71 for the Ø62 wrist cup. T03 uses Ø72 for the Wave ears, T07 uses Ø68 and T09 uses Ø78 for the retained O12 skirt. Each profile keeps a circular perimeter. An original device itself can be wider.

**Choose R66 on both sides.** The A and T suffixes refer to the original device families. The connection is independent of the [S68 corner joint](../manual/) and the [C05 rack](../adapters/). Existing S68 users can still obtain their original matching halves.

## Assemble a supported fit sample

[![The long key, receiver and assembled single-station sample](fit/stations.jpg)](fit/)

[Play the cutaway assembly](https://rovanji-pku.github.io/HandPack/joint.html) or [print a single station](fit/) to check the fit before printing a full pair. The [3 kg load study](LOADS.md) explains why these are bench samples. Under lateral gravity, a 200 mm offset makes the small head and nut seats particularly important.

| Shared hardware | Quantity | Nominal dimensions |
| --- | ---: | --- |
| [ISO 7380-1 button-head screw](https://fullerfasteners.com/tech/iso-7380-1-specifications-hex-socket-button-head-screws/) | 4 | M3 × 8, 0.5 pitch, Ø5.7 × 1.65 head, 2 mm hex |
| [DIN 562 thin square nut](https://aspenfasteners.com/m3-0-5-din-562-metric-thin-square-nuts-a2-stainless-steel) | 4 | M3, 5.5 across flats, 1.8 thick |

1. Fit the native screws or nut inserts first. The mounting pattern on each side may be rotated about +Z to clear the side passages. The [index](INDEX.md) gives the angle relative to S68. Check the tool frame, side connector, cable and hand orientation.
2. Bring each tilted nut from the free end of the key to its inward-facing window. Slide it 3.75 mm toward the rim along the inclined axis. A long straight feed hits the base. [See the insertion sequence](fit/R66_nut_loading.step). Hold the nut flat against the stop until the receiver covers the pocket. Check that the nut is present in each window before joining.
3. Align the deeper tongue at 30° with its matching recess. Lower the tool plate along Z until both faces meet by hand. The longer tongue resists reversed assembly. Never pull a misaligned joint together with the screws.
4. Start all four screws from the edge. The bit points inward and **10° toward the arm**. The normal component of screw tension draws the faces together. The tongue flanks provide positive rotation stops. Keep the tool supported and tighten gradually in a cross sequence.
5. When separating the halves, remove all four screws completely, support the loose nuts and withdraw along the axis. The joint has no powered latch or electrical contacts.

The side screws do not replace the original fasteners at the arm and tool. R66 changes the common joint only. Use the device-specific attachment method and observe the [mounting restrictions](../manual/INDEX.md). The gauge rows provide no retention. Check the original screws against the actual device and the seating plane.

### Thin-walled wrists

The two halves of the joint need the same R66 interface. Device-side lips vary by wrist. On T12 and T13, the exposed ring sits between an outer cup, two straight rails and a short tapered pad. Leave the original axial screws installed. Check the [opening direction and cable gauges](../adapters/RINGS.md#ruiyan-h2-and-h6-with-the-original-ring) before trying the radial fasteners. T01 supports the PiPER converter on both sides of its grooved rim. For T21 and T22, fit the bare wrist between the concentric pilots and the outer cuff.

Removing the H2 or H6 ring exposes a different mounting face. [See the side-by-side comparison](../adapters/RINGS.md#ruiyan-h2-and-h6-after-ring-removal). On T24, six separate arcs pass between the screw bosses. On T25, four shorter guides leave the H6 connector free.

### Bare A and B wrists

| Device | Plate | Side screw axes | Matching part |
| --- | --- | ---: | --- |
| [Sharpa Wave W01 R, wrist A](https://rovanji-pku.github.io/HandPack/?system=r66&hand=sharpa-wave-w01-r-wrist-a&handMount=direct&view=plate&mate=1&gap=56) | T29 | 5 | Remove flange A. Point the lead toward −X. |
| [Sharpa Wave W01 R, wrist B](https://rovanji-pku.github.io/HandPack/?system=r66&hand=sharpa-wave-w01-r&handMount=direct&view=plate&mate=1&gap=56) | T30 | 6 | Remove flange B. Keep the two splits at ±Y clear. |
| [PiPER gripper without its converter](https://rovanji-pku.github.io/HandPack/?system=r66&hand=agilex-piper-two-finger-gripper&handMount=direct&view=plate&mate=1&gap=56) | T31 | 4 | The D flat faces −X. Seat the shoulder against the lip. |

The [socket report](../adapters/results/socket_checks.csv) compares all three mounts with the original wrist or end cap at 12 axial positions. See [sizes and screw checks](../adapters/RINGS.md#sharpa-wave-w01). Switch to **Keep adapter** for the T03 factory flange B or T01 converter. The plate view can overlay the installed part on these five routes.

### Key geometry

The mounting plane is Z = 0, with the arm on +Z. Viewed from +Z, the four sites lie at 30°, 150°, 210° and 330°. The nominal keys span R21.85–27.55, width 8.2 mm. One reaches 8.44 mm and the others 7.63 mm. The nominal side allowance is 0.20 mm per wall and the axial end gap is 0.25 mm. The head and square nut seat on planes normal to the same screw axis.

On T22 and T31, each native side counterbore ends at the shoulder. The Ø5.5 head has 0.25 mm nominal clearance above the flat face. Check the actual screw head diameter and first-layer accuracy around these shallow edges.

Use the [STEP assembly](examples/R66_A01_T02.step) to check the stack. Threads are represented by smooth cylinders. STL files are bed-oriented in mm. Review bridges, inside roofs, raised pilots, support removal, print shrinkage and nut fit. Use these first prints for supported, unpowered fit checks. Clamp force, load rating, loosening and fatigue need physical measurements.

## Verify

- [40 part checks](checks.json) cover STEP and mesh geometry, nut loading, smooth shank and head paths, bearing seats, straight bit approach and the retained native features.
- [279 assembled pairs](pairs.csv) compare all nine arm sides and 31 tool sides. The nominal intersection threshold is 0.0001 mm³.
- [Insertion checks](paths.csv) cover all families paired with reference A01 or T02. They sample six gaps, check the seating stop and deliberately turn the opposite plate by 90°, 180° and 270°.
- [Arm mesh checks](../manual/wrist-mesh.csv) include PiPER, its H, L and X variants and NERO. [OmniHand Pro checks](../adapters/results/pro_wrist.json) include the surrounding wrist shells.
- [Registered part checks](references.csv) match the accessible reference solids and the side driver clearance. A surface-only entry has no solid intersection result. A clearance-only mesh can be part of a larger assembly and may not touch the plate itself.

Run from the repository root with Python 3.12 and the [CAD dependencies](requirements.txt).

```bash
python -m direct.build
python -m direct.verify
python -m direct.coupon
python -m direct.loads
python -m direct.pack
python -m direct.sequence_check
python web/portable.py
python -m unittest direct.test_release direct.test_seats manual.test_frames
blender -b --factory-startup -P direct/render.py
blender -b --factory-startup -P direct/render.py -- --fit
```

The optional motion check reads the same placement function as the website and needs Node.js 20 or newer. The [local seat analysis](LOADS.md#local-seat-deformation) is a separate calculation.

Optional outside references use the same filenames and registrations as the S68 tests. Run `python -m direct.references PARTS HANDS MESHES` with the isolated accessory and arm STEP directory, the full hand STEP directory and the visual mesh directory. The three new bare cap comparisons also read the Wave wrist A, Wave wrist B and PiPER gripper meshes from the first directory using the [C05 names and digests](../adapters/catalog/mesh_registrations.json). Original equipment files stay outside the repository.
