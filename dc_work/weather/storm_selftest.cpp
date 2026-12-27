// offline check of plugins/storm_model.hpp: a week of weather
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <utility>
#include "../../mt_loader/plugins/storm_model.hpp"
#define CHECK(c) do { if (!(c)) { printf("SELFTEST FAILED: %s (line %d)\n", #c, __LINE__); return 1; } } while (0)
int main() {
    using namespace storm;
    const double T0 = 31e6; BtWeather a{}, b{}; a.size = b.size = sizeof a;
    double sumS = 0, sumB = 0, spawnStorm = 0, top = 0, meanSum = 0, step = 0; int n = 0, maxC = 0, jam = 0, quiet = 0, spells = 0; double gap = 0, longest = 0, rise = 0, bump = 0, moved = 0; Cell c[16], c2[16];
    for (double t = T0; t < T0 + 7 * 86400; t += 60) {
        const int k = cells(2, t, c, 16), s = cells(1, t, c, 16), s2 = cells(1, t + 60, c2, 16);
        if (s) { if (gap > 0) spells++; gap = 0; } else { quiet++; gap += 1; longest = (std::max)(longest, gap); }
        for (int i = 0; i < s; i++) for (int j = 0; j < s2; j++) if (c[i].id == c2[j].id) { const double d = hypot(c[i].x - c2[j].x, c[i].y - c2[j].y) / 100; CHECK(d > 200 && d < 1500); moved = (std::max)(moved, d); CHECK(c[i].r <= c[i].rmax); } sumS += s; sumB += k; maxC = (std::max)(maxC, (std::max)(s, k)); n++;
        for (auto& p : {std::pair<double, double>{-338181, -656}, {-1200000, 0}, {-1700000, 900000}}) {
            weatherAt(p.first, p.second, 40000, t, a); weatherAt(p.first, p.second, 40000, t, b);
            CHECK(memcmp(&a, &b, sizeof a) == 0);                       // the same everywhere
            CHECK(a.speed >= 0 && a.speed < 45 && fabs(a.wind[2]) < 2600 && a.fromDeg >= 0 && a.fromDeg < 360 && fabs(a.compassErr) < 190);
            weatherAt(p.first + 100, p.second, 40000, t + 0.05, b);     // 1 m and one tick on: no jumps
            bump = (std::max)(bump, fabs(a.wind[2] - b.wind[2]) / 100); step = (std::max)(step, hypot(a.wind[0] - b.wind[0], a.wind[1] - b.wind[1]) / 100);
            top = (std::max)(top, a.speed); meanSum += a.mean; if (p.first > -400000) spawnStorm = (std::max)(spawnStorm, a.storm); jam += a.jam > 0.1;
        }
    }
    printf("a week: %.1f storms, %.1f banks alive on average (max %d), top wind %.1f m/s, mean %.1f, worst change per tick %.2f m/s, storm at spawn up to %.2f, failing %.1f %% of the time\n",
           sumS / n, sumB / n, maxC, top, meanSum / 3 / n, step, spawnStorm, 100.0 * jam / 3 / n);
    printf("storms: none at all %.0f %% of the time, %d spells, longest quiet %.1f h, fastest %.0f m a minute, up/down change per tick %.2f m/s\n", 100.0 * quiet / n, spells, longest / 60, moved, bump);
    CHECK(sumS / n > 0.2 && sumS / n < 1.5 && 1.0 * quiet / n > 0.4 && longest > 120 && spells > 20 && maxC < 16 && step < 1.5 && bump < 1.5 && spawnStorm <= 0.35);
    CHECK(snowAt(-1200000, 0) > 0.8 && snowAt(-338181, -656) == 0 && altOf(SEA) == 0);
    S.force = 1; S.fx = 1e5; S.fy = 2e5; weatherAt(1e5, 2e5, SEA, T0, a); CHECK(a.storm > 0.99 && a.jam > 0.99);
    for (int i = 0; i < 4000; i++) { weatherAt(1e5 + 1500.0 * (i % 40), 2e5, SEA + 80000, T0 + i, a); rise += a.wind[2] * a.wind[2]; }
    printf("in the middle at 800 m: up/down currents rms %.1f m/s\n", sqrt(rise / 4000) / 100); CHECK(sqrt(rise / 4000) > 500 && a.upset[0] != 0);
    weatherAt(1e5 + 100 * S.stormRadius * 1.4, 2e5, SEA, T0, a); CHECK(a.storm == 0); S.force = 0;
    const auto t0 = std::chrono::steady_clock::now(); double sink = 0;
    for (int i = 0; i < 100000; i++) { weatherAt(-1200000 + i, 0, 0, T0 + i, a); sink += a.speed; }
    printf("weatherAt %.2f us (%.0f)\n", std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / 1e5, sink);
}
