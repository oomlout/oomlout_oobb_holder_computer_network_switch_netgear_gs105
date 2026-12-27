"""Publish labelled print leaves, landscape A4 books and self-contained viewers."""
from pathlib import Path
import csv
import json
import yaml
from PIL import Image,ImageDraw,ImageFont

from catalogue import ROOT,records
from components.instructions import assembly_booklet,assembly_viewer
from working_populate import URL,title
from working_fit import check, measurements
from working_render import stage_for,TOOLS
from working_printed_pieces import describe,write_exports,book_part,digest
from working_oomp import write_text

NOTICE = "AI-generated CAD illustrations. Physical fit and load capacity are untested."


def prepare_pieces(folder,p,raw):
    d = p["oobb_details"]
    specs = []
    for piece in d["printed_pieces"]:
        number = piece["step"]
        specs.append(dict(piece,step=number))
    rows = describe(folder,specs)
    for row in rows:
        leaf = folder/row["folder"]
        with Image.open(raw/f"part_{row['role']}.png") as picture:
            picture.thumbnail((320,320),Image.Resampling.LANCZOS)
            picture.save(leaf/"3dpr.png")
        row.update(quantity=1,plate=1,filament=1,assembly=True,usage=specs[row["index"]-1]["note"])
        for ext in ("png","stl","scad"):
            row[ext+"_sha256"] = digest(leaf/("3dpr."+ext))
        write_text(leaf/"piece.yaml",yaml.safe_dump(row,sort_keys=False))
    return write_exports(folder,rows)


def inventory(p,rows):
    from oomp_labels import printed_codes,digest_for
    items = {}
    for row in rows:
        item = book_part(row,URL)
        item.update(md5=p["md5"],plate=1,step=row["step"],bip_url=row["links"]["bip"],
                    md5_url=row["links"]["md5"],oomp_url=row["links"]["oomp"])
        items[item["key"]] = item
    d = p["oobb_details"]
    for key,ref in d["hardware"].items():
        if "reference_code" in ref:
            items[key] = dict(ref,key=key)
            continue
        alpha,_ = printed_codes(ref)
        url = "https://oom.lt/a/"+alpha
        items[key] = dict(ref,key=key,md5=digest_for(ref["id"]),md5_6_alpha=alpha,
                          short_label=url.removeprefix("https://"),short_url=url)
    steps = []
    added = []
    for i,step in enumerate(d["steps"],1):
        loose = {}
        for key in step["add"]:
            added.append(key)
            items[key]["step"] = i
            loose[key] = items[key]["quantity"]
        steps.append(dict(step,key=f"step_{i:02d}",number=i,loose_parts=loose))
    if sorted(added)!=sorted(items):
        raise ValueError(f"Assembly inventory mismatch at {p['id']}")
    return items,steps


def sheet(folder,raw,d):
    page = Image.new("RGB",(1440,808),"#f6f4ef")
    draw = ImageDraw.Draw(page)
    ink = "#243a3b"
    def face(size):
        file = Path("C:/Windows/Fonts/segoeui.ttf")
        return ImageFont.truetype(str(file),size) if file.exists() else ImageFont.load_default(size=size)
    draw.text((38,18),title(d),fill=ink,font=face(30))
    labels = ("Fitted position","Order of parts")
    views = ("book_cover","exploded")
    for i,(key,label) in enumerate(zip(views,labels)):
        with Image.open(raw/(key+".png")) as picture:
            picture = picture.convert("RGBA")
            picture.thumbnail((630,630),Image.Resampling.LANCZOS)
            page.paste(picture,(i*720+(720-picture.width)//2,375-picture.height//2),picture)
        draw.text((38+i*720,690),label,fill=ink,font=face(25))
    draw.text((38,752),NOTICE,fill="#465f5c",font=face(20))
    page.save(folder/"3dpr_presentation.png")


def publish(item):
    folder,p = item
    d = p["oobb_details"]
    output = folder/"assembly"
    raw = stage_for(folder)/"raw"
    with Image.open(raw/"book_cover.png") as image:
        image.save(folder/"3dpr.png")
        image.thumbnail((300,300),Image.Resampling.LANCZOS)
        image.save(folder/"3dpr_300.png")
    rows = prepare_pieces(folder,p,raw)
    output.mkdir(exist_ok=True)
    items,steps = inventory(p,rows)
    fields = ["part","quantity","identity","md5","md5_6_alpha","short_url","identity_source",
              "index","plate","step","bip_url","md5_url","oomp_url","key"]
    with (output/"parts.csv").open("w",newline="",encoding="utf-8") as stream:
        writer = csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore",lineterminator="\n")
        writer.writeheader()
        for obj in items.values():
            writer.writerow(dict(obj,part=obj["name"],identity=obj["id"]))
    details = list(d["details"][:2])
    details.extend(f"{step['number']}. {step['action']}" for step in steps)
    details.extend(d["details"][2:])
    details.append(NOTICE)
    book = dict(cover_title=d["model"],cover_subtitle="OOBB switch holder / 2 straps / 4 socket screws",
                logo_svg="source_file/oomlout_logo_unshaded_original.svg",logo_symbol_subpaths=3,
                project_url=URL,project_name=p["id"],holder_url=p["link_github"],
                details_title="Fit the switch",
                details=details,parts_title="Parts",summary_title="Printed parts",hardware_title="Supply separately",
                rear_caption="Four nuts in the underside pockets",
                front_caption="Order of parts",
                summary_step=True,summary_view="book_cover",signature_pages=4,
                viewer_layout="a4-landscape-four-step",viewer_start="page-01")
    data = dict(style=json.loads((TOOLS/"style.json").read_bytes()),parts=items,steps=steps,
                printed_keys=[r["role"] for r in rows],configuration_title=title(d),
                physical_item_count=sum(p["quantity"] for p in items.values()),book=book,
                intersections_mm3=check(folder,d),
                source_sha256={key:digest(folder/key) for key in
                               ("3dpr.stl","part_1/3dpr.stl","part_2/3dpr.stl","part_3/3dpr.stl","working.3mf")})
    write_text(folder/"verification.json",json.dumps(measurements(folder,d),indent=2)+"\n")
    assembly_booklet.publish(output=output,data=data,raw=raw)
    assembly_booklet.review_outputs(output=output,data=data)
    assembly_viewer.publish(output=output,data=data)
    with Image.open(raw/"bed.png") as bed:
        bed.save(folder/"print_layout.png")
    sheet(folder,raw,d)
    return folder.name


def main(**kwargs):
    kwargs.setdefault("filter","")
    for item in records(ROOT,kwargs["filter"]):
        publish(item)


if __name__ == "__main__":
    main()
