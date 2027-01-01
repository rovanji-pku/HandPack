# Try one R66 fastening point

![One key with its square nut, the matching pocket, and the fastened pair](stations.jpg)

[**Play the cutaway ↗**](https://rovanji-pku.github.io/HandPack/joint.html) · [Save offline HTML and sample ZIP](https://github.com/rovanji-pku/HandPack/raw/refs/heads/main/direct/fit/index.html) · [Long key STL](R66_long_key.stl) · [Matching pocket STL](R66_long_pocket.stl) · [Assembly STEP](R66_sample.step) · [Nut path STEP](R66_nut_loading.step) · [Geometric checks](checks.json)

Print the first two files at actual size in millimetres. They take 6.96 cm³ of solid material together before infill and supports. The pieces reproduce one station of the Ø66 joint. Use one [M3 × 8 button head and one thin M3 square nut](../README.md#assemble-a-supported-fit-sample). Keep the sample on the bench.

1. Check the two key faces, the nut slot and the side bore for residual supports. The pocket is 8.60 mm across, the key 8.20 mm. The side bore is Ø3.48 mm.
2. Hold the key facing up. Tip the nut to match the 10° screw axis. Bring it in from the free end of the key, just inside the tongue. At the level of the window, slide it 3.75 mm toward the outer rim. Hold the nut against its seat.
3. Lower the matching pocket over the key. The flat faces should meet without screw force. Check the gap with a light behind the parts. The key tip has 0.25 mm of axial clearance.
4. Insert the screw along the inclined bore. Use a 2 mm hex key. Confirm that the nut stays flat and the thread starts by hand. Check the head sits below the outer curve. Remove the screw completely before separating the parts.

The [interactive sequence](https://rovanji-pku.github.io/HandPack/joint.html) uses the actual sample solids. Choose **Cutaway** to show or hide the two sectioned faces. The [motion check](sequence.json) applies the viewer transforms to the complete, uncut STEP parts at 101 positions. The smooth thread envelopes illustrate screw pitch without modelling the helical flanks.

The nut path STEP shows **one nut at three successive positions**. A straight 7 mm feed along the screw axis hits the back plate. The lift and short slide clear the plate.

### Negative control

The optional [short pocket](R66_short_pocket_control.stl) is deliberately too shallow for the long key. Its floor stops the key 0.56 mm before the two faces meet. Identify it separately, try it by hand and keep the screw out. The negative control checks orientation only.

### Record a fit trial

Record the printer, material, layer orientation, measured key width, receiver width, nut thickness and actual screw length. Repeat the assembly by hand. Inspect the key root and the head and nut seats for cracking, permanent set or whitening. A printable fit sample has no device attachment and no assigned load.

The nominal model clears offsets of 0.10 and 0.15 mm along either local axis. A 0.25 mm offset causes a collision. These offsets describe one aligned station without its screw. A full wrist has four simultaneous constraints.

[Key STEP](R66_long_key.step) · [Pocket STEP](R66_long_pocket.step) · [Short control STEP](R66_short_pocket_control.step) · [Rebuild](../coupon.py) · [Full R66 joint](../README.md)
