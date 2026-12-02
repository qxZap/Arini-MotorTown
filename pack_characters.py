#!/usr/bin/env python3
"""PackCharacters: Synty characters the game already ships, made playable.

    python pack_characters.py        build CharacterBodyParts_PackChars into PackCharacters_P
    python pack_characters.py demo   self-check

Motor Town cooks far more Synty characters than it offers: Street Racer, Construction and the
Polygon Town families sit under /Game/Characters/Models/Meshes/ on the player skeleton
(/Game/Characters/Models/Skeletons/SK_MTCharacter) with their materials, but only 19 City/Town
meshes have a FullBody row. This adds a row per remaining one -- each a clone of vanilla row 5
(the Biker) pointing at the existing mesh -- so the pak ships ONE table and no assets.
Registered with DataTableFramework (CharacterBodyParts composite).
"""
import copy
import os
import sys

sys.path.insert(0, r"D:\MT\MoreTuning\Rebase")

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "Biceps_P", "MotorTown", "Content")       # one mod: the Biceps pak
PACKAGE = "/Game/DataAsset/CharacterBody/CharacterBodyParts_Biceps"
ROOT = "/Game/Characters/Models/Meshes"
TEMPLATE = "5"
# (mesh path under ROOT, display name). Verified present in MotorTown-Windows.pak on 0.7.20 and
# bound to SK_MTCharacter; the four Town kids already have vanilla rows and are left out.
CHARACTERS = [
    ("PolygonConstruction/SK_Chr_Builder_Harness_01", "Builder (Harness)"),
    ("PolygonConstruction/SK_Chr_Builder_Overalls_01", "Builder (Overalls)"),
    ("PolygonConstruction/SK_Chr_Inspector_Female_01", "Inspector (F)"),
    ("PolygonConstruction/SK_Chr_Inspector_Male_01", "Inspector (M)"),
    ("SK_Character_Father_01", "Father"),
    ("SK_Character_Father_02", "Dad"),
    ("SK_Character_Mother_01", "Mother"),
    ("SK_Character_Mother_02", "Mum"),
    ("MT_Character_ShopKeeper_01", "Shop Keeper"),
    # POLYGON Pro Racer (user 7 Nov 2026): new meshes we cook ourselves (editor import_prchars.py), on SK_MTCharacter
    ("/Game/DC/Characters/ProRacer/SK_Chr_Driver_Male_01", "Race Driver (M) 1"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Driver_Male_02", "Race Driver (M) 2"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Driver_Female_01", "Race Driver (F) 1"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Driver_Female_02", "Race Driver (F) 2"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_PitCrew_01", "Pit Crew 1"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_PitCrew_02", "Pit Crew 2"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Announcer_01", "Race Announcer 1"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Announcer_02", "Race Announcer 2"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Crowd_01", "Race Fan 1"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Crowd_02", "Race Fan 2"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Crowd_03", "Race Fan 3"),
    ("/Game/DC/Characters/ProRacer/SK_Chr_Crowd_04", "Race Fan 4"),
]
# Left out because vanilla already offers the mesh elsewhere (checked against every
# CharacterBodyParts_* table, 4 Nov 2026): 13 Street Racer characters are BodyPart Body_002..017
# (Cool Chick, Hi-Vis, Hip-Hop, Mechanic, Miniskirt, Racer, Racing Fan, 70s Guy, Asian Male,
# Boy Racer, Jacket, Fisherman, Hoodie), and Builder_HighVis_01 is Costume Garbage_01.


def row_name(mesh):
    return "PackChr_" + mesh.rsplit("/", 1)[-1].replace("SK_Chr_", "").replace("SK_Character_", "").replace("MT_Character_", "")


def main():
    import channels
    from pipeline import WORK, VANILLA, register_names, to_json
    framework = channels.framework
    src = framework.load(to_json(os.path.join(VANILLA, "DataAsset", "CharacterBody", "CharacterBodyParts_FullBody.uasset"),
                                 os.path.join(WORK, "FullBody.vanilla720.json")))
    tpl = next(r for r in channels.rows_of(src) if r["Name"] == TEMPLATE)
    rows, names = [], []
    for mesh, label in CHARACTERS:
        r = copy.deepcopy(tpl)
        r["Name"] = row_name(mesh)
        asset = mesh.rsplit("/", 1)[-1]
        pkg = mesh if mesh.startswith("/Game/") else f"{ROOT}/{mesh}"     # our own cooked meshes carry their full path
        for p in r["Value"]:
            if p["Name"] == "SkeletalMesh":
                p["Value"]["AssetPath"] = dict(p["Value"]["AssetPath"], PackageName=pkg, AssetName=asset)
            elif p["Name"] == "BodyPartNameTexts":
                texts = next(q for q in p["Value"] if q["Name"] == "Texts")
                texts["Value"][0]["CultureInvariantString"] = label
        names += [pkg, asset]
        rows.append(r)
    register_names(src, names + [r["Name"] for r in rows])
    framework.write_table(framework.make_table(src, PACKAGE, rows), PACKAGE, DEST)
    print(f"  {PACKAGE}: {len(rows)} rows -> {DEST}")


def demo():
    assert row_name("PolygonConstruction/SK_Chr_Inspector_Male_01") == "PackChr_Inspector_Male_01"
    assert row_name("MT_Character_ShopKeeper_01") == "PackChr_ShopKeeper_01"
    assert len({row_name(m) for m, _ in CHARACTERS}) == len(CHARACTERS)
    print("ok", len(CHARACTERS))


if __name__ == "__main__":
    demo() if sys.argv[1:] == ["demo"] else main()
