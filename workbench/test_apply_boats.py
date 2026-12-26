"""Check of the boat override layer on a COPY of vehicles_boats.json (never the real one, never workbench/vehicles).

    python -X utf8 workbench/test_apply_boats.py

Saves (through serve.py's own diff) docs that move a seat, rotate one, add one, move the radar, a panel and a ship's seat,
applies them twice with apply_boats.py into a temp copy, and checks: replaying the result gives the moved values, the driver's
interaction sphere followed the driver, generator ops are untouched, the second run changes nothing, and with the files gone
every workbench op is removed again (the copy equals the original)."""
import copy, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import serve  # noqa: E402

tmp = tempfile.mkdtemp(prefix="wb_apply_")
cfg = os.path.join(tmp, "vehicles_boats.json"); wbdir = os.path.join(tmp, "vehicles"); os.makedirs(wbdir)
import apply_boats  # noqa: E402
orig = json.load(open(os.path.join(serve.ROOT, "vehicles_boats.json"), encoding="utf-8"))
for e in orig["vehicles"]: apply_boats.strip(e)          # start from the generators' ops only (a real build may have applied some)
json.dump(orig, open(cfg, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
vs = serve.vehicles()
want = {}


def save(key, edit):
    seed = serve.seed_boat(key, vs[key]); d = copy.deepcopy(seed); edit(d)
    d["overrides"] = serve.boat_overrides(d, seed)
    json.dump(d, open(os.path.join(wbdir, key + ".json"), "w", encoding="utf-8"))
    want[d["vehicle_id"]] = (d, seed)


def coaster(d):
    s = d["seats"][0]; s["bum"] = serve.add(s["bum"], [20, 0, 0])
    s = d["seats"][2]; s["bum"] = serve.add(s["bum"], [0, 30, 0]); s["rot"] = [0, 45, 0]
    next(c for c in d["components"] if c["name"] == "QX_BoatRadar")["loc"][2] += 4
    d["seats"].append({**copy.deepcopy(d["seats"][1]), "name": "WBSeat99", "socket": None})
    d["spotlights"] += [{"name": "f", "kind": "spot", "role": "deck_flood", "loc": [0, 0, 1500], "rot": [-20, 0, 0], "range": 3000},
                        {"name": "b", "kind": "spot", "role": "beacon_green", "loc": [0, 0, 1800], "rot": [0, 0, 0]}]


def ferry(d):
    p = next(c for c in d["components"] if c["name"] == "RampPanel")      # the ramp control panel: moved 25 cm to port
    p["loc"][1] += 25
    d["seats"][5]["rot"] = [0, 0, 0]
    d["spotlights"].append({"name": "n", "kind": "spot", "role": "nav_white", "loc": [2500, 0, 1300], "rot": [0, 0, 0]})
    hl = next(x for x in d["spotlights"] if x["name"] == "HeadLight_Left"); hl["roles"] = ["highbeam"]; hl["role"] = "highbeam"   # high beam only now
    next(x for x in d["spotlights"] if x["name"] == "HeadLight_Right")["high_beam"] = {"range": 9000, "angle_deg": 20, "inner_deg": None, "intensity_ue": None}
    d["spotlights"].append({"name": "h", "kind": "spot", "role": "headlight", "roles": ["headlight", "highbeam"], "loc": [2900, 0, 600], "rot": [0, 0, 0]})


def ship(d):
    d["seats"][3]["bum"] = serve.add(d["seats"][3]["bum"], [0, 0, 10])


def fisher(d):          # the dash: another socket, moved and tilted, the map leaning more, a new speedo range
    ds = d["dashboard"]; ds["anchor"] = {"socket": "SteeringWheel", **ds["sockets"]["SteeringWheel"]}; ds["loc"] = [5, 0, 30]; ds["tilt"] = 20
    ds["car_dash"]["tablet"]["lean"] = 35; ds["car_dash"]["cfg"]["Speed.MaxValue"] = 80; ds["car_dash"]["_designer"] = {"x": 1}


save("CoasterCargo", coaster); save("CarFerry", ferry); save("ContainerShip", ship); save("FishingBoat", fisher)
assert set(want["C0703_FishingBoat"][0]["overrides"]) == {"Dashboard", "DashboardContent"}, want["C0703_FishingBoat"][0]["overrides"]
def run():
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "apply_boats.py"), "--config", cfg, "--dir", wbdir],
                             capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout
print(run())
after = json.load(open(cfg, encoding="utf-8"))
for e in after["vehicles"]:
    if e["new_id"] not in want: assert e == next(o for o in orig["vehicles"] if o["new_id"] == e["new_id"]), e["new_id"]; continue
    d, seed = want[e["new_id"]]
    wb = e["_workbench"]["ops"]
    gen = [o for m in e["modifications"] if m.get("type") == "injector_ops" for o in m["ops"] if o not in wb]
    og = next(o for o in orig["vehicles"] if o["new_id"] == e["new_id"])
    assert gen == [o for m in og["modifications"] if m.get("type") == "injector_ops" for o in m["ops"]], "generator ops changed"
    e2 = copy.deepcopy(e); e2.pop("_workbench")             # replay WITH the workbench ops = what the injector will build
    comps, _ = serve.boat_components(e2)
    for c, v in d["overrides"].items():
        if c.startswith("Dashboard"): continue          # checked below
        got = comps[c]["RelativeLocation"]
        stand = next((x.get("stand") for x in seed["components"] if x.get("component") == c), None)
        if stand:      # a control panel hangs off its stand: the build writes the offset from it, not the world place
            sc = serve.boat_components(og)[0][stand]
            srot = serve.rot_of(stand, sc)
            want = serve.rot_apply([-a for a in srot], [a - b for a, b in zip(v["loc"], sc["RelativeLocation"])])
            assert all(abs(a - b) < 0.01 for a, b in zip(got, want)), (c, got, want)
        else:
            assert all(abs(a - b) < 0.01 for a, b in zip(got, v["loc"])), (c, got, v)
        if "rot" in v: assert all(abs(a - b) < 0.01 for a, b in zip(comps[c].get("RelativeRotation", [0, 0, 0]), v["rot"])), c
    if e["new_id"] == "C0703_FishingBoat":
        assert ["set-component-props", "--export", "Dashboard", "--vec", "DashboardMeshLocation=5:0:30", "--rotator", "DashboardMeshRotation=-20:0:0",
                "--fname", "DashboardAttachSocketName=SteeringWheel"] in wb, wb
        assert any(o[0] == "vehicle-gauges" and "Speed.MaxValue=80,RPM.MaxValue=7" in " ".join(o).replace("RPM.MaxValue=7,Speed.MaxValue=80", "Speed.MaxValue=80,RPM.MaxValue=7") for o in wb), wb
        assert serve.boat_components(e2)[0]["Dashboard"]["DashboardAttachSocketName"] == "SteeringWheel"
        dry = subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "apply_boats.py"), "--dir", wbdir, "--dash", "--dry-run"], capture_output=True, text=True).stdout
        assert "FishingBoat" in dry, dry
    if e["new_id"] == "C0720_CoasterCargo":
        assert "WBSeat99_GEN_VARIABLE" in comps and comps["WBSeat99_GEN_VARIABLE"].get("SeatIndex"), "new seat"
        sp, base = comps["DriverSeatInteractionSphere"]["RelativeLocation"], serve.boat_items(seed)["DriverSeatInteractionSphere"]["loc"]
        assert abs(sp[0] - base[0] - 20) < 0.01, "the driver's sphere did not follow the seat"
        new = [n for n in comps if n not in serve.boat_components(next(o for o in orig["vehicles"] if o["new_id"] == e["new_id"]))[0]]
        assert any(n.startswith("QX_DeckLight") for n in new) and any(re.match(r"QX_BeaconLight([7-9]|10)_", n) for n in new), new
    if e["new_id"] == "C0715_CarFerry":
        assert any(o[0] == "vehicle-donor-component" and "QX_DeckLightNavWhite1" in o for o in wb), wb
        assert ["set-component-props", "--export", "HeadLight_Left_GEN_VARIABLE"] == [o for o in wb if "HeadLight_Left_GEN_VARIABLE" in o][0][:3] and             any("HeadLight_Left_GEN_VARIABLE" in o and "bHighBeamOnly=1" in o for o in wb), "high-beam-only flag"
        assert any(o[:5] == ["vehicle-clone-component", "--from", "HeadLight_Right_GEN_VARIABLE", "--name", "HeadLight_Right_HB"] for o in wb) and             any("HeadLight_Right_HB_GEN_VARIABLE" in o and "bHighBeamOnly=1" in o and "AttenuationRadius=9000,OuterConeAngle=10" in o for o in wb), "high beam lamp"
        assert any(o[0] == "vehicle-clone-component" and o[2] == "HeadLight_Left_GEN_VARIABLE" for o in wb) and any("bHighBeamOnly=0" in o for o in wb), "new low+high headlight"
    # the ship's seat op stays before its shift-root-children
    ops = next(m for m in e["modifications"] if m.get("type") == "injector_ops")["ops"]
    sh = [i for i, o in enumerate(ops) if o[0] == "shift-root-children"]
    if sh: assert all(ops.index(o) < sh[0] for o in wb), "a workbench op landed after the ship's shift"
print(run())                                                 # idempotent
subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "apply_boats.py"), "--config", cfg, "--dir", wbdir, "--dry-run"])
assert json.load(open(cfg, encoding="utf-8")) == after, "second run changed the config"
shutil.rmtree(wbdir); os.makedirs(wbdir); print(run())
assert json.load(open(cfg, encoding="utf-8")) == orig, "removing the workbench files did not restore the config"
shutil.rmtree(tmp)

# 26 Nov review: plan() alone, on the yacht and the speed boat
ents = {e["new_id"]: e for e in orig["vehicles"]}
def plan_of(key, edit):
    seed = serve.seed_boat(key, vs[key]); d = copy.deepcopy(seed); edit(d); d["overrides"] = serve.boat_overrides(d, seed)
    return [op for _, op in apply_boats.plan(d, ents[d["vehicle_id"]])[0]], seed
def yacht(d):       # two new seats: their SeatIndex must be above every seat the yacht has (its own run to 49)
    d["seats"] += [{**copy.deepcopy(d["seats"][1]), "name": "Twin", "socket": None}, {**copy.deepcopy(d["seats"][1]), "name": "Twin2", "socket": None}]
    d["spotlights"] += [{"name": "p", "kind": "spot", "role": "projector", "loc": [0, 0, 900], "rot": [0, 0, 0], "own_mesh": True, "mesh": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtProjector"},
                        {"name": "p", "kind": "spot", "role": "projector", "loc": [0, 50, 900], "rot": [0, 0, 0], "own_mesh": True, "mesh": "/Game/DC/BoaterTown/Yacht/SM_BT_YachtProjector"}]
ops, seed = plan_of("SuperYacht", yacht)
comps = serve.boat_components(ents["C0708_SuperYacht"])[0]
top = max(c["SeatIndex"] for c in comps.values() if isinstance(c.get("SeatIndex"), (int, float)))
new_idx = [int(o[o.index("--int") + 1].split("=")[1]) for o in ops if "--int" in o and o[o.index("--int") + 1].startswith("SeatIndex=")]
assert len(new_idx) == 2 and min(new_idx) > top, (new_idx, top)
meshes = [o[o.index("--name") + 1] for o in ops if o[0] == "vehicle-mesh-component"]
assert len(meshes) == len(set(meshes)) == 2, meshes            # two lamps of one name: two barrels, not one
sp = next(x for x in seed["spotlights"] if x.get("mesh_component"))
def drop_lamp(d): d["spotlights"] = [x for x in d["spotlights"] if x.get("component") != sp["component"]]
ops, _ = plan_of("SuperYacht", drop_lamp)
gone = {o[2] for o in ops if o[0] == "remove-scs-node"}
assert {sp["component"].removesuffix("_GEN_VARIABLE"), sp["mesh_component"].removesuffix("_GEN_VARIABLE")} <= gone, gone   # the barrel goes with its light
# an old file that moved the fixture mesh itself: the lamp (light + barrel) moves, in the build and in the reloaded doc
d = copy.deepcopy(seed)
for x in d["spotlights"]: x.pop("members", None)        # saved before lamp folders (17 Dec)
d["overrides"] = {sp["mesh_component"]: {"loc": [1, 2, 3], "rot": [0, 0, 0]}}
ops = [op for _, op in apply_boats.plan(d, ents["C0708_SuperYacht"])[0]]
for c in (sp["component"], sp["mesh_component"]):
    assert any(o[:3] == ["set-component-props", "--export", c] and "RelativeLocation=1:2:3" in o for o in ops), (c, ops)
pl = apply_boats.plan(d, ents["C0708_SuperYacht"])[0]; res = apply_boats.insert(next(m for m in ents["C0708_SuperYacht"]["modifications"] if m["type"] == "injector_ops")["ops"], pl)
made = next(i for i, o in enumerate(res) if o[0] == "vehicle-mesh-component" and o[o.index("--name") + 1] + "_GEN_VARIABLE" == sp["mesh_component"])
assert all(i > made for i, o in enumerate(res) if o[:3] == ["set-component-props", "--export", sp["mesh_component"]]), "the fixture is moved before it exists"
m = serve.merge_boat(d, seed); assert next(x for x in m["spotlights"] if x["component"] == sp["component"])["loc"] == [1, 2, 3]
assert serve.boat_overrides(m, seed)[sp["component"]]["loc"] == [1, 2, 3], "the migrated move does not survive the next Save"

# 17 Dec: lamp folders. The yacht's projectors / floods: light + fixture mesh, one folder each; the coaster's lens 2.7 cm in
# front of its light and the ferry's nav lens 25 cm off its beacon light are members too; the radars are not
yseed = serve.seed_boat("SuperYacht", vs["SuperYacht"])
fold = {x["component"]: [m["component"] for m in x.get("members") or []] for x in yseed["spotlights"]}
assert fold["QX_DeckLight12_GEN_VARIABLE"] == ["YachtProjector4_GEN_VARIABLE"] and fold["QX_DeckLight1_GEN_VARIABLE"] == ["YachtFlood1_GEN_VARIABLE"], fold
assert not any("Radar" in m for ms in fold.values() for m in ms), fold
assert not any(c["component"].startswith(("YachtProjector", "YachtFlood")) for c in yseed["components"]), "a fixture listed twice"
cseed = serve.seed_boat("CoasterCargo", vs["CoasterCargo"])
assert any("ProjLens1_GEN_VARIABLE" in [m["component"] for m in x.get("members") or []] for x in cseed["spotlights"]), "lens 2.7 cm off"
fseed = serve.seed_boat("CarFerry", vs["CarFerry"])
assert [m["component"] for m in next(x for x in fseed["spotlights"] if x["component"] == "QX_BeaconLight1_GEN_VARIABLE")["members"]] == ["Beacon0_GEN_VARIABLE"]
# the folder moved + turned (what the UI writes): EVERY member gets its own op, with its own place and turn
lamp = "QX_DeckLight9_GEN_VARIABLE"
def move_folder(d):
    l = next(x for x in d["spotlights"] if x["component"] == lamp)
    l["loc"] = serve.add(l["loc"], [100, 0, 0]); l["rot"] = [l["rot"][0], l["rot"][1] + 30, 0]
    for m in l["members"]: m["loc"], m["rot"] = list(l["loc"]), list(l["rot"])
ops, _ = plan_of("SuperYacht", move_folder)
mv = lambda c: [o for o in ops if o[:3] == ["set-component-props", "--export", c] and "--vec" in o]
assert len(mv(lamp)) == 1 and len(mv("YachtProjector1_GEN_VARIABLE")) == 1, ops
lv = lambda o, k: o[o.index(k) + 1]
assert lv(mv(lamp)[0], "--vec") == lv(mv("YachtProjector1_GEN_VARIABLE")[0], "--vec") and lv(mv(lamp)[0], "--rotator") == lv(mv("YachtProjector1_GEN_VARIABLE")[0], "--rotator"), "beam and barrel drifted apart"
# the build replays to the same place and turn for both (no drift)
d = copy.deepcopy(yseed); move_folder(d); d["overrides"] = serve.boat_overrides(d, yseed)
pl = apply_boats.plan(d, ents["C0708_SuperYacht"])[0]
e2 = copy.deepcopy(ents["C0708_SuperYacht"]); im = next(m for m in e2["modifications"] if m["type"] == "injector_ops"); im["ops"] = apply_boats.insert(im["ops"], pl)
rc = serve.boat_components(e2)[0]
for k in ("RelativeLocation", "RelativeRotation"):
    assert all(abs(a - b) < 0.01 for a, b in zip(rc[lamp][k], rc["YachtProjector1_GEN_VARIABLE"][k])), (k, rc[lamp][k], rc["YachtProjector1_GEN_VARIABLE"][k])
# a member moved ALONE (folder opened): only that member gets an op, the light stays
def move_member(d):
    m = next(x for x in d["spotlights"] if x["component"] == lamp)["members"][0]; m["loc"] = serve.add(m["loc"], [0, 0, 30])
ops, _ = plan_of("SuperYacht", move_member)
assert mv("YachtProjector1_GEN_VARIABLE") and not mv(lamp), ops
# ... and on reload (merge) the member keeps its own place, the light the pipeline's
d = copy.deepcopy(yseed); move_member(d); d["overrides"] = serve.boat_overrides(d, yseed)
m = serve.merge_boat(d, yseed); ml = next(x for x in m["spotlights"] if x["component"] == lamp)
assert ml["members"][0]["loc"][2] == yseed["spotlights"][[x["component"] for x in yseed["spotlights"]].index(lamp)]["loc"][2] + 30 and ml["loc"] == next(x for x in yseed["spotlights"] if x["component"] == lamp)["loc"]
# the light moved alone: the barrel stays (a folder-aware file never drags the fixture along)
def move_light(d): l = next(x for x in d["spotlights"] if x["component"] == lamp); l["loc"] = serve.add(l["loc"], [0, 0, 20])
ops, _ = plan_of("SuperYacht", move_light)
assert mv(lamp) and not mv("YachtProjector1_GEN_VARIABLE"), ops
# an older file (no members) that moved only the light: the barrel goes along at the light's place AND turn -- the 2 Dec
# yacht file wrote YachtProjector4 at 0,0,0 against its beam's -45,60,0
d = copy.deepcopy(yseed); move_light(d)
for x in d["spotlights"]: x.pop("members", None)
d["overrides"] = serve.boat_overrides(d, yseed); ops = [op for _, op in apply_boats.plan(d, ents["C0708_SuperYacht"])[0]]
o = mv("YachtProjector1_GEN_VARIABLE"); assert o and lv(o[0], "--vec") == lv(mv(lamp)[0], "--vec") and lv(o[0], "--rotator") == "RelativeRotation=-12:-25:0", ops
m = serve.merge_boat(d, yseed); assert next(x for x in m["spotlights"] if x["component"] == lamp)["members"][0]["loc"] == next(x for x in m["spotlights"] if x["component"] == lamp)["loc"]
# a removed lamp takes every member; an off lamp hides every member
def drop9(d): d["spotlights"] = [x for x in d["spotlights"] if x.get("component") != lamp]
ops, _ = plan_of("SuperYacht", drop9)
assert ["remove-scs-node", "--name", "YachtProjector1"] in ops, ops
def off9(d): next(x for x in d["spotlights"] if x["component"] == lamp)["enabled"] = False
ops, _ = plan_of("SuperYacht", off9)
assert ["set-component-props", "--export", "YachtProjector1_GEN_VARIABLE", "--bool", "bVisible=0,bHiddenInGame=1"] in ops, ops
print("apply_boats test ok")
