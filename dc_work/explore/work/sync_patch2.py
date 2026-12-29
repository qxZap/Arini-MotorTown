exec(open('D:/MTLiveMap/dc_work/explore/work/sync_patch.py').read().split("D='D:")[0]); D='D:/MTLiveMap/mt_loader/plugins/'
ed(D+'explore_crouch.hpp',[('''        poseOf(c, mv);
    }
    if (bodies''','''        // the small body is 32 wide on his own PC and the engine replicates only its height: 7 cm too wide here, it is pushed off the wall he hangs at (28 Dec, two players: ~8 cm off while he hung still)
        if (const uintptr_t cap = get<uintptr_t>(c + oCap)) { const float r = get<float>(cap + oRad), want = has(c, oIs, mIs) ? (float)kRad : r0; if (fabs(r - want) > .5f && (r > kRad + .5 ? want < r : true)) Parms(fCapSet).set("InRadius", want).set("InHalfHeight", get<float>(cap + oHalf)).set("bUpdateOverlaps", (uint8_t)1).on(cap); }
        poseOf(c, mv);
    }
    if (bodies''')])
ed(D+'explore_reg.hpp',[('''    bool off = false;''','''    // Shared by all players (explore_sync.hpp). A place whose inside is drawn from its key gives a checksum of what it has drawn; one whose things move also says
    // which have, in a fixed order, '0' or '1' each. F calls sites::use(s, thing) and nothing else: the change comes back through act() or set() on every PC.
    uint32_t (*sum)(const SSite&) = nullptr;                                 // what stands there; 0 = not ready yet
    std::string (*marks)(const SSite&) = nullptr;
    void (*set)(const SSite&, int thing, bool quiet) = nullptr;              // that thing is '1' now; quiet = it was before we came: no sound, no movement
    // only for things that also go back or have a place (the ghost ship's cans and fuses): the host does it in act(), the others take his words over in setExtra(). No spaces in them.
    void (*act)(const SSite&, int thing, int player) = nullptr; std::string (*extra)(const SSite&) = nullptr; void (*setExtra)(const SSite&, const std::string&) = nullptr;
    bool off = false;'''),
('''// Yours to use''','''static void use(const SSite& s, int thing);                                  // F at a thing (explore_sync.hpp)
static bool isGuest();                                                      // the host decides, this PC follows
static int myself(); static bool whereIs(int player, V3& at); static uintptr_t pawnOf(int player);   // a player of this world, as this PC sees him
// Yours to use''')])
ed(D+'explore_sites.hpp',[
("double t0 = 0; std::string made; };   // made = the key it was composed for;","double t0 = 0; std::string made; uint32_t sum = 0; };   // made = the key it is drawn from; sum = its checksum;"),
('''static std::string keyFor(int i) {
    if (accepted && target() == groupOf[i]) return code;
''','''struct Who { int pid; V3 at; std::string code; };          // the other players of a host's world and the expeditions they have accepted (explore_sync.hpp)
static std::vector<Who> others; static std::vector<std::string> groupKey;   // groupKey: what each place is drawn from and stocked for
static std::string hostKey(int i); static bool undecided();   // explore_sync.hpp: a guest's key from the host, "" = not said yet; true = we do not know yet whether the host has the plugin
static std::string dayKey(int i) {
'''),
('''static void clearCargo(Live& L_)''','''static std::string keyFor(int i) { const int g = groupOf[i]; return g >= 0 && g < (int)groupKey.size() && !groupKey[g].empty() ? groupKey[g] : dayKey(i); }
static double nearR(int i) { return (std::max)(60000., (place[i].range > 0 ? place[i].range : kRange) * 1.5 + 5000); }   // beyond this nothing of a place stands for a player
static double distTo(int i, V3 w) { return hypot(w.x - place[i].s->x, w.y - place[i].s->y); }
static void keys(V3 p) {   // half a second: the host (or a player alone) chooses, a guest takes over
    static double at = -1e9; static std::string was; const std::string mine = accepted ? code : ""; if (now - at < .5 && mine == was) return; at = now; was = mine; groupKey.resize(groups.size());
    for (int i = 0; i < kN; i++) {
        const int g = groupOf[i]; if (g < 0) continue;
        if (isGuest()) { const std::string k = hostKey(i); if (!k.empty()) groupKey[g] = k; continue; }
        if (groups[g] != i) continue;
        std::vector<sync::Near> who; double r = 0; auto add = [&](const std::string& c, V3 w) { double d = 1e18; for (int k = i; k < kN; k++) if (groupOf[k] == g) d = (std::min)(d, distTo(k, w)); who.push_back({!c.empty() && placeOf(c) == g ? c : "", d}); };
        for (int k = i; k < kN; k++) if (groupOf[k] == g) r = (std::max)(r, nearR(k));
        add(mine, p); for (const Who& w : others) add(w.code, w.at); groupKey[g] = sync::chooseKey(groupKey[g], dayKey(i), who, r);
    }
}
static uint32_t sumOf(int i) {   // what stands there, as whole centimetres and degrees; 0 = not yet
    Live& L_ = live[i]; if (L_.st != 2) return 0; if (L_.sum) return L_.sum; const Place& P = place[i]; const SSite& s = *P.s; uint32_t h = 2166136261u; if (P.sum) { h = P.sum(s); if (!h) return 0; }
    auto in = [&](double v) { h = (h ^ (uint32_t)llround(v)) * 16777619u; }; in(s.x); in(s.y); in(s.z); in(s.yaw);
    for (int k = s.p0; k < s.p1; k++) { const SPiece& q = P.piece[k]; in(q.mesh); in(q.x); in(q.y); in(q.z); in(q.yaw); in(q.sx * 100); } for (int k = s.h0; k < s.h1; k++) { const SHide& q = P.hide[k]; in(q.x); in(q.y); in(q.z); }
    L_.sum = h ? h : 1; MT_LOG("explore sites: %s drawn for %s, checksum %08x", s.id, L_.made.c_str(), L_.sum); return L_.sum;
}
static void clearCargo(Live& L_)'''),
('''        auto keep = [](const std::string& k) { if (found.insert(k).second) std::ofstream(foundFile(), std::ios::app) << k << "\\n"; };
        if (!mission(L_.key)) { if (!c.n) keep(L_.key); continue; }
        keep(pieceKey(L_.key, c.n)); int left = 0; const int all = (int)lootOf(L_.key, i).size(); for (int n = 0; n < all; n++) left += !found.count(pieceKey(L_.key, n));
        MT_LOG("explore sites: %d of %d pieces still lie there", left, all); if (!left) keep(L_.key);
    }
}
''','''        carriedOff(i, L_.key, c.n);
    }
}
'''),
('''static void cargoTick(int i) {''','''static void carriedOff(int i, const std::string& key, int n) {   // find n of this key is gone: here, or the host says so
    auto keep = [](const std::string& k) { if (found.insert(k).second) std::ofstream(foundFile(), std::ios::app) << k << "\\n"; };
    if (!mission(key)) { if (!n) keep(key); return; }
    keep(pieceKey(key, n)); int left = 0; const int all = (int)lootOf(key, i).size(); for (int k = 0; k < all; k++) left += !found.count(pieceKey(key, k));
    MT_LOG("explore sites: %d of %d pieces still lie there", left, all); if (!left) keep(key);
}
static std::string foundRow(int i) {   // '1' for every find of this place that is gone
    struct Had { std::string key, row; size_t n = 0; }; static std::vector<Had> had; had.resize(kN); Had& h = had[i]; const std::string key = keyFor(i); if (h.key == key && h.n == found.size() + 1) return h.row;
    h = {key, "", found.size() + 1}; if (!mission(key)) h.row = found.count(key) ? "1" : "0"; else for (int n = 0, all = (int)lootOf(key, i).size(); n < all; n++) h.row += found.count(pieceKey(key, n)) || found.count(key) ? '1' : '0'; return h.row;
}
static void cargoTick(int i) {'''),
('''        if (built || !place[first].group) continue;   // its part is not built yet: where it will lie''','''        if (built || (!place[first].group && !(isGuest() && live[first].st == 2 && live[first].made == code))) continue;   // its part is not built yet, or the pieces are the host's: where it will lie'''),
('''    L_.st = 2; if (place[i].up)''','''    L_.st = 2; if (!place[i].compose) L_.made = keyFor(i); if (place[i].up)'''),
('''        if (!L_.st && place[i].compose && d <''','''        if (!L_.st && isGuest() ? hostKey(i).empty() : !L_.st && undecided()) continue;   // a guest draws nothing before the host has said what
        if (!L_.st && place[i].compose && d <'''),
('''        if (place[i].compose && L_.made != keyFor(i)) {   // another expedition: another inside
            bool in = false; for (const V3& w : who) { double l[3]; toLocal(*place[i].s, w.x, w.y, w.z, l); in |= l[0] > 0 && l[0] < 13000 && fabs(l[1]) < 8000 && l[2] < 1500 && l[2] > -5500 && l[2] < l[0] * .5; }
            if (!in) { remove(i, false); continue; }
            cargoTick(i); continue;
        }''','''        if ((place[i].compose || place[i].sum) && L_.made != keyFor(i)) {   // another expedition: another inside
            bool in = false; if (!isGuest()) for (const V3& w : who) { double l[3]; toLocal(*place[i].s, w.x, w.y, w.z, l); in |= place[i].compose ? l[0] > 0 && l[0] < 13000 && fabs(l[1]) < 8000 && l[2] < 1500 && l[2] > -5500 && l[2] < l[0] * .5 : hypot(l[0], l[1]) < 8000 || (place[i].inside && place[i].inside(*place[i].s, l) > 0); }
            if (!in) { MT_LOG("explore sites: %s is drawn again, %s -> %s", place[i].s->id, L_.made.c_str(), keyFor(i).c_str()); remove(i, false); continue; }
            if (place[i].compose) { cargoTick(i); continue; }   // (the others keep what is drawn and are only stocked anew)
        }'''),
('''static void tick(uintptr_t pawn, V3 p) {
    if (off_) return;
''','''static void tick(uintptr_t pawn, V3 p) {
    if (off_) return;
    keys(p);
'''),
('''        else if (L_.key != keyFor(i)) { clearCargo(L_); continue; }''','''        else if (L_.key != keyFor(i)) { clearCargo(L_); if (!place[i].compose && !place[i].sum) L_.made = keyFor(i); continue; }'''),
('#include "explore_pay.hpp"','#include "explore_pay.hpp"\n#include "explore_sync_core.hpp"'),
])
ed(D+'explore_sync_core.hpp',[
('// The first code to come near keeps the place until its holder is gone; nothing is redrawn round a player who is in it.','// The first code to come near keeps the place until its holder is gone.'),
('const std::vector<Near>& who, double nearBy, double in, bool drawn) {','const std::vector<Near>& who, double nearBy) {'),
('bool held = false, any = false, inside = false;','bool held = false, any = false;'),
('if (w.d < in) inside = true; if (w.d > nearBy)','if (w.d > nearBy)'),
('''    const std::string want = held ? cur : !best.empty() ? best : any && !cur.empty() ? cur : day;
    return inside && drawn && !cur.empty() ? cur : want;
''','''    return held ? cur : !best.empty() ? best : any && !cur.empty() ? cur : day;
'''),
('if (!sum) { fresh_.erase(i); odd_.erase(i); continue; }\n            auto f = seen.find(w.id(i)); if (f == seen.end()) continue; const Seen& S = f->second;','auto f = seen.find(w.id(i));\n            if (!sum) { fresh_.erase(i); odd_.erase(i); if (f != seen.end() && now - f->second.at <= 12 && f->second.extra != w.extra(i)) w.setExtra(i, f->second.extra); continue; }   // (the ghost ship: where it will lie)\n            if (f == seen.end()) continue; const Seen& S = f->second;'),
])
s=open(D+'explore_sync_test.cpp').read()
s=s.replace(', N, I, true)',', N)').replace('const double N = 60000, I = 12000;','const double N = 60000;')
a=s.index('    CHECK(chooseKey(day, day, {{"AAAA", 1000}}, N, I, false)') if 'N, I, false' in s else -1
s=s.replace('CHECK(chooseKey(day, day, {{"AAAA", 1000}}, N) == day); CHECK(chooseKey(day, day, {{"AAAA", 1000}}, N, I, false) == "AAAA"); // never redrawn round a player','CHECK(chooseKey(day, day, {{"AAAA", 1000}}, N) == "AAAA");')
open(D+'explore_sync_test.cpp','w').write(s)
