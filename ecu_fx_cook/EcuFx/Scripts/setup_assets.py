"""Builds the sound + flame material in the EcuFx scratch project (run headless via -run=pythonscript)."""
import unreal

ROOT = r"D:\MTLiveMap\ecu_fx_cook"
at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary


def fresh(path):
    if lib.does_asset_exist(path):
        lib.delete_asset(path)


# --- MT's sound class, as a stub at its real path: the wave references it by path and the game
# resolves its own. The stub is never shipped.
if not lib.does_asset_exist("/Game/Sounds/Class_Engine"):
    lib.save_loaded_asset(at.create_asset("Class_Engine", "/Game/Sounds", unreal.SoundClass, unreal.SoundClassFactory()))

# --- the whine
fresh("/Game/MoreTuning/Sounds/SW_QX_BlowerWhine")
task = unreal.AssetImportTask()
task.filename = ROOT + r"\SW_QX_BlowerWhine.wav"
task.destination_path = "/Game/MoreTuning/Sounds"
task.automated = True
task.save = False
unreal.log('ECUFX importing')
at.import_asset_tasks([task])
unreal.log('ECUFX imported')
wave = unreal.load_asset("/Game/MoreTuning/Sounds/SW_QX_BlowerWhine")
wave.set_editor_property("looping", True)
wave.set_editor_property("sound_class_object", unreal.load_asset("/Game/Sounds/Class_Engine"))
wave.set_editor_property("sound_asset_compression_type", unreal.SoundAssetCompressionType.ADPCM)
wave.set_editor_property("sample_rate_quality", unreal.SoundwaveSampleRateSettings.MAX)
lib.save_loaded_asset(wave)

# --- the flame material: the colour is computed per pixel from where the particle sits in the
# flame, ported from flameRgb in mt_loader/plugins/ecu_tuning.cpp. along = normalised age (a
# particle travels base -> tip over its life), out = how far its flight leans off the system's +X axis,
# over the cone's half-angle (User.Spread is the full cone angle). The axis comes in through a renderer binding.
HLSL = r"""
float3 ax = normalize(X.xyz);
float sinOff = length(cross(normalize(Dir + 1e-5), ax));
float outN = saturate(sinOff / max(sin(radians(clamp(Spread, 1, 178) * 0.5)), 0.01));
float along = saturate(Age);
float blueTo = clamp(BlueShare, 0.04, 0.95);
float tipFrom = clamp(TipStart, blueTo + 0.1, 0.98);
float blue = 1 - smoothstep(blueTo * 0.5, blueTo, along);
float tip = smoothstep(tipFrom, tipFrom + 0.18, along) * (1 - 0.7 * outN);
float3 BLUE = float3(0.02, 0.1, 1), RED = float3(1, 0.05, 0.01), YELLOW = float3(1, 0.68, 0.04);
float3 c = lerp(RED, YELLOW, tip);
c = lerp(c, BLUE, blue);
float d = saturate(1 - length(UV - 0.5) * 2);
float glow = d * d * (1 - smoothstep(0.7, 1, along)) * (0.4 + 0.6 * saturate(Energy)) * Alpha;
return c * glow * 6;
"""

MAT = "/Game/MoreTuning/FX/M_QX_ExhaustFlame"
fresh(MAT)
m = at.create_asset("M_QX_ExhaustFlame", "/Game/MoreTuning/FX", unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
m.set_editor_property("used_with_niagara_sprites", True)
m.set_editor_property("two_sided", True)

custom = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -300, 0)
names = ["Dir", "X", "UV", "Age", "Alpha", "Energy", "BlueShare", "TipStart", "Spread"]
ins = []
for n in names:
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", n)
    ins.append(ci)
custom.set_editor_property("inputs", ins)
custom.set_editor_property("code", HLSL)
custom.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
custom.set_editor_property("description", "flameRgb")


def vparam(name, y):
    p = mel.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -900, y)
    p.set_editor_property("parameter_name", name)
    mask = mel.create_material_expression(m, unreal.MaterialExpressionComponentMask, -700, y)
    mask.set_editor_property("r", True)
    mask.set_editor_property("g", True)
    mask.set_editor_property("b", True)
    mask.set_editor_property("a", False)
    mel.connect_material_expressions(p, "", mask, "")
    return mask


mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionParticleDirection, -700, -200), "", custom, "Dir")
mel.connect_material_expressions(vparam("OwnerX", 0), "", custom, "X")
mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionTextureCoordinate, -700, 100), "", custom, "UV")
mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionParticleRelativeTime, -700, 200), "", custom, "Age")
mel.connect_material_expressions(mel.create_material_expression(m, unreal.MaterialExpressionParticleColor, -700, 300), "A", custom, "Alpha")
for i, (n, v) in enumerate([("Energy", 0.6), ("BlueShare", 0.25), ("TipStart", 0.7), ("Spread", 16.0)]):
    s = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -700, 400 + 100 * i)
    s.set_editor_property("parameter_name", n)
    s.set_editor_property("default_value", v)
    mel.connect_material_expressions(s, "", custom, n)
mel.connect_material_property(custom, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
lib.save_loaded_asset(m)
unreal.log("ECUFX setup done")




