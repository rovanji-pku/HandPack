# What the simulation measures

[Home](../README.md) · [Failure tests](../evidence/physics/faults.json) · [Load table](../evidence/physics/loads2.csv)

## Follow the force

The MuJoCo model drives the rack motors. Two screw joints convert motor angle to gate travel and a third drives the fork. A separate eccentric withdraws the pawl. The collar is a free hinge on the tool. It receives torque through contact with the drive stud. The tool has six free coordinates and stays attached by contact.

The wrist follows a compliant Cartesian controller. The rack and holder use simplified collision geometry. A separate inverse kinematics pass maps the wrist track to a RealMan RM75-B. The arm motor torques and finger dynamics are outside the contact simulation.

| Check | How to inspect it |
| --- | --- |
| Collar torque | [Contact trace](../evidence/physics/demo_force_A.csv) and [motor trace](../evidence/physics/demo_drive_A.csv) for bay A, sampled every 5 ms |
| Tool release | [Omit the turn](../evidence/physics/negative.csv) and the wrist withdraws without carrying the tool |
| Loss of drive | [Disable the motor or remove fork contact](../evidence/physics/faults.json). Both keep the gates shut |
| Retention | [Cut drive torques and apply −1.5 N·m to the collar](../evidence/physics/pawl_AB.json). With the pin removed, the test stops when the collar turns back past 4° |
| Gate backdrive | [Disable the gate motors](../evidence/physics/faults.json). Removing the holding brake raises gate travel from about 0.08 mm to 16.4 mm under the simulated side load |

## Reproduce the runs

Install [the simulation dependencies](../requirements.txt) and run these commands from the repository root.

```bash
python -m handpack.interchange
python -m handpack.qualify
python -m handpack.faults
python -m handpack.retention
```

The logs go to `build/results/physics/`. In `simulate`, `--offset` takes X and Y in millimetres followed by pitch, roll and yaw in degrees. The command `python -m handpack.simulate --demo` runs a centered three-bay sequence. The checked-in permutation run starts with a 2 mm lateral offset, 1° tilt and 2° yaw.

The [51 cycles](../evidence/physics/sweep.csv) sample eight approach directions, several masses, friction multipliers and two integration steps. The [nine pairings](../evidence/physics/permutations.csv) come from three cyclic permutations of A, B and C. These are deterministic simulation cases.

## Load envelope

The design target is **3 kg including the hand and workpiece at 200 mm from the mating plane**. The screening model adds 1 kg of margin for adapters and hardware. At 2g the 4 kg equivalent mass produces 78.48 N and up to 15.696 N·m of bending. The tests cover positive and negative X, Y and Z, selected oblique directions and ±16 N·m torsion with a 2g axial load.

- [0.25 ms integration](../evidence/physics/loads1.csv) and [0.125 ms integration](../evidence/physics/loads2.csv) contain the same 28 cases.
- [Parked tests](../evidence/physics/parking.csv) apply six orientations of a 2g equivalent load to a single occupied bay.
- The retention checks bound separation, tilt, relative rotation, collar angle and pawl travel. The thresholds are in [qualify.py](../handpack/qualify.py).

## Structural checks

[Part-level results](../evidence/fea_summary.csv) report the smallest computed yield-to-peak-stress ratio for each part across the meshes and fixtures tested. The smallest ratio was 2.045 on the tool shoe. The model applies 750 N to a single lug, 480 N at a support edge and 130 N at the fork in separate linear-elastic analyses. It assumes 900 MPa yield strength for steel load parts and 430 MPa for aluminum. Peaks at fixture edges depend on the mesh.

After [rebuilding the CAD](mechanics.md), run `python -m handpack.statics` followed by `python -m handpack.face_load`. The solver uses Gmsh tetrahedra and SciPy, with an optional PARDISO backend. Fine meshes need substantially more time and memory.

Hardware rating requires measurements of preload, thread engagement, wear, fatigue, impact and the arm's load curve. The first bench trials will use a restrained dummy mass.
