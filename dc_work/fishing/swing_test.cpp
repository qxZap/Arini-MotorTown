// swing_test.cpp (26 Dec 2026): catch_swing.hpp itself -- the catch goes from the open net to the hanging sack without a jump.
//   cl /nologo /O2 /EHsc /std:c++17 dc_work\fishing\swing_test.cpp /Fe:%TEMP%\swing_test.exe && %TEMP%\swing_test.exe [poses.json]
// With a file name it writes the poses of the trawler's raise (render_swing.py draws them).
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
struct Vec { double x, y, z; };
static Vec operator+(Vec a, Vec b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static Vec operator*(Vec a, double k) { return {a.x * k, a.y * k, a.z * k}; }
static double dot(Vec a, Vec b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
#include "../../mt_loader/plugins/catch_swing.hpp"
static void rotAxes(double Pd, double Yd, double Rd, Vec& X, Vec& Y, Vec& Z) {   // fishing.hpp's
    const double k = 3.14159265358979 / 180, SP = sin(Pd * k), CP = cos(Pd * k), SY = sin(Yd * k), CY = cos(Yd * k), SR = sin(Rd * k), CR = cos(Rd * k);
    X = {CP * CY, CP * SY, SP}; Y = {SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP}; Z = {-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP};
}
static double smoother(double t) { t = t < 0 ? 0 : t > 1 ? 1 : t; return t * t * t * (t * (6 * t - 15) + 10); }
static double st(double a, double b, double f) { const double u = std::clamp((f - a) / (b - a), 0.0, 1.0); return u * u * (3 - 2 * u); }
static Vec morphScale(double o, double size) { const double g = .15 + .85 * st(0, .25, o); return Vec{.08 + .92 * st(0, .7, o), .16 + .84 * st(.25, 1, o), .25 + .75 * st(.1, .85, o)} * (size * g); }
#define CHECK(c, ...) do { if (!(c)) { printf("FAILED: %s -- ", #c); printf(__VA_ARGS__); printf("\n"); exit(1); } } while (0)
int main(int n, char** av) {
    FILE* f = n > 1 ? fopen(av[1], "w") : nullptr; if (f) fprintf(f, "[");
    double maxTurn = 0, maxMove = 0;
    for (double craneYaw : {0., 37., 90., 179.9, 180., -120.}) for (double lean : {0., 6.}) for (double fill : {.05, .62, 1.}) for (double size : {1., 4.}) {
        const double s = size > 1 ? 2.5 : 1, sack = (.5 + .5 * fill) * s, h = 1 / 60.;
        Vec NX, NY, NZ, GX, GY, GZ; rotAxes(4, 10, -3, NX, NY, NZ); rotAxes(lean, craneYaw, lean / 2, GX, GY, GZ);
        double open = 1, hang = 0, low = 1, t = 0; Vec lt{}, lb{}, lz{}; bool first = true;
        const Vec T{0, 0, 1050};                                        // the tip, 10.5 m over the sea
        while (true) {
            if (open > 0) open = std::max(0., open - h / 5); else low = std::max(hang < 1 ? .02 : 0., low - h / 3);
            const double r0 = 95 * s, L = r0 + 45 * s + (1050 + 240 - 140 * s) * smoother(low);
            const Vec np = T + GZ * -L;
            if (open <= 0) hang = std::clamp(hang + (np.z > -50 ? 1 : -1) * h / 1.2, 0., 1.);
            Vec at, sc; double r[3];
            catchPose(np, NX, NZ, GX, GZ, morphScale(open, size), size, fill, sack, smoother(hang), smoother(open), at, r, sc);
            Vec X, Y, Z; rotAxes(r[0], r[1], r[2], X, Y, Z);
            const Vec top = at + Z * (137.5 * sc.z);
            if (first) {   // open: exactly where the net's own relative placement has it (fishing.hpp compRelXf)
                const double g = .25 + .95 * fill; const Vec S3 = morphScale(1, size), b = np + NX * (-700 * S3.x) + NZ * (-30 * S3.z - 60 * g * size), e = b + at * -1;
                CHECK(sqrt(dot(e, e)) < .1, "start off by %.1f", sqrt(dot(e, e)));
            } else {
                const Vec a = top + lt * -1, b = at + lb * -1;
                maxTurn = std::max(maxTurn, acos(std::clamp(dot(Z, lz), -1., 1.)) * 57.3 / h);
                maxMove = std::max(maxMove, std::max(sqrt(dot(a, a)), sqrt(dot(b, b))) / h / size);
            }
            if (f && craneYaw == 180 && !lean && fill == .62 && size == 4)
                fprintf(f, "%s{\"t\":%.3f,\"open\":%.3f,\"low\":%.3f,\"hang\":%.3f,\"tip\":[%g,%g,%g],\"np\":[%g,%g,%g],\"at\":[%g,%g,%g],\"rot\":[%g,%g,%g],\"sc\":[%g,%g,%g]}", first ? "" : ",\n", t, open, low, hang,
                        T.x, T.y, T.z, np.x, np.y, np.z, at.x, at.y, at.z, r[0], r[1], r[2], sc.x, sc.y, sc.z);
            first = false; lt = top; lb = at; lz = Z; t += h;
            if (low <= 0) {   // home: the carried sack's own pose (sackUpdate): top at the throat, along the hook's line, its scale
                const Vec e = top + np * -1, d = Z + GZ * -1, x = X + GX * -1;
                CHECK(sqrt(dot(e, e)) < .1 && sqrt(dot(d, d)) < 1e-3 && sqrt(dot(x, x)) < 1e-3 && fabs(sc.z - sack) < 1e-6, "the sack would jump: %.2f cm, %.4f, %.4f", sqrt(dot(e, e)), sqrt(dot(d, d)), sqrt(dot(x, x)));
                break;
            }
            CHECK(t < 30, "never home");
        }
    }
    CHECK(maxTurn < 180, "turns %.0f deg/s", maxTurn); CHECK(maxMove < 1500, "moves %.0f cm/s", maxMove);
    if (f) { fprintf(f, "]"); fclose(f); }
    printf("OK: fastest swing %.0f deg/s, fastest point %.0f cm/s per net size\n", maxTurn, maxMove);
}
