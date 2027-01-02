# E66 · Axial clamping

[Six directions per pair](load_cases.csv) · [Joint comparison](comparison.csv) · [Calculation](loads.py)

Four axial screws apply their full tension in the direction that closes the joint. For the same 3 kg mass with its centre 200 mm from the interface, the A01 and T02 example requires an estimated **186.5 N per screw** at the most demanding of the six axis directions. The corresponding R66 estimate was 1,051.6 N with the earlier 10° inclination. The two geometries have different footprints. This compares the onset of edge lift.

## A01 + T02

The two nominal faces share 2,741.3 mm² of material. The hand sits on the −Z side. The 29.42 N gravity force produces up to 5.884 N·m at the joint.

| Gravity | Total closure at first edge lift | Equal tension per screw | Average pressure on the head seat |
| --- | ---: | ---: | ---: |
| +X | 741.6 N | 185.4 N | 13.11 MPa |
| −X | 746.2 N | 186.5 N | 13.20 MPa |
| +Y | 721.5 N | 180.4 N | 12.76 MPa |
| −Y | 721.7 N | 180.4 N | 12.76 MPa |
| +Z | 0 | 0 | 0 |
| −Z | 29.4 N | 7.35 N | 0.52 MPa |

The +Z load pushes the two faces together. All four screws still belong in the assembly. Considering gravity from any direction, the estimate for this pair reaches 192.0 N per screw. The numbers give no tightening torque or safe payload.

## Method

The calculation extracts the actual Z = 0 STEP faces, including the ears and holes. It intersects both contours and integrates an affine pressure field under force and moment equilibrium using the [same plate model as R66](../direct/LOADS.md#calculation). It assumes equal screw tension, no slip, shear transfer in the joint plane and a rigid pair with linear pressure until the first point unloads. Face opening and complete loss of retention are different events.

For a fixed closing force, pressure at each convex-hull vertex is linear in the three gravity components. The length of that sensitivity vector divided by the response to unit axial closure gives the worst possible closure at that vertex. The maximum over all vertices gives the any-direction value. The calculation checks that gravity in the corresponding direction reproduces the same result. Halving the tessellation tolerance from 0.002 to 0.001 mm changed the total closure by at most 0.061 N.

The 1,674 signed cases compare the shared interface. A gauge row has no assigned device retention. The model omits acceleration, off-axis centre of mass, external wiring forces, adapter weight, creep, friction, loosening, fatigue, manufacturing variation and local thread strength. Use a guarded fixture to measure preload, local yielding, slip and gap at the actual material, print orientation and hardware before powered trials.
