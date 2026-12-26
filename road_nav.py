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
# node Flags: 1 at a lane's first node, 2 at its last, 4 on a crossroad, plus bits from the road's RoadFlags.
START, END = 1, 2
# 16 Dec 2026: the game's own graph builder (exe 0x57b634f, 0.7.20) maps RoadFlags bit -> node bit as below; the old
# "(RoadFlags & 0x1F) << 7" matched only for bits 0, 1, 3. It dropped bits 7 / 8 (393 gave 0x480, vanilla bakes 0x1c80)
# and turned bit 4 (16, our roundabouts) into node bit 11, which the A* (exe 0x57b8cdc) costs like NoAI. Vanilla's
# roundabout (road 27417, RoadFlags 16) carries no road bit on its nodes.
ROAD_NODE_BITS = ((0x1, 0x80), (0x6, 0x100), (0x8, 0x400), (0x80, 0x800), (0x100, 0x1000), (0x200, 0x2000))


def road_node_flags(road_flags):
    return sum(nb for rb, nb in ROAD_NODE_BITS if road_flags & rb)
SHOULDER = float(os.environ.get("MTMI_NAV_SHOULDER", "5"))   # cm; -1 = the old value
# 10 Dec 2026 (perf): the game's per-frame cost grows with the graph's node count (strip probe: -1 to -2.4 ms without our
# 52.8k nodes; keeping traffic off them changed nothing). Nodes are kept at road ends, wherever the heading (3D) has turned
# THIN_DEG since the last kept node, and at least every THIN_MAX_CM; every lane of a road keeps the same points.
# MTMI_NAV_THIN=0: a node at every spline point, as before.
THIN = os.environ.get("MTMI_NAV_THIN", "1").strip() != "0"
THIN_DEG = float(os.environ.get("MTMI_NAV_THIN_DEG", "3.0")); THIN_MAX_CM = float(os.environ.get("MTMI_NAV_THIN_MAX_CM", "5000.0"))   # 23 Dec: knobs for the fps A/B


def thin_points(pts):
    """-> indices of pts to keep as nodes (ends always)."""
    if not THIN or len(pts) <= 2:
        return list(range(len(pts)))
    d = np.diff(pts, axis=0)
    seg = np.linalg.norm(d, axis=1)
    u = d / np.maximum(seg, 1e-6)[:, None]
    keep, ref, acc = [0], u[0], 0.0
    for i in range(1, len(pts) - 1):
        acc += seg[i - 1]
        turned = math.degrees(math.acos(float(np.clip(ref @ u[i], -1, 1))))
        if turned > THIN_DEG or acc + seg[i] > THIN_MAX_CM:
            keep.append(i)
            ref, acc = u[i], 0.0
    keep.append(len(pts) - 1)
    return keep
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


# 23 Dec 2026 (traffic): our splines all run to the junction CENTRE, so every lane at a crossroad ended within 1.8 m
# (median) of it and a 90-degree turn edge was 2.5 m long -- a 1.6 m turning radius no car drives; the AI swings wide on
# Mangalia's tight streets. Vanilla's crossroad nodes sit 6.1 m out (median) with 7.9 m turn edges (r ~5 m). At a
# meeting of 3+ roads the lanes now end SETBACK short of the centre: the widest arm's half width + MTMI_NAV_SETBACK_M
# (default 1.0 m: turn radius median 5.6 m, vanilla 5), at most 40% of the road. Only the nodes move; splines, junction keys and flags are unchanged.
# MTMI_NAV_SETBACK_M=0: nodes at the centre, as before.
SETBACK_M = float(os.environ.get("MTMI_NAV_SETBACK_M", "1.0"))
# 24 Dec 2026 (user: before the AI turned too late at the kerb, with the setback too soon): the whole setback is scaled by
# MTMI_NAV_SETBACK_SCALE (default 0.5 = halfway between the old centre nodes and the 23 Dec full setback).
SETBACK_SCALE = float(os.environ.get("MTMI_NAV_SETBACK_SCALE", "0.5"))


def half_width(r):
    st = r.get("settings", {})
    lw = st.get("LaneWidth")
    if not lw:
        return LANE + 150.0
    return (int(st.get("NumForwardLanes", 1)) + int(st.get("NumBackwardLanes", 1))) * float(lw) * 50 + float(st.get("MedianWidth", 0.0)) * 50


def cut(pts, a, b):
    """polyline pts trimmed by a cm at its start and b at its end -> (points, distance along the original, source index)"""
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    sd = np.r_[0, np.cumsum(seg)]
    if not a and not b:
        return pts, sd, np.arange(len(pts))
    lo, hi = a, sd[-1] - b
    at = lambda d: np.array([np.interp(d, sd, pts[:, k]) for k in range(3)])
    inner = [i for i in range(len(pts)) if lo + 200 < sd[i] < hi - 200]   # a point just past a cut folds the outer lane back on a bend
    ds = np.array([lo] + [sd[i] for i in inner] + [hi])
    src = np.array([int(np.argmin(abs(sd - lo)))] + inner + [int(np.argmin(abs(sd - hi)))])
    return np.array([at(d) for d in ds]), ds, src


def setbacks(roads, offset):
    """road n -> (cm cut at its start, cm cut at its end) where it meets 2+ other roads"""
    key = lambda p: (round(p[0]), round(p[1]))
    at = {}
    ends = [(road_points(r, offset)[[0, -1]]) for r in roads]
    for n, (a, b) in enumerate(ends):
        at.setdefault(key(a), set()).add(n); at.setdefault(key(b), set()).add(n)
    sb = {k: SETBACK_SCALE * (max(half_width(roads[m]) for m in ns) + SETBACK_M * 100) for k, ns in at.items() if len(ns) >= 3}
    out = []
    for n, (a, b) in enumerate(ends):
        length = float(np.linalg.norm(np.diff(road_points(roads[n], offset), axis=0), axis=1).sum())
        out.append(tuple(min(sb.get(key(p), 0.0), 0.4 * length) if SETBACK_M > 0 else 0.0 for p in (a, b)))
    return out


def build_nodes(roads, road_exports, first_index, first_island, offset=(0, 0, 0), first_crossroad=None):
    """Two lanes per road; lane chains plus junction edges between road ends that share a point."""
    nodes, lanes = [], []    # lanes: (road n, lane, [node indices]) in travel order
    cuts = setbacks(roads, offset)
    for n, r in enumerate(roads):
        pts, sd, src = cut(road_points(r, offset), *cuts[n])
        fwd = np.gradient(pts, axis=0)
        fwd /= np.maximum(np.linalg.norm(fwd, axis=1), 1e-6)[:, None]
        right = np.c_[-fwd[:, 1], fwd[:, 0], np.zeros(len(pts))]
        right /= np.maximum(np.linalg.norm(right, axis=1), 1e-6)[:, None]
        st = r.get("settings", {})
        rf = road_node_flags(int(st.get("RoadFlags", 0)))
        # 1 Dec 2026 (Mangalia): a road with LaneWidth gets NumForwardLanes + NumBackwardLanes lanes, each at its own
        # lateral offset (forward on the right), with lane-change edges between neighbours. Without LaneWidth: one lane
        # each way at LANE, exactly as before.
        lw = st.get("LaneWidth")
        nf, nb = (int(st.get("NumForwardLanes", 1)), int(st.get("NumBackwardLanes", 1))) if lw else (1, 1)
        med = float(st.get("MedianWidth", 0.0)) * 100 / 2 if lw else 0.0
        spd = float(st["SpeedLimitKPH"]) / 3.6 * 100 if "SpeedLimitKPH" in st else SPEED
        offs = lambda k: (med + (k - 0.5) * float(lw) * 100) if lw else LANE
        if lw and nb == 0:   # 16 Dec 2026: one-way lanes are centred on the spline, as vanilla bakes them (1 lane: 0)
            offs = lambda k: (k - 0.5 - nf / 2) * float(lw) * 100
        mine = []
        kept = thin_points(pts)
        for lane, order in [(k, kept) for k in range(1, nf + 1)] + [(-k, kept[::-1]) for k in range(1, nb + 1)]:
            sgn = 1 if lane > 0 else -1
            ids = []
            for k, i in enumerate(order):
                ids.append(first_index + len(nodes))
                nodes.append({"Road": road_exports[n], "SplineDistance": float(sd[i]),
                              "AbsoluteLocation": tuple(pts[i] + right[i] * offs(abs(lane)) * sgn),
                              "Direction": tuple(fwd[i] * sgn), "RightVector": tuple(right[i] * sgn),
                              "NodeIndex": ids[-1], "LateralDistance": offs(abs(lane)) * sgn, "Lane": lane,
                              "SplinePointIndex": int(src[i]),
                              "Flags": rf | (START if k == 0 else 0) | (END if k == len(order) - 1 else 0), "AutoConnectDistance": -1.0, "Edges": [],
                              "SpeedLimit": spd, "IslandId": 0, "CrossroadId": -1,
                              # 7 Dec 2026: vanilla bakes a drop (cm, median 6.7) on every node outside a crossroad and
                              # -1 only on crossroad nodes; ours were all -1 (traffic test, see AGENTS.md)
                              "RightSideClearance": -1.0, "RightSideShoulderDrop": SHOULDER})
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
    # 7 Dec 2026: a roundabout arc (1 lane, 30 km/h) ranked LOWEST, so the ring yielded to every arm: circulating cars carried
    # LowPriority at each arm and entering cars none. The ring has priority; arms entering it yield.
    _prio = prio
    # 16 Dec 2026: ON by default, as vanilla's roundabout (arm -> ring edges LowPriority, ring -> ring none). It was off
    # after the 7 Dec 17:47 cargo probe went to 0 jobs, which 8 Dec showed is the SAVE's pattern, not the build's.
    if os.environ.get("MTMI_NAV_RING_PRIO", "1").strip() == "1":
        prio = lambda n: 1e9 if "_roundabout_" in roads[n].get("label", "") else _prio(n)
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
                node(i)["RightSideShoulderDrop"] = -1.0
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


JOIN = 6000.0           # cm: our dangling lane ends/starts this close to ANOTHER network are joined to it (7 Dec 2026)


def join_close(vanilla, ours, max_cm=JOIN):
    """7 Dec 2026: Mangalia's network (and the causeway pieces to it) ended 20-50 m from the next piece without sharing
    an end point, so it stayed an unreachable island -- and the game's job generation starved on paths to its 1,250 POIs.
    Each of our lane ends (no out-edge) gets an edge to the nearest node of a different network within max_cm, each lane
    start (no in-edge) one from it. Then every network connected to vanilla's main island takes IslandId 0.
    Edits vanilla nodes in place (new out-edges); returns the vanilla indices touched."""
    from scipy.spatial import cKDTree
    allg = vanilla + ours
    first = len(vanilla)
    isl = np.array([n.get("IslandId", 0) for n in allg])
    usable = np.array([i >= first or isl[i] == 0 for i in range(len(allg))])   # never vanilla's own side islands
    pos = np.array([n["AbsoluteLocation"] for n in allg], dtype=float)
    idx = np.where(usable)[0]
    tree = cKDTree(pos[idx, :2])
    has_in = set(e.get("NodeIndex", -1) for n in allg for e in n.get("Edges", []))
    touched, joins = set(), 0
    for j, nd in enumerate(ours):
        i = first + j
        out_end, in_start = not nd["Edges"], i not in has_in
        if not (out_end or in_start):
            continue
        for d, k in zip(*tree.query(pos[i, :2], k=64, distance_upper_bound=max_cm)):
            if not np.isfinite(d):
                break
            t = int(idx[k])
            if isl[t] == isl[i]:
                continue
            dist = float(np.linalg.norm(pos[i] - pos[t]))
            if out_end:
                nd["Edges"].append({"NodeIndex": t, "Cost": 0.0, "Flags": 0, "Distance": dist})
            if in_start:
                allg[t].setdefault("Edges", []).append({"NodeIndex": i, "Cost": 0.0, "Flags": 0, "Distance": dist})
                if t < first:
                    touched.add(t)
            joins += 1
            break
    # islands again, over our nodes plus vanilla's main island (one union-find, edges both ways count)
    parent = list(range(len(allg)))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i, nd in enumerate(allg):
        if not usable[i]:
            continue
        for e in nd.get("Edges", []):
            t = e.get("NodeIndex", -1)
            if 0 <= t < len(allg) and usable[t]:
                parent[root(i)] = root(t)
    main_roots = {root(i) for i in range(first) if usable[i]}
    before = len({n["IslandId"] for n in ours})
    for j, nd in enumerate(ours):
        if root(first + j) in main_roots:
            nd["IslandId"] = 0
    left = {n["IslandId"] for n in ours if n["IslandId"] != 0}
    print(f"road_nav: joined {joins} dangling lane end(s) within {max_cm / 100:.0f} m; our networks {before} -> "
          f"main island + {len(left)} apart ({sum(1 for n in ours if n['IslandId'] != 0)} nodes)")
    return touched


ISLAND_JOIN_CM = 20000.0  # cm: a piece of ours still off the main island is bridged to it this close
UTURN_CM = 2000.0       # cm: a dead lane end turns into the opposite lane of the same road starting within this (17 Dec 2026)


def uturn_dead_ends(vanilla, ours, max_cm=JOIN):
    """17 Dec 2026: after join_close, 44 of our lane ends still had no out-edge and 44 lane starts no in-edge (cul-de-sacs
    and road ends meeting another road mid-span: join_close only links DIFFERENT networks), so 2,055 of our nodes could
    not reach vanilla's main island or not be reached from it -- 21 Arini delivery points had such a node nearest.
    Vanilla gives a dead end a U-turn edge (Flags 64, 113 of them). Each dead lane end turns into the opposite lane of
    its own road starting within UTURN_CM; what is left is joined to the nearest node of another road within max_cm
    (the out-edge, or the in-edge for a start). Returns the vanilla indices touched."""
    from scipy.spatial import cKDTree
    allg = vanilla + ours
    first = len(vanilla)
    pos = np.array([n["AbsoluteLocation"] for n in allg], dtype=float)
    isl = [n.get("IslandId", 0) for n in allg]
    has_in = set(e.get("NodeIndex", -1) for n in allg for e in n.get("Edges", []))
    ends = [first + j for j, n in enumerate(ours) if not n["Edges"]]
    starts = {first + j for j, n in enumerate(ours) if first + j not in has_in}
    edge = lambda a, b, fl: allg[a].setdefault("Edges", []).append(
        {"NodeIndex": b, "Cost": 0.0, "Flags": fl, "Distance": float(np.linalg.norm(pos[a] - pos[b]))})
    turns = 0
    for a in ends:
        road, lane = allg[a]["Road"], allg[a].get("Lane", 1)
        cand = [b for b in starts if allg[b]["Road"] == road and allg[b].get("Lane", 1) * lane < 0
                and np.linalg.norm(pos[a] - pos[b]) <= UTURN_CM]
        if cand:
            b = min(cand, key=lambda b: np.linalg.norm(pos[a] - pos[b]))
            edge(a, b, 64)
            starts.discard(b)
            turns += 1
    usable = [i for i in range(len(allg)) if i >= first or isl[i] == 0]     # never vanilla's own side islands
    tree = cKDTree(pos[usable, :2])
    touched, joins = set(), 0
    for a in [i for i in ends if not allg[i]["Edges"]] + sorted(starts):
        for d, k in zip(*tree.query(pos[a, :2], k=32, distance_upper_bound=max_cm)):
            if not np.isfinite(d):
                break
            t = usable[k]
            if allg[t]["Road"] == allg[a]["Road"]:
                continue
            if a in starts:
                edge(t, a, 0)
                if t < first:
                    touched.add(t)
            else:
                edge(a, t, 0)
            joins += 1
            break
    # pieces of ours still apart from vanilla's main island (two orphan Arini tile roads, 65 / 90 m off, nearest road to
    # Trap Cave and the Hospital): one edge each way from their closest node to the closest main-island node
    parent = list(range(len(allg)))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i in usable:
        for e in allg[i].get("Edges", []):
            t = e.get("NodeIndex", 0)
            if 0 <= t < len(allg) and (t >= first or isl[t] == 0):
                parent[root(i)] = root(t)
    main = {root(i) for i in range(first) if isl[i] == 0}
    on_main = np.array([root(i) in main for i in usable])
    mtree = cKDTree(pos[np.array(usable)[on_main], :2])
    main_idx = np.array(usable)[on_main]
    groups = {}
    for i in range(first, len(allg)):
        if root(i) not in main:
            groups.setdefault(root(i), []).append(i)
    bridged = 0
    for members in groups.values():
        d, k = mtree.query(pos[members, :2])
        j = int(np.argmin(d))
        if d[j] > ISLAND_JOIN_CM:
            continue
        a, t = members[j], int(main_idx[k[j]])
        edge(a, t, 0)
        edge(t, a, 0)
        if t < first:
            touched.add(t)
        for i in members:
            allg[i]["IslandId"] = 0
        bridged += 1
    left = sum(1 for n in ours if not n["Edges"])
    print(f"road_nav: {turns} U-turn(s) at dead lane ends, {joins} more joined to another road within "
          f"{max_cm / 100:.0f} m, {bridged} of {len(groups)} stray piece(s) bridged to the main island; "
          f"{left} lane end(s) still without an exit")
    return touched


# ---- the spatial grids after GraphData -------------------------------------------------
# 7 Dec 2026: MotorTownNavigation also bakes HeightmapData (10 m cells, uint16, Z = Origin.Z + v * ScaleZ, about 1 m over
# the road at every vanilla node, 0 over the sea) and WaterProximityData (50 m cells, uint8 distance to water ~19 m per
# step, 0 = water; uint16 water surface height). Both stopped at +-20 km and read "open sea" under every road of ours,
# so AI traffic never spawned on Arini or Mangalia. bake_grids grows both grids (square, vanilla cells kept on their own
# indices) and fills them for our roads and land. MTMI_NAV_GRIDS: 1 both (default), h heightmap only, w water only, 0 off.
HM_PROPS, W_PROPS = [1, 2, 3, 4, 5], [1, 2, 3, 5, 6, 7, 8]
W_STEP_M = 50 / 2.64            # metres per distance byte, read off vanilla (byte / EDT-in-cells = 2.64)


def read_grids(tail):
    idx, o = read_header(tail, 0)
    assert idx == HM_PROPS, f"HeightmapData layout changed: {idx}"
    hm = {"hdr": tail[:o]}
    hm["origin"] = struct.unpack_from("<3d", tail, o); o += 24
    hm["nx"], hm["ny"] = struct.unpack_from("<2i", tail, o); o += 8
    hm["scale"], = struct.unpack_from("<d", tail, o); o += 8
    cnt, = struct.unpack_from("<i", tail, o); o += 4
    assert cnt == hm["nx"] * hm["ny"]
    hm["v"] = np.frombuffer(tail, "<u2", cnt, o).reshape(hm["ny"], hm["nx"]).copy(); o += 2 * cnt
    # 0.7.21 inserted TerrainWaterHeightData (own compressed serializer, no property header) between the two grids:
    # kept byte for byte. shortcut: located by the water grid's header bytes + its count check below; parse it if it
    # ever has to change.
    wh = write_header(W_PROPS)
    if tail[o:o + len(wh)] != wh:
        p = tail.find(wh, o)
        assert p > o, "WaterProximityData not found after HeightmapData"
        hm["twh"], o = tail[o:p], p
    a = o
    idx, o = read_header(tail, o)
    assert idx == W_PROPS, f"WaterProximityData layout changed: {idx}"
    w = {"hdr": tail[a:o]}
    w["origin"] = struct.unpack_from("<2d", tail, o); o += 16
    w["nx"], w["ny"] = struct.unpack_from("<2i", tail, o); o += 8
    w["horigin"], w["hscale"] = struct.unpack_from("<2d", tail, o); o += 16
    cnt, = struct.unpack_from("<i", tail, o); o += 4
    w["d"] = np.frombuffer(tail, "u1", cnt, o).reshape(w["ny"], w["nx"]).copy(); o += cnt
    cnt2, = struct.unpack_from("<i", tail, o); o += 4
    assert cnt == cnt2 == w["nx"] * w["ny"]
    w["h"] = np.frombuffer(tail, "<u2", cnt, o).reshape(w["ny"], w["nx"]).copy(); o += 2 * cnt
    return hm, w, tail[o:]


def write_grids(hm, w, rest):
    ny, nx = hm["v"].shape
    b = hm["hdr"] + struct.pack("<3d2idi", *hm["origin"], nx, ny, hm["scale"], nx * ny) + hm["v"].astype("<u2").tobytes()
    b += hm.get("twh", b"")
    ny, nx = w["d"].shape
    b += (w["hdr"] + struct.pack("<2d2i2di", *w["origin"], nx, ny, w["horigin"], w["hscale"], nx * ny)
          + w["d"].astype("u1").tobytes() + struct.pack("<i", nx * ny) + w["h"].astype("<u2").tobytes())
    return b + rest


def grow(a, off_y, off_x, n, fill):
    out = np.full((n, n), fill, a.dtype)
    out[off_y:off_y + a.shape[0], off_x:off_x + a.shape[1]] = a
    return out


def land_masks(x0, y0, cell, n):
    """our land on a grid (metres -> cell centres): Arini/Jeju from the seabed's bathymetry (world-map land), Mangalia
    from its own coast distance. Missing files = no land (roads still count)."""
    root = Path(__file__).parent / "dc_work" / "seabed_v2"
    gx = (x0 + (np.arange(n) + 0.5) * cell) / 100
    gy = (y0 + (np.arange(n) + 0.5) * cell) / 100
    land = np.zeros((n, n), bool)
    for f, key in (("bathy_grid.npz", "dist"), ("mangalia_dist.npz", "d")):
        if not (root / f).is_file():
            print(f"road_nav: WARNING {f} missing -- its land is not in the water grid")
            continue
        G = np.load(root / f)
        A, c, gx0, gy0 = G[key], float(G["cell"]), float(G["x0"]), float(G["y0"])
        j = ((gx - gx0) / c).astype(int); i = ((gy - gy0) / c).astype(int)
        jo, io = (j >= 0) & (j < A.shape[1]), (i >= 0) & (i < A.shape[0])
        sub = np.zeros((n, n), bool)
        sub[np.ix_(io, jo)] = A[np.ix_(i[io], j[jo])] < 0
        land |= sub
    return land


def bake_grids(tail, ours_pos, mode="1"):
    from scipy import ndimage
    hm, w, rest = read_grids(tail)
    HC = 1000.0
    WC = HC * (hm["nx"] // w["nx"])          # 5000: the water cell is a whole number of height cells
    assert hm["nx"] == hm["ny"] and w["nx"] == w["ny"] and abs(WC - 5000) < 1e-6, (hm["nx"], w["nx"])
    # new square extent on the water grid's 50 m lattice, vanilla's origin kept on it
    ox, oy = hm["origin"][0], hm["origin"][1]
    pad = 50000.0
    lo = np.floor((np.minimum([ox, oy], ours_pos[:, :2].min(0) - pad) - [ox, oy]) / WC) * WC + [ox, oy]
    hi = np.maximum([ox + hm["nx"] * HC, oy + hm["ny"] * HC], ours_pos[:, :2].max(0) + pad)
    nw = int(np.ceil(max(hi - lo) / WC))
    nh = nw * int(WC / HC)
    sh = (int(round((oy - lo[1]) / HC)), int(round((ox - lo[0]) / HC)))   # vanilla's offset, (y, x)
    sw = (sh[0] * int(HC) // int(WC), sh[1] * int(HC) // int(WC))
    # heights: decode, grow, add ours (max node Z + 1 m per cell, spread 30 m into empty cells), re-encode
    oz = hm["origin"][2]
    H = np.where(hm["v"] > 0, oz + hm["v"] * hm["scale"], np.nan)
    H = grow(H, *sh, nh, np.nan)
    cx = ((ours_pos[:, 0] - lo[0]) / HC).astype(int); cy = ((ours_pos[:, 1] - lo[1]) / HC).astype(int)
    R = np.full((nh, nh), -np.inf)
    np.maximum.at(R, (cy, cx), ours_pos[:, 2] + 100.0)
    if mode in ("1", "h"):
        spread = ndimage.grey_dilation(R, size=(7, 7))
        H = np.where(np.isfinite(R), np.fmax(H, R), np.where(np.isnan(H) & np.isfinite(spread), spread, H))
    top = np.nanmax(H)
    scale = max(hm["scale"], (top - oz) / 65534.0)    # keep vanilla's scale unless our roads climb higher
    v = np.where(np.isnan(H), 0, np.clip(np.round((np.nan_to_num(H, nan=oz) - oz) / scale), 1, 65535)).astype("<u2")
    filled = int(((v > 0) & ~np.isfinite(grow(np.where(hm["v"] > 0, 1.0, np.nan), *sh, nh, np.nan))).sum())
    hm.update(origin=(lo[0], lo[1], oz), nx=nh, ny=nh, scale=scale, v=v)
    # water: grow (sea, surface 44 = vanilla's ocean code), our land = bathymetry + Mangalia + 100 m round our roads
    D = grow(w["d"], *sw, nw, 0)
    Hs = grow(w["h"], *sw, nw, int(np.bincount(w["h"].ravel()).argmax()))
    if mode in ("1", "w"):
        vanilla_land = ndimage.binary_fill_holes(D > 0)            # vanilla's lakes stay vanilla's
        roads = np.zeros((nw, nw), bool)
        roads[((ours_pos[:, 1] - lo[1]) / WC).astype(int), ((ours_pos[:, 0] - lo[0]) / WC).astype(int)] = True
        land = (D > 0) | (~vanilla_land & (land_masks(lo[0], lo[1], WC, nw) | ndimage.binary_dilation(roads, iterations=2)))
        edt = ndimage.distance_transform_edt(land) * 2.64
        D = np.where(D > 0, D, np.where(land, np.clip(np.round(edt), 1, 255), 0)).astype("u1")
    w.update(origin=(lo[0], lo[1]), nx=nw, ny=nw, d=D, h=Hs)
    print(f"road_nav: nav grids ({mode}) {nh}x{nh} heights from ({lo[0]:.0f}, {lo[1]:.0f}) cm, {filled} cells filled, "
          f"ScaleZ {scale:.4f}; water {nw}x{nw}, {int((D > 0).sum())} land cells")
    return write_grids(hm, w, rest)


# ---- patch a map ------------------------------------------------------------------------

def load_roads():
    """every road clone_bp_actors clones, in its order: roads[n] is the export MotorTownRoad_1120_MOD_<n>"""
    from mt_paths import STATIC_MESHES_DIR
    roads = []
    for p in ("roads.json", "roads_auto.json", "roads_metropolis.json"):   # clone_bp_actors' order, so MOD_n is roads[n]
        if p == "roads_metropolis.json" and os.environ.get("MTMI_METRO_ROADS", "1").strip() == "0":
            continue   # 7 Dec 2026 bisect switch, same as clone_bp_actors
        f = STATIC_MESHES_DIR / p
        if f.is_file():
            roads += json.loads(f.read_text(encoding="utf-8"))
    # 16 Dec 2026: the circuits' access roads (dc_work/racetrack/courses.json "gps_roads"), clone_bp_actors' order
    cj = Path(__file__).resolve().parent / "dc_work" / "racetrack" / "courses.json"
    if cj.is_file() and os.environ.get("MTMI_COURSES", "1") != "0":   # same switch as clone_bp_actors
        for c in json.loads(cj.read_text(encoding="utf-8"))["courses"].values():
            roads += c.get("gps_roads", [])
    return roads


def clone_name(n):
    return CLONE[:-1] if n == 0 else f"{CLONE}{n}"   # the first clone carries no number


def main(umap):
    from mt_paths import IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z, MAPPINGS
    roads = load_roads()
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
    typed = False
    try:
        run("raw-export", "--name", "MotorTownNavigation_1", "--dump", str(tmp / "nav.bin"))
    except subprocess.CalledProcessError as e:
        # The server map's navigation export parses as properties, not raw bytes. 9 Dec 2026: it used to be skipped
        # here, so a dedicated server's graph held none of our roads (no traffic, no routes there); MTBPInjector
        # nav-json now reads and writes it as the same node dicts.
        if "NormalExport" not in (e.stdout or "") + (e.stderr or ""):
            raise
        typed = True
    if typed:
        run("nav-json", "--dump", str(tmp / "nav.json"))
        g = json.loads((tmp / "nav.json").read_text(encoding="utf-8"))
        vanilla, bounds, head, tail = g["nodes"], list(g["bounds"]) + [1], None, None
        raw = [None] * len(vanilla)
    else:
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
    if os.environ.get("MTMI_ROAD_JOIN", "1").strip() != "0":
        for t in join_close(vanilla, ours):
            raw[t] = write_struct(vanilla[t], NODE)
    if os.environ.get("MTMI_NAV_UTURN", "1").strip() != "0":
        for t in uturn_dead_ends(vanilla, ours):
            raw[t] = write_struct(vanilla[t], NODE)
    if os.environ.get("MTMI_NAV_SPREAD", "1").strip() != "0":
        ours, moved = spread_order(vanilla, ours)
        for t in moved:
            raw[t] = write_struct(vanilla[t], NODE)
    pos = np.array([n["AbsoluteLocation"] for n in ours])
    lo = np.minimum(bounds[:3], pos.min(0) - 1000)
    hi = np.maximum(bounds[3:6], pos.max(0) + 1000)
    if typed:   # the grids are left vanilla on a versioned map (HeightmapData is a custom-serialized struct there)
        (tmp / "nav_new.json").write_text(json.dumps({"nodes": vanilla + ours, "bounds": [*map(float, lo), *map(float, hi)]},
                                                     default=float), encoding="utf-8")
        out = run("nav-json", "--load", str(tmp / "nav_new.json"), "--output", str(umap),
                  "--cbsd-add", ",".join(str(found[n]) for n in range(len(roads))))
        print(f"road_nav: {len(ours)} nodes on {len(roads)} roads, {islands} network(s), "
              f"graph {len(vanilla)} -> {len(vanilla) + len(ours)} nodes (versioned map). {out.strip()}")
        return 0
    grids = os.environ.get("MTMI_NAV_GRIDS", "1").strip()
    if grids != "0":
        tail = bake_grids(tail, pos, grids)
    blob = (head + struct.pack("<i", len(vanilla) + len(ours)) + b"".join(raw)
            + b"".join(write_struct(n, NODE) for n in ours)
            + struct.pack("<6dB", *lo, *hi, 1) + tail)
    (tmp / "nav_new.bin").write_bytes(blob)
    out = run("raw-export", "--name", "MotorTownNavigation_1", "--data", str(tmp / "nav_new.bin"),
              "--output", str(umap), "--cbsd-add", ",".join(str(found[n]) for n in range(len(roads))))
    print(f"road_nav: {len(ours)} nodes on {len(roads)} roads, {islands} network(s), "
          f"graph {len(vanilla)} -> {len(vanilla) + len(ours)} nodes. {out.strip()}")
    return 0


# 7 Dec 2026: traffic agents (AMTAIVehicleSpawnSystem, 0.7.20) start on, and retarget to, the node at rand() % N --
# the CRT's rand(), 0..32767 -- or the first eligible one after it. Only the first 32768 nodes of the graph ever
# receive traffic; Mangalia's nodes all sat past it (0 AI there, 57 at a vanilla spot). So our nodes go in a spread
# order: an even sample of the traffic-eligible ones first (into the window left after vanilla), then the rest.
RAND_WINDOW = 32768
NO_TRAFFIC = 0x64 | (1 << 7) | (8 << 7)    # node flags the picker skips (crossroad, 0x20, 0x40) + Offroad / NoAI roads


def spread_order(vanilla, ours):
    """-> (ours renumbered, vanilla nodes whose edges changed)."""
    first = len(vanilla)
    room = RAND_WINDOW - first
    elig = [k for k, n in enumerate(ours) if not n["Flags"] & NO_TRAFFIC]
    if room <= 0 or not elig:
        return ours, []
    step = max(1, -(-len(elig) // room))
    pick = elig[::step][:room]
    chosen = set(pick)
    order = pick + [k for k in elig if k not in chosen] + [k for k, n in enumerate(ours) if n["Flags"] & NO_TRAFFIC]
    new = {first + k: first + i for i, k in enumerate(order)}
    for n in ours:
        n["NodeIndex"] = new[n["NodeIndex"]]
        for e in n["Edges"]:
            e["NodeIndex"] = new.get(e["NodeIndex"], e["NodeIndex"])
    moved = []
    for t, n in enumerate(vanilla):
        es = [e for e in n.get("Edges", []) if e.get("NodeIndex", 0) >= first]
        for e in es:
            e["NodeIndex"] = new[e["NodeIndex"]]
        if es:
            moved.append(t)
    ours = sorted(ours, key=lambda n: n["NodeIndex"])
    assert [n["NodeIndex"] for n in ours] == list(range(first, first + len(ours)))
    print(f"road_nav: traffic window {room} of {len(elig)} eligible nodes (every {step}th first)")
    return ours, moved


def self_test():
    global THIN
    # crossroad setback: a 100 m straight cut 10 m at its start and 5 m at its end keeps its middle points, in order
    q, ds, src = cut(np.array([[0, 0, 0], [1000, 0, 0], [5000, 0, 0], [9800, 0, 0], [10000, 0, 0]], float), 1000, 500)
    assert ds[0] == 1000 and ds[-1] == 9500 and list(src) == [1, 2, 3] and q[0][0] == 1000 and q[-1][0] == 9500, (ds, src)
    keep_thin, THIN = THIN, True
    # thinning: a straight keeps its ends (+ a node every THIN_MAX_CM); a bend keeps the points where it turns
    st = np.array([[x, 0, 0] for x in range(0, 12001, 1000)], float)
    assert thin_points(st) == [0, 5, 10, 12], thin_points(st)
    bend = np.array([[0, 0, 0], [1000, 0, 0], [2000, 0, 0], [3000, 1000, 0], [3000, 2000, 0]], float)
    assert thin_points(bend) == [0, 2, 3, 4], thin_points(bend)
    THIN = False   # the lane tests below expect a node at every point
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
    assert road_node_flags(393) == 57 << 7 and road_node_flags(16) == 0 and road_node_flags(4) == 0x100   # vanilla's bakes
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
    # 17 Dec 2026: a cul-de-sac turns round (U-turn 64 into its own opposite lane), a stray piece is bridged both ways
    v2 = [{"Road": 50, "Lane": 1, "AbsoluteLocation": (0.0, 0.0, 0.0), "IslandId": 0, "Edges": [{"NodeIndex": 0}]}]
    d1 = {"X": 0, "Y": 0, "Z": 0, "points": [[0, 0, 0], [5000, 0, 0]]}
    d2 = {"X": 0, "Y": 0, "Z": 0, "points": [[0, 9000, 0], [3000, 9000, 0]]}
    o2, _ = build_nodes([d1, d2], [14, 15], 1, 9)
    v2[0]["Edges"] += [{"NodeIndex": 1}]; o2[3]["Edges"].append({"NodeIndex": 0})   # d1 starts/ends at the vanilla node
    uturn_dead_ends(v2, o2)
    assert {"NodeIndex": 3, "Cost": 0.0, "Flags": 64, "Distance": 600.0} in o2[1]["Edges"], o2[1]["Edges"]
    assert all(n["Edges"] for n in o2) and all(n["IslandId"] == 0 for n in o2[4:])
    # 1 Dec 2026: a two-plus-two road with a 3 m median: four lanes at 1.5+1.75 and 1.5+5.25 m, lane changes both sides
    d = {"X": 0, "Y": 0, "Z": 0, "points": [[0, 0, 0], [1000, 0, 0], [2000, 0, 0]],
         "settings": {"LaneWidth": 3.5, "NumForwardLanes": 2, "NumBackwardLanes": 2, "MedianWidth": 3.0, "SpeedLimitKPH": 70}}
    dn, _ = build_nodes([d], [14], 0, 0)
    assert len(dn) == 12, len(dn)
    assert sorted({round(x["LateralDistance"]) for x in dn}) == [-675, -325, 325, 675], {x["LateralDistance"] for x in dn}
    assert all(abs(x["SpeedLimit"] - 70 / 3.6 * 100) < 1e-6 for x in dn)
    lane1_first = dn[0]                                   # lane 1, point 0: its own next node and lane 2's next node
    assert sorted(e["NodeIndex"] for e in lane1_first["Edges"]) == [1, 4], lane1_first["Edges"]
    # spread_order: 2 vanilla nodes, window 6 -> 4 slots; the 12 nodes keep their links under the new numbers
    global RAND_WINDOW
    keep_w, RAND_WINDOW = RAND_WINDOW, 6
    van2 = [{"NodeIndex": 0, "Edges": [{"NodeIndex": 2}]}, {"NodeIndex": 1, "Edges": []}]
    sn, _ = build_nodes([d], [14], 2, 0)
    sn[3]["Flags"] |= 4                                   # a crossroad node: never in the window
    pts = {n["NodeIndex"]: n["AbsoluteLocation"] for n in sn}
    links = {(tuple(pts[n["NodeIndex"]]), tuple(pts[e["NodeIndex"]])) for n in sn for e in n["Edges"]}
    loc3 = sn[3]["AbsoluteLocation"]
    sn, moved = spread_order(van2, sn)
    RAND_WINDOW = keep_w
    THIN = keep_thin
    pts = {n["NodeIndex"]: n["AbsoluteLocation"] for n in sn}
    assert links == {(tuple(pts[n["NodeIndex"]]), tuple(pts[e["NodeIndex"]])) for n in sn for e in n["Edges"]}
    assert all(not n["Flags"] & NO_TRAFFIC for n in sn[:4]) and sn[-1]["AbsoluteLocation"] == loc3 and moved == [0]
    print("self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        raise SystemExit(main(sys.argv[1]))
