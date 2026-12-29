"""clearance.py (28 Dec 2026): one clearance check for every Explorer site. A voxel copy of what ships (rock, walls, furniture); every floor cell knows how wide the
free space round a standing body is (0.7 .. 1.8 m over the floor: a sloping floor is no wall; what is lower only blocks where the body itself would stand) and how high the air is. For each place to go the WIDEST way from the door is searched (maximin),
so the number is the narrowest spot nobody can avoid.   python clearance.py site [site ...] | all   -> work/clearance/<site>.json + a line each
Capsule: 0.78 m wide, 1.72 m high. Wanted: way >= 1.6 m, doorway >= 1.4 m, air >= 2.3 m in a doorway and 2.6 m elsewhere."""
import os, sys, json, re, time; import numpy as np
from scipy.ndimage import distance_transform_edt, binary_dilation, label; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import minimum_spanning_tree, breadth_first_order
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, H + "/sites", H + "/sites2", H + "/house"]; W = H + "/work/clearance"; os.makedirs(W, exist_ok=True)
from walkcheck import Walk; from kit import rot
MINES = ["quick", "wet", "old", "cavern", "ruin", "maze"]; POOL = ["p%02d" % i for i in range(12)]
def npz(p): d = np.load(p); return d["v"].astype(float), d["t"]
def climbs(name, steps, last):
    """every ledge of a way up: a place to stand, air to jump, the next one near enough (rise <= 1.24 m, 2.6 m across)"""
    P, R, A, _ = last; bad = []; L = []
    for q in steps:
        for i, p in enumerate(q):
            m = (np.hypot(*(P - np.array(p)).T[:2]) < (.75 if 0 < i < len(q) - 1 else 2.)) & (np.abs(P[:, 2] - p[2]) < .5); air = A[m].max() if m.any() else 0
            if air < 2.85 - .8 * (i == len(q) - 1) or (i and (q[i][2] - q[i - 1][2] > 1.24 or np.hypot(q[i][0] - q[i - 1][0], q[i][1] - q[i - 1][1]) > 3.3)): bad.append((np.round(p, 1).tolist(), round(float(air), 1)))
    print("%-12s ways up %d, ledges %d, bad %s" % (name, len(steps), sum(len(q) - 2 for q in steps), bad or "none"), flush=True); return bad
def pieces(pl, parts):
    o = {}
    for q in pl:
        if parts.FLAGS[q[0]] == 3: continue
        S = parts.PARTS[q[0]]; v, t = o.setdefault(q[0], (np.concatenate(S.v), np.concatenate(S.t))); yield v * q[7:10] @ rot(*q[4:7]).T + q[1:4], t
def cells(parts, lo, hi, st):
    """-> positions, half width, headroom of every place a body could stand (0.3 m half width at least)"""
    w = Walk(lo, hi, st); g = w.solid(parts); a, b = int(round(.7 / st)), int(round(1.95 / st)); nz = g.shape[2]; ring = {}; P, R = [], []; roof = np.full(g.shape[:2], nz); Q = [[] for _ in range(3)]
    d = lambda k: ring.setdefault(k, (distance_transform_edt(~g[:, :, k]) * st if g[:, :, k].any() else np.full(g.shape[:2], 9.)).astype(np.float32))
    for k in range(nz - b - 2, -1, -1):
        top = g[:, :, k] & ~g[:, :, k + 1]; roof = np.where(g[:, :, k + 2], k + 2, roof)
        if not top.any(): continue
        i, j = np.where(top & (roof - k - 1 >= int(1.75 / st)))
        if len(i): h = np.min([d(m)[i, j] for m in range(k + a, k + b + 1)], 0); leg = d(k + int(round(.5 / st)))[i, j]; h = np.where(leg < .39, np.minimum(h, leg), h); m = h > .3; Q[0].append(np.stack([i[m], j[m], np.full(m.sum(), k)], 1)); Q[1].append(h[m]); Q[2].append((roof[i, j][m] - k - 1) * st)
        [ring.pop(q) for q in [q for q in ring if q > k + b]]
    I = np.concatenate(Q[0]); return w.lo + (I + [.5, .5, 1]) * st, np.concatenate(Q[1]), np.concatenate(Q[2]), I, g
def stuck(P, R, A, I, solid, s, E, links, st, step, sea, mouth, lo):
    """everywhere a player can get, falls and slides included (off any edge within 0.75 m), and cannot come back from on foot: steps, 1.15 m jumps, `links`, swimming up"""
    solid = binary_dilation(solid, np.ones((3, 3, 1), bool))   # a wall one voxel thin, crossed at a slant, is still a wall
    n = len(P); key = I[:, 0].astype(np.int64) * solid.shape[1] + I[:, 1]; code = key * 4096 + I[:, 2]; ok = R >= .3; sh = solid.shape
    if mouth is not None:   # shut at x = mouth, the hollow is closed: what pokes out through the rock is not a place
        shut = binary_dilation(solid, np.ones((1, 1, 3), bool)); shut[:int((mouth - lo[0]) / st)] = True; l, _ = label(~shut); up = np.minimum(I[:, 2] + int(1.1 / st), sh[2] - 1); c = l[I[:, 0], I[:, 1], up]; ok &= (c == c[s]) | (I[:, 0] * st + lo[0] < mouth)
    F = [E, E[:, ::-1]]   # one way, there
    def clear(a, di, dj, r, up):   # no wall between: along the way at chest height over the higher end
        o = np.zeros(len(a), bool)
        for q in range(r + 1): o |= solid[I[a, 0] + round(di * q / r), I[a, 1] + round(dj * q / r), np.minimum(I[a, 2] + int(1. / st) + up, sh[2] - 1)]
        return ~o
    for r in (3, 6, 8):
        for q in range(16):
            di, dj = int(round(r * np.cos(q * np.pi / 8))), int(round(r * np.sin(q * np.pi / 8))); m = (I[:, 0] + di >= 0) & (I[:, 0] + di < sh[0]) & (I[:, 1] + dj >= 0) & (I[:, 1] + dj < sh[1]) & ok; a = np.where(m)[0]; a0 = clear(a, di, dj, r, 0); k2 = (key[a] + di * sh[1] + dj)
            if r <= 6: b = np.searchsorted(code, k2 * 4096 + I[a, 2] - int(step / st)) - 1; g = (b >= 0) & (key[b] == k2); g &= a0 & ok[b] & (A[b] > P[a, 2] - P[b, 2] + 1.6); F.append(np.stack([a[g], b[g]], 1)); w = P[b[g], 2] < sea; w &= P[a[g], 2] < sea + .4; F.append(np.stack([b[g], a[g]], 1)[w])
            b = np.searchsorted(code, k2 * 4096 + I[a, 2] + int(step / st)); g = b < n; b[~g] = 0; d = P[b, 2] - P[a, 2]; g &= (key[b] == k2) & (d <= 1.2) & ok[b] & (A[a] > d + 1.72); g &= clear(a, di, dj, r, np.where(g, (d / st).astype(int), 0)); F.append(np.stack([a[g], b[g]], 1))
    F = np.concatenate([f for f in F if len(f)] + ([np.array(links), np.array(links)[:, ::-1]] if len(links) else [])); g = (ok[F[:, 0]] & ok[F[:, 1]]); g[len(F) - 2 * len(links):] = True; F = F[g]; M = coo_matrix((np.ones(len(F)), (F[:, 0], F[:, 1])), shape=(n, n)).tocsr()
    go = lambda m: np.isin(np.arange(n), breadth_first_order(m, s, return_predecessors=False)); return go(M) & ~go(M.T.tocsr())
def check(name, parts, lo, hi, start, to, links=(), st=.125, step=.46, sea=-1e9, mouth=None):
    """to = {name: (point, radius)}; links = [(p, q)]: jumps, ropes, stairs of ledges -- joined whatever the width"""
    t0 = time.time(); P, R, A, I, solid = cells(list(parts), lo, hi, st); sh = solid.shape; n = len(P); key = I[:, 0].astype(np.int64) * sh[1] + I[:, 1]; o = np.lexsort((I[:, 2], key)); P, R, A, I, key = P[o], R[o], A[o], I[o], key[o]; code = key * 4096 + I[:, 2]; E = []; d = int(step / st + .5)
    for di, dj in ((1, 0), (0, 1), (1, 1), (1, -1)):
        k2 = (key + di * sh[1] + dj) * 4096 + I[:, 2]; edge = (I[:, 1] + dj >= 0) & (I[:, 1] + dj < sh[1])
        for dz in range(-d, d + 1): q = np.searchsorted(code, k2 + dz); m = edge & (q < n); m[m] = code[q[m]] == k2[m] + dz; E.append(np.stack([np.where(m)[0], q[m]], 1))
    E = np.concatenate(E); c = np.minimum(np.minimum(R[E[:, 0]], R[E[:, 1]]), 2.5); L = []
    for p, q in links:
        a, b = [np.where((np.hypot(*(P - np.array(x)).T[:2]) < 1.6) & (np.abs(P[:, 2] - x[2]) < .7))[0] for x in (p, q)]
        if len(a) and len(b): near = lambda c, x: c[(np.linalg.norm(P[c] - x, axis=1) + 2 * (R[c] < .4)).argmin()]; L.append((near(a, np.array(p)), near(b, np.array(q))))
        else: print("  ", name, "link without a floor", np.round(p, 1), np.round(q, 1), len(a), len(b))
    E0, L0 = E, L
    if L: E = np.concatenate([E, L]); c = np.r_[c, np.full(len(L), 2.4)]
    s = np.where((np.linalg.norm(P - np.array(start), axis=1) < 1.6))[0]; assert len(s), (name, "no floor at the start"); s = s[R[s].argmax()]; T = stuck(P, R, A, I, solid, s, E0, L0, st, step, sea, mouth, lo); trap = []
    while T.any(): p = P[np.where(T)[0][0]]; m = T & (np.linalg.norm(P - p, axis=1) < 3); trap.append((P[m].mean(0).round(1).tolist(), int(m.sum()))); T &= ~m
    trap = [t for t in trap if t[1] >= 12]; print("%-12s stuck for good at: %s" % (name, trap[:8] or "nowhere"), flush=True)
    T = minimum_spanning_tree(coo_matrix((3. - c, (E[:, 0], E[:, 1])), shape=(n, n)).tocsr()); T = T + T.T; ord_, pre = breadth_first_order(T, s, directed=False); best = np.full(n, -1.); best[s] = 9; where = np.full(n, s)
    for v in ord_[1:]: u = pre[v]; r = min(R[v], R[u]) if abs(P[v] - P[u]).max() < 1 else 9; best[v], where[v] = (r, v) if r < best[u] else (best[u], where[u])
    c2 = np.where(np.minimum(R[E[:, 0]], R[E[:, 1]]) >= .39, np.minimum(A[E[:, 0]], A[E[:, 1]]), .1); c2 = np.minimum(c2, 6.); T2 = minimum_spanning_tree(coo_matrix((7. - c2, (E[:, 0], E[:, 1])), shape=(n, n)).tocsr()); T2 = T2 + T2.T; o2, p2 = breadth_first_order(T2, s, directed=False); air = np.full(n, -1.); air[s] = 9; aw = np.full(n, s)
    for v in o2[1:]: u = p2[v]; r = min(A[v], A[u]) if min(R[u], R[v]) >= .39 else (.1 if abs(P[v] - P[u]).max() < 1 else 9); air[v], aw[v] = (r, v) if r < air[u] else (air[u], aw[u])
    out = {}; seen = best > 0; check.last = P, R, A, seen
    for k, (p, r) in to.items():
        m = np.where(seen & (np.hypot(*(P - np.array(p)).T[:2]) < r) & (np.abs(P[:, 2] - p[2]) < 1.2))[0]
        if not len(m): out[k] = None; continue
        v = m[(best[m] + 1e-3 * R[m]).argmax()]; x = m[air[m].argmax()]
        out[k] = dict(wide=round(float(2 * best[v] + 0), 2), at=P[where[v]].round(1).tolist(), air=round(float(air[x]), 2), air_at=P[aw[x]].round(1).tolist())
    ok = [q for q in out.values() if q]; bad = [k for k, q in out.items() if not q]; w = min(ok, key=lambda q: q["wide"]) if ok else None; h = min(ok, key=lambda q: q["air"]) if ok else None; V = np.array([q["wide"] for q in ok]); print("%-12s narrowest %s m at %s | median of %d places %.2f, under 1.6: %d | lowest air %s m at %s | not reached %s (%.0f s)" % (name, w and w["wide"], w and w["at"], len(ok), np.median(V) if len(V) else 0, (V < 1.6).sum(), h and h["air"], h and h["air_at"], bad or "none", time.time() - t0), flush=True)
    json.dump(out, open(f"{W}/{name}.json", "w"), indent=0); return out
# ---- the sites ----
def box_of(parts, m=.6): V = np.concatenate([v for v, _ in parts]); return V.min(0) - m, V.max(0) + m
def chain(steps): return [e for q in steps for e in zip(q[:-1], q[1:])]
def mine(id_):
    import parts; j = json.load(open(H + f"/sites/work/gen/{id_}.json")); f = [H + f"/sites/work/gen/{q}.npz" for q in ("out_SM_EX_Mine_" + id_, id_)]; sh = npz(max(f, key=os.path.getmtime)); po = npz(H + f"/sites/work/gen/out_SM_EX_Porch_{id_}.npz"); P = [sh, po, *pieces(j["pl"], parts)]; to = {"hide%d %s" % (i, h[3]): (h[:3], 1.7) for i, h in enumerate(j["hide"])}; to.update({"room%d" % i: (r[0], 2.2) for i, r in enumerate(j["Rm"])})
    lo, hi = box_of([sh]); T = [q[1:4] for q in j["pl"] if q[0] == "Trestle"]; links = list(zip(T[:-1], T[1:])); x = np.arange(1, 14, .5); return check(id_, P, lo - [4, 0, 0], hi, (4., .5, -.1), to, [((a[0], a[1], a[2]), (b[0], b[1], b[2])) for a, b in links] + chain(j["steps"]), sea=-1e9 if j["water"] is None else j["water"])
def pool(id_):   # a room has furniture 2k or 2k + 1, and any of the loose things: two passes (every even, every odd, all loose things) hold every one of the 32 variants. What closes a passage on purpose is not in it
    for on in (0x3d5555, 0x3eaaaa): pool_(id_, on | 0xf << 18)
def pool_(id_, on):
    import parts; j = json.load(open(H + f"/sites/work/pool/{id_}.json")); d = H + "/sites/work/pool"; f = max([p for p in (d + f"/gen/low_{id_}.npz", d + f"/gen/{id_}.npz") if os.path.exists(p)], key=os.path.getmtime); sh = npz(f); keep = [g < 0 or on >> g & 1 for g in j["grp"]]
    to = {"hide%d %s" % (i, h[3]): (h[:3], 1.7) for i, h in enumerate(j["hide"]) if j["hgrp"][i] < 0 or on >> j["hgrp"][i] & 1}; lo, hi = box_of([sh]); check(id_, [sh, *pieces([q for q, k in zip(j["pl"], keep) if k], parts)], lo, hi, (11.5, 0, -.1), to, [(r[:3], r[3:6]) for r in j["ropes"]] + (lambda T: list(zip(T[:-1], T[1:])))([q[1:4] for q in j["pl"] if q[0] == "Trestle"]) + chain(j.get("steps", [])), sea=-1e9 if j["water"] is None else j["water"], mouth=10.5); climbs(id_, j.get("steps", []), check.last)
def sub_():
    import sub; S = sub.S; to = {n: (p, 1.7) for p, n in sub.HIDE}; P = [(np.concatenate(S.v), np.concatenate(S.t))]; Z = [sub.CZ + z for z in sub.DK]
    links = [((x, y - 1.6, Z[a] + .1), (x, y - 1.6, Z[b] + .1)) for x, y, a, b in ((20, 3, 0, 1), (52, -3, 0, 1), (56, 4, 0, 1), (66, -2, 0, 1), (20, 3, 1, 2), (-22, 3, 1, 2), (-46, -3, 1, 2))]   # a swimmer goes through the hatches
    links += [((9.5, 0, Z[1]), (-15.5, 0, Z[1])), ((9.5, 0, Z[1]), (9.5, 0, Z[0]))]; return check("submarine", P, (-60, -10, 1.6), (78, 10, 18.5), (9.5, 0, Z[1]), to, links, sea=1e9)
def _house():
    import house as h
    f = [h.put("Door", -.75, -5.41, h.F0, 82), h.put("CellDoor", -h.HW, -3.72, h.C, 170), h.put("Rocker", -5.4, 3.4, h.F1, -60), *(h.put(q[0], *q[1:]) for q in h.SPOTS)]; g = np.array([(x, y, z) for x in (-9.4, 9.4) for y in (-15.5, -7.6) for z in (-.42, -.40)])
    P = [*h.BASE, *f, (g, np.array([(0, 2, 4), (2, 6, 4), (1, 3, 5), (3, 7, 5)]))]; to = {"room " + n: (p, .8) for n, p in h.ROOMS.items()}; to.update({"hide " + n: ((q[0], q[1], h.F0 if n == "study" else q[2]), 1.4) for n, (w, q) in h.HIDES.items()})
    return check("house", P, (-9.5, -14.6, -1.), (9.5, 6.4, 13.4), (0, -14., -.4), to, st=.08, step=.44)
def ghost_():
    z = json.load(open(H + "/ghost/work/voyage0.json")); m = lambda n: npz(H + f"/ghost/work/out_SM_EX_Ghost_{n}.npz"); no = json.load(open(H + "/ghost/work/nocol.json")); u = {n: m(n) for n in {q[0] for q in z["put"]} if "SM_EX_Ghost_" + n not in no}
    P = [m("Hull"), m("Deck"), m("Gangway"), m("Hold"), (m("Gen")[0] + z["gen"], m("Gen")[1]), *[(u[n][0] @ rot(w).T + np.array([a, b, c]) / 100, u[n][1]) for n, a, b, c, w in z["put"] if n in u]]
    return check("ghost", P, (-50, -18, -7.5), (52, 20, 10.5), z["foot"], {"room%d" % i: (p, 1.7) for i, p in enumerate(z["room"])}, st=.1)
def estate_():
    """four drawn cellars (a fallen vault = two jumps), and each stair tower from the hall down"""
    from estate import estate_check as c; E = H + "/estate/work/"; L = [json.loads(l[5:]) for l in open(E + "mazes.txt") if l.startswith("MAZE")]; m = lambda n: npz(E + f"out_SM_EX_Estate_{n}.npz"); inc = open(H + "/../../mt_loader/plugins/explore_estate.inc").read(); ZC = [float(q) / 100 for q in re.findall(r"\{(-[\d.]+)f?, \d+, \{", inc)]; assert len(ZC) == 4
    for z in L[::2]:
        k = z["site"]; zc = ZC[k]; z["well"] = (71, 68, 43, 96)[k]; I = c.cellar(z); u = {n: m(n) for n in {q[0] for q in I}}; P = [(u[n][0] @ rot(w).T + [x, y, q + zc], u[n][1]) for n, x, y, q, w in I]
        to = {"vault%d" % a: ((*c.cell(a), zc), 1.6) for a in range(c.NX * c.NY) if z["room"][a]}; link = [((*c.cell(a), zc), (*c.cell(a + (1, c.NX)[d]), zc)) for a in range(c.NX * c.NY) for d in (0, 1) if (z["right"], z["up"])[d][a] == c.FALLEN]
        check("estate%d" % (k + 1), P, (-38.5, -4, zc - .6), (33.5, 59, zc + 5), (*c.cell(7), zc), to, link); check("tower%d" % (k + 1), [m("Shaft%d" % k), m("Ruin%d" % k), (m("Vault")[0] + [0, 5, zc], m("Vault")[1])], (-6, -14, zc - .6), (6, 7.5, 3), (0, 4.5, 0), {"first vault": ((0, 5, zc), 1.6), "front steps": ((0, -10, 0), 1.5)}, st=.1)
def tunnels():
    """the side passages of the drivable tunnels, from the bore to the room at the end (the bore itself is checked for a lorry in tun_pack.py)"""
    import parts; W_ = H + "/sites/work/tun/"; N = json.load(open(W_ + "net.json")); q = open(H + "/../../mt_loader/plugins/explore_tunnels.inc").read(); names = [m.rsplit(".", 1)[1] for m in re.findall(r'L"([^"]+)"', q[q.index("kMesh[]"):q.index("kPiece[]")])]; num = lambda a: [float(x) for x in re.findall(r"-?\d+\.?\d*", a)]
    pcs = [num(r.replace("f", "")) for r in re.findall(r"\{([^{}]+)\}", q[q.index("kPiece[]"):q.index("kLamp[]")])]; st = [num(r.split('",')[1].replace("f", "")) for r in re.findall(r'\{("tunnels_[^{]+)', q)]; steps = json.load(open(W_ + "steps.json")); OFF = np.array([-5120.03, 1231.48, -221.80])
    for i, s in enumerate(N["side"]):
        A = np.array([p for g in s["pieces"] for p in ((g[1], g[2]) if g[0] == "seg" else (np.array(g[1]) + [0, 0, min(g[3], 0)], g[1]) if g[0] == "shaft" else (g[1],))]); lo, hi = A.min(0) - [7, 7, 2], A.max(0) + [7, 7, 7]; P = []
        for k, r in enumerate(st):
            o = np.array(r[:3]) / 100 - OFF
            for p in pcs[int(r[5]):int(r[6])]:
                n = names[int(p[0])]
                if n == "SM_EX_Tun_%02d" % k: v, t = npz(W_ + "gen/out_%s.npz" % n); v = v + o; c = v[t].mean(1); m = ((c > lo - 1) & (c < hi + 1)).all(1); P += [(v, t[m])] if m.any() else []
                elif n.startswith("SM_EX_K_") and int(p[10]) != 3 and (np.abs(np.array(p[1:4]) / 100 + o - (lo + hi) / 2) < (hi - lo) / 2 + 1).all(): P += list(pieces([(n[8:], p[1] / 100 + o[0], p[2] / 100 + o[1], p[3] / 100 + o[2], p[5], p[4], p[6], *p[7:10])], parts))
        w = [q_ for q_ in steps if (np.array(q_[0]) > lo).all() and (np.array(q_[0]) < hi).all()]; a = np.array(s["pieces"][0][1]); b = np.array(s["pieces"][0][2]); check("side%02d" % i, P, lo, hi, a + (b - a) * .35, {"room (%s)" % s["kind"]: (s["room"][:3], 2.2)}, [e for q_ in w for e in zip(q_[:-1], q_[1:])]); climbs("side%02d" % i, w, check.last) if w else None
def mesa():
    """the first site; its boulder doors stand open (no riddles since 27 Dec); the pillars, the crevasse and what lies between are jumps"""
    V, T, n = [], [], 0
    for k in range(9): d = np.load(H + "/cave3/chunk_%02d.npz" % k); V.append(d["v"] / 100.); T.append(d["f"] + n); n += len(d["v"])
    q = open(H + "/../../mt_loader/plugins/explore_layout.inc").read(); num = lambda k: [float(a) / 100 for a in re.findall(r"-?[\d.]+", re.search(k + r"(?:\[\d*\])+ = \{(.*?)\}(?:;|, k)", q).group(1))]; F = 6.; P = np.array(num("kPillars")).reshape(-1, 4); c = num("kCrev"); m = num("kMouth"); e = num("kChasmEntry"); L = [(p[0], p[1], p[3]) for p in P]
    link = [((c[0] - 2.9, c[1], F), (c[0] + 2.9, c[1], F)), ((e[0], e[1], F), L[0]), *zip(L[:-1], L[1:])]; to = {"loot%d" % i: (tuple(float(a) / 100 for a in g[:3]), 1.5) for i, g in enumerate(re.findall(r"\{(-?[\d.]+)f,(-?[\d.]+)f,([\d.]+)f,-?[\d.]+f,\d\}", q[q.index("kLoot"):]))}
    to.update({"plates": ((18, -18, F), 2.), "drop ledge": ((-4.5, -3.15, F), 1.5), "cave": ((*num("kCave"), F), 2.), "crevasse floor": ((c[0], c[1], 3.5), 2.), "chasm floor": ((16, 12, 3.6), 3.), "sump floor": ((-4, -9, 3.6), 3.)}); import parts; G = [("Stage", float(g[0]) / 100, float(g[1]) / 100, float(g[2]) / 100, float(g[3]), 0, 0, 1, 1, 1) for g in re.findall(r"\{(-?[\d.]+)f,(-?[\d.]+)f,([\d.]+)f, 1.0000f,1.0000f,1.0000f, 0.0f,([\d.]+)f,0.0f, 11,", q)]; assert len(G) == 4
    p = [g[1:4] for g in G]; o = lambda g, d: (g[1] - d * (g[4] == 0), g[2] - d * (g[4] != 0), g[3]); ways = [[(p[i][0] - 2 * (i == 0), p[i][1] - 2 * (i > 0), 3.5), o(G[i], .7), o(G[i + 1], .7), (p[i + 1][0] + .7 * (i == 0), p[i + 1][1] + 1. * (i > 0), F)] for i in (0, 2)]
    check("mesa", [(np.concatenate(V), np.concatenate(T)), *pieces(G, parts)], (-15, -36, 1), (32, 24, 20), (m[0], m[1] + 1, 4.25), to, link + [e for w in ways for e in zip(w[:-1], w[1:])]); climbs("mesa", ways, check.last)
SITES = {**{m: (lambda m=m: mine(m)) for m in MINES}, **{p: (lambda p=p: pool(p)) for p in POOL}, "submarine": sub_, "house": _house, "ghost": ghost_, "estate": estate_, "mesa": mesa, "tunnels": tunnels}
if __name__ == "__main__":
    for s in (sys.argv[1:] if sys.argv[1:] != ["all"] else SITES): SITES[s]()
