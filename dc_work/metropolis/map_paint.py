"""Mangalia on the world map (1 Dec 2026): the island is not in the editor level, so map.py's capture cannot show it.
worldmap.py expand() takes frame() into the map rectangle and calls paint() on the finished canvas, both while
worldmap_extra.json has "mangalia": true -- so every build's map carries it.

Drawn from layout.json in the capture's own look (top-down, grey ground, light roads): land and beach, the park and
its lake, building footprints (22 Dec 2026: from the district level exports, level_footprints), the car parks, the roads at their real widths by class, the Agigea terminal deck.
"""
import json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MARGIN = 150000.0                                    # cm of sea round the island inside the frame

LAND, BEACH, EDGE = (138, 131, 138), (176, 166, 140), (96, 92, 98)
PARK, LAKE, PATH = (96, 118, 74), (40, 82, 120), (170, 160, 135)
S_BUILT = (1, 11, 15)                                              # car parks with a building on them now (the two dealers, the police station): surface.py paves no stalls there; painted by paint_sites
ROAD = {"boulevard": (222, 220, 214), "ring": (222, 220, 214), "arterial": (214, 212, 206), "local": (196, 194, 190),
        "spur": (190, 188, 184), "link": None}
BLD = {"Tomis": (98, 104, 118), "Palazu": (112, 106, 106), "Market": (118, 104, 96), "Ovidiu": (124, 112, 108),
       "Mamaia": (128, 122, 114), "Navodari": (96, 90, 88), "Logistics": (104, 98, 92), "Agigea": (104, 98, 92),
       "Midia": (100, 108, 112)}
YARD, DECK = (110, 110, 114), (122, 122, 126)
FORECOURT, DIRT = (196, 194, 190), (150, 132, 104)
# 29 Dec 2026 (user: the car dealers are "like grass" on the map): places added after the layout. {mesh: (x0, x1, y0, y1) cm, its own frame},
# plan sizes from the generators / cooked bounds; None colour = the district's building colour
SITE = {"SM_POL_Building": (0, 3600, 0, 2400), "SM_DLR_US_Building": (0, 6400, 0, 2800), "SM_DLR_EU_Building": (0, 7300, 0, 2600)}
HIGHLAND = {"SM_HL_Bank_Nickel": ((-2425, 1975, -2575, 2350), DIRT), "SM_HL_Bank_Tin": ((-2250, 2225, -2175, 2200), DIRT),
            "SM_HL_Bank_Copper": ((-2425, 1875, -2275, 2325), DIRT), "SM_24x24_ParcelDirt_01": ((0, 2400, -2400, 0), (172, 154, 124)),
            "SM_Bld_Portable_Office_01": ((-150, 150, -300, 300), BLD["Navodari"]), "SM_Ballmill_01": ((-325, 325, -870, 1040), BLD["Navodari"]),
            "SM_SiloBig_01": ((-325, 325, -325, 325), BLD["Navodari"])}


def _w():
    import sys
    sys.path.insert(0, HERE)
    import design as D
    return D


def _cm(D, u_m, v_m):
    x, y = D.to_world(np.asarray(u_m) / 1000, np.asarray(v_m) / 1000)
    return np.asarray(x) * 100, np.asarray(y) * 100


def frame():
    """[x0, y0, x1, y1] game cm: the island and MARGIN of sea round it"""
    D = _w()
    cu, cv = D.coast()
    cu, cv = cu * 1000, cv * 1000
    ap = _airport()
    if ap:                                                           # 24 Dec 2026: the airport platform off the east tip
        rv = np.array(ap["revetment"])
        cu, cv = np.r_[cu, rv[:, 0]], np.r_[cv, rv[:, 1]]
    x, y = _cm(D, cu, cv)
    return [float(x.min() - MARGIN), float(y.min() - MARGIN), float(x.max() + MARGIN), float(y.max() + MARGIN)]


def _airport():
    p = os.path.join(HERE, "airport", "airport_layout.json")
    return json.load(open(p)) if os.path.isfile(p) and os.environ.get("MTMI_AIRPORT", "1") != "0" else None


AP_COL = {"asph": (214, 212, 206), "patch": (186, 184, 180), "lot": (196, 194, 190), "pave": (170, 166, 160),
          "white": (240, 240, 236), "yellow": (214, 186, 90)}


def paint_airport(dr, P, n):
    from shapely.geometry import Polygon
    """24 Dec 2026: Mangalia Airport (airport/airport_layout.json): rock edge, grass, pavements, markings, buildings"""
    ap = _airport()
    if not ap:
        return n
    dr.polygon([P(u, v) for u, v in ap["revetment"]], fill=EDGE + (255,))
    dr.polygon([P(u, v) for u, v in ap["outline"]], fill=PARK + (255,)); n += 2
    order = ["patch", "lot", "pave", "asph", "yellow", "white"]
    for col, pts in sorted(ap["faces"], key=lambda f: order.index(f[0]) if f[0] in order else -1):
        if col in AP_COL and (col not in ("white", "yellow") or Polygon(pts).area >= 5.0):   # stall lines would fill the lots white
            dr.polygon([P(u, v) for u, v in pts], fill=AP_COL[col] + (255,)); n += 1
    for k, pts in ap["footprints"].items():
        dr.polygon([P(u, v) for u, v in pts], fill=BLD["Navodari"] + (255,)); n += 1
    return n


def _rows(shard, key):
    """level-export rows of one shard whose line names `key`"""
    p = os.path.join(os.path.dirname(os.path.dirname(HERE)), "static_meshes_parts", f"smmang_{shard}_00000.jsonl")
    return [json.loads(l) for l in open(p, encoding="utf-8") if key in l] if os.path.isfile(p) else []


def _place(r, xy):
    """points in an actor's own frame (cm) -> game cm; r: a level-export row"""
    t = math.radians(r["Yaw"]); c, s = math.cos(t), math.sin(t)
    X, Y = r["X"] + float(os.environ.get("MTMI_OFFSET_X", -512003.0)), r["Y"] + float(os.environ.get("MTMI_OFFSET_Y", 123148.0))
    xy = np.asarray(xy, float) * (r.get("ScaleX", 1.0), r.get("ScaleY", 1.0))
    return np.c_[X + c * xy[:, 0] - s * xy[:, 1], Y + s * xy[:, 0] + c * xy[:, 1]]


def _box(b):
    return [(b[0], b[2]), (b[1], b[2]), (b[1], b[3]), (b[0], b[3])]


def paint_sites(dr, to_px, lots, P):
    """29 Dec 2026: the two car dealers and the police station on their old car parks: the lot paved, then the grass, paths and helipad
    as the ground meshes have them (dealership/grounds/grounds.npz), the dealers' forecourt light. Buildings follow with the others."""
    n, DLR = 0, os.path.join(os.path.dirname(HERE), "dealership")
    for poly in lots:
        dr.polygon([P(u, v) for u, v in poly], fill=YARD + (255,)); n += 1
    Z = np.load(os.path.join(DLR, "grounds", "grounds.npz"))
    kinds = [((.24, .40, .16), PARK), ((.075, .075, .08), YARD), ((.50, .49, .46), PATH), ((.42, .41, .39), PATH), ((.85, .85, .82), (240, 240, 236))]
    for site, shard in (("EU", "S_West"), ("US", "N_Mid"), ("Police", "S_Mid")):
        for r in _rows(shard, "SM_GRD_" + site):
            v, t, c = Z["V_" + site], Z["T_" + site], Z["C_" + site]
            up = (v[t][..., 2] > -.05).all(1)                        # tops only, no walls or bottoms
            w = _place(r, v[:, :2] * 100.0)
            for tri, col in zip(t[up], c[up]):
                k = min(kinds, key=lambda q: sum(abs(a - b) for a, b in zip(q[0], col)))[1]
                dr.polygon([to_px(*w[i]) for i in tri], fill=k + (255,)); n += 1
        for r in _rows(shard, f"SM_DLR_{site}_Building"):
            m = json.load(open(os.path.join(DLR, "out", site, "map.json")))   # editor cm; shifted along if the user moves the building
            q = np.array(m["slab"]) - m["building"][0]
            t = math.radians(r["Yaw"]) - math.atan2(m["building"][1][1] - m["building"][0][1], m["building"][1][0] - m["building"][0][0])
            q = q @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
            dr.polygon([to_px(*a) for a in _place({**r, "Yaw": 0.0}, q)], fill=FORECOURT + (255,)); n += 1
    return n


def paint_highland(dr, to_px):
    """the four mine / concentrator pads on Arini: their level is not in the capture (map.py shoots testeziarna only)"""
    rows = [r for r in _rows("Highland", "Highland_") if r["asset_key"] in HIGHLAND]
    order = list(HIGHLAND)
    for r in sorted(rows, key=lambda r: order.index(r["asset_key"])):
        b, col = HIGHLAND[r["asset_key"]]
        dr.polygon([to_px(*a) for a in _place(r, _box(b))], fill=col + (255,))
    return len(rows)


def level_footprints(L, D):
    """22 Dec 2026: every building's ground footprint from the district level exports (smmang_*, editor cm; the levels
    are the truth -- turned to the streets, jittered, cleared for roundabouts, moved by the user), as [(game-cm polygon,
    rgb)]. The outline is the 2D convex hull of city_proxy's shell of that mesh (round towers come out round), x scale,
    turned by the actor's rotation. A tower's base/floors/roof share X/Y: only the lowest is drawn. District colour = the
    nearest layout building's. None when no export exists (then the layout's rectangles are drawn)."""
    import glob
    from scipy.spatial import ConvexHull, cKDTree
    import city_proxy as cp
    root = os.path.dirname(os.path.dirname(HERE))
    files = sorted(glob.glob(os.path.join(root, "static_meshes_parts", "smmang_*_[0-9]*.jsonl")))
    if not files:
        return None
    S = cp.shells()
    ox, oy = float(os.environ.get("MTMI_OFFSET_X", -512003.0)), float(os.environ.get("MTMI_OFFSET_Y", 123148.0))
    ground = {}
    for f in files:
        for l in open(f, encoding="utf-8"):
            r = json.loads(l)
            p = r["asset_path"].split(".")[0]
            if p.rsplit("/", 1)[1] not in SITE and (p not in S or not r.get("actor_label", "").startswith(("Mangalia_B_", "MangaliaShop_"))):
                continue
            k = (round(r["X"] / 200), round(r["Y"] / 200))           # a stack's pieces sit within cm of each other
            if k not in ground or r["Z"] < ground[k]["Z"]:
                ground[k] = r
    hull = {}
    for p in {r["asset_path"].split(".")[0] for r in ground.values()}:
        if p.rsplit("/", 1)[1] in SITE:
            hull[p] = np.c_[_box(SITE[p.rsplit("/", 1)[1]]), np.zeros(4)]
            continue
        v = S[p][1]
        # shortcut: convex hull fills an L-shaped plan's inner corner (1-2 px at map scale); real outline only if it shows
        xy = v[:, :2][ConvexHull(v[:, :2]).vertices]
        hull[p] = np.c_[xy, np.zeros(len(xy))]
    bu, bv = np.array([b["u"] for b in L["buildings"]]), np.array([b["v"] for b in L["buildings"]])
    bx, by = _cm(D, bu, bv)
    tree = cKDTree(np.c_[bx, by])
    out = []
    for r in ground.values():
        p = r["asset_path"].split(".")[0]
        sc = np.array([r.get("ScaleX", 1), r.get("ScaleY", 1), r.get("ScaleZ", 1)])
        w = (hull[p] * sc) @ cp.rot(r.get("Pitch", 0), r.get("Yaw", 0), r.get("Roll", 0))
        X, Y = r["X"] + ox, r["Y"] + oy
        dist = L["buildings"][int(tree.query((X, Y))[1])].get("district")
        out.append(([(X + a, Y + b) for a, b in w[:, :2]], BLD.get(dist, (110, 106, 108))))
    # the three playable restaurants: the plugin puts them there (mt_loader/plugins/rest_places.inc), no level holds them
    inc = os.path.join(root, "mt_loader", "plugins", "rest_places.inc")
    for m in re.findall(r"SM_RS_\w+\.SM_RS_\w+\", (-?[\d.]+), (-?[\d.]+), -?[\d.]+, (-?[\d.]+)\}", open(inc, encoding="utf-8").read()) if os.path.isfile(inc) else []:
        x, y, yaw = map(float, m)
        out.append((_place({"X": x - ox, "Y": y - oy, "Yaw": yaw}, _box((0, 1360, -635, 635))).tolist(), BLD["Tomis"]))
    return out


def paint(canvas, to_px, uu_px):
    """canvas: PIL RGBA; to_px(x_cm, y_cm) -> (px, py); uu_px: cm per pixel. Returns the number of shapes drawn."""
    from PIL import ImageDraw
    D = _w()
    L = json.load(open(os.path.join(HERE, "layout.json")))
    dr = ImageDraw.Draw(canvas)
    m_px = 100.0 / uu_px                              # pixels per metre
    n = 0

    def P(u, v):
        x, y = _cm(D, u, v)
        return to_px(float(x), float(y))

    def poly(pts_uv, fill, outline=None):
        nonlocal n
        dr.polygon([P(u, v) for u, v in pts_uv], fill=fill + (255,), outline=(outline + (255,)) if outline else None)
        n += 1

    def rect(u, v, w, d, yaw, fill):
        t = math.radians(yaw); c, s = math.cos(t), math.sin(t)
        poly([(u + c * a - s * b, v + s * a + c * b) for a, b in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))], fill)

    cu, cv = D.coast()
    coast = list(zip(cu * 1000, cv * 1000))
    poly(coast, BEACH, EDGE)                                         # the beach is the outer ring of the land
    k = 0.985                                                        # ~40 m of sand, scaled toward the centre
    poly([(u * k, v * k) for u, v in coast], LAND)
    ex = os.path.join(HERE, "port_extras.json")                      # 17 Dec 2026: the dock fill behind the Agigea deck
    extra = json.load(open(ex)) if os.path.isfile(ex) else {}
    if extra.get("land_poly"):
        dr.polygon([to_px(x, y) for x, y in extra["land_poly"]], fill=LAND + (255,)); n += 1
    pk = L["park"]
    pc = (pk["plaza"]["u"], pk["plaza"]["v"])
    poly([(pc[0] + 560 * math.cos(t), pc[1] + 380 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 120)], PARK)
    poly([tuple(p) for p in pk["lake"]], LAKE)
    for c in L["civic"]:
        if c.get("yard"):
            poly([tuple(p) for p in c["yard"]], YARD)
    for i, p in enumerate(L["parking"]):
        if i not in S_BUILT:
            poly([tuple(q) for q in p["poly"]], YARD)
    n += paint_sites(dr, to_px, [L["parking"][i]["poly"] for i in S_BUILT], P)
    for path in pk["paths"]:                                         # park paths, 4 m
        dr.line([P(u, v) for u, v in path], fill=PATH + (255,), width=max(1, int(round(4 * m_px))), joint="curve")
    import drape                                                     # 24 Dec 2026 (user): the lake boardwalk, deck span, 3.6 m
    for bw in pk.get("boardwalks", []):                              # (at least 2 px, or the lake swallows it)
        A = drape._bw_axis(bw, *drape.deck_span(bw, drape._zt_shipped()))
        dr.line([P(u, v) for u, v in A], fill=PATH + (255,), width=max(2, int(round(2 * drape.BW_HALF * m_px))), joint="curve")
        n += 1
    for r in sorted(L["roads"], key=lambda r: ("local", "spur", "arterial", "ring", "boulevard").index(r["lanes"]["cls"])
                    if r["lanes"]["cls"] in ("local", "spur", "arterial", "ring", "boulevard") else 0):
        col = ROAD.get(r["lanes"]["cls"])
        if col is None or len(r["pts"]) < 2:
            continue
        w = (r["lanes"]["wr"] + r["lanes"]["wl"]) * m_px
        dr.line([P(p[0], p[1]) for p in r["pts"]], fill=col + (255,), width=max(1, int(round(w))), joint="curve")
        n += 1
    lv = level_footprints(L, D)
    if lv is not None:                                               # 22 Dec 2026: the buildings as the levels hold them
        for b in L["buildings"]:                                     # yard container stacks ship as instances, not
            if "Container_Stack" in b["mesh"]:                       # level actors (city_shard.container_block): plan
                rect(b["u"], b["v"], b["w"], b["d"], b["yaw"], BLD.get(b.get("district"), (110, 106, 108)))
        # drawn SS x larger and scaled down: at ~2.8 m/px a house is 3-4 px, and hard-edged 45 deg polygons that small
        # read as speckle
        from PIL import Image
        SS = 3
        P_ = [[to_px(x, y) for x, y in pts] for pts, _ in lv]
        allp = np.concatenate([np.array(q) for q in P_])
        bx0, by0 = np.floor(allp.min(0)).astype(int) - 2
        bx1, by1 = np.ceil(allp.max(0)).astype(int) + 2
        lay = Image.new("RGBA", ((bx1 - bx0) * SS, (by1 - by0) * SS), (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        for q, (_, col) in zip(P_, lv):
            ld.polygon([((x - bx0) * SS, (y - by0) * SS) for x, y in q], fill=col + (255,)); n += 1
        lay = lay.resize((bx1 - bx0, by1 - by0), Image.BOX)       # BOX on RGBA = premultiplied-correct coverage
        canvas.alpha_composite(lay, dest=(int(bx0), int(by0)))
    else:
        for b in L["buildings"]:
            rect(b["u"], b["v"], b["w"], b["d"], b["yaw"], BLD.get(b.get("district"), (110, 106, 108)))
    n += paint_highland(dr, to_px)
    n = paint_airport(dr, P, n)
    # the Agigea terminal (agigea.py rows, game cm): its deck pontoons, each its own turned 40 x 12 m plate. 17 Dec 2026:
    # they were drawn as 20 m squares square to the map, which left holes between the -45 deg pontoons (the user's
    # "missing spots on the dock"). A little overlap so no seam opens. The level's port is shifted (port_extras.json).
    sx, sy = extra.get("shift_game_cm", (0.0, 0.0))

    def gpoly(pts_cm):
        nonlocal n
        dr.polygon([to_px(x, y) for x, y in pts_cm], fill=DECK + (255,))
        n += 1
    # 17 Dec 2026: the port as the USER placed it in Mangalia_Port (the level export, editor cm + MTMI_OFFSET), not the
    # generator's layout; the generator's rows below are only the fallback when no export exists.
    exp = os.path.join(os.path.dirname(os.path.dirname(HERE)), "static_meshes_parts", "smmang_Port_00000.jsonl")
    if os.path.isfile(exp):
        ox, oy = float(os.environ.get("MTMI_OFFSET_X", -512003.0)), float(os.environ.get("MTMI_OFFSET_Y", 123148.0))
        BOX = {"SM_BT_Pontoon": ((-20.3, 20.3), (-6.3, 6.3), DECK), "SM_MP_FerryRamp": ((-4.7, 4.7), (-41.0, 2.0), DECK),
               "SM_Env_PortEdge_01": ((0, 10), (0, 1.417), EDGE), "SM_Bld_Warehouse_01": ((-7.25, 7.25), (-4, 4), BLD["Agigea"]),
               "SM_MP_Container": ((-1.25, 1.25), (-6, 6), (150, 84, 60)),
               "SM_Veh_ContainerCrane_01_Preset": ((-11.8, 11.8), (-7.45, 7.45), (170, 140, 60)),
               "SM_BT_DiveShop": ((-.15, 8.77), (-4.65, 4.65), BLD["Tomis"]), "SM_BT_FishingShop": ((-.38, 10.33), (-5.47, 5.47), BLD["Tomis"])}
        order = ["SM_BT_Pontoon", "SM_MP_FerryRamp", "SM_Env_PortEdge_01", "SM_Bld_Warehouse_01", "SM_MP_Container",
                 "SM_Veh_ContainerCrane_01_Preset", "SM_BT_DiveShop", "SM_BT_FishingShop"]
        rows = [json.loads(l) for l in open(exp, encoding="utf-8")]
        for r in sorted((r for r in rows if r["asset_key"] in BOX), key=lambda r: order.index(r["asset_key"])):
            (x0, x1), (y0, y1), col = BOX[r["asset_key"]]
            sxs, sys_ = r.get("ScaleX", 1.0) * 100, r.get("ScaleY", 1.0) * 100
            t = math.radians(r["Yaw"]); c, s_ = math.cos(t), math.sin(t)
            X, Y = r["X"] + ox, r["Y"] + oy
            pts = [(X + c * a * sxs - s_ * b * sys_, Y + s_ * a * sxs + c * b * sys_) for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
            dr.polygon([to_px(x, y) for x, y in pts], fill=col + (255,)); n += 1
        return n
    ag = os.path.join(HERE, "agigea_layout.json")
    if os.path.isfile(ag):
        for r in json.load(open(ag))["rows"]:
            if r["kind"] == "deck":
                t = math.radians(r["Yaw"]); c, s = math.cos(t), math.sin(t)
                w, d = 2030.0, 630.0                                  # half size cm, 30 cm over the plate
                gpoly([(r["X"] + sx + c * a - s * b, r["Y"] + sy + s * a + c * b) for a, b in ((-w, -d), (w, -d), (w, d), (-w, d))])
    for p in extra.get("map_polys", []):                              # port_extras.py: ferry causeway, ship pier (level coords)
        gpoly(p)
    return n
