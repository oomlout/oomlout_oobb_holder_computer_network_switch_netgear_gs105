# NETGEAR GS105v5 source

<!-- workshop:start -->
## Recreate this design

[Design](README.md) · [Edit inputs](../../config/part_details/oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth/working.yaml) · [Resolved record](working.yaml) · [Populated record](../../parts_source/oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth/working.yaml) · [Project workflow](../../README_AI.md)

Full ID `oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth`

Input | Value
---|---
`model` | `NETGEAR GS105v5`
`device_mm` | `[101, 94, 27]`
`port_count` | `5`
`width` | `9`
`height` | `7`
`depth` | `36`
`base_depth` | `4.5`
`strap_width` | `14`
`clear_width` | `101.5`
`clear_height` | `27.75`
`corner_radius` | `5`
`join_x` | `60`
`mount_y` | `37.5`
`screw_length` | `25`

Run from the repository root with Python 3.12 and OpenSCAD on PATH. The output goes to `build/recreate/` under this ID. This exports the committed geometry. Use the source workflow below after changing parameters.

```python
from pathlib import Path
import subprocess
import shutil

part = Path("parts") / "oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth"
output = Path("build") / "recreate" / part.name
output.mkdir(parents=True, exist_ok=True)
cad = shutil.which("openscad")
if not cad:
    raise FileNotFoundError("OpenSCAD")
files = ['3dpr.scad', 'part_1/3dpr.scad', 'part_2/3dpr.scad', 'part_3/3dpr.scad']
for name in files:
    dst = output / Path(name).with_suffix(".stl")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([cad, "-o", str(dst), str(part / name)], check=True)
    assert dst.stat().st_size > 84, dst
```

To rebuild from the editable definition, run `python action_make_all.py --filter oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth` from the repository root. This updates published files and can also refresh shared indexes.

**Check the result** — Check the strap gap and screw length against the selected case. Keep the GS105v5 and earlier switch footprints separate. Measure the case front and height including any feet. Check the release tabs on the plugs nearest the corners.

[Layout SCAD](3dpr.scad) · [Layout STL](3dpr.stl) · [Printer project](working.3mf) · [Plate assignments](plates.yaml) · [Assembly PDF](assembly/assembly_instructions.pdf) · [First of 3 indexed pieces](part_1/)
<!-- workshop:end -->

Edit the [holder definition](../../config/part_details/oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth/working.yaml). Keep the three physical piece numbers stable. Run the [complete build](../../README_AI.md) after changing dimensions, hardware or instructions.

[Source record](../../parts_source/oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth/working.yaml) · [Part data](working.yaml) · [Digital checks](verification.json)
