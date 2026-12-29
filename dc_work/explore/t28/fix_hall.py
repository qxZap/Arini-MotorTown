"""fix_hall.py <explore_decks header>: the great hall's stairs above the first flight begin over the open middle (1.6 m from the gallery, behind its rail), two containers stand in doorways of ghostbig's hall and a pipe runs along one wall of the tanker's:
neither counts as a way any more (under water one swims up through the middle, so there it stays). Only the drawing changes, no mesh."""
import sys
def patch(p):
    s = open(p, encoding="utf8").read()
    def r(a, b):
        nonlocal s; assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    if "hallShut" in s: return
    r("template <class F> inline void around(", '''inline bool hallShut(const Cfg& f, int a, int d) {   // a container of the hall's own mesh stands in this doorway (d 0 = right of a, 1 = up of a)
    const int* h = f.hall; if (h[0] > h[1] || D(a) != h[0]) return false; const int c = C(a), r = R(a); if (!strcmp(f.id, "tanker")) return d && r == 3 && c >= h[2] && c <= h[3];   // its long pipe runs along that whole wall
    if (strcmp(f.id, "ghostbig")) return false; return d ? (c == h[2] && r == 0) || (c == h[3] && r == 3) : (c == h[2] - 1 && r == 1) || (c == h[3] && r == 3); }
template <class F> inline void around(''')
    r("if (D(a) < f.hall[1] && R(a) == 2 &&", "if (D(a) < f.hall[1] && (D(a) == f.hall[0] || wet(f, a)) && R(a) == 2 &&")
    r("    for (size_t i = w.size(); i > 1; i--) std::swap(w[i - 1]", "    w.erase(std::remove_if(w.begin(), w.end(), [&](const W& e) { return hallShut(f, e.a, e.d); }), w.end());\n    for (size_t i = w.size(); i > 1; i--) std::swap(w[i - 1]")
    if "<cstring>" not in s: r("#pragma once", "#pragma once\n#include <cstring>") if "#pragma once" in s else None
    open(p, "w", encoding="utf8").write(s)
if __name__ == "__main__": patch(sys.argv[1])
