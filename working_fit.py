"""Check the assembly in millimetres, including the unrounded case envelope."""
from itertools import combinations
from math import radians
import numpy as np
import trimesh

from catalogue import ROOT
from working_scad import digest,compile_mesh

CACHE = ROOT/"build/studio"


def device(d):
    # Visual aid only. Test fit against a full cuboid, including its corners.
    w,h,z = d["device_mm"]
    ports = d["port_count"]
    return f"""$fn=32;
w={w}; h={h}; z={z};
difference() {{
    hull() for(x=[-w/2+2,w/2-2],y=[-h/2+2,h/2-2],i=[2,z-2])
        translate([x,y,i]) sphere(r=2);
    for(i=[0:{ports-1}]) translate([(i-{(ports-1)/2})*14.5,-h/2-1,z/2]) {{
        translate([-6.2,0,-4.5]) cube([12.4,12,9]);
        translate([-2,0,-6]) cube([4,12,2]);
        translate([-4.8,0,5.3]) cube([2.6,2,1.3]);
    }}
}}"""


def fitted(folder,d):
    CACHE.mkdir(exist_ok=True,parents=True)
    paths = {p["role"]:folder/(p["source"]+".stl") for p in d["printed_pieces"]}
    for key in ("nut","screw"):
        item=d["hardware"][key]
        file=ROOT/item["file"]
        if digest(file)!=item["sha256"]:
            raise ValueError(file)
        mesh=trimesh.load_mesh(file)
        mesh.apply_scale(1000)
        mesh.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        paths[key]=CACHE/(key+".stl")
        mesh.export(paths[key])
    paths["switch"]=CACHE/(folder.name+".stl")
    compile_mesh(device(d)).export(paths["switch"])
    result={}
    def add(name,key,colour,x,y,z,rx=0):
        result[name]=[str(paths[key]),colour,[x,y,z],[rx,0,0]]
    add("base","base","black",0,0,0)
    add("switch","switch","steel",0,0,d["base_depth"])
    for i,part in enumerate(d["printed_pieces"][1:]):
        role=part["role"]
        y=part["y"]
        add(role,role,"teal",0,y,d["depth"],180)
        for j,x in enumerate((-d["join_x"],d["join_x"])):
            n=i*2+j+1
            add(f"nut_{n}","nut","steel",x,y,d["nut_depth"]-2.4)
            add(f"screw_{n}","screw","fastener",x,y,d["screw_length"]-25)
    return result


def check(folder,d):
    bodies={}
    for key,(file,_,xyz,angles) in fitted(folder,d).items():
        if key=="switch":
            if d["legacy"]:
                mesh=trimesh.creation.box(d["device_mm"])
                mesh.apply_translation([0,0,d["device_mm"][2]/2])
            else:
                ref=ROOT/d["reference_mesh"]
                assert digest(ref)==d["reference_sha256"]
                mesh=trimesh.load_mesh(ref)
                assert np.allclose(mesh.extents,d["device_mm"])
                assert np.allclose(mesh.bounds.mean(axis=0),[0,0,d["device_mm"][2]/2])
                assert np.isclose(mesh.volume,np.prod(d["device_mm"]))
        else:
            mesh=trimesh.load_mesh(file)
        mesh.apply_transform(trimesh.transformations.rotation_matrix(radians(angles[0]),[1,0,0]))
        mesh.apply_translation(xyz)
        if not mesh.is_volume:
            raise ValueError(file)
        bodies[key]=mesh
    report={}
    for a,b in combinations(bodies,2):
        if a.startswith("nut_") and b=="screw_"+a[-1]:
            # Display threads are smooth cylinders. Check nominal overlap separately.
            continue
        with np.errstate(invalid="ignore",divide="ignore"):
            common = abs(float(bodies[a].intersection(bodies[b],engine="manifold").volume))
        if not common < .0001:
            raise ValueError(f"{a} intersects {b} by {common:.6f} mm3")
        report[a+"_"+b]=round(common,6)
    for i in range(1,5):
        nut=bodies[f"nut_{i}"]
        screw=bodies[f"screw_{i}"]
        assert screw.bounds[0,2]>=-.0001 and nut.bounds[0,2]>=-.0001
        assert nut.bounds[1,2]-max(nut.bounds[0,2],screw.bounds[0,2])>2.39
        assert screw.bounds[1,2] < d["depth"]
        assert np.allclose(nut.bounds.mean(axis=0)[:2],screw.bounds.mean(axis=0)[:2])
    for key in ("front","rear"):
        strap=bodies[key]
        x,y,_=strap.bounds.mean(axis=0)
        roof=strap.ray.intersects_location([[x,y,d["base_depth"]]],[[0,0,1]])[0]
        assert np.isclose(roof[:,2].min()-d["base_depth"],d["clear_height"])
        assert np.isclose(strap.bounds[0,2],d["base_depth"])
        for sign in (-1,1):
            sides=strap.ray.intersects_location([[0,y,d["base_depth"]+1]],[[sign,0,0]])[0]
            assert np.isclose(abs(sides[:,0]).min(),d["clear_width"]/2)
    return report


def measurements(folder,d):
    pairs = check(folder,d)
    return dict(case_mm=d["device_mm"],opening_mm=[d["clear_width"],d["clear_height"]],
                width_margin_mm=d["clear_width"]-d["device_mm"][0],
                height_margin_mm=d["clear_height"]-d["device_mm"][2],
                support_pitch_mm=[2*d["join_x"],2*d["mount_y"]],
                strap_rows_mm=[p["y"] for p in d["printed_pieces"][1:]],
                pairs_checked=len(pairs),maximum_collision_mm3=max(pairs.values()),
                excluded="Four mating screw and nut pairs use smooth display meshes.",
                model="Solid rectangular case envelope. Cables and any projecting feet require a physical check.",
                tested_physically=False)
