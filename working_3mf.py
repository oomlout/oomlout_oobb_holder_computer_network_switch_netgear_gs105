"""Publish one editable P1S plate per design, plus the complete collection."""
from concurrent.futures import ThreadPoolExecutor
import sys
import trimesh
from working_scad import bed_y
from catalogue import config, records, ROOT
sys.path.insert(0,str(ROOT/"components/print_profiles"))
from print_projects import publish_print_projects, slice_print_projects
from project_summary import SummaryPlate


def main(**kwargs):
    kwargs.setdefault("filter","")
    kwargs.setdefault("slice_profiles",False)
    kwargs.setdefault("workers",3)
    plates = []
    for folder,p in records(ROOT,kwargs["filter"]):
        d = p["oobb_details"]
        pieces,paths,slots = [],[],[]
        for spec in d["printed_pieces"]:
            file = folder/(spec["source"]+".stl")
            mesh = trimesh.load_mesh(file)
            if not mesh.is_volume or mesh.body_count!=1 or abs(mesh.bounds[0,2])>.0001:
                raise ValueError(file)
            mesh.apply_translation([0,bed_y(d,spec["index"]),0])
            pieces.append((spec["name"],mesh))
            paths.append(file.relative_to(ROOT).as_posix())
            slots.append(spec["slot"])
        note = d["note"]
        plates.append(SummaryPlate(part_id=folder.name,name=p["name_proper"],pieces=pieces,
                                   source_stls=paths,filaments=slots,notes=note,keep_layout=True))
    settings = config()
    indexes = publish_print_projects(plates=plates,template=ROOT/"source_file/print_profiles/default.3mf",
                                     repo_root=ROOT,title=settings["title"],description=settings["summary"],
                                     full_catalogue=not kwargs['filter'])
    if kwargs["slice_profiles"]:
        with ThreadPoolExecutor(max_workers=kwargs["workers"]) as pool:
            list(pool.map(lambda p:slice_print_projects([p]),indexes))


if __name__=="__main__":
    main(slice_profiles="--slice" in sys.argv)
