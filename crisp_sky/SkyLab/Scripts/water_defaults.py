"""Water glint probe (19 Nov 2026): print the engine Water_Material's scalar/switch defaults (MT's master is a copy)."""
import unreal
mel = unreal.MaterialEditingLibrary
m = unreal.load_asset("/Water/Materials/WaterSurface/Water_Material")
unreal.log("SKYLAB material %s blend=%s" % (m, m.get_editor_property("blend_mode")))
for n in sorted(str(x) for x in mel.get_scalar_parameter_names(m)):
    unreal.log("SKYLAB scalar %-40s %s" % (n, mel.get_material_default_scalar_parameter_value(m, n)))
for n in sorted(str(x) for x in mel.get_static_switch_parameter_names(m)):
    unreal.log("SKYLAB switch %-40s %s" % (n, mel.get_material_default_static_switch_parameter_value(m, n)))
for n in sorted(str(x) for x in mel.get_vector_parameter_names(m)):
    unreal.log("SKYLAB vector %-40s %s" % (n, mel.get_material_default_vector_parameter_value(m, n)))
for p in ("/Water/Materials/WaterSurface/Water_Material_Ocean", "/Water/Materials/WaterSurface/Water_Material_Inst"):
    mi = unreal.load_asset(p)
    for s in mi.get_editor_property("scalar_parameter_values"):
        unreal.log("SKYLAB %s override %s = %s" % (p.split("/")[-1], s.parameter_info.name, s.parameter_value))
