# Build log

[Home](../README.md) · [Mechanics](mechanics.md) · [Electrical integration](electrical.md)

## C02-M · Initial configuration

Three identical side-entry bays share a wrist interface. The arm and hand adapters carry the vendor-specific hole patterns. The current demo uses a fixed test stand. The rear mounting points are intended for a future robot-mounted rack.

| Area | Current result | Next test |
| --- | --- | --- |
| CAD | [299-solid STEP assembly](../hardware/HandPack-C02M.step) and [device plates](../hardware/adapters) | Gauge plate fit and the cable exits |
| Mechanism | [429 sampled interference comparisons](../evidence/brep_sweep.csv) | Measure insertion force and tolerance under load |
| Motion | [1,080 RM75-B inverse kinematics samples](../evidence/rm_ik.json) | Check the real wrist, cable loop and controller limits |
| Contact simulation | Three tool masses exchanged through every bay | Run the same sequence on a single instrumented bay |
| Electrical | ID, contact map and switching logic | Build and characterize separate physical transceiver paths |

## Changes that mattered

**The front keeper had to move.** The first rack held a tool at rest, but the pawl housing struck the front lip on the way out. The new gate lifts the lip with it. A separate relief in the shroud clears the cable boss on the wrist.

**The fork stroke alone could miss the lock.** Small pose changes left the collar just short of the pin. The controller now checks the angle and trims the fork position before it lets the pin seat.

**Storing a hand takes load too.** An unbraked gate backed out under a lateral load in simulation. The drive model now includes a holding brake. The next rig must demonstrate that behavior with power removed.

## C01 · Packaging study

A 12 mm pair established the concentric contact layout. The revised 18 mm pair leaves additional depth for the lugs, collar and carrier. C02-M is the geometry included here.
