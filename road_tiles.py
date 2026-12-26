"""Placed road tiles -> road centre lines (roads.json format), plus previews.

Every tile's real up-facing triangles are drawn into one top-down mask; the
mask's skeleton is the centre line, so any arc, slope or junction comes out of
the geometry instead of a per-tile assumption (2 Nov 2026).

ue.py writes static_meshes_parts/road_tiles.json; this writes roads_auto.json
beside it, which clone_bp_actors ships like ue.py's hand-drawn roads.json.
roads_on_map.jpg there is the result drawn over the editor map capture.

    python road_tiles.py [road_tiles.json [out_dir]]   |   --self-test
Needs scikit-image (python -m pip install scikit-image).
"""
import json
import sys
from pathlib import Path

from mt_paths import STATIC_MESHES_DIR

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize

RES = 50.0          # cm per cell
CLOSE = 3           # cells: bridges tile-to-tile gaps up to ~1.5 m
SPUR = 1200.0       # cm: skeleton branches shorter than this are ragged-edge noise
MIN_LEN = 200.0     # cm: shorter pieces are pixel bits inside a junction, not roads
SNAP = 600.0        # cm: road ends this close are one junction and get one exact shared point
# EMTRoadFlags Offroad|Dirt: red on the map, "off-road" on the route; bridges stay
# normal roads (user, 2 Nov 2026). GPS needs road_nav.py either way.
ROAD_FLAGS = 3
BRIDGE_FLAGS = 3        # bridges too: every road but the winter ones draws yellow (user, 5 Nov 2026)
# snow roads are heavy off-road: the map draws brown only for the Mud bit (256). Confirmed in
# game 2 Nov 2026 with vanilla's 393 = Mud|NoCompanyAI|NoAI|Offroad; 155 (no Mud) drew cream
SNOW_FLAGS = 393
STEP = 1000.0       # cm between spline points
# Where the island meets the game's roads there is no road, only road_nav's link: NPCs drove into the
# gap and got stuck (user, 5 Nov 2026). A connector road spans it, brown and NoAI (SNOW_FLAGS = Mud |
# NoCompanyAI | NoAI | Offroad), so the map shows an off-road crossing and the AI keeps out.
# WORLD coordinates: (our road end, the vanilla road point it links to; road_nav reported 181 m).
CONNECTORS = [((-392720.0, 123915.0), (-374602.0, 123224.0, -21838.0))]
DIRT, OTHER, SNOW, BRIDGE = 1, 2, 3, 4
# Generated roads not shipped: (editor x, y, radius cm, family or None = any). A road with any point
# inside is dropped; the others keep their Road_Auto_NNN numbers. User review, 22 Nov 2026.
DROP_AREAS = [
    (-574000.0, -143000.0, 10000.0, OTHER),   # yellow grid over the Arini Dorna Market plaza (brown roads stay)
    (-594100.0, -194300.0, 1500.0, OTHER),    # yellow bits inside the brown junction in Dorna town
    (-600042.0, -163408.0, 2000.0, None),     # lone 24 m spline by Arini Dorna Lumber, connected to nothing
]
NAMES = {DIRT: "dirt", SNOW: "snow", OTHER: "other", BRIDGE: "bridge"}


def quat_matrix(x, y, z, w):
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def family(path):
    return (DIRT if "DirtRoad" in path else SNOW if "SnowRoad" in path
            else BRIDGE if "Bridge" in path.rsplit("/", 1)[-1] else OTHER)


def world_tris(doc):
    """Yield (family, Nx3x3 world triangles facing up or down)."""
    for p in doc["places"]:
        if "SM_RoadSlope" in p["mesh"]:   # terrain ramps up to 49 m wide, not a road surface
            continue
        m = doc["meshes"][p["mesh"]]
        v = np.array(m["v"], float) * p["scale"]
        v = v @ quat_matrix(*p["quat"]).T + p["loc"]
        t = v[np.array(m["t"]).reshape(-1, 3)]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ln = np.linalg.norm(n, axis=1) + 1e-9
        yield family(p["mesh"]), t[np.abs(n[:, 2]) / ln > 0.5]


def trace(skel):
    """Skeleton pixels -> list of pixel paths between endpoints/junctions."""
    k = np.ones((3, 3), int)
    deg = ndimage.convolve(skel.astype(int), k, mode="constant") - 1
    deg[~skel] = 0
    node = skel & (deg != 2)
    pts = set(zip(*np.nonzero(skel)))
    nbr = lambda p: [(p[0] + a, p[1] + b) for a in (-1, 0, 1) for b in (-1, 0, 1)
                     if (a or b) and (p[0] + a, p[1] + b) in pts]
    used, paths = set(), []
    for s in zip(*np.nonzero(node)):
        for n in nbr(s):
            if frozenset((s, n)) in used:
                continue
            path, prev, cur = [s], s, n
            used.add(frozenset((s, n)))
            while True:
                path.append(cur)
                if node[cur]:
                    break
                nx = [q for q in nbr(cur) if q != prev and frozenset((cur, q)) not in used]
                if not nx:
                    break
                used.add(frozenset((cur, nx[0])))
                prev, cur = cur, nx[0]
            paths.append(path)
    # loops with no node at all (a closed ring)
    seen = {q for p in paths for q in p}
    for s in pts - seen:
        if s in seen:
            continue
        path, prev, cur = [s], None, s
        seen.add(s)
        while True:
            nx = [q for q in nbr(cur) if q != prev and q not in seen]
            if not nx:
                break
            prev, cur = cur, nx[0]
            seen.add(cur)
            path.append(cur)
        if len(path) > 2:
            paths.append(path)
    return paths, deg


def resample(xy, step):
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(xy, axis=0), axis=1))]
    if d[-1] < 1:
        return xy[[0, -1]]
    n = max(2, int(round(d[-1] / step)) + 1)
    s = np.linspace(0, d[-1], n)
    return np.c_[np.interp(s, d, xy[:, 0]), np.interp(s, d, xy[:, 1])]


def smooth(xy, w=9):
    if len(xy) <= w:
        return xy
    k = np.ones(w) / w
    pad = np.r_[[xy[0]] * (w // 2), xy, [xy[-1]] * (w // 2)]
    out = np.c_[np.convolve(pad[:, 0], k, "valid"), np.convolve(pad[:, 1], k, "valid")]
    out[0], out[-1] = xy[0], xy[-1]   # ends stay put so junctions still meet
    return out


def snap_ends(lines, radius=SNAP):
    """Road ends near each other move onto their common mean, height included, so
    the game sees one junction instead of loose ends a metre apart. A piece whose
    both ends land on the same junction was only junction filler and is dropped."""
    ends = np.array([pts[k] for _, pts in lines for k in (0, -1)])
    pairs = cKDTree(ends[:, :2]).query_pairs(radius)
    parent = list(range(len(ends)))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in pairs:
        parent[root(a)] = root(b)
    groups = {}
    for i in range(len(ends)):
        groups.setdefault(root(i), []).append(i)
    for g in groups.values():
        ends[g] = ends[g].mean(axis=0)
    out = []
    for n, (fam, pts) in enumerate(lines):
        if root(2 * n) == root(2 * n + 1) and len(groups[root(2 * n)]) > 2:
            continue
        pts = pts.copy()
        pts[0], pts[-1] = ends[2 * n], ends[2 * n + 1]
        out.append((fam, pts))
    return out


def main(src, out_dir):
    doc = json.load(open(src))
    groups = list(world_tris(doc))
    allv = np.concatenate([t.reshape(-1, 3) for _, t in groups])
    lo, hi = allv[:, :2].min(0) - 2000, allv[:, :2].max(0) + 2000
    W, H = (np.ceil((hi - lo) / RES)).astype(int)
    print(f"grid {W}x{H} cells at {RES} cm, {sum(len(t) for _, t in groups)} triangles")

    img = Image.new("L", (int(W), int(H)), 0)
    dr = ImageDraw.Draw(img)
    for fam, tris in sorted(groups, key=lambda g: g[0]):   # bridge, then snow, drawn last win overlaps
        px = (tris[:, :, :2] - lo) / RES
        for tri in px:
            dr.polygon([tuple(q) for q in tri], fill=fam)
    lab = np.asarray(img)
    mask = ndimage.binary_closing(lab > 0, iterations=CLOSE)
    skel = skeletonize(mask)

    paths, _ = trace(skel)
    # drop short spurs that dangle off the network (one free end)
    deg_end = {}
    for p in paths:
        for e in (p[0], p[-1]):
            deg_end[e] = deg_end.get(e, 0) + 1
    keep = []
    for p in paths:
        length = len(p) * RES
        dangling = deg_end[p[0]] == 1 or deg_end[p[-1]] == 1
        if (dangling and length < SPUR and len(paths) > 1) or length < MIN_LEN:
            continue
        keep.append(p)
    print(f"{len(paths)} skeleton branches, {len(keep)} kept after spur pruning")

    tree = cKDTree(allv[:, :2])
    labdil = ndimage.grey_dilation(lab, size=5)
    lines = []
    for p in keep:
        rc = np.array(p, float)
        xy = rc[:, ::-1] * RES + lo + RES / 2
        fams = np.bincount(labdil[np.array(p)[:, 0], np.array(p)[:, 1]], minlength=5)
        fam = int(np.argmax(fams[1:]) + 1)
        xy = resample(smooth(xy), STEP)
        z = np.array([allv[tree.query_ball_point(q, 300), 2].max() if tree.query_ball_point(q, 300)
                      else allv[tree.query(q)[1], 2] for q in xy])
        lines.append((fam, np.c_[xy, z]))
    lines = snap_ends(lines)
    print(f"{len(lines)} roads after snapping junction ends together")

    roads = []
    for i, (fam, pts3) in enumerate(lines):
        xy = pts3[:, :2]
        if any((f is None or f == fam) and (np.hypot(*(xy - (x, y)).T) < r).any() for x, y, r, f in DROP_AREAS):
            print(f"Road_Auto_{i:03d} ({NAMES[fam]}) dropped: DROP_AREAS")
            continue
        tan = np.gradient(pts3, axis=0)
        tan *= (STEP / np.maximum(np.linalg.norm(tan, axis=1), 1e-6))[:, None]
        o = pts3[0]
        local = [[round(float(v), 3) for v in (*(q - o), *t, *t)] for q, t in zip(pts3, tan)]
        settings = {"RoadFlags": {BRIDGE: BRIDGE_FLAGS, SNOW: SNOW_FLAGS}.get(fam, ROAD_FLAGS)}
        roads.append({"label": f"Road_Auto_{i:03d}", "X": float(o[0]), "Y": float(o[1]), "Z": float(o[2]),
                      "Pitch": 0.0, "Yaw": 0.0, "Roll": 0.0, "points": local, "settings": settings,
                      "_family": NAMES[fam],
                      "_length_m": round(float(np.linalg.norm(np.diff(xy, axis=0), axis=1).sum()) / 100, 1)})

    from mt_paths import IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z
    off = np.array([IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z])
    for n, (ours, theirs) in enumerate(CONNECTORS):
        want = np.array(ours) - off[:2]
        ends = [(np.array([r["X"], r["Y"], r["Z"]]) + np.array(r["points"][k][:3])) for r in roads for k in (0, -1)]
        a = min(ends, key=lambda e: np.linalg.norm(e[:2] - want))
        if np.linalg.norm(a[:2] - want) > 3000:
            print(f"connector {n}: no road end within 30 m of {ours}, skipped"); continue
        b = np.array(theirs) - off
        k = max(2, int(np.linalg.norm(b - a) // STEP) + 1)
        pts3 = np.array([a + (b - a) * t for t in np.linspace(0, 1, k)])
        tan = np.tile((b - a) / np.linalg.norm(b - a) * STEP, (len(pts3), 1))
        roads.append({"label": f"Road_Connector_{n:02d}", "X": float(a[0]), "Y": float(a[1]), "Z": float(a[2]),
                      "Pitch": 0.0, "Yaw": 0.0, "Roll": 0.0, "settings": {"RoadFlags": SNOW_FLAGS},
                      "points": [[round(float(v), 3) for v in (*(q - a), *t, *t)] for q, t in zip(pts3, tan)],
                      "_family": "snow", "_length_m": round(float(np.linalg.norm(b - a)) / 100, 1)})
        print(f"connector {n}: {roads[-1]['_length_m']} m, brown NoAI")

    out = Path(out_dir)
    json.dump(roads, open(out / "roads_auto.json", "w"), indent=1)

    # preview: tiles grey, centre lines coloured by family, ends/junctions dotted
    scale = max(1, int(max(W, H) / 4000))
    prev = Image.fromarray(np.where(mask, 70, 15).astype(np.uint8)).convert("RGB")
    prev.paste((110, 110, 110), mask=Image.fromarray(((lab > 0) * 255).astype(np.uint8)))
    d = ImageDraw.Draw(prev)
    col = {"dirt": (230, 160, 60), "snow": (90, 200, 255), "other": (240, 80, 200), "bridge": (255, 255, 255)}
    for r in roads:
        o = np.array([r["X"], r["Y"]])
        q = [tuple((np.array(pt[:2]) + o - lo) / RES) for pt in r["points"]]
        d.line(q, fill=col[r["_family"]], width=3 * scale)
        for e in (q[0], q[-1]):
            d.ellipse([e[0] - 4 * scale, e[1] - 4 * scale, e[0] + 4 * scale, e[1] + 4 * scale], fill=(255, 60, 60))
    prev = prev.resize((int(W) // scale, int(H) // scale), Image.LANCZOS)
    prev.save(out / "roads_auto_preview.png")
    overlay(roads, out)
    tot = sum(r["_length_m"] for r in roads)
    print(f"{len(roads)} roads, {tot/1000:.1f} km -> {out/'roads_auto.json'}")


MAP = STATIC_MESHES_DIR


def overlay(roads, out, size=6814):
    """Roads drawn on the editor map capture (map_bounds.json frame), plus a
    transparent version of the same frame to lay over it."""
    b = json.load(open(MAP / "map_bounds.json"))
    upp = b["uu_per_px"]
    clear = Image.new("RGBA", (b["size_px"], b["size_px"]), (0, 0, 0, 0))
    d = ImageDraw.Draw(clear)
    col = {"dirt": (255, 150, 30, 255), "snow": (0, 220, 255, 255), "other": (255, 60, 220, 255),
           "bridge": (255, 255, 255, 255)}
    for r in roads:
        o = np.array([r["X"], r["Y"]])
        q = [((pt[0] + o[0] - b["min_x"]) / upp, (pt[1] + o[1] - b["min_y"]) / upp) for pt in r["points"]]
        d.line(q, fill=col[r["_family"]], width=4)
        for e in (q[0], q[-1]):
            d.ellipse([e[0] - 4, e[1] - 4, e[0] + 4, e[1] + 4], fill=(255, 40, 40, 255))
    clear.save(out / "roads_overlay.png")
    try:                                   # a preview only: a failed map.py capture (0-byte map.png) must not stop the build
        base = Image.open(MAP / b["image"]).convert("RGBA")
    except (OSError, ValueError) as e:
        print(f"WARN roads_on_map.jpg skipped: {MAP / b['image']} unreadable ({e.__class__.__name__})")
        return
    Image.alpha_composite(base, clear).convert("RGB").save(out / "roads_on_map.jpg", quality=90)


def self_test():
    # a quarter ring of radius 1000 must skeletonize to a quarter arc of radius ~1000
    yy, xx = np.mgrid[0:60, 0:60] * RES
    r = np.hypot(xx, yy)
    m = (r > 800) & (r < 1200)
    sk = skeletonize(m)
    rr = r[sk]
    assert abs(np.median(rr) - 1000) < RES * 1.5, np.median(rr)
    assert abs(smooth(np.c_[np.arange(20.), np.zeros(20)])[5][0] - 5) < 1e-9
    # three roads ending ~1 m apart meet at one exact point; a filler piece inside it goes
    a = np.array([[0., 0, 0], [5000, 0, 100]])
    b = np.array([[5100., 50, 120], [9000, 0, 0]])
    c = np.array([[5050., -80, 110], [5050, -4000, 0]])
    f = np.array([[5000., 20, 100], [5090, 40, 110]])
    s = snap_ends([(1, a), (1, b), (1, c), (1, f)])
    assert len(s) == 3 and np.allclose(s[0][1][-1], s[1][1][0]) and np.allclose(s[0][1][-1], s[2][1][0])
    print("self-test ok")


OUTPUTS = ("roads_auto.json", "roads_auto_preview.png", "roads_overlay.png", "roads_on_map.jpg")


def input_key(src):
    """Hash of everything the outputs depend on: the tiles, this script, the offset, the map frame and image."""
    import hashlib
    from mt_paths import IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z
    h = hashlib.sha256(f"{IMPORT_OFFSET_X},{IMPORT_OFFSET_Y},{IMPORT_OFFSET_Z}".encode())
    for f in (Path(src), Path(__file__), MAP / "map_bounds.json"):
        h.update(f.read_bytes() if f.is_file() else b"-")
    try:
        img = MAP / json.load(open(MAP / "map_bounds.json"))["image"]
        h.update(f"{img.stat().st_size},{img.stat().st_mtime_ns}".encode())
    except (OSError, ValueError, KeyError):
        h.update(b"no image")
    return h.hexdigest()


def main_cached(src, out_dir):
    """main(), skipped when the inputs hash to the stamp the last run left (~90 s; the tiles rarely change)."""
    out = Path(out_dir)
    stamp, key = out / "roads_auto.stamp", input_key(src)
    if stamp.is_file() and stamp.read_text() == key and all((out / f).is_file() for f in OUTPUTS):
        print(f"road tiles unchanged since the last run: {out / 'roads_auto.json'} kept")
        return
    stamp.unlink(missing_ok=True)
    main(src, out_dir)
    stamp.write_text(key)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        a = sys.argv[1:]
        main_cached(a[0] if a else STATIC_MESHES_DIR / "road_tiles.json", a[1] if len(a) > 1 else STATIC_MESHES_DIR)
