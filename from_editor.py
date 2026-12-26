#!/usr/bin/env python3
"""from_editor.py -- everything the build needs out of the editor level, in one go (18 Nov 2026).

    python from_editor.py            export + world map + cook, then run build.bat yourself
    build.bat --from-editor ...      the same, as the first step of a build

1. ue.py   on the SAVED level, in its own off-screen editor (dc_work/editor/ue_level_worker.py): shards, fog, roads, tiles
2. map.py  in that same process: map.png + map_bounds.json, the level from above
3. worldmap.py build --water: island cut out and composited -> T_WorldMap_Jeju.png + worldmap_bounds.json
4. re-import that PNG (in the headless worker, dc_work/editor/ue_worker.py) over /Game/UI/InGame/Map/WorldMap/T_WorldMap_Jeju (existing settings kept, Clamp + linear
   enforced), save THAT asset only -- never the level
5. cook just that texture to a scratch dir and copy it into the editor's cooked output, where sync_cooked [5e0]
   picks it up; worldmap_align [5e1] cuts the same PNG into the 0.7.20 tiles and moves the bounds.

The user's editor is never made to work (22 Nov 2026: these steps froze it for over a minute per build). It may be open
or closed. If it is open with UNSAVED level edits the build stops and asks for Ctrl+S: they would silently not ship.
The level is never saved.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXEC = os.path.join(HERE, "dc_work", "editor", "ue_exec.py")
LEVEL_WORKER = os.path.join(HERE, "dc_work", "editor", "ue_level_worker.py")   # level-reading steps: the saved level
WORKER = os.path.join(HERE, "dc_work", "editor", "ue_worker.py")   # asset work: headless, never the open editor
UE = r"D:\Program Files\Epic Games\UE_5.5\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
PROJ = r"C:\Users\Milea\Documents\Unreal Projects\MTMapAddon\MTMapAddon.uproject"
ASSET = "/Game/UI/InGame/Map/WorldMap/T_WorldMap_Jeju"
SCRATCH = os.path.join(HERE, "dc_work", "cook_worldmap")
# Mangalia's hand-edited level (dc_work/metropolis/EDITING_MANGALIA.md)
MANGALIA_DIR = os.path.join(os.path.dirname(PROJ), "Content", "Mangalia")      # Mangalia_<district>.umap


def editor(script_or_code, runner):
    """Run code in the asset worker; abort the build on failure."""
    r = subprocess.run([sys.executable, runner, script_or_code], cwd=HERE)
    if r.returncode:
        sys.exit(f"from_editor: editor step failed ({script_or_code[:80]})")


def saved_level():
    """Abort if the open editor holds unsaved level edits (the export reads the file on disk)."""
    q = ("import unreal\n"
         "print('LEVEL_DIRTY', any(n == '/Game/testeziarna' or n.startswith('/Game/Mangalia/') for n in "
         "[p.get_name() for p in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()]))")
    try:
        r = subprocess.run([sys.executable, EXEC, q], cwd=HERE, capture_output=True, text=True, timeout=60)
    except subprocess.TimeoutExpired:
        sys.exit("from_editor: the open editor does not answer, so unsaved level edits cannot be ruled out")
    out = r.stdout + r.stderr
    if "LEVEL_DIRTY True" in out:
        sys.exit("from_editor: the open editor has unsaved level edits. Save the level (Ctrl+S), then build again.")
    if "LEVEL_DIRTY False" not in out and "no editor found" not in out:
        sys.exit(f"from_editor: could not ask the open editor about unsaved edits: {out[-300:]}")


def check_map_png():
    """Refuse a 0-byte, unreadable or wrong-size map.png (map_stitch only renames a verified file, this catches the rest)."""
    from PIL import Image
    parts = os.path.join(HERE, "static_meshes_parts")
    with open(os.path.join(parts, "map_bounds.json"), encoding="utf-8") as fh:
        n = json.load(fh)["size_px"]
    try:
        with Image.open(os.path.join(parts, "map.png")) as im:
            im.load()
            ok = im.size == (n, n)
    except Exception as e:
        sys.exit(f"from_editor: static_meshes_parts/map.png is unreadable ({e})")
    if not ok:
        sys.exit(f"from_editor: map.png is {im.size}, map_bounds.json says {n} px")


def export_level():
    # map.py once: it warms up itself (24 Dec 2026, tiled capture: a whole-frame shot, then frames, then the tiles)
    s = [os.path.join(HERE, n) for n in ("ue.py", "map.py")]
    if os.environ.get("MTMI_FROM_EDITOR_NO_MAP") == "1":     # keep the last map.png: the capture needs ~20-40 GB of commit
        s = s[:1]
    if subprocess.run([sys.executable, "-u", LEVEL_WORKER, *s], cwd=HERE).returncode:
        sys.exit("from_editor: the off-screen level export failed")
    if len(s) > 1:
        check_map_png()
    # hand-edited Mangalia (16 Dec 2026): each district level is exported in its OWN off-screen editor to
    # static_meshes_parts/smmang_<District>_*.jsonl (ue.py MTMI_UE_SHARD). All 7 streamed into one editor ran it out of
    # commit. Stale smmang_* go first: import_meshes skips mp_Mangalia_* as soon as any of them carries Mangalia_ labels,
    # so a partial set must never survive a failed run. MTMI_FROM_EDITOR_NO_MANGALIA=1: keep shipping the shard.
    parts = os.path.join(HERE, "static_meshes_parts")
    for p in glob.glob(os.path.join(parts, "smmang_*.jsonl")):
        os.remove(p)
    if os.environ.get("MTMI_FROM_EDITOR_NO_MANGALIA") == "1":
        return
    for umap in sorted(glob.glob(os.path.join(MANGALIA_DIR, "Mangalia_*.umap"))):
        name = os.path.splitext(os.path.basename(umap))[0]
        env = {**os.environ, "UE_LEVEL_WORKER_LEVEL": "/Game/Mangalia/" + name,
               "MTMI_UE_SHARD": "smmang_" + name[len("Mangalia_"):]}
        print(f"[from_editor] {name}: export", flush=True)
        if subprocess.run([sys.executable, "-u", LEVEL_WORKER, s[0]], cwd=HERE, env=env).returncode:
            for p in glob.glob(os.path.join(parts, "smmang_*.jsonl")):
                os.remove(p)
            sys.exit(f"from_editor: the export of {name} failed (all smmang_* removed: the build would mix level and shard)")


REIMPORT = f'''
import unreal
t = unreal.AssetImportTask()
t.filename = r"{os.path.join(HERE, 'T_WorldMap_Jeju.png')}"
t.destination_path = "{os.path.dirname(ASSET)}"
t.destination_name = "T_WorldMap_Jeju"
t.replace_existing = True
t.replace_existing_settings = False
t.automated = True
t.save = False
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t])
tex = unreal.load_asset("{ASSET}")
tex.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
tex.set_editor_property("srgb", False)
assert unreal.EditorAssetLibrary.save_asset("{ASSET}", only_if_is_dirty=False), "save failed"
print("reimported", tex.blueprint_get_size_x(), "x", tex.blueprint_get_size_y())
'''


def cook():
    shutil.rmtree(SCRATCH, ignore_errors=True)
    log = SCRATCH + ".log"
    with open(log, "w", encoding="utf-8") as f:
        subprocess.run([UE, PROJ, "-run=cook", "-targetplatform=Windows", "-unversioned", f"-OutputDir={SCRATCH}",
                        "-cooksinglepackagenorefs", f"-MAP={ASSET}", "-unattended"], stdout=f, stderr=subprocess.STDOUT)
    import mt_paths
    rel = ASSET[len("/Game/"):]
    src = os.path.join(SCRATCH, "MTMapAddon", "Content", os.path.dirname(rel))
    files = [n for n in os.listdir(src) if n.startswith("T_WorldMap_Jeju.")] if os.path.isdir(src) else []
    if not any(n.endswith(".uasset") for n in files):
        sys.exit(f"from_editor: the cook produced no T_WorldMap_Jeju, see {log}")
    dst = os.path.join(str(mt_paths.COOKED_CONTENT), os.path.dirname(rel))
    os.makedirs(dst, exist_ok=True)
    for n in os.listdir(dst):                    # a stale .uptnl/.ubulk from an older cook layout must not survive
        if n.startswith("T_WorldMap_Jeju."):
            os.remove(os.path.join(dst, n))
    for n in files:
        shutil.copy2(os.path.join(src, n), dst)
    print(f"  cooked {', '.join(sorted(files))} -> {dst}")


def main():
    saved_level()
    print("[from_editor 1-2/5] ue.py export + map.py capture (off-screen editor, saved level)", flush=True); export_level()
    # the harbour shard is written by build_boats; once the level owns the harbour it must be empty or every point ships
    # twice (18 Nov: a 17 Nov shard doubled Seoguipo_Dock, the depot and the garage)
    if subprocess.run([sys.executable, "harbour_level.py"], cwd=HERE).returncode:
        sys.exit("from_editor: harbour_level.py failed")
    print("[from_editor 3/5] worldmap.py build --water", flush=True)
    wm = [sys.executable, "-u", "worldmap.py", "build", "--water"]
    if subprocess.run(wm, cwd=HERE).returncode:
        sys.exit("from_editor: worldmap.py build failed")
    print("[from_editor 4/5] re-import the world map texture (headless worker)")
    editor(REIMPORT, WORKER)
    print("[from_editor 5/5] cook the world map texture"); cook()


if __name__ == "__main__":
    main()
