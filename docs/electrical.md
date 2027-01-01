# Electrical integration

[HandPack](../README.md) · [Cable assignments](../hardware/trunk.csv) · [Native harnesses](../hardware/native_harness.csv) · [Transceiver schedule](../hardware/transceivers.csv)

## Two fixed cable runs

The RM75-B keeps its own motion controller. The two additional leads terminate at the wrist plate. The rack actuators and their sensors stay on the bench. No tool change requires a different arm cable.

| Lead | Conductors | Proposed function |
| --- | --- | --- |
| P | Two 2.5 mm² power cores and two 0.14 mm² identification cores in one jacket | 26 V ±1% protected feed, return and an isolated resistance measurement |
| N | Four 100 Ω balanced pairs | Gigabit Ethernet to the attached tool gateway. PoE disabled |

RealMan specifies 1 A typical and 1.5 A maximum on the six-pin wrist port. C04 leaves that port capped. Do not connect the external supply to it.

## HP14-E contact insert

The diagram looks from the arm toward the hand along −Z. The flat edge points toward +Y. The contact table uses one common assembly frame. Mirror the appropriate coordinate when looking directly at a loose mating face.

```text
                      +Y
               P1+    P2 ID    P3+
            P4 DA+ P5 DA− P6 DB+ P7 DB−
            P8 DC+ P9 DC− P10 DD+ P11 DD−
               P12−   P13 ID   P14−        +X →
```

P1 and P3 share the feed. P12 and P14 share the return. Each branch needs independent monitoring. P2 and P13 connect only to a floating identification resistor. The four pairs map to 8P8C pins 1/2, 3/6, 4/5 and 7/8. The upstream link crosses isolation magnetics before reaching the gateway PHY. The mechanical insert is a space claim. The channel still needs impedance, crosstalk, error-rate, contact resistance and thermal tests.

**C02 and C04 have incompatible electrical assignments.** Use a matching wrist, tool plate and gateway. The revision key and ID windows provide separate checks.

## Local adapters

| Module | Identity | Native interface | Unresolved item |
| --- | --- | --- | --- |
| A · PiPER two-finger | 2.2 kΩ | Regulated 24 V. Isolated CAN, nominally 1 Mbit/s with 11-bit IDs | Confirm connector orientation, firmware, termination, drive current and effort units |
| B · Dex3-1 right | 6.8 kΩ | 24–58 V device, 10 A maximum. USB 2.0 with the factory communication isolation module | Verify actual isolator outline, cable length, pair geometry and strain relief |
| C · W01 right | 15 kΩ | 18–28 V, 100 W average and 180 W for 10 ms. Separate local Ethernet PHY and magnetics | Verify OEM cable and power transients. Characterise the second network port |

**A.** The [AgileX standalone CAN answer](https://github.com/agilexrobotics/pyAgxArm/issues/69#issuecomment-6199632066) points to the gripper parser. In default width mode, 0x159 is the command and 0x2A8 is the feedback. The fields are big-endian. The first four bytes represent width in micrometres. The protocol table and the Python driver use different descriptions of the effort unit. HPLink retains raw counts. Keep angle-mode messages separate. The gripper manual's 50 W maximum at 24 V implies 2.08 A, while the original J6 outlet is rated 2 A. Verify the actual duty cycle and lead rating before use.

**B.** The [Unitree wiring drawing](https://doc-cdn.unitree.com/static/2025/1/23/f0ba6739fe494f3aa1d5b8df77fa073b_5665x1884.png) places the isolator between the hand and the USB host. Device faces the hand. The design assumes a short re-terminated cable including shielding and strain relief. The exposed side cover encloses a 30 × 12 × 9 mm allowance. No original module dimensions or isolation rating were inferred from this diagram. Use the right-hand DDS service and the order in the [axis table](../hardware/joint_order.csv). The first three positions belong to the thumb, followed by the middle finger, then the index finger.

**C.** Use only the external 12-pin wrist connection. Pins 1/2 supply power and 8/9 return it. MDI pairs 0–3 are 10/12, 7/6, 5/4 and 11/3 in positive/negative order. Avoid the internal 18-pad assignment. Use a single power input if using the OEM box. The reference adapter reads the 22 joint positions and checks hand side and serial number. The current protocol does not carry raw tactile imagery.

## Software

```bash
python -m handpack.loopback
python -m handpack.wiring
python -m handpack.interlocks
python -m handpack.system_cycle
```

HPLink/1 uses a four-byte big-endian length followed by a UTF-8 JSON object up to 4,096 bytes. Every attachment gets a new generation. A monotonically increasing sequence number, tool identity, model, units and axis order prevent accidental cross-tool reuse. The library implements three operations.

- `describe` reports the tool, native interface and dimensions.
- `read` returns the aperture in metres or joint positions in radians, along with device diagnostics.
- `preview` returns a conversion plan with the actuator disabled. It sends no motor command.

[Examples](../evidence/hplink_loopback.json) · [Profiles](../hardware/profiles.json) · [Reader interfaces](../handpack/readers.py) · [Controller logic](../handpack/interlocks.py)

The loopback uses synthetic states. A live integration needs device-specific SDKs, real measurements, watchdogs and its own safety circuit. Current budgets assume a 3 m one-way cable at 70 °C and 8 mΩ per power contact at end of life. At 11 A feed the estimated minimum Dex3 input is 24.64 V. This is a [design calculation](../hardware/power.csv). The sample modules reserve space for components. No PCB, firmware image or load-tested contact is supplied.

## Cold change sequence

Confirm support, both gates, identity, lock angle and pin travel. Precharge the bus, start the gateway and confirm native telemetry before opening the gates. To park a tool, close both gates, stop motion, inhibit the local output and verify discharge while the gateway is still online. Then disable the upstream link and main supply. The model waits for the measured bus to stay below 1 V and absolute feed current below 50 mA for 100 ms before permitting the pin to retract.

[Vendor references](credits.md) · [Power and handover tests](validation.md)
