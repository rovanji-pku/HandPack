# R66 · What the face has to carry

[Six signed load directions for each pair](load_cases.csv) · [Calculation](loads.py) · [Fit sample](fit/)

With 3 kg at 200 mm, gravity applies 29.42 N and up to 5.884 N·m at the R66 joint. The four shallow screws each contribute only 17.36% of their tension to closing the gap. Keeping the **entire** face in compression can require high seat forces. Use the printed plates for supported fit trials.

### Example · RM75-B and Dex3-1 R

The A01 and T02 STEP files share 2,507.2 mm² of planar contact. The tool is on −Z. The two lateral directions have different results because the screw holes and pockets remove different areas of the face.

| Direction of gravity | Bending moment | Total closing force at first edge lift | Equal tension per screw in this model | Nominal head / nut pressure |
| --- | ---: | ---: | ---: | ---: |
| +X or −X | ∓5.884 N·m about Y | 730.4 N | 1,051.6 N | 65.7 / 50.7 MPa |
| +Y or −Y | ±5.884 N·m about X | 642.9 N | 925.5 N | 57.8 / 44.6 MPa |
| +Z | 0 | 0 | 0 | 0 / 0 |
| −Z | 0 | 29.42 N | 42.36 N | 2.65 / 2.04 MPa |

The +Z load pushes the faces together. A zero in this row describes the additional force needed to keep contact under that load alone. It gives no permission to omit screws.

**No torque setting follows from this table.** The values describe an ideal contact threshold. A real plate can start to open locally while the fasteners still retain the tool. Thin walls, printed roads, bearing indentation, creep, clearance and unequal tightening change the response. This table gives no rated payload or strength margin.

## Calculation

1. Collect the planar Z = 0 faces of both exported STEP files. Intersect the footprints after subtracting holes, sockets and pockets. Check each contour area against Open CASCADE. Repeat with 0.002 and 0.001 mm chord tolerances. The largest change in calculated closure was 0.081 N.
2. Put the combined hand and workpiece mass at (0, 0, −200) mm. Resolve each signed gravity load with 9.80665 m/s². Assume the keys take in-plane shear at the joint plane. Exclude inertia, cable pull, adapter mass, twist, impacts and vibration.
3. Represent face pressure by a linear field, *p = a + bx + cy*. Its area integral equals total closure plus the signed axial force. Its first moments in X and Y equal −My and Mx. Integrate over the actual common footprint using signed polygon moments.
4. Increase the symmetric closing force until the minimum pressure reaches zero. Check the extreme points of the convex hull and verify force and moment equilibrium. Compare the solver with the analytic results for a rectangular face under pure bending and pure axial force.
5. Divide closure by *4 sin(10°)* to compare equal screw tensions. The pressure columns divide this value by the projected bearing areas in [the plate checks](checks.json). Local stresses can exceed the averages.

The 1,674 rows describe only the R66 common joint. Some native interfaces are measurement gauges. Their inclusion documents the geometry of the shared face without assigning retention to the device side.

## Local seat deformation

[Five mesh sizes for each part](fit/local_response.csv) · [Reproduce the local model](local_response.py)

This calculation isolates each small [sample](fit/). A rigid fixture restrains the flat back face. A 100 N load acts normal to the square nut seat or the round head seat. The load is distributed across the bearing patch, including triangles that intersect its perimeter. The material model uses isotropic aluminium with E = 71,700 MPa and ν = 0.33. Printed materials require different data.

| Test piece | Finest linear tetrahedral mesh | Mean displacement along load | Volume-weighted 99.5th percentile von Mises stress |
| --- | ---: | ---: | ---: |
| Long key | 272,580 elements | 1.981 µm | 9.97 MPa |
| Matching pocket | 183,786 elements | 0.495 µm | 4.87 MPa |

The key moves roughly four times as far in this fixture. Refining the nominal mesh from 0.50 to 0.42 mm changed the mean displacement by 2.2% on the key and 2.7% on the pocket. The peak element stress remains sensitive to sharp edges and the restraint. The CSV includes that value for mesh review. Force and moment balance are checked in every run.

The fixture loads one isolated component at a time. Thread contact, preload loss, key-to-socket contact, joint opening and fatigue require a coupled model or bench tests. The 100 N case is independent of the full-face equilibrium estimate above.

Run `python -m direct.local_response` for this study. The solver uses the same linear tetrahedral routines as the C04 calculations. PyPardiso can accelerate the sparse solve when installed. SciPy provides the default fallback.

## Before a loaded test

Measure actual screw tension and seat indentation on a restrained coupon. Check key fit and both original mounting faces independently. Use a guarded, supported fixture to measure gap and slip in both directions of each axis. Check retained force after dwell and repeated assembly. The robot wrist limit and the equipment fasteners are separate constraints.

Run `python -m direct.loads` with the [direct CAD dependencies](requirements.txt) to regenerate the table.
