"""Aircraft lab (24 Dec 2026 night): vehicles_air.json for build_vehicles.py -- the two planes on the Mi-8's recipe (Kuda
flatbed base, body mesh swapped, wheels hidden and moved to the gear, every moving part a NoCollision mesh component at its
pivot). The helicopter's own ops (vehicles_boats.json C0710) are the template, so the seats/lights/doors clean-up stays one
list. 26 Dec 2026 (air26): parts, pivots, seats, doors, eye, panel and hull centre come from fbx26 (air26/*.py + blend26.py export).
Rows go into Vehicles_Biceps: registered with the DataTable framework (its Vehicles composite lists it) and shipped by no
installed pak -- shortcut: a lab-only home, move the rows to their real table when aircraft ship.
    python dc_work/aircraft/make_config.py        -> dc_work/aircraft/vehicles_air.json"""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
D = "/Game/DC/Vehicles/Aircraft"
import engines, balance   # air11: wheel mounts and the centre of mass
BAL = {c: balance.solve(c) for c in balance.CRAFT}
parts = json.load(open(os.path.join(HERE, "fbx26", "parts.json")))
META = {c: json.load(open(os.path.join(HERE, "fbx26", f"{g}_meta.json"))) for c, g in (("cessna", "skylark"), ("airliner", "starliner"), ("airfreight", "starcargo"), ("heli_medium", "heron"))}
def seats_of(c): return dict(zip(("DriverSeat", "PassengerSeat1", "PassengerSeat2"), (tuple(q[:3]) for q in META[c]["seats"])))
def extra_of(c): return [tuple(q[:3]) for q in META[c]["seats"][3:]]
heli = next(e for e in json.load(open(os.path.join(REPO, "vehicles_boats.json")))["vehicles"] if e["new_id"] == "C0710_Helicopter")
heli_ops = next(m for m in heli["modifications"] if m["type"] == "injector_ops")["ops"]
# keep the helicopter's clean-up (doors, mirrors, blinkers, tail/reverse lights, winch mounts, seat exits, fuel donor)
KEEP = [op for op in heli_ops if op[0] == "remove-scs-node" or op[:2] == ["copy-cdo-prop", "--donor"]
        or (op[0] == "set-component-props" and "--enum" in op)]

PLANES = {
    "C0730_Cessna": dict(cls="Plane_Cessna_Kd1", name="Skylark SL-4 Light Plane", cost=450000, mass=1200, fuel=220, craft="cessna",
        spring=(250000, 16000, 4000), seats=seats_of("cessna"), extra_seats=extra_of("cessna"), mount=META["cessna"]["dash"],
        # no doors (user: pointless on so small a plane): shut for good, entry by the normal enter interaction from either side
        spheres={"DriverSeatInteractionSphere": (40, -140, 140), "PassengerSeatInteractionSphere": (40, 140, 140)}, sphere_r=170,
        cockpit=META["cessna"]["eye"], arm=(1400, 250), cargo=((-120, 0, 150), (0.5, 0.5, 0.4)), tag="Cessna",
        paint=[("Body_0", "Paint", (0.88, 0.88, 0.86)), ("Body_1", "Stripe", (0.12, 0.3, 0.68)), ("Interior_0", "Cabin Trim", (0.62, 0.6, 0.56)),
               ("Interior_1", "Seats", (0.42, 0.36, 0.3)), ("Interior_2", "Seat Backs", (0.32, 0.27, 0.22)), ("Body_2", "Spinner & Trim", (0.8, 0.16, 0.12))]),
    "C0731_Airliner": dict(cls="Plane_Airline_Kd", name="Starliner DC-60 Airliner", cost=6000000, mass=14000, fuel=8000, craft="airliner",
        spring=(1500000, 100000, 20000), seats=seats_of("airliner"), extra_seats=extra_of("airliner"), mount=META["airliner"]["dash"], walk=True,
        # one press opens the airstair: door with the upper flight, lower flight folded on it, four hand rails, all in 4 s (stair_check: clear
        # of hull, floor, ground and each other at every step of the common motion). The cargo door is its own.
        doors={"SM_Airliner_Stair_Upper": "AirStair", "SM_Airliner_Stair_Lower": "AirStairLower", "SM_Airliner_Rail_UpperL": "StairRailUL", "SM_Airliner_Rail_UpperR": "StairRailUR",
               "SM_Airliner_Rail_LowerL": "StairRailLL", "SM_Airliner_Rail_LowerR": "StairRailLR", **{f"SM_Airliner_CargoDoor_{h}": f"BellyDoor{h}" for h in "FA"}, **{f"SM_Airliner_CargoSwitch{h}": f"BellySwitch{h}" for h in "FA"}, **{f"SM_Airliner_Loader{h}_{k}": f"BellyRamp{h}{k}" for h in "FA" for k in range(1, 5)}},
        sync=[["AirStair", "AirStairLower", "StairRailUL", "StairRailUR", "StairRailLL", "StairRailLR"], *[[f"BellyRamp{h}{k}" for k in range(1, 5)] for h in "FA"]], door_secs={"BellyDoorF": 3.0, "BellyDoorA": 3.0, "BellySwitchF": .3, "BellySwitchA": .3, **{f"BellyRamp{h}{k}": 7.0 for h in "FA" for k in range(1, 5)}},     # the ramps: folded behind the hold doors, the plugin unfolds it once the door is up (heli_cargo.hpp)
        spheres={"DriverSeatInteractionSphere": (900, -160, 260), "PassengerSeatInteractionSphere": (-420, -200, 260)}, sphere_r=340,
        cockpit=META["airliner"]["eye"], arm=(4200, 600), tag="Airliner",
        paint=[("Body_0", "Fuselage", (0.78, 0.8, 0.82)), ("Body_1", "Top", (0.93, 0.93, 0.9)), ("Body_2", "Cheatline", (0.1, 0.22, 0.5)),
               ("Body_3", "Belly", (0.62, 0.64, 0.66)), ("Interior_0", "Cabin Walls", (0.86, 0.83, 0.74)), ("Interior_1", "Seats", (0.6, 0.14, 0.16)),
               ("Interior_2", "Seat Backs", (0.48, 0.1, 0.12))]),
}
# air14: the freighter is the airliner with an empty cabin (starcargo.py); same body, gear and flight numbers ("plane_airline" also matches aircraft.ini's [Airliner])
A_ = PLANES["C0731_Airliner"]; fr = lambda n: n.replace("SM_Airliner_", "SM_Freighter_")
PLANES["C0733_StarlinerCargo"] = dict(A_, cls="Plane_AirlineCgo", name="Starliner DC-60 Cargo", cost=6500000, craft="airfreight", tag="Freighter",
    seats=seats_of("airfreight"), extra_seats=extra_of("airfreight"), mount=META["airfreight"]["dash"], cockpit=META["airfreight"]["eye"],
    doors={**{fr(k): v for k, v in A_["doors"].items() if "Belly" not in v}, "SM_Freighter_CargoDoor_R": "CargoDoor", "SM_Freighter_CargoSwitch": "CargoSwitch", **{f"SM_Freighter_Loader_{k}": f"LoaderRamp{k}" for k in range(1, 7)}},
    sync=[A_["sync"][0], [f"LoaderRamp{k}" for k in range(1, 7)]], door_secs={"CargoDoor": 3.0, "CargoSwitch": .3, **{f"LoaderRamp{k}": 7.0 for k in range(1, 7)}})


def panel_ops(mount):
    """air6: the v2 instrument panel (dash/make_dash2.py). The game's own MTDashboard hangs SM_Air_Dash2 on the body's DC_Dash socket
    and draws the four vanilla dials (speed, rpm, fuel, temp: GaugeConfigs from Atlas, as the coasters) and the telltale strip;
    heli.hpp finds the panel by its mesh, draws the horizon into AttFace and turns our own needles/card (components below, at the
    panel's sockets: altimeter 100 / 1000, VSI, compass card)."""
    ops = [["set-component-props", "--export", "Dashboard", "--object", f"DashboardMesh={D}/SM_Air_Dash2", "--rotator", "DashboardMeshRotation=0:0:0",
            "--vec", "DashboardMeshLocation=0:0:0", "--fname", "DashboardAttachSocketName=DC_Dash"],
           ["vehicle-gauges", "--export", "Dashboard", "--keep", "NONE", "--donor", "{vanilla}/Cars/Models/Atlas/Atlas_6x4_Semi.uasset", "--from-donor", "Fuel,RPM,Speed,Temp"],
           ["vehicle-gauges", "--export", "Dashboard", "--keep", "Fuel,RPM,Speed,Temp", "--copy-props", "MFDParams", "--props-from", "{vanilla}/Cars/Models/Atlas/Atlas_6x4_Semi.uasset"],
           ["vehicle-gauges", "--export", "Dashboard", "--keep", "Fuel,RPM,Speed,Temp", "--needle-scale", "Speed=0.8,RPM=0.7,Fuel=0.8,Temp=0.8",
            "--float", "Speed.MaxValue=400,RPM.MaxValue=30"]]
    x, y, z = mount
    for name, mesh, (dx, dy, dz) in (("Needle_Alt100", "SM_Air_Needle", (0.3, 12, 10.5)), ("Needle_Alt1000", "SM_Air_NeedleShort", (0.4, 12, 10.5)),
                                     ("Needle_Vsi", "SM_Air_Needle", (0.3, -36, -10.5)), ("HdgCard", "SM_Air_HdgCard", (1.2, -12, -10.5))):
        ops += [["vehicle-mesh-component", "--name", name, "--mesh", f"{D}/{mesh}", "--parent", "Mesh", "--loc", f"{x + dx:g},{y + dy:g},{z + dz:g}", "--sample", "CargoSpace_GEN_VARIABLE"],
                ["set-component-props", "--export", f"{name}_GEN_VARIABLE", "--bool", "bVisible=1,bHiddenInGame=0,CastShadow=0"],
                ["set-collision", "--export", f"{name}_GEN_VARIABLE", "--enabled", "NoCollision", "--profile", "NoCollision"]]
    return ops
MATS = [f"{D}/{n}" for n in ("M_Air_VC", "M_Air_Metal", "M_Air_Lens", "MI_Air_Cabin", *(f"M_Air_{a}{b}" for a in ("Lit", "Halo") for b in ("Nav", "Land", "Beacon", "Strobe")))]
PANEL_ASSETS = [f"{D}/{n}" for n in ("SM_Air_Dash2", "SM_Air_Needle", "SM_Air_NeedleShort", "SM_Air_HdgCard", "M_Air_Glow", "M_Air_Face",
                                      "MI_Air_AltFace", "MI_Air_VsiFace", "MI_Air_HdgCard", "T_Air_AltFace", "T_Air_VsiFace", "T_Air_HdgCard")]


def rgb(c): return ":".join(str(round(v * 255)) for v in c)
def interior_ops(craft_tag, paint, walk):
    """air6 (the user: interiors fully lined, inside paint independent of the outside): SM_<C>_Interior as its own component, and
    the paint channels = slot names (prep_export.CHANNELS) on the game's M_Body: exterior Body_N + Interior_0..2"""
    o = [["vehicle-mesh-component", "--name", "Interior", "--mesh", f"{D}/SM_{craft_tag}_Interior", "--parent", "Mesh", "--loc", "0,0,0", "--sample", "CargoSpace_GEN_VARIABLE"],
         ["set-component-props", "--export", "Interior_GEN_VARIABLE", "--bool", "bVisible=1,bHiddenInGame=0,CastShadow=1"]]
    if walk:   # the boats' Walk recipe: walked on, never pushes the body
        o.append(["set-collision", "--export", "Interior_GEN_VARIABLE", "--like", "CargoSpace_GEN_VARIABLE", "--enabled", "QueryOnly", "--object-type", "ECC_WorldDynamic",
                  "--responses", "WorldStatic=Block,WorldDynamic=Block,Pawn=Block,Visibility=Block,Camera=Block,PhysicsBody=Block,Vehicle=Block,Destructible=Block,VehicleRay=Block,CargoSpace=Ignore,Cargo=Block,Interaction=Block"])
    else:
        o.append(["set-collision", "--export", "Interior_GEN_VARIABLE", "--enabled", "NoCollision", "--profile", "NoCollision"])
    o.append(["add-color-slot", "--from", "Body_01", "--add", ";".join(f"{k}={lab}={rgb(c)}" for k, lab, c in paint), "--only", "1"])
    return o


WALK_RESP = "WorldStatic=Block,WorldDynamic=Block,Pawn=Block,Visibility=Block,Camera=Block,PhysicsBody=Block,Vehicle=Block,Destructible=Block,VehicleRay=Block,CargoSpace=Ignore,Cargo=Block,Interaction=Block"
def walk_collision(export):   # the boats' Walk recipe: blocks people and cargo by query, never pushes the body
    return ["set-collision", "--export", export, "--like", "CargoSpace_GEN_VARIABLE", "--enabled", "QueryOnly", "--object-type", "ECC_WorldDynamic", "--responses", WALK_RESP]
PEOPLE = "WorldStatic=Ignore,WorldDynamic=Ignore,Pawn=Block,Visibility=Block,Camera=Ignore,PhysicsBody=Ignore,Vehicle=Ignore,Destructible=Ignore,VehicleRay=Ignore,CargoSpace=Ignore,Cargo=Ignore,Interaction=Ignore"
def people_collision(export):   # flaps, rudders, gear legs, gear doors: a person bumps into them and stands on them; never a body, never a wheel ray
    return ["set-collision", "--export", export, "--like", "CargoSpace_GEN_VARIABLE", "--enabled", "QueryOnly", "--object-type", "ECC_WorldDynamic", "--responses", PEOPLE]
LEG = "WorldStatic=Block,WorldDynamic=Block,PhysicsBody=Block,Vehicle=Block,Destructible=Block,Cargo=Block,Pawn=Ignore,Visibility=Ignore,Camera=Ignore,VehicleRay=Ignore,CargoSpace=Ignore,Interaction=Ignore"
def leg_boxes(wheels, belly):
    """28 Dec (the user: the front wheel goes through meshes): nothing solid stood round a gear leg, so whatever passed under the belly went through the
    wheel. One box per leg, as long as its tyre and as wide as its wheels, from 30 cm up (a kerb is 15, the springs give 12) into the belly."""
    legs = {}
    for x, y, r in wheels: legs.setdefault((x, (y > 60) - (y < -60)), []).append((y, r))
    out = {}
    for (x, s), q in sorted(legs.items()):
        ys, r = [y for y, _ in q], q[0][1]; lo, hi = 30, belly + 5
        out["LegGuard" + {0: "Nose", -1: "L", 1: "R"}[s]] = ((x, (min(ys) + max(ys)) / 2, (lo + hi) / 2), (2 * r / 100, (max(ys) - min(ys) + 14) / 100, (hi - lo) / 100))
    assert set(out) == {"LegGuardNose", "LegGuardL", "LegGuardR"}, out
    return out
def door_ops(comp, mesh, d, door_id, secs, sync, parent=None, parent_pivot=None):
    """a part that opens, on the game's own MTVehicleDoorComponent. d = <craft>_meta.json's door: a hinge (Dabo's tailgate as donor: turns
    `angle` deg about `axis` through its own origin) or a slide (Tavan's side door: out of the frame and back along the hull). Every door has
    its own DoorId (they all had 0 before); `sync` = the doors that move with it (TavanRV's entry door and steps). A child hangs off its parent."""
    x, y, z = d["pivot"]
    q = f"{comp}_GEN_VARIABLE"
    if d["angle"]:
        o = [["vehicle-donor-component", "--donor", "{vanilla}/Cars/Models/Dabo/Dabo.uasset", "--donor-component", "Tailgate", "--name", comp, "--mesh", f"{D}/{mesh}"],
             ["set-component-props", "--export", q, "--vec", f"RelativeLocation={x}:{y}:{z},RelativeScale3D=1:1:1,RotateAxis={':'.join(map(str, d['axis']))}",
              "--rotator", "RelativeRotation=0:0:0", "--float", f"DoorMaxAngleDegree={d['angle']},DoorAngleSpeed={d['angle'] / secs:.1f}", "--int", f"DoorId={door_id},DoorFlags=0"]]
    else:
        sx, sy = d["slide"][:2]
        o = [["vehicle-donor-component", "--donor", "{vanilla}/Cars/Models/Tavan/Tavan.uasset", "--donor-component", "MTVehicleDoor_02", "--name", comp, "--mesh", f"{D}/{mesh}", "--drop", "InteractionsWhileOpened"],
             ["set-component-props", "--export", q, "--vec", f"RelativeLocation={x}:{y}:{z},RelativeScale3D=1:1:1,SlidingVector={1 if sx > 0 else -1}:0:0,SlidingVector2=0:{1 if sy > 0 else -1}:0",
              "--rotator", "RelativeRotation=0:0:0", "--float", f"SlidingMaxDistance={abs(sx)},SlidingSpeed={abs(sx) / secs:.0f},SlidingMaxDistance2={abs(sy)}", "--int", f"DoorId={door_id},DoorFlags=0"]]
    if sync: o.append(["set-component-props", "--export", q, "--names", "SyncedDoorNames=" + ":".join(sync)])
    o.append(walk_collision(q))
    if parent:
        px, py, pz = parent_pivot
        o.append(["move-scs-node", "--name", comp, "--parent-node", parent, "--loc", f"{x - px:g},{y - py:g},{z - pz:g}", "--rot", "0,0,0"])
    return o


LMP = json.load(open(os.path.join(HERE, "lamps.json")))      # air13: narrow, modest cones; air27/lampcheck.py proves no ray of them meets the aircraft itself
def spot(k): q = LMP[k]; return f"AttenuationRadius={q['range']},OuterConeAngle={q['outer']},InnerConeAngle={q['inner']},Intensity={q['intensity']},VolumetricScatteringIntensity=0.1"
WIPERS = [f"{D}/Wipers/{k}_Wipers_Skylark" for k in ("DA", "Bake")]
UTIL = range(8)   # Kuda's own two and the six the installed vehicle mounts mod adds to the copy we start from; readback.py asserts none is left
def ops_for(p, skip=(), drop_remove=()):
    body = f"SM_{p['tag']}_Body"; bal, meta = BAL[p["craft"]], META[p["craft"]]; assert bal["mass"] == p["mass"]
    slots = {s for e in parts.values() if e["craft"] == p["craft"] for s in e["slots"] if s.startswith(("Body_", "Interior_"))}
    assert slots == {q[0] for q in p["paint"]}, (p["craft"], slots ^ {q[0] for q in p["paint"]})   # a slot without a channel shows the material's own white
    o = [["set-component-props", "--export", "Mesh", "--object", f"StaticMesh={D}/{body}"],
         *(["remove-scs-by-slot", "--slot", f"Utility{i}"] for i in UTIL),   # air17 (the user): no utility slots on any aircraft
         ["set-body-mass", "--export", "Mesh", "--mass", str(p["mass"]), "--com", bal["nudge"]]]
    k, rb, b = p["spring"]
    for w, (x, y, z, r) in bal["wheels"].items():   # r = the model's tyre, z = its mount over the spring
        o += [["set-component-props", "--export", w, "--vec", f"RelativeLocation={x}:{y}:{z},RelativeScale3D={r / 50:.2f}:{r / 50:.2f}:{r / 50:.2f}"],
              ["set-component-props", "--export", w, "--float", f"SpringK={k},SpringReboundDamping={rb},SpringBoundDamping={b},SpringLength=12,SpringStroke=12"],
              ["set-component-props", "--export", w, "--bool", "bVisible=0,bHiddenInGame=1"]]
        # 24 Dec night test: with StaticMesh=None (the Mi-8's recipe) the wheels never touched -- the plane sat on its body hull
        # and the engine revved freely. Keep Kuda's wheel mesh (hidden) and scale it to the model's tyre: wheel meshes are
        # 1 m circles scaled by the component (memory wheels-mod-recipe), so diameter = scale x 1 m.
        # (24 Dec night test: with DifferentialComponentName=None the mains locked -- 0.45 g of thrust crept at 1 km/h. Keep them driven.)
    for n, (at, size) in leg_boxes(meta["wheels"], {"cessna": 88, "heli_medium": 82}.get(p["craft"], 130)).items():      # heli.hpp R_GUARD switches them off while the gear is up
        q = f"{n}_GEN_VARIABLE"
        o += [["vehicle-mesh-component", "--name", n, "--mesh", "/Engine/BasicShapes/Cube", "--parent", "Mesh", "--loc", ",".join(f"{v:g}" for v in at), "--sample", "CargoSpace_GEN_VARIABLE"],
              ["set-collision", "--export", q, "--like", "CargoSpace_GEN_VARIABLE", "--enabled", "PhysicsOnly", "--object-type", "ECC_Vehicle", "--responses", LEG],
              ["set-component-props", "--export", q, "--vec", "RelativeScale3D=" + ":".join(f"{v:.2f}" for v in size), "--bool", "bVisible=0,bHiddenInGame=1,CastShadow=0,BodyInstance.bOverrideMass=1", "--float", "BodyInstance.MassInKgOverride=1"]]
    doors, dm = p.get("doors", {}), META[p["craft"]]["doors"]
    assert set(doors) == set(dm), (p["craft"], set(doors) ^ set(dm))
    depth = lambda n: 0 if n not in dm or not dm[n]["parent"] else 1 + depth(dm[n]["parent"])
    for name, e in sorted(parts.items(), key=lambda kv: (depth(kv[0]), kv[0])):      # child doors after their parent
        if e["craft"] != p["craft"] or name == body or name in skip or name.endswith("_Interior"):
            continue
        if name in doors:
            c, par = doors[name], dm[name]["parent"]
            sync = next(([x for x in g if x != c] for g in p.get("sync", []) if c in g), [])
            o += door_ops(c, name, dm[name], list(doors).index(name) + 1, p.get("door_secs", {}).get(c, 4.0), sync, doors.get(par), dm[par]["pivot"] if par else None)
            continue
        comp = name.split("_", 2)[2]                  # SM_Airliner_NoseGear -> NoseGear (the plugin keys on these names)
        x, y, z = e["pivot_cm"]
        par = "Mesh"
        if any(e.get("rot", (0, 0))):                 # a gear door: its hinge follows the belly's curve; the plugin only rolls the door, so the tilt is a hidden parent's
            par = "DoorHinge_" + comp.replace("Gear", "").replace("Door", ""); pi, yw = e["rot"]
            o += [["vehicle-mesh-component", "--name", par, "--mesh", "/Engine/BasicShapes/Cube", "--parent", "Mesh", "--loc", f"{x},{y},{z}", "--rot", f"{pi},{yw},0", "--sample", "CargoSpace_GEN_VARIABLE"],
                  ["set-component-props", "--export", f"{par}_GEN_VARIABLE", "--bool", "bVisible=0,bHiddenInGame=1,CastShadow=0"],
                  ["set-collision", "--export", f"{par}_GEN_VARIABLE", "--enabled", "NoCollision", "--profile", "NoCollision"]]
            x = y = z = 0
        o += [["vehicle-mesh-component", "--name", comp, "--mesh", f"{D}/{name}", "--parent", "Mesh", "--loc", f"{x},{y},{z}", "--sample", "CargoSpace_GEN_VARIABLE"],
              ["set-component-props", "--export", f"{comp}_GEN_VARIABLE", "--bool", "bVisible=1,bHiddenInGame=1,CastShadow=0" if comp.startswith("Glow_") else "bVisible=1,bHiddenInGame=0,CastShadow=1"],
              people_collision(f"{comp}_GEN_VARIABLE") if e["ucx"] and not comp.startswith(("Prop", "MainRotor", "TailRotor")) else
              ["set-collision", "--export", f"{comp}_GEN_VARIABLE", "--enabled", "NoCollision", "--profile", "NoCollision"]]   # written out: the profile's name alone does nothing in the cooked game
        if par != "Mesh": o.append(["move-scs-node", "--name", comp, "--parent-node", par, "--loc", "0,0,0", "--rot", "0,0,0"])   # a real child: --parent alone only names native components
    (cl, cs), *more = [h["box"] for h in meta["holds"]] if meta.get("holds") else [p["cargo"]]
    o += [["set-component-props", "--export", "CargoSpace_GEN_VARIABLE", "--bool", "bVisible=0,bHiddenInGame=1", "--fname", "BodyInstance.CollisionProfileName=NoCollision"],
          ["set-component-props", "--export", "CargoSpace_GEN_VARIABLE", "--float", "BodyInstance.MassInKgOverride=1"],
          ["set-component-props", "--export", "MTVehicleCargoSpace_GEN_VARIABLE", "--vec", f"RelativeLocation={cl[0]}:{cl[1]}:{cl[2]},RelativeScale3D={cs[0]}:{cs[1]}:{cs[2]}", "--bool", "bUnlimitedHeight=0"],      # BoxExtent is 50: scale = metres; the roof is the limit
          ["set-component-props", "--export", "SteeringWheel", "--bool", "bVisible=0,bHiddenInGame=1"]]
    for i, (l2, s2) in enumerate(more):      # a second hold = a second cargo space of the game's own class
        o += [["vehicle-clone-component", "--from", "MTVehicleCargoSpace_GEN_VARIABLE", "--name", f"CargoHold{i + 2}", "--loc", ",".join(map(str, l2))],
              ["set-component-props", "--export", f"CargoHold{i + 2}_GEN_VARIABLE", "--vec", "RelativeScale3D=" + ":".join(map(str, s2))]]
    for s, (x, y, z) in p["seats"].items():
        o.append(["set-component-props", "--export", f"{s}_GEN_VARIABLE", "--vec", f"RelativeLocation={x}:{y}:{z}"])
    for s, (x, y, z) in p["spheres"].items():
        o += [["set-component-props", "--export", s, "--vec", f"RelativeLocation={x}:{y}:{z}"],
              ["set-component-props", "--export", s, "--float", f"SphereRadius={p['sphere_r']}"]]
    x, y, z = p["cockpit"]
    o += [["set-component-props", "--export", "CockpitCamera", "--vec", f"RelativeLocation={x}:{y}:{z}"],
          ["set-component-props", "--export", "CameraSpringArm", "--vec", f"RelativeLocation=0:0:250,TargetOffset=0:0:{p['arm'][1]}", "--float", f"TargetArmLength={p['arm'][0]}"]]
    # air11 lights: the low beam is a modest taxi light 4 cm ahead of its lens (lens slot: emissive), the high beam adds the landing light
    for side, (x, y, z) in zip(("Left", "Right"), meta["lamps"]):
        hl, lb = f"HeadLight_{side}_GEN_VARIABLE", f"LandingLight_{side}"
        o += [["vehicle-clone-component", "--from", hl, "--name", lb, "--loc", f"{x},{y},{z}"],
              ["set-component-props", "--export", hl, "--vec", f"RelativeLocation={x}:{y}:{z}", "--rotator", f"RelativeRotation={LMP['taxi']['pitch']}:0:0", "--float", spot("taxi")],
              ["set-component-props", "--export", f"{lb}_GEN_VARIABLE", "--rotator", f"RelativeRotation={LMP['landing']['pitch']}:0:0", "--bool", "bHighBeamOnly=1,CastShadows=0", "--float", spot("landing")]]
    for i, (x, y, z) in enumerate(meta["cabin"]):   # the trawler's dim cabin spot, straight down, no shadows; dark until the plugin follows the interior-light switch (air18)
        o += [["vehicle-donor-component", "--donor", "D:/MTLiveMap/dc_work/cook_shiplights/MTMapAddon/Content/DC/BoaterTown/BP_DC_ShipLightsDonor.uasset", "--donor-component", "QX_DeckLight1", "--name", f"QX_CabinLight{i + 1}"],
              ["set-component-props", "--export", f"QX_CabinLight{i + 1}_GEN_VARIABLE", "--vec", f"RelativeLocation={x}:{y}:{z}", "--rotator", "RelativeRotation=-90:0:0",
               "--float", "OuterConeAngle=80,InnerConeAngle=20,AttenuationRadius=260,Intensity=900,SourceRadius=15,SoftSourceRadius=40", "--bool", "CastShadows=0,bVisible=0"]]
    # passengers (25 Dec, user: planes carry passengers on jobs through the gates): the game's bus job is the vehicle CDO's
    if "chair" in meta: o.append(["set-component-props", "--export", "PassengerSeat2_GEN_VARIABLE", "--enum", "SeatPositionType=EMTSeatPositionType::Chair"])      # the first cabin seat
    # BusComponentClass (vanilla Liliput, a small car, has it: any vehicle with passenger seats can run a bus route) + seats
    for i, (x, y, z) in enumerate(p.get("extra_seats", [])):
        o.append(["vehicle-clone-component", "--from", "PassengerSeat1_GEN_VARIABLE", "--name", f"CabinSeat{i + 1}", "--loc", f"{x},{y},{z}"])
        o.append(["set-component-props", "--export", f"CabinSeat{i + 1}_GEN_VARIABLE", "--enum", "SeatExitType=EMTSeatExitType::StandUp" + (",SeatPositionType=EMTSeatPositionType::Chair" if "chair" in meta else "")])   # cloned before the seats got it; Chair (vanilla: the camper's dinette) = upright, feet on the floor
    o.append(["set-component-props", "--export", f"Default__{p['cls']}_C",   # copy-cdo-prop refuses object references
              "--object", "BusComponentClass=/Game/Cars/Models/Bus/BusComponent.BusComponent_C@BlueprintGeneratedClass"])
    o += panel_ops(p["mount"])
    o += interior_ops(p["tag"], p["paint"], p.get("walk", False))
    o += [op for op in KEEP if op[0] == "copy-cdo-prop"]
    # 28 Dec: the Kuda's own wiper definition came along with the base (it names slots of the Kuda's body): the small plane gets its own (air27/wipers.py), the others none
    o.append(["set-component-props", "--owns", "WiperDefinition", "--object", f"WiperDefinition={WIPERS[0]}@MotorTown.MTWiperDefinition"] if p["craft"] == "cessna" else ["set-component-props", "--owns", "WiperDefinition", "--drop", "WiperDefinition"])
    o.append(["set-component-props", "--owns", "FuelTankCapacityInLiter", "--float", f"FuelTankCapacityInLiter={p['fuel']}"])
    o += [op for op in KEEP if op[0] != "copy-cdo-prop" and not (op[0] == "remove-scs-node" and op[2].startswith(drop_remove or ("\0",)))]
    return o


# every aircraft row carries this one gameplay tag (25 Dec 2026: the CB Radio's aircraft range keys on it)
AIRCRAFT_TAG = {"type": "row_field", "field": "GameplayTags", "value": "+Vehicle.Aircraft"}
veh = []
def factory(key): return next(n for n, e in engines.ENGINES.items() if key in e[3])      # engines.py: the first one listed
for key, p in PLANES.items():
    assets = [f"{D}/{n}" for n, e in sorted(parts.items()) if e["craft"] == p["craft"]] + MATS + PANEL_ASSETS + (WIPERS if p["craft"] == "cessna" else [])
    veh.append({"base": "Kuda_Flatbed_4x2", "new_id": key, "display_name": p["name"], "table": "/Game/DataAsset/Vehicles/Vehicles_Biceps",
                "class_name": p["cls"], "_": "aircraft lab 24 Dec 2026 (dc_work/aircraft/make_config.py)",
                "modifications": [{"type": "row_field", "field": "Cost", "value": p["cost"]},
                                  {"type": "row_field", "field": "NPCSpawnPrabability", "value": 0},
                                  AIRCRAFT_TAG,
                                  {"type": "row_parts", "parts": {"Engine": factory(key)}},
                                  {"type": "ship_assets", "assets": assets},
                                  {"type": "injector_ops", "ops": ops_for(p)}]})
    assert len(p["cls"]) == len("Kuda_Flatbed_4x2"), p["cls"]
# air6 (25 Dec 2026, the user approved the look): OUR helicopter (dc_work/factory/aircraft/heli_medium.py) replaces the Mi-8. It is
# built under the Mi-8's class path (/Game/Cars/Models/Kuda/Helicopter_Mi8Kd): the Mangalia dealer bay 3 (island build) names that
# class, and the lab pak (patch index 1) already overrides Boater Town's copy of it -- so the bay sells ours with no island rebuild.
# Row C0732 (lab table) carries our name; Boater Town's own row C0710 still reads "Mi-8" and points at the same class.
def hp(x, y, z): return round(x * 100), round(-y * 100), round(z * 100)        # heli_medium.py Blender m -> UE cm
HELI = dict(cls="Helicopter_Mi8Kd", name="Heron HM-12 Transport Helicopter", cost=3200000, mass=5600, fuel=2400, craft="heli_medium", tag="HeliM",
    spring=(900000, 60000, 12000),
    seats=seats_of("heli_medium"), extra_seats=extra_of("heli_medium"), seat_yaw={"PassengerSeat2" if i == 2 else f"CabinSeat{i - 2}": q[3] for i, q in enumerate(META["heli_medium"]["seats"]) if i > 1},
    mount=META["heli_medium"]["dash"], walk=True, doors={"SM_HeliM_Ramp": "Ramp", "SM_HeliM_Clam_L": "Clam_L", "SM_HeliM_Clam_R": "Clam_R", "SM_HeliM_Door_R": "SideDoor", "SM_HeliM_Door_L": "SideDoorL", "SM_HeliM_CargoSwitch": "CargoSwitch"},
    sync=[["Ramp", "Clam_L", "Clam_R"]], door_secs={"SideDoor": 2.0, "SideDoorL": 1.6, "CargoSwitch": .3},      # one press: the clamshells swing out while the ramp drops
    spheres={"DriverSeatInteractionSphere": (345, -150, 200), "PassengerSeatInteractionSphere": (140, 150, 200)}, sphere_r=260,
    cockpit=META["heli_medium"]["eye"], arm=(2200, 300),
    paint=[("Body_0", "Paint", (0.95, 0.42, 0.06)), ("Body_1", "Belly", (0.93, 0.93, 0.9)), ("Body_2", "Stripe", (0.13, 0.15, 0.19)), ("Interior_0", "Cabin Trim", (0.66, 0.67, 0.66)),
           ("Interior_1", "Seats", (0.2, 0.32, 0.5)), ("Interior_2", "Seat Backs", (0.16, 0.24, 0.38))])
V = r"D:\MTLiveMap\vanilla_extract\MotorTown\Content"
def axes(p, y, r):   # Unreal's FRotationMatrix: the rows are the turned X, Y, Z axes
    sp, cp, sy, cy, sr, cr = (f(math.radians(v)) for v in (p, y, r) for f in (math.sin, math.cos))
    return [[cp * cy, cp * sy, sp], [sr * sp * cy - cr * sy, sr * sp * sy + cr * cy, -sr * cp], [-(cr * sp * cy + sr * sy), cy * sr - cr * sp * sy, cr * cp]]
def mul(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def rotator(R): return math.degrees(math.atan2(R[0][2], math.hypot(R[0][0], R[0][1]))), math.degrees(math.atan2(R[0][1], R[0][0])), math.degrees(math.atan2(-R[1][2], R[2][2]))
def turn_back(yaw, tilt):   # the holder's axes that leave its tilted socket facing `yaw`, level
    R = mul([list(q) for q in zip(*axes(*tilt))], axes(0, yaw, 0))
    assert all(abs(a - b) < 1e-9 for u, v in zip(mul(axes(*tilt), axes(*rotator(R))), axes(0, yaw, 0)) for a, b in zip(u, v)); return R
def heli_ops():
    p = HELI
    o = ops_for(p, skip=("SM_HeliM_Interior",))   # Kuda's own WinchMount0-2 go (KEEP), ours are WinchHold0/1
    for n, yaw in p["seat_yaw"].items():
        o.append(["set-component-props", "--export", f"{n}_GEN_VARIABLE", "--rotator", f"RelativeRotation=0:{yaw}:0"])
    # exactly three winches (user, 26 Dec): high at the sides by the doors, turned 90 deg outward, and one under the boom's root just past the
    # ramp. One hidden weld-ghost holder per winch, each with ONE cooked CraneN socket (vehicle_mod/build.py CARRIERS; the two drone meshes'
    # Prop_01 is renamed by build_lab.py winch_holders()). A holder turns about its own origin: placed at point - rotate(socket, yaw).
    # air17 (the user: the rear winch is turned slightly wrong): Falcon1's propeller socket is itself tilted (pitch 3.14, roll -8.81), so its holder is turned back by that
    HOLD = (("/Game/Cars/Models/Brutus/Wrecker_CraneArm", (-341.6, 0.0, 209.6), (0, 0, 0)), ("/Game/Vehicles/Drones/Sparrow1/FullSet", (8.1437, -9.4548, 2.1447), (0, 0, 0)), ("/Game/Vehicles/Drones/Falcon1/FullSet", (9.8319, -15.0881, 8.3672), (3.13774, 0, -8.80743)))
    W3 = META["heli_medium"]["winch"]; assert len(W3) == len(HOLD) == 3
    for i, ((mesh, s_, tilt), (x, y, z, yaw)) in enumerate(zip(HOLD, W3)):
        R = turn_back(yaw, tilt); at = [q - sum(s_[k] * R[k][j] for k in range(3)) for j, q in enumerate((x, y, z))]; pi, yw, ro = rotator(R)
        o.append(["vehicle-mesh-component", "--name", f"WinchHold{i}", "--mesh", mesh, "--parent", "Mesh", "--loc", ",".join(f"{q:.2f}" for q in at), "--rot", f"{pi:.4f},{yw:.4f},{ro:.4f}",
                  "--sample", "UnHookLever_GEN_VARIABLE", "--sample-from", V + r"\Cars\Models\Golima\Golima_Semi.uasset", "--weld-ghost", "--hidden"])
    return o
hassets = [f"{D}/{n}" for n, e in sorted(parts.items()) if e["craft"] == "heli_medium"] + MATS + PANEL_ASSETS
veh.append({"base": "Kuda_Flatbed_4x2", "new_id": "C0732_HeliLab", "display_name": HELI["name"], "table": "/Game/DataAsset/Vehicles/Vehicles_Biceps",
            "class_name": HELI["cls"], "_": "air6 25 Dec 2026: our helicopter (heli_medium) under the Mi-8's class path (make_config.py)",
            "modifications": [{"type": "row_field", "field": "Cost", "value": HELI["cost"]},
                              {"type": "row_field", "field": "NPCSpawnPrabability", "value": 0},
                              AIRCRAFT_TAG,
                              # 26 Dec 2026: bus jobs. The licence part's test in the 0.7.21 exe reads the row's bIsBusable; every vanilla bus row has both
                              {"type": "row_field", "field": "bIsBusable", "value": "true"},
                              {"type": "row_parts", "parts": {**{f"Crane{i}": "Winch_Tow_01" for i in range(3)}, "BusLicense": "BusLicense0", "Engine": factory("C0732_HeliLab")}},
                              {"type": "ship_assets", "assets": hassets},
                              {"type": "injector_ops", "ops": heli_ops()}]})
json.dump({"_": "generated by make_config.py -- edit that, not this", "vehicles": veh}, open(os.path.join(HERE, "vehicles_air.json"), "w"), indent=1)
print("wrote vehicles_air.json:", [v["new_id"] for v in veh])
