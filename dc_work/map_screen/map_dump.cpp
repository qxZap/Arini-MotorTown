// The Map Screen's page and its own screen without the game: checks the rules and writes what they draw, for render_map.py.   map_dump.exe <out dir>
#include <fstream>
#include "../../mt_loader/plugins/map_page.hpp"
#define CHECK(x) do { if (!(x)) { printf("FAILED line %d: %s\n", __LINE__, #x); return 1; } } while (0)
using namespace radar;
struct Dump : Painter {
    std::ofstream f; int n = 0; bool out = false; double w = 1920, h = 1080, ownX = -1, ownY = -1; bool seenOwn = false;
    void pic(Tex t, double x, double y, double pw, double ph, double u, double v, double uw, double vh, Col c, double deg) override {
        n++; if (f.is_open()) f << "P " << t << ' ' << x << ' ' << y << ' ' << pw << ' ' << ph << ' ' << u << ' ' << v << ' ' << uw << ' ' << vh << ' ' << c.r << ' ' << c.g << ' ' << c.b << ' ' << c.a << ' ' << deg << '\n';
        if (t == KINDS) { ownX = x + pw / 2; ownY = y + ph / 2; } if (x + pw < 0 || y + ph < 0 || x > w || y > h || !(pw > 0) || !(u >= -1e-6 && u + uw <= 1 + 1e-6 && v >= -1e-6 && v + vh <= 1 + 1e-6)) out = true; }
    void text(const wchar_t* s, double x, double y, double px, Col c, int al) override { n++; if (f.is_open()) { f << "T " << x << ' ' << y << ' ' << px << ' ' << c.r << ' ' << c.g << ' ' << c.b << ' ' << c.a << ' ' << al << ' '; for (; *s; s++) f << (char)*s; f << '\n'; } }
};
int main(int argc, char** a) {
    CHECK(argc == 2); const std::string o = a[1];
    // what is what: our own, vanilla's, and the player list's row names
    struct { const char* n; double s; int k; } is[] = {{"Plane_Cessna_Kd1_C", 20, PLANE}, {"C0731_Airliner", 0, PLANE}, {"Helicopter_Mi8Kd_C", 30, HELI}, {"C0732_HeliLab", 0, HELI}, {"Boat_Speedy_Kd01_C", 9, BOAT}, {"Ship_OilTanker01_C", 170, BOAT}, {"C0705_OilTanker", 0, BOAT},
        {"C0706_GrainCarrier", 0, BOAT}, {"C0715_CarFerry", 0, BOAT}, {"C0711_Submarine", 0, BOAT}, {"C0720_CoasterCargo", 0, BOAT}, {"Jemusi_Tanker_C", 10.5, TRUCK}, {"Kuda_Flatbed_4x2_C", 10, TRUCK}, {"EnfoGT_C", 6.4, CAR}, {"Gunthoo_C", 2.7, BIKE}, {"Kart_01_C", 2.6, CAR}, {"None", 0, FOOT}, {"", 0, FOOT}};
    for (auto& i : is) if (kindOf(i.n, i.s) != i.k) { printf("FAILED: %s is %d, not %d\n", i.n, kindOf(i.n, i.s), i.k); return 1; }
    std::vector<Who> w{{PLANE, -900000, 300000, 35, L""}, {CAR, -780000, 330000, 120, L"Player Two"}, {BOAT, -1000000, 220000, -60, L"Player Three"}};
    auto run = [&](Dump& d, In in) { return mapFrame(d, 1920, 1080, in, w); }; const double mw = MW;
    { Dump d; opened(); run(d, In{}); CHECK(follow && fabs(d.ownX - 960) < 1 && fabs(d.ownY - (140 + MY + MH / 2)) < 1 && !d.out && MW == mw); w[0].x += 50000; Dump e; run(e, In{}); CHECK(fabs(e.ownX - 960) < 1); w[0].x -= 50000; }   // he stays in the middle
    {   // dragging lets go of him, the cross takes him back, X closes
        In in; Dump d; in.mx = 900; in.my = 500; run(d, in); in.down = true; run(d, in); in.mx = 1000; run(d, in); CHECK(!follow && fabs(d.ownX - 1060) < 1); in.down = false; run(d, in);
        in.mx = 400 + PW - 20 - 30; in.my = 140 + MY + MH - 30; in.down = true; run(d, in); in.down = false; run(d, in); CHECK(follow && fabs(d.ownX - 960) < 1);
        const double z = zoom; in.mx = 700; in.my = 400; in.wheel = 2; run(d, in); in.wheel = 0; run(d, in); CHECK(zoom > z && follow && fabs(d.ownX - 960) < 1);
        in.mx = 400 + PW - 40; in.my = 170; in.down = true; CHECK(run(d, in) == 1); }
    auto shot = [&](const char* n, std::vector<Who> l, double z) { w = l; opened(); Dump d; mapFrame(d, 1920, 1080, In{}, w); zoom = z; Dump e; e.f.open(o + "/" + n + ".txt"); mapFrame(e, 1920, 1080, In{}, w); printf("%s: %d pictures and texts\n", n, e.n); return !e.out; };
    CHECK(shot("1_plane", {{PLANE, -330000, 600000, -28, L""}, {HELI, -250000, 540000, 60, L"Player Two"}, {CAR, -420000, 690000, 10, L"Player Three"}}, 5)); CHECK(shot("2_boat", {{BOAT, -905000, -20000, 200, L""}, {BOAT, -840000, 30000, 90, L"Player Two"}}, 7));
    CHECK(shot("3_heli", {{HELI, -1950000, -1250000, -45, L""}}, 9)); CHECK(shot("4_car", {{CAR, -110000, -90000, 15, L""}, {TRUCK, -92000, -75000, 100, L"Player Two"}, {BIKE, -130000, -70000, 230, L"Player Three"}, {FOOT, -100000, -105000, 0, L"Player Four"}}, 16));
    int i = 0; for (auto l : {std::vector<Who>{{PLANE, -330000, 600000, -28, L""}}, std::vector<Who>{{BOAT, -905000, -20000, 200, L""}}, std::vector<Who>{{TRUCK, -110000, -90000, 15, L""}}}) { Dump d; d.w = 512; d.h = 320; d.f.open(o + "/face_" + std::to_string(i++) + ".txt"); const double x = cx, z = zoom; mapFace(d, 512, 320, l); CHECK(!d.out && cx == x && zoom == z && MX == 20 && fabs(d.ownX - 256) < 1 && fabs(d.ownY - 160) < 1); }
    printf("OK\n"); return 0;
}
