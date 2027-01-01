# C04 validation

[Home](../README.md) · [Mechanical design](mechanics.md) · [Electrical design](electrical.md) · [C05 interface checks](../adapters/CHECKS.md) · [S68 manual checks](../manual/)

The figures below come from geometry checks, contact simulation and software tests. No prototype was energized or load-tested. All quantities in the motion logs are model outputs.

## A normal exchange

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m handpack.simulate --offset 0.6 -0.25 0.32 -0.12 0.6
python -m handpack.interchange
python -m handpack.everyday
```

The five offsets are X and Y in mm, then tilt, roll and yaw in degrees. The carrier follows the measured wrist pose during the slow final approach. Each bay has its own two translation coordinates, return springs, damping, preload, buffers and travel limits. The motor drives a lead screw. Contact with the fork moves the collar. A free tool has no weld to the arm.

[Three cyclic placements](../evidence/physics/permutations.csv) cover all nine tool-to-bay pairings. The model uses detachable masses of 1.60, 1.85 and 2.40 kg. Each tool clears the bay, rises by about 60 mm and returns. These masses are design inputs.

### What changed with the springs?

The [paired comparison](../evidence/physics/everyday.csv) uses five small X/Y errors for each of three masses, with the stage both fixed and compliant. All 30 simulations completed. Tilt, roll and yaw are held at +0.32°, −0.12° and +0.60°. The integrator step is 0.125 ms.

| Metric over 15 approaches per fixture | Rigid | Independently sprung |
| --- | ---: | ---: |
| Median peak axial contact force | 27.29 N | 21.11 N |
| Largest axial peak | 30.43 N | 22.01 N |
| Median peak lateral force | 8.61 N | 8.93 N |
| Largest lateral peak | 10.46 N | 10.89 N |

The median axial peak fell by 22.7%. Lateral peaks rose slightly. The largest downward displacement during approach was 0.67 mm. The model includes passive springs and a compliant wrist. Changing the wrist gains, contact speed, installed mass or preload can change these results. The values do not establish a safe impact limit.

### Evidence

- [Lead motor voltage, current and motion](../evidence/physics/demo_drive_A.csv) and [fork-to-collar contact](../evidence/physics/demo_force_A.csv) for the first bay. The direct collar drive column stays at zero.
- [Hard-part travel sweep](../evidence/suspension_fit.json) at the centre and the four X/Z travel corners. Elastic pads and coils are excluded at the limit poses. The springs use target stiffness in the dynamic model.
- [Nominal STEP checks](../evidence/assembly.json) and candidate stack checks for [A](../evidence/fit_A.json), [B](../evidence/fit_B.json) and [C](../evidence/fit_C.json).
- [Gear mesh](../evidence/gear_mesh.csv) at 13 angular samples across one tooth pitch. Tooth outlines are illustrative and require a generated production profile.
- [Single-component elastic screens](../evidence/fea_summary.csv) for the thinner plates. Linear tetrahedra, rigid support patches and 7075 properties are assumptions. The calculation uses 4.2 kg at a 200 mm offset in 1g, with an additional torsion case at 8.24 N·m. The 3 kg hand-plus-object design target includes no rating for a particular hand. Check the actual payload curve and joint limits.

## Motion and cables

[RM75-B inverse kinematics](../evidence/rm_ik.json) covers 1,307 poses, with a minimum joint-limit margin of about 20°. [Mesh screening](../evidence/mesh_checks.json) covers 3,921 poses across three tool orders. Only the main order includes the arm. The screen excludes deliberate mounting contacts and selected adjacent parts. It does not test the full continuous configuration space.

The dress pack follows three guide frames. The path uses transported cross sections and a service loop near the base. Two independent length constraints set the bow of the leads. This is a kinematic model. It omits cable drag, frictional hysteresis and the force of the cable on the arm.

| Lead | OD | Modeled free length | Minimum centreline radius |
| --- | ---: | ---: | ---: |
| Power | 7.92 mm | 820.49 mm | 41.83 mm |
| Network | 6.72 mm | 785.23 mm | 34.60 mm |

[Segment-to-mesh screening](../evidence/wire_check.json) found 2.76 mm minimum clearance to the arm and 1.26 mm between the two jacket surfaces. Clearance is smaller within the guide bores. Minimum bend ratios are approximately 5.28 and 5.15 times OD. Verify cable ratings, shielding, abrasion, connector retention and motion with real stock. [Per-surface results](../evidence/cable_surfaces.csv) · [Per-frame measurements](../evidence/cable_trace.csv).

## Film checks

The 312-frame film uses sampled motion and time remapping. The spring stages follow the recorded motion. Wrist-mounted tools close and reopen only after locking and leaving the receiver. The three gestures use vendor joint axes and limits and have no grasped object. They do not predict grip force.

The transformation for each shaft is reconstructed from the unwrapped joint angle and its bearing centre. The rendered frame checks cover 18 axes per frame. The [record of evaluated transforms](../evidence/movie_rendered.csv) also compares decoded frames to the source above the caption band. [Housing and finger checks](../evidence/movie_check.json) include 4,680 housing queries and 154 candidate finger-pair queries. No tested intersections remained. The film compresses travel and extends the hand holds. It is not a timing benchmark.

## Software and interlocks

```bash
python -m handpack.loopback
python -m handpack.interlocks
python -m handpack.system_cycle
```

The [six combined runs](../evidence/physics/co_simulation.json) use the simulated support, gate, contact and pin positions together with synthetic voltage, discharge and acknowledgement inputs. An incorrect ID or missing heartbeat blocks pickup. Residual voltage blocks pin release. The [isolated gripper codec comparison](../evidence/agx_interop.json) covers 4,096 width-mode test vectors. This is a software check. The full communication channel and interlocks still need hardware tests.

## Rebuild the CAD and cable route

```bash
python -m pip install -r requirements-cad.txt
python -m handpack.coupler
python -m handpack.cartridge
python -m handpack.suspension
python -m handpack.assembly_step
python -m handpack.make_wires
python -m handpack.saddles
python -m handpack.dress_step
```

Generated files go under `build/`. The cable builder reads [derived arm poses](../evidence/poses/arm.json) and a [sampled simulation trace](../evidence/poses/trace.json) so it can run without a vendor model. The public tree includes original CAD, checks, measured simulation data and rendered media. The original device meshes and the standalone local review are kept separate.
