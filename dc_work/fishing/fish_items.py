"""fish_items.py (20 Dec 2026): the net crane as a shop item -- BoaterTown's own Items table (DataTableFramework style).

    python dc_work/fishing/fish_items.py <mod Content dir>     build /Game/DataAsset/Items/Items_BoaterTown there
    python dc_work/fishing/fish_items.py --rows                print the row (no build)

The row is a copy of vanilla Attachment_Light_08 (Items_AttachmentPart, a plain DataTable: the free-placed vehicle
attachment the ambulances come with), with:
  AttachmentPartActorClass  /Game/DC/BoaterTown/Fishing/BP_BT_NetCrane (the crane actor, built after the user's OK)
  InteractionTargetActorClasses  EVERY boat class (vehicles_boats.json; boat = the Boats plugin's name rule) and nothing
                            else, so it attaches to boats only -- tug, subs, ferries, the big carriers -- never a car
  Cost / MassKg / name / scale range / one per stack.
Adopted in the framework's Items composite (registry.json, done 20 Dec 2026).

The SHOP (21 Dec 2026): a shop's menu is its vendor blueprint's MTVendorComponent.SellItems (the class default; placed
vendors carry no override), NOT RawAssets/ItemSellers_Jeju_World.json. That file is a bake of the level the game ships
for other uses: the tech store shows exactly CBRadio's Vendor_TechStore list (21 vanilla + CB_Handheld) and the garage
MoreAttachments' 771-item Vendor_Garage, while the json lists neither MoreAttachments' items nor anything it alone adds
(the crane, at 24 sellers, never showed). So we also ship /Game/Objects/Item/Vendor/Biker_Female_01 (the "Biker 02"
costume stand, one in the world, shipped by no other installed pak) with the crane appended to its SellItems.
Never ship ItemSellers_Jeju_World.json from our pak.
"""
import copy, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MT = r"D:\MT\MoreTuning"
sys.path.insert(0, os.path.join(MT, "Rebase"))

KEY = "Attachment_BT_NetCrane"
PACKAGE = "/Game/DataAsset/Items/Items_BoaterTown"
ACTOR = "/Game/DC/BoaterTown/Fishing/BP_BT_NetCrane"
ICON = "/Game/DC/BoaterTown/Fishing/T_BT_NetCraneIcon"   # AL: our own icon (icon_netcrane.py, vanilla item-icon style)
HELD_MESH = "/Game/Objects/Mission/Delivery/Mesh/Crate_Plastic_01"   # vanilla: the crane comes as a kit in a crate
NAME = "Fishing Net Crane"
COST, MASS = 18000, 450.0
SCALE = (0.8, 1.6)                 # a bigger hull may take it bigger: the plugin reads the tip socket, not a fixed reach
BOAT = re.compile(r"tugboat|ferry|boat_|ship_|containership|sub_", re.I)   # boats.ini [Boats] Vehicles + the subs
TEXT = "UAssetAPI.PropertyTypes.Objects.TextPropertyData"
# 22 Dec 2026 (0.7.21): donor table and vendor come from the 0.7.21 extract, not pipeline.VANILLA (still 0.7.20 exports):
# MTItemRow gained bUseAdoptionText and MTVendorComponent MotorpediaDiscoveryGuid, so a 0.7.20 file read with the 0.7.21
# mappings mis-parses. The Boater Town suits (dc_work/suits/suits.py) ride in the same table and on this stand; they also have
# their own dive shops at Dasa and Hallim (suits.py, bp_registry DiveShop).
V721 = os.path.join(ROOT, "vanilla_extract", "MotorTown", "Content")
sys.path.insert(0, os.path.join(ROOT, "dc_work", "suits"))
import suits


def boat_classes():
    d = json.load(open(os.path.join(ROOT, "vehicles_boats.json"), encoding="utf-8"))
    out = []
    for v in d["vehicles"]:
        c = v.get("class_name", "")
        if BOAT.search(c):
            out.append((f"/Game/Cars/Models/{v['base'].split('_')[0]}/{c}", f"{c}_C"))
    return out


def prop(row, name):
    return next(p for p in row["Value"] if p["Name"] == name)


def set_soft(p, package, asset):
    a = p["Value"]["AssetPath"]
    a["PackageName"], a["AssetName"] = package, asset


def literal(node, text):
    if isinstance(node, dict):
        if node.get("$type", "").startswith(TEXT):
            node.update(HistoryType="None", Namespace=None, Value=None, TableId=None, Flags=0, CultureInvariantString=text)
        for v in node.values():
            literal(v, text)
    elif isinstance(node, list):
        for v in node:
            literal(v, text)


# AP (user GO on proposal item 3): three nets at the vendor. (key, name, actor, cost, mass, scale range, icon, boats)
# Boats by class-name pattern: the big crane fits the trawler and the big ships, the roll net the fishing boat and the
# other small boats, the small crane every boat (as before).
BIG = re.compile(r"Trawler|Ship_|Ferry|SuperYacht|Tugboat", re.I)
SMALL = re.compile(r"Boat_Fisher|Boat_Tender|Boat_Speedy|Tugboat", re.I)
ITEMS = [(KEY, NAME, ACTOR, COST, MASS, SCALE, ICON, None),
         # 23 Dec c: the blueprint carries its own x2.5 now (fish_bp.py BIG_SCALE), so the item places it at x1
         ("Attachment_BT_NetCraneBig", "Big Trawler Net Crane", "/Game/DC/BoaterTown/Fishing/BP_BT_NetCraneBig", 140000, 2800.0,
          (1.0, 1.0), "/Game/DC/BoaterTown/Fishing/T_BT_NetCraneBigIcon", BIG),
         ("Attachment_BT_RollNet", "Roll Net", "/Game/DC/BoaterTown/Fishing/BP_BT_RollNet", 35000, 600.0,
          (0.8, 1.3), "/Game/DC/BoaterTown/Fishing/T_BT_RollNetIcon", SMALL)]
# 23 Dec c: the deck gear (dc_work/anchor, /Game/DC/BoaterTown/DeckGear). Every anchor size fits every surface boat: the
# anchor's own mass (anchor.hpp MassS/M/L) decides what a boat can carry -- a ship's anchor on a tender sinks it (the user's
# rule), a dinghy anchor cannot hold a ship (it drags). (MassKg: the carried item only, below.)
GEAR = "/Game/DC/BoaterTown/DeckGear"
SURFACE = re.compile(r"^(?!Sub_)")
# 24 Dec 2026 (anchor r2, the user): the carried item is light; once fitted the plugin applies the real weight
# (boats.ini [AttachMass], anchor.hpp)
ITEMS += [("Attachment_BT_AnchorS", "Anchor Winch (small)", f"{GEAR}/BP_BT_AnchorS", 9000, 8.0, (0.8, 1.5), f"{GEAR}/T_BT_AnchorSIcon", SURFACE),
          ("Attachment_BT_AnchorM", "Anchor Windlass", f"{GEAR}/BP_BT_AnchorM", 48000, 20.0, (0.8, 1.5), f"{GEAR}/T_BT_AnchorMIcon", SURFACE),
          ("Attachment_BT_AnchorL", "Ship Anchor Windlass", f"{GEAR}/BP_BT_AnchorL", 260000, 35.0, (0.8, 1.5), f"{GEAR}/T_BT_AnchorLIcon", SURFACE),
          ("Attachment_BT_DiveCompressor", "Dive Air Compressor", f"{GEAR}/BP_BT_DiveCompressor", 24000, 15.0, (0.8, 1.2),
           f"{GEAR}/T_BT_DiveCompressorIcon", SURFACE),
          ("Attachment_BT_DeckControl", "Deck Control Unit", f"{GEAR}/BP_BT_DeckControl", 6000, 5.0, (0.8, 1.3), f"{GEAR}/T_BT_DeckControlIcon", None)]


# 26 Dec 2026 (user): the boats' round radar as an attachment (dc_work/factory/radar/radar_unit.py, drawn by sub_dash.hpp).
# Look approved by the user 26 Dec 2026. After a change here: this script, then the boats build (fish_stage.py and suits.py follow).
RADAR_ON = True
RADAR = "Attachment_BT_Radar"
ANY_VEHICLE = "any"      # keeps the vanilla row's target, MTVehicle: boats, cars and trucks
if RADAR_ON:
    ITEMS += [(RADAR, "Radar", f"{GEAR}/BP_BT_Radar", 7500, 3.5, (0.5, 1.5), f"{GEAR}/T_BT_RadarIcon", ANY_VEHICLE)]
# 29 Dec 2026 (user): the Weather Radar, an outside unit whose window is the weather map (dc_work/weather_radar, mt_loader/plugins/radar_host.hpp)
WX, WXD = "Attachment_BT_WeatherRadar", "/Game/DC/BoaterTown/Radar"
ITEMS += [(WX, "Weather Radar", f"{WXD}/BP_BT_WeatherRadar", 14000, 14.0, (0.5, 2.0), f"{WXD}/T_BT_WeatherRadarIcon", ANY_VEHICLE)]
# 29 Dec 2026 (user): the Map Screen, the game's own map with the vehicle you use on it (dc_work/map_screen, mt_loader/plugins/map_page.hpp)
MS, MSD = "Attachment_BT_MapScreen", "/Game/DC/BoaterTown/MapScreen"
sys.path.append(ROOT); import mt_paths
MAP_ON = os.path.exists(os.path.join(str(mt_paths.COOKED_CONTENT), "DC", "BoaterTown", "MapScreen", "SM_BT_MapScreen.uasset"))      # on by itself once its meshes are cooked (map_screen/build_pak.sh), so a build before that ships no empty item
if MAP_ON: ITEMS += [(MS, "Map Screen", f"{MSD}/BP_BT_MapScreen", 6500, 3.0, (0.5, 2.0), f"{MSD}/T_BT_MapScreenIcon", ANY_VEHICLE)]


# 23 Dec 2026 (user: the small and the big crane showed the same preview -- every row carried the vanilla crate): each item
# its own preview / held model (preview_meshes.py -> w_import_previews.py), shrunk to a ~1.1 m model of itself in the hand.
PREVIEW = {KEY: ("/Game/DC/BoaterTown/Fishing/SM_BT_NetCranePreview", 0.3),
           "Attachment_BT_NetCraneBig": ("/Game/DC/BoaterTown/Fishing/SM_BT_NetCraneBigPreview", 0.3),
           "Attachment_BT_RollNet": ("/Game/DC/BoaterTown/Fishing/SM_BT_RollNetPreview", 0.6),
           # the deck gear: its own mesh, shrunk to ~1 m in the hand
           "Attachment_BT_AnchorS": (f"{GEAR}/SM_BT_AnchorWinchS", 1.0), "Attachment_BT_AnchorM": (f"{GEAR}/SM_BT_AnchorWinchM", 0.7),
           "Attachment_BT_AnchorL": (f"{GEAR}/SM_BT_AnchorWinchL", 0.4), "Attachment_BT_DiveCompressor": (f"{GEAR}/SM_BT_DiveCompressor", 1.0),
           "Attachment_BT_DeckControl": (f"{GEAR}/SM_BT_DeckControl", 0.8), RADAR: (f"{GEAR}/SM_BT_RadarUnit", 1.0), WX: (f"{WXD}/SM_BT_WeatherRadar", 0.9), MS: (f"{MSD}/SM_BT_MapScreen", 1.0)}


# 28 Dec 2026: factory-fitted only, in no shop: the police car's pillar search lamp (dc_work/cars_hood/searchlight.py), vanilla Light_02's row with our actor
CAR_ITEMS = [("Attachment_BT_Searchlight", "Attachment_Light_02", "Search Lamp", "/Game/DC/BoaterTown/CarSearchlt/BTLamp02"),
             ("Attachment_BT_PoliceLightRed", "Attachment_Light_11", "Light Bar Red", "/Game/DC/BoaterTown/CarSearchlt/BTPoliceLightRed"),      # 29 Dec: what its roof bar throws (dc_work/cars_hood/policelight.py)
             ("Attachment_BT_PoliceLightBlue", "Attachment_Light_11", "Light Bar Blue", "/Game/DC/BoaterTown/CarSearchlt/BTPoliceLightBlu")]


def car_row(table, key, donor_key, name, actor):
    row = copy.deepcopy(next(r for r in table["Exports"][0]["Table"]["Data"] if r["Name"] == donor_key)); row["Name"] = key
    for f in ("ItemName", "ItemNameAndNumber", "ItemNameTexts"): literal(prop(row, f), name)
    set_soft(prop(row, "AttachmentPartActorClass"), actor, actor.rsplit("/", 1)[1] + "_C"); return row


def make_row(donor_row, spec=None):
    key, name, actor, cost, mass, scale, icon, fits = spec or ITEMS[0]
    row = copy.deepcopy(donor_row)
    row["Name"] = key
    # 21 Dec: every name field, not only ItemNameTexts -- ItemName (a StringTableEntry "Light" from the donor) and
    # ItemNameAndNumber still showed the donor's name. MTItemRow has no description field (UHT MTItemRow.h: ItemName is
    # its only FText), so there is no description to write.
    for f in ("ItemName", "ItemNameAndNumber", "ItemNameTexts"):
        literal(prop(row, f), name)
    prop(row, "Cost")["Value"] = cost
    prop(row, "MassKg")["Value"] = mass
    prop(row, "MaxStack")["Value"] = 1
    prop(row, "bTrashByInteraction")["Value"] = False
    prop(row, "AttachmentScaleMin")["Value"], prop(row, "AttachmentScaleMax")["Value"] = scale
    set_soft(prop(row, "AttachmentPartActorClass"), actor, actor.rsplit("/", 1)[1] + "_C")
    set_soft(prop(row, "IconTexture"), icon, icon.rsplit("/", 1)[1])
    held, k = PREVIEW.get(key, (HELD_MESH, 1.0))
    set_soft(prop(row, "StaticMesh"), held, held.rsplit("/", 1)[1])   # the shop's preview and what the player carries
    prop(row, "StaticMeshScale")["Value"][0]["Value"].update(X=k, Y=k, Z=k)
    targets = prop(row, "InteractionTargetActorClasses")["Value"]
    if fits == ANY_VEHICLE:
        assert [x["Value"]["AssetPath"]["AssetName"] for x in targets] == ["MTVehicle"], targets
        return row
    tpl = targets[0]
    targets.clear()
    for i, (pkg, cls) in enumerate([b for b in boat_classes() if not fits or fits.search(b[1])]):
        t = copy.deepcopy(tpl); t["Name"] = str(i); set_soft(t, pkg, cls); targets.append(t)
    assert targets, key
    return row


def donor(work):
    from pipeline import to_json  # MoreTuning's UAssetAPI wrappers
    src = os.path.join(V721, "DataAsset", "Items", "Items_AttachmentPart.uasset")
    out = os.path.join(work, "Items_AttachmentPart.vanilla.json")
    to_json(src, out)
    t = json.load(open(out, encoding="utf-8"))
    return t, next(r for r in t["Exports"][0]["Table"]["Data"] if r["Name"] == "Attachment_Light_08")


VENDOR = "Objects/Item/Vendor/Biker_Female_01"   # the Biker 02 stand: vanilla sells Costume_Biker_02 there


def vendor(work, dest):
    """UNUSED since 24 Dec 2026 (the Biker 02 stand is vanilla again). Vanilla Biker_Female_01 with KEY appended to its MTVendorComponent template's SellItems, written under dest."""
    from pipeline import to_json, from_json
    j = os.path.join(work, "Biker_Female_01.json")
    t = json.load(open(to_json(os.path.join(V721, VENDOR + ".uasset"), j), encoding="utf-8"))
    comp = next(e for e in t["Exports"] if e["ObjectName"] == "MTVendor_GEN_VARIABLE")
    items = next(p for p in comp["Data"] if p["Name"] == "SellItems")["Value"]
    for key in [k for k, *_ in ITEMS] + suits.ITEM_KEYS:   # the nets and the 20 dive suits (user, 22 Dec 2026)
        if key not in [i["Value"] for i in items]:
            n = copy.deepcopy(items[-1]); n["Name"] = str(len(items)); n["Value"] = key; items.append(n)
        if key not in t["NameMap"]:
            t["NameMap"].append(key)   # every key ends in a letter, so it is a plain FName (no _<n> number split)
    json.dump(t, open(j, "w", encoding="utf-8"), indent=1)
    out = os.path.join(dest, VENDOR + ".uasset")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    from_json(j, out)
    # read it back: the stand must list both its own costume and the crane
    back = json.load(open(to_json(out, j + ".check.json"), encoding="utf-8"))
    sold = [i["Value"] for e in back["Exports"] if e["ObjectName"] == "MTVendor_GEN_VARIABLE"
            for p in e["Data"] if p["Name"] == "SellItems" for i in p["Value"]]
    assert sold == ["Costume_Biker_02"] + [k for k, *_ in ITEMS] + suits.ITEM_KEYS, sold
    print(f"  {VENDOR}: sells {sold}")


def self_test():
    cls = boat_classes()
    assert cls and all(c.endswith("_C") for _, c in cls), cls
    assert not any("Helicopter" in c for _, c in cls), "the helicopter is not a boat"
    assert any("Sub_" in c for _, c in cls) and any("Tugboat" in c for _, c in cls), cls
    print(f"fish items self-test ok: {len(cls)} boat classes")


if __name__ == "__main__":
    self_test()
    work = os.path.join(HERE, "work"); os.makedirs(work, exist_ok=True)
    table, d = donor(work)
    rows = [make_row(d, spec) for spec in ITEMS] + [car_row(table, *c) for c in CAR_ITEMS]
    from pipeline import to_json
    rows += suits.item_rows(json.load(open(to_json(os.path.join(V721, "DataAsset", "Items", "Items_Etc.uasset"),
                                                   os.path.join(work, "Items_Etc.721.json")), encoding="utf-8")))
    if sys.argv[1:] == ["--rows"]:
        print(json.dumps({k: ["MTVehicle"] if f == ANY_VEHICLE else [c for _, c in boat_classes() if not f or f.search(c)] for k, _, _, _, _, _, _, f in ITEMS}, indent=1)); sys.exit(0)
    import importlib.util
    spec = importlib.util.spec_from_file_location("channels", os.path.join(MT, "Rebase", "channels.py"))
    channels = importlib.util.module_from_spec(spec); spec.loader.exec_module(channels)
    t = channels.framework.make_table(table, PACKAGE, rows)
    cls = t["Imports"][-t["Exports"][0]["ClassIndex"] - 1]["ObjectName"]
    assert cls == "DataTable", cls
    channels.ship(t, PACKAGE, sys.argv[1], "BoaterTown")
    # 24 Dec 2026 (user): the Biker 02 stand is VANILLA again (its costume only) -- vendor() is no longer shipped. The gear sells
    # at our own shops: dive shops (suits + compressor) and boat shops (nets, anchors, deck control), dc_work/suits/suits.py.
    stale = os.path.join(sys.argv[1], VENDOR)
    for ext in (".uasset", ".uexp"):
        if os.path.exists(stale + ext): os.remove(stale + ext); print(f"  removed the old Biker 02 stand {stale + ext}")
