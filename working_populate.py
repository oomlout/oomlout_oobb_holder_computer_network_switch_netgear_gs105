"""Load an editable switch holder and its indexed parts."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent
URL = "https://github.com/oomlout/oomlout_oobb_holder_computer_network_switch_netgear_gs105"


def identity(d):
    return "_".join(d["taxonomy"])


def title(d):
    return d["title"]


def definitions(**kwargs):
    kwargs.setdefault("root", ROOT)
    kwargs.setdefault("filter", "")
    parts = []
    for file in sorted((Path(kwargs["root"])/"config/part_details").glob("*/working.yaml")):
        if kwargs["filter"] not in file.parent.name:
            continue
        d = yaml.safe_load(file.read_bytes())
        if identity(d) != file.parent.name:
            raise ValueError(file)
        if d["device_mm"][0] > d["clear_width"] or d["device_mm"][2] > d["clear_height"]:
            raise ValueError("Case exceeds the strap opening")
        if not d["legacy"]:
            if not d["device_mm"][1] < d["stop_gap"] <= 15*d["height"]-1-2*d["stop_depth"]:
                raise ValueError("End stops must clear case and stay on base")
            if d["stop_height"] <= d["clear_height"] - d["device_mm"][2]:
                raise ValueError("Insufficient overlap at the stops")
        if d["depth"]-d["base_depth"]-d["clear_height"] < (2.75 if d["legacy"] else 3):
            raise ValueError("Insufficient strap thickness")
        if d["join_x"] - d["head_radius"] <= d["clear_width"]/2:
            raise ValueError("Head recess opens into the case")
        for i,(role,piece) in enumerate(zip(("base","front","rear"), d["printed_pieces"], strict=True),1):
            if (piece["role"],piece["index"],piece["quantity"],piece["source"]) != (role,i,1,f"part_{i}/3dpr"):
                raise ValueError(piece)
            if role not in d["steps"][piece["step"]-1]["add"]:
                raise ValueError("Piece introduced in wrong step")
        d.update(oobb_type="switch_holder",run_scad=True,run_solidcraft=False)
        part = dict(name="switch_holder",oobb_details=d)
        for i,token in enumerate(d["taxonomy"],1):
            part[f"taxonomy_{i}"] = token
        parts.append(part)
    if not parts:
        raise ValueError("No matching holder")
    return parts


def main(**kwargs):
    return definitions(**kwargs)
