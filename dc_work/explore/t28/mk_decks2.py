import re
P=r"D:\MTLiveMap\mt_loader\plugins\\"; s=open(P+"explore_decks.hpp",encoding="utf8").read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r('// explore_decks.hpp (27 Dec 2026): the inside','''// explore_decks2.hpp (28 Dec 2026): explore_decks.hpp for the second set. New: every code draws which ways in are open (Cfg::always + open of the rest), how many
// wheels there are (0 to 3), which rooms are sealed off, how many stairs, dead ends, open sides; two halves with a gap are allowed (each needs a way in); 8 hiding places, the first one roomy.
// The inside''')
r('namespace decks {','namespace decks2 {'); r('GATE1, GATE2 }','GATE1, GATE2, GATE3 }'); r('HIDE = 6;','HIDE = 8, WHEELS = 3, WAYS = 8;')
r('int nd, nx, wet, nways; float x0, z[ND]; Way way[4];','int nd, nx, wet, nways, always, open; float x0, z[ND]; Way way[WAYS];')
r('// w = how many rows','// ways: the first `always` of the nways are open in every layout, up to `open` of the others by the code (at least one way in altogether, so open >= 1 where always = 0). w = how many rows')
r('int wheel[2], hide[HIDE]','int nways, wheels; Way way[WAYS]; int wheel[WHEELS], hide[HIDE]')
r('(wheels > 1 ? 1u << GATE2 : 0)','(wheels > 1 ? 1u << GATE2 : 0) | (wheels > 2 ? 1u << GATE3 : 0)')
# reach
r('for (int i = 0; i < f.nways; i++) { const int a = at(f.way[i].d, f.way[i].c, f.way[i].r); if (dist','for (int i = 0; i < m.nways; i++) { const int a = at(m.way[i].d, m.way[i].c, m.way[i].r); if (dist')
r('inline int reach(const Cfg& f, Maze& m','inline int reach(const Cfg&, Maze& m')
# pick: roomy
r('int apart, int least, Rng& r) {','int apart, int least, Rng& r, bool roomy = false) {'); r('bool wall = false; around(m, a, [&](int b, uint8_t e, float, int s) { if (s < 4 && m.room[b] && e == WALL) wall = true; }); if (ok && wall)',
  'bool wall = false, side = false; around(m, a, [&](int b, uint8_t e, float, int s) { if (s < 4 && m.room[b] && e == WALL) wall = true; if (s < 4 && m.room[b] && e == OPEN) side = true; }); if (ok && wall && (side || !roomy))')
# wrong
a=s.index('    int d[N]; std::vector<float> o; for (int k = 0; k <= 2; k++) {'); b=s.index('inline bool once(')
s=s[:a]+'''    int d[N]; std::vector<float> o; if (m.nways < 1) return "no way in"; for (int i = 0; i < m.nways; i++) if (!m.room[at(m.way[i].d, m.way[i].c, m.way[i].r)]) return "a way in to nowhere";
    for (int k = 0; k <= m.wheels; k++) {
        const int n = reach(f, m, pass(k), d); if (k < m.wheels && d[m.wheel[k]] < 0) return "a wheel out of reach"; if (k == m.wheels && n != m.rooms) return "a room out of reach";
        if (f.wet) { breath(f, m, pass(k), d, o); for (int a = 0; a < N; a++) if (m.room[a] && d[a] >= 0 && o[a] > f.leg / 2 + .1f) return "too deep from a breath"; }
    }
    for (int a = 0; a < N; a++) if (m.right[a] > GATE1 - 1 + m.wheels && m.right[a] >= GATE1 || m.up[a] > GATE1 - 1 + m.wheels && m.up[a] >= GATE1) return "a bulkhead without its wheel";
    for (int i = 0; i < HIDE; i++) { const int h = m.hide[i]; if (!m.room[h] || hall(f, h) || d[h] < f.least) return "a hiding place too near"; for (int j = 0; j < i; j++) if (m.hide[j] == h) return "two hiding places in one room"; for (int w = 0; w < m.wheels; w++) if (m.wheel[w] == h) return "a hiding place at a wheel"; }
    if (f.wet >= f.nd) for (int i = 0; i < m.nways; i++) if (!m.air[at(m.way[i].d, m.way[i].c, m.way[i].r)]) return "no dry room behind a way in"; return nullptr;
}
'''+s[b:]
# once
r('static thread_local int par[N];','static thread_local int par[N];\n    m.wheels = r.of(WHEELS + 1); m.nways = 0; for (int i = 0; i < f.always; i++) m.way[m.nways++] = f.way[i];\n    { int q[WAYS], n = 0; for (int i = f.always; i < f.nways; i++) q[n++] = i; for (int k = f.always ? r.of(f.open + 1) : 1 + r.of(f.open); k > 0 && n; k--) { const int j = r.of(n); m.way[m.nways++] = f.way[q[j]]; q[j] = q[--n]; } }\n    const double seal = r.u() * .14, loops = .03 + r.u() * .17, open = .08 + r.u() * .2, gates = m.wheels ? .1 + r.u() * .1 : 0; const int stairs = 2 + r.of(3);   // the character of this layout')
r('std::vector<int> no; for (int i = 0; i < f.nways; i++) no.push_back(at(f.way[i].d, f.way[i].c, f.way[i].r));','''std::vector<int> no; for (int i = 0; i < m.nways; i++) no.push_back(at(m.way[i].d, m.way[i].c, m.way[i].r));
    for (int a = 0; a < N; a++) if (m.room[a] && !hall(f, a) && r.u() < seal && std::find(no.begin(), no.end(), a) == no.end()) { m.room[a] = false; m.rooms--; }      // sealed off: solid, nothing to see or to get into''')
r('for (int k = 0; k < 3; k++) for (int t = 0; t < 60; t++)','for (int k = 0; k < stairs; k++) for (int t = 0; t < 60; t++)'); r('// three stairs a deck','// two to four stairs a deck'); r('f.nx * k / 3 + r.of(f.nx / 3 + 1)','f.nx * k / stairs + r.of(f.nx / stairs + 1)')
r('auto kind = [&] { const double u = r.u(); return (uint8_t)(u < .66 ? DOOR : u < .84 ? OPEN : u < .93 ? GATE1 : GATE2); };','auto kind = [&] { const double u = r.u(); return (uint8_t)(u < gates ? GATE1 + r.of(m.wheels) : u < gates + open ? OPEN : DOOR); };')
r('else if (r.u() < .13) q = kind(); }','else if (r.u() < loops) q = kind(); }\n    {   // what hangs on no open way in (a half without one, a corner cut off by sealed rooms): a few rooms are sealed too, more than that is drawn again\n        std::vector<int> ok; for (int a : no) ok.push_back(root(a)); int lost = 0; for (int a = 0; a < N; a++) if (m.room[a] && std::find(ok.begin(), ok.end(), root(a)) == ok.end()) { if (hall(f, a)) return false; m.room[a] = false; m.rooms--; lost++; }\n        if (lost > m.rooms / 12) return false;\n        for (int a = 0; a < N; a++) { if (!m.room[a]) m.right[a] = m.up[a] = m.stair[a] = 0; } }')
a=s.index('    static thread_local int d0[N], d1[N];'); b=s.index('    if (f.wet) {\n',a)
s=s[:a]+'''    static thread_local int dk[WHEELS + 1][N]; if (reach(f, m, pass(m.wheels), m.dist) != m.rooms) return false; std::vector<int> used = no;
    for (int k = 0; k <= m.wheels; k++) { reach(f, m, pass(k), dk[k]); if (k == m.wheels) break; m.wheel[k] = pick(f, m, dk[k], used, (std::min)(k ? f.apart : 3, f.apart), (std::min)(4 + k, f.least + (k > 0)), r); if (m.wheel[k] < 0) return false; used.push_back(m.wheel[k]); }
    int behind = 0; for (int h = 0; h < HIDE; h++) { int a = h ? -1 : pick(f, m, m.dist, used, f.apart, f.least, r, true); if (a < 0) a = pick(f, m, m.dist, used, f.apart, f.least, r); if (a < 0) return false; m.hide[h] = a; used.push_back(a); behind += dk[0][a] < 0; } if (m.wheels && behind < 2) return false;
'''+s[b:]
r('if (f.wet >= f.nd) m.air[no[0]] = true; ','if (f.wet >= f.nd) for (int a : no) m.air[a] = true; '); r('the first room behind the way in is dry','the room behind every way in is dry')
r('for (int k = 0; k < 3; k++) { const int* open = k == 0 ? d0 : k == 1 ? d1 : m.dist;','for (int k = 0; k <= m.wheels; k++) { const int* open = dk[k];')
# pieces
r('uPlate2X, uPlate2Y, kUnits','uPlate2X, uPlate2Y, uPlate3X, uPlate3Y, kUnits'); r('Put wheel[2];','Put wheel[WHEELS];'); r('for (int w : m.wheel) key[w] = true;','for (int w = 0; w < m.wheels; w++) key[m.wheel[w]] = true;')
r('for (int i = 0; i < f.nways; i++) if (f.way[i].side == s && at(f.way[i].d, f.way[i].c, f.way[i].r) == a)','for (int i = 0; i < m.nways; i++) if (m.way[i].side == s && at(m.way[i].d, m.way[i].c, m.way[i].r) == a)')
r('for (int i = 0; i < f.nways; i++) top = top || (f.way[i].side == 4 && hall(f, at(f.way[i].d, f.way[i].c, f.way[i].r)));','for (int i = 0; i < m.nways; i++) top = top || (m.way[i].side == 4 && hall(f, at(m.way[i].d, m.way[i].c, m.way[i].r)));')
r('add((e == GATE1 ? uPlate1X : uPlate2X) + !X','add(uPlate1X + 2 * (e - GATE1) + !X'); r('for (int w = 0; w < 2; w++) if (m.wheel[w] == a)','for (int w = 0; w < m.wheels; w++) if (m.wheel[w] == a)')
r('m.air[a] && m.wheel[0] != a && m.wheel[1] != a)','m.air[a] && !(key[a] && std::find(m.wheel, m.wheel + m.wheels, a) != m.wheel + m.wheels))')

# ---- a hold: a box of rooms that are not there, open from the deck under it to the sky, galleries along both sides (the Dark Freighter) ----
r('uint8_t w[ND][NX]; };','uint8_t w[ND][NX]; int none[6]; int maxWheels; };   // none: decks from..below, columns from..below, rows from..below: an open hold (all 0 = there is none), needs a floor under it and galleries beside it; maxWheels: 0 = up to three, -1 = none\n                                                               ')
r('template <class F> inline void around(','inline bool gone(const Cfg& f, int d, int c, int r) { const int* q = f.none; return d >= q[0] && d < q[1] && c >= q[2] && c < q[3] && r >= q[4] && r < q[5]; }\ninline bool hold(const Cfg& f, int a) { const int* q = f.none; return q[1] > q[0] && C(a) >= q[2] && C(a) < q[3] && D(a) >= q[0] - 1 && D(a) < q[1]; }   // its floor and its galleries: open, no stairs, nothing in the way\ntemplate <class F> inline void around(')
r('!hall(f, a) && !m.stair[a] && !(D(a) && m.stair[a - NX * NY])) {','!hall(f, a) && !hold(f, a) && !m.stair[a] && !(D(a) && m.stair[a - NX * NY])) {')
r('m.wheels = r.of(WHEELS + 1);','m.wheels = f.maxWheels < 0 ? 0 : r.of(WHEELS + 1);')
r('m.room[a] = D(a) < f.nd && C(a) < f.nx &&','m.room[a] = D(a) < f.nd && C(a) < f.nx && !gone(f, D(a), C(a), R(a)) &&')
r('if (m.room[a] && !hall(f, a) && r.u() < seal','if (m.room[a] && !hall(f, a) && !hold(f, a) && r.u() < seal')
r('|| hall(f, a) || hall(f, b) || (d + 2','|| hall(f, a) || hall(f, b) || hold(f, a) || hold(f, b) || (d + 2')
r('    for (int d = 0; d + 1 < f.nd; d++) for (int k = 0; k < stairs','    for (int a = 0; a < N; a++) if (m.room[a] && hold(f, a)) { if (C(a) + 1 < f.none[3] && m.room[a + NY]) { m.right[a] = OPEN; par[root(a)] = root(a + NY); } if (D(a) == f.none[0] - 1 && R(a) + 1 < NY && m.room[a + 1]) { m.up[a] = OPEN; par[root(a)] = root(a + 1); } }\n    for (int d = 0; d + 1 < f.nd; d++) for (int k = 0; k < stairs')
r('w.push_back({a, 0});','if (!m.right[a]) w.push_back({a, 0});') if False else None
r('!(hall(f, a) && hall(f, a + NY)))','!(hall(f, a) && hall(f, a + NY)) && !(hold(f, a) && hold(f, a + NY)))'); r('!(hall(f, a) && hall(f, a + 1)))','!(hall(f, a) && hall(f, a + 1)) && !(hold(f, a) && D(a) == f.none[0] - 1))')
r('const bool roofed = up >= 0 && m.room[up];','const bool roofed = up >= 0 && (m.room[up] || gone(f, D(up), C(up), R(up)));')
r('const bool in = b >= 0 && m.room[b]; if (in && s >= 2) continue;','const bool in = b >= 0 && m.room[b]; if (in && s >= 2) continue; if ((s & 1) && b >= 0 && gone(f, D(b), C(b), R(b))) { add(uRail, p[0], p[1] + (s == 1 ? CY / 2 : -CY / 2), p[2]); continue; }')
r('uPlate3Y, kUnits','uPlate3Y, uRail, kUnits'); r('if (hl || from ||','if (hl || hold(f, a) || from ||')
assert 'f.way[' not in s.replace('m.way[m.nways++] = f.way[','') , re.findall('.{40}f\\.way\\[.{30}',s)
open(P+"explore_decks2.hpp","w",encoding="utf8").write(s)
import fix_hall; fix_hall.patch(P + "explore_decks2.hpp")
