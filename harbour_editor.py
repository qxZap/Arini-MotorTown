# harbour_editor.py -- the harbour in the editor level, and the POI markers as arrows.
#
# The user, 17 Nov 2026: "I want to see the platform and the lighthouse and the repair shop on
# the water ... so that I can edit them straight away within the Unreal editor, which is going to be
# much easier" and "change the shape so that way that box, which is going to represent like the
# spawn points, is also going to be visibly different ... instead of using cubes, you can use like
# triangles. So that way it's going to be much easier for me to figure out exactly the positioning."
#
#   Run in the UE Python console:
#       exec(open(r"D:/MTLiveMap/dc_work/editor/harbour_editor.py").read())
#
# It does NOT save the level -- save it yourself when happy. It is re-runnable: it clears the
# POIs folder and the Harbour folder first, so nothing piles up.
#
# The POI markers are the boat spawn points: the cone's tip points along the marker's yaw, so the
# heading of anything that spawns there is visible at a glance.
import json
import unreal

OFFSET = (-512003.0, 123148.0, -22180.0)   # game = editor + OFFSET (.env MTMI_OFFSET_*)
NODES = r"D:/MTLiveMap/dc_work/arini_nodes.json"
SEA_DECK = -22274.0                        # the pontoon decks sit 1 m over the sea surface

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def in_folder(name):
    return [a for a in sub.get_all_level_actors()
            if a.get_folder_path() and str(a.get_folder_path()) == name]


def clear(name):
    for a in in_folder(name):
        sub.destroy_actor(a)


def to_editor(x, y, z):
    return unreal.Vector(x - OFFSET[0], y - OFFSET[1], z - OFFSET[2])


def place(asset_path, game_pos, yaw=0.0, label=None, folder="Harbour", scale=None):
    asset = unreal.load_asset(asset_path)
    if not asset:
        print("  MISSING", asset_path)
        return None
    a = sub.spawn_actor_from_object(asset, to_editor(*game_pos), unreal.Rotator(0, 0, yaw))
    a.set_actor_label(label or asset.get_name())
    a.set_folder_path(folder)
    if scale:
        a.set_actor_scale3d(scale)
    print("  placed", a.get_actor_label())
    return a


# ---- 1. the POI markers: cubes become cones, and they point where the yaw points ----
clear("POIs")
cone = unreal.load_asset("/Engine/BasicShapes/Cone")
nodes = json.load(open(NODES, encoding="utf-8"))["nodes"]
for n in nodes:
    game = n.get("editor")
    if not game:                      # a spot saved in game coordinates only
        g = n["game"]
        game = (g[0] - OFFSET[0], g[1] - OFFSET[1], g[2] - OFFSET[2])
    x, y, z = game
    # the cone's tip points +Z; pitched -90 it points along +X, and the yaw turns it from there
    a = sub.spawn_actor_from_object(cone, unreal.Vector(x, y, z + 100), unreal.Rotator(0, -90, n.get("yaw", 0)))
    a.set_actor_label("POI_" + n["name"])
    a.set_folder_path("POIs")
    a.set_actor_scale3d(unreal.Vector(0.7, 0.7, 2.5))
print("POI markers:", len(nodes), "cones, pointing along their yaw")

# ---- 2. the harbour: the platform, the lighthouse, the repair shop ----
clear("Harbour")
# the Seoguipo dock's platform (17 Nov: the dock the boat comes to), the depot's platform (the
# heli pad in the bays' cell) and the lighthouse that stands beside the depot
place("/Game/DC/BoaterTown/SM_BT_Pontoon", (-8845.0, 168168.0, SEA_DECK), 0.0, "Harbour_Seoguipo_Pontoon")
place("/Game/DC/BoaterTown/SM_BT_Pontoon", (-843765.0, 1152785.0, SEA_DECK), 0.0, "Harbour_Depot_Pontoon")
place("/Game/Env/Meshes/FishingVil/SM_LightHouse_01", (-940765.0, 1152785.0, SEA_DECK), 0.0, "Harbour_Lighthouse")
# the repair shop: the garage actor, alone in the water
place("/Game/DC/Actors/Garage", (-893765.0, 1154285.0, SEA_DECK), 0.0, "Harbour_RepairShop")
# and the Seoguipo dock's own actors: the dock and its loading point
place("/Game/DC/Actors/DeliveryPoint_Seoguipo_Dock", (-8845.0, 168168.0, -22012.0), 131.0, "Harbour_Seoguipo_Dock")
place("/Game/DC/Actors/DeliveryPoint_Seoguipo_Loading", (-8845.0, 168168.0, -22012.0), 131.0, "Harbour_Seoguipo_Loading")

print("harbour placed -- save the level yourself")
