# HandPack online viewer

[Pair devices](https://rovanji-pku.github.io/HandPack/) · [E66 axial pair](https://rovanji-pku.github.io/HandPack/?system=e66&gap=65&mate=1) · [R66 example](https://rovanji-pku.github.io/HandPack/?system=r66&gap=68) · [Browse a library](https://rovanji-pku.github.io/HandPack/library.html) · [Embed examples](https://rovanji-pku.github.io/HandPack/embed.html) · [Model credits](../docs/models.html)

GitHub Pages serves [docs](../docs/) from the main branch. A link in a GitHub README opens the interactive view. Websites that allow frames can embed the same component.

```html
<iframe
  title="HandPack · WUJI 2.3"
  src="https://rovanji-pku.github.io/HandPack/?hand=wuji-wuji-hand-2-3&amp;handMount=direct&amp;view=device&amp;embed=1"
  width="100%" height="540" loading="lazy" style="border:0">
</iframe>
```

Choose **Share** to copy a URL or an embed snippet. The link records the system, arm, hand, mounting routes, active side, handedness, pose, separation, section and reference toggles. It reopens in a standard camera orientation.

## Pages and data

- [index.html](../docs/index.html) renders the selector. [library.html](../docs/library.html) opens one iframe at a time. [film.html](../docs/film.html) preserves the C04 film and pickup chapters.
- [geometry.js](../docs/geometry.js) resolves devices and routes. [viewer.js](../docs/viewer.js) loads the selected meshes, applies local transforms and renders on demand. [explorer.js](../docs/explorer.js) manages filters, download links and sharing.
- The geometry is loaded by part. Each HP01 display file has a four-byte signature, little-endian JSON length, aligned UTF-8 metadata, quantized XYZ vertices and indexed triangles. The packet uses gzip. The CAD parts keep their original assembly frame. Download the source STEP or STL instead of measuring a display mesh.
- The visual references use fixed upstream versions. The joint illustrations use link-local transforms and a small set of poses. A view labelled **Series** can represent several related revisions. RY-H9 has a separately labelled envelope sketch. Consult [model credits](../docs/models.html) and the original reference licences.

## Local use

Run from the repository root. Use a current browser with WebGL and streaming decompression.

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [localhost](http://127.0.0.1:8000/). The display uses local files. Original part downloads and source links point to GitHub or manufacturer sites. For a disconnected workshop, use the self-contained [C05](../adapters/index.html), [E66](../axial/index.html), [R66](../direct/index.html) or [S68](../manual/index.html) file. The E66 file includes the [axial screw cutaway](../axial/fit/index.html), a small test pair and all 80 CAD and print downloads. Manufacturer reference layers stay online. The R66 file includes the [side screw cutaway](../direct/fit/index.html), both print coupons, the optional negative control and all R66 plate exports.

## Refresh the online library

After rebuilding the automatic or direct plates, run these commands. The committed assets already contain the device and reference layers.

```bash
python -m pip install -r web/requirements.txt
python web/build.py
python -m direct.pack
python -m axial.pack
python web/gallery.py
python web/portable.py
python web/portable.py --system e66
node web/check.cjs
python -m unittest axial.test_release direct.test_release
```

The check uses Node.js 20 or newer. It verifies the index links, every display buffer, selected file paths, route pairing and URL round trips. It does not need a GitHub account, browser or network. Recreate the cards with Blender 4.5 after a geometry change.

To exercise the offline pages, run `python web/test_portable.py --e66` for E66 and `python web/test_portable.py` for R66 with Playwright. It launches a fresh browser context with network access disabled. The test compares the local CAD downloads with the published byte streams and checks the sample ZIP, full-scale drawing and public share URL.

## Recreate the licensed visual layers

The original files stay outside the repository. [assets.json](assets.json) lists the source of each URDF, parameter file and link mesh with its digest and local relative name. Store the corresponding files under a local reference directory. The FBX step is needed only for the independent Genie G1 arm. Registered mating parts use a separate directory with the original [C05 reference files](../adapters/BUILD.md#reproduce-the-manufacturer-comparisons).

```bash
blender --background --factory-startup --python web/fbx.py -- /path/to/device-files
python web/bodies.py /path/to/device-files
python web/envelope.py
python web/mating.py /path/to/c05-reference-files
blender --background --factory-startup --python web/cards.py
python web/gallery.py
node web/check.cjs
```

When adding a model, check its licence, local coordinate system, source version and mounting face. Record a separate model for a handed interface when needed. Avoid substituting a similar product silently. Keep the visual link, measured plate and release status independent.
