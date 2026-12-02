"""CrispSky (9-10 Nov 2026): one post-process material (after tonemapping) + its instance:
  - a contrast-adaptive sharpen over the whole picture;
  - a night sky on open-sky pixels: stars and a Milky Way that turn with the sun, fade in after sunset, and stay
    out wherever the sky pixel is bright (clouds, dusk, overcast).
Headless: UnrealEditor-Cmd EcuFx.uproject -run=pythonscript -script=Scripts/crisp_sky_assets.py
The instance's scalars are the knobs; the pak build sets them without a recook.
Debug: 1 = left half grey (proves the shader runs), 2 = stars forced on in daylight (quick look)."""
import unreal

at = unreal.AssetToolsHelpers.get_asset_tools()
lib = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
DIR = "/Game/CrispSky"

# After tonemapping the scene is display-referred 0..1, which is what an AMD-CAS-style sharpen assumes:
# the weight shrinks where the 5-tap neighbourhood is already near black or white, so edges get no halos.
HLSL = r"""
float2 uv = GetDefaultSceneTextureUV(Parameters, 14);
float3 c = SceneTextureLookup(uv, 14, false).rgb;
float3 n = SceneTextureLookup(uv + float2(0, -T.y), 14, false).rgb;
float3 s = SceneTextureLookup(uv + float2(0,  T.y), 14, false).rgb;
float3 e = SceneTextureLookup(uv + float2( T.x, 0), 14, false).rgb;
float3 w = SceneTextureLookup(uv + float2(-T.x, 0), 14, false).rgb;
float3 mn = min(c, min(min(n, s), min(e, w)));
float3 mx = max(c, max(max(n, s), max(e, w)));
float3 amp = sqrt(saturate(min(mn, 1.0 - mx) / max(mx, 1e-4)));
float3 k = amp * (-1.0 / lerp(8.0, 5.0, saturate(Sharpness)));
float3 o = saturate((c + (n + s + e + w) * k) / (1.0 + 4.0 * k));
if (Debug > 0.5 && Debug < 1.5 && uv.x < 0.5 * View.BufferSizeAndInvSize.z * View.ViewSizeAndInvSize.x) o = dot(o, 1.0 / 3.0);

// ---- clarity: local contrast over ~4 px, luminance only, so low-poly shapes and flat textures read crisper
float3 LW = float3(0.2126, 0.7152, 0.0722);
float Lb = 0;
for (int ci = 0; ci < 8; ci++) {
    float ang = ci * 0.7853982;
    Lb += dot(SceneTextureLookup(uv + float2(cos(ang), sin(ang)) * T * 4.0, 14, false).rgb, LW);
}
o = saturate(o + clamp(dot(o, LW) - Lb / 8.0, -0.08, 0.08) * Clarity);

// ---- night sky: the real one (catalogue maps, J2000), only where nothing was drawn (sky depth)
float depth = SceneTextureLookup(uv, 1, false).r;
float3 d = -Parameters.CameraVector;
// r = the direction the pixel sees the sky in, wgt = how much of it. Open sky: the view ray, all of it. Water
// (Water plugin = Single Layer Water, shading model 10): the view ray mirrored off the wave normal, times the
// Fresnel reflectance of water (2% looking straight down, ~100% at grazing), so ripples break the stars up.
float3 r = d;
float wgt = (depth > 5e6 && d.z > -0.02) ? 1.0 : 0.0;
if (abs(M.x - 10.0) < 0.5) {
    float3 nw = normalize(N.xyz);
    r = reflect(d, nw);
    wgt = (0.02 + 0.98 * pow(1.0 - saturate(dot(-d, nw)), 5.0)) * WaterStars;
}
if ((wgt > 0 || (Debug > 3.5 && Debug < 4.5)) && (Stars > 0 || MilkyWay > 0)) {
    float3 S = normalize(Sun);
    // local frame: east +X, north -Y, up +Z; latitude 33 (the game's MTSunSky). P = celestial pole, Q = where the
    // celestial equator crosses the meridian. Hour angle grows westward.
    float3 EA = float3(1, 0, 0), P = float3(0, -0.83867, 0.54464), Q = float3(0, 0.54464, 0.83867);
    float haS = atan2(-dot(S, EA), dot(S, Q)), ha = atan2(-dot(r, EA), dot(r, Q));
    float ra = radians(SunRA) + haS - ha;                 // RA = local sidereal time - hour angle, LST from the sun
    if (Debug > 4.5) ra += View.GameTime * 0.3;           // test: the sky spins once per ~21 s
    float dec = asin(clamp(dot(r, P), -1, 1));
    float2 suv = float2(frac(ra / 6.2831853), 0.5 - dec / 3.1415927);
    if (Debug > 3.5 && Debug < 4.5) suv = uv / (View.BufferSizeAndInvSize.zw * View.ViewSizeAndInvSize.xy);   // test: the whole map flat on screen
    // one screen pixel in degrees; mip from it, so stars neither shimmer nor vanish at any resolution or FOV
    float pixdeg = degrees(2.0 * T.x / View.ViewToClip[0][0]);
    float slod = max(0, log2(pixdeg / 0.0879));
    float3 st = Texture2DSampleLevel(StarTex, StarTexSampler, suv, slod).rgb;
    float3 mw = Texture2DSampleLevel(MWTex, MWTexSampler, suv, max(0, log2(pixdeg / 0.1758))).rgb;
    // light pollution the way the eye does it: the game's exposure drops near lights, faint stars go first
    float seen = min(EyeAdaptationLookup() / DarkExposure, 1.5);
    float air = pow(10.0, -0.1 * (1.0 / max(r.z, 0.06) - 1.0));   // 0.25 mag per airmass: stars dim to the horizon
    float lum = dot(c, LW);
    float night = smoothstep(0.04, -0.14, S.z) * (1 - smoothstep(Clear, Clear * 3.0, lum));
    if (Debug > 1.5) { night = 1; seen = 1; }
    float3 v = (st * pixdeg * pixdeg * 3.0 * Stars + mw * 0.10 * MilkyWay) * seen * air;
    if (Debug > 3.5 && Debug < 4.5) { o = 1 - exp(-v); } else
    o += (1 - exp(-v)) * night * wgt * smoothstep(-0.02, 0.06, r.z);
}
if (Debug > 2.5 && uv.y < 0.01) o = (uv.x / (View.BufferSizeAndInvSize.z * View.ViewSizeAndInvSize.x) < saturate(EyeAdaptationLookup() / DarkExposure / 1.5)) ? float3(1, 0.2, 0.2) : float3(0, 0, 0);
// test (Debug 6): compass markers 10 deg above the horizon in the frame the stars use: N red, E green, S blue, W yellow,
// plus a ring every 15 deg of azimuth, so a daytime shot with the sun in view gives the game's north offset
if (Debug > 5.5) {
    float3 dv = -Parameters.CameraVector;
    float az = degrees(atan2(dv.x, -dv.y));            // 0 = north (-Y), 90 = east (+X)
    float el = degrees(asin(clamp(dv.z, -1, 1)));
    if (abs(el - 10) < 0.6 && abs(frac(az / 15 + 0.5) - 0.5) * 15 < 0.25) o = float3(1, 1, 1);
    float4 mk[4] = { float4(0, -1, 0, 0), float4(1, 0, 0, 1), float4(0, 1, 0, 2), float4(-1, 0, 0, 3) };
    float3 col[4] = { float3(1, 0, 0), float3(0, 1, 0), float3(0, 0.3, 1), float3(1, 1, 0) };
    for (int k = 0; k < 4; k++) {
        float3 m = normalize(float3(mk[k].xy * 0.985, 0.1736));
        if (dot(dv, m) > 0.9994) o = col[k];
    }
}
return saturate(o);
"""

for p in (DIR + "/MI_CrispSharpen", DIR + "/M_CrispSharpen", DIR + "/T_CrispStars", DIR + "/T_CrispMilkyWay"):
    if lib.does_asset_exist(p):
        lib.delete_asset(p)

def import_sky(name):
    """HDR equirect map from crisp_sky/bake_sky.py: BC6H, linear, wraps in RA, clamps at the poles."""
    t = unreal.AssetImportTask()
    t.filename = MAPS + "/" + name + ".exr"
    t.destination_path = DIR
    t.automated = True
    t.save = False
    at.import_asset_tasks([t])
    tex = unreal.load_asset(DIR + "/" + name)
    tex.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_HDR_COMPRESSED)
    tex.set_editor_property("srgb", False)
    tex.set_editor_property("address_x", unreal.TextureAddress.TA_WRAP)
    tex.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    tex.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_SKYBOX)
    lib.save_loaded_asset(tex)
    return tex


MAPS = "D:/MTLiveMap/crisp_sky/maps"
star_tex, mw_tex = import_sky("T_CrispStars"), import_sky("T_CrispMilkyWay")

m = at.create_asset("M_CrispSharpen", DIR, unreal.Material, unreal.MaterialFactoryNew())
m.set_editor_property("material_domain", unreal.MaterialDomain.MD_POST_PROCESS)
m.set_editor_property("blendable_location", unreal.BlendableLocation.BL_SCENE_COLOR_AFTER_TONEMAPPING)

st = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -900, 0)
st.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_POST_PROCESS_INPUT0)
sd = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -900, 100)
sd.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_SCENE_DEPTH)
ts = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexelSize, -900, 200)
sun = mel.create_material_expression(m, unreal.MaterialExpressionSkyAtmosphereLightDirection, -900, 250)
sun.set_editor_property("light_index", 0)

PARAMS = {"Sharpness": 0.5, "Debug": 0.0, "Stars": 1.0, "MilkyWay": 1.0, "Clear": 0.08, "Clarity": 0.6,
          "SunRA": 103.0, "DarkExposure": 3.3, "WaterStars": 1.0}
cu = mel.create_material_expression(m, unreal.MaterialExpressionCustom, -400, 0)
ins = []
for n in ("C", "Z", "T", "Sun", "M", "N", "StarTex", "MWTex", *PARAMS):
    ci = unreal.CustomInput()
    ci.set_editor_property("input_name", n)
    ins.append(ci)
cu.set_editor_property("inputs", ins)
cu.set_editor_property("code", HLSL)
cu.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
cu.set_editor_property("description", "CrispSky")
# C and Z keep the PostProcessInput0 / SceneDepth SceneTexture nodes in the graph; SceneTextureLookup needs them
mel.connect_material_expressions(st, "Color", cu, "C")
mel.connect_material_expressions(sd, "Color", cu, "Z")
# the pixel's shading model (10 = Single Layer Water) and GBuffer normal, for the stars reflected in water
sm = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -900, -100)
sm.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_SHADING_MODEL_ID)
wn = mel.create_material_expression(m, unreal.MaterialExpressionSceneTexture, -900, -200)
wn.set_editor_property("scene_texture_id", unreal.SceneTextureId.PPI_WORLD_NORMAL)
mel.connect_material_expressions(sm, "Color", cu, "M")
mel.connect_material_expressions(wn, "Color", cu, "N")
mel.connect_material_expressions(ts, "", cu, "T")
mel.connect_material_expressions(sun, "", cu, "Sun")
for i, (n, tex) in enumerate((("StarTex", star_tex), ("MWTex", mw_tex))):
    tp = mel.create_material_expression(m, unreal.MaterialExpressionTextureObjectParameter, -1200, 100 * i)
    tp.set_editor_property("parameter_name", n)
    tp.set_editor_property("texture", tex)
    mel.connect_material_expressions(tp, "", cu, n)
for i, (n, v) in enumerate(PARAMS.items()):
    p = mel.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -900, 350 + 100 * i)
    p.set_editor_property("parameter_name", n)
    p.set_editor_property("default_value", v)
    mel.connect_material_expressions(p, "", cu, n)
mel.connect_material_property(cu, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
mel.recompile_material(m)
lib.save_loaded_asset(m)

mi = at.create_asset("MI_CrispSharpen", DIR, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
mi.set_editor_property("parent", m)
for n, v in PARAMS.items():
    mel.set_material_instance_scalar_parameter_value(mi, n, v)
lib.save_loaded_asset(mi)
unreal.log("CRISPSKY assets saved")
