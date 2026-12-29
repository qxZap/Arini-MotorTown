// hall_rate.cpp: the SEALED drawing: how many codes need the hall's second flight (it starts in the air over the open middle, 1.6 m from the gallery) or a doorway a container stands in
#include "../lab/src_round4/explore_decks.hpp"
#include "../lab/src_round4/explore_wrecks_cfg.inc"
#include <cstdio>
#include <cstring>
using namespace decks;
int main() {
    for (const Cfg& f : kCfg) { const int* h = f.hall; if (h[0] > h[1]) continue; int rooms = 0, prize = 0, wheel = 0, both = 0, n = 5000;
        for (int c = 0; c < n; c++) { char b[40]; sprintf_s(b, "%s/%04d", f.id, c); Maze m = draw(f, seedOf(b));
            if (h[1] - h[0] == 2 && f.wet <= h[0] + 1) for (int q = 0; q < NX * NY; q++) { const int a = (h[0] + 1) * NX * NY + q; if (m.stair[a] && hall(f, a)) m.stair[a] = 0; }
            if (!strcmp(f.id, "ghostbig")) { m.up[at(h[0], h[2], 0)] = 0; m.right[at(h[0], h[2] - 1, 1)] = 0; m.up[at(h[0], h[3], 3)] = 0; m.right[at(h[0], h[3], 3)] = 0; }
            if (!strcmp(f.id, "tanker")) for (int c2 = h[2]; c2 <= h[3]; c2++) m.up[at(h[0], c2, 3)] = 0;
            int d[N]; const int r = reach(f, m, pass(2), d); rooms += r != m.rooms; bool p = false; for (int q : m.hide) p = p || d[q] < 0; prize += p; int d0[N]; reach(f, m, pass(0), d0); bool w = d0[m.wheel[0]] < 0; reach(f, m, pass(1), d0); w = w || d0[m.wheel[1]] < 0; wheel += w; both += p || w; }
        printf("%-9s %d codes: %.1f %% have rooms cut off, %.1f %% a hiding place, %.1f %% a wheel, %.1f %% either\n", f.id, n, 100. * rooms / n, 100. * prize / n, 100. * wheel / n, 100. * both / n); }
}
