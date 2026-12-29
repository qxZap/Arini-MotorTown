P=r"D:\MTLiveMap\mt_loader\plugins\\"; s=open(P+"explore_ghost_wip.hpp",encoding="utf8").read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r('// explore_ghost.hpp (27 Dec 2026)','// explore_ghost2_wip.hpp (28 Dec 2026, the second set): explore_ghost_wip.hpp with every code a ship of its own (explore_ghost_maze.hpp), the generator somewhere else each time too.\n// explore_ghost.hpp (27 Dec 2026)')
r('The day (or the code) picks one of 16 mazes; a maze is','The code draws the maze; a maze is'); r('~1,230 pieces','~1,100 pieces')
r('#include "explore_ghost.inc"\n','#include "explore_ghost.inc"\n#include "explore_ghost_maze.hpp"\n')
r('static SSite kSite = kSite0; static SHide hides[6];','''static SSite makeSite() { SSite s = kSite0; s.p1 = 4; s.h1 = decks2::HIDE; return s; }   // its first four pieces only: the fifth is the generator, which stands elsewhere every time
static SSite kSite = makeSite(); static SHide hides[decks2::HIDE], yFuel[2], yFuse[4], yBox[4], yLamp[4][kLampsEach]; static float yGen[3];
static ghostmaze::Voyage Y; static const int yMesh[] = {mFloor, mFloorHole, mStairs, mWallX, mWallXDoor, mWallY, mWallYDoor, mCrate, mBarrel, mBunk, mShelf, mPipes, mLamp, -1, -1, -1, -1, -1, -1, -1, mRail, mFuseBox}; static const int yUnits = ghostmaze::kPieces;
static_assert(sizeof yMesh / sizeof *yMesh == ghostmaze::kPieces && kLampsEach == ghostmaze::kLampsEach, "the unit pieces");''')
r('int st = 0, v = 0, step = 0;','int st = 0, step = 0;'); r('genSnd, hum;','genSnd, hum, gen;')
r('const int s = G.step / (kUnits + 1), u = G.step % (kUnits + 1);','const int s = G.step / (yUnits + 1), u = G.step % (yUnits + 1);')
r('if (u < kUnits) { const int a = kFrom[G.v][s][u], b = kFrom[G.v][s][u + 1]; const wchar_t* n = kMesh[kUnit[u]]; instanced(G.quarter[s].o, kUnit[u], kInst + a, b - a, !wcsstr(n, L"Lamp") && !wcsstr(n, L"FuseBox")); }',
  'if (u < yUnits) { std::vector<Inst> v; for (const auto& q : Y.list[s][u]) v.push_back({(short)lroundf(q.x), (short)lroundf(q.y), (short)lroundf(q.z), (short)lroundf(q.yaw)}); if (yMesh[u] >= 0) instanced(G.quarter[s].o, yMesh[u], v.data(), (int)v.size(), u != decks2::uLamp && u != ghostmaze::uFuseBox); }')
r('    for (int k = 0; k < 6; k++) { Thing& t','    { const double at[3] = {yGen[0], yGen[1], yGen[2]}; G.gen = refOf(part(ctx, mGen, at, 0, 0)); }\n    for (int k = 0; k < 6; k++) { Thing& t')
r('explore ghost: voyage %d is fitted out, %.1f s", G.v, 0.1 * G.step','explore ghost: the ship for %s is fitted out, %d rooms, %.1f s", sites::live[index()].key.c_str(), Y.m.rooms, 0.1 * G.step')
r('static bool build(uintptr_t ctx) {','static int index();\nstatic bool build(uintptr_t ctx) {')
r('G.v = (int)(codes::hash("voyage " + (i >= 0 ? sites::keyFor(i) : std::string())) % (uint32_t)kVoyages); for (int k = 0; k < 6; k++) hides[k] = kHides[G.v][k];',
  '''ghostmaze::voyage(decks2::seedOf(("voyage " + (i >= 0 ? sites::keyFor(i) : std::string())).c_str()), Y); auto h = [](const ghostmaze::At& a) { return SHide{a.x, a.y, a.z}; };
    for (int k = 0; k < decks2::HIDE; k++) hides[k] = h(Y.hide[k]); for (int k = 0; k < 2; k++) yFuel[k] = h(Y.fuel[k]); yGen[0] = Y.gen.x; yGen[1] = Y.gen.y; yGen[2] = Y.gen.z; for (int k = 0; k < 4; k++) { yFuse[k] = h(Y.fuse[k]); yBox[k] = h(Y.box[k]); for (int n = 0; n < kLampsEach; n++) yLamp[k][n] = h(Y.lamp[k][n]); }''')
r('for (Obj& o : G.quarter) destroy(o);','destroy(G.gen); for (Obj& o : G.quarter) destroy(o);')
for a,b in (("kFuel[G.v]","yFuel"),("kFuse[G.v]","yFuse"),("kBox[G.v]","yBox"),("kLamps[G.v]","yLamp"),("kGen[","yGen[")): assert a in s,a; s=s.replace(a,b)
r('const Inst& q = kInst[kFrom[G.v][k & 3][0] + 7 + 5 * k];','const auto& q = Y.list[k & 3][0][7 + 5 * k];'); r('for (int h = 0; h < 6; h++) { SHide q','for (int h = 0; h < decks2::HIDE; h++) { SHide q'); r('HIDES %d of 6','HIDES %d of 8')
assert 'G.v' not in s; open(P+"explore_ghost2_wip.hpp","w",encoding="utf8").write(s)
