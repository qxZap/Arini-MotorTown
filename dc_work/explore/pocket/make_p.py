"""make_p.py: private copies for the pocket test: explore_p.cpp = the live explore.cpp + the pocket test (28 Dec: the ghost ship, estates and wrecks are in the live one)"""
import os; P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../mt_loader/plugins/"); R = lambda f: open(P + f, encoding="utf8").read()
def sub(s, *q):
    for a, b in q: assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    return s
W = lambda f, s: open(P + f, "w", encoding="utf8").write(s)
W("explore_p.cpp", sub(R("explore.cpp"), ('#include "explore_ghost_wip.hpp"\n', '#include "explore_pocket.hpp"\n#include "explore_ghost_wip.hpp"\n'),
 ('        if (strstr(buf, "places")) placesProbe();', '        if (strstr(buf, "pocket")) pocket::probe();\n        if (strstr(buf, "places")) placesProbe();'), ("    sites::init();", "    pocket::init(); sites::init();")))
