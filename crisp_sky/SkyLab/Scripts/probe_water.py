import unreal
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/WaterExtras/Maps/WaterTestMap")
for a in eas.get_all_level_actors():
    o, e = a.get_actor_bounds(False)
    unreal.log("SKYLAB %-28s %-30s loc=%s ext=%s" % (a.get_class().get_name(), a.get_actor_label(), a.get_actor_location(), e))
    if isinstance(a, unreal.WaterBody):
        wbc = a.get_water_body_component()
        unreal.log("SKYLAB   material %s" % wbc.get_water_material())
    if isinstance(a, unreal.WaterZone):
        unreal.log("SKYLAB   zone_extent %s" % a.get_editor_property("zone_extent"))
