# One contact layout, three harnesses

[Home](../README.md) · [Contact coordinates](../evidence/contacts.csv) · [Pin map](../evidence/power/harness.csv) · [Tool profiles](../evidence/power/profiles.json)

C02-M keeps the contact positions fixed. Each hand gets its own short harness. The transceivers are still separate. The current work covers identification, routing logic and power sequencing in software. Hardware selection and board design remain open.

| Profile | Signal path | Power model |
| --- | --- | --- |
| A · PiPER | CAN reserved, original gripper controller to be checked | 24 V, 2 A example |
| B · Unitree Dex3-1 | USB 2.0 through the tool controller | 26 V sizing example for the documented 24–58 V variant, 10 A peak |
| C · Sharpa Wave W01 | Four matched pairs for 1000BASE-T | 24 V, 4 A example, peak to be confirmed |

### Identification and switching

P2 and P13 form a passive ID loop. The proposed codes are 1 kΩ, 3.3 kΩ and 10 kΩ, measured through a 4.7 kΩ pull-up. Power uses two contacts per polarity. The eight remaining positions can carry up to four pairs.

The controller starts isolated. After seating and locking, it checks the tool ID, the selected interface and the wrist sensors. It then switches one route, precharges the tool bus and monitors voltage and current. Before release it inhibits the tool, isolates and discharges the bus, and checks the support and both gates.

Keep USB VBUS separate from motor power. Use break-before-make routing, with dedicated CAN, USB and Ethernet hardware. A future gateway can expose a common host API while preserving each device's native protocol.

### What has been exercised

Run `python -m handpack.interchange`, then `python -m handpack.coupler` with the CAD dependencies installed, and `python -m handpack.interfaces`. The last command maps simulated mechanical observations to an electrical state machine and runs [54 fault inputs and 36 ID corner cases](../evidence/power/verification.json).

The model assumes a 22 Ω precharge resistor and a 470 µF load. At 10 A a 10/15 mΩ parallel contact pair splits the current 6/4 A. Both power polarities together dissipate about 1.2 W at those resistances. That estimate guides connector selection. Contact bounce, temperature rise, USB enumeration and Gigabit Ethernet link quality still need bench measurements.
