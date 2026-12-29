"""make_s2.py (from make_t28.py: the live sources with the ghost ship and the wrecks of the second set) | make_t28.py: a TEST Explorer DLL (never installed for good) = the sealed round 4 sources + explore_t28.hpp -> mt_loader/out_s2/mt_plugin_Explore.dll"""
import glob, os, shutil, subprocess
R = r"D:\MTLiveMap"; P = R + r"\mt_loader\plugins_s2"; shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
for d in (R + r"\mt_loader\plugins", os.path.dirname(os.path.abspath(__file__))):
    for e in ("*.hpp", "*.inc", "explore.cpp"):
        for f in glob.glob(os.path.join(d, e)): shutil.copy2(f, P)
shutil.copy2(R + r"\mt_loader\plugins\explore_p.cpp", P + r"\explore.cpp")   # the live sources of the second set
f = P + r"\explore.cpp"; s = open(f, encoding="utf8").read(); q = '        if (strstr(buf, "measure")) measure();'; assert s.count(q) == 1
s = s.replace(q, q + "\n        t28::probe(buf);"); q = '#include "explore_wrecks_wip.hpp"\n'; assert s.count(q) == 1; s = s.replace(q, q + '#include "explore_t28.hpp"\n'); [s := s.replace(n + "_wip.hpp", n + "2_wip.hpp") for n in ("explore_ghost", "explore_wrecks")]; s = s.replace("explore_house.hpp", "explore_house2.hpp"); open(f, "w", encoding="utf8").write(s)
# the ledges: each from the nearest lower one (the list is not in climbing order), only what no lower one is near is jumped from the floor
f = P + r"\explore_fit_probe.hpp"; s = open(f, encoding="utf8").read()
def r(a, b):
    global s; assert s.count(a) == 1, a; s = s.replace(a, b)
r("const L3& b = v[k]; const bool on = k && b.z - v[k - 1].z > 20 && b.z - v[k - 1].z < 125 && hypot(b.x - v[k - 1].x, b.y - v[k - 1].y) < 600;",
  "const L3& b = v[k]; int lo = -1; double ld = 330; for (size_t q = 0; q < v.size(); q++) { const double dz = b.z - v[q].z, d = hypot(b.x - v[q].x, b.y - v[q].y); if (dz > 20 && dz < 125 && d < ld) { ld = d; lo = (int)q; } } const bool on = lo >= 0;")
r("const L3 a = on ? v[k - 1] :", "const L3 a = on ? v[lo] :"); r('on ? "from the last"', 'on ? "from the ledge below"'); open(f, "w", encoding="utf8").write(s)
b = open(R + r"\mt_loader\build_explore_e.bat").read().replace("out_explore_e", "out_s2").replace(r"plugins\explore_p.cpp", r"plugins_s2\explore.cpp").replace("explore_p.obj", "explore.obj")
open(R + r"\mt_loader\build_s2.bat", "w", newline="\r\n").write(b); subprocess.run(["cmd", "/c", R + r"\mt_loader\build_s2.bat"], check=True)
