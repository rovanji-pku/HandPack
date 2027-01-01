# Rebuild and extend the adapter library

[Overview](README.md) · [Checks](CHECKS.md) · [Data](catalog/)

Use Python 3.12 from the repository root. The generators import the same [C04 parts](../handpack/) as the rack. The checked-in STEP, STL, PDF and [standalone selector](index.html) open without these dependencies.

## Rebuild the hardware

```bash
python -m pip install -r adapters/requirements.txt
python adapters/source/library.py
python adapters/source/options.py
python adapters/source/stack_checks.py
python adapters/source/exchange_path.py
python adapters/source/assembly.py
python adapters/source/access.py
python adapters/source/load_cases.py
python adapters/source/templates.py
python adapters/source/sheetbook.py
python adapters/source/catalogue.py
python adapters/source/pack.py
python adapters/source/sections.py
python adapters/tests/release.py
```

The CAD build creates local preview buffers. The packer puts them in the offline HTML with a copy of Three.js and OrbitControls r128. Only the packed file is distributed with the meshes for the interactive view. The [Three.js licence](viewer/LICENSE) applies to the viewer dependencies.

To regenerate one existing part after the first build, pass a family key to `library.py`. Repeat the affected checks and regenerate the index and selector. A single-family build updates its module, the optional parts and the library summary.

## Export a custom pair

```bash
python adapters/source/assembly.py A49 T23W --output build/RM75B_Wuji23.step
python adapters/source/assembly.py A50 T18W --r50 --output build/CR12_Wuji21.step
python adapters/source/assembly.py A49 T50 --s63 --output build/RM75B_O12.step
```

The command assembles and checks the specified HandPack solids. Select the matching original part using the [route table](ROUTES.md). The command has no vendor model database attached at run time. It accepts geometry codes including fit gauges.

## Reproduce the manufacturer comparisons

The reference models stay outside the project. Obtain your own copies from the links in [STEP placements](catalog/registrations.json), [mesh placements](catalog/mesh_registrations.json) and the [device table](models.csv). Extract the indicated STEP or mesh member from each package. Keep the original file contents, rename the local copy to the recorded `file` value and compare its SHA-256 digest. Use the same unit and axis conventions. Downloaded revisions can differ from the recorded ones.

```bash
python adapters/source/oem_check.py /path/to/reference-files
python adapters/source/mesh_check.py /path/to/reference-files
python adapters/source/wrist_check.py /path/to/reference-files
python adapters/source/profile_checks.py /path/to/reference-files
python adapters/source/ring_check.py /path/to/reference-files
python adapters/source/piper_check.py /path/to/reference-files
python adapters/source/socket_check.py /path/to/reference-files
python adapters/source/o12_check.py /path/to/reference-files
python adapters/source/pro_check.py /path/to/reference-files
python adapters/source/retained_check.py /path/to/reference-files
python adapters/source/palm_check.py /path/to/reference-files
```

For a smaller check, supply the named reference parts only. Use a separate output so that the full report stays intact.

```bash
python adapters/source/oem_check.py /path/to/reference-files T38P --output build/pro-only.csv
```

The registration origin is the contact datum in the supplier frame. The normal points out of an arm or into a hand. The rotation takes that normal to −Z. The optional first-axis vector and the roll in degrees fix clocking. Solid indices start at zero in Open CASCADE traversal order. Probe tuples give start XYZ, vector XYZ and diameter in mm. Mesh probes instead record two endpoints and a diameter. See [check definitions](CHECKS.md) for acceptance criteria. A reference hash or solid-count change warrants a new registration.

## Test the local viewer and reproduce the still

```bash
python -m pip install playwright
python -m playwright install chromium
python adapters/tests/web.py
blender --background --factory-startup --python adapters/source/studio.py
blender --background --factory-startup --python direct/render.py -- --wrists
```

The web test uses Edge on Windows and bundled Chromium elsewhere. It opens the file offline, switches language, checks fit options and compares downloaded files byte for byte. Set `BROWSER_CHANNEL` to another installed Playwright channel if needed. The still uses Blender 4.5 and the meshes from the CAD build.

## Add a device

1. Start in [models.json](catalog/models.json). Identify the physical part, revision and side. Record each route separately. Name the exact ring that stays or comes off.
2. Reuse an existing family if the register, hole directions, screw seats and cable openings agree. Otherwise add a family in [families.json](catalog/families.json) and implement the new device face in [library.py](source/library.py). Keep the C04 coupling, two permanent leads and bay interface fixed.
3. Record the reference origin and probe paths. Include a positive seating check, the native screw approach and the full wrist housing wherever possible. A model with only an internal bolt circle belongs in the gauge or unresolved category.
4. Rebuild the parts, sheets, catalogue, tests and viewer. Keep upstream files in your reference directory. Share the public source URL and the measured result.
