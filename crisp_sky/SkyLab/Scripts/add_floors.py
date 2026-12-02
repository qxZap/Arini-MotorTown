"""SkyLab water bench, seabed (21 Nov 2026): /Game/Lab/WaterLab plus two flat sea floors in open water, 10 m and 40 m
under the ocean surface (z -512), each with a row of 2 m marker cubes 5..40 m ahead of the camera spot, saved as
/Game/Lab/WaterLabFloor. The test map's own ground is 2.5 m deep and stops at |x|,|y| 25500; past it the ocean has
no floor, so a clarity change shows nothing there.
  10 m floor: x 28000..54000, y -20000..-4000, camera spot (30000, -12000)
  40 m floor: x 28000..54000, y   4000..20000, camera spot (30000,  12000)
  UnrealEditor-Cmd SkyLab.uproject -run=pythonscript -script=<lab>/Scripts/add_floors.py -nullrhi"""
import unreal

eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
V = unreal.Vector
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/Lab/WaterLab")
world = unreal.EditorLevelLibrary.get_editor_world()
cube = unreal.load_asset("/Engine/BasicShapes/Cube")
grid = unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial")
white = unreal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
SURFACE = -512.0


def box(label, centre, size, mat):
    a = eas.spawn_actor_from_class(unreal.StaticMeshActor, V(*centre))
    a.set_actor_label(label)
    c = a.static_mesh_component
    c.set_static_mesh(cube)
    c.set_material(0, mat)
    a.set_actor_scale3d(V(size[0] / 100, size[1] / 100, size[2] / 100))   # the engine cube is 100 cm
    return a


for depth, y in ((10, -12000), (40, 12000)):
    top = SURFACE - depth * 100
    box("LabFloor%d" % depth, (41000, y, top - 50), (26000, 16000, 100), grid)
    for d in (5, 10, 20, 30, 40):          # metres ahead of the camera spot at x 30000
        box("LabMark%d_%d" % (depth, d), (30000 + d * 100, y, top + 100), (200, 200, 200), white)
# shortcut: the floors sit past the test map's 512 m WaterZone, where the ocean is the zone's FAR mesh with the
# engine's own far material (not MI_LabOcean), so water params don't reach them. Widening zone_extent to cover them
# removed the water there entirely (water info not rebuilt): floors need a deeper landscape inside the zone instead.
unreal.EditorLoadingAndSavingUtils.save_map(world, "/Game/Lab/WaterLabFloor")
unreal.log("SKYLAB floor map saved")
