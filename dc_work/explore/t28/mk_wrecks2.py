P=r"D:\MTLiveMap\mt_loader\plugins\\"; s=open(P+"explore_wrecks_wip.hpp",encoding="utf8").read()
def r(a,b,n=1):
    global s; assert s.count(a)==n,(s.count(a),a); s=s.replace(a,b)
r('// explore_wrecks.hpp (27 Dec 2026)','// explore_wrecks2_wip.hpp (28 Dec 2026, the second set): explore_wrecks_wip.hpp on explore_decks2.hpp: the ways in that are open, 0 to 3 wheels, sealed rooms and stairs all by the code.\n// explore_wrecks.hpp (27 Dec 2026)')
r('#include "explore_decks.hpp"','#include "explore_decks2.hpp"\n#include "explore_decks.hpp"   // only its kUnits, for the size of kKit'); r('#include "explore_wrecks_cfg.inc"','#include "explore_wrecks_cfg_s2.inc"'); r('#include "explore_wrecks.inc"','#include "explore_wrecks_s2.inc"'); s=s.replace('decks::','decks2::').replace('namespace decks;','namespace decks2;').replace('kCfg[','kCfg2[')
r('kParts = decks2::uPlate1X + 6;','kParts = decks2::kUnits + 2;'); r('plate[2][2] = {}','plate[decks2::WHEELS][2] = {}'); r('bool up[2] = {}; double upAt[2] = {-1, -1},','bool up[decks2::WHEELS] = {}; double upAt[decks2::WHEELS] = {-1, -1, -1},')
r('// ---- building ----','''// ---- building ----
static const wchar_t* unit(int kit, int u) { using namespace decks2; return u <= uPlate2Y ? kKit[kit][u] : u == uRail ? ghost::kMesh[ghost::mRail] : kKit[kit][u - 4]; }   // shortcut: the third wheel's plates look like the first one's until the pack has a third colour''')
r('const bool gate = u >= uPlate1X;','const bool gate = u >= uPlate1X && u <= uPlate3Y;'); r('pile(s.host[q].o, kKit[kit][u], v, u != uLamp)','pile(s.host[q].o, unit(kit, u), v, u != uLamp)')
r('for (int w = 0; w < 2; w++) if (!s.up[w] &&','for (int w = 0; w < s.m.wheels; w++) if (!s.up[w] &&'); r('for (int g = 0; g < 2; g++) if (S_[near_].upAt','for (int g = 0; g < decks2::WHEELS; g++) if (S_[near_].upAt')
r('const decks2::Way& w = kCfg2[k].way[0];','const decks2::Way& w = S_[k].st && S_[k].m.nways ? S_[k].m.way[0] : kCfg2[k].way[0];')
r('kSite[k] = kSite0[k]; sites::Place','kSite[k] = kSite0[k]; kSite[k].h1 = kSite[k].h0 + decks2::HIDE; sites::Place')
r('w < c.nways; w++','w < q.m.nways; w++'); 
i=s.index('// ---- the test'); s=s[:i]+s[i:].replace('c.way[','q.m.way['); r('for (int w = 0; w < 2; w++) { const auto& h = q.f.wheel[w];','for (int w = 0; w < q.m.wheels; w++) { const auto& h = q.f.wheel[w];'); r('for (int h = 0; h < 6; h++) if (!g.empty()','for (int h = 0; h < decks2::HIDE; h++) if (!g.empty()')
i=s.index("static void init()"); j=s.index("{",i)+1; s=s[:j]+"\n    sites::noSub = true;   // the drawn Silent Submarine is one of ours now"+s[j:]
open(P+"explore_wrecks2_wip.hpp","w",encoding="utf8").write(s)
