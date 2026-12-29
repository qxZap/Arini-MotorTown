"""fish_bp.py (20 Dec 2026): the fishing blueprints, built from vanilla cooked assets (no editor graph needed).

    python dc_work/fishing/fish_bp.py <out Content dir>     e.g. dc_work/fishing/stage/Content

  BP_BT_NetCrane          from vanilla /Game/Objects/VehicleAttachment/LED_Strip_1m (a graph-less attachment with its own
                          MTInteractable + MTLightControl): renamed; InteractionParams = [ToggleLight "Fishing net: out /
                          in / release catch"]; components Base -> Slew -> S1 -> S2 -> S3 -> Wire, Hook, Bag (the
                          plugin poses Slew/S1/S2/S3 by name); the LED meshes and the RectLight removed.
  BP_BT_GiantShark        as the sacks below, without bCanPickup: winch, crane or forklift only (26 Dec 2026).
  BP_BT_FishSack_<Region> from vanilla /Game/Objects/Mission/Delivery/MilitarySupplyBox_Empty (the cargo actor the treasure
                          items copy): renamed, its mesh import pointed at SM_BT_FishSack_<Region>.
Offsets (cm, UE axes) are fish_models.py's: slew ring 100, hinge 25 above it, sections 220 / -200, the hook 90 to the side
of S3's tip block, 136 up its length (the tip sheave at 171 less the 35 cm the block hangs), the folded net under it.
"""
import json, os, subprocess, sys, tempfile, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import mt_paths
TOOL = os.path.join(str(mt_paths.TOOLS_DIR), "UAssetGUI.exe")
INJ = os.path.join(ROOT, "MTBPInjector", "bin", "Release", "net8.0", "MTBPInjector.exe")
MAP, TAG = str(mt_paths.MAPPINGS), mt_paths.MAPPINGS_TAG
AES = mt_paths.MT_AES_KEY
GAME_PAK = os.path.join(str(mt_paths.GAME_PAKDIR), "MotorTown-Windows.pak")
DIR = "/Game/DC/BoaterTown/Fishing"
REGIONS = ("Coastal", "Reef", "Deep")
TEXT = "UAssetAPI.PropertyTypes.Objects.TextPropertyData"


def vanilla(rel, td):
    """the cooked vanilla asset (uasset + uexp) out of the game pak -> its path in td"""
    out = os.path.join(td, os.path.basename(rel))
    for ext in (".uasset", ".uexp"):
        data = subprocess.run([str(mt_paths.REPAK), "--aes-key", AES, "get", GAME_PAK, f"MotorTown/Content/{rel}{ext}"],
                              capture_output=True, check=True).stdout
        open(out + ext, "wb").write(data)
    return out + ".uasset"


def to_json(src, dst):
    subprocess.run([TOOL, "tojson", src, dst, "VER_UE5_5", TAG], check=True, capture_output=True)
    return open(dst, encoding="utf-8").read()


def from_json(text, dst, td):
    j = os.path.join(td, os.path.basename(dst) + ".json")
    open(j, "w", encoding="utf-8").write(text)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    subprocess.run([TOOL, "fromjson", j, dst, TAG], check=True, capture_output=True)
    assert os.path.exists(dst[:-7] + ".uexp"), dst


def swap(text, pairs):
    for a, b in pairs:
        assert f'"{a}"' in text, a
        text = text.replace(f'"{a}"', f'"{b}"')
    return text


def guid(s):
    h = hashlib.sha1(("MTLiveMap-Fishing|" + s).encode()).hexdigest().upper()
    return "{%s-%s-%s-%s-%s}" % (h[:8], h[8:12], h[12:16], h[16:20], h[20:32])


def literal(node, text):
    node.update(HistoryType="Base", Namespace="", Value=text, CultureInvariantString=text, Flags=0)


ARM = [("Base", "Scene", "SM_BT_NetCraneBase", "0,0,0", False),
       ("Slew", "Base", "SM_BT_NetCraneSlew", "0,0,100", False),
       ("S1", "Slew", "SM_BT_NetCraneS1", "0,0,25", False),
       ("S2", "S1", "SM_BT_NetCraneS2", "0,0,220", False),
       ("S3", "S2", "SM_BT_NetCraneS3", "0,0,-200", False),
       ("Wire", "S3", "SM_BT_HoistWire", "0,90,171", True),    # the whip line: tip sheave -> hook block
       ("Hook", "S3", "SM_BT_NetHook", "0,90,136", True),
       ("Bag", "S3", "SM_BT_NetBagStowed", "0,90,56", True),
       ("Gauge", "Base", "SM_BT_GaugeNeedle", "0,-31,75", True)]   # the load gauge's needle (plugin turns it: roll -135..135)
# AP: the Roll Net -- the drum frame takes the interaction, the wound net is "Bag", the needle sits on the drum's post
ROLL = [("Base", "Scene", "SM_BT_RollNetDrum", "0,0,0", False),
        ("Bag", "Base", "SM_BT_RollNetWrap", "0,0,0", True),
        ("Gauge", "Base", "SM_BT_GaugeNeedle", "74,-10,140", True)]
# (BP name, components, interaction label). The big crane is the same arm; the plugin and the item make it x2.5 (net x4).
# 23 Dec 2026: the net is worked from the boat's control list (driver seat, fishing.hpp levers); the attachment's own
# ToggleLight entry does nothing any more, so its label points there.
# 23 Dec b: the controls moved to the boat's "Deck Controls" panel (fishing.hpp); the big crane has its own red-orange arm
# meshes (w_crane_mats.py *Big copies), which is also what the shop previews (it shows the attachment actor).
# 23 Dec c: the big crane has its OWN arm meshes (crane_big.py: heavier sections, twin rams, gusseted pedestal; its gauge on a
# longer bracket at y -42) and its Base component is x2.5 (BIG_SCALE) in the blueprint, so the shop shows it big;
# fishing.hpp reads that scale (geoOf) and keeps the actor at x1. The attachments' own interaction now opens their controls
# in the plugin's on-screen deck controls (deck_ui.hpp), so the labels say so.
_BIG = {"SM_BT_NetCraneBase", "SM_BT_NetCraneSlew", "SM_BT_NetCraneS1", "SM_BT_NetCraneS2", "SM_BT_NetCraneS3"}
ARM_BIG = [(n, p, m + "Big" if m in _BIG else m, "0,-42,75" if n == "Gauge" else l, c) for n, p, m, l, c in ARM]
BIG_SCALE = 2.5
KINDS = [("BP_BT_NetCrane", ARM, "Net crane: controls"),
         ("BP_BT_NetCraneBig", ARM_BIG, "Trawl net crane: controls"),
         ("BP_BT_RollNet", ROLL, "Roll net: controls")]
# the deck gear (dc_work/anchor/deck_models.py meshes, /Game/DC/BoaterTown/DeckGear): one component each
GEAR = "/Game/DC/BoaterTown/DeckGear"
GEAR_KINDS = [("BP_BT_AnchorS", [("Base", "Scene", "SM_BT_AnchorWinchS", "0,0,0", False)], "Anchor: controls"),
              ("BP_BT_AnchorM", [("Base", "Scene", "SM_BT_AnchorWinchM", "0,0,0", False)], "Anchor: controls"),
              ("BP_BT_AnchorL", [("Base", "Scene", "SM_BT_AnchorWinchL", "0,0,0", False)], "Anchor: controls"),
              ("BP_BT_DiveCompressor", [("Base", "Scene", "SM_BT_DiveCompressor", "0,0,0", False)], "Dive air compressor: controls"),
              ("BP_BT_DeckControl", [("Base", "Scene", "SM_BT_DeckControl", "0,0,0", False)], "Deck controls: open")]


def crane(out, td, bp="BP_BT_NetCrane", chain=ARM, label0="Fishing net: out / in / release catch", folder=DIR, base_scale=1.0):
    src = vanilla("Objects/VehicleAttachment/LED_Strip_1m", td)
    t = to_json(src, os.path.join(td, "led.json"))
    t = swap(t, [("/Game/Objects/VehicleAttachment/LED_Strip_1m", f"{folder}/{bp}"),   # 23 Dec b: was BP_BT_NetCrane for all three
                 ("Default__LED_Strip_1m_C", f"Default__{bp}_C"), ("LED_Strip_1m_C", f"{bp}_C")])
    j = json.loads(t)
    j["PackageGuid"] = guid(bp)
    inter = next(e for e in j["Exports"] if e["ObjectName"] == "MTInteractable_GEN_VARIABLE")
    ip = next(p for p in inter["Data"] if p["Name"] == "InteractionParams")
    kinds = [next(q["Value"] for q in p["Value"] if q["Name"] == "InteractionType") for p in ip["Value"]]
    assert kinds == ["ToggleLight", "ChangeLightMode", "ChangeLightColor"], kinds   # the LED strip's own three
    # both entries are ToggleLight (no UI: the colour entry opened the game's colour picker, 21 Dec 2026). The plugin reads
    # each flip of Net_bLightOn as one press and decides by the net's state: deploy, haul, or drop the sack.
    # ONE entry (deploy AC, 21 Dec): with two the game opens a choice list on the first press ("the first press does
    # nothing"), and both flipped the same switch anyway, so "Drop cargo" while fishing hauled the net in. The plugin
    # tells the player on screen what each press did.
    ip["Value"] = [ip["Value"][0]]
    for i, (p, label) in enumerate(zip(ip["Value"], (label0,))):
        p["Name"] = str(i)
        for q in p["Value"]:
            if q["Name"] == "CustomName": literal(q, label)
    dst = os.path.join(out, *folder[len("/Game/"):].split("/"), bp + ".uasset")
    from_json(json.dumps(j), dst, td)
    # the arm: each component the child of the last (SCS ChildNodes), modelled on LED1 (QueryOnly: the interaction hits).
    # AH (user had to click several times): the whole arm takes the interaction now, not only the base plate
    for name, parent, mesh, loc, nocoll in chain:
        args = [INJ, "vehicle-mesh-component", "--uasset", dst, "--mappings", MAP, "--name", name,
                "--mesh", f"{folder}/{mesh}", "--parent-node", parent, "--loc", loc, "--sample", "LED1_GEN_VARIABLE"]
        if nocoll: args.append("--no-collision")
        r = subprocess.run(args, capture_output=True, text=True)
        assert r.returncode == 0, (name, r.stdout, r.stderr)
        if not nocoll:   # 23 Dec 2026 (user: "the crane can be walked through"): LED1, the sample, ignores Pawn and Camera
            r = subprocess.run([INJ, "set-collision", "--uasset", dst, "--mappings", MAP, "--export", f"{name}_GEN_VARIABLE",
                                "--responses", "Pawn=Block,Camera=Block"], capture_output=True, text=True)
            assert r.returncode == 0, (name, "set-collision", r.stdout, r.stderr)
    if base_scale != 1.0:   # 23 Dec c: the big crane's built-in size (the shop shows the actor at x1)
        r = subprocess.run([INJ, "set-component-props", "--uasset", dst, "--mappings", MAP, "--export", "Base_GEN_VARIABLE",
                            "--vec", f"RelativeScale3D={base_scale}:{base_scale}:{base_scale}"], capture_output=True, text=True)
        assert r.returncode == 0, ("Base scale", r.stdout, r.stderr)
    for gone in ("LED1", "LED3", "RectLight"):
        r = subprocess.run([INJ, "remove-scs-node", "--uasset", dst, "--mappings", MAP, "--name", gone], capture_output=True, text=True)
        assert r.returncode == 0, (gone, r.stdout, r.stderr)
    back = json.loads(to_json(dst, os.path.join(td, "crane_back.json")))
    assert not any("RawExport" in e["$type"] for e in back["Exports"]), f"{bp} reads back raw"
    have = {p["Value"] for e in back["Exports"] if e["ObjectName"].startswith("SCS_Node")
            for p in e["Data"] if p["Name"] == "InternalVariableName"}
    assert {n for n, *_ in chain} | {"MTInteractable", "MTLightControl"} <= have, have
    assert not {"LED1", "LED3", "RectLight"} & {p["Value"] for e in back["Exports"] if e["ObjectName"] == "SimpleConstructionScript_0"
                                                 for p in e["Data"] if isinstance(p.get("Value"), str)}
    print(f"  {bp}: {sorted(have)}")


def sacks(out, td):
    src = vanilla("Objects/Mission/Delivery/MilitarySupplyBox_Empty", td)
    tpl = to_json(src, os.path.join(td, "box.json"))
    for n, mesh in [(f"BP_BT_FishSack_{r}", f"SM_BT_FishSack_{r}") for r in REGIONS] + [("BP_BT_GiantShark", "SM_BT_GiantShark")]:
        t = swap(tpl, [("/Game/Objects/Mission/Delivery/MilitarySupplyBox_Empty", f"{DIR}/{n}"),
                       ("Default__MilitarySupplyBox_Empty_C", f"Default__{n}_C"), ("MilitarySupplyBox_Empty_C", f"{n}_C"),
                       ("/Game/Objects/Mission/Delivery/Mesh/Crate_Plastic_01", f"{DIR}/{mesh}"),
                       ("Crate_Plastic_01", mesh)])
        j = json.loads(t); j["PackageGuid"] = guid(n)
        if n == "BP_BT_GiantShark":   # MTCargo's own default is false: nobody lifts three tonnes by hand
            cdo = next(e for e in j["Exports"] if e["ObjectName"].startswith("Default__"))
            was = len(cdo["Data"]); cdo["Data"] = [q for q in cdo["Data"] if q["Name"] != "bCanPickup"]
            assert len(cdo["Data"]) == was - 1
        dst = os.path.join(out, "DC", "BoaterTown", "Fishing", n + ".uasset")
        from_json(json.dumps(j), dst, td)
        back = json.loads(to_json(dst, os.path.join(td, n + "_back.json")))
        assert not any("RawExport" in e["$type"] for e in back["Exports"]), n
        print(f"  {n}: mesh {mesh}")


def radar(out, td, n="BP_BT_Radar", mesh="SM_BT_RadarUnit", folder=GEAR):
    """BP_BT_Radar (26 Dec 2026) from vanilla Plate_TestDriver, the attachment that is one mesh and nothing else (no switch)."""
    v = "Plate_TestDriver"
    t = swap(to_json(vanilla(f"Objects/VehicleAttachment/{v}", td), os.path.join(td, "plate.json")),
             [(f"/Game/Objects/VehicleAttachment/{v}", f"{folder}/{n}"), (f"Default__{v}_C", f"Default__{n}_C"), (f"{v}_C", f"{n}_C"),
              (f"/Game/Objects/VehicleAttachment/Meshes/{v}", f"{folder}/{mesh}"), (f"{v}_GEN_VARIABLE", f"{mesh}_GEN_VARIABLE"),
              (v, mesh)])
    assert v not in t.replace(f'"FolderName": "/Game/Objects/VehicleAttachment/{v}"', ""), "a name was missed"
    j = json.loads(t); j["PackageGuid"] = guid(n)
    dst = os.path.join(out, *folder[6:].split("/"), n + ".uasset")
    from_json(json.dumps(j), dst, td)
    back = json.loads(to_json(dst, os.path.join(td, n + "_back.json")))
    assert not any("RawExport" in e["$type"] for e in back["Exports"]), n
    assert any(i["ObjectName"] == mesh and i["ClassName"] == "StaticMesh" for i in back["Imports"])
    print(f"  {n}: mesh {mesh}")


if __name__ == "__main__":
    out = sys.argv[1]
    with tempfile.TemporaryDirectory() as td:
        for bp, chain, label in KINDS: crane(out, td, bp, chain, label, base_scale=BIG_SCALE if bp == "BP_BT_NetCraneBig" else 1.0)
        for bp, chain, label in GEAR_KINDS: crane(out, td, bp, chain, label, folder=GEAR)
        radar(out, td); radar(out, td, "BP_BT_WeatherRadar", "SM_BT_WeatherRadar", "/Game/DC/BoaterTown/Radar")
        if __import__("fish_items").MAP_ON: radar(out, td, "BP_BT_MapScreen", "SM_BT_MapScreen", "/Game/DC/BoaterTown/MapScreen")
        sacks(out, td)
