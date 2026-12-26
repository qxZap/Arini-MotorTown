"""The workbench's override layer for Boater Town boats (23 Nov 2026).

    python -X utf8 workbench/apply_boats.py [--config vehicles_boats.json] [--dry-run]

For every workbench/vehicles/<boat>.json, writes the positions the user moved (the file's "overrides", recorded by
serve.py on Save) into that boat's injector ops in vehicles_boats.json, plus the seats / cargo boxes added in the workbench.
Each op goes right after the LAST op that names its component, so it wins over every generator op (entry scripts, radar,
details) and stays on the same side of a ship's shift-root-children as the values it replaces. The ops it wrote are listed
in the entry's "_workbench" key and stripped first, so it is idempotent and the workbench's seed never sees them.
build_boats.sh runs it last, after every entry script, right before build_vehicles.py.
"""
import argparse, glob, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import serve  # noqa: E402  (seed / replay logic lives there, one copy)

v3c = lambda p: ":".join(f"{x:g}" for x in p)
v3k = lambda p: ",".join(f"{x:g}" for x in p)


def mentions(op, comp):
    names = {comp, comp.removesuffix("_GEN_VARIABLE")}
    return any(t in names for t in op[1:])


def settings(v, role):
    """--float list for the lamp settings in v (range, cones, intensity); cones only on SpotLight roles"""
    out = [f"{p}={v[k] * f:g}" for k, (p, f) in serve.LIGHT_SETTINGS.items()
           if v.get(k) is not None and (k not in ("angle_deg", "inner_deg") or role in serve.SPOT_ROLES)]
    return ",".join(out)


def dash_ops(doc, seed, dv, cv, warn):
    """The dash as the user placed it, written as the boat's final Dashboard ops: attach socket, DashboardMeshLocation /
    Rotation (rotation pitch = -tilt), and from its car_dash content the parts that are component settings (gauge ranges,
    needle scales, the map screen's widget / size). What is IN the dash mesh (panel, pods, dials, screens, tablet, their tilts)
    is rebuilt by `apply_boats.py --dash` (build_boats.sh runs it before the cook)."""
    out = []
    if dv:
        op = ["set-component-props", "--export", "Dashboard", "--vec", f"DashboardMeshLocation={v3c(dv['loc'])}"]
        if "tilt" in dv: op += ["--rotator", f"DashboardMeshRotation={-dv['tilt']:g}:0:0"]
        if "socket" in dv: op += ["--fname", f"DashboardAttachSocketName={dv['socket']}"]
        out.append(("Dashboard", op))
    if cv:
        new, old = cv["car_dash"], serve.dash_content(seed["dashboard"].get("car_dash"))
        kinds = ",".join(sorted(k for k in (new.get("gauges") or {})))
        if kinds and (new.get("cfg") != old.get("cfg") or new.get("needle_scale") != old.get("needle_scale")):
            g = ["vehicle-gauges", "--export", "Dashboard", "--keep", kinds]
            if new.get("needle_scale"): g += ["--needle-scale", ",".join(f"{k}={x:g}" for k, x in new["needle_scale"].items())]
            if new.get("cfg"): g += ["--float", ",".join(f"{k}={x:g}" for k, x in new["cfg"].items())]
            out.append(("Dashboard", g))
        t, t0 = new.get("tablet") or {}, old.get("tablet") or {}
        if t and (t.get("widget"), t.get("size")) != (t0.get("widget"), t0.get("size")):
            out.append(("Dashboard", ["set-component-props", "--export", "Dashboard", "--object", f"UpperMFDWidgetClass={t['widget']}@UMG.WidgetBlueprintGeneratedClass",
                                      "--vec2", f"UpperMFDSize={t['size'][0]:g}:{t['size'][1]:g}"]))
        owner = serve.dash_owner(doc["vehicle"], seed["dashboard"].get("mesh"))
        if not owner: warn.append(f"dash content changed, but this boat's dash mesh {seed['dashboard'].get('mesh')} is shared: the mesh is not rebuilt")
    return out


def dash_rebuild(docs, dry):
    """--dash: write each boat's changed dash content into dc_work/car_dash.json and rebuild ITS dash mesh (car_dash.py in
    Blender -> dc_work/factory/car_dash/SM_<key>_Dash.fbx -> import_car_dash.py in the headless UE worker); the cook then ships it.
    Only boats that own their dash mesh; only when the content differs from car_dash.json. Returns the rebuilt keys."""
    import shutil, subprocess
    cdp = os.path.join(serve.DC, "car_dash.json")
    cd = json.load(open(cdp, encoding="utf-8")); keys = []
    for f, d in docs.values():
        cv = (d.get("overrides") or {}).get("DashboardContent"); k = d["vehicle"]
        own = serve.dash_owner(k, (d.get("dashboard") or {}).get("mesh"))
        if not cv:          # nothing changed by hand, but car_dash.py is newer than the boat's dash mesh: rebuild it as it is
            fbx = os.path.join(serve.DC, "factory", "car_dash", f"SM_{k}_Dash.fbx")
            if own and k in cd and os.path.exists(fbx) and os.path.getmtime(fbx) < os.path.getmtime(os.path.join(serve.DC, "factory", "car_dash.py")): keys.append(k)
            continue
        if not own:
            print(f"  WARN {k}: dash mesh {(d.get('dashboard') or {}).get('mesh')} is shared with other boats, content edits not built"); continue
        old = cd.get(k) or {}
        new = {**{x: y for x, y in old.items() if x.startswith("_") or x in serve.DASH_DESIGNER_ONLY}, **cv["car_dash"]}
        fbx = os.path.join(serve.DC, "factory", "car_dash", f"SM_{k}_Dash.fbx")
        stale = not os.path.exists(fbx) or os.path.getmtime(fbx) < os.path.getmtime(os.path.join(serve.DC, "factory", "car_dash.py"))
        if serve.dash_content(old) == serve.dash_content(new) and not stale: continue      # same content, mesh built by the current car_dash.py
        keys.append(k); cd[k] = new
    if not keys or dry: print("dash meshes to rebuild:", keys or "none", "(dry run)" if dry and keys else ""); return keys
    shutil.copyfile(cdp, cdp + ".bak_workbench"); tmp = cdp + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh: json.dump(cd, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, cdp)
    blender = r"C:/Program Files/Blender Foundation/Blender 4.5/blender.exe"
    for k in keys:
        fbx = os.path.join(serve.DC, "factory", "car_dash", f"SM_{k}_Dash.fbx")
        r = subprocess.run([blender, "-b", "-P", os.path.join(serve.DC, "factory", "car_dash.py"), "--", cdp, k, fbx], capture_output=True, text=True)
        if r.returncode or not os.path.exists(fbx): sys.exit(f"STOP: car_dash.py failed for {k}: {r.stdout[-1500:]}{r.stderr[-1500:]}")
    code = "import os; os.environ['DC_DASH_ONLY']=%r; exec(open(r'%s', encoding='utf-8').read())" % (",".join(keys), os.path.join(serve.DC, "editor", "import_car_dash.py").replace("\\", "/"))
    r = subprocess.run([sys.executable, os.path.join(serve.DC, "editor", "ue_worker.py"), code], capture_output=True, text=True)
    if r.returncode: sys.exit(f"STOP: import_car_dash.py failed: {r.stdout[-2000:]}{r.stderr[-1500:]}")
    print("dash meshes rebuilt:", keys); return keys


def plan(doc, e):
    """[(anchor component, op)] for one boat doc against its entry (workbench ops already stripped)."""
    comps, _ = serve.boat_components(e)
    seed = serve.seed_boat(doc["vehicle"], {"boat": e, "kit": "", "display": doc.get("display", "")})
    base = serve.boat_items(seed)
    # a control panel's stand (the operator's seat it hangs off); the panel's op is an offset from it
    stands = {x["component"]: x.get("stand") for x in (seed.get("components") or []) if x.get("stand")}
    # a lamp's fixture mesh stands where its light is: the move writes BOTH, so the barrel and the beam cannot drift apart
    lamp_mesh = {x.get("component"): x.get("mesh_component") for x in (seed.get("spotlights") or []) if x.get("mesh_component")}
    lamp_stand_in = {x.get("component"): bool(x.get("stand_in")) for x in (seed.get("spotlights") or [])}
    # a lamp FOLDER (17 Dec): every fixture mesh of the lamp; a doc saved with `members` writes each member's own override
    lamp_members = {x.get("component"): [m["component"] for m in x.get("members") or []] for x in (seed.get("spotlights") or [])}
    aware = serve.folder_lamps(doc)
    stand_of = lambda c: stands.get(c)
    out, warn = [], []
    used = set(comps)

    def fresh(n, alt):
        """n, else alt, else alt2, alt3...: never the name of a component the entry or this plan already has"""
        m = next(m for m in (n, alt, *(f"{alt}{i}" for i in range(2, 10000))) if m + "_GEN_VARIABLE" not in used)
        used.add(m + "_GEN_VARIABLE"); return m
    ov = doc.get("overrides")
    if ov is None:                   # saved by a server from before the override layer: its edits = what differs from now
        ov = serve.boat_overrides(serve.legacy_fix(doc, seed), seed); warn.append(f"file has no 'overrides' (old server): using what differs from the pipeline now: {sorted(ov)}")
    reroled = {x.get("was") for x in doc.get("spotlights") or [] if x.get("was")}     # a re-roled lamp keeps its fixture
    ov, _ = serve.lamp_overrides(ov, seed, aware)      # an old file's move of a lamp's fixture moves the lamp (barrel + beam)
    out += dash_ops(doc, seed, ov.pop("Dashboard", None), ov.pop("DashboardContent", None), warn)
    for c, v in ov.items():
        if c != "CockpitCamera" and c not in comps:
            warn.append(f"{c}: no longer in the entry, skipped"); continue
        if v.get("removed"):
            out.append((c, ["remove-scs-node", "--name", c.removesuffix("_GEN_VARIABLE")]))
            if c not in reroled:       # one lamp: its fixtures go too
                for m in dict.fromkeys(([lamp_mesh[c]] if lamp_mesh.get(c) else []) + lamp_members.get(c, [])):
                    if m.endswith("_GEN_VARIABLE"): out.append((c, ["remove-scs-node", "--name", m.removesuffix("_GEN_VARIABLE")]))
            continue
        if "size_m" in v:            # cargo box
            op = ["set-component-props", "--export", c, "--vec", f"RelativeLocation={v3c(v['loc'])},RelativeScale3D={v3c(v['size_m'])}"]
            if v.get("type") and v["type"] != "Default": op += ["--enum", f"CargoSpaceType=EMTCargoSpaceType::{v['type']}"]
        elif stand_of(c) in comps:
            # a control panel is a CHILD of its operator's stand: the build writes its offset from the stand, not its
            # world place (the stand is the pipeline's; the panel is what the user moved)
            sc = comps[stand_of(c)]
            srot, sloc = serve.rot_of(stand_of(c), sc), sc["RelativeLocation"]
            rel = serve.rot_apply([-a for a in srot], [a - b for a, b in zip(v["loc"], sloc)])
            op = ["set-component-props", "--export", c, "--vec", f"RelativeLocation={v3c([round(x, 4) for x in rel])}"]
            if "rot" in v: op += ["--rotator", f"RelativeRotation={v3c([round(a - b, 4) for a, b in zip(v['rot'], srot)])}"]
            if v.get("enabled") is False: op += ["--bool", "bVisible=0,bHiddenInGame=1"]
        else:
            op = ["set-component-props", "--export", c, "--vec", f"RelativeLocation={v3c(v['loc'])}"]
            if "rot" in v: op += ["--rotator", f"RelativeRotation={v3c(v['rot'])}"]
            if "high_only" in v: op += ["--bool", f"bHighBeamOnly={int(v['high_only'])}"]   # boats.cpp beams(): 1 = High only
            fl = settings(v, serve.light_role(c))
            if v.get("enabled") is False:      # the workbench's off switch: the component is hidden and the light out
                op += ["--bool", "bVisible=0,bHiddenInGame=1"]
                if serve.light_role(c): fl = (fl + ",Intensity=0") if fl else "Intensity=0"
            if fl: op += ["--float", fl]
            mc = lamp_mesh.get(c)
            if mc and v.get("mesh"):          # the fixture the pipeline placed: give the lamp the body the user picked
                out.append((mc, ["set-component-props", "--export", mc, "--object", f"StaticMesh={v['mesh']}"]))
            elif v.get("mesh") and lamp_stand_in.get(c):   # a bare lamp: the body the user chose is built
                bn = (c.removesuffix("_GEN_VARIABLE") or "Lamp") + "Body"
                out.append((c, ["vehicle-mesh-component", "--name", bn, "--mesh", v["mesh"], "--parent", "Mesh",
                                "--loc", v3k(v["loc"]), "--rot", v3k(v.get("rot") or [0, 0, 0])]))
                out.append((c, ["set-component-props", "--export", bn + "_GEN_VARIABLE", "--bool",
                                "bVisible=0,bHiddenInGame=1" if v.get("enabled") is False else "bVisible=1,bHiddenInGame=0,CastShadow=0",
                                "--fname", "BodyInstance.CollisionProfileName=NoCollision"]))
            if c in aware:                     # a lamp folder: each member writes its own override; off = all hidden
                if v.get("enabled") is False:
                    for m in lamp_members.get(c, []): out.append((m, ["set-component-props", "--export", m, "--bool", "bVisible=0,bHiddenInGame=1"]))
            elif mc:                           # an older file: the fixture mesh at the same place, the same turn
                # the light's turn: an unchanged rot is not in the override, so fall back to the pipeline's (17 Dec: a
                # 0,0,0 here turned the yacht's YachtProjector4 away from its beam QX_DeckLight12)
                mop = ["set-component-props", "--export", mc, "--vec", f"RelativeLocation={v3c(v['loc'])}",
                       "--rotator", f"RelativeRotation={v3c(v.get('rot') or base.get(c, {}).get('rot') or [0, 0, 0])}"]
                if v.get("enabled") is False: mop += ["--bool", "bVisible=0,bHiddenInGame=1"]
                out.append((mc, mop))     # anchored on the MESH: a generator may create it after the light (the yacht's barrels)
            if v.get("high_beam"):          # "Use for high beam as well": a separate lamp at this headlight, shown on High only
                hb = v["high_beam"]; n = c.removesuffix("_GEN_VARIABLE") + "_HB"
                loc, rot = v.get("loc") or base[c]["loc"], v.get("rot") or base[c].get("rot") or [0, 0, 0]
                hop = ["set-component-props", "--export", n + "_GEN_VARIABLE", "--vec", f"RelativeLocation={v3c(loc)}", "--rotator", f"RelativeRotation={v3c(rot)}",
                       "--bool", "bHighBeamOnly=1"]
                fl = settings(hb, "highbeam")
                out.append((c, op)); out.append((c, ["vehicle-clone-component", "--from", c, "--name", n, "--loc", v3k(loc)]))
                out.append((c, hop + (["--float", fl] if fl else []))); continue
        out.append((c, op))
    # the driver's interaction sphere rides with the driver seat unless the user placed it too
    d, sp = "DriverSeat_GEN_VARIABLE", "DriverSeatInteractionSphere"
    if d in ov and "loc" in ov[d] and sp not in ov and sp in base and d in base:
        delta = [a - b for a, b in zip(ov[d]["loc"], base[d]["loc"])]
        out.append((sp, ["set-component-props", "--export", sp, "--vec",
                         f"RelativeLocation={v3c([round(a + b, 2) for a, b in zip(base[sp]['loc'], delta)])}"]))
    # seats added in the workbench: clones of a passenger seat with the next free SeatIndex (panel seats use 30+)
    src = next((s["socket"] for s in seed["seats"][1:] if s["socket"] in comps), None)
    # every SeatIndex the entry uses: the yacht's own passenger seats run to 49, so new seats counted from 30 doubled them
    idx = [c.get("SeatIndex") for n, c in comps.items() if isinstance(c.get("SeatIndex"), (int, float))]
    idx += [int(m.group(1)) for n in comps for m in [re.match(r"PassengerSeat(\d)_GEN_VARIABLE$", n)] if m]
    k = int(max(idx + [0]))
    for s in doc.get("seats") or []:
        if s.get("socket") in comps or s.get("socket") == d: continue
        if not src: warn.append(f"seat {s.get('name')}: no passenger seat to clone"); continue
        n = re.sub(r"\W", "", s.get("name") or "") or f"WBSeat{k + 1}"
        n = fresh(n, f"WB{n}")
        k += 1
        loc = [round(s["bum"][0] + serve.SEAT_FROM_CUSHION[0], 2), s["bum"][1], round(s["bum"][2] + serve.SEAT_FROM_CUSHION[1], 2)]
        out.append((src, ["vehicle-clone-component", "--from", src, "--name", n, "--loc", v3k(loc)]))
        out.append((src, ["set-component-props", "--export", n + "_GEN_VARIABLE", "--int", f"SeatIndex={k}",
                          "--rotator", f"RelativeRotation={v3c(s.get('rot') or [0, 0, 0])}", "--enum", "SeatExitType=EMTSeatExitType::StandUp"]))
    # lights added in the workbench: a clone of a light of the same role on this boat, else the role's donor light; named by
    # the role's prefix, which is what the boats plugin switches them by (serve.LIGHT_ROLES)
    keep = set()
    for x in doc.get("spotlights") or []:
        if x.get("component") or (x.get("kind") == "lamp" and not x.get("was")): continue
        if x.get("was"): keep.add(x["was"])          # re-roled: its old component goes only once the new light can be built
        role = x.get("role") or "deck_flood"
        if role not in serve.LIGHT_ROLES: warn.append(f"light {x.get('name')}: unknown role {role}"); continue
        _, prefix, pats, donor, _ = serve.LIGHT_ROLES[role]
        src = next((n for p in pats for n in comps if re.fullmatch(p, n.removesuffix("_GEN_VARIABLE"))), None)
        if not src and not donor: warn.append(f"light {x.get('name')}: no {role} light on this boat to copy and no donor, skipped"); continue
        free = [i for i in ({"beacon_green": range(7, 11), "beacon_red": [*range(1, 7), *range(11, 1000)]}.get(role) or range(1, 1000))
                if f"{prefix}{i}_GEN_VARIABLE" not in used]      # the plugin: QX_BeaconLight7..10 green, every other number red
        if not free: warn.append(f"light {x.get('name')}: no free {prefix} number for {role}, skipped"); continue
        k = free[0]
        n = f"{prefix}{k}"; used.add(n + "_GEN_VARIABLE"); keep.discard(x.get("was"))
        if src: out.append((src, ["vehicle-clone-component", "--from", src, "--name", n, "--loc", v3k(x["loc"])]))
        else: out.append((None, ["vehicle-donor-component", "--donor", donor[0], "--donor-component", donor[1], "--name", n]))
        if x.get("own_mesh") and x.get("mesh"):      # a lamp the user added: its fixture mesh goes with it
            mn = re.sub(r"\W", "", x.get("name") or "") or "WBMesh"
            mn = fresh(mn, mn + "WB")
            out.append((None, ["vehicle-mesh-component", "--name", mn, "--mesh", x["mesh"], "--parent", "Mesh",
                               "--loc", v3k(x["loc"]), "--rot", v3k(x.get("rot") or [0, 0, 0])]))
            out.append((None, ["set-component-props", "--export", mn + "_GEN_VARIABLE", "--bool",
                               "bVisible=0,bHiddenInGame=1" if x.get("enabled") is False else "bVisible=1,bHiddenInGame=0,CastShadow=0",
                               "--fname", "BodyInstance.CollisionProfileName=NoCollision",
                               "--names", "ComponentTags=LightMaterial"]))   # 17 Dec: a HeadLight lens slot glows with the headlights
        op = ["set-component-props", "--export", n + "_GEN_VARIABLE", "--vec", f"RelativeLocation={v3c(x['loc'])}", "--rotator", f"RelativeRotation={v3c(x.get('rot') or [0, 0, 0])}"]
        fl = settings(x, role)
        if fl: op += ["--float", fl]
        rs = set(serve.roles_of(x))
        if rs & serve.BEAM: op += ["--bool", f"bHighBeamOnly={int(rs == {'highbeam'})}"]
        out.append((src, op))
        lens = serve.LIGHT_LENS.get(role)          # the visible lamp of the light (a lens mesh at the same spot)
        if lens:
            ln = f"{n}Lens"
            out.append((None, ["vehicle-mesh-component", "--name", ln, "--mesh", lens, "--parent", "Mesh",
                               "--loc", v3k(x["loc"]), "--rot", v3k(x.get("rot") or [0, 0, 0])]))
            out.append((None, ["set-component-props", "--export", ln + "_GEN_VARIABLE", "--bool", "bVisible=1,bHiddenInGame=0,CastShadow=0",
                               "--fname", "BodyInstance.CollisionProfileName=NoCollision"]))
    if keep:
        warn.append(f"kept {sorted(keep)}: their new role could not be built")
        out = [(a_, op) for a_, op in out if not (op[0] == "remove-scs-node" and op[2] + "_GEN_VARIABLE" in keep)]
    # fittings added in the workbench (SCHEMA.md "Boats": component null = a new mesh component on the hull)
    for x in doc.get("components") or []:
        if x.get("component") or not x.get("mesh"): continue
        n = re.sub(r"\W", "", x.get("name") or "") or "WBMesh"
        n = fresh(n, n + "WB")
        out.append((None, ["vehicle-mesh-component", "--name", n, "--mesh", x["mesh"], "--parent", "Mesh",
                           "--loc", v3k(x["loc"]), "--rot", v3k(x.get("rot") or [0, 0, 0])]))
        op = ["set-component-props", "--export", n + "_GEN_VARIABLE", "--vec", f"RelativeScale3D={v3c(x.get('size') or [1, 1, 1])}"]
        op += ["--bool", "bVisible=0,bHiddenInGame=1" if x.get("enabled") is False else "bVisible=1,bHiddenInGame=0,CastShadow=0",
                "--fname", "BodyInstance.CollisionProfileName=NoCollision"]
        out.append((None, op))
    # cargo boxes added in the workbench (SCHEMA.md "Boats": component null = a clone of MTVehicleCargoSpace)
    cs = "MTVehicleCargoSpace_GEN_VARIABLE"
    for x in doc.get("cargo_spaces") or []:
        if x.get("component"): continue
        n = re.sub(r"\W", "", x.get("name") or "") or "CargoSpaceWB"
        n = fresh(n, n + "WB")
        out.append((cs, ["vehicle-clone-component", "--from", cs, "--name", n, "--loc", v3k(x["loc"])]))
        op = ["set-component-props", "--export", n + "_GEN_VARIABLE", "--vec", f"RelativeScale3D={v3c(x['size_m'])}"]
        if x.get("type") and x["type"] != "Default": op += ["--enum", f"CargoSpaceType=EMTCargoSpaceType::{x['type']}"]
        out.append((cs, op))
    return out, warn


def insert(ops, planned):
    """Each planned op right after the last op naming its anchor (in plan order); returns the new list."""
    # a removal goes LAST: other ops (the Workbench's own seat copies) clone FROM the removed node, and a clone whose
    # source is already gone is refused (26 Nov: the yacht's copies of the removed PassengerSeat1 stopped the build)
    removals = [op for _, op in planned if op[0] == "remove-scs-node"]
    if removals:
        return insert(ops, [(a_, op) for a_, op in planned if op[0] != "remove-scs-node"]) + removals
    sh = next((j for j, o in enumerate(ops) if o and o[0] == "shift-root-children"), len(ops))
    places = lambda o: "--loc" in o or any("RelativeLocation=" in t for t in o)
    at = []
    for anchor, op in planned:
        hits = [j for j, o in enumerate(ops) if anchor and mentions(o, anchor)]
        # a ship's shift-root-children moves root children: stay on the side of it where the component is placed
        before = [j for j in hits if j < sh]
        late = any(j > sh and places(ops[j]) for j in hits)
        at.append(sh - 1 if not hits else max(hits) if late or not before else max(before))
    after = {}            # walk once, so ops sharing an anchor keep their plan order
    for i, (_, op) in zip(at, planned): after.setdefault(i, []).append(op)
    res = list(after.get(-1, []))
    for j, o in enumerate(ops): res += [o] + after.get(j, [])
    return res


def strip(e):
    rec = (e.get("_workbench") or {}).get("ops") or []
    for m in e.get("modifications", []):
        if m.get("type") == "injector_ops":
            left = list(rec)
            keep = []
            for o in m["ops"]:
                if o in left: left.remove(o)
                else: keep.append(o)
            m["ops"] = keep
    e.pop("_workbench", None)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--config", default=os.path.join(serve.ROOT, "vehicles_boats.json"))
    ap.add_argument("--dir", default=serve.OUT); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--dash", action="store_true", help="only rebuild the dash meshes whose content the user changed (before the cook)")
    a = ap.parse_args()
    docs = {}
    for f in glob.glob(os.path.join(a.dir, "*.json")):
        d = serve.jload(f)
        if isinstance(d, dict) and d.get("kind") == "boat" and d.get("vehicle_id"): docs[d["vehicle_id"]] = (f, d)
    if a.dash: dash_rebuild(docs, a.dry_run); return
    cfg = json.load(open(a.config, encoding="utf-8"))
    orig = {e.get("new_id"): json.dumps(e, sort_keys=True) for e in cfg["vehicles"]}
    touched = set()
    for e in cfg["vehicles"]:
        if "_workbench" not in e and e.get("new_id") not in docs: continue
        touched.add(e["new_id"]); old = e.get("_workbench"); strip(e)
        if e["new_id"] not in docs: print(f"{e['new_id']}: workbench file gone, its ops removed"); continue
        f, d = docs[e["new_id"]]
        planned, warn = plan(d, e)
        for w in warn: print(f"  WARN {e['new_id']} {w}")
        if not planned: print(f"{e['new_id']}: nothing moved"); continue
        m = next(m for m in e["modifications"] if m.get("type") == "injector_ops")
        m["ops"] = insert(m["ops"], planned)
        e["_workbench"] = {"file": "workbench/vehicles/" + os.path.basename(f), "saved_at": d.get("saved_at"),
                           "applied_at": time.strftime("%Y-%m-%d %H:%M"), "ops": [op for _, op in planned]}
        if old and (old.get("ops"), old.get("saved_at")) == (e["_workbench"]["ops"], d.get("saved_at")):
            e["_workbench"]["applied_at"] = old.get("applied_at")     # same ops: a re-run is no change (it was, once the minute turned)
        print(f"{e['new_id']}: {len(planned)} workbench ops")
        if a.dry_run:
            for _, op in planned: print("   ", " ".join(op))
    for k in set(docs) - {e.get("new_id") for e in cfg["vehicles"]}: print(f"  WARN {k}: no entry in {a.config}")
    new = {e["new_id"]: e for e in cfg["vehicles"] if e.get("new_id") in touched}
    changed = [k for k, e in new.items() if json.dumps(e, sort_keys=True) != orig[k]]
    if not changed: print("vehicles_boats.json unchanged"); return
    if a.dry_run: print("dry run: nothing written"); return
    cur = json.load(open(a.config, encoding="utf-8"))          # re-read: other sessions edit other entries meanwhile
    for i, e in enumerate(cur["vehicles"]):
        if e.get("new_id") in changed:
            if json.dumps(e, sort_keys=True) != orig[e["new_id"]]: sys.exit(f"STOP: {e['new_id']} changed in {a.config} while this ran; run again")
            cur["vehicles"][i] = new[e["new_id"]]
    tmp = a.config + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh: json.dump(cur, fh, indent=1, ensure_ascii=False)
    os.replace(tmp, a.config)
    print("wrote", a.config, "entries", changed)


if __name__ == "__main__":
    main()
