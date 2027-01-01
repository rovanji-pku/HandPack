# Mechanical interfaces

[HandPack](../README.md) · [Station STEP](../hardware/HandPack-C04.step) · [Validation](validation.md) · [Wiring](electrical.md)

Coordinates are in millimetres. Look from the arm towards the hand along −Z. The mating face is Z = 0. +Y points into the rack. Angles increase counterclockwise from +X in this view.

## What stays the same

| Interface | Nominal geometry | Where the force goes |
| --- | --- | --- |
| Guidance | Two Ø5 tapered pins at X = ±15.5, projecting 6.4 | One round bore establishes position. The other bore has an extra 0.46 of relief along X. |
| Torque | Four 3.50-wide radial keys at 69°, 111°, 249° and 291°, spanning radii 11.1 to 19.9 | The 3.54-wide slots have 0.020 side clearance per flank and 1.22 of working straight wall. |
| Seat | Key height 2.50, pocket depth 2.75 | The two flat faces seat with 0.25 of bottom clearance. |
| Axial retention | Three lugs, a 30° collar and a spring pin | The fork applies torque to a stud. The pin prevents the collar winding back. |
| Parking | Opposed support ears, 112 overall width, 156 bay pitch | The rack carries the tool while the release finger retracts the pin. |
| Electrical | 14 contacts on a fixed D-keyed insert | The collar moves around the insert. The pins carry no design torque. |

[Wrist plate](../hardware/coupler/W01_wrist.step) · [Tool hub](../hardware/coupler/T01_hub.step) · [Tool shoe](../hardware/coupler/T02_shoe.step) · [Collar](../hardware/coupler/R01_collar.step)

## The C04 stack

The 18 mm coupling has two 9 mm halves. A 10 mm arm plate and a 14.5 mm electronics cavity sit on opposite sides. Each hand has a separate 5.5 or 7.5 mm distal plate. All three use the same Ø78 carrier envelope, eight M3 fastener positions on a Ø70 circle and two rear drive pins. The rear drive pins are at 45° and 225°, one round and one relieved. The side opening depends on the native connector.

| Part | Attachment | Detail to gauge before machining |
| --- | --- | --- |
| M01 · RealMan RM75-B | 6 × M4 on Ø49, Ø4 index | Low-head M4 × 10, nominal 3.2 engagement in a 4-deep hole. Confirm clocking against the robot-side view. |
| N01 · PiPER two-finger | 6 × M3 on Ø27, first at 105° | Keep the OEM converter and M3 × 8 countersunk fasteners. Verify the M3 × 4 stop at R24.875 and 120° against the original slot. The side outlet steps below the shelf. |
| N02 · Dex3-1 right | 4 × M3 at (±15, ±5) | A low-head M3 × 6 with a 2.4 counterbore has 3.1 grip and 2.9 insertion. Two Ø4 locating pins project 1.85. |
| N03 · W01 right | 4 × M6 on Ø50 and Ø6 locating pin | Keep the OEM flange. Allow Ø31.7 × 2.35 for the pilot. Gauge M6 × 10 screw head seating and the actual wrist plug. |

The pilot and bolt locations above use manufacturer drawings and model-derived clocking. The CAD uses smooth thread envelopes. Thread engagement, fastener class, tool access, surface finish and the small remaining web thickness need physical checks. Low-head screws are part of this arrangement.

## The Dex3 rim cover

| Installed | Cover pulled back for inspection |
| --- | --- |
| ![Low profile rear cover on the hand-side cartridge](media/rim.jpg) | ![Cover displaced to expose the space reserved for an isolator](media/isolator.jpg) |

The original USB cable is specified as 1,150 mm including its internal length. C04 assumes a shorter re-terminated lead, keeps the isolation module and eliminates the coil. The 30 × 12 × 9 block is a **proposed allowance including connectors**. Unitree's connection drawing specifies the orientation but does not dimension this part. Measure it before finalising the cover. The cap ends at Y = 49.65, 10.65 beyond the 39 mm radius, and stays inside the axial stack. Its two screws can be removed without changing the contact face.

## Each bay moves independently

![Back of a single spring stage with the fixed support removed](media/springs.jpg)

The fixed rail sits behind three separate cassettes. Each carries its own parking ears' receiver, front gates, collar drive, release cam and cover. The front assembly moves as one. The rack attaches to a rigid bench in the render.

| Axis | Travel from seated datum | Model |
| --- | --- | --- |
| X, lateral | ±2.2 | Four opposing springs with a combined rate of 4.8 N/mm, 130 N·s/m equivalent damping and buffer engagement at ±1.8 |
| Z, vertical | −3.0 to +0.75 | Two springs with a combined rate of 24 N/mm, 285 N·s/m damping and buffers at −2.4 and +0.14 |
| Y, withdrawal | Fixed at the suspension | The arm slides the tool out along the rails after the gates clear. |

For each bay the simulation sets vertical preload from the parked mass. The physical design uses selective shims under the two spring seats. A different tool mass requires checking the preload. The upper buffer limits rise as the arm picks up the weight. Damper dimensions and forces are design targets. The extra travel complements a slow, compliant approach.

## Arm routing

Three padded bands hold split guides at links 2, 4 and 6. The jackets slide independently through the bores. The lower bow takes up the length as the elbow moves. A moulded backshell changes direction at the wrist. The [dressing STEP](../hardware/Arm-dressing.step) is a single reference pose. The [motion trace](../evidence/cable_trace.csv) gives the accumulated run to each guide, measured from the wrist.

The two terminal-to-terminal lengths in this working volume are approximately 820 and 785 mm. External cable lengths beyond the base entry are separate. Select dynamic cable stock to suit the measured bend limits and test pull, abrasion and surface clearance along the intended trajectory.

## New hand checklist

1. Keep the wrist, tool face and shoe. Measure the new mounting surface, connector body, mating direction and required service clearance.
2. Change the distal plate and its opening. Check screw insertion against the usable thread depth and preserve the rear pin lands.
3. Select the native interface and regulator for the tool. Allocate a unique ID and define the reported axis order.
4. Check every intended bay, including the approach and withdrawal sweeps. Verify the cable and the complete wrist load at the arm face.
