#!/usr/bin/env python3
"""harbour_level.py -- the Boater Town harbour in Arini's map, written from one source.

    python harbour_level.py            write static_meshes_parts/hb_00000.jsonl
    python harbour_level.py demo       self-check

The harbour is level content, not something a plugin spawns at runtime: it has
to be in the persistent level, in the boat bays' cell, or it is not there when a
save loads. So the placement is a line in the map's static-mesh shard, next to
the other things that cell carries.

The positions come from one place -- dc_work/boatertown/delivery_points.json,
which boat_dps.py writes -- so the delivery point classes, the pontoons and the
map all agree. The shard is what the build reads (Arini_P's cell), so that is
what is written here.

A line is one actor in the cell:
    {"asset_path": "/Game/DC/Actors/DeliveryPoint_<KEY>.DeliveryPoint_<KEY>",
     "asset_key": "DeliveryPoint_<KEY>", "actor_label": "DeliveryPoint_<KEY>",
     "X": .., "Y": .., "Z": .., "Pitch": 0.0, "Roll": 0.0, "Yaw": 0.0,
     "ScaleX": 1.0, "ScaleY": 1.0, "ScaleZ": 1.0, "world_coords": true}

The delivery point and the repair station are placeholders under /Game/DC/Actors/
(the build replaces each with the real actor); everything else is a mesh.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MANIFEST = os.path.join(HERE, "dc_work", "boatertown", "delivery_points.json")
SHARD = os.path.join(HERE, "static_meshes_parts", "hb_00000.jsonl")
PLACEHOLDERS = "/Game/DC/Actors"


def line(asset_path, asset_key, x, y, z, yaw=0.0, scale=(1.0, 1.0, 1.0)):
    return {"asset_path": asset_path, "asset_key": asset_key, "actor_label": asset_key,
            "X": x, "Y": y, "Z": z, "Pitch": 0.0, "Roll": 0.0, "Yaw": yaw,
            "ScaleX": scale[0], "ScaleY": scale[1], "ScaleZ": scale[2], "world_coords": True}


def mesh_line(m):
    """A mesh in the cell: the path carries the object name after the dot, the way the build writes it."""
    path = m["mesh"]
    key = m.get("asset_key") or path.rsplit("/", 1)[-1].split(".")[0]
    if "." not in path.rsplit("/", 1)[-1]:
        path = f"{path}.{key}"
    return line(path, key, m["x"], m["y"], m["z"], m.get("yaw", 0.0))


def build(manifest):
    out = []
    for p in manifest["points"]:
        if p.get("on_demand"): continue      # the plugin spawns it where a net is thrown; never level content
        key = p["key"]
        # the delivery point: a placeholder the build turns into the mod's own class
        out.append(line(f"{PLACEHOLDERS}/DeliveryPoint_{key}.DeliveryPoint_{key}",
                        f"DeliveryPoint_{key}", p["x"], p["y"], p["z"], p.get("yaw", 0.0)))
        for m in p.get("props", []):
            out.append(mesh_line(m))
    for g in manifest.get("garages", []):
        # the repair station: a placeholder too, so it is the mod's own garage actor
        out.append(line(f"{PLACEHOLDERS}/Garage.Garage", "Garage", g["x"], g["y"], g["z"], g.get("yaw", 0.0)))
        for m in g.get("props", []):
            out.append(mesh_line(m))
    return out


def editor_owns():
    """17 Nov 2026 (user: "everything within Unreal so I can edit myself"): once the editor export carries the
    Harbour_* actors (dc_work/editor/harbour_place.py, then the level saved and exported), the level is the source
    and this shard must stay empty, or every point, pontoon and garage ships twice."""
    import glob
    for p in glob.glob(os.path.join(HERE, "static_meshes_parts", "sm_*.jsonl")):
        with open(p, encoding="utf-8") as f:
            if '"actor_label": "Harbour_' in f.read():
                return True
    return False


def main():
    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)
    lines = [] if editor_owns() else build(manifest)
    if not lines and editor_owns():
        open(SHARD, "w").close()
        print("the editor level carries the harbour (Harbour_* actors): shard emptied")
        return
    if not lines:
        open(SHARD, "w").close()             # an old harbour in the shard must not come back
        print("the manifest has no level points: shard emptied")
        return
    os.makedirs(os.path.dirname(SHARD), exist_ok=True)
    with open(SHARD, "w", encoding="utf-8", newline="\n") as f:
        for l in lines:
            f.write(json.dumps(l) + "\n")
    print(f"wrote {SHARD}: {len(lines)} actor(s)")
    for l in lines:
        print(f"   {l['asset_key']:42} at {l['X']:.0f} {l['Y']:.0f} {l['Z']:.0f}")


def demo():
    manifest = {"points": [{"key": "K", "x": 1.0, "y": 2.0, "z": 3.0, "props": []}],
                "garages": [{"x": 1.0, "y": 2.0, "z": 3.0, "props": []}]}
    lines = build(manifest)
    assert len(lines) == 2, lines
    assert lines[0]["asset_path"].startswith(PLACEHOLDERS + "/DeliveryPoint_K"), lines[0]
    assert lines[0]["world_coords"] is True
    assert lines[1]["asset_key"] == "Garage"
    assert not build({"points": [{"key": "K", "x": 1.0, "y": 2.0, "z": 3.0, "on_demand": True}]})
    print("demo ok")


if __name__ == "__main__":
    if sys.argv[1:2] == ["demo"]:
        demo()
    else:
        main()
