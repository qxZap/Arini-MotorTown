// The weather radar's page without the game: runs radar_page.hpp on the real sea maps and the real storm model, checks its rules,
// and writes what it draws (one line a picture or a text) for render_page.py.   radar_dump.exe <plugins dir> <out dir>
#include <cassert>
#include <fstream>
#include <windows.h>
#define SEA_EXPORT_TEST
#include "../../mt_loader/plugins/sea_export.hpp"
#include "../../mt_loader/plugins/radar_page.hpp"
#define CHECK(x) do { if (!(x)) { printf("FAILED line %d: %s\n", __LINE__, #x); return 1; } } while (0)
static double T; static std::vector<seaexport::Storm> st;
static bool seaAt(double x, double y, BtSea& s) {   // = BT_SeaAt
    double var, d, A, g; seaexport::at(x, y, st.data(), (int)st.size(), var, s.driftX, s.driftY); sea::shoreAt(x, y, d, A, g); s.land = d < 1; s.height = 4 * sqrt(var) / 100; return true; }
struct Dump : radar::Painter {
    std::ofstream f; int pics = 0, texts = 0; bool out = false; const double* clip = nullptr;
    void pic(radar::Tex t, double x, double y, double w, double h, double u, double v, double uw, double vh, radar::Col c, double deg) override {
        pics++; if (f.is_open()) f << "P " << t << ' ' << x << ' ' << y << ' ' << w << ' ' << h << ' ' << u << ' ' << v << ' ' << uw << ' ' << vh << ' ' << c.r << ' ' << c.g << ' ' << c.b << ' ' << c.a << ' ' << deg << '\n';
        if (x + w < -40 || y + h < -40 || x > 1960 || y > 1120 || !(w > 0) || !(h > 0) || !(u >= -1e-6 && u + uw <= 1 + 1e-6 && v >= -1e-6 && v + vh <= 1 + 1e-6)) out = true; }
    void text(const wchar_t* s, double x, double y, double px, radar::Col c, int al) override { texts++; if (f.is_open()) { f << "T " << x << ' ' << y << ' ' << px << ' ' << c.r << ' ' << c.g << ' ' << c.b << ' ' << c.a << ' ' << al << ' '; for (; *s; s++) f << (char)*s; f << '\n'; } }
};
static void storms() { st.clear(); for (auto& c : radar::aliveAt(1, T)) st.push_back(seaexport::stormAt(BtStorm{c.x, c.y, c.r, c.life, c.to}, 4)); }
int main(int n, char** a) {
    CHECK(n == 3); const std::string p = a[1], o = a[2]; auto w = [](std::string s) { return std::wstring(s.begin(), s.end()); };
    CHECK(sea::loadLevels(w(p + "/sea_levels.bin").c_str())); CHECK(sea::loadShore(w(p + "/sea_shore.bin").c_str()));
    const double am[6] = {20, 15.1, 11.1, 8, 5.8, 4.4}; for (double v : am) sea::list.push_back(gerstner::make(1000, v, 0, 1, 0));
    // a real moment with three storms: the first one the model has after 29 Dec 2026 00:00 UTC, with the shipped settings
    auto inside = [](const storm::System& s) { return s.life > 0.8 && s.x > -2000000 && s.x < 1300000 && fabs(s.y) < 1400000; };
    T = 362 * 86400.0; for (; T < 380 * 86400.0; T += 60) { int in = 0, giants = 0; for (auto& s : radar::systemsAt(T)) { in += inside(s); giants += s.size == 2; } if (in >= 3 && !giants) break; }
    printf("moment: %.0f s (%.2f days after 29 Dec)\n", T, T / 86400 - 362); storms();
    for (auto& c : radar::aliveAt(1, T)) printf("  storm at %.0f %.0f, %.0f m, strength %.2f\n", c.x, c.y, c.r, c.life);
    // ---- rules ----
    radar::zoom = 5; radar::cx = -500000; radar::cy = 300000; radar::clampView();
    CHECK(fabs(radar::xw(radar::wx(123456)) - 123456) < 1e-3 && fabs(radar::yw(radar::wy(-98765)) + 98765) < 1e-3);
    { const double x = radar::xw(300), y = radar::yw(400); radar::zoomAt(1.25, 300, 400); CHECK(fabs(radar::xw(300) - x) < 1 && fabs(radar::yw(400) - y) < 1); }   // the place under the mouse stays under it
    radar::zoom = 0.1; radar::cx = 9e9; radar::clampView(); CHECK(radar::zoom == 1 && fabs(radar::cx - (radar::MAP_X0 + radar::MAP_X1) / 2) < 1);
    // the drawn bars cover the area the weather itself has, a giant included, and stay in the map; never too many of them
    double giantT = 0; for (double t = T; !giantT && t < T + 5 * 86400; t += 120) for (auto& s : radar::systemsAt(t)) if (s.size == 2 && s.life > 0.98 && s.shape == storm::HOOK && s.x > -1700000 && s.x < 900000 && fabs(s.y) < 1200000) giantT = t;
    CHECK(giantT > 0);
    for (double t : {T, giantT}) for (double zm : {1.0, 2.5, 9.0}) {
        storm::System b{}; for (auto& s : radar::systemsAt(t)) if (s.area > b.area && inside(s)) b = s;
        radar::cx = b.x; radar::cy = b.y; radar::zoom = zm; radar::clampView(); radar::Grid g; while (!g.full) g.work(64, [&](double x, double y) { return storm::rainAt(x, y, t); });
        radar::Area A; radar::retrace(A, t, 900, [&](double x, double y) { return g.at(x, y) >= 0.06 ? 0 : -1; }); double area = 0, real = 0, seen = 0;
        for (auto& q : A.bars) { area += (q.x1 - q.x0) * q.h; CHECK(q.x0 >= radar::MX - .01 && q.x1 <= radar::MX + radar::MW + .01 && q.y >= radar::MY - .01 && q.y + q.h <= radar::MY + radar::MH + .01); }
        for (double y = radar::MY; y < radar::MY + radar::MH; y += 2) for (double x = radar::MX; x < radar::MX + radar::MW; x += 2) if (radar::xw(x) > radar::MAP_X0 && radar::xw(x) < radar::MAP_X1) { seen += 4; real += storm::rainAt(radar::xw(x), radar::yw(y), t) >= 0.06 ? 4 : 0; }
        printf("  rain drawn / real at zoom %.1f: %.3f of the %.0f %% that is under rain, %zu bars\n", zm, area / real, 100 * real / seen, A.bars.size()); CHECK(fabs(area / real - 1) < 0.05 && A.bars.size() < 1000);
    }
    // ---- the pictures ----
    storm::Cell big{}; for (auto& c : radar::aliveAt(1, T)) if (c.life > big.life && c.x > -1900000 && c.x < 1300000 && fabs(c.y) < 1500000) big = c; CHECK(big.r > 0); radar::Own own{true, big.x - 420000, big.y + 260000, 40}; const double T1 = T;
    double worst = 0;
    struct Shot { const char* n; bool l[3]; double zoom; int at; bool back; } shots[] = {{"1_all", {1, 1, 1}, 1, 0, 0}, {"2_weather", {1, 0, 0}, 3, 1, 0}, {"3_wind", {0, 1, 0}, 3, 1, 0}, {"4_water", {0, 0, 1}, 1, 0, 0}, {"5_close", {1, 1, 1}, 7, 1, 1}, {"6_giant", {1, 1, 1}, 1, 2, 0}, {"7_giant_in", {1, 1, 1}, 5, 2, 0}};
    for (auto& s : shots) {
        T = s.at == 2 ? giantT : T1; storms(); storm::System gi{}; for (auto& q : radar::systemsAt(T)) if (q.size == 2) gi = q;
        radar::opened(); radar::winds.clear(); radar::waters.clear(); Dump d; radar::In in; in.back = s.back; radar::frame(d, 1920, 1080, in, own, seaAt, T, 0);
        for (int i = 0; i < 3; i++) radar::layer[i] = s.l[i]; radar::zoom = s.zoom; if (s.at) { radar::cx = (big.x + own.x) / 2; radar::cy = (big.y + own.y) / 2; } if (s.at == 2) { radar::cx = gi.x; radar::cy = gi.y; } radar::clampView();
        if (s.at == 1) { in.mx = radar::winX + radar::wx(big.x); in.my = radar::winY + radar::wy(big.y) + 14; }
        for (int i = 0; i < 240; i++) { T += 1 / 60.0; d.pics = d.texts = 0; if (i == 239) d.f.open(o + "/" + s.n + ".txt"); radar::frame(d, 1920, 1080, in, own, seaAt, T, 1 / 60.0); }
        LARGE_INTEGER q0, q1, fq; QueryPerformanceFrequency(&fq); d.f.close(); QueryPerformanceCounter(&q0); worst = 0; for (int i = 0; i < 300; i++) { T += 1 / 60.0; LARGE_INTEGER a0, a1; QueryPerformanceCounter(&a0); radar::frame(d, 1920, 1080, in, own, seaAt, T, 1 / 60.0); QueryPerformanceCounter(&a1); worst = (std::max)(worst, (a1.QuadPart - a0.QuadPart) * 1e6 / fq.QuadPart); } QueryPerformanceCounter(&q1);
        printf("  %-10s %d pictures, %d texts, %.0f us a frame without the engine, worst %.0f\n", s.n, d.pics / 300, d.texts / 300, (q1.QuadPart - q0.QuadPart) * 1e6 / fq.QuadPart / 300, worst); CHECK(!d.out);
    }
    // ---- ten real storms, each in the middle of its life, a different shape each time as long as there are any ----
    {   std::vector<double> had; int per[8] = {0}, got = 0; double t = 31e6; static const char* nm[] = {"line", "bow", "hook", "spiral", "blob", "cluster", "wave", "ring"};
        const int want[10] = {2, 2, 1, 2, 0, 2, 1, 2, 2, 1};   // giants and medium ones mostly
        for (; got < 10; t += 300) { CHECK(t < 31e6 + 60 * 86400.0); for (auto& s : radar::systemsAt(t)) if (got < 10 && s.life > 0.98 && s.size == want[got] && per[s.shape] <= got / 8 && fabs(s.x + 350000) < 1300000 && fabs(s.y) < 1300000 && std::find(had.begin(), had.end(), s.id) == had.end()) {
            had.push_back(s.id); per[s.shape]++; T = t; storms(); radar::opened(); radar::In in; radar::Own none; Dump d; radar::frame(d, 1920, 1080, in, none, seaAt, T, 0); radar::layer[0] = true; radar::layer[1] = radar::layer[2] = false;
            radar::cx = s.x; radar::cy = s.y; radar::zoom = s.size == 2 ? 1.6 : s.size ? 3 : 5; radar::clampView(); for (int i = 0; i < 8; i++) { T += 1 / 60.0; if (i == 7) d.f.open(o + "/shape_" + std::to_string(got) + ".txt"); radar::frame(d, 1920, 1080, in, none, seaAt, T, 1 / 60.0); }
            double wet = 0; const double R = s.reach * s.L * 100; for (double y = -R; y < R; y += R / 100) for (double x = -R; x < R; x += R / 100) wet += storm::lightIn(s, nullptr, 0, s.x + x, s.y + y, T) > 0.06 ? R / 100 * R / 100 / 1e10 : 0;
            printf("SHAPE %d %s %s, %.0f km2, %.1f %% of the map\n", got, s.size == 2 ? "Giant" : s.size ? "Medium" : "Small", nm[s.shape], wet, wet * 1e6 / storm::MAP_M2 * 100); got++; } }
        T = T1; storms(); }
    // ---- clicks ----
    Dump d; radar::In in; radar::opened(); radar::winX = -1; for (auto& l : radar::layer) l = true; in.down = true; in.mx = 400 + radar::SX + 20; in.my = 140 + radar::MY + 10;
    CHECK(radar::frame(d, 1920, 1080, in, own, seaAt, T, .01) == 0 && radar::layer[0]);                 // still held from before: not a click
    in.down = false; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); in.down = true; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); CHECK(!radar::layer[0] && radar::layer[1]);
    in.down = false; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); in.down = true; in.mx = 400 + 1120 - 40; in.my = 140 + 30; CHECK(radar::frame(d, 1920, 1080, in, own, seaAt, T, .01) == 1);
    in.down = false; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); in.down = true; in.mx = 800; in.my = 500; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); const double c0 = radar::cx; in.mx = 850; radar::frame(d, 1920, 1080, in, own, seaAt, T, .01); CHECK(radar::cx < c0);
    printf("OK\n"); return 0;
}
