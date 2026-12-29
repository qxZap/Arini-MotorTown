"""make_t28.py: a TEST Explorer DLL (never installed for good) = the sealed round 4 sources + explore_t28.hpp -> mt_loader/out_t28/mt_plugin_Explore.dll"""
import glob, os, shutil, subprocess
R = r"D:\MTLiveMap"; P = R + r"\mt_loader\plugins_t28"; shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
for d in (R + r"\mt_loader\plugins", R + r"\mt_loader\plugins_fix1", os.path.dirname(os.path.abspath(__file__))):
    for e in ("*.hpp", "*.inc", "explore.cpp"):
        for f in glob.glob(os.path.join(d, e)): shutil.copy2(f, P)
f = P + r"\explore.cpp"; s = open(f, encoding="utf8").read(); q = '        if (strstr(buf, "measure")) measure();'; assert s.count(q) == 1
s = s.replace(q, q + "\n        t28::probe(buf);"); q = '#include "explore_wrecks_wip.hpp"\n'; assert s.count(q) == 1; open(f, "w", encoding="utf8").write(s.replace(q, q + '#include "explore_t28.hpp"\n'))
# the ledges: each from the nearest lower one (the list is not in climbing order), only what no lower one is near is jumped from the floor
f = P + r"\explore_fit_probe.hpp"; s = open(f, encoding="utf8").read()
def r(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
r("const L3& b = v[k]; const bool on = k && b.z - v[k - 1].z > 20 && b.z - v[k - 1].z < 125 && hypot(b.x - v[k - 1].x, b.y - v[k - 1].y) < 600;",
  "const L3& b = v[k]; int lo = -1; double ld = 330; for (size_t q = 0; q < v.size(); q++) { const double dz = b.z - v[q].z, d = hypot(b.x - v[q].x, b.y - v[q].y); if (dz > 20 && dz < 125 && d < ld) { ld = d; lo = (int)q; } } const bool on = lo >= 0;")
r("const L3 a = on ? v[k - 1] :", "const L3 a = on ? v[lo] :"); r('on ? "from the last"', 'on ? "from the ledge below"');
# the jump is pressed by the game's own movement calls, not by keys: on a busy PC the keys came seconds late and half the ledges read BAD
r("static int hops = 0, bad = 0;", r"""static int hops = 0, bad = 0;
static void push(double pitch, double yaw, bool jump) {   // one step of pressing forward along the look, on the game thread
    const double r = 57.29578; const V3 d{cos(pitch / r) * cos(yaw / r), cos(pitch / r) * sin(yaw / r), sin(pitch / r)};
    onGT([&] { static const uintptr_t f = api->find_object("Function", "AddMovementInput", "Pawn"), j = api->find_object("Function", "Jump", "Character"); const uintptr_t c = probePawn(); if (!c || !f) return; crouch::Parms(f).set("WorldDirection", d).set("ScaleValue", 1.0f).set("bForce", (uint8_t)1).on(c); if (jump && j) crouch::Parms(j).on(c); }); }
static void hop(const SSite& s, double yaw, double run, double bx, double by) {   // a step, the jump, forward until over the ledge
    const double t0 = GetTickCount64() / 1000., r = 57.29578; bool up = false; for (;;) { const double q = GetTickCount64() / 1000. - t0; if (q > 1.2) break; const bool j = !up && q >= run; double l[3] = {0}; local(s, l); const double left = (bx - l[0]) * cos(yaw / r) + (by - l[1]) * sin(yaw / r); if (left > 40 || j) push(0, yaw + s.yaw, j); up |= j; Sleep(6); }
    onGT([&] { static const uintptr_t f = api->find_object("Function", "StopJumping", "Character"); const uintptr_t c = probePawn(); if (c && f) crouch::Parms(f).on(c); }); }""")
r('static const char* k3[] = {"hop W:0.75,SPACE@0.14", "hop W:0.6,SPACE@0.08", "hop W:0.9,SPACE@0.2"}; press(k3[n]); Sleep(1900);', 'static const double run[] = {0, 0.1, 0.2}; hop(s, atan2(b.y - a.y, b.x - a.x) * 57.29578, run[n], b.x, b.y); Sleep(700);'); open(f, "w", encoding="utf8").write(s)
# keys and pictures: the next step waits until run_set.py is through with this one (plugins\explore_done.txt), however late it is
f = P + r"\explore.cpp"; s = open(f, encoding="utf8").read()
r("static void keys(const char* tag, const char* spec, int ms) { press((std::string(tag) + \" \" + spec).c_str()); Sleep(ms); }",
  "static int doneN = 0; static void waitDone(const char* tag) { for (int k = 0; k < 300; k++) { int n = 0; char b[80] = {0}; if (FILE* f = _wfopen((gameDir() + L\"plugins\\\\explore_done.txt\").c_str(), L\"r\")) { fscanf_s(f, \"%d %79s\", &n, b, 80); fclose(f); } if (n > doneN && !strcmp(b, tag)) { doneN = n; return; } Sleep(50); } }\n"
  "static void keys(const char* tag, const char* spec, int ms) { press((std::string(tag) + \" \" + spec).c_str()); waitDone(tag); Sleep(ms); }")
r("static void shot(const char* tag, int ms = 3500) { MT_LOG(\"SHOT %s\", tag); Sleep(ms); }", "static void shot(const char* tag, int ms = 3500) { MT_LOG(\"SHOT %s\", tag); waitDone(tag); Sleep(ms > 3000 ? 300 : 100); }"); open(f, "w", encoding="utf8").write(s)
f = P + r"\explore_ghost_wip.hpp"; s = open(f, encoding="utf8").read(); r("SHide q = hides[h]; q.z -= 78;", "SHide q = hides[h];"); open(f, "w", encoding="utf8").write(s)   # a hiding place is on top of its crate: the test looked for room inside the crate
# teleports only on foot (28 Dec, the user): a pawn in a vehicle takes the vehicle along; and where the player really came out is checked
f = P + r"\explore.cpp"; s = open(f, encoding="utf8").read()
r("static void put(const SSite& s, double x,", """static void onFoot() { static const uintptr_t cChar = api->find_object("Class", "Character", "/Script/Engine"), fExit = api->find_object("Function", "ServerExitVehicle", "MotorTownPlayerController");
    for (int k = 0; k < 5; k++) { bool foot = true; onGT([&] { const uintptr_t p = probePawn(); if (p && !api->is_a(classOf(p), cChar)) { foot = false; alignas(16) unsigned char q[0x40] = {0}; if (fExit && alive(pcRef)) api->process_event(pcRef.o, fExit, q); } }); if (foot) return; MT_LOG("PROBE sat in a vehicle: getting out before the teleport"); Sleep(3000); } MT_LOG("PROBE STILL in a vehicle"); }
static void cameOut(const V3& w) { Sleep(60); V3 q{}; onGT([&] { if (const uintptr_t p = probePawn()) q = actorLoc(p); }); const double d = hypot(q.x - w.x, q.y - w.y); if (d > 300) MT_LOG("PROBE teleport BAD: came out %.0f m from the place", d / 100); }
static void put(const SSite& s, double x,""")
r("    static const uintptr_t fTp = api->find_object(\"Function\", \"K2_TeleportTo\", \"Actor\"), fRot = api->find_object(\"Function\", \"SetControlRotation\", \"Controller\");\n    onGT([&] {\n        const uintptr_t pawn = probePawn(); if (!pawn || !fTp) return;\n        const V3 w = go", "    static const uintptr_t fTp = api->find_object(\"Function\", \"K2_TeleportTo\", \"Actor\"), fRot = api->find_object(\"Function\", \"SetControlRotation\", \"Controller\"); if (go) onFoot();\n    onGT([&] {\n        const uintptr_t pawn = probePawn(); if (!pawn || !fTp) return;\n        const V3 w = go"); open(f, "w", encoding="utf8").write(s)
f = P + r"\explore_crouch_probe.hpp"; s = open(f, encoding="utf8").read(); r("static void at(double x, double y, double z, double pitch) {\n", "static void at(double x, double y, double z, double pitch) { onFoot();\n"); r(".set(\"NewRotation\", V3{pitch, 0, 0}).on(pcRef.o); });\n}\nstatic void say", ".set(\"NewRotation\", V3{pitch, 0, 0}).on(pcRef.o); }); cameOut({x, y, z});\n}\nstatic void say"); open(f, "w", encoding="utf8").write(s)
b = open(R + r"\mt_loader\build_explore_e.bat").read().replace("out_explore_e", "out_t28").replace(r"plugins\explore_p.cpp", r"plugins_t28\explore.cpp").replace("explore_p.obj", "explore.obj")
open(R + r"\mt_loader\build_t28.bat", "w", newline="\r\n").write(b); subprocess.run(["cmd", "/c", R + r"\mt_loader\build_t28.bat"], check=True)
