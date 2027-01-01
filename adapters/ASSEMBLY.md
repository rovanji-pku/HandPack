# Assembly reference

[Device index](INDEX.md) · [Plate index](FAMILIES.md) · [Route comparisons](ROUTES.md) · [Full-scale sheets](faces.pdf) · [CAD checks](CHECKS.md)

## Identify the mounting face

Start with a supported, unpowered tool. Compare the device, the loose adapter and the installed assembly. A short cylinder can be a locator, part of the housing, a strain relief or a removable ring. Verify the part number and the disassembly procedure before removing it. Leave structural wrist covers, tendon anchors and sealed joints in place.

The reference plane is the shoulder that seats against the plate. The end of a projecting pilot lies beyond it. A decorative surround may stand higher. Check the seating diameter, projection, keyed edge, usable depth and hole direction independently.

All C05 parts use the C04 frame in millimetres. +Z points toward the arm. The centre of the coupling is Z = 0. +Y points into the bay. The sheet view looks down from +Z. Angles run counterclockwise from +X. When looking at the underside of a tool plate, the pattern appears mirrored. Keep the physical orientation mark visible before transferring a pattern.

## Assemble the two sides

1. Check the [model row](INDEX.md) and any option. Use the [family folder](FAMILIES.md) for the plate and one-sided module. A bridge plate fits the C04 M01 arm carrier. The A49, A49P and A50 plates carry the lead exit themselves.
2. Fit the native screws that will later be covered. For a clearance plate, the head sits in the plate and the screw runs into the device. A tapped plate receives a screw through an original adapter. Tap cores are smooth cylinders in STEP. Verify full threads and the bottom of blind holes on the actual part.
3. Route the original lead through the matching opening or strain relief. Check plug access, dynamic cable radius, pinch points and the clearance to the parking ears. The signal envelopes can be hidden in the selector. They reserve room for an interface board, native lead, and conversion hardware.
4. Bring the parts together by hand until the datum seats. Check that no pilot bottoms first. For a cuff, align the side axes with the native threads before starting the screws. Check tool access around the full circumference. Never pull misaligned faces together with screws.
5. Join the tool plate to the carrier using the indexed dowels and eight rear screws shown in the module. Where the housing would hide these screws, install the carrier before completing the outer attachment. Verify head seating, usable thread depth, screw grade and preload before committing to a length.
6. Inspect the [locked central assembly](library/examples/core.step). The driven collar rotates around the fixed electrical centre. The four torque keys, guide pair and parking rails stay on the C04 pattern. Check the original [bench sequence](../hardware/bench_checklist.csv) before testing motion.

## Wrist-specific decisions

| Interface | What to check |
| --- | --- |
| RealMan | The ECO62-B and GEN62-B-C4 solids use a 41 mm circle. A49P adds a centre register for GEN72-B and omits the projecting index. On several 6F variants, a set of pads sits 0.5 mm above the large surface. |
| Franka and other A50 arms | The 31.45 mm pilot projects 1.5 mm. Confirm that the mating face has a female recess. The optional 6 mm index projects 3 mm. Check the wrist housing, angled connector and screw depth. |
| ROKAE | Include [R50](library/options/R50_shoulder.step) on the CR7, CR12, CR18, SR3 and ZR6 references in the index. Attach the upper face first through the driver windows. The native holes turn by 22.5° relative to the lower face. Recalibrate the tool transform. CR20 uses the taller A80 crown. |
| PiPER | A27 fits the exposed J6. A40G fits inside the stock converter. A converter stays on one side of the joint. If both A40G and T27 are selected, two separate physical converters are needed. Each direct route keeps its matching keyed face. Confirm the J6 travel stop before use. |
| Unitree | The standalone Dex3-1 palm has a 30 × 10 mm pattern and shallow locators. The G1 Flagship hoop uses a different connection. Preserve the manufacturer isolation hardware. Verify the four proud Ø7 lands on the Dex5-1 before machining. |
| WUJI | The first-generation tongue replaces the external mount. Retain the OEM impact-resistant assembly if its release function is required. On 2.x remove only the slotted flange for direct mounting. Keep the inner wrist and the hand lead fixed. |
| Sharpa | Use the matching wrist A or B. The sleeve holes have different angular positions. A and B have different stock flanges as well. Check the side connector independently of the solid axial register. |
| BrainCo | T38 accepts the two Revo 2 stem lengths through the plate. Use the Ø38 shoulder datum. The cross screws sit 4.1 mm from it. Check actual entry below 3 mm. The Revo 1 drawing uses an Ø48 shoulder and a different station. |
| AGIBOT | For O12, seat part 230100169901 in [T50O](RINGS.md#agibot-omnihand-o12). Install the eight rear screws before inserting the flange. A 7 mm S63 spacer is only for the older T50 combination. The five-hole T38O insert replaces the original flange. The Pro 2025 uses a separate D-flat insert with four radial axes and two pins. |
| Ruiyan | Select [T26 for Ø34 or T26L for Ø36](RINGS.md). Each receives the matching factory part before that part joins the hand. For RY-H2-A1, W0611 and H6, keep the existing axial screws installed when retaining the 5 mm ring. T24 and T20 use the six independent radial bores, 2.2 mm in from the exposed face. T24D and T20D use the inner axial patterns after ring removal. |
| RealMan accessory plates | T49 replicates the arm-side receiver for named accessory plates. Some plates expose only four or five of the six positions. Use only the positions present on the real plate. An additional pilot or cable boss can change access. |
| Franka Hand | Use the two opposite positions called out by the R50010 drawing. Other T50 tools can use a different subset of holes. |

### WUJI 2.3 screw selection

Use the numbers on the [T23W sheet](library/tools/T23W/face.svg), looking from +Z. Both versions use positions **1 and 2**. Use **3** for the right-hand registration, **4** for the left. The spare upper position stays empty. The four smaller holes do not take the main screws. Keep the composite connector fixed to the hand instead of cycling it during tool changes.

### Fastener and driver gauges

The [access table](results/access.csv) lists trial smooth shanks, head envelopes, bit diameters and nominal entry. Open the [inspection STEP files](library/access/) to see their approach. For a screw passing through a clearance bore, subtract the material between the head seat and the tapped face from the under-head length. For a radial screw, subtract the radial distance from the head seat to the stem. Also account for the actual head type, chamfer, washers, available full threads and thread runout. Verify each screw before tightening. The access checks establish space in the plate. They do not establish pullout strength or prescribe torque.

## Measure the assembled wrist

The selector shows the distance between the two HandPack device seats. For a plain pair this includes the arm-side hardware, 18 mm coupling, 14.5 mm carrier and the tool-side seat height. The 52 mm R50 and 7 mm S63 options add their actual lengths. Male pilots projecting inside a device add no face spacing. The comparison table adds known original part offsets separately.

Use the real tool centre, mass and inertia for the robot configuration. Recheck moment, cable length and singularity clearance after changing a riser. Inspect the three-dimensional swept path including neighbouring tools, panel edges and connector loops. Initial motion tests need an external support and a clear work area.
