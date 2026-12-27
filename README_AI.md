# Rebuilding the GS105 holders

The [101 mm port face](config/part_details/oobb_holder_computer_network_switch_netgear_gs105_101_mm_port_face_9_width_7_height_36_mm_depth/working.yaml) and [94 mm port face](config/part_details/oobb_holder_computer_network_switch_netgear_gs105_94_mm_port_face_8_width_7_height_35_mm_depth/working.yaml) definitions share one switch-holder recipe. The model data, cutouts and fit checks are separate. Keep each folder name aligned with its taxonomy. The two identical straps have separate part numbers and files so each can be found by assembly position.

## Build

Use Python 3.12 with the project_base OOMP modules (including `oomp_populate_helper`) available on the import path. Install the packages in [requirements.txt](requirements.txt). The complete check uses OpenSCAD with Manifold, Blender, Bambu Studio and Microsoft Edge through Playwright. Run from the repository root with assertions enabled.

```powershell
python -m pip install -r requirements.txt
python -B action_make_all.py --slice --scad --browser
python -B -m unittest discover -s tests -v
```

`make_all.bat` and `working.py` also start the pipeline. For a single design append `--filter 101_mm_port_face` or `--filter 94_mm_port_face`. A filtered build only refreshes the selected design. Run the full build again before publishing the combined plate index and root navigation. The default build creates the print projects. The optional flags slice the printer projects, recompile published CAD and exercise the offline viewer. To check existing files without rebuilding, run `python -B working_validate.py --slice --scad`.

1. [Populate](working_populate.py) reads the definition. [OOMP populate](working_oomp_populate.py) creates the source record. [OOMP](working_oomp.py) materialises the full ID and labels.
2. [OpenSCAD](working_scad.py) produces individual solids, the print layout and the installed model. [Print profiles](working_3mf.py) place all three objects on a dedicated P1S plate. [Template generation](working_template.py) draws the four mounting centres at full scale.
3. [Assembly checks](working_fit.py) position the printed pieces, switch and fasteners. [Rendering](working_render.py) uses the shared OOBB studio. [Assembly instructions](working_assembly.py) and [readmes](working_readmes.py) publish the guide, inventory and navigation.
4. [Validation](working_validate.py) checks geometry, print projects, template, documentation and embedded downloads. [Browser checks](working_browser.py) exercise the viewer.


## Evidence and geometry

The [NETGEAR installation guide](https://www.downloads.netgear.com/files/GDC/GS105V5/GS105v5_GS108v4_IG_EN.pdf) gives 101 × 94 × 27 mm for the GS105v5. The [OOMP device record](https://github.com/oomlout/oomp_computer_version_5/tree/main/parts/computer_network_switch_5_port_netgear_gs105) uses the port edge as the width. The [reference mesh](source_file/hardware/gs105v5.stl) is a solid envelope. The fit check verifies its hash, bounds and volume. The 101.5 mm opening, 95 mm spacing between the low stops and 27.75 mm strap gap allow 0.5, 1 and 0.75 mm total clearance respectively. The 9 × 7 plate moves the support holes to 120 × 75 mm centres.

The [archived SCAD](scad_output/base_8_width_7_height_35_0_mm_depth/3dpr.scad) has a 94.25 × 101.25 mm cutout. The legacy version retains the 8 × 7 base, 105 × 75 mm support pattern and four foot recesses, 1.5 mm deep. The 94 × 101 × 27 mm case is a fit assumption for this orientation. Confirm the actual port edge and feet. No particular hardware revision is claimed for the narrow holder.

Both layouts put all three pieces on the bed. The [old STL](scad_output/base_8_width_7_height_35_0_mm_depth/3dpr.stl) placed the straps at X = 150 mm and their lowest face at Z = −26 mm. Validation realigns the legacy solids and compares them with a fresh compile of the archived source. It also checks distances from vertices to the opposite surface in both directions against the archived ASCII mesh, allowing 0.0006 mm for coordinate rounding.

The [socket screw](https://github.com/oomlout/oomp_hardware_screw_version_5/tree/main/parts/hardware_screw_socket_cap_hex_head_black_m3_diameter_25_mm_length) and [hex nut](https://github.com/oomlout/oomp_hardware_bolt_version_5/tree/main/parts/hardware_nut_m3) are shared OOMP models. The collision check excludes only their four mating pairs because the display models omit thread detail. Printed codes use the six-character OOMP format. PDF links go directly to the sources.

The five illustrated ports are schematic. Fit checks use complete rectangular envelopes. Check feet, plug access, ventilation, printed tolerances and retention on real hardware before use. No physical fit or load tests have been performed.
