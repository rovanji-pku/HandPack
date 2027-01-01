# Model sources

The rendered film uses manufacturer geometry with custom materials, mounting transforms and illustrative finger motion. The STEP mechanism is HandPack's own geometry. The original files remain in their upstream repositories. The [online selector](https://rovanji-pku.github.io/HandPack/) uses separately packaged, simplified display meshes. See the [additional sources and notices](https://rovanji-pku.github.io/HandPack/models.html) and [asset manifest](../web/assets.json).

- [RealMan RM75-B](https://github.com/RealManRobot/rm_models/tree/cff49bb40f5ed0728505c03bff0e521a0dc21acd/RM75) · [Wrist drawing](https://github.com/RealManRobot/rm_models/blob/cff49bb40f5ed0728505c03bff0e521a0dc21acd/RM75/dimension/RM75_End_Adapter_Hole_Position_Diagram.pdf) · Apache 2.0
- [AgileX PiPER and gripper](https://github.com/agilexrobotics/agx_arm_urdf/tree/680fa925cd00db7e2628563d2edc5540963045de) · MIT
- [Unitree Dex3-1](https://github.com/unitreerobotics/unitree_ros/tree/247d4bb35c692b82bd83e39a9ef710d6747c9c53/robots/dexterous_hand_description/dex3_1) · [Hand mounting reference](https://support.unitree.com/home/en/dex3-1_hand/about_dex3-1) · BSD 3-Clause
- [Sharpa Wave W01](https://github.com/sharpa-robotics/sharpa-urdf-usd-xml/tree/8007f8aba499373bf6cae0e5c2d8fd10148cae36) · [Electrical specifications](https://sharpa.com/pages/w01) · Apache 2.0

The [third-party notices](third-party) apply to the referenced assets. HandPack is published as a design preview with no project license selected.

Related work includes [SwapBot](https://personalrobotics.github.io/SwapBot/), [SO-101 Tool Changer](https://github.com/chaseab/so101-toolchanger) and [tool-stand-driven coupling mechanisms](https://patents.google.com/patent/US10759061B2/en).


## Engineering references

The references below establish individual pin functions and vendor-side interface conventions. Selection of specific components for the C04 carrier is preliminary. Connector gauges, thermal limits and the complete channel require measurements. Some AgileX pages require guest access.

| Reference | Material |
| --- | --- |
| RM-DR | [RM75 mounting pattern](https://github.com/RealManRobot/rm_models/blob/cff49bb40f5ed0728505c03bff0e521a0dc21acd/RM75/dimension/RM75_End_Adapter_Hole_Position_Diagram.pdf) |
| RM-I/O | [Wrist I/O, fourth generation](https://develop.realman-robotics.com/robot4th/quickUseManual/interfaceDescriptionArm) |
| RM-3 | [Wrist I/O, third generation](https://develop.realman-robotics.com/robot/quickUseManual/interfaceDescriptionArm) |
| RM-L | [RM75 loads and parameters](https://develop.realman-robotics.com/robot/robotParameter/RM75OntologyParameters/) |
| AGX-M | [PiPER mounting and keyed J6 drawing](https://cdn.shopify.com/s/files/1/0551/0630/6141/files/PIPER_Product_User_Manual_EN_1.pdf?v=1794214904) |
| AGX-V | [PiPER archived gripper ratings](https://www.agilex.ai/docs/s/agx-old-archive/p/BRSlzArbGI) |
| AGX-F | [AgileX answer on standalone CAN](https://github.com/agilexrobotics/pyAgxArm/issues/69#issuecomment-6199632066) |
| AGX-C | [PiPER CAN protocol](https://www.agilex.ai/docs/s/agx-robot-arm-products-cn-en/p/TQ1v8wLhTT) |
| AGX-P | [PiPER reference width codec](https://github.com/agilexrobotics/pyAgxArm/blob/c92a2eab50e2323f9a4bcd29a580edb853f5ae85/pyAgxArm/protocols/can_protocol/drivers/effector/agx_gripper/default/parser.py) |
| AGX-D | [PiPER Python effort field](https://github.com/agilexrobotics/pyAgxArm/blob/master/pyAgxArm/protocols/can_protocol/drivers/effector/agx_gripper/default/driver.py) |
| UT-M | [Dex3-1 electrical ratings](https://support.unitree.com/home/en/dex3-1_hand/about_dex3-1) |
| UT-D | [Dex3-1 mounting drawing](https://doc-cdn.unitree.com/static/2025/1/23/ed23aaa0354a4c7892a992a1b21d60ab_5226x1927.png) |
| UT-P | [Dex3-1 power lead](https://doc-cdn.unitree.com/static/2025/1/23/62f18a4f412a41e8814156db4b0b1009_2168x1035.png) |
| UT-U | [Dex3-1 USB lead](https://doc-cdn.unitree.com/static/2025/1/23/57641b25de744b089fd2e2ae23cd8d45_2016x1034.png) |
| UT-I | [Dex3-1 isolation module orientation](https://doc-cdn.unitree.com/static/2025/1/23/f0ba6739fe494f3aa1d5b8df77fa073b_5665x1884.png) |
| UT-S | [Dex3-1 local deployment](https://support.unitree.com/home/zh/dex3-1_hand/dex3_user_install) |
| UT-DDS | [Dex3-1 DDS topic and motor order](https://support.unitree.com/home/zh/dex3-1_hand/DDS-based_communication_method) |
| UT-PY | [Unitree SDK2 state fields](https://github.com/unitreerobotics/unitree_sdk2_python/blob/master/unitree_sdk2py/idl/unitree_hg/msg/dds_/_HandState_.py) |
| SW61 | [Sharpa Wave W01 User Manual, pp. 59–67, 79–100 and 151](https://documentationpdf.sharpa.com/api/pdf/wave) |
| SOM | [CompuLab UCM-iMX8M-Plus reference guide](https://compulab.com/wp-content/uploads/2023/11/ucm-imx8plus_reference-guide_2026-09-24.pdf) |
| TI-ISO | [TI ISO1042](https://www.ti.com/lit/ds/symlink/iso1042.pdf) |
| TI-DP | [TI DP83867IR](https://www.ti.com/lit/ds/symlink/dp83867ir.pdf) |
| TI-HS | [TI TPS48111-Q1](https://www.ti.com/lit/ds/symlink/tps4811-q1.pdf) |
| TI-USB | [TI TPS2553](https://www.ti.com/lit/ds/symlink/tps2553.pdf) |
| TI-DC | [TI LM5176](https://www.ti.com/lit/ds/symlink/lm5176.pdf) |

The voltage, contact and software documents are cited by link. No source CAD, manuals or SDK binaries from the manufacturers are bundled in this public tree. The [film](media/handpack.mp4) and stills use model-based posing, new lighting, finishes, cable routing and mounting geometry.
