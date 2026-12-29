// Made-up layouts for plugins/f_look.hpp. No game.
#include <cstdio>
#include "../../mt_loader/plugins/f_look.hpp"
using namespace flook;
static int bad = 0;
static Box box(uintptr_t u, double reach, P c, double x, double y, double z, double yaw = 0) { const double a = yaw * 0.01745329252; return {u, reach, c, {{cos(a), sin(a), 0}, {-sin(a), cos(a), 0}, {0, 0, 1}}, {x, y, z}}; }
// the character at 0,0 (head 160 cm up), the camera 250 cm behind him and 60 cm to the side, looking at `at`
static uintptr_t look(const std::vector<Box>& b, P at, const std::vector<Box>& walls = {}, bool firstPerson = false) {
    const P head{0, 0, 160}; P flat{at.x, at.y, 0}; flat = flat * (1 / (std::max)(1.0, len(flat)));
    const P eye = firstPerson ? head : head - flat * 250 + P{-flat.y * 60, flat.x * 60, 20};
    P dir = at - eye; dir = dir * (1 / len(dir));
    return pick(b, eye, dir, head, [&](P a, P z, uintptr_t me) {
        auto cuts = [&](const Box& w) { for (int i = 0; i <= 200; i++) { const P p = a + (z - a) * (i / 200.0); if (len(nearest(w, p) - p) < 0.01) return true; } return false; };
        for (const Box& w : walls) if (cuts(w)) return true;
        for (const Box& o : b) if (o.unit != me && cuts(o)) return true;
        return false; });
}
#define CHECK(got, want) do { const auto g = (got); if (g != (uintptr_t)(want)) { bad++; printf("FAILED line %d: got %llu, want %llu\n", __LINE__, (unsigned long long)g, (unsigned long long)(want)); } } while (0)
int main() {
    enum { COMP = 1, RADAR, CRANE, UNIT };
    const Box comp = box(COMP, 450, {-150, 0, 50}, 60, 40, 50), radar = box(RADAR, 350, {200, 0, 120}, 20, 20, 25), wall = box(9, 0, {120, 0, 150}, 5, 300, 200);
    for (bool fp : {false, true}) {
        CHECK(look({comp, radar}, radar.c, {}, fp), RADAR);                          // the user's case: compressor behind, radar ahead
        CHECK(look({comp, radar}, comp.c, {}, fp), COMP);                            // turned round
        CHECK(look({comp}, {300, 0, 160}, {}, fp), 0);                               // compressor behind, nothing ahead
        CHECK(look({comp}, {0, 400, 100}, {}, fp), 0);                               // looking past it
        const Box c2 = box(COMP, 450, {220, -110, 50}, 60, 40, 50, 30), r2 = box(RADAR, 350, {220, 60, 120}, 20, 20, 25);
        CHECK(look({c2, r2}, r2.c, {}, fp), RADAR); CHECK(look({c2, r2}, c2.c, {}, fp), COMP);   // both ahead
        const Box l = box(COMP, 450, {0, -160, 50}, 60, 40, 50), r = box(RADAR, 350, {0, 160, 120}, 20, 20, 25);
        CHECK(look({l, r}, {400, 0, 150}, {}, fp), 0); CHECK(look({l, r}, l.c, {}, fp), COMP); CHECK(look({l, r}, r.c, {}, fp), RADAR);   // between two
        CHECK(look({radar}, radar.c, {wall}, fp), 0);                                // behind a wall
        CHECK(look({radar}, radar.c + P{0, 35, 0}, {}, fp), RADAR);                  // small unit, a bit off
        CHECK(look({radar}, radar.c + P{0, 120, 0}, {}, fp), 0);                     // clearly off
        CHECK(look({box(RADAR, 350, {700, 0, 120}, 20, 20, 25)}, {700, 0, 120}, {}, fp), 0);   // out of reach
        const Box arm = box(CRANE, 450, {250, 0, 420}, 400, 40, 30), mast = box(CRANE, 450, {-250, 0, 250}, 40, 40, 250);
        CHECK(look({arm, mast}, {200, 0, 420}, {}, fp), CRANE);                      // under the crane, looking up at its arm
        CHECK(look({arm, mast}, {-250, 0, 160}, {}, fp), CRANE); CHECK(look({arm, mast}, {400, 0, 120}, {}, fp), 0);
        const Box big = box(CRANE, 450, {350, 0, 200}, 100, 200, 200), small = box(UNIT, 350, {210, 0, 120}, 20, 20, 20);
        CHECK(look({big, small}, small.c, {}, fp), UNIT); CHECK(look({big, small}, {350, 150, 300}, {}, fp), CRANE);   // small one in front of a big one
        CHECK(look({box(UNIT, 350, {150, 0, 20}, 25, 25, 20)}, {150, 0, 20}, {box(9, 0, {0, 0, -10}, 900, 900, 10)}, fp), UNIT);   // at his feet, on a deck
    }
    CHECK(look({}, {100, 0, 0}), 0);
    puts(bad ? "f_look: FAILED" : "f_look: ok"); return bad != 0;
}
