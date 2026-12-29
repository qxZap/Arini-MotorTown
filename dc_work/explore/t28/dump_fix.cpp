// dump_fix.cpp <n>: the pieces of n codes of the two ships the hotfix changes, in mass_check.py's form
#include "fix1/explore_decks.hpp"
#include "fix1/explore_wrecks_cfg.inc"
#include <cstdio>
#include <cstdlib>
#include <cstring>
using namespace decks;
int main(int, char** v) { for (const Cfg& f : kCfg) if (!strcmp(f.id, "ghostbig") || !strcmp(f.id, "tanker")) for (int c = 0; c < atoi(v[1]); c++) {
    char b[40]; sprintf_s(b, "%s/%04d", f.id, c); const uint64_t s = seedOf(b); Maze m = draw(f, s); Fit o; fit(f, m, s, o); bool first = true; float q[3];
    printf("MAZE {\"site\": \"%s\", \"code\": %d, \"put\": [", f.id, c); for (int u = 0; u < kUnits; u++) for (auto& p : o.list[u]) { printf("%s[%d,%.0f,%.0f,%.0f,%.0f]", first ? "" : ",", u, p.x, p.y, p.z, p.yaw); first = false; } for (int w = 0; w < 2; w++) printf(",[%d,%.0f,%.0f,%.0f,%.0f]", uWheel, o.wheel[w].x, o.wheel[w].y, o.wheel[w].z, o.wheel[w].yaw);
    printf("], \"rooms\": ["); first = true; for (int a = 0; a < N; a++) if (m.room[a]) { mid(f, a, q); printf("%s[%.0f,%.0f,%.0f]", first ? "" : ",", q[0], q[1], q[2]); first = false; }
    printf("], \"hide\": ["); for (int h = 0; h < HIDE; h++) printf("%s[%.0f,%.0f,%.0f]", h ? "," : "", o.hide[h][0], o.hide[h][1], o.hide[h][2]);
    printf("], \"wheel\": ["); for (int w = 0; w < 2; w++) printf("%s[%.0f,%.0f,%.0f]", w ? "," : "", o.wheel[w].x, o.wheel[w].y, o.wheel[w].z);
    printf("], \"ways\": ["); for (int i = 0; i < f.nways; i++) { mid(f, at(f.way[i].d, f.way[i].c, f.way[i].r), q); printf("%s[%.0f,%.0f,%.0f]", i ? "," : "", q[0], q[1], q[2]); } printf("]}\n"); } }
