#!/usr/bin/env python3
"""
road_nav.py -- put our roads into the game's GPS graph.

The minimap draws road actors, but GPS routes on a graph baked into the map:
MotorTownNavigation.GraphData.Nodes (MTRoadGraphNode), one node per spline
point per lane, each with Edges to the next. UAssetAPI keeps that export raw,
so this parses the bytes, appends nodes for roads_auto.json, and writes them
back (MTBPInjector raw-export). Vanilla nodes are kept byte for byte (2 Nov 2026).

    python road_nav.py <map.umap>        patch in place
    python road_nav.py --self-test
"""
from __future__ import annotations

import json, math
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

NODE = ["Road", "Debug_NavPoints", "SplineDistance", "AbsoluteLocation", "Direction", "RightVector",
        "NodeIndex", "LateralDistance", "LateralOffset", "Lane", "SplinePointIndex", "Flags",
        "AutoConnectDistance", "Edges", "SpeedLimit", "IslandId", "CrossroadId",
        "RightSideClearance", "RightSideShoulderDrop"]
EDGE = ["NodeIndex", "Cost", "Distance", "Flags"]
VEC = {"AbsoluteLocation", "Direction", "RightVector"}
FMT = {"Road": "i", "SplineDistance": "f", "NodeIndex": "i", "LateralDistance": "f", "LateralOffset": "f",
       "Lane": "i", "SplinePointIndex": "i", "Flags": "I", "AutoConnectDistance": "f", "SpeedLimit": "f",
       "IslandId": "i", "CrossroadId": "i", "RightSideClearance": "f", "RightSideShoulderDrop": "f",
       "Cost": "f", "Distance": "f"}
LANE = 300.0            # cm either side of the centre line, vanilla's most common
SPEED = 60 / 3.6 * 100  # cm/s, vanilla's 1666.67 = 60 km/h
CLONE = "MotorTownRoad_1120_MOD_"   # clone_bp_actors' name for road n
# node Flags: the road's RoadFlags (low 5 bits) shifted up 7, plus 1 at a lane's first
# node and 2 at its last -- read off vanilla, e.g. RoadFlags 3 -> 384 (2 Nov 2026)
START, END = 1, 2
LINK = 25000.0          # cm: a dead end this close to a vanilla road is joined to it (the bridge lands ~181 m short)


# ---- unversioned (de)serialization ---------------------------------------------------

def read_header(d, o):
    frags = []
    while True:
        v, = struct.unpack_from("<H", d, o)
        o += 2
        frags.append((v & 0x7F, bool(v & 0x80), v >> 9))
        if v & 0x100:
            break
    nz = sum(n for _, z, n in frags if z)
    bits = []
    if nz:
        size = 1 if nz <= 8 else 2 if nz <= 16 else 4 * ((nz + 31) // 32)
        m = int.from_bytes(d[o:o + size], "little")
        o += size
        bits = [(m >> i) & 1 for i in range(nz)]
    idx, cur, zi = [], 0, 0
    for skip, hz, n in frags:
        cur += skip
        for _ in range(n):
            if not hz or not bits[zi]:
                idx.append(cur)
            zi += hz
            cur += 1
    return idx, o


def write_header(idx):
    """Serialized property indices -> fragments, no zero mask (explicit values)."""
    runs, cur = [], 0
    for i in sorted(idx):
        if runs and i == runs[-1][0] + runs[-1][1]:
            runs[-1][1] += 1
        else:
            runs.append([i, 1])
    out = b""
    for k, (start, n) in enumerate(runs):
        skip = start - cur
        assert skip < 128 and n < 128
        out += struct.pack("<H", skip | (0x100 if k == len(runs) - 1 else 0) | (n << 9))
        cur = start + n
    return out


def read_struct(d, o, names):
    idx, o = read_header(d, o)
    out = {}
    for i in idx:
        n = names[i]
        if n in VEC:
            out[n] = struct.unpack_from("<3d", d, o); o += 24
        elif n == "Edges":
            cnt, = struct.unpack_from("<i", d, o); o += 4
            out[n] = []
            for _ in range(cnt):
                e, o = read_struct(d, o, EDGE)
                out[n].append(e)
        elif n == "Debug_NavPoints":
            cnt, = struct.unpack_from("<i", d, o); o += 4 + 24 * cnt
        else:
            out[n], = struct.unpack_from("<" + FMT[n], d, o); o += 4
    return out, o


def write_struct(s, names):
    keys = [n for n in names if n in s]
    b = write_header([names.index(n) for n in keys])
    for n in keys:
        v = s[n]
        if n in VEC:
            b += struct.pack("<3d", *v)
        elif n == "Edges":
            b += struct.pack("<i", len(v)) + b"".join(write_struct(e, EDGE) for e in v)
        else:
            b += struct.pack("<" + FMT[n], v)
    return b


def split(d):
    """Raw export -> (bytes before the node count, nodes, each node's bytes, bounds, tail)."""
    _, o = read_header(d, 0)         # MotorTownNavigation's own header
    _, o = read_header(d, o)         # GraphData: Nodes, Bounds
    cnt, = struct.unpack_from("<i", d, o)
    head, o = d[:o], o + 4
    start = o
    nodes, raw = [], []
    for _ in range(cnt):
        a = o
        n, o = read_struct(d, o, NODE)
        nodes.append(n)
        raw.append(d[a:o])
    bounds = struct.unpack_from("<6dB", d, o)
    return head, nodes, raw, bounds, d[o + 49:]


# ---- our roads -> nodes ----------------------------------------------------------------

def road_points(r, offset):
    o = np.array([r["X"], r["Y"], r["Z"]]) + offset
    return np.array([p[:3] for p in r["points"]], float) + o


LANE_CHANGES = []


def build_nodes(roads, road_exports, first_index, first_island, offset=(0, 0, 0), first_crossroad=None):
    """Two lanes per road; lane chains plus junction edges between road ends that share a point."""
    nodes, lanes = [], []    # lanes: (road n, lane, [node indices]) in travel order
    for n, r in enumerate(roads):
        pts = road_points(r, offset)
        seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        sd = np.r_[0, np.cumsum(seg)]
        fwd = np.gradient(pts, axis=0)
        fwd /= np.maximum(np.linalg.norm(fwd, axis=1), 1e-6)[:, None]
        right = np.c_[-fwd[:, 1], fwd[:, 0], np.zeros(len(pts))]
        right /= np.maximum(np.linalg.norm(right, axis=1), 1e-6)[:, None]
        st = r.get("settings", {})
        rf = (int(st.get("RoadFlags", 0)) & 0x1F) << 7
        # 1 Dec 2026 (Mangalia): a road with LaneWidth gets NumForwardLanes + NumBackwardLanes lanes, each at its own
        # lateral offset (forward on the right), with lane-change edges between neighbours. Without LaneWidth: one lane
        # each way at LANE, exactly as before.
        lw = st.get("LaneWidth")
        nf, nb = (int(st.get("NumForwardLanes", 1)), int(st.get("NumBackwardLanes", 1))) if lw else (1, 1)
        med = float(st.get("MedianWidth", 0.0)) * 100 / 2 if lw else 0.0
        spd = float(st["SpeedLimitKPH"]) / 3.6 * 100 if "SpeedLimitKPH" in st else SPEED
        offs = lambda k: (med + (k - 0.5) * float(lw) * 100) if lw else LANE
        mine = []
        for lane, order in [(k, range(len(pts))) for k in range(1, nf + 1)] + [(-k, range(len(pts) - 1, -1, -1)) for k in range(1, nb + 1)]:
            sgn = 1 if lane > 0 else -1
            ids = []
            for k, i in enumerate(order):
                ids.append(first_index + len(nodes))
                nodes.append({"Road": road_exports[n], "SplineDistance": float(sd[i]),
                              "AbsoluteLocation": tuple(pts[i] + right[i] * offs(abs(lane)) * sgn),
                              "Direction": tuple(fwd[i] * sgn), "RightVector": tuple(right[i] * sgn),
                              "NodeIndex": ids[-1], "LateralDistance": offs(abs(lane)) * sgn, "Lane": lane,
                              "SplinePointIndex": i,
                              "Flags": rf | (START if k == 0 else 0) | (END if k == len(pts) - 1 else 0), "AutoConnectDistance": -1.0, "Edges": [],
                              "SpeedLimit": spd, "IslandId": 0, "CrossroadId": -1,
                              "RightSideClearance": -1.0, "RightSideShoulderDrop": -1.0})
            lanes.append((n, lane, ids))
            mine.append((lane, ids))
        LANE_CHANGES.extend((a_ids, b_ids) for la, a_ids in mine for lb, b_ids in mine if abs(la - lb) == 1 and la * lb > 0)
    node = lambda i: nodes[i - first_index]
    dist = lambda a, b: float(np.linalg.norm(np.subtract(node(a)["AbsoluteLocation"], node(b)["AbsoluteLocation"])))
    for _, _, ids in lanes:
        for a, b in zip(ids, ids[1:]):
            node(a)["Edges"].append({"NodeIndex": b, "Cost": 0.0, "Distance": dist(a, b), "Flags": 0})
    for a_ids, b_ids in LANE_CHANGES:            # change lanes: from a node to the neighbour lane's next node
        for a, b in zip(a_ids, b_ids[1:]):
            node(a)["Edges"].append({"NodeIndex": b, "Cost": 0.0, "Distance": dist(a, b), "Flags": 0})
    LANE_CHANGES.clear()
    # junctions: a lane ends where another starts at the same road end
    key = lambda p: (round(p[0]), round(p[1]))
    starts, ends = {}, {}
    for n, lane, ids in lanes:
        pts = road_points(roads[n], offset)
        a, b = (pts[0], pts[-1]) if lane > 0 else (pts[-1], pts[0])   # 2 Dec 2026: was lane == 1 -- every second forward lane ran into nothing
        starts.setdefault(key(a), []).append((n, ids[0]))
        ends.setdefault(key(b), []).append((n, ids[-1]))
    # 2 Dec 2026: a meeting of 3+ roads is a CROSSROAD for the AI, as vanilla bakes it: the lane ends and starts there share
    # a CrossroadId and node flag 4, and each edge across it carries EF_CrossRoad (1) plus Turn (4) with Left (8) / Right
    # (16), LowPriority (2) when it comes from a road below the junction's best (vanilla's 15/21/23), UTurn (64) alone.
    prio = lambda n: (lambda st: int(st.get("NumForwardLanes", 1)) + int(st.get("NumBackwardLanes", 1)) + float(st.get("SpeedLimitKPH", 50)) / 100)(roads[n].get("settings", {}))
    cid = first_crossroad
    for k, ins in ends.items():
        outs = starts.get(k, [])
        cross = cid is not None and len({n for n, _ in ins} | {n for n, _ in outs}) >= 3
        best = max([prio(n) for n, _ in ins + outs], default=0)
        for n_in, last in ins:
            for n_out, first in outs:
                if n_out == n_in:
                    continue
                fl = 0
                if cross:
                    di, do = np.array(node(last)["Direction"][:2]), np.array(node(first)["Direction"][:2])
                    ang = math.degrees(math.atan2(di[0] * do[1] - di[1] * do[0], float(di @ do)))   # + = right (UE: +Y is right)
                    if abs(ang) > 150:
                        fl = 64
                    else:
                        fl = 1 | (2 if prio(n_in) < best else 0) | (0 if abs(ang) < 30 else (4 | (16 if ang > 0 else 8)))
                node(last)["Edges"].append({"NodeIndex": first, "Cost": 0.0, "Distance": dist(last, first), "Flags": fl})
        if cross:
            for _, i in ins + outs:
                node(i)["CrossroadId"] = cid
                node(i)["Flags"] |= 4
            cid += 1
    # islands: one id per connected set of nodes
    parent = {}

    def root(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for nd in nodes:
        for e in nd["Edges"]:
            parent[root(nd["NodeIndex"])] = root(e["NodeIndex"])
    by_road = {}
    for nd in nodes:   # a road's two lanes are one network even with no U-turn edge
        parent[root(nd["NodeIndex"])] = root(by_road.setdefault(nd["Road"], nd["NodeIndex"]))
    ids = {}
    for nd in nodes:
        nd["IslandId"] = ids.setdefault(root(nd["NodeIndex"]), first_island + len(ids))
    return nodes, len(ids)


def link(vanilla, ours, roads, offset=(0, 0, 0)):
    """Join our dead ends to the nearest vanilla road within LINK: both its lanes, both ways.
    Edits vanilla nodes in place (their new out-edges); returns the vanilla indices touched."""
    first = len(vanilla)
    key = lambda p: (round(p[0]), round(p[1]))
    ends = {}
    for r in roads:
        pts = road_points(r, offset)
        for p in (pts[0], pts[-1]):
            ends.setdefault(key(p), []).append(p)
    dead = [v[0] for v in ends.values() if len(v) == 1]
    vp = np.array([n["AbsoluteLocation"] for n in vanilla])
    main = np.array([n.get("IslandId", 0) == 0 for n in vanilla])
    touched, linked = set(), set()
    for p in dead:
        dd = np.where(main, np.linalg.norm(vp[:, :2] - p[:2], axis=1), np.inf)
        near = int(dd.argmin())
        if dd[near] > LINK:
            continue
        road = vanilla[near].get("Road")
        targets = []
        for lane in {n.get("Lane", 0) for n in vanilla if n.get("Road") == road}:
            idx = [i for i, n in enumerate(vanilla) if n.get("Road") == road and n.get("Lane", 0) == lane]
            targets.append(min(idx, key=lambda i: dd[i]))
        lp = lambda nd: np.array(nd["AbsoluteLocation"])
        ours_here = [nd for nd in ours if np.linalg.norm(lp(nd)[:2] - p[:2]) <= LANE * 1.5]
        outs = [nd for nd in ours_here if not nd["Edges"]]                      # lane ends here
        ins = [nd for nd in ours_here if not any(e["NodeIndex"] == nd["NodeIndex"]
                                                 for o in ours for e in o["Edges"])]  # lane starts here
        for t in targets:
            for nd in outs:
                nd["Edges"].append({"NodeIndex": t, "Cost": 0.0, "Flags": 0,
                                    "Distance": float(np.linalg.norm(lp(nd) - vp[t]))})
            for nd in ins:
                vanilla[t].setdefault("Edges", []).append({"NodeIndex": nd["NodeIndex"], "Cost": 0.0, "Flags": 0,
                                                          "Distance": float(np.linalg.norm(lp(nd) - vp[t]))})
                touched.add(t)
        linked |= {nd["IslandId"] for nd in ours_here}
        print(f"road_nav: dead end at {np.round(p[:2]).tolist()} joined to vanilla road {road}, {dd[near] / 100:.0f} m")
    for nd in ours:                     # a joined network is part of vanilla's main island
        if nd["IslandId"] in linked:
            nd["IslandId"] = 0
    return touched


# ---- patch a map ------------------------------------------------------------------------

def main(umap):
    from mt_paths import STATIC_MESHES_DIR, IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z, MAPPINGS
    roads = []
    for p in ("roads.json", "roads_auto.json", "roads_metropolis.json"):   # clone_bp_actors' order, so MOD_n is roads[n]
        f = STATIC_MESHES_DIR / p
        if f.is_file():
            roads += json.loads(f.read_text(encoding="utf-8"))
    if not roads:
        print("road_nav: no roads")
        return 0
    inj = os.environ.get("MTMI_INJECTOR") or str(Path(__file__).parent / "MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")
    run = lambda *a: subprocess.run([inj, *a, "--cell", str(umap), "--mappings", str(MAPPINGS)],
                                    check=True, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace").stdout
    found = {}
    for line in run("inspect-by-class", "--class", "MotorTownRoad").splitlines():
        num, _, rest = line.strip().partition(": ")
        name = rest.split(" ")[0]
        if name + "_" == CLONE:            # the first clone carries no number
            found[0] = int(num)
        elif name.startswith(CLONE):
            found[int(name[len(CLONE):])] = int(num)
    missing = [n for n in range(len(roads)) if n not in found]
    if missing:
        sys.exit(f"road_nav: road clones missing from the map: {missing[:10]}")
    tmp = Path(tempfile.mkdtemp())
    try:
        run("raw-export", "--name", "MotorTownNavigation_1", "--dump", str(tmp / "nav.bin"))
    except subprocess.CalledProcessError as e:
        # The server map's navigation export parses as properties, not raw bytes,
        # so there is no graph blob to append to. Skip rather than fail the build.
        if "NormalExport" in (e.stdout or "") + (e.stderr or ""):
            print("road_nav: WARNING: MotorTownNavigation_1 is not a raw export in this map "
                  "(server extract) -- island roads NOT added to its GPS graph")
            return 0
        raise
    d = (tmp / "nav.bin").read_bytes()
    head, vanilla, raw, bounds, tail = split(d)
    keep = sum(1 for n in vanilla if n.get("Road") not in found.values())
    if keep < len(vanilla):         # patched before: drop our nodes and the links into them, then redo
        vanilla, raw = vanilla[:keep], raw[:keep]
        for i, n in enumerate(vanilla):
            if any(e.get("NodeIndex", 0) >= keep for e in n.get("Edges", [])):
                n["Edges"] = [e for e in n["Edges"] if e.get("NodeIndex", 0) < keep]
                raw[i] = write_struct(n, NODE)
        print(f"road_nav: replacing the {len(found)} roads already in the graph")
    island = max(n.get("IslandId", 0) for n in vanilla) + 1
    offset = (IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z)
    first_cross = max(n.get("CrossroadId", -1) for n in vanilla) + 1
    ours, islands = build_nodes(roads, [found[n] for n in range(len(roads))], len(vanilla), island, offset, first_cross)
    for t in link(vanilla, ours, roads, offset):
        raw[t] = write_struct(vanilla[t], NODE)
    pos = np.array([n["AbsoluteLocation"] for n in ours])
    lo = np.minimum(bounds[:3], pos.min(0) - 1000)
    hi = np.maximum(bounds[3:6], pos.max(0) + 1000)
    blob = (head + struct.pack("<i", len(vanilla) + len(ours)) + b"".join(raw)
            + b"".join(write_struct(n, NODE) for n in ours)
            + struct.pack("<6dB", *lo, *hi, 1) + tail)
    (tmp / "nav_new.bin").write_bytes(blob)
    out = run("raw-export", "--name", "MotorTownNavigation_1", "--data", str(tmp / "nav_new.bin"),
              "--output", str(umap), "--cbsd-add", ",".join(str(found[n]) for n in range(len(roads))))
    print(f"road_nav: {len(ours)} nodes on {len(roads)} roads, {islands} network(s), "
          f"graph {len(vanilla)} -> {len(vanilla) + len(ours)} nodes. {out.strip()}")
    return 0


def self_test():
    # round trip: what we write, we read back identically
    n = {"Road": 5, "SplineDistance": 1.5, "AbsoluteLocation": (1.0, 2.0, 3.0), "Direction": (1.0, 0.0, 0.0),
         "RightVector": (0.0, 1.0, 0.0), "NodeIndex": 7, "LateralDistance": 300.0, "Lane": 1,
         "SplinePointIndex": 0, "Flags": 0, "AutoConnectDistance": -1.0,
         "Edges": [{"NodeIndex": 8, "Cost": 0.0, "Distance": 10.0, "Flags": 0}], "SpeedLimit": 1666.5,
         "IslandId": 4, "CrossroadId": -1, "RightSideClearance": -1.0, "RightSideShoulderDrop": -1.0}
    back, o = read_struct(write_struct(n, NODE), 0, NODE)
    assert o == len(write_struct(n, NODE))
    assert back == n, (back, n)
    # two roads meeting at a point: lanes chain, and cross at the junction both ways
    a = {"X": 0, "Y": 0, "Z": 0, "points": [[0, 0, 0], [1000, 0, 0]]}
    b = {"X": 1000, "Y": 0, "Z": 0, "points": [[0, 0, 0], [0, 1000, 0]]}
    nodes, isl = build_nodes([a, b], [11, 12], 100, 9)
    assert len(nodes) == 8 and isl == 1 and all(x["IslandId"] == 9 for x in nodes)
    a_fwd_last = nodes[1]
    assert [e["NodeIndex"] for e in a_fwd_last["Edges"]] == [104], a_fwd_last["Edges"]   # into b forward
    b_bwd_last = nodes[7]
    assert [e["NodeIndex"] for e in b_bwd_last["Edges"]] == [102], b_bwd_last["Edges"]   # into a backward
    assert nodes[0]["AbsoluteLocation"][1] == LANE and nodes[2]["AbsoluteLocation"][1] == -LANE
    a["settings"] = {"RoadFlags": 3}
    f = [x["Flags"] for x in build_nodes([a], [11], 0, 0)[0]]
    assert f == [384 | START, 384 | END, 384 | START, 384 | END], f
    # a dead end 100 m from a two-lane vanilla road joins both lanes both ways, and takes island 0
    van = [{"Road": 50, "Lane": 1, "AbsoluteLocation": (20000.0, -300.0, 0.0), "Edges": [{"NodeIndex": 1}]},
           {"Road": 50, "Lane": 1, "AbsoluteLocation": (20000.0, 5000.0, 0.0)},
           {"Road": 50, "Lane": -1, "AbsoluteLocation": (20600.0, 0.0, 0.0)}]
    c = {"X": 0, "Y": 0, "Z": 0, "points": [[-5000, 0, 0], [10000, 0, 0]]}
    ours, _ = build_nodes([c], [13], len(van), 9)
    assert link(van, ours, [c]) == {0, 2}
    fwd_end, bwd_start = ours[1], ours[2]
    assert [e["NodeIndex"] for e in fwd_end["Edges"]] == [0, 2]
    assert van[0]["Edges"][-1]["NodeIndex"] == bwd_start["NodeIndex"] and van[2]["Edges"][0]["NodeIndex"] == 5
    assert all(n["IslandId"] == 0 for n in ours)
    # 1 Dec 2026: a two-plus-two road with a 3 m median: four lanes at 1.5+1.75 and 1.5+5.25 m, lane changes both sides
    d = {"X": 0, "Y": 0, "Z": 0, "points": [[0, 0, 0], [1000, 0, 0], [2000, 0, 0]],
         "settings": {"LaneWidth": 3.5, "NumForwardLanes": 2, "NumBackwardLanes": 2, "MedianWidth": 3.0, "SpeedLimitKPH": 70}}
    dn, _ = build_nodes([d], [14], 0, 0)
    assert len(dn) == 12, len(dn)
    assert sorted({round(x["LateralDistance"]) for x in dn}) == [-675, -325, 325, 675], {x["LateralDistance"] for x in dn}
    assert all(abs(x["SpeedLimit"] - 70 / 3.6 * 100) < 1e-6 for x in dn)
    lane1_first = dn[0]                                   # lane 1, point 0: its own next node and lane 2's next node
    assert sorted(e["NodeIndex"] for e in lane1_first["Edges"]) == [1, 4], lane1_first["Edges"]
    print("self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        raise SystemExit(main(sys.argv[1]))
