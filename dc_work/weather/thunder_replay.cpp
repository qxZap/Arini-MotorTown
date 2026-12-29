// what a player could hear on 29 Dec 2026, 01:22 session (camera from the plugin's log), with the shipped rules and with storm_thunder.hpp.
// thunder_replay.exe <out dir>: numbers on stdout; before.txt / after.txt / amb.txt for the preview mix (seconds from the start of his stay in the core)
#include <cstdio>
#include <vector>
#include <string>
#include "../../mt_loader/plugins/storm_thunder.hpp"
using namespace storm;
struct P { double t, x, y, z; };
static const double D0 = 1798498800.0 - 1767225600.0;   // the plugin counts from 1 Jan 2026. 28 Dec 2026 23:00 UTC = 01:00 local, 29 Dec
static double at(int m, double s) { return D0 + m * 60 + s; }
static double lost, far2;
int main(int, char** v) {
    const P tr[] = {{at(32, 14), -339605, -7457, -22000}, {at(32, 53), -1090257, 1939521, -21500}, {at(33, 14), -1090257, 1939521, -21500}, {at(33, 26), -1029169, 2006033, -21300}, {at(34, 14), -1029141, 2010652, -21300}, {at(34, 48), -1029141, 2010652, -21300}};
    auto cam = [&](double t) { int i = 1; while (i < 5 && t > tr[i].t) i++; const double u = i == 1 ? 0 : clamp01((t - tr[i - 1].t) / (tr[i].t - tr[i - 1].t)); return P{t, tr[i - 1].x + u * (tr[i].x - tr[i - 1].x), tr[i - 1].y + u * (tr[i].y - tr[i - 1].y), -21300}; };
    const double T0 = at(33, 8), T1 = at(34, 48); BtWeather w{};
    printf("check against the log (01:33:14 rain 0.15 storm 0.00; 01:34:14 rain 0.84 storm 0.84):");
    for (double t : {at(33, 14), at(34, 14)}) { const P c = cam(t); weatherAt(c.x, c.y, c.z, t, w); printf("  %.2f/%.2f", w.rain, w.storm); } printf("\n");
    // shipped: the two nearest cores within sight, one pending thunder that every new strike replaces
    auto shipped = [&](double a, double b, auto pos, FILE* f, int* n) {
        double boom = -1, bd = 0; int64_t last[2] = {0, 0}; for (double t = a - 60; t < b; t += 0.05) { const P c = pos(t); const Sky& k = skyAt(t); int o[2] = {-1, -1}; double od[2] = {1e18, 1e18};
            for (int i = 0; i < k.nc; i++) { const double d = hypot(k.c[i].x - c.x, k.c[i].y - c.y) / 100; if (d < od[0]) { od[1] = od[0]; o[1] = o[0]; od[0] = d; o[0] = i; } else if (d < od[1]) { od[1] = d; o[1] = i; } }
            for (int q = 0; q < 2; q++) { if (o[q] < 0 || od[q] > 6100) continue; const Cell& e = k.c[o[q]]; if (e.life < 0.3) continue; const int64_t m = (int64_t)floor(t / 4); const uint64_t id = (uint64_t)m ^ (uint64_t)e.id; if (m == last[q]) continue;
                if (rnd(id, 90) >= 0.55) { last[q] = m; continue; } if (t < (m + 0.75 * rnd(id, 91)) * 4) continue; last[q] = m;
                const bool g = rnd(id, 95) < 0.55; const double an = 6.283 * rnd(id, 92), r = e.r * (g ? 0.75 : 0.6) * sqrt(rnd(id, 93)), hx = sin(e.to), hy = -cos(e.to), wx = e.x + 100 * (r * cos(an) * hx - r * sin(an) * hy), wy = e.y + 100 * (r * cos(an) * hy + r * sin(an) * hx);
                if (boom > 0 && t >= a) n[3]++; if (t >= a) n[0]++; bd = hypot(hypot(wx - c.x, wy - c.y) / 100, g ? 0 : 900); boom = t + bd / 343; }
            if (boom > 0 && t >= boom) { boom = -1; if (t >= a) { n[1]++; n[2] += bd < 900; if (f) fprintf(f, "%.3f %s %.3f %.3f 0\n", t - a, bd < 900 ? "old_Near" : bd < 4000 ? "old_Mid" : "old_Far", 1 - 0.8 * bd / 12000, 1.0); } } } };
    auto fresh = [&](double a, double b, auto pos, FILE* f, int* n) {
        std::vector<Clap> q; int last = -1; for (double t = a - 60; t < b; t += 0.05) { const P c = pos(t); bolts(t - 0.05, t, c.x, c.y, [&](const Bolt& s) { Clap o[2]; const double d = boltDist(s, c.x, c.y); const int m = claps(s, d, last, o); if (m) last = o[0].snd; if (t >= a) n[0]++; for (int i = 0; i < m; i++) if (o[i].at >= a && o[i].at < b) { if (!i) { n[1]++; n[2] += o[0].snd < NEARN; } if (f) fprintf(f, "%.3f %ls %.3f %.3f %.0f\n", o[i].at - a, kClap[o[i].snd], o[i].vol, o[i].pitch, o[i].lp); } }); } };
    const std::string O = v[1]; int a[4] = {0}, b[4] = {0}; FILE* f = fopen((O + "/before.txt").c_str(), "w"); shipped(T0, T1, cam, f, a); fclose(f); f = fopen((O + "/after.txt").c_str(), "w"); fresh(T0, T1, cam, f, b); fclose(f);
    f = fopen((O + "/amb.txt").c_str(), "w"); for (double t = T0; t < T1; t += 0.1) { const P c = cam(t); weatherAt(c.x, c.y, c.z, t, w); const Amb m = ambience(w); fprintf(f, "%.2f %.3f %.3f %.3f %.3f\n", t - T0, m.rain, m.howl, m.pitch, w.rain); } fclose(f);
    printf("his 100 s in the storm: shipped %d strikes, %d heard, %d of them near, %d lost (overwritten); new %d strikes, %d heard, %d near\n", a[0], a[1], a[2], a[3], b[0], b[1], b[2]);
    {   // single strikes for the ear: flash at 2 s (near, 300 m), 30 s (middle, 2.2 km), 62 s (far, 8 km), then two more near ones at 100 s and 125 s
        FILE* p = fopen((O + "/strikes_before.txt").c_str(), "w"), *q = fopen((O + "/strikes_after.txt").c_str(), "w"); const double T[] = {2, 30, 62, 100, 125}, D[] = {300, 2200, 8000, 300, 450}; int last = -1;
        for (int i = 0; i < 5; i++) { fprintf(p, "%.3f %s %.3f 1 0\n", T[i] + D[i] / 343, D[i] < 900 ? "old_Near" : D[i] < 4000 ? "old_Mid" : "old_Far", 1 - 0.8 * D[i] / 12000);
            Clap o[2]; int m = 0; for (uint64_t h = 4242 + i * 97; !m; h++) { Bolt b{}; b.at = T[i]; b.h = h; m = claps(b, D[i], last, o); } last = o[0].snd; for (int k = 0; k < m; k++) fprintf(q, "%.3f %ls %.3f %.3f %.0f\n", o[k].at, kClap[o[k].snd], o[k].vol, o[k].pitch, o[k].lp); }
        fclose(p); fclose(q);
    }
    // the wide rain of giants: a spot in the light rain at least 3 km from every core
    int ga[4] = {0}, gb[4] = {0}, spots = 0, sa[4] = {0}, sb[4] = {0}, cs = 0; const double T = 31e6;
    for (int i = 0; i < 4000 && (spots < 60 || cs < 60); i++) { const double t = T + i * 1800.0; const Sky k = skyAt(t);
        for (int s = 0; s < k.ns; s++) if (k.sys[s].size == 2 && k.sys[s].life > 0.6 && spots < 60) for (int j = 0; j < k.sys[s].n; j++) { const double x = k.sys[s].x + 100 * k.sys[s].L * k.sys[s].nx[j], y = k.sys[s].y + 100 * k.sys[s].L * k.sys[s].ny[j]; double m = 1e9; for (int c = 0; c < k.nc; c++) m = (std::min)(m, hypot(k.c[c].x - x, k.c[c].y - y) / 100); if (m < 3000 || rainAt(x, y, t) < 0.12) continue; auto pos = [&](double q) { return P{q, x, y, -21300}; }; shipped(t, t + 180, pos, nullptr, ga); fresh(t, t + 180, pos, nullptr, gb); spots++; break; }
        for (int c = 0; c < k.nc && cs < 60; c++) if (k.c[c].life > 0.7) { const double x = k.c[c].x, y = k.c[c].y; auto pos = [&](double q) { return P{q, x, y, -21300}; }; shipped(t, t + 180, pos, nullptr, sa); fresh(t, t + 180, pos, nullptr, sb); cs++; break; } }
    printf("thunder heard per minute (near)      shipped        new\n  a giant's wide rain, core > 3 km  %5.1f (%.1f)  %5.1f (%.1f)   [%d spots]\n  a core's middle                   %5.1f (%.1f)  %5.1f (%.1f)   [%d cores], shipped lost %.0f %%\n", ga[1] / 3.0 / spots, ga[2] / 3.0 / spots, gb[1] / 3.0 / spots, gb[2] / 3.0 / spots, spots, sa[1] / 3.0 / cs, sa[2] / 3.0 / cs, sb[1] / 3.0 / cs, sb[2] / 3.0 / cs, cs, 100.0 * sa[3] / (std::max)(1, sa[0]));
}
