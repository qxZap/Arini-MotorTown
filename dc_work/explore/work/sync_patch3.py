exec(open('D:/MTLiveMap/dc_work/explore/work/sync_patch.py').read().split("D='D:")[0]); D='D:/MTLiveMap/mt_loader/plugins/'
ed(D+'explore_p.cpp',[
('''    for (int i = 0, n = api->num_objects(); i < n; i++) {
        const uintptr_t o = api->object(i);
        if (o && !isCDO(o) && api->is_a(classOf(o), cPC) && !(get<uint32_t>(o + L().obj_flags) & 0x40000000u)) { pcRef = refOf(o); return o; }
    }
    return 0;
''','''    const uintptr_t o = btnet::localController(); if (o) pcRef = refOf(o); return o;   // a host's PC holds every player's controller: ours is the one a LocalPlayer sits in (28 Dec)
'''),
('#include "explore_lamp.hpp"','#include "explore_sync.hpp"   // several players: places, ropes, parachutes\n#include "explore_lamp.hpp"'),
('''    code = sites::code; for (const codes::Find& f''','''    for (const codes::Find& f'''),
('''if (!sites::accepted || sites::target() < (int)sites::groups.size()) return r;''','''const int cave = (int)sites::groups.size(); if (sites::accepted && sites::target() == cave) code = sites::code; else for (const sites::Who& w : sites::others) if (code.empty() && !w.code.empty() && sites::placeOf(w.code) == cave) code = w.code; if (code.empty()) return r;   // the host's own expedition, or a guest's'''),
('''    const double d = hypot(p.x - kSiteX, p.y - kSiteY);
''','''    double d = hypot(p.x - kSiteX, p.y - kSiteY); for (const sites::Who& w : sites::others) d = (std::min)(d, hypot(w.at.x - kSiteX, w.at.y - kSiteY));   // a host has it for his guests too: the treasure is his
'''),
('''    sites::tick(pawn, p);
''','''    sync::tick(pawn); sites::tick(pawn, p);
'''),
('chute::init(); helmet::init();','chute::init(); helmet::init(); sync::init();'),
])
ed(D+'explore_wrecks2_wip.hpp',[
("//   Every change goes through happen(): the one line to send to the others later. Seen by this PC only; the treasure is the host's (explore_sites.hpp).","//   The wheels are everybody's (explore_sync.hpp): F asks sites::use(), the turned wheel comes back through turned()."),
('''}   // the one way anything changes here. (Later: the host decides and sends it to everybody.)''','''}
static uint32_t drawn(const SSite& s) { const int k = of(s); if (S_[k].st != 2) return 0; uint32_t h = 2166136261u; auto in = [&](double v) { h = (h ^ (uint32_t)llround(v)) * 16777619u; }; for (const auto& l : S_[k].f.list) { in((double)l.size()); for (const auto& p : l) { in(p.x); in(p.y); in(p.z); in(p.yaw); } } return h ? h : 1; }
static std::string marks(const SSite& s) { const Ship& q = S_[of(s)]; std::string r; for (int w = 0; w < q.m.wheels; w++) r += q.up[w] ? '1' : '0'; return r; }
static void turned(const SSite& s, int w, bool quiet) { const int k = of(s); if (w >= S_[k].m.wheels) return; if (!quiet) { happen(k, w); return; } S_[k].up[w] = true; S_[k].upAt[w] = .001; busy = true; }'''),
('{ happen(k, w); return; } }\n','{ sites::use(kSite[k], w); return; } }\n'),
('''    if (near_ >= 0 && fL && S_[near_].st == 2) for (int g = 0; g < decks2::WHEELS; g++) if (S_[near_].upAt[g] >= 0) { const double u = (std::min)(1., (clock - S_[near_].upAt[g]) / 3.);''','''    if (fL) for (Ship& S : S_) if (S.st == 2) for (int g = 0; g < decks2::WHEELS; g++) if (S.upAt[g] >= 0) { const double u = (std::min)(1., (clock - S.upAt[g]) / 3.);'''),
])
s=open(D+'explore_wrecks2_wip.hpp',encoding='utf8',newline='').read()
i=s.index('if (fL) for (Ship& S : S_)'); j=s.index('busy = any;',i); s=s[:i]+s[i:j].replace('S_[near_]','S')+s[j:]
open(D+'explore_wrecks2_wip.hpp','w',encoding='utf8',newline='').write(s)
ed(D+'explore_house2.hpp',[
('p.up = up; p.tick = tick; p.gone = gone; p.inside = inside;','p.up = up; p.tick = tick; p.gone = gone; p.inside = inside; p.sum = [](const SSite&) { if (H.st != 2) return 0u; uint32_t h = 2166136261u; for (const housedraw::Put& b : D_.put) for (double v : {(double)b.thing, (double)b.x, (double)b.y, (double)b.floor, (double)b.yaw}) h = (h ^ (uint32_t)llround(v)) * 16777619u; return h ? h : 1u; };'),
("//   Everything here is seen by this PC only.","//   The rooms are everybody's (the host's key, explore_sync.hpp); the scares are each player's own and seen by this PC only."),
])
ed(D+'explore_ghost2_wip.hpp',[
("//   Seen by this PC only. Every change goes through happen(): the one line to send to the others later. The treasure is the host's (explore_sites.hpp).","//   Everybody's (explore_sync.hpp): F asks sites::use(), the host does it in act() and says how things stand in words(); the others take it over in heard()."),
('struct Thing { Obj a; int mesh; double at[3]; bool used = false; };','struct Thing { Obj a; int mesh; double at[3]; bool used = false; int by = 0; double lost = 0; };'),
('Thing thing[6]; int carried = -1;','Thing thing[6]; bool told = false;'),
('''static void happen(int what, int k) {
    Thing* t = G.carried >= 0 ? &G.thing[G.carried] : nullptr;
    switch (what) {
    case hTake: G.carried = k; busy = true; say(aPick, me[0], me[1], me[2], 1); MT_LOG("explore ghost: takes %s", k < 2 ? "a petrol can" : "a fuse"); break;
    case hDrop: if (t) { G.carried = -1; say(aPick, me[0], me[1], me[2], .8f, .8f); } break;
    case hFuel: if (t) { t->used = true; destroy(t->a); G.carried = -1; G.running''','''// things: 0..5 take can / fuse, 6 put down, 7 petrol into the generator, 8..11 fuse into box. A thing is in the hands of player `by`.
static int handOf(int who) { for (int k = 0; k < 6; k++) if (!G.thing[k].used && G.thing[k].by == who) return k; return -1; }
static long long slot_ = 0;   // the two hours it lies there for
static void happen(int what, int k, int who) {
    const int c = handOf(who); Thing* t = c >= 0 ? &G.thing[c] : nullptr;
    switch (what) {
    case hTake: t = &G.thing[k]; if (c >= 0 || t->used || t->by) break; t->by = who; t->lost = 0; busy = true; say(aPick, t->at[0], t->at[1], t->at[2], 1); MT_LOG("explore ghost: player %d takes %s", who, k < 2 ? "a petrol can" : "a fuse"); break;
    case hDrop: if (t) { t->by = 0; say(aPick, t->at[0], t->at[1], t->at[2], .8f, .8f); } break;
    case hFuel: if (t) { t->used = true; t->by = 0; destroy(t->a); G.running'''),
('''    case hFuse: if (t) { t->used = true; destroy(t->a); G.carried = -1; G.fused[k]''','''    case hFuse: if (t) { t->used = true; t->by = 0; destroy(t->a); G.fused[k]'''),
('''static double away(double x''','''static void act(const SSite&, int thing, int who) {   // the host, or a player alone. What does not fit is simply not done
    if (G.st != 2) return; const int c = handOf(who);
    if (thing < 6) happen(hTake, thing, who); else if (thing == 6) happen(hDrop, 0, who); else if (thing == 7) { if (c >= 0 && c < 2 && !G.running) happen(hFuel, 0, who); } else if (thing < 12 && c >= 2 && !G.fused[thing - 8]) happen(hFuse, thing - 8, who);
}
// "slot" while it is not ready, then "slot|x:y:z" / "h<player>" / "u" six times "|running|fuses"
static std::string words(const SSite&) {
    std::string r = std::to_string(slot_); if (G.st != 2) return r; for (const Thing& t : G.thing) { char b[64]; if (t.used) strcpy_s(b, "|u"); else if (t.by) sprintf_s(b, "|h%d", t.by); else sprintf_s(b, "|%.0f:%.0f:%.0f", t.at[0], t.at[1], t.at[2]); r += b; }
    r += G.running ? "|1|" : "|0|"; for (bool f : G.fused) r += f ? '1' : '0'; return r;
}
static void lie(long long slot);
static void heard(const SSite&, const std::string& s) {   // the host's words
    std::vector<std::string> w; std::string a; for (char ch : s + "|") if (ch == '|') { w.push_back(a); a.clear(); } else a += ch; int64_t n;
    if (!btnet::num(w[0], 0, 1 << 30, &n)) return; const int i = index(); if (i < 0) return;
    if (n != slot_) { if (sites::live[i].st) { MT_LOG("explore ghost: the host's ship lies elsewhere at its anchor"); sites::remove(i, false); } lie(n); return; }
    if (G.st != 2 || w.size() != 9 || w[8].size() != 4) return; const bool loud = G.told; G.told = true;
    for (int k = 0; k < 6; k++) {
        Thing& t = G.thing[k]; const std::string& q = w[k + 1]; int64_t v[3]; if (t.used) continue;
        if (q == "u") { t.used = true; t.by = 0; destroy(t.a); }
        else if (!q.empty() && q[0] == 'h' && btnet::num(q.substr(1), 1, 1 << 30, &n)) { if (t.by != (int)n) { t.by = (int)n; busy = true; if (loud) say(aPick, t.at[0], t.at[1], t.at[2], 1); } }
        else { std::string e = q; for (char& ch : e) if (ch == ':') ch = ' '; const auto x = btnet::words(e); if (x.size() != 3 || !btnet::num(x[0], -9000, 9000, v) || !btnet::num(x[1], -9000, 9000, v + 1) || !btnet::num(x[2], -9000, 9000, v + 2)) continue; for (int j = 0; j < 3; j++) t.at[j] = (double)v[j]; if (t.by) { t.by = 0; if (loud) say(aPick, t.at[0], t.at[1], t.at[2], .8f, .8f); } }
    }
    if (w[7] == "1" && !G.running) { G.running = true; if (loud) { G.startAt = now + 2.8; say(aPour, yGen[0], yGen[1] + 60, yGen[2] + 130, 1.2f); } }
    for (int k = 0; k < 4; k++) if (w[8][k] == '1' && !G.fused[k]) { G.fused[k] = true; if (loud) say(aFuse, yBox[k].x, yBox[k].y, yBox[k].z, 1.3f); if (alive(G.red[k])) sites::actorOn(G.red[k].o, false); if (alive(G.green[k])) sites::actorOn(G.green[k].o, true); }
}
static double away(double x'''),
('''    if (G.st != 2) return;
    if (G.carried >= 0) {
        if (G.carried < 2) {''','''    if (G.st != 2) return; const int c = handOf(sites::myself());
    if (c >= 0) {
        if (c < 2) {'''),
('{ happen(hFuel, 0); return; } }','{ sites::use(kSite, 7); return; } }'),('{ happen(hFuse, k); return; }','{ sites::use(kSite, 8 + k); return; }'),
('        happen(hDrop, 0); return;','        sites::use(kSite, 6); return;'),('if (best >= 0) happen(hTake, best);','if (best >= 0) sites::use(kSite, best);'),
('if (!G.thing[k].used) { const double e','if (!G.thing[k].used && !G.thing[k].by) { const double e'),
('''static void fast(void*) {   // every frame while something is in the hand: it goes where the player goes
    if (G.st != 2 || G.carried < 0 || !me_) { busy = false; return; }''','''static void fast(void*) {   // every frame while something is in a hand: it goes where that player goes
    bool any = false; if (G.st == 2) for (const Thing& t : G.thing) any |= !t.used && t.by; if (!any || !me_) { busy = false; return; }'''),
('''const uintptr_t pawn = get<uintptr_t>((uintptr_t)g + off(fPawn, "ReturnValue")); Thing& t = G.thing[G.carried]; if (!pawn || !alive(t.a)) return;
    const V3 p = actorLoc(pawn); const double a = rot[1] / 57.29578; const bool can = G.carried < 2;''','''const uintptr_t mine = get<uintptr_t>((uintptr_t)g + off(fPawn, "ReturnValue"));
    static const uintptr_t fR = api->find_object("Function", "K2_GetActorRotation", "Actor"); const double look = rot[1];
    for (int k = 0; k < 6; k++) { Thing& t = G.thing[k]; if (t.used || !t.by || !alive(t.a)) continue; const bool own = t.by == sites::myself(); const uintptr_t pawn = own ? mine : sites::pawnOf(t.by); if (!pawn) continue; double yaw = look; if (!own && fR) { alignas(16) unsigned char r[0x40] = {0}; api->process_event(pawn, fR, r); yaw = get<double>((uintptr_t)r + off(fR, "ReturnValue") + 8); }
    const V3 p = actorLoc(pawn); const double a = yaw / 57.29578; const bool can = k < 2;'''),
('const double r[3] = {0, rot[1] + 90, 0};','const double r[3] = {0, yaw + 90, 0};'),
('q[off(f, "bTeleport")] = 1; api->process_event(t.a.o, f, q);\n}','q[off(f, "bTeleport")] = 1; api->process_event(t.a.o, f, q); }\n}'),
('''const int i = index(); if (i < 0 || sites::live[i].st) return; const uint32_t h = codes::hash("anchor " + std::to_string((long long)(time(nullptr) / 7200)));
                kSite.x''','''const int i = index(); if (i >= 0 && !sites::live[i].st && !sites::isGuest()) lie((long long)(time(nullptr) / 7200)); }, nullptr); }
    }
    return 0;
}
static void lie(long long slot) {
    slot_ = slot; const uint32_t h = codes::hash("anchor " + std::to_string(slot));
                kSite.x'''),
(''' >> 20 & 1023) / 511.5 - 1); }, nullptr); }
    }
    return 0;
}''',''' >> 20 & 1023) / 511.5 - 1);
}'''),
('''    if (G.carried >= 0) { Thing& t = G.thing[G.carried]; t.at[0] = me[0]; t.at[1] = me[1]; t.at[2] = me[2] - 88; }
    else for (Thing& t : G.thing) if (!t.used && alive(t.a))''','''    for (Thing& t : G.thing) if (!t.used && t.by) {   // in a hand: it is where he stands
        V3 w; if (sites::whereIs(t.by, w)) { t.lost = 0; double l[3]; sites::toLocal(s, w.x, w.y, w.z, l); if (aboard(l)) { t.at[0] = l[0]; t.at[1] = l[1]; t.at[2] = l[2] - 88; } }
        else if (!t.lost) t.lost = now; else if (now - t.lost > 5 && !sites::isGuest()) { t.by = 0; MT_LOG("explore ghost: player gone, what he carried lies where he was"); }
    } else if (!t.used && alive(t.a))'''),
('p.up = up; p.tick = tick; p.gone = gone; p.inside = inside; p.range = 90000;','p.up = up; p.tick = tick; p.gone = gone; p.inside = inside; p.range = 90000; p.act = act; p.extra = words; p.setExtra = heard;\n    p.sum = [](const SSite&) { if (G.st != 2) return 0u; uint32_t h = 2166136261u; auto in = [&](double v) { h = (h ^ (uint32_t)llround(v)) * 16777619u; }; for (const auto& q : Y.list) for (const auto& l : q) { in((double)l.size()); for (const auto& c : l) { in(c.x); in(c.y); in(c.z); in(c.yaw); } } for (double v : yGen) in(v); return h ? h : 1u; };\n    lie((long long)(time(nullptr) / 7200));'),
])
s=open(D+'explore_ghost2_wip.hpp',encoding='utf8',newline='').read()
s=s.replace('G.carried','handOf(sites::myself())')
s=s.replace('static bool aboard(const double p[3]) {','bool aboard(const double p[3]) {',1) if False else s
open(D+'explore_ghost2_wip.hpp','w',encoding='utf8',newline='').write(s)
