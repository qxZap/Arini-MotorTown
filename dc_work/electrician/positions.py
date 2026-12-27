#!/usr/bin/env python3
"""positions.py (26 Dec 2026) -- where Mangalia's electrician panels stand. Read-only on the island: nothing here is map
content, the plugin spawns every cabinet itself (mt_plugin_Electrician.dll), so no level edit and no build input.

    python positions.py            -> sites.json, mt_loader/plugins/electric_sites.inc, Downloads/BT_electric26_map.png

Street panels: free-standing on the paving 5 m behind the kerb (facades start at 7.4 m, walkers use 2.4 m), near street
corners, front to the street. Checked against surface.py's real asphalt, every placed thing of the CURRENT level exports
(walk_graph.footprints), street furniture, trees, zebras, bus stops, doors (POIs) and delivery points; asserted at the end.
Rooftop: an SM_Bld_OfficeOld_Large_02 (three windowless party walls, flat roof at 23.75 m) of the level export with room for the
stair tower beside a blank wall. Sewer: a manhole on the paving, chosen by the same rules (the interior is the plugin's).
"""
import collections, json, math, sys
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import LineString, Point, Polygon, MultiPoint
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
MET = REPO / "dc_work" / "metropolis"
sys.path[:0] = [str(MET / "pedestrians_lights"), str(MET), str(REPO)]
import walk_graph as W, design as D, poi_check, meshes as M        # noqa: E402
SEA, CZ = -22374.0, 5.0
PAVE_Z = SEA + (CZ + 0.15) * 100
N_STREET, N_SEWER, N_ROOF, BACK, SPACING = 34, 3, 3, 5.0, 330.0
CAB = (0.62, 0.30)              # half width, half depth of the cabinet's plinth, m
rng = np.random.default_rng(1226)


def main():
    L = json.load(open(MET / "layout.json"))
    st = shapely.union_all(list(poi_check.streets(L)))
    polys, keys = W.footprints(CZ)
    tree = shapely.STRtree(polys)
    O, R = W.obstacles(L)
    from scipy.spatial import cKDTree
    OT = cKDTree(O)
    zeb = cKDTree([(c["u"], c["v"]) for c in L["crosswalks"]]); zlen = np.array([c["len"] for c in L["crosswalks"]])
    bus = cKDTree([(p["u"], p["v"]) for p in L["props"] if p["kind"] == "busstop"])
    doors = cKDTree([(p["u"], p["v"]) for p in L["pois"] if p["kind"] != "BusStop"] + [(p["u"], p["v"]) for p in L["dps"] + L["retail"]] + [(s["u"], s["v"]) for s in L["spawners"]])
    jn = cKDTree(L["junctions"])
    side = shapely.union_all([LineString(s["inner"]).buffer(9.0) for s in L["sidewalks"] if len(s["inner"]) > 1])
    lots = shapely.union_all([Polygon(p["poly"]).buffer(2) for p in L["parking"] + L["pocket_parks"]] + [Polygon(c["yard"]).buffer(1) for c in L["civic"]])
    B = [b for b in L["buildings"] if "Container" not in b["mesh"] and "WaterTank" not in b["mesh"]]
    BT = cKDTree([(b["u"], b["v"]) for b in B])
    shapely.prepare(st); shapely.prepare(side); shapely.prepare(lots)

    def box(u, v, yaw, hw, hd, off=0.0):
        """oriented box; local +x = the front (toward the street), centre shifted `off` along it"""
        c, s = math.cos(yaw), math.sin(yaw)
        return Polygon([(u + c * (x + off) - s * y, v + s * (x + off) + c * y) for x, y in ((-hd, -hw), (hd, -hw), (hd, hw), (-hd, hw))])

    def hits(g, d=0.0):
        g = g.buffer(d) if d else g
        return [int(i) for i in tree.query(g) if polys[i].intersects(g)]

    def free(u, v, hw, hd, front, zebra=6.0):
        q = Point(u, v)
        d0 = st.distance(q)
        if not 4.6 <= d0 <= 5.6 or not side.contains(q) or lots.contains(q): return None
        near = shapely.ops.nearest_points(st, q)[0]
        yaw = math.atan2(near.y - v, near.x - u)
        body, room = box(u, v, yaw, hw, hd), box(u, v, yaw, 0.7, front / 2, hd + front / 2)
        if hits(body, 0.45) or hits(room, 0.05) or st.intersects(room.union(body)): return None
        d, i = OT.query((u, v), k=12)
        if (d < R[np.minimum(i, len(R) - 1)] + hw + 0.55).any(): return None
        d, i = zeb.query((u, v), k=3)
        if (d < zlen[i] / 2 + zebra).any() or bus.query((u, v))[0] < 16 or doors.query((u, v))[0] < 5: return None
        return yaw

    cand = []
    for ring in (r for g in shapely.get_parts(st) for r in shapely.get_rings(g.buffer(BACK, join_style="round"))):
        n = int(ring.length / 4)
        P = shapely.get_coordinates(shapely.line_interpolate_point(ring, np.arange(n) * 4.0))
        dj = jn.query(P)[0] if len(P) else []
        for (u, v), d in zip(P, dj):
            if not 13 < d < 40: continue
            nb = len(BT.query_ball_point((u, v), 150))
            if nb >= 25: cand.append((u, v, nb))
    print("corner candidates", len(cand))
    order = rng.permutation(len(cand))
    pick = []
    dist = collections.Counter()
    quota = {"Tomis": 7, "Ovidiu": 9, "Palazu": 5, "Navodari": 3, "Market": 4, "Mamaia": 3, "Midia": 2, "Logistics": 1}
    def district(u, v): return collections.Counter(B[i]["district"] for i in BT.query((u, v), k=9)[1]).most_common(1)[0][0]
    for i in order:
        u, v, nb = cand[i]
        if any(math.hypot(u - p["u"], v - p["v"]) < SPACING for p in pick): continue
        k = district(u, v)
        if dist[k] >= quota.get(k, 0): continue
        yaw = free(u, v, *CAB, 1.6)
        if yaw is None: continue
        dist[k] += 1
        pick.append(dict(type=0, u=u, v=v, yaw=yaw, district=k))
        if len(pick) == N_STREET: break
    print("street panels", len(pick), dict(dist))

    # the sewer's manhole: Tomis, any corner still free
    for i in rng.permutation(len(cand)):
        u, v, nb = cand[i]
        if (not any(p["type"] == 1 for p in pick) and district(u, v) not in ("Tomis", "Palazu")) or any(math.hypot(u - p["u"], v - p["v"]) < (1200 if p["type"] == 1 else 150) for p in pick): continue
        yaw = free(u, v, 0.8, 0.8, 1.2)
        if yaw is not None:
            pick.append(dict(type=1, u=u, v=v, yaw=yaw, district=district(u, v)))
            if sum(p["type"] == 1 for p in pick) == N_SEWER: break

    # the rooftop: the stair tower's rectangle beside a blank wall (-x, +x or -y of OfficeOld_Large_02), clear of everything
    deco = []
    for f in ("mpfol_mangalia_deco.jsonl", "mpfol_mangalia_life.jsonl"):
        for l in open(REPO / "static_meshes_parts" / f, encoding="utf-8"):
            r = json.loads(l); deco.append((r["X"], r["Y"], r["Z"]))
    deco = np.array(deco); ox, oy, oz = W._offset(True)
    du, dv = W.to_local((deco[:, 0] + ox) / 100, (deco[:, 1] + oy) / 100); DT = cKDTree(np.c_[du, dv]); dz = deco[:, 2] + oz
    roofs = []
    for f in sorted((REPO / "static_meshes_parts").glob("smmang_*_00000.jsonl")):
        for l in open(f, encoding="utf-8"):
            if '"SM_Bld_OfficeOld_Large_02_Lit"' in l: roofs.append(json.loads(l))
    good = []
    for r in roofs:
        wx, wy, wz, a = r["X"] + ox, r["Y"] + oy, r["Z"] + oz, math.radians(r["Yaw"])
        def loc(x, y): return W.to_local((wx + math.cos(a) * x - math.sin(a) * y) / 100, (wy + math.sin(a) * x + math.cos(a) * y) / 100)
        for name, (cx, cy, rot) in M.TOWER_SIDES.items():        # tower frame -> building frame (cm, deg)
            t = math.radians(rot)
            def tw(x, y): return loc(cx + math.cos(t) * x - math.sin(t) * y, cy + math.sin(t) * x + math.cos(t) * y)
            x0, y0, x1, y1 = M.TOWER_FOOT
            foot = Polygon([tw(*p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))])
            way = Polygon([tw(*p) for p in ((x0 - 250, y0), (x0, y0), (x0, y1), (x0 - 250, y1))])   # the way in at its foot
            own = [i for i in hits(foot, 0.3) if keys[i] != "SM_Bld_OfficeOld_Large_02_Lit" or polys[i].centroid.distance(Point(*loc(750, -750))) > 1]
            if own or st.distance(foot) < 1.0 or lots.intersects(foot): continue
            if [i for i in hits(way) if polys[i].centroid.distance(Point(*loc(750, -750))) > 1]: continue
            q = foot.centroid
            d, i = OT.query((q.x, q.y), k=8)
            if (d < R[np.minimum(i, len(R) - 1)] + 3.6).any(): continue
            jj = [j for j in DT.query_ball_point((q.x, q.y), 6) if foot.buffer(0.4).contains(Point(du[j], dv[j]))]
            if jj: continue
            rk = [j for j in DT.query_ball_point(loc(750, -750), 9) if dz[j] > wz + 2300]
            px, py = M.ROOF_PANEL[name]
            if any(math.hypot(du[j] - loc(px, py)[0], dv[j] - loc(px, py)[1]) < 1.9 for j in rk): continue
            sx, sy = M.ROOF_STEPS[name]
            if any(math.hypot(du[j] - loc(sx, sy)[0], dv[j] - loc(sx, sy)[1]) < 2.6 for j in rk): continue
            rd = st.distance(q)
            if rd < 45: good.append((rd, name, r, loc(px, py), (q.x, q.y), rot))
    print("rooftop fits", len(good), "of", len(roofs), "buildings")
    good.sort(key=lambda g: (district(*g[4]) != "Tomis", g[0]))
    for rd, name, r, pan, q, rot in good:
        if sum(p["type"] == 2 for p in pick) == N_ROOF: break
        if any(p["type"] == 2 and math.hypot(pan[0] - p["u"], pan[1] - p["v"]) < 900 for p in pick): continue
        pick.append(dict(type=2, u=pan[0], v=pan[1], yaw=0.0, district=district(*q), roof=dict(label=r["actor_label"], side=name,
                    b=[r["X"] + ox, r["Y"] + oy, r["Z"] + oz, r["Yaw"]], foot=list(q))))
    # ---- names, sizes, world coordinates
    marks = [(c["name"], c["u"], c["v"]) for c in L["civic"]] + [(d["label"], d["u"], d["v"]) for d in L["dps"] + L["retail"] + L["showcase_dps"]] + [("the central park", L["park"]["plaza"]["u"], L["park"]["plaza"]["v"])]
    CT = {k: np.mean([(b["u"], b["v"]) for b in B if b["district"] == k], axis=0) for k in set(b["district"] for b in B)}
    ren = {"Agigea": "Agigea", "Constanta": "Mangalia"}
    num = 0
    for p in pick:
        num += 1
        p["no"] = num
        n, mu, mv = min(marks, key=lambda m: math.hypot(m[1] - p["u"], m[2] - p["v"]) )
        md = math.hypot(mu - p["u"], mv - p["v"])
        x, y = W.world_cm(p["u"], p["v"]); mx, my = W.world_cm(mu, mv)
        ang = math.degrees(math.atan2(x - mx, -(y - my))) % 360            # compass from the landmark: north = -Y
        side8 = ("north", "north-east", "east", "south-east", "south", "south-west", "west", "north-west")[int((ang + 22.5) // 45) % 8]
        p["where"] = f"by {n}" if md < 60 else f"{int(round(md, -1))} m {side8} of {n}"
        nb = len(BT.query_ball_point((p["u"], p["v"]), 220))
        p["radius"] = int(np.clip(260 - nb * 0.5, 110, 200)) * 100
        p["dark"] = len(BT.query_ball_point((p["u"], p["v"]), p["radius"] / 100))
        p["x"], p["y"] = float(x), float(y)
        p["z"] = PAVE_Z
        p["wyaw"] = (math.degrees(p["yaw"]) + D.YAW + 180) % 360 - 180
        if p["type"] == 2:
            b = p["roof"]["b"]; name = p["roof"]["side"]; a = math.radians(b[3])
            px, py = M.ROOF_PANEL[name]
            p["x"], p["y"], p["z"] = b[0] + math.cos(a) * px - math.sin(a) * py, b[1] + math.sin(a) * px + math.cos(a) * py, b[2] + M.ROOF_Z
            p["wyaw"] = (b[3] + M.ROOF_PANEL_YAW[name] + 180) % 360 - 180
            cx, cy, rot = M.TOWER_SIDES[name]
            p["ax"], p["ay"], p["az"], p["ayaw"] = b[0] + math.cos(a) * cx - math.sin(a) * cy, b[1] + math.sin(a) * cx + math.cos(a) * cy, b[2], (b[3] + rot + 180) % 360 - 180
        else:
            p["ax"], p["ay"], p["az"], p["ayaw"] = p["x"], p["y"], p["z"], p["wyaw"]
    # ---- the shop (27 Dec 2026): the workshop of shop_electric.py on the left of the Agigea dock's entrance road, front to the road, across from
    # the dive / fishing / Explorer row. END = the road's dock end, world cm; a along the road into town, b to its right (metres).
    END, d, r = (-2339688.0, -1486862.0), (0.70711, 0.70711), (-0.70711, 0.70711)
    at = lambda a, b: (END[0] + (a * d[0] + b * r[0]) * 100, END[1] + (a * d[1] + b * r[1]) * 100)
    x, y = at(28.0, -19.0); u, v = W.to_local(x / 100, y / 100)
    shop = dict(u=float(u), v=float(v), x=x, y=y, z=SEA + 517.0, wyaw=135.0, depot_m=0.0)
    P = lambda bx, by: W.to_local(*(q / 100 for q in at(28.0 - by, -19.0 + bx)))      # shop frame (UE axes, m) -> local
    foot = Polygon([P(-.35, -9.35), P(14.4, -9.35), P(14.4, 14.35), P(-.35, 14.35)])
    assert not hits(foot, 0.3) and not st.intersects(foot) and OT.query((foot.centroid.x, foot.centroid.y))[0] > 14, ("the shop's place is taken", [keys[i] for i in hits(foot, 0.3)])
    # ---- asserts: independent of the search above
    for p in pick:
        if p["type"] == 2: continue
        hw, hd = CAB if p["type"] == 0 else (0.5, 0.5)
        b = box(p["u"], p["v"], p["yaw"], hw, hd)
        assert not st.intersects(b.buffer(3.0)), "asphalt"
        assert not hits(b), "inside something"
        assert bus.query((p["u"], p["v"]))[0] > 15
    assert len([p for p in pick if p["type"] == 0]) >= 25 and any(p["type"] == 1 for p in pick) and any(p["type"] == 2 for p in pick)
    d = [min(math.hypot(a["u"] - b["u"], a["v"] - b["v"]) for b in pick if b is not a) for a in pick if a["type"] == 0]
    print(f"nearest neighbours {min(d):.0f}..{max(d):.0f} m")
    for p in pick: p["km"] = math.hypot(p["u"] - shop["u"], p["v"] - shop["v"]) / 1000
    json.dump(dict(sites=pick, shop=shop), open(HERE / "sites.json", "w"), indent=1)
    write_inc(pick, shop)
    plot(L, st, pick, shop)


def write_inc(pick, shop):
    out = ["// GENERATED by dc_work/electrician/positions.py -- edit that, not this", "#pragma once",
           "// type 0 street, 1 sewer (x y z = the manhole), 2 rooftop. x y z yaw: the panel (yaw = where its front looks);",
           "// ax ay az ayaw: the way in (the manhole, the stair tower's foot). km: straight line from the shop.",
           "static const Site kSites[] = {"]
    for p in pick:
        out.append('    {%d, %d, %.1f, %.1f, %.1f, %.1f, %.1f, %.1f, %.1f, %.1f, %d, %d, %.2f, "%s", "%s"},' % (p["type"], p["no"], p["x"], p["y"], p["z"], p["wyaw"],
                   p["ax"], p["ay"], p["az"], p["ayaw"], p["radius"], p["dark"], p["km"], p["district"], p["where"]))
    out += ["};", "static const double kShop[4] = {%.1f, %.1f, %.1f, %.1f};   // x y z yaw (front to the street)" % (shop["x"], shop["y"], shop["z"], shop["wyaw"])]
    (REPO / "mt_loader" / "plugins" / "electric_sites.inc").write_text("\n".join(out) + "\n", encoding="utf-8")


def plot(L, st, pick, shop):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(16, 10), dpi=110, facecolor="#f4f1ea"); ax.set_facecolor("#cfe0ea")
    c = np.array(D.coast()).reshape(-1, 2); c = c * 1000 if np.abs(c).max() < 100 else c
    ax.fill(c[:, 0], c[:, 1], "#ece7dc", zorder=0)
    for g in shapely.get_parts(st):
        ax.fill(*g.exterior.xy, "#b9b4aa", zorder=1)
        for h in g.interiors: ax.fill(*h.xy, "#ece7dc", zorder=1)
    ls = L["park"]["lake"]; ax.fill(*np.array(ls).T, "#9cc3d8", zorder=2)
    col, nm = ("#d9861a", "#7a3fa0", "#c0262d"), ("street panel", "sewer (manhole)", "rooftop (stairs)")
    for t in range(3):
        P = [p for p in pick if p["type"] == t]
        for p in P: ax.add_patch(plt.Circle((p["u"], p["v"]), p["radius"] / 100, color=col[t], alpha=0.16, zorder=3))
        ax.scatter([p["u"] for p in P], [p["v"] for p in P], c=col[t], s=60 if t == 0 else 150, marker="os^"[t], edgecolors="w", zorder=5, label=f"{nm[t]} ({len(P)})")
        for p in P: ax.annotate(str(p["no"]), (p["u"], p["v"]), xytext=(7, 5), textcoords="offset points", fontsize=9, zorder=6)
    ax.scatter([shop["u"]], [shop["v"]], marker="*", s=420, c="#1f7a4d", edgecolors="w", zorder=6, label="Electrician's shop")
    for k in ("Tomis", "Ovidiu", "Palazu", "Navodari", "Market", "Mamaia", "Midia", "Logistics", "Agigea"):
        q = np.mean([(b["u"], b["v"]) for b in L["buildings"] if b["district"] == k], axis=0)
        ax.text(q[0], q[1], k.upper(), fontsize=15, color="#33475b", alpha=0.55, ha="center", weight="bold", zorder=4)
    ax.set_aspect("equal"); ax.invert_yaxis(); ax.legend(loc="lower right", fontsize=11); ax.set_xticks([]); ax.set_yticks([])
    ax.set_title("Mangalia: electrician panels, the streets each one feeds (circle) and the shop", fontsize=15, loc="left")
    fig.tight_layout(); fig.savefig(r"C:\Users\Milea\Downloads\BT_electric27_map.png")


if __name__ == "__main__":
    main()
