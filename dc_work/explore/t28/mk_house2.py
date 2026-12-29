"""mk_house2.py: mt_loader/plugins/explore_house.hpp -> explore_house2.hpp, the second set's house: explore_house_draw.hpp decides doors, partitions, piles and hiding places by the code; she is never in a room that is nailed shut"""
P=r"D:\MTLiveMap\mt_loader\plugins\\"; s=open(P+"explore_house.hpp",encoding="utf8").read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r('#include "explore_house.inc"','#include "explore_house.inc"\n#include "explore_house_draw.hpp"   // second set (mk_house2.py)')
r('static House H;','static housedraw::Draw D_; static SHide hides[housedraw::HIDES]; static SSite site2;   // this code\'s layout\nstatic House H;')
r('static void up(uintptr_t, const SSite&) { H = House(); H.st = 1; choose(); }','''static void up(uintptr_t, const SSite&) {
    H = House(); H.st = 1; const int i = index(); const std::string key = "house " + (i >= 0 ? sites::keyFor(i) : std::string()); static std::string made; if (made != key) { made = key; D_ = housedraw::draw(cellar::seedOf(key.c_str())); for (int k = 0; k < housedraw::HIDES; k++) hides[k] = {D_.hide[k].x, D_.hide[k].y, D_.hide[k].z}; }
    choose();
}''')
r('    if (only == -2) { h = codes::mix(h + 1); H.on[low[h % 3]] = true; h = codes::mix(h + 2); H.on[up[h % 4]] = true;','''    const bool* z = D_.shut; const int* lo = low; const int nLo = z[housedraw::sKitchen] ? 2 : 3; int us[4], nUp = 0; for (int k : up) if (!(k == sMirror && z[housedraw::sBath]) && !(k == sRocker && z[housedraw::sNursery])) us[nUp++] = k;   // (the kitchen is the last of low)
    if (only == -2) { h = codes::mix(h + 1); H.on[lo[h % nLo]] = true; h = codes::mix(h + 2); H.on[us[h % nUp]] = true;''')
r('    const int nBlock = sizeof kBlock / sizeof *kBlock, nSpot = sizeof kSpot / sizeof *kSpot;\n','    const int nSpot = (int)D_.put.size(); static const int kThing[] = {mBoards, mCrates, mJunk};\n'); s=s.replace('kParts + nSpot + 1','kParts + nSpot')
r('        else if (H.spot == kParts) { const Spot& b = kBlock[H.seed % nBlock]; H.props.push_back(refOf(mesh1(ctx, b.mesh, {b.x, b.y, b.z, 0, b.yaw, 0}, 0))); }\n','')
r('else { const Spot& b = kSpot[H.spot - kParts - 1]; if (codes::mix(H.seed + 31 * H.spot) & 1) H.props.push_back(refOf(mesh1(ctx, b.mesh, {b.x, b.y, b.z, 0, b.yaw, 0}, 0))); }','else { const housedraw::Put& b = D_.put[H.spot - kParts]; H.props.push_back(refOf(mesh1(ctx, kThing[b.thing], {b.x, b.y, housedraw::kZ[b.floor], 0, b.yaw, 0}, 0))); }')
r('ready, door %u nailed shut, %zu things in the way, tonight: %s", H.seed % nBlock, H.props.size() - 1,','ready, %zu boards and piles, rooms nailed shut %d%d%d%d, tonight: %s", H.props.size(), D_.shut[0], D_.shut[1], D_.shut[2], D_.shut[3],')
r('static void init() { srand((unsigned)time(nullptr)); sites::Place p{&kSite, kMesh, kPiece, kLamp, kHide};','static void init() { srand((unsigned)time(nullptr)); site2 = kSite; site2.h1 = site2.h0 + housedraw::HIDES; sites::Place p{&site2, kMesh, kPiece, kLamp, hides};')
r('if (sites::place[i].s == &kSite) return (int)i;','if (sites::place[i].s == &site2) return (int)i;')
i=s.index('// ---- the test'); s=s[:i]+s[i:].replace('kHide[','hides[').replace('const SSite& s = kSite;','const SSite& s = site2;')
open(P+"explore_house2.hpp","w",encoding="utf8").write(s)
