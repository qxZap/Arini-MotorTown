"""make_fix.py [plain]: the hotfix of the SEALED Explorer DLL, from dc_work/explore/lab/src_round4 only -> mt_loader/out_fix1 (plain = the sealed sources unchanged -> out_plain, to compare)
1. the great hall's stairs / containers (fix_hall.py)   2. SHUT: sites whose entrance is blocked by the ground: a code that lands on one takes the next site in the list; every index stays"""
import glob, os, shutil, subprocess, sys, fix_hall
SHUT = ["mine49"] + [a for a in sys.argv[1:] if a != "plain"]; PLAIN = "plain" in sys.argv; n = "plain" if PLAIN else "fix1"
R = r"D:\MTLiveMap"; P = R + rf"\mt_loader\plugins_{n}"; shutil.rmtree(P, ignore_errors=True); os.makedirs(P)
for d in (R + r"\mt_loader\plugins", R + r"\dc_work\explore\lab\src_round4"):
    for e in ("*.hpp", "*.inc", "explore.cpp"):
        for f in glob.glob(os.path.join(d, e)): shutil.copy2(f, P)
def edit(f, *ab):
    s = open(f, encoding="utf8").read()
    for a, b in ab: assert s.count(a) == 1, (f, a); s = s.replace(a, b)
    open(f, "w", encoding="utf8").write(s)
if not PLAIN:
    fix_hall.patch(P + r"\explore_decks.hpp"); ids = open(P + r"\explore_pool.inc").read(); assert all('{"%s",' % q in ids for q in SHUT), SHUT
    edit(P + r"\explore_sites.hpp", ("static int target() { return codes::place(code, (int)groups.size() + 1); }", '''static const char* const kShut[] = {%s};   // the ground stands in the entrance: no map leads there; a code that lands on one takes the next site, every other code keeps its place
static int placeOf(const std::string& c) { const int n = (int)groups.size() + 1; int g = codes::place(c, n); for (int k = 0; k < n; k++) { bool shut = false; if (g < n - 1) for (const char* q : kShut) shut = shut || !strcmp(gid(groups[g]), q); if (!shut) break; g = (g + 1) %% n; } return g; }
static int target() { return placeOf(code); }''' % ", ".join('"%s"' % q for q in SHUT)))
    edit(P + r"\explore_quest.hpp", ("return codes::place(c, (int)sites::groups.size() + 1);", "return sites::placeOf(c);")); edit(P + r"\explore_pool.hpp", ("codes::place(c, (int)sites::groups.size() + 1)", "sites::placeOf(c)"))
    assert not [f for f in glob.glob(P + r"\*.hpp") if "codes::place(" in open(f, encoding="utf8").read().replace("int g = codes::place(c, n)", "")]
b = open(R + r"\mt_loader\build_explore_e.bat").read().replace("out_explore_e", "out_" + n).replace(r"plugins\explore_p.cpp", rf"plugins_{n}\explore.cpp").replace("explore_p.obj", "explore.obj")
open(R + rf"\mt_loader\build_{n}.bat", "w", newline="\r\n").write(b); subprocess.run(["cmd", "/c", R + rf"\mt_loader\build_{n}.bat"], check=True)
