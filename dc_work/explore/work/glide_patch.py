p='plugins/explore_crouch.hpp'; s=open(p,encoding='utf-8').read()
def r(a,b):
    global s; assert s.count(a)==1,(s.count(a),a[:70]); s=s.replace(a,b)
r('#include "soft_load.hpp"','#include "soft_load.hpp"\n#include "explore_crouch_cam.hpp"')
r("the eased camera, and","the gliding camera (onCam: added to the final view, so nothing fights the\n// game's spring arm), and")
r("oBoom = -1, oTarget = -1, oArray","oCamOwner = -1, oPC = -1, oPawn = -1, pView = -1, pNew = -1, pDt = -1, oArray")
r("static double meshZ = 0, ease = 0, eased = 0;","static double meshZ = 0;")
r("        if (eased != 0) if (const uintptr_t boom = oBoom >= 0 ? get<uintptr_t>(me + oBoom) : 0) { double t = get<double>(boom + oTarget + 16) - eased; wr(boom + oTarget + 16, &t, 8); }\n","")
r("wish = was = stuck = false; ease = eased = 0;","wish = was = stuck = false;")
r("            if (mode == 1) ease += down ? h0 - kHalf : kHalf - h0;   // the capsule moved at once: the camera follows over ~0.2 s\n","")
a=s.index("        if (oBoom >= 0 && (ease"); b=s.index("        poseOf(pawn, mv);\n    }\n    // everybody"); s=s[:a]+s[b:]
r("static void step(void*) {","""// BlueprintModifyCamera: called for each camera modifier in the camera update, after the spring arm; one of them (the first seen) is ours.
static int onCam(uintptr_t mod, uintptr_t, void* parms, void*) {
    static CrouchGlide glide; static uintptr_t mine = 0, whose = 0; static ULONGLONG seen = 0;
    const uintptr_t cm = get<uintptr_t>(mod + oCamOwner), pc = cm ? get<uintptr_t>(cm + oPC) : 0;
    if (!pc || !me || get<uintptr_t>(pc + oPawn) != me || !live(me, meIdx)) { if (!me) glide.reset(); return 0; }
    const ULONGLONG now = GetTickCount64();
    if (mod != mine) { if (now - seen < 250) return 0; mine = mod; glide.reset(); }
    if (now - seen > 250 || whose != me) glide.reset();
    seen = now; whose = me;
    const uintptr_t cap = get<uintptr_t>(me + oCap); if (!cap) return 0;
    double z; float dt; memcpy(&z, (char*)parms + pView + 16, 8); memcpy(&dt, (char*)parms + pDt, 4);
    const double x = glide.step(z, where(me).z, get<float>(cap + oHalf), dt);
    if (x) { memcpy(&z, (char*)parms + pNew + 16, 8); z += x; memcpy((char*)parms + pNew + 16, &z, 8);
             static bool said; if (!said) { said = true; MT_LOG("crouch: the camera glides (first step held back %.0f cm)", x); } }
    return 0;
}

static void step(void*) {""")
r('cBoom = cls("SpringArmComponent")','cMod = cls("CameraModifier"), cPCM = cls("PlayerCameraManager"), cCon = cls("Controller")')
r('    oBoom = off(cCharacter, "CameraBoom"); oTarget = cBoom ? off(cBoom, "TargetOffset") : -1; if (oTarget < 0) oBoom = -1;\n','''    const uintptr_t fCam = fn("BlueprintModifyCamera", "CameraModifier");
    if (fCam && cMod && cPCM && cCon) { oCamOwner = off(cMod, "CameraOwner"); oPC = off(cPCM, "PCOwner"); oPawn = off(cCon, "Pawn"); pView = off(fCam, "ViewLocation"); pNew = off(fCam, "NewViewLocation"); pDt = off(fCam, "DeltaTime"); }
''')
r("    while (!api->stopping()) { Sleep(10); api->run_on_game_thread(step, nullptr); }",'''    static const char* cam[] = {"BlueprintModifyCamera"};
    const bool glides = oCamOwner >= 0 && oPC >= 0 && oPawn >= 0 && pView >= 0 && pNew >= 0 && pDt >= 0 && api->watch_functions(cam, 1, onCam, nullptr);
    MT_LOG("crouch: camera glide %s", glides ? "on" : "OFF (camera event not found)");
    while (!api->stopping()) { Sleep(10); api->run_on_game_thread(step, nullptr); }''')
open(p,'w',encoding='utf-8',newline='\r\n').write(s)
