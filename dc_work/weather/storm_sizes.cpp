// how big, how often, how long: the storm systems of plugins/storm_model.hpp over many days (29 Dec 2026). storm_sizes.exe [days]
//   first line: m2 of rain for a system of size 1 per shape -> kUnit in storm_model.hpp
#include <cstdio>
#include <cstdlib>
#include <map>
#include <vector>
#include "../../mt_loader/plugins/storm_model.hpp"
using namespace storm;
struct A { double wet = 0, core = 0; };
static A areaOf(const System& s, const Cell* c, int nc, double t, int n = 220) {
    const double R = s.reach * s.L * 100, d = 2 * R / n, m2 = d * d / 1e4; A a;
    for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) { const double x = s.x - R + (i + .5) * d, y = s.y - R + (j + .5) * d; double v = lightIn(s, c, nc, x, y, t), w = 0;
        for (int k = 0; k < nc; k++) if ((uint64_t)c[k].id / 8 == (uint64_t)s.id) w = (std::max)(w, inCell(c[k], x, y, 0.55, 1));
        a.wet += (std::max)(v, w) > 0.06 ? m2 : 0; a.core += w > 0.45 ? m2 : 0; }
    return a;
}
int main(int argc, char** v) {
    static const char* nm[] = {"line", "bow", "hook", "spiral", "blob", "cluster", "wave", "ring"}; const int days = argc > 1 ? atoi(v[1]) : 30; const double T0 = 31e6;
    double sum[8] = {0}; int cnt[8] = {0};
    for (int i = 0; cnt[0] < 12 || cnt[3] < 12 || cnt[7] < 12; i++) { System s; Cell c[48]; int n = 0; if (!makeSystem(2, (1ull << 42) + 64 * i, T0, T0 - 1500, 3000, 0, 0, 0, false, s, c, n, 48)) continue; sum[s.shape] += areaOf(s, c, 0, T0).wet / s.life / s.L / s.L; cnt[s.shape]++; }
    printf("kUnit"); for (int i = 0; i < 8; i++) printf(" %.2f", cnt[i] ? sum[i] / cnt[i] : 0); printf("\n");
    // every system once, at its widest
    struct B { double wet = 0, core = 0, first = 0, last = 0; int size = 0, shape = 0; }; std::map<double, B> all; double under[4] = {0}, any = 0, giant = 0, n = 0, cores = 0, most = 0, pct = 0, pctMax = 0;
    for (double t = T0; t < T0 + days * 86400.0; t += 120) {
        const Sky k = skyAt(t); n++; any += k.ns > 0; cores += k.nc; most = (std::max)(most, (double)k.nc); bool g = false; double sumWet = 0; static bool ge = false;
        for (int i = 0; i < k.ns; i++) { const A a = areaOf(k.sys[i], k.c, k.nc, t, 90); B& b = all[k.sys[i].id]; if (!b.first) b.first = t; b.last = t; b.wet = (std::max)(b.wet, a.wet); b.core = (std::max)(b.core, a.core); b.size = k.sys[i].size; b.shape = k.sys[i].shape; g |= b.size == 2 && a.wet > 0; sumWet += a.wet; }
        giant += g; for (int i = 0; i < k.ns; i++) ge |= k.sys[i].size == 2 && k.sys[i].life > 0.5; if (fmod(t - T0, 14400) >= 14280) { under[0]++; under[1] += ge; ge = false; } pct += sumWet / MAP_M2; pctMax = (std::max)(pctMax, sumWet / MAP_M2);
    }
    const double lim[] = {0, 0.5, 1, 2, 4, 7, 10, 100}; printf("rain area at its widest, %% of the map | per 24 h | km2 | min alive\n");
    for (int q = 0; q < 7; q++) { int m = 0; double life = 0, a0 = 1e18, a1 = 0; for (auto& e : all) { const double p = 100 * e.second.wet / MAP_M2; if (p < lim[q] || p >= lim[q + 1]) continue; m++; life += e.second.last - e.second.first; a0 = (std::min)(a0, e.second.wet); a1 = (std::max)(a1, e.second.wet); }
        printf("  %4.1f - %4.1f  %5.1f  %4.0f - %4.0f  %3.0f\n", lim[q], lim[q + 1], (double)m / days, m ? a0 / 1e6 : 0, a1 / 1e6, m ? life / m / 60 : 0); }
    for (int z = 0; z < 3; z++) { int m = 0; double p = 0, lo = 1e9, hi = 0, c = 0; int sh[8] = {0}; for (auto& e : all) if (e.second.size == z) { const double w = 100 * e.second.wet / MAP_M2; m++; p += w; lo = (std::min)(lo, w); hi = (std::max)(hi, w); c += e.second.core / e.second.wet; sh[e.second.shape]++; }
        printf("%s: %.1f a day, %.1f %% of the map (%.1f - %.1f), %.0f %% of it violent;", z == 2 ? "giants" : z ? "medium" : "small", (double)m / days, p / m, lo, hi, 100 * c / m); for (int i = 0; i < 8; i++) printf(" %s %d", nm[i], sh[i]); printf("\n"); }
    printf("a giant on the map at some time in %.0f %% of 4 h evenings\n", 100 * under[1] / under[0]); printf("something somewhere %.0f %% of the time, a giant %.0f %%, cores alive %.1f (most %.0f), of the map under rain %.1f %% on average, %.1f %% at most\n", 100 * any / n, 100 * giant / n, cores / n, most, 100 * pct / n, 100 * pctMax);
    const double pl[][2] = {{-2100000, -1300000}, {-338181, -656}, {-842265, 1153185}, {-92275, -145336}, {-1700000, 900000}}; static const char* pn[] = {"Mangalia", "spawn", "Dasa", "Jeju airport", "open sea"};
    for (int p = 0; p < 5; p++) { double wet = 0, core = 0, run = 0, best = 0, crun = 0, cbest = 0; int ev = 0, hit = 0; bool in4 = false; 
        for (double t = T0; t < T0 + days * 86400.0; t += 60) { double c; const double r = rainAt(pl[p][0], pl[p][1], t, &c); wet += r > .06; core += c > .45; run = r > .06 ? run + 1 : 0; best = (std::max)(best, run); crun = c > .45 ? crun + 1 : 0; cbest = (std::max)(cbest, crun); in4 |= r > .06; if (fmod(t - T0, 14400) >= 14340) { ev++; hit += in4; in4 = false; } }
        printf("%-13s rain %.1f %% of the time (longest %.0f min), a core %.1f %% (longest %.0f min), rained on in %.0f %% of 4 h evenings\n", pn[p], wet / days / 14.4, best, core / days / 14.4, cbest, 100.0 * hit / ev); }
}
