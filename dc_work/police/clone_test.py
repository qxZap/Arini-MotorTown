"""Clones one (two) of every police seat / door / lamp into a copy of the vanilla persistent level with the registry's own specs, reads it back and checks the clones.
    python dc_work/police/clone_test.py <MTBPInjector.exe> <work dir>"""
import json, os, re, struct, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, R)
from bp_registry import REGISTRY, JEJU_MAIN
import mt_paths as M
EXE, W = sys.argv[1:3]; OUT = os.path.join(W, "ct/MotorTown/Content/Maps/Jeju/Jeju_World.umap")      # beside its Objects, so it reads back typed
MAP = R + "/mappings/MotorTown721.usmap"
KEYS = [k for k in REGISTRY if k.startswith(("PolSeat_", "PolDoor_", "PolLamp"))]; spec = []
for i, k in enumerate(KEYS * 2):
    t = REGISTRY[k]; s = dict(source_umap=str(t["source_umap"]), source_actor=t["source_actor"], x=-2183821.0 + i * 100, y=-1279072.0, z=-21800.0, pitch=0, yaw=30.0, roll=0, main_inject=True, actor_label=f"TEST_{i}_{k}", scale_x=1.1, scale_y=1.0, scale_z=1.2, preload_bp=str(t["preload_bp"]))
    s.update({q: t[q] for q in ("actor_edits", "component_edits", "detach_root") if q in t}); spec.append(s)
json.dump(spec, open(W + "/clone_spec.json", "w"))
r = subprocess.run([EXE, "clone-batch", "--dst-cell", str(JEJU_MAIN), "--output", OUT, "--spec", W + "/clone_spec.json", "--mappings", MAP], capture_output=True, text=True, errors="replace"); assert r.returncode == 0
r = subprocess.run([EXE, "uasset-json", "--to", OUT, "--out", W + "/clone_test.json", "--mappings", MAP], capture_output=True, text=True, errors="replace"); assert r.returncode == 0, r.stderr[-800:]
j = json.load(open(W + "/clone_test.json", encoding="utf8")); E, I = j["Exports"], j["Imports"]; nm = lambda i: E[i - 1]["ObjectName"] if i > 0 else I[-i - 1]["ObjectName"] if i < 0 else None
lv = next(e for e in E if e["ObjectName"] == "PersistentLevel"); assert "LevelExport" in lv["$type"], lv["$type"]
n0 = len(E) - 0; bad = 0; guids = set()
base = len(json.loads("[]")); acts = [i + 1 for i, e in enumerate(E) if nm(e["ClassIndex"]) in {REGISTRY[k]["bp_class"] for k in KEYS} and nm(e["OuterIndex"]) == "PersistentLevel" and "_MOD" in e["ObjectName"]]; print("clones found", len(acts), "of", len(spec)); listed = set(lv["Actors"]) if isinstance(lv["Actors"][0], int) else set()
for a, s, k in zip(acts, spec, KEYS * 2):
    e = E[a - 1]; P = {p["Name"]: p.get("Value") for p in e["Data"]}; kids = [i + 1 for i, q in enumerate(E) if q["OuterIndex"] == a]; root = E[P["RootComponent"] - 1]; rp = {p["Name"]: p.get("Value") for p in root["Data"]}; why = []
    if a not in listed: why.append("not in the level's actor list")
    if "AttachParent" in rp: why.append("root still attached")
    if P["RootComponent"] not in kids: why.append("root is not its own")
    for c in kids:
        for p in E[c - 1]["Data"]:
            if p["Name"] == "AttachParent" and p["Value"] not in kids: why.append(f"{nm(c)} hangs on {nm(p['Value'])}")
        for d in ("SerializationBeforeSerializationDependencies", "CreateBeforeSerializationDependencies", "SerializationBeforeCreateDependencies", "CreateBeforeCreateDependencies"):
            if 0 in E[c - 1][d]: why.append(f"{nm(c)} {d} has an empty entry")
    if e.get("Extras") in (None, ""): why.append("no identity")
    if e["Extras"] in guids: why.append("identity twice")
    guids.add(e["Extras"]); seats = [q for q in kids if nm(E[q - 1]["ClassIndex"]) == "MTSeatComponent"]; mesh = next((nm(p["Value"]) for q in kids for p in E[q - 1]["Data"] if p["Name"] == "StaticMesh"), None)
    if "PolDoor" in k: 
        if nm(P["DoorMesh"]) != mesh or mesh != ("SM_POL_Door_" if k[8:10] in ("01", "02", "03", "06") else "SM_Bld_Door_") + k[8:10] or P.get("bOpenClockwise", True) != k.endswith("_CW"): why.append(f"leaf {nm(P['DoorMesh'])} {mesh} {P.get('bOpenClockwise')}")
    bad += bool(why); print(("BAD " if why else "ok  "), k, [nm(q) for q in kids], "seats", len(seats), mesh or "", {x: (y[0]["Value"] if isinstance(y, list) else y) for x, y in rp.items() if x == "RelativeScale3D"} if a == acts[0] else "", why)
# an import named "X_0" as one whole string is not the game's ("X", 1): it stays empty in game (28 Dec: every door shut, its CurveFloat_0 was null)
def whole(p):
    d = open(p, "rb").read(); i32 = lambda o: struct.unpack_from("<i", d, o)[0]; o = 28 + 20 * i32(24) if i32(4) <= -8 else 24 + 20 * i32(20); o += 4; o += 4 + i32(o) + 4; nc, no, q, names = i32(o), i32(o + 4), i32(o + 4), []
    for _ in range(nc):
        n = i32(q); names.append(d[q + 4:q + 3 + n].decode("latin1") if n >= 0 else d[q + 4:q + 2 - 2 * n].decode("utf-16le")); q += 8 + (n if n >= 0 else -2 * n)
    return [names[i32(q + 32 * k + 20)] for k in range(len(I)) if not i32(q + 32 * k + 24) and re.search(r"_(0|[1-9]\d*)$", names[i32(q + 32 * k + 20)])]
w = whole(OUT); print("imports the game cannot find:", w); bad += len(w)
print("BAD", bad); sys.exit(bool(bad or len(acts) != len(spec)))
