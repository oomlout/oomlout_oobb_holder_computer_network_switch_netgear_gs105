"""Render only changed assembly views in the shared OOBB Blender studio."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import copy
import hashlib
import json
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory
from PIL import Image

from catalogue import ROOT,records
from working_fit import fitted

TOOLS = ROOT/"components/instructions"
CACHE = ROOT/"build/studio"


def stage_for(folder):
    return CACHE/hashlib.sha256(folder.name.encode()).hexdigest()[:16]


def scene(folder,d):
    raw = stage_for(folder)/"raw"
    raw.mkdir(parents=True,exist_ok=True)
    jobs = []
    eye = (1.15,-1.55,1.45)
    below = (1.15,-1.55,-1.4)

    def job(name,objects,direction=eye,size=740):
        jobs.append(dict(target=str(raw/(name+".png")),objects=objects,eye=list(direction),size=size))

    file = str(folder/"3dpr.stl")
    job("bed",[[file,"teal",[0,0,0],[0,0,0]]])
    objects = fitted(folder,d)

    def arrange(keys, moves):
        result = []
        for key in keys:
            item = copy.deepcopy(objects[key])
            item[2][2] += moves.get(key.split("_")[0],0)
            result.append(item)
        return result

    for key in ("base","front","rear","screw","nut","switch"):
        single=copy.deepcopy(objects[key+"_1" if key in ("screw","nut") else key])
        if key=="screw":
            single[3][0]=65
        job("part_"+key,[single],below if key=="base" else (.65,-1.6,1.1),560)
    present = []
    for i, step in enumerate(d["steps"],1):
        for group in step["add"]:
            present.extend(key for key in objects if key.split("_")[0]==group)
        moves=({"nut":-23},{"switch":28},{"front":23,"rear":23},{"screw":33})[i-1]
        direction = (.65,-1.5,-1.55) if i==1 else (.82,-1.65,.95)
        job(f"step_{i:02d}",arrange(present,moves),direction,1080)
    job("book_cover",arrange(present,{}),(.82,-1.7,1.05),1200)
    job("underside",arrange(present,{}),below)
    job("exploded",arrange(present,dict(front=32,rear=32,switch=14,nut=-10,screw=65)),(.6,-1.7,.93))
    return jobs


def main(**kwargs):
    jobs = []
    for folder,p in records(ROOT,kwargs.get("filter","")):
        jobs.extend(scene(folder,p["oobb_details"]))
    exe = os.getenv("BLENDER_EXE") or shutil.which("blender")
    if not exe:
        raise FileNotFoundError("Set BLENDER_EXE or add Blender to PATH")
    cachefile = CACHE / "render_hashes.json"
    previous = json.loads(cachefile.read_bytes()) if cachefile.exists() else {}
    worker = hashlib.sha256((TOOLS / "render.py").read_bytes()).hexdigest()

    def sig(job):
        return hashlib.sha256(
            (
                worker
                + json.dumps(job, sort_keys=True)
                + "".join(
                    hashlib.sha256(Path(i[0]).read_bytes()).hexdigest()
                    for i in job["objects"]
                )
            ).encode()
        ).hexdigest()

    hashes = {job["target"]: sig(job) for job in jobs}

    def current(target):
        return dict(
            source=hashes[target],
            image=hashlib.sha256(Path(target).read_bytes()).hexdigest(),
        )

    pending = [
        job
        for job in jobs
        if not Path(job["target"]).is_file()
        or previous.get(job["target"]) != current(job["target"])
    ]
    print(f"Rendering {len(pending)} of {len(jobs)} views", flush=True)

    def run(batch):
        selected = pending[batch::2]
        if not selected:
            return
        # Blender and its STL importer have narrower path limits than Python.
        # Render a short, self-contained batch and publish only complete files.
        with TemporaryDirectory(prefix="switch-") as temp:
            scratch = Path(temp)
            staged = copy.deepcopy(selected)
            inputs = {}
            for i, job in enumerate(staged):
                job["target"] = str(scratch / f"view_{i}.png")
                for item in job["objects"]:
                    name = item[0]
                    if name not in inputs:
                        source = scratch / f"mesh_{len(inputs)}.stl"
                        shutil.copyfile(name, source)
                        inputs[name] = str(source)
                    item[0] = inputs[name]
            file = scratch / "jobs.json"
            file.write_text(json.dumps(staged), encoding="utf-8")
            with (CACHE / f"blender_{batch}.log").open("w") as log:
                subprocess.run(
                    [exe, "--background", "--factory-startup", "--python-exit-code", "1",
                     "--python", str(TOOLS / "render.py"), "--", str(file)],
                    stdout=log, stderr=subprocess.STDOUT, check=True,
                )
            for job, destination in zip(staged, selected, strict=True):
                with Image.open(job["target"]) as rendered:
                    if not rendered.getchannel("A").getbbox():
                        raise ValueError(f"Blank assembly view {destination['target']}")
                shutil.copyfile(job["target"], destination["target"])

    with ThreadPoolExecutor(max_workers=min(2,kwargs.get("workers",2))) as pool:
        list(pool.map(run, range(2)))
    previous.update({p: current(p) for p in hashes})
    cachefile.write_text(json.dumps(previous, indent=2), encoding="utf-8")

if __name__=="__main__":
    main()
