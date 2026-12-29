"""electric_items.py (26 Dec 2026): the spares' rows, their hand actors and the shopkeeper, into lab/ElectricianLab_P.
    python -X utf8 dc_work/electrician/electric_items.py        then: tools/repak.exe pack (build_pak.sh does all of it)
The recipe is dc_work/explore/explore_items.py's (proven in game), read with our names in place of Explore's.
-> /Game/DataAsset/Items/Items_Electrician   (a plain DataTable: the DataTable Framework must list this path)
"""
import copy, importlib.util, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EX = os.path.join(HERE, "..", "explore", "explore_items.py")
src = open(EX, encoding="utf-8").read().split('if __name__ == "__main__":')[0]
for a, b in (("/Game/DC/Explore/Merchant/ExplorerStand01", "/Game/DC/Electrician/Shop/ElectricStand01"), ("ExplorerStand01_C", "ElectricStand01_C"), ("/Game/DC/Explore", "/Game/DC/Electrician"),
             ("T_EX_Icon_", "T_EL_Icon_"), ("IT_EX_", "IT_EL_"), ("SM_EX_", "SM_EL_"), ("ExploreLab_P", "ElectricianLab_P")):
    assert a in src, a; src = src.replace(a, b)
a = '"lab", "ElectricianLab_P"'; assert a in src; src = src.replace(a, f'"{os.environ.get("EL_LAB", "lab")}", "ElectricianLab_P"')   # EL_LAB=<folder>: a new staging folder
X = {"__file__": os.path.join(HERE, "electric_items.py"), "__name__": "electric_recipe"}; exec(compile(src, EX, "exec"), X)
suits, PKG = X["suits"], "/Game/DataAsset/Items/Items_Electrician"
SPARES = [("EL_Fuse", "Spare Fuse", 120, "Fuse"), ("EL_Relay", "Spare Relay", 280, "Relay"), ("EL_Transistor", "Spare Transistor", 220, "Transistor")]


def main():
    etc, _, _, _ = X["load_rows"]()
    from pipeline import to_json
    import json
    items = json.load(open(to_json(os.path.join(suits.V721, "DataAsset", "Items", "Items.uasset"), os.path.join(HERE, "work", "Items.721.json")), encoding="utf-8"))
    flare = next(r for r in suits.rows_of(items) if r["Name"] == "Flare_01"); rows = []
    for key, name, cost, mesh in SPARES:                                # the flare's row stacks in one slot and sits in the hand
        r = copy.deepcopy(flare); r["Name"] = key; suits.prop(r, "Cost")["Value"] = cost; X["own_look"](r, mesh)
        for k in ("ItemName", "ItemNameAndNumber", "ItemNameTexts"): suits.literal(suits.prop(r, k), name)
        rows.append(r)
    assert not suits.hard_refs(rows) and all(r["Name"][-1].isalpha() for r in rows)
    print({p["Name"]: p["Value"] for p in rows[0]["Value"] if "tack" in p["Name"] or p["Name"] == "ItemType"})
    spec = importlib.util.spec_from_file_location("channels", os.path.join(suits.MT, "Rebase", "channels.py")); ch = importlib.util.module_from_spec(spec); spec.loader.exec_module(ch)
    t = ch.framework.make_table(etc, PKG, rows); assert t["Imports"][-t["Exports"][0]["ClassIndex"] - 1]["ObjectName"] == "DataTable"
    ch.ship(t, PKG, X["LAB"], "Electrician")
    for s in SPARES: X["hand_actor"](s[3])
    X["STOCK"][:] = [s[0] for s in SPARES]; X["merchant"]()


main()
