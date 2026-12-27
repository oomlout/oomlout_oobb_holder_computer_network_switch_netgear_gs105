"""Audit fitted meshes, print projects, assembly books and individual downloads."""
import argparse
import base64
import csv
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import fitz
import numpy as np
from PIL import Image
import trimesh

from catalogue import ROOT,records,read_yaml
from oomp_labels import printed_codes,digest_for
from working_printed_pieces import links
from working_scad import digest, source, compile_mesh, bed_y
from working_fit import check, measurements


def metadata(node):
    return {m.get("key"):m.get("value") for m in node.findall("metadata") if m.get("key")}


def projects(folder,items,required):
    index = read_yaml(folder/"plates.yaml")
    assert index["template_sha256"]==digest(ROOT/index["template"])
    assert len(items)==index["total_plates"]
    assert len(index["files"])==math.ceil(len(items)/9)
    reports = {r["file"]:r for r in index.get("slice_validation",[])}
    count = 0
    for vol in index["files"]:
        path = folder/vol["file"]
        assert digest(path)==vol["sha256"]
        with ZipFile(path) as archive:
            model = archive.read("3D/3dmodel.model")
            settings = ET.fromstring(archive.read("Metadata/model_settings.config"))
            printer = json.loads(archive.read("Metadata/project_settings.config"))
        assert printer["filament_type"][0]=="PLA" and float(printer["layer_height"])==.2
        bodies = re.findall(rb"<mesh>(.*?)</mesh>",model,re.S)
        objects = {x.get("id"):metadata(x) for x in settings.findall("object")}
        build = ET.fromstring(model[model.index(b"<build>"):model.index(b"</build>")+8])
        length = len(vol["plates"])
        assert sum(r['printed_pieces'] for r in vol['plates'])==len(bodies)==len(objects)==len(build)
        if required or reports:
            report = reports[path.name]
            assert report["sha256"]==vol["sha256"] and len(report["plates"])==length
        cols = math.ceil(math.sqrt(length))
        for n,(row,plate) in enumerate(zip(vol["plates"],settings.findall("plate"),strict=True)):
            base,p = items[count]
            count += 1
            assert row["part_id"]==base.name and row["plate"]==n+1==int(metadata(plate)["plater_id"])
            assert metadata(plate)["plater_name"]==p["name_proper"]==row["name"]
            assert row["printed_pieces"]==len(p["oobb_details"]["printed_pieces"])
            translations = []
            bounds = []
            for j,(obj,spec) in enumerate(zip(plate.findall("model_instance"),p["oobb_details"]["printed_pieces"],strict=True)):
                k = sum(r["printed_pieces"] for r in vol["plates"][:n])+j
                oid = metadata(obj)["object_id"]
                assert oid==build[k].get("objectid") and objects[oid]["name"]==spec["name"]
                assert objects[oid]["extruder"]=="1" and build[k].get("printable")=="1"
                file = base/(spec["source"]+".stl")
                assert row["source_stls"][j]==file.relative_to(ROOT).as_posix()
                assert row["source_sha256"][j]==digest(file)
                mesh = trimesh.load_mesh(file)
                vertices = np.array(re.findall(rb'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"',bodies[k]),dtype=float)
                faces = np.array(re.findall(rb'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"',bodies[k]),dtype=int)
                assert np.allclose(vertices,mesh.vertices-mesh.bounds[0],rtol=0,atol=.00001),file
                assert np.array_equal(faces,mesh.faces)
                tr = list(map(float,build[k].get("transform").split()))
                assert tr[:9]==[1,0,0,0,1,0,0,0,1] and tr[11]==0
                low = np.array(tr[9:11])-256*1.2*np.array([n%cols,-(n//cols)])
                high = low+mesh.extents[:2]
                assert min(low)>=2.999 and max(high)<=253.001 and (low[0]>=18 or low[1]>=28)
                translations.append(low-mesh.bounds[0,:2]-[0,bed_y(p["oobb_details"],j+1)])
                bounds.append((low,high))
            assert np.allclose(translations,translations[0],atol=.0001)
            from itertools import combinations
            for (a,b),(c,d) in combinations(bounds,2):
                assert np.any(b<=c) or np.any(d<=a)
            if required or reports:
                result = report["plates"][n]
                assert result["plate"]==n+1 and result["objects"]==len(bounds) and result["filament_slots"]==[1]
                assert not result["warnings"] and result["gcode_bytes"]>0
    assert count==len(items)
    return len(index["files"])


def book(folder,p):
    out = folder/"assembly"
    data = json.loads((out/"assembly_manifest.json").read_bytes())
    report = json.loads((out/"validation.json").read_bytes())
    for file,sha in data["source_sha256"].items():
        assert digest(folder/file)==sha
    assert data["printed_piece_count"]==3
    assert data["intersections_mm3"] == check(folder,p["oobb_details"])
    assert all(step["loose_parts"] == {k:data["parts"][k]["quantity"] for k in step["add"]} for step in data["steps"])
    assert data["physical_item_count"] == 12
    steps = p["oobb_details"]["steps"]
    assert [s["action"] for s in steps]==[s["action"] for s in data["steps"]]
    assert sorted(key for step in steps for key in step["add"])==sorted(data["parts"])
    with (out/"parts.csv").open(encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows)==len(data["parts"])
    for r in rows:
        item = data["parts"][r["key"]]
        assert int(r["quantity"])==item["quantity"] and int(r["step"])==item["step"]
        assert r["identity"]==item["id"] and r["short_url"]==item.get("short_url","")
    pdf = out/"assembly_instructions.pdf"
    html = out/"assembly_instructions.html"
    assert digest(pdf)==report["pdf_sha256"] and digest(html)==report["html_sha256"]
    viewer = json.loads(html.read_text(encoding="utf-8").split('<script id="viewer-data" type="application/json">')[1].split('</script>')[0])
    assert [x["steps"] for x in viewer["slides"] if x["kind"]=="instructions"]==[list(range(1,len(steps)+1))]
    assert len(viewer["slides"])==len(viewer["images"])==8
    assert {x["name"]:base64.b64decode(x["base64"]) for x in viewer["downloads"]}=={pdf.name:pdf.read_bytes(),"parts.csv":(out/"parts.csv").read_bytes()}
    with fitz.open(pdf) as document:
        assert len(document)==8
        assert folder.name in "".join(document[0].get_text().split()),folder.name
        for i,page in enumerate(document,1):
            assert abs(page.rect.width-842)<1 and abs(page.rect.height-595)<1
            with Image.open(out/f"pages/page_{i:02d}.png") as im:
                im.verify()
        for i in (2,3):
            assert {link["uri"] for link in document[i].get_links()}=={item["identity_source"] for item in data["parts"].values()}
    for i in range(1,len(steps)+2):
        assert (out/f"cards/step_{i:02d}.png").is_file()


def validate_part(folder,part,scad):
    d = part["oobb_details"]
    assert read_yaml(ROOT/"parts_source"/folder.name/"working.yaml")["oobb_details"]==d
    assert digest(ROOT/"navigation_oobb"/folder.name/"3dpr.stl")==digest(folder/"3dpr.stl")
    assert part["md5"]==digest_for(part["id"])
    assert part["md5_6_alpha"]==printed_codes(part)[0]
    mesh = trimesh.load_mesh(folder/"3dpr.stl")
    assert mesh.is_volume and mesh.body_count==len(d["printed_pieces"])
    assert all(abs(m.bounds[0,2])<.0001 for m in mesh.split())
    cad = (folder/"3dpr.scad").read_text()
    if scad:
        fresh = compile_mesh(cad)
        assert np.allclose(fresh.bounds,mesh.bounds) and abs(fresh.volume-mesh.volume)<.001
        assert fresh.euler_number==mesh.euler_number
    assert cad==source(d,"layout")
    assert (folder/"assembly.scad").read_text()==source(d,"assembly")
    book(folder,part)
    rows = json.loads((folder/"pieces.json").read_bytes())
    for spec,row in zip(d["printed_pieces"],rows,strict=True):
        leaf = folder/row["folder"]
        assert row["links"]==links(part,spec["index"]) and row["step"]==spec["step"]
        assert row==read_yaml(leaf/"piece.yaml") and row["role"]==spec["role"]
        for ext in ("png","scad","stl"):
            assert row[ext+"_sha256"]==digest(leaf/("3dpr."+ext))
        assert (leaf/"3dpr.scad").read_text()==source(d,spec["role"])
        single=trimesh.load_mesh(leaf/"3dpr.stl")
        y=bed_y(d,spec["index"])
        placed, = [m for m in mesh.split() if abs(m.bounds.mean(axis=0)[1]-y)<.02]
        assert np.allclose(placed.bounds,single.bounds+[0,y,0],atol=.001)
        assert abs(single.volume-placed.volume)<.02 and single.euler_number==placed.euler_number
        if scad:
            compare(single,compile_mesh(source(d,spec["role"])))
    for img in ("3dpr.png","3dpr_300.png","3dpr_presentation.png","print_layout.png","mounting_template.png"):
        with Image.open(folder/img) as art:
            art.verify()
    check_template(folder,d)
    report = json.loads((folder/"verification.json").read_bytes())
    assert report == measurements(folder,d)
    if scad and d['legacy']:
        legacy_check(d)


def compare(a,b):
    assert np.allclose(a.bounds,b.bounds,atol=.001) and a.euler_number==b.euler_number
    assert abs(a.volume-b.volume)<.03 and abs(a.area-b.area)<.03
    with np.errstate(invalid="ignore",divide="ignore"):
        for x,y in ((a,b),(b,a)):
            assert abs(x.difference(y,engine="manifold").volume)<.01


def legacy_check(d):
    # The archived print uses a displaced, upside-down duplicate of the fitted part.
    archive = ROOT/d["archive"]
    for saved in (False,True):
        file = trimesh.load_mesh(archive) if saved else compile_mesh(archive.with_suffix(".scad").read_text())
        original = sorted(file.split(),key=lambda m:m.bounds[0,0])
        assert len(original)==3
        for i,old in enumerate(original):
            if i:
                old.apply_translation([-150,-old.bounds.mean(axis=0)[1],-old.bounds[0,2]])
            new = compile_mesh(source(d,d["printed_pieces"][i]["role"]))
            if saved:
                # Original ASCII STL rounds coordinates at X > 100 to three decimals.
                assert old.euler_number == new.euler_number
                for a,b in ((old,new),(new,old)):
                    assert trimesh.proximity.closest_point(a,b.vertices)[1].max() < .0006
            else:
                compare(old,new)


def check_template(folder,d):
    mm = 72/25.4
    with fitz.open(folder/"mounting_template.pdf") as doc:
        assert len(doc)==1
        page=doc[0]
        assert np.allclose([page.rect.width/mm,page.rect.height/mm],[210,297],atol=.001)
        rects=[row["rect"] for row in page.get_drawings()]
        marks = [((r.x0+r.x1)/(2*mm)-105,142-r.y0/mm)
                 for r in rects if abs(r.width/mm-9)<.001 and r.height<.001]
        assert len(marks)==4 and any(abs(r.width/mm-50)<.001 for r in rects)
        base=trimesh.load_mesh(folder/"part_1/3dpr.stl")
        section = base.section([0,0,1],[0,0,1])
        holes = [loop for loop in section.discrete if abs(np.ptp(loop[:,0])-4.25)<.001]
        assert len(holes)==4
        for x in (-d["join_x"],d["join_x"]):
            for y in (-d["mount_y"],d["mount_y"]):
                assert any(np.allclose(m,[x,y],atol=.001) for m in marks)
                assert any(np.allclose((p.min(axis=0)+p.max(axis=0))[:2]/2,[x,y],atol=.001) for p in holes)


def main(**kwargs):
    if not __debug__:
        raise RuntimeError("Run without -O to check all assertions")
    kwargs.setdefault("filter","")
    kwargs.setdefault("slice_profiles",False)
    items = records(ROOT,kwargs["filter"])
    docs = []
    for folder,p in items:
        validate_part(folder,p,kwargs.get("scad",False))
        projects(folder,[(folder,p)],kwargs["slice_profiles"])
        docs.extend(folder.rglob("*.md"))
    if not kwargs["filter"]:
        docs.extend([ROOT/"readme.md",ROOT/"README_AI.md",ROOT/"output/main/README.md"])
        docs.extend((ROOT/"navigation_oobb").rglob("*.md"))
        projects(ROOT/"output/main",items,kwargs["slice_profiles"])
    count = 0
    for path in docs:
        for match in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"',path.read_text(encoding="utf-8")):
            url = "".join(match).split("#")[0]
            if url and "://" not in url:
                assert (path.parent/url).exists(),(path,url)
                count+=1
    print(f"Verified print files, inventory, template, assembly, offline downloads and {count} local links.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--slice",action="store_true",dest="slice_profiles")
    parser.add_argument("--scad",action="store_true")
    parser.add_argument("--filter",default="")
    main(**vars(parser.parse_args()))
