// shark_test.cpp (26 Dec 2026): shark_roll.hpp itself -- who gets the giant shark, and how it hangs (no jump, bands on the hook).
//   cl /nologo /O2 /EHsc /std:c++17 dc_work\fishing\shark_test.cpp /Fe:%TEMP%\shark_test.exe && %TEMP%\shark_test.exe
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
struct Vec { double x, y, z; };
static Vec operator+(Vec a, Vec b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static Vec operator*(Vec a, double k) { return {a.x * k, a.y * k, a.z * k}; }
static double dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
#include "../../mt_loader/plugins/catch_swing.hpp"
#include "../../mt_loader/plugins/shark_roll.hpp"
#define CHECK(c, ...) do { if (!(c)) { printf("FAILED: %s -- ", #c); printf(__VA_ARGS__); printf("\n"); exit(1); } } while (0)
static std::mt19937 g{7}; static int asked = 0;
static double rnd() { asked++; return std::uniform_real_distribution<double>(0, 1)(g); }
static void axes(const double* r, Vec& X, Vec& Z) {   // fishing.hpp's rotAxes
    const double k = 3.14159265358979 / 180, SP = sin(r[0] * k), CP = cos(r[0] * k), SY = sin(r[1] * k), CY = cos(r[1] * k), SR = sin(r[2] * k), CR = cos(r[2] * k);
    X = {CP * CY, CP * SY, SP}; Z = {-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP};
}
// one haul in 1 % steps; the net is lifted and lowered again halfway (levers): returns hits
static int haul(const SharkRule& R, bool big, double net, double water) {
    double deep = 0; bool rolled = false; int hit = 0;
    for (int i = 0; i < 100; i++) hit += sharkRoll(R, big, 0.01, i % 7 == 6 ? 0 : net, water, deep, rolled, rnd);
    for (int i = 0; i < 500; i++) hit += sharkRoll(R, big, 0.01, net, water, deep, rolled, rnd);   // it goes on: never a second roll
    return hit;
}
int main() {
    SharkRule R; const int N = 200000; int hits = 0;
    for (int i = 0; i < N; i++) { const int h = haul(R, true, 45, 110); CHECK(h <= 1, "%d sharks in one haul", h); hits += h; }
    CHECK(asked == N, "%d rolls for %d hauls", asked, N);
    CHECK(fabs(hits / double(N) - R.chance) < 0.002, "rate %.4f", hits / double(N));
    asked = 0; SharkRule F = R; F.force = true; SharkRule off = R; off.on = false; off.force = true;
    CHECK(!haul(R, false, 60, 300) && !haul(F, false, 60, 300), "a small crane caught one");
    CHECK(!haul(R, true, 43, 300) && !haul(R, true, 60, 89) && !haul(off, true, 60, 300), "too shallow / off");
    CHECK(asked == 0, "rolled %d times where it may not", asked);
    CHECK(haul(F, true, 2, 10) == 1, "SharkForce");
    { double d = 0; bool r = false; CHECK(!sharkRoll(F, true, 0, 60, 300, d, r, rnd) && !r, "rolled with nothing caught"); }
    // the pose: open net -> closed -> hanging, 60 Hz
    double maxMove = 0;
    for (double yaw : {0., 90., 179.9}) for (double lean : {0., 8.}) {
        const double a = yaw / 57.29578, l = lean / 57.29578;
        const Vec bow{cos(a), sin(a), 0}, NX = bow, NZ{0, 0, 1}, GZ{-sin(l) * sin(a), sin(l) * cos(a), cos(l)}, np{100, 50, -300};
        Vec last{}; bool first = true;
        for (int i = 0; i <= 372; i++) {
            const double o = std::max(0., 1 - i / 300.), w = std::clamp((i - 300) / 72., 0., 1.);
            Vec at, X, Z; double r[3]; sharkPose(np, NX, NZ, bow, GZ, Vec{4, 4, 4} * (0.1 + 0.9 * o), w, o, at, r); axes(r, X, Z);
            CHECK(fabs(X.z) < 0.2 && dot(X, bow) > 0.98, "not level / turned: %.2f %.2f", X.z, dot(X, bow));
            if (!first) { const Vec d = at + last * -1; maxMove = std::max(maxMove, sqrt(dot(d, d))); }
            last = at; first = false;
            if (o == 0) for (int b = 0; b < 2; b++) {
                const Vec e = sharkBandAt(at, X, Z, b) + np * -1; const double along = dot(e, X), up = dot(e, Z);
                CHECK(fabs(fabs(along) - (kSharkBand[1] - kSharkBand[0]) / 2) < 0.5 && fabs(up + kSharkSling) < 6, "band %d off: %.1f %.1f", b, along, up);
            }
        }
    }
    CHECK(maxMove < 45, "jumps %.0f cm in a frame", maxMove);
    printf("shark ok: %d hauls, %.2f %% sharks, one roll each; small cranes, shallow nets and shallow water never; pose moves %.0f cm a frame at most\n", N, 100. * hits / N, maxMove);
}
