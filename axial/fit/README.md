# Try one E66 ear

![One locating boss, its receiver, and a cut through the screw and captive nut](sample.jpg)

[Play the cutaway](https://rovanji-pku.github.io/HandPack/joint.html?system=e66) · [Arm pilot STL](E66_pilot.stl) · [Tool receiver STL](E66_receiver.stl) · [Assembly STEP](E66_sample.step) · [Checks](checks.json)

Print the first two pieces in millimetres, at original size. Together they contain **5.07 cm³** of solid material. Use one M3 × 16 ISO 4762 socket-head screw, one M3 ISO 4032 hex nut and a 2.5 mm hex key. The sample reproduces the long pilot at the marked ear. It has no device attachment. Keep it supported on the bench.

1. Clear the first layer and any support material from the nut pocket and the three circular bores. The nut is nominally 5.5 across flats. Its pocket is 5.85 across flats.
2. Seat the nut against the floor on the arm half. Hold it in position. Slip the screw through the other half from the counterbored side.
3. Keep the screw tip behind the pilot recess. Align the two dimples and close the faces by hand. The Ø6 pilot has a 0.18 radial allowance. Its end clears the pocket floor by 0.25.
4. Advance the screw to its thread. Start by hand. At full seating the head is 0.35 below the face. Check the nut stays flat. Measure the face gap before and after releasing the screw.

A separate [shallow control](E66_short_control.stl) represents one of the other three sockets. The long pilot should stop **0.70 mm short** of closing against it. Keep the screw out during this check. Label the control separately.

The [single-station motion](sequence.json) uses the same five steps as the online cutaway. With the screw out, offsets of 0.15 mm clear the pilot and offsets of 0.25 mm cause interference in eight directions. This result is for the marked station. A complete wrist must seat four pilots together.

Record the actual dimensions, material, print direction and repeated fit. Check the ear root, shoulder and nut flats for permanent marks or cracks. The [local elastic study](../LOADS.md#one-ear-in-a-fixture) uses aluminium properties. It gives no load rating for a printed part.

[Arm pilot STEP](E66_pilot.step) · [Tool receiver STEP](E66_receiver.step) · [Shallow control STEP](E66_short_control.step) · [Full E66 family](../README.md)
