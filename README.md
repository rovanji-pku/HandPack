<div align="center">
  <h1>HandPack</h1>
  <strong>One wrist. Three hands. The rack does the work.</strong>
  <br><br>
  <a href="docs/media/handpack.mp4"><img src="docs/media/exchange.gif" width="100%" alt="A rendered RealMan arm docks a parallel gripper, takes a three-finger hand and picks up a five-finger hand from the same rack"></a>
  <br>
  <sub>C02-M &nbsp;·&nbsp; Initial design preview &nbsp;·&nbsp; Rendered from a MuJoCo exchange sequence</sub>
  <br><br>
  <a href="https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/docs/media/handpack.mp4"><b>Watch the 13-second film ↗</b></a>
  &nbsp; · &nbsp;
  <a href="hardware/HandPack-C02M.step"><b>STEP assembly</b></a>
  &nbsp; · &nbsp;
  <a href="#run-a-swap"><b>Run a swap</b></a>
  &nbsp; · &nbsp;
  <a href="docs/progress.md"><b>Build log</b></a>
</div>

## Why change hands?

A parallel gripper is a good fit for a box. Three fingers can wrap around a bottle. A dexterous hand can reposition an object in the palm. HandPack explores how one robot could switch among those tools during a task.

Every hand gets the same tool plate. Every bay accepts that plate. The motor that turns the lock stays in the rack, so the arm carries only the coupling and the selected tool. To add a hand, change its mounting adapter and short harness.

**C02-M is the first mechanical configuration.** The geometry and exchange sequence run in simulation. The next build is a single physical bay. The electrical transceivers are still device-specific. The common contact layout leaves room for CAN, USB 2.0 and Gigabit Ethernet, each with its own wiring and interface electronics.

## How the lock works

![Three stages of the bayonet lock. The wrist seats, the fork pushes the stud, and a spring pin engages.](docs/media/lock.svg)

1. **Seat.** Two tapered pins guide the wrist into a round bore and a relieved slot. Three lugs enter the collar windows.
2. **Turn.** A lead screw moves a fork about 21 mm. The fork pushes an offset stud, turning the collar 30° while the contacts face each other.
3. **Retain.** The lugs carry the axial load. A spring pin blocks reverse rotation. The bay opens its gates once the pin seats.

On return, the rack supports the tool, a small eccentric retracts the pin and the fork reverses. [Explore the mechanism and adapter drawings](docs/mechanics.md).

## Run a swap

The contact model runs on a CPU with Python 3.12. Start with a 2 mm approach error, 1° of tilt and 2° of yaw.

```bash
git clone https://github.com/rovanji-pku/HandPack.git
cd HandPack
python -m pip install -r requirements.txt
python -m handpack.simulate --mass 4 --offset 2 0 1 0 2
```

The last phase is `axial_exit`. Open `build/results/physics/bench_force.csv` to see the fork load and the torque transferred to the collar. Try `python -m handpack.faults` to disconnect the drive and see what stops the exchange.

## What we tested

| Question | C02-M simulation result |
| --- | --- |
| Can each hand use every bay? | [9 of 9 pairings completed](evidence/physics/permutations.csv) |
| How sensitive is docking to the initial pose? | [51 scripted cycles completed](evidence/physics/sweep.csv) across approach, mass, friction and timestep variations |
| What turns the collar? | [Removing fork contact](evidence/physics/faults.json) left it at 0.22° with the motor running |
| What holds the lock without power? | [Under a 1.5 N·m reverse disturbance](evidence/physics/pawl_AB.json), the collar held at 29.42° with the pin and returned to 3.53° without it |

The tests use a compliant wrist and free rigid tools with simplified contact surfaces. The film adds offline inverse kinematics for the RealMan RM75-B and finger articulation for the three hands. [Read the test conditions and load cases](docs/validation.md).

## Reference hardware

| Device | Device-side plate | Integration work |
| --- | --- | --- |
| RealMan RM75-B | [Arm adapter](hardware/adapters/RM75B.step) | Confirm mounting depth and wrist load curve |
| AgileX PiPER two-finger gripper | [Parallel gripper adapter](hardware/adapters/PiPER_2F.step) | Retain the factory flange and check the gripper controller |
| Unitree Dex3-1, right | [Three-finger adapter](hardware/adapters/Dex3_1_R.step) | Gauge the palm threads and test USB enumeration |
| Sharpa Wave W01, right | [Five-finger adapter](hardware/adapters/Wave_W01_R.step) | Check flange seating and Ethernet signal integrity |

[Adapter profiles](hardware/profiles.json) · [Contact assignments](docs/electrical.md) · [Model sources](docs/credits.md)

## Next on the bench

- [x] Design the shared wrist, tool plate and three identical receivers.
- [x] Simulate docking, withdrawal, reverse torque and power sequencing.
- [ ] Machine one receiver and measure insertion force, backlash and gate retention.
- [ ] Test one harness at a time under load and verify the selected transceiver.
- [ ] Run repeated exchanges on a physical arm with a restrained dummy tool.

If you have a different hand, a dimensioned flange drawing and a photo of the cable exit would help. [Suggest an adapter](https://github.com/rovanji-pku/HandPack/issues/new).
