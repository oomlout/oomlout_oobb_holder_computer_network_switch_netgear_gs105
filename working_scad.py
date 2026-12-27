"""Split the OOBB mount into three bed-level solids."""
from catalogue import ROOT, records, read_yaml
from working_oomp import write_text
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import trimesh

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_mesh(code):
    exe = os.getenv("OPENSCAD_EXE") or shutil.which("openscad") or "C:/Program Files/OpenSCAD (Nightly)/openscad.exe"
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root/"part.scad").write_text(code,encoding="utf-8")
        cmd = [exe,"--hardwarnings","--export-format","binstl","-o","part.stl","part.scad"]
        result = subprocess.run(cmd,cwd=root,capture_output=True,timeout=75,
                                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode or b"ERROR:" in result.stderr or b"WARNING:" in result.stderr:
            raise RuntimeError(result.stderr.decode(errors="replace")[-550:])
        mesh = trimesh.load_mesh(root/"part.stl")
        if not mesh.is_volume:
            mesh.update_faces(mesh.area_faces>0)
            mesh.remove_unreferenced_vertices()
        if not mesh.is_volume:
            raise ValueError("OpenSCAD produced an open mesh")
        return mesh


def parameters(d):
    straps = [s["y"] for s in d["printed_pieces"][1:]]
    return f"""// Dimensions in millimetres. Origin at the centre of the underside.
$fn = 50;
w = {15*d['width']-1};
h = {15*d['height']-1};
r = {d['corner_radius']};
b = {d['base_depth']};
z = {d['depth']};
strap = {d['strap_width']};
rail_y = {straps};
gap = {d['clear_height']};
opening = {d['clear_width']};
x = {d['join_x']};
mount_y = {d['mount_y']};
aux_y = {d['auxiliary_rows']};
small_y = {d['small_rows']};
foot_x = {d.get('foot_x',0)};
foot_y = {d.get('foot_y',[])};
foot_r = {d.get('foot_radius',0)};
foot_depth = {d.get('foot_depth',0)};
stop_x = {d.get('stop_x',0)};
stop_w = {d.get('stop_width',0)};
stop_h = {d.get('stop_height',0)};
stop_d = {d.get('stop_depth',0)};
stop_gap = {d.get('stop_gap',0)};
bolt = {d['screw_length']};
nut = {d['nut_depth']};
hex_r = {d['nut_radius']};
bore = {d['bore_radius']};
head = {d['head_radius']};
layer = {d['bridge_layer']};
"""


MODULES = """
module blank(width, height, depth) {
    hull()
        for (i=[-1,1], j=[-1,1])
            translate([i*(width/2-r),j*(height/2-r),0]) cylinder(h=depth,r=r);
}

// The same two closing cuts as the original OOBB socket and nut pockets.
module bridge() {
    translate([-1.75,-3.25,0]) cube([3.5,6.5,layer]);
    translate([-1.75,-1.75,layer]) cube([3.5,3.5,layer]);
}

module base() {
    difference() {
        union() {
            blank(w,h,b);
            if (stop_h > 0)
                for (i=[-stop_x,stop_x],j=[-1,1])
                    translate([i,j*(stop_gap+stop_d)/2,b+stop_h/2])
                        cube([stop_w,stop_d,stop_h],center=true);
        }
        if (foot_depth > 0)
            for (i=[-foot_x,foot_x],j=foot_y)
                translate([i,j,b-foot_depth]) cylinder(h=foot_depth,r=foot_r);
        for (i=[-x,x]) {
            for (j=[-mount_y,mount_y]) translate([i,j,0]) {
                cylinder(h=b,r=2.125);
                translate([0,0,b-3]) cylinder(h=3,r1=2.125,r2=3.75);
            }
            for (j=small_y) translate([i,j,0]) cylinder(h=b,r=bore);
            for (j=aux_y) translate([i,j,0]) cylinder(h=b,r=3.25);
            for (j=rail_y) translate([i,j,0]) {
                cylinder(h=b,r=bore);
                cylinder(h=nut,r=hex_r,$fn=6);
                translate([0,0,nut]) bridge();
            }
        }
    }
}

module rail() {
    difference() {
        translate([0,0,b]) blank(w,strap,z-b);
        translate([-opening/2,-strap,0]) cube([opening,2*strap,b+gap]);
        for (i=[-x,x]) translate([i,0,0]) {
            cylinder(h=z,r=bore);
            translate([0,0,bolt]) cylinder(h=z-bolt,r=head);
            translate([0,0,bolt]) mirror([0,0,1]) bridge();
        }
    }
}

module print_rail() {
    translate([0,0,z]) rotate([180,0,0]) rail();
}
"""


def bed_y(d,index):
    return (0,-1,1)[index-1] * ((15*d["height"]-1+d["strap_width"])/2+10)


def source(d,mode):
    header = parameters(d)+MODULES
    if mode == "layout":
        lines = ["base();"]
        for index in (2,3):
            lines.append(f"translate([0,{bed_y(d,index):g},0]) print_rail();")
        return header+"\n".join(lines)+"\n"
    calls = {"base":"base();","front":"print_rail();","rear":"print_rail();",
             "assembly":"base();\nfor (y=rail_y) translate([0,y,0]) rail();"}
    return header+calls[mode]+"\n"


def publish(folder,code,count):
    folder.mkdir(exist_ok=True,parents=True)
    mesh = compile_mesh(code)
    if mesh.body_count != count or any(abs(m.bounds[0,2])>.00001 for m in mesh.split()):
        raise ValueError(folder)
    write_text(folder/"3dpr.scad",code)
    mesh.export(folder/"3dpr.stl")


def main(**kwargs):
    kwargs.setdefault("filter","")
    for folder,p in records(ROOT,kwargs["filter"]):
        d = p["oobb_details"]
        for item in d["printed_pieces"]:
            publish(folder/f"part_{item['index']}",source(d,item["role"]),1)
        publish(folder,source(d,"layout"),3)
        write_text(folder/"assembly.scad",source(d,"assembly"))


if __name__=="__main__":
    main()
