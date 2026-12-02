"""SkyLab underwater bench (22 Nov 2026): /Game/Lab/WaterLabFloor plus a 70 m deep floor between the 10 m and 40 m
ones (x 28000..54000, y -3500..3500) with 2 m columns from the floor to 3 m under the surface, 5..60 m ahead of the
camera spot (29500, 0), saved as /Game/Lab/WaterLabDeep. Cameras at 5/20/50 m depth look at the columns (forward) and
the floor (down). Same zone caveat as add_floors.py: this is past the 512 m WaterZone.
  UnrealEditor-Cmd SkyLab.uproject -run=pythonscript -script=<lab>/Scripts/add_deep.py -nullrhi"""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V = unreal.Vector
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Lab/WaterLabFloor")
world = unreal.EditorLevelLibrary.get_editor_world()
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
grid = unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial")
white = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
SURFACE, FLOOR = -512.0, -512.0 - 7000


def box(label, centre, size, mat):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(*centre))
    a.set_actor_label(label)
    a.static_mesh_component.set_static_mesh(cube)
    a.static_mesh_component.set_material(0, mat)
    a.set_actor_scale3d(V(size[0] / 100, size[1] / 100, size[2] / 100))
    return a


box("LabFloor70", (41000, 0, FLOOR - 50), (26000, 7000, 100), grid)
top = SURFACE - 300
for i, d in enumerate((5, 10, 20, 30, 40, 60)):   # alternate sides so near columns don't hide far ones
    box("LabCol_%d" % d, (29500 + d * 100, (-1) ** i * 250, (top + FLOOR) / 2), (200, 200, top - FLOOR), white)
unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Lab/WaterLabDeep")
unreal.log("SKYLAB deep map saved")
