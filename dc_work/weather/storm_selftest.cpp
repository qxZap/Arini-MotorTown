// offline check of plugins/storm_model.hpp: a week of weather
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <utility>
#include <vector>
#include "../../mt_loader/plugins/storm_model.hpp"
#include "../../mt_loader/plugins/storm_thunder.hpp"
#define BTNET_TEST
#include "../../mt_loader/plugins/storm_share.hpp"
#define CHECK(c) do { if (!(c)) { printf("SELFTEST FAILED: %s (line %d)\n", #c, __LINE__); return 1; } } while (0)
int main() {
    using namespace storm;
    const double T0 = 31e6; BtWeather a{}, b{}; a.size = b.size = sizeof a;
    double sumS = 0, sumB = 0, spawnStorm = 0, top = 0, meanSum = 0, step = 0; int n = 0, maxC = 0, jam = 0, quiet = 0, spells = 0; double gap = 0, longest = 0, rise = 0, bump = 0, moved = 0, rainStep = 0, dry = 0; Cell c[48], c2[48];
    for (double t = T0; t < T0 + 7 * 86400; t += 60) {
        const int k = cells(2, t, c, 16), s = cells(1, t, c, 48), s2 = cells(1, t + 60, c2, 48); dry += skyAt(t).ns == 0;
        if (s) { if (gap > 0) spells++; gap = 0; } else { quiet++; gap += 1; longest = (std::max)(longest, gap); }
        for (int i = 0; i < s; i++) for (int j = 0; j < s2; j++) if (c[i].id == c2[j].id) { const double d = hypot(c[i].x - c2[j].x, c[i].y - c2[j].y) / 100; CHECK(d < 2200); moved = (std::max)(moved, d); CHECK(c[i].r <= c[i].rmax); } sumS += s; sumB += k; maxC = (std::max)(maxC, (std::max)(s, k)); n++;
        for (auto& p : {std::pair<double, double>{-338181, -656}, {-1200000, 0}, {-1700000, 900000}}) {
            weatherAt(p.first, p.second, 40000, t, a); weatherAt(p.first, p.second, 40000, t, b);
            CHECK(memcmp(&a, &b, sizeof a) == 0);                       // the same everywhere
            CHECK(a.speed >= 0 && a.speed < 45 && fabs(a.wind[2]) < 2600 && a.fromDeg >= 0 && a.fromDeg < 360 && fabs(a.compassErr) < 190);
            weatherAt(p.first + 100, p.second, 40000, t + 0.05, b);     // 1 m and one tick on: no jumps
            CHECK(a.rain >= a.storm && a.rain <= 1 && (a.storm > 0 || a.rain < 0.45)); rainStep = (std::max)(rainStep, fabs(a.rain - b.rain));
            bump = (std::max)(bump, fabs(a.wind[2] - b.wind[2]) / 100); step = (std::max)(step, hypot(a.wind[0] - b.wind[0], a.wind[1] - b.wind[1]) / 100);
            top = (std::max)(top, a.speed); meanSum += a.mean; if (p.first > -400000) spawnStorm = (std::max)(spawnStorm, a.storm); jam += a.jam > 0.1;
        }
    }
    printf("a week: %.1f storms, %.1f banks alive on average (max %d), top wind %.1f m/s, mean %.1f, worst change per tick %.2f m/s, storm at spawn up to %.2f, failing %.1f %% of the time\n",
           sumS / n, sumB / n, maxC, top, meanSum / 3 / n, step, spawnStorm, 100.0 * jam / 3 / n);
    printf("storms: none at all %.0f %% of the time, %d spells, longest quiet %.1f h, fastest %.0f m a minute, up/down change per tick %.2f m/s\n", 100.0 * quiet / n, spells, longest / 60, moved, bump);
    printf("nothing anywhere %.0f %% of the time, rain changes by %.3f a tick at most\n", 100 * dry / n, rainStep);
    CHECK(sumS / n > 0.5 && sumS / n < 4 && dry / n > 0.3 && longest > 100 && spells > 20 && maxC < 30 && step < 1.5 && bump < 1.5 && rainStep < 0.02 && spawnStorm <= 0.35);
    CHECK(snowAt(-1200000, 0) > 0.8 && snowAt(-338181, -656) == 0 && altOf(SEA) == 0);
    double lit = 0; for (double d = -90; d <= 90; d += 0.5) { const double f = fogLight(d, 0.2); CHECK(f >= lit && (d < 0 || f == 1) && (d > -10 || f == 0.2)); lit = f; }
    S.force = 1; S.fx = 1e5; S.fy = 2e5; weatherAt(1e5, 2e5, SEA, T0, a); CHECK(a.storm > 0.99 && a.jam > 0.99);
    for (int i = 0; i < 4000; i++) { weatherAt(1e5 + 1500.0 * (i % 40), 2e5, SEA + 80000, T0 + i, a); rise += a.wind[2] * a.wind[2]; }
    printf("in the middle at 800 m: up/down currents rms %.1f m/s\n", sqrt(rise / 4000) / 100); CHECK(sqrt(rise / 4000) > 500 && a.upset[0] != 0);
    weatherAt(1e5 + 100 * S.stormRadius * 1.4, 2e5, SEA, T0, a); CHECK(a.storm == 0); S.force = 0;
    {   // giants: about 10 % of the map, mostly light rain, room between the cores; every shape turns up; one core's sea at a place at most
        int shapes = 0, seen = 0; double lo = 1e9, hi = 0, sum = 0; std::vector<double> had;
        for (double t = T0; t < T0 + 20 * 86400.0; t += 600) { const Sky k = skyAt(t); CHECK(k.nc < 40 && k.ns < 12);
            for (int i = 0; i < k.nc; i++) for (int j = 0; j < i; j++) if (hypot(k.c[i].x - k.c[j].x, k.c[i].y - k.c[j].y) < 90 * (k.c[i].r + k.c[j].r)) CHECK((std::min)(k.c[i].life, k.c[j].life) < 0.02);
            for (int q = 0; q < k.ns; q++) { const System& s = k.sys[q]; if (s.size != 2 || s.life < 0.99 || std::find(had.begin(), had.end(), s.id) != had.end()) continue;
                had.push_back(s.id); shapes |= 1 << s.shape; seen++; const double R = s.reach * s.L * 100, d = R / 60; double wet = 0, bad = 0;
                for (double y = -R; y < R; y += d) for (double x = -R; x < R; x += d) { double core; const double v = rainAt(s.x + x, s.y + y, t, &core); wet += lightIn(s, k.c, k.nc, s.x + x, s.y + y, t) > 0.06; bad += core > 0.45; CHECK(v >= core); }
                const double p = 100 * wet * d * d / 1e4 / MAP_M2; lo = (std::min)(lo, p); hi = (std::max)(hi, p); sum += p; CHECK(p > 4.5 && p < 19 && bad < 0.35 * wet); } }
        printf("giants: %d in 20 days, %.1f %% of the map on average (%.1f - %.1f)\n", seen, sum / seen, lo, hi); CHECK(seen > 100 && shapes == 255 && sum / seen > 8 && sum / seen < 13);
        S.force = 3; weatherAt(S.fx, S.fy, SEA, T0, a); CHECK(skyAt(T0).ns == 1 && skyAt(T0).sys[0].size == 2 && skyAt(T0).nc >= 2); S.force = 0; S.giantHours = 0; int g = 0; for (double t = T0; t < T0 + 86400; t += 600) { const Sky& k = skyAt(t); for (int i = 0; i < k.ns; i++) g += k.sys[i].size == 2; } CHECK(!g); S.giantHours = 2.5; }
    const auto t0 = std::chrono::steady_clock::now(); double sink = 0;
    for (int i = 0; i < 100000; i++) { weatherAt(-1200000 + i, 0, 0, T0 + i, a); sink += a.speed; }
    printf("weatherAt %.2f us (%.0f)\n", std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t0).count() / 1e5, sink);
    S.force = 3; const auto t1 = std::chrono::steady_clock::now(); for (int i = 0; i < 100000; i++) { weatherAt(i * 5.0, 0, 0, T0 + i * 0.05, a); sink += a.rain; }
    printf("weatherAt inside a giant, 20 a second: %.2f us (%.0f)\n", std::chrono::duration<double, std::micro>(std::chrono::steady_clock::now() - t1).count() / 1e5, sink); S.force = 0;
    {   // the shared weather: what a guest gets makes the host's storms, to the metre; nonsense changes nothing
        Settings h; h.seed = 77; h.windFrom = 123.45; h.stormChance = 1; h.giantHours = 1.5; h.giantPct = 14; h.mediumShare = 0.8; h.jam = 0; Settings g; g.stormRadius = 500; double utc = 0; const std::string m = share::pack(h, 31e6 + 0.123);
        CHECK(m.size() < btnet::kMaxText && share::unpack(m, g, utc) && fabs(utc - 31e6 - 0.123) < 0.001 && g.jam == 1);
        Cell p[48], q[48]; int seen = 0;
        for (double t = T0; t < T0 + 86400; t += 600) { S = h; const int k = cells(1, t, p, 48); S = g; CHECK(cells(1, t, q, 48) == k); for (int i = 0; i < k; i++) { seen++; CHECK(p[i].id == q[i].id && hypot(p[i].x - q[i].x, p[i].y - q[i].y) < 100 && fabs(p[i].r - q[i].r) < 1); } }
        CHECK(seen > 50); Settings before = g; std::string bad = m; bad.replace(bad.size() - 3, 3, "x 1");
        for (const std::string& b : {bad, m + " 1", std::string("w"), "w 1 9" + m.substr(m.find(' ', m.find(' ', 2) + 1)), std::string()}) CHECK(!share::unpack(b, g, utc));
        CHECK(memcmp(&before, &g, sizeof g) == 0); S = Settings(); printf("shared weather ok, message %zu characters\n", m.size());
    }
    {   // thunder: the same strikes however the time is cut up, sound at 343 m/s, louder when nearer, never the same recording twice running, loops only in the core
        S = Settings(); S.force = 3; weatherAt(S.fx, S.fy, SEA, T0, a); const Cell k = skyAt(T0).c[0]; std::vector<Bolt> one, many; int heard = 0, last = -1; double nearV = 0, farV = 9;
        for (int i = 0; i < 600; i++) bolts(T0 + i, T0 + i + 1, k.x, k.y, [&](const Bolt& q) { one.push_back(q); });
        for (int i = 0; i < 12000; i++) bolts(T0 + i * 0.05, T0 + (i + 1) * 0.05, k.x, k.y, [&](const Bolt& q) { many.push_back(q); });
        printf("strikes %zu, %zu\n", one.size(), many.size()); CHECK(one.size() > 60 && one.size() == many.size());
        for (const Bolt& q : one) for (double d : {60.0, 900.0, 3000.0, 9000.0, 14900.0, 15100.0}) { Clap o[2]; const int m = claps(q, d, last, o); CHECK(d < 15001 || !m); CHECK(d > 2200 || m);
            for (int i = 0; i < m; i++) CHECK(o[i].snd >= 0 && o[i].snd < CLAPS && o[i].vol > 0.02 && o[i].vol < 1.3 && o[i].pitch > 0.7 && o[i].pitch < 1.25);
            if (m) { CHECK(fabs(o[0].at - q.at - d / 343) < 1e-5 && o[0].snd != last); last = o[0].snd; heard++; if (d == 60) nearV = (std::max)(nearV, o[0].vol); if (d == 14900) farV = (std::min)(farV, o[0].vol); } }
        CHECK(nearV > 1 && farV < 0.3); BtWeather w{}; w.size = sizeof w; w.rain = 0.4; w.speed = 15; CHECK(ambience(w).rain == 0 && ambience(w).howl == 0); double r0 = 0;
        for (w.storm = 0.05; w.storm <= 1; w.storm += 0.05) { const Amb q = ambience(w); CHECK(q.rain >= r0 && q.howl <= 1); r0 = q.rain; } CHECK(r0 > 0.99);
        printf("thunder ok: %zu strikes in 10 min in a giant's core\n", one.size()); S = Settings();
    }
}
