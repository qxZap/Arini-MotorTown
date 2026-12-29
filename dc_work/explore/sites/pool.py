"""pool.py (28 Dec 2026): insides that fit behind ANY door, and what an expedition's code changes in them.   python pool.py [n ...]
An inside is a gen.Mine whose rock begins at x = X0 in every door's frame with the very same outline (noise and passage are fixed there), so a door
brings its porch + a piece of passage as far as X0 and any inside goes on from there. New against gen.py: steep places --
chimneys up to a store, wells down to a level of their own, chasms wider than a jump -- and VARIANTS: which passages are closed (caved in, boarded),
how each room is furnished (two ways), which loose things lie about, how high the water stands, which hiding places count. Every variant is walked:
each of its hiding places can be reached AND left. 28 Dec 2026: a hook reaches 2 m, so every such place also has ledges 1.15 m apart up its wall (gen.ledges):
hop them, or climb hook by hook; down on the rope from the edge at your feet. Nobody needs a suit to get out."""
import os, sys, json
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order
import gen, parts
from gen import Bad, line
H = os.path.dirname(os.path.abspath(__file__)); W = H + "/work/pool"; os.makedirs(W, exist_ok=True); X0 = 10.; ONE = 99.; NVAR = 32
R = dict(brown=((.50, .40, .31), (.47, .37, .26)), red=((.56, .37, .27), (.50, .33, .22)), grey=((.45, .42, .38), (.40, .37, .32)), dark=((.38, .33, .29), (.35, .30, .24)), ochre=((.58, .47, .30), (.52, .42, .26)))
#    id, seed, plan, rock, ore, lit.  plan: size + what is in it
POOL = [("p00", 101, "small", "red", "iron", .5), ("p01", 102, "small", "ochre", "copper", .5), ("p02", 103, "small", "grey", "amethyst", .4),
        ("p03", 104, "medium", "brown", "gold", .5), ("p04", 105, "medium", "dark", "coal", .35), ("p05", 106, "chasms", "red", "iron", .45), ("p06", 107, "wet", "grey", "copper", .35), ("p07", 108, "wells", "ochre", "sulphur", .4),
        ("p08", 109, "deep", "brown", "gold", .4), ("p09", 110, "maze", "dark", "coal", .25), ("p10", 111, "cavern", "grey", "amethyst", .4), ("p11", 112, "big", "brown", "gold", .35)]
class Free:   # no hill: the doors are tried afterwards (fits())
    x0, y0, Z = -30, -90, np.full((161, 181, 8), np.nan)
    def blocked(s, x, y, z0, z1): return np.zeros(np.broadcast(x, y).shape, bool)
class In(gen.Mine):
    def __init__(s, spec, k): super().__init__(spec, Free(), k); s.rope, s.plugs, s.XF, s.XE, s.SH = [], [], 2., X0 + .4, X0
    def clear(s, pts, h, w, near=()):
        p = np.atleast_2d(np.asarray(pts, float)); return bool((p[:, 2] + h < 7.5).all()) and super().clear(pts, h, w, near)
    def spot(s, lv, tries=600):   # a node with room for one more way, and a direction
        c = [i for i, q in enumerate(s.N) if q["lv"] == lv and i > 1 and q["room"] is None and len(q["dirs"]) < 4]
        for _ in range(tries):
            a = c[s.r.integers(len(c))]; an = s.r.uniform(-np.pi, np.pi)
            if s.ok_dir(a, an): yield a, an, s.N[a]["p"], np.array([np.cos(an), np.sin(an), 0])
    def add_room(s, c, z, d, lv): s.Rm.append((tuple(c), *z)); s.room_in.append(d); s.room_lv.append(lv)
    def chimney(s, lv, lo, hi):
        """up: a round shaft at the end of a short way; a store beside its top"""
        for a, an, p, u in s.spot(lv):
            dz = s.r.uniform(lo, hi); q = p + u * s.r.uniform(6, 8.5); up = np.array([0, 0, dz]); c = q + up + u * 5.2; z = (s.r.uniform(3.4, 4.2), s.r.uniform(3.2, 3.8), 3.3)
            if s.clear(line(p, q), 2.7, 1.5, [(*p, 4.6)]) and s.clear([q + [0, 0, k] for k in range(4, int(dz) + 1)], 3, 1.6, [(*q, 3)]) and s.clear([c + [np.cos(t) * z[0] * k, np.sin(t) * z[0] * k, 0] for t in np.arange(0, 6.2, .5) for k in (0, .6, 1)], 3.4, .3, [(*(q + up), 2.4)]):
                b = s.node(q, lv); s.link(a, b); s.N[b]["room"] = -1; s.Sh.append((q[0], q[1], q[2], q[2] + dz + 3.1, 2.2)); s.climb = getattr(s, "climb", []) + [(q, 2.2, q[2], q[2] + dz, [an + np.pi], an)]; s.P.append((tuple(q + up + u * 1.0), tuple(c), 1.3, 2.7)); s.E.append((None, None, "bare")); s.add_room(c, z, an + np.pi, 9)
                s.put("Beam", q + up + [0, 0, 2.45] + u * .5, np.degrees(an)); s.rope.append((tuple(q), tuple(q + up + u * 2.9), dz + 1.6)); return
        raise Bad("no chimney")
    def well(s, lv, lo, hi, n=2):
        """down: a pit at the end of a short way; at its foot passages of their own"""
        for a, an, p, u in s.spot(lv):
            dz = s.r.uniform(lo, hi); q = p + u * s.r.uniform(7, 9); f = q - [0, 0, dz]; e = q - u * 3.1
            if s.clear(line(p, q), 2.8, 2.0, [(*p, 4.6)]) and s.clear([q - [0, 0, k] for k in range(3, int(dz) + 1)] + [f], 2.6, 2.4, [(*q, 2.4)]):
                t = s.node(q, lv); s.link(a, t); s.N[t]["room"] = -1; nl = 20 + len(s.Sh); b = s.node(f, nl); s.Sh.append((q[0], q[1], f[2], q[2] + 3.2, 2.3)); s.climb = getattr(s, "climb", []) + [(q, 2.3, f[2], q[2], b, an + np.pi)]; s.put("Beam", q + [0, 0, 2.55], np.degrees(an)); s.rope.append((tuple(e), tuple(f), dz + 1.6)); s.grow(nl, n, 8, 11, .7); s.rooms(nl, 1, .9); return
        raise Bad("no well")
    def chasm(s, lv, deep=5.):
        """a pit across a passage, 7.6 m wide at the passage's floor; ledges lead out on both sides (flight())"""
        for a, an, p, u in s.spot(lv):
            l = s.r.uniform(17, 20); b = p + u * l; m = p + u * l / 2 - [0, 0, deep]
            if s.clear(line(p, b), 2.7, 1.35, [(*p, 4.6)]) and s.clear([m + [np.cos(t) * 4.2, np.sin(t) * 4.2, 0] for t in np.arange(0, 6.2, .4)] + [m], deep + 4, .3):
                j = s.node(b, lv); s.link(a, j, 1.35, 2.8, "bare"); s.add_room(m, (4.3, 4.3, deep + 4.2), None, 9); s.put("Beam", m + [0, 0, deep + 2.75], np.degrees(an)); e, f = p + u * (l / 2 - 5.2), p + u * (l / 2 + 5.2)
                s.rope += [(tuple(e), tuple(f), 9.), (tuple(e), tuple(m), deep + 2), (tuple(f), tuple(m), deep + 2)]; s.climb = getattr(s, "climb", []) + [(m, deep, q) for q in (an, an + np.pi)]; s.put("HeapLow", m + u * 2, s.r.uniform(0, 360)); s.hide.append((m - u * 1.4 + [.4, .4, 0], "at the bottom of the chasm")); s.grow(lv, 1, 8, 11, 1.); return
        raise Bad("no chasm")
    def flight(s, m, deep, top):
        """the ledges along a chasm's wall, from its bottom to the lip in direction top"""
        n = int(np.ceil(deep / 1.15)) - 1; P = []
        for k in range(n, 0, -1):   # k = how many under the lip
            a = top + np.radians(30 + 26 * (k - 1)); z = deep * (1 - k / (n + 1)); h = deep + 4.2; r = 4.3 * np.sqrt(1 - (max(z - .3 * h, 0) / (.7 * h)) ** 2); d = np.array([np.cos(a), np.sin(a), 0]); s.put("Stage", m + d * r + [0, 0, z], np.degrees(a)); P.append(m + d * (r - .7) + [0, 0, z])
        s.steps.append([m + (P[0] - m) * [.45, .45, 0], *P, m + np.array([np.cos(top) * 4.9, np.sin(top) * 4.9, deep])])
    def layout(s):
        s.room_in, s.room_lv = [], []; a = s.node((-6, 0, 0), 0); m = s.node((X0 + 2.2, 0, 0), 0); b = s.node((X0 + 12 + s.r.uniform(0, 3), 0, -1.9), 0); s.link(a, m, 1.95, 3.7, "main"); s.link(m, b, 1.5, 3.0, "main"); s.N[a]["dirs"] += [1.6, -1.6, 3.1]; s.N[m]["dirs"] += [1.6, -1.6]; G, pl = s.grow, s.sp["plan"]
        if pl == "small": G(0, 6, 8, 12); s.rooms(0, 4); s.chimney(0, 4.2, 4.8) if s.sp["id"] != "p02" else s.chasm(0)
        elif pl == "medium": G(0, 7, crack=.1); s.down(0, 9, 1); G(1, 5); s.loops(1, 1); s.chimney(1, 5, 8.5); s.chasm(1); s.rooms(0, 3); s.rooms(1, 2)
        elif pl == "chasms": G(0, 5); s.chasm(0); s.down(0, 10, 1); G(1, 4); s.chasm(1); s.chasm(1, 6.); s.chimney(1, 6, 9); s.rooms(0, 2); s.rooms(1, 3)
        elif pl == "wet": G(0, 7); s.rooms(0, 3); s.down(0, 9.5, 1); G(1, 5, 8, 12); s.loops(1, 1); s.chimney(1, 8.2, 9.2); s.rooms(1, 2, .9); s.chasm(0); f = s.N[[i for i, q in enumerate(s.N) if q["lv"] == 1][0]]["p"][2]; s.water = f + 4.4
        elif pl == "wells": G(0, 6); s.well(0, 8, 9.3); s.well(0, 8, 9.3); s.down(0, 9, 1); G(1, 4); s.well(1, 7, 9.3); s.chimney(1, 5, 9); s.rooms(0, 3); s.rooms(1, 2)
        elif pl == "deep": G(0, 7, crack=.15); s.drop(0, 11.5); G(1, 7, crack=.2); s.down(0, 11.5); s.loops(1, 1); s.down(1, 11.5, 2); G(2, 4); s.well(1, 8, 9.3); s.chimney(1, 6, 9); s.chimney(2, 13, 16); s.chasm(2); s.rooms(0, 2); s.rooms(1, 2); s.rooms(2, 2)
        elif pl == "maze": G(0, 19, 9, 12, .25, .3); s.loops(0, 7); s.down(0, 9, 1); G(1, 8, 9, 12, .3, .3); s.loops(1, 2); s.chimney(1, 5, 7); s.chasm(1); s.well(0, 7, 9.3, 1); s.rooms(0, 3, .85); s.rooms(1, 2, .85)
        elif pl == "cavern": G(0, 6); s.down(0, 9, 1); G(1, 3); s.cavern(1); s.chimney(1, 5, 9); s.chasm(0); s.rooms(0, 3); s.rooms(1, 1)
        elif pl == "big": G(0, 9, crack=.15); s.down(0, 10, 1); G(1, 8, crack=.15); s.loops(1, 1); s.down(1, 10, 2); G(2, 5); s.loops(2, 1); s.chasm(0); s.chasm(1); s.well(1, 8, 9.3); s.well(0, 8, 9.3); s.chimney(2, 6, 9); s.chimney(2, 13, 17); s.rooms(0, 2); s.rooms(1, 2); s.rooms(2, 1)
        for q in getattr(s, "climb", []):
            if len(q) == 3: s.flight(*q); continue
            c, r, z0, z1, ways, top = q; ways = [*(ways if isinstance(ways, list) else s.N[ways]["dirs"]), *[np.arctan2(m[1] - c[1], m[0] - c[0]) for m, *_ in s.Rm if np.hypot(m[0] - c[0], m[1] - c[1]) < 8 and abs(m[2] - z0) < 1]]; s.ledges(c, r, z0, z1, ways, top)   # (a well: the passages at its foot, known only now)
        # two furnishings per room: group 2k and 2k + 1; every piece, lamp and hiding place keeps its group
        s.grp, s.lgrp, s.hgrp = [], [], []; mark = lambda g: (s.grp.extend([g] * (len(s.pl) - len(s.grp))), s.lgrp.extend([g] * (len(s.lamps) - len(s.lgrp))), s.hgrp.extend([g] * (len(s.hide) - len(s.hgrp)))); mark(-1); k = 0
        for i in range(len(s.Rm)):
            if s.room_in[i] is None or i == getattr(s, "cav", None): continue
            if k == 9: raise Bad("too many rooms")
            a, b = s.r.permutation(gen.ROOMS)[:2]; s.dress(i, a); mark(2 * k); s.dress(i, b); mark(2 * k + 1); k += 1
        s.nroom = k; n0 = len(s.pl); s.trim(); mark(-1); loose = ("Cart", "CartOre", "Barrel", "Crate", "Rope", "Boulder", "HeapLow", "Fallen", "Tools", "Stalactite"); s.grp[n0:] = [18 + int(s.r.integers(4)) if q[0] in loose else -1 for q in s.pl[n0:]]
        # where a passage may be closed: its middle, never the way in
        for (a, b, w, h), (i, j, st) in zip(s.P, s.E):
            if i in (None, 0, 1) or st not in ("set", "crack", "slope"): continue
            a, b = np.array(a), np.array(b); d = (b - a) / np.linalg.norm(b - a); s.plugs.append(((a + b) / 2, float(np.degrees(np.arctan2(d[1], d[0]))), w, h, i > 1 and st == "slope"))
        s.plugs = [s.plugs[i] for i in s.r.permutation(len(s.plugs))[:8]]
    def field(s):   # the first metres are the same in every inside: the noise there is the doors' own
        D = super().field(); return D
    def variants(s):
        """NVAR of them: on = bits of the groups that are there (2k / 2k + 1 rooms, 18..21 loose things, 22..29 closed passages)"""
        A, B, Wt, n = s.graph; pos = s.pos; r = np.random.default_rng(s.sp["seed"] * 7 + 1); hp = np.array([p for p, _ in s.hide]); out = []; ropes = {}
        G = lambda e: coo_matrix((Wt[e], (A[e], B[e])), shape=(n, n)).tocsr(); reach = lambda M: np.isin(np.arange(n), breadth_first_order(M, s.start, return_predecessors=False)); no = 0
        long_ = np.zeros(len(A), bool); rope = np.zeros(len(A), bool)
        for p0, p1, l in s.rope: m = (Wt == 3. * l) & (np.linalg.norm(pos[A] - pos[B], axis=1) > 2.2); rope |= m; long_ |= m & (l > ONE)
        seen = set()
        while len(out) < NVAR:
            no += 1; on = 0
            if no > 900: raise Bad("too few variants")
            shut = np.zeros(n, bool); c = r.permutation(len(s.plugs))[:r.integers(0, 4 if len(s.plugs) > 5 else 2)]
            for k in range(s.nroom): on |= 1 << (2 * k + int(r.integers(2)))
            on |= int(r.integers(1, 16)) << 18
            for k in c: on |= 1 << (22 + int(k)); p, _, w, h, _ = s.plugs[k]; shut |= (np.hypot(*(pos - p).T[:2]) < w + .3) & (np.abs(pos[:, 2] - p[2]) < 1.6)
            if on in seen: continue
            for g, m in s.inway.items(): shut = shut | m if on >> g & 1 else shut
            free = ~(shut[A] | shut[B]); full, one = [(lambda M: reach(M) & reach(M.T.tocsr()))(G(e)) for e in (free, free & ~long_)]; trap = reach(G(free & ~long_)) & ~one & ~shut
            foot = reach(G(free & ~rope)) & reach(G(free & ~rope).T.tocsr())
            near = lambda ok: np.array([(ok & (np.hypot(*(pos - p).T[:2]) < 1.5) & (np.abs(pos[:, 2] - p[2]) < .8)).any() for p in hp]); there = np.array([g < 0 or on >> g & 1 for g in s.hgrp], bool); f, o, w = [near(q) & there for q in (full, one, foot)]
            if os.environ.get('DBG') and no < 6: print('dbg', no, 'trap', trap.sum(), pos[trap][:4].round(1).tolist(), 'hides', f.sum(), 'of', there.sum(), 'one', o.sum(), 'foot', w.sum(), 'ropes', rope.sum(), flush=True)
            if trap.sum() > 0 or f.sum() < max(3, .5 * there.sum()) or (f & ~w).sum() < 1: continue
            seen.add(on); out.append(dict(on=on, water=int(r.integers(3)) if s.water is not None else 0, hide=[int(i) for i in np.where(f)[0]], one=int(o.sum()), foot=int(w.sum()), shut=len(c)))
        s.var = out; s.why_no = no - len(out)
    def check(s):
        before = list(s.hide); pl = s.pl; s.pl = [q for q, g in zip(pl, s.grp) if g < 0]; super().check(); s.pl = pl
        # check() keeps what can be reached and moves it onto the floor: find each one's group again
        g, k = [], 0
        for p, name in s.hide:
            while before[k][1] != name or np.hypot(*(np.array(before[k][0]) - p)[:2]) > 2.3: k += 1
            g.append(s.hgrp[k]); k += 1
        s.hgrp = g; s.inway = {}   # group -> the floor its solid pieces take (as in gen.check)
        for (n, px, py, pz, yw, *_, sx, sy, sz), g in zip(s.pl, s.grp):
            if g < 0 or parts.FLAGS[n] == 3: continue
            V = gen.SIZE[n]; loc = (s.pos - [px, py, 0]) * [1, 1, 0] @ gen.rot(yw, 0, 0); m = (np.abs(loc[:, 0] - V[0]) < V[2] * sx + .38) & (np.abs(loc[:, 1] - V[1]) < V[3] * sy + .38) & (np.abs(s.pos[:, 2] - pz) < 1.2); s.inway[g] = s.inway.get(g, False) | m
def build(q):
    id_, seed, plan, rock, ore, lit = q; sp = dict(id=id_, seed=seed, plan=plan, style=dict(small="quick", wet="flooded", cavern="cavern", maze="maze").get(plan, "deep"), rock=R[rock][0], floor=R[rock][1], ore=ore, lit=lit, name=plan); why = {}
    for k in range(600):
        m = In(sp, k)
        try: m.layout(); m.field(); m.check(); m.shell(); m.variants()
        except Bad as e: w = str(e).split(" at ")[0].lstrip("only 0123456789"); why[w] = why.get(w, 0) + 1; continue
        break
    else: raise SystemExit("%s: no layout %s" % (id_, why))
    o = [v["one"] for v in m.var]; f = [len(v["hide"]) for v in m.var]; print("%s %s: attempt %d, %d passages, %d rooms, %d m, ropes %s m, %d pieces, %d hiding places, %d variants (%d-%d places each, %d-%d with one winch, %d-%d on foot, %d closed at most, %d refused), shell %d tris; thrown away %s" % (id_, plan, k, len(m.P), len(m.Rm), sum(np.linalg.norm(np.subtract(a[1], a[0])) for a in m.P), [round(l) for _, _, l in m.rope], len(m.pl), len(m.hide), len(m.var), min(f), max(f), min(o), max(o), min(v["foot"] for v in m.var), max(v["foot"] for v in m.var), max(v["shut"] for v in m.var), m.why_no, len(m.t), why), flush=True)
    keep = [q[1] > X0 - .3 and q not in m.clutter and q[0] != "Fallen" for q in m.pl]; m.grp = [g for g, k in zip(m.grp, keep) if k]; m.pl = [q for q, k in zip(m.pl, keep) if k]; keep = [l[0] > X0 - .3 for l in m.lamps]; m.lgrp = [g for g, k in zip(m.lgrp, keep) if k]; m.lamps = [l for l, k in zip(m.lamps, keep) if k]   # the way in is the door's own
    solid = [k for k, (q, g) in enumerate(zip(m.pl, m.grp)) if g >= 0 and parts.FLAGS[q[0]] != 3]   # furniture side by side on one floor: a few mm apart in height and turn, or its tops flicker
    for n, k in enumerate(solid): q = list(m.pl[k]); q[3] -= .005 * (n % 5); q[4] += .4 * (n % 3); m.pl[k] = tuple(q)
    os.makedirs(W + "/gen", exist_ok=True); pv, pt = gen.assemble([q for q, g in zip(m.pl, m.grp) if g < 0 and not q[0].startswith(("Set", "Rail", "Winder", "Beam"))] + [("Boulder", 0, 0, -200, 0, 0, 0, 1, 1, 1)]); np.savez_compressed(f"{W}/gen/{id_}.npz", v=m.v, t=m.t, c=gen.colours(m), rim=m.rim, rim_i=m.rim_i, path=m.path, pv=pv, pt=pt); json.dump(dict(spec=sp), open(f"{W}/gen/{id_}.json", "w"))
    np.savez_compressed(f"{W}/{id_}.npz", D=m.D); json.dump(dict(spec=sp, P=m.P, Rm=m.Rm, Sh=m.Sh, water=m.water, pl=m.pl, grp=m.grp, lamps=[[float(x) for x in l] for l in m.lamps], lgrp=m.lgrp, hide=[[*map(float, p), n] for p, n in m.hide], hgrp=m.hgrp, plugs=[[*map(float, p), y, w, h] for p, y, w, h, _ in m.plugs], ropes=[[*map(float, a), *map(float, b), l] for a, b, l in m.rope], steps=[[[float(x) for x in p] for p in q] for q in m.steps], var=m.var), open(f"{W}/{id_}.json", "w"), default=float); return m
if __name__ == "__main__":
    for q in POOL:
        if len(sys.argv) < 2 or q[0] in sys.argv[1:]: build(q)
