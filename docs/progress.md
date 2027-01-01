# Build log

[Home](../README.md) · [Mechanical design](mechanics.md) · [Validation](validation.md)

## S68 · Manual plates

The [printed adapter library](../manual/) labels downloads by model and includes full-scale hole templates. Nine arm plates and 28 tool plates share a four-screw joint. The [252-pair test](../manual/pairs.csv) checks that joint independently of the device interface.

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
