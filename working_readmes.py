"""Build navigation and instructions from the active holder definition."""
from pathlib import Path
import shutil

from catalogue import ROOT,records
from working_populate import URL
from working_oomp import write_text

NOTICE = "AI-generated CAD illustrations. Physical fit, retention and load capacity remain untested."


def publish(folder,p):
    d = p["oobb_details"]
    rel = folder.relative_to(ROOT).as_posix()
    link = f"{URL}/raw/main/{rel}/assembly/assembly_instructions.html"
    model = d["model"]
    case = " × ".join(f"{n:g}" for n in d["device_mm"])
    source = d["hardware"]["switch"]["identity_source"]
    pitch = f"{2*d['join_x']:g} × {2*d['mount_y']:g}"
    w,h = 15*d["width"]-1,15*d["height"]-1
    evidence = (f"Use this [original pattern]({source}) only with a measured {case} mm case. "
                "Check the feet match the 10 mm pockets on 70 × 65 mm centres, 1.5 mm deep. "
                "The row nearest the port edge is 34.5 mm from centre." if d["legacy"] else
                f"The [GS105v5 installation guide]({source}) specifies a {case} mm case. "
                "The four 2 mm stops leave 95 mm between them.")
    summary = f"""This holder uses a {w:g} × {h:g} mm base and two interchangeable straps. The four support screws are spaced {pitch} mm apart. {d['history']}

**Check your case first.** {evidence} The printed opening is {d['clear_width']:g} mm wide and {d['clear_height']:g} mm high. Measure your unit including its feet. Check that cables, indicators and vents remain accessible."""
    parts = []
    for piece in d["printed_pieces"]:
        leaf = f"part_{piece['index']}"
        parts.append(f"| [{piece['name']}]({leaf}/README.md) | 1 | [STL]({leaf}/3dpr.stl) · [SCAD]({leaf}/3dpr.scad) | {piece['note']} |")
    supply = []
    for item in d["hardware"].values():
        supply.append(f"- {item['quantity']} × [{item['name']}]({item['identity_source']})")
    steps = []
    for i,step in enumerate(d["steps"],1):
        steps.append(f"""### {i}. {step['title']}

{step['action']}

[<img src="assembly/cards/step_{i:02d}.png" width="510" alt="{step['title']}">](assembly/cards/step_{i:02d}.png)""")
    guide = "\n\n".join(steps)
    supplied = "\n".join(supply)
    rows = "\n".join(parts)
    checks = "\n".join("- "+line for line in d["details"][2:])
    mounting = f"""## Support and fit

[Full-size A4 mounting template](mounting_template.pdf) · [Preview](mounting_template.png)

The four corner countersinks are on {pitch} mm centres. Print the PDF at 100% and measure the 50 mm bar. The crosshairs locate holes in the support. The M3 screws and nuts only join the straps to the base.

{checks}

Install any support screws before placing the switch. Leave the ports and the power connector clear. The case drawing is a simplified envelope with illustrative port positions. Check the real plugs and cables before committing to a location."""
    write_text(folder/"README.md",f"""# {d['title']}

[Project](../../readme.md) · [Assembly PDF](assembly/assembly_instructions.pdf) · [Save offline viewer]({link}) · [Inventory](assembly/parts.csv)

{summary}

![Assembled and exploded views](3dpr_presentation.png)

## Parts

[Complete print STL](3dpr.stl) · [P1S project](working.3mf) · [Plate index](plates.yaml) · [Print layout SCAD](3dpr.scad) · [Fitted SCAD](assembly.scad)

[<img src="print_layout.png" alt="Bed orientation" width="420">](print_layout.png)

Print the complete layout once or use these individual files. The straps are identical. The numbered folders identify their installed positions. The P1S project uses one PLA slot with a 0.4 mm nozzle and 0.2 mm layers. The guide uses teal to distinguish the straps. Inspect the bridge layers above the hex pockets and screw heads in your slicer.

| Print | Quantity | Download | Orientation |
| --- | ---: | --- | --- |
{rows}

### Supply separately

{supplied}

Measure socket screws under the head. The reference head is 5.5 mm across and 3 mm high. The nuts are 5.5 mm across flats and 2.4 mm thick. Check that the screws finish flush underneath the base.

{mounting}

## Assembly

{guide}

{NOTICE}

[Source and build notes](README_AI.md) · [Piece records](pieces.json) · [Label](label_oomp.svg)
""")
    write_text(folder/"ASSEMBLY.md",f"""# {model} assembly

[Print files](README.md#parts) · [PDF](assembly/assembly_instructions.pdf) · [Download viewer]({link})

{supplied}

{mounting}

{guide}

{NOTICE}
""")
    write_text(folder/"README_AI.md",f"""# {model} source

Edit the [holder definition](../../config/part_details/{folder.name}/working.yaml). Keep the three physical piece numbers stable. Run the [complete build](../../README_AI.md) after changing dimensions, hardware or instructions.

[Source record](../../parts_source/{folder.name}/working.yaml) · [Part data](working.yaml) · [Digital checks](verification.json)
""")
    nav = ROOT/"navigation_oobb"
    leaf = nav/folder.name
    leaf.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(folder/"3dpr.stl",leaf/"3dpr.stl")
    write_text(leaf/"README.md",f"# {model}\n\n[Print the set](3dpr.stl) · [Assembly and individual parts](../../{rel}/README.md)\n")


def main(**kwargs):
    items = records(ROOT,kwargs.get("filter",""))
    for folder,p in items:
        publish(folder,p)
    if kwargs.get("filter"):
        return
    nav = []
    overview = []
    for n,(folder,p) in enumerate(items,1):
        d = p["oobb_details"]
        rel = folder.relative_to(ROOT).as_posix()
        model = d["model"]
        nav.append(f"- [{model}]({folder.name}/README.md)")
        pitch = f"{2*d['join_x']:g} × {2*d['mount_y']:g}"
        link = f"{URL}/raw/main/{rel}/assembly/assembly_instructions.html"
        overview.append(f"""## Plate {n} · {model}

{d['history']} Mounting centres measure **{pitch} mm**.

[![{model} assembled and exploded]({rel}/3dpr_presentation.png)]({rel}/README.md)

[Parts and steps]({rel}/README.md) · [Print layout]({rel}/3dpr.stl) · [P1S project]({rel}/working.3mf) · [Assembly PDF]({rel}/assembly/assembly_instructions.pdf) · [Offline viewer]({link}) · [Parts CSV]({rel}/assembly/parts.csv) · [Mounting template]({rel}/mounting_template.pdf)""")
    write_text(ROOT/"navigation_oobb/README.md","# OOBB switch holders\n\n"+"\n".join(nav))
    modern,legacy = (p["oobb_details"] for folder,p in items)
    assert not modern["legacy"] and legacy["legacy"]
    guide = modern["hardware"]["switch"]["identity_source"]
    panels = "\n\n".join(overview)
    write_text(ROOT/"readme.md",f"""# NETGEAR GS105 switch holders

**Measure the edge with the five Ethernet ports before printing.** The [GS105v5 installation guide]({guide}) lists a 101 × 94 × 27 mm case. The [original CAD](scad_output/base_8_width_7_height_35_0_mm_depth/3dpr.scad) places the 94 mm side across the opening. The two holders use different bases, straps and mounting templates.

| Port face | Plate | Base | Opening, width × height |
| --- | --- | --- | --- |
| 101 mm | 1 · GS105v5 | 134 × 104 mm | 101.5 × 27.75 mm |
| 94 mm | 2 · Original pattern, check your unit | 119 × 104 mm | 94.25 × 27.75 mm |

[Both plates in Bambu Studio](output/main/working.3mf) · [Print settings](output/main/README.md) · [OOBB navigation](navigation_oobb/README.md)

Print one matching set. Each uses a base, two identical straps, four M3 × 25 mm socket cap screws and four M3 nuts. Select separate flush support fixings. Check the complete case including feet, cable access and retention. The original pattern has no end stops.

{panels}

## Before mounting

Use the template for your chosen plate at actual size. Verify the 50 mm scale bar and compare the crosshairs with the printed base. These locate the holder fixings. The switch’s own wall slots use a different pattern.

[Rebuild and verification](README_AI.md) · [Archived files](scad_output/) · [OOBB conventions](https://github.com/oomlout/oomlout_oobb_version_5)

{NOTICE}
""")


if __name__=="__main__":
    main()
