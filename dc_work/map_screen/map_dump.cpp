// The Map Screen's own screen without the game: checks the rules and writes what they draw, for render_map.py.   map_dump.exe <out dir>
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
    int i = 0; for (auto l : {std::vector<Who>{{PLANE, -330000, 600000, -28, L""}}, std::vector<Who>{{BOAT, -905000, -20000, 200, L""}}, std::vector<Who>{{TRUCK, -110000, -90000, 15, L""}}}) { Dump d; d.w = 512; d.h = 320; d.f.open(o + "/face_" + std::to_string(i++) + ".txt"); const double x = cx, z = zoom; mapFace(d, 512, 320, l); CHECK(!d.out && cx == x && zoom == z && MX == 20 && fabs(d.ownX - 256) < 1 && fabs(d.ownY - 160) < 1); }
    // in a thunderstorm: nothing leaves the screen, the vehicle is off its true place on the map, and the signal comes and goes more the stronger it is
    double part[3] = {}; const double js[3] = {0.2, 0.6, 1}; for (int k = 0; k < 3; k++) { jam = js[k]; int no = 0; for (int f = 0; f < 6000; f++) no += lost(1e6 + f * 0.1); part[k] = no / 6000.; } printf("no signal %.2f %.2f %.2f of the time\n", part[0], part[1], part[2]); CHECK(part[0] == 0 && part[1] > 0.2 && part[1] < 0.5 && part[2] > 0.7 && part[2] < 0.95);
    for (int k = 0; k < 2; k++) { jam = 0.65; double t = 1e6; while (lost(t) != (k == 1)) t += 0.7; Dump d; d.w = 512; d.h = 320; d.f.open(o + "/face_storm" + std::to_string(k) + ".txt"); mapFace(d, 512, 320, {{BOAT, -905000, -20000, 200, L""}}, t + 0.1); printf("storm %d: %d pictures\n", k, d.n); CHECK(!d.out); }
    printf("OK\n"); return 0;
}
