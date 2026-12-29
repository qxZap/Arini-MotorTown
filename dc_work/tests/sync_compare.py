"""Lay the SyncTest logs of several players side by side (written by mt_plugin_SyncTest.dll, mt_loader/plugins/sync_test.cpp).
    python dc_work/tests/sync_compare.py log1 log2 [log3 ...]    every pair of players; prints the worst per test, writes sync_report.html beside log1
    python dc_work/tests/sync_compare.py --selftest              two made-up logs with known faults
What counts as a difference, for things both players had within range at the same server time:
  place    more than 1 m + the way it moves in LAG s apart (a moving thing is always seen a little late), for longer than 1 s
  floats   a boat's height over the sea differs by more than 60 cm, for longer than 1 s
  turned   more than 10 degrees apart (20 while it moves), for longer than 1 s
  state    a door / light / gear / crane / seat value differs for longer than 1 s: "never" if it was not equal again, else how many seconds late
  missing  one player has it, the other was well within range (SURE m) for over 3 s and never had it
Things that are only decoration on each player's own PC (LOCAL) are left out."""
import bisect, base64, html, math, os, re, sys
from collections import defaultdict
LAG, NEAR, TURN, LONG, SURE = 0.35, 100, 10, 1.0, 13000
LOCAL = re.compile(r"^Actor:SM_DC_|wildlife|sealife|fish(school|_)|shoal|bird|gull|crowd|_SW_|SM_SL_|splash|foam|bubble|ripple", re.I)
SKIP = re.compile(r"bIsLocal|\.Net_LightColor\.[RGB]$|^Net_LocalRep|^me\.")          # values that each machine works out for itself
TOGETHER = dict(restaurant=1500, explore=10000)      # cm: these plugins tell a player only while he is there, so compared only while both players are this close
KIND = dict(V="vehicle", P="player", C="cargo", N="object", T="our object")

class Thing:
    def __init__(s, i, t, kind, ident, cls): s.id, s.t0, s.t1, s.kind, s.ident, s.cls, s.pos, s.st = i, t, None, kind, ident, cls, [], defaultdict(list)
    def alive(s, t): return s.t0 <= t <= (1e18 if s.t1 is None else s.t1)
    def at(s, t):
        """x y z pitch yaw roll speed at t; between two samples more than 0.8 s apart it stood still until the later one"""
        i = bisect.bisect_right(s.times, t) - 1
        if i < 0: return None
        a = s.pos[i]
        if i + 1 == len(s.pos): return a[1:8]
        b = s.pos[i + 1]; d = b[0] - a[0]
        if d <= 0 or d > 0.8: return a[1:7] + (0.0,)
        f = (t - a[0]) / d; return tuple(p + (q - p) * f for p, q in zip(a[1:4], b[1:4])) + tuple(p + math.remainder(q - p, 360) * f for p, q in zip(a[4:7], b[4:7])) + (max(a[7], b[7]),)

class Log:
    def __init__(s, path):
        s.path, s.name, s.things, s.tests, s.wrong, s.pics, s.me, s.end, s.head, s.lines, s.link = path, "?", {}, [], [], {}, [], 0.0, {}, [], []
        s.things[0] = Thing(0, -1e18, "N", "global", "what the plugins and the weather said")
        for n, line in enumerate(open(path, encoding="utf-8", errors="replace")):
            f = line.rstrip("\n").split("\t")
            try:
                k = f[0]
                if k == "H": s.head[f[1]] = f[2]; s.name = f[2] if f[1] == "me" else s.name; continue
                t = float(f[1])
                if k == "T": s.tests.append((t, int(f[2])))
                elif k == "W": s.wrong.append((t, int(f[2])))
                elif k == "L": s.lines.append((t, f[2], f[3]))
                elif k == "X": s.link.append((t, f[2], f[3], int(f[4]), int(f[5]), float(f[6])))
                elif k == "I": s.pics[t] = f[3]
                elif k == "M": s.me.append((t,) + tuple(map(float, f[2:5])))
                elif k == "N": s.things[int(f[2])] = Thing(int(f[2]), t, f[3], f[4], f[5])
                elif k == "G" and int(f[2]) in s.things: s.things[int(f[2])].t1 = t
                elif k == "S" and f[3:6] == ["0", "0", "0"]: continue      # just streamed in, not placed yet
                elif k == "S": s.things[int(f[2])].pos.append((t,) + tuple(map(float, f[3:10])) + ((float(f[10]),) if len(f) > 10 else ()))
                elif k == "E": s.things[int(f[2])].st[f[3]].append((t, f[4] if len(f) > 4 else ""))
                s.end = max(s.end, t)
            except (ValueError, IndexError, KeyError): continue      # a line cut off when the game closed
        for x in s.things.values(): x.pos.sort(key=lambda p: p[0]); x.times = [p[0] for p in x.pos]
        s.start = float(s.head.get("start", s.me[0][0] if s.me else 0)); s.mt = [m[0] for m in s.me]
    def where(s, t): i = bisect.bisect_right(s.mt, t) - 1; return s.me[i][1:] if i >= 0 else None
    def test(s, t): i = bisect.bisect_right([x[0] for x in s.tests], t) - 1; return s.tests[i][1] if i >= 0 else 0

def gap(a, b): return math.dist(a[:3], b[:3])
def same(k, a, b):
    if a == b or {a, b} == {"gone", "down"}: return True
    try: x, y = [float(v) for v in a.split(",")], [float(v) for v in b.split(",")]
    except ValueError: return False
    if len(x) != len(y): return False
    if k.startswith("storm"): return math.dist(x[:2], y[:2]) < 30000
    if k.endswith("place"): return all(abs(p - q) <= 12 for p, q in zip(x[:3], y[:3])) and all(abs(math.remainder(p - q, 360)) <= 12 for p, q in zip(x[3:], y[3:]))
    if len(x) == 1 and "." not in a + b and abs(x[0]) < 1000 and abs(y[0]) < 1000: return x == y          # a switch or a counter
    return all(abs(p - q) <= max(0.08, 0.1 * max(abs(p), abs(q))) for p, q in zip(x, y))

def pairs(A, B):
    """the same thing in both logs: by its identity, else the nearest of the same class at the first moment both had it"""
    out, left = [], []; ident = defaultdict(list)
    for b in B.things.values():
        if b.ident != "-": ident[b.kind, b.ident].append(b)
    used = set()
    for a in A.things.values():
        if a.ident != "-" and (a.kind, a.ident) in ident:
            for b in ident[a.kind, a.ident]:
                if a.ident[0] == "a" and a.cls != b.cls: continue      # a boat's attachments share one identity (vehicle + slot component)
                if a.ident[:2] == "s:" and a.pos and b.pos and max(gap(a.pos[k][1:], b.pos[k][1:]) for k in (0, -1)) > 100: continue      # copies placed by the map build share one name
                used.add(b.id); out.append((a, b))
        else: left.append(a)
    free = defaultdict(list); cand = []
    for b in B.things.values():
        if b.id not in used: free[b.kind, b.cls].append(b)
    for a in left:
        for b in free[a.kind, a.cls]:
            if a.ident != "-" and b.ident != "-": continue
            t = max(a.t0, b.t0) + 1.2; p, q = a.at(t), b.at(t)
            if p and q and a.alive(t) and b.alive(t) and gap(p, q) < 3000: cand.append((gap(p, q), a, b))
    done = defaultdict(list); free_ = lambda k, x: all(not (x.alive(o.t0) or o.alive(x.t0)) for o in done[k])      # one that left and came back is a new entry: one may match several, one after the other
    for d, a, b in sorted(cand, key=lambda c: c[0]):
        if not free_(("a", a.id), b) or not free_(("b", b.id), a): continue
        done["a", a.id].append(b); done["b", b.id].append(a); used.add(b.id); out.append((a, b))
    pa = {a.id for a, _ in out}; return out, [a for a in A.things.values() if a.id not in pa], [b for b in B.things.values() if b.id not in used]

def spells(ts, bad):
    """[(t, how bad)] -> [(from, to, worst)] of bad stretches longer than LONG"""
    run, out = [], []
    for t in ts + [None]:
        v = bad(t) if t is not None else 0
        if v: run.append((t, v))
        elif run:
            if run[-1][0] - run[0][0] > LONG: out.append((run[0][0], run[-1][0], max(run, key=lambda r: r[1])))
            run = []
    return out

def name(a): return f"{KIND.get(a.kind, a.kind)} {a.cls}" + (f" ({a.ident})" if a.ident not in ("-", "global") else "")
def compare(A, B):
    lo, hi = max(A.start, B.start) + 3, min(A.end, B.end); F = []      # score, test, time, seconds, what, where
    def add(score, t, dur, what, p): F.append(dict(score=score, test=max(A.test(t), B.test(t)), t=t, dur=dur, what=what, pos=p, who=f"{A.name} / {B.name}"))
    pr, oa, ob = pairs(A, B)
    for a, b in pr:
        if LOCAL.search(a.cls): continue
        t0, t1 = max(lo, a.t0 + 1, b.t0 + 1), min(hi, *(x.t1 - 0.5 for x in (a, b) if x.t1 is not None), hi)
        if t1 <= t0: continue
        if a.pos and b.pos and max(len(a.pos), len(b.pos)) > 1 or a.id:
            ts = [t0 + 0.25 * i for i in range(int((t1 - t0) * 4) + 1)]
            def far(t):
                p, q = a.at(t), b.at(t)
                if not p or not q: return 0
                d = gap(p, q) - NEAR - max(p[6], q[6]) * LAG; return d + NEAR if d > 0 else 0
            def turned(t):
                p, q = a.at(t), b.at(t)
                if not p or not q or max(p[6], q[6]) > 1500 or far(t): return 0
                g = math.radians; f = lambda r: (math.cos(g(r[3])) * math.cos(g(r[4])), math.cos(g(r[3])) * math.sin(g(r[4])), math.sin(g(r[3])))
                d = max(math.degrees(math.acos(max(-1, min(1, sum(x * y for x, y in zip(f(p), f(q))))))), abs(math.remainder(p[5] - q[5], 360))); return d if d > TURN + (10 if max(p[6], q[6]) > 100 else 0) else 0
            def deep(t):
                p, q = (x.pos[max(0, bisect.bisect_right(x.times, t) - 1)] for x in (a, b)); return abs(p[8] - q[8]) if len(p) > 8 and len(q) > 8 and abs(p[8] - q[8]) > 60 else 0
            for s, e, (tw, w) in spells(ts, deep): add(w / 50 * (e - s) ** 0.5, s, e - s, f"{name(a)} floats {w / 100:.1f} m higher or lower over the sea", a.at(tw))
            for s, e, (tw, w) in spells(ts, far): add(w / 100 * (e - s) ** 0.5 * (4 if a.kind in "VP" else 1), s, e - s, f"{name(a)} stands up to {gap(a.at(tw), b.at(tw)) / 100:.1f} m apart", a.at(tw))
            for s, e, (tw, w) in spells(ts, turned): add(w / 10 * (e - s) ** 0.5, s, e - s, f"{name(a)} is turned {w:.0f} degrees apart", a.at(tw))
        for k in sorted(set(a.st) | set(b.st)):
            if k.startswith("me.electric.paid") and k in a.st and k in b.st:      # each has his own share, the whole job's pay is one number
                x, y = (re.search(r"amount (\S+)", v[k][-1][1]) for v in (a.st, b.st))
                if x and y and x[1] != y[1]: add(20, a.st[k][-1][0], 0, f"{k[3:]}: the whole job paid {x[1]} at {A.name}, {y[1]} at {B.name}", None)
            if SKIP.search(k): continue
            va, vb = a.st.get(k), b.st.get(k)
            near = TOGETHER.get(re.match(r"[a-z]*", k)[0]) if a.id == 0 else None
            if near:
                cur = lambda v, t: next((x for u, x in reversed(v or []) if u <= t), "gone"); val = lambda t: (cur(va, t), cur(vb, t))
                def apart(t):
                    p, q = A.where(t), B.where(t); return 1 if p and q and math.dist(p, q) < near and not same(k, *val(t)) else 0
                for s, e, (tw, _) in spells([lo + 0.5 * i for i in range(int(max(0, hi - lo) * 2))], apart):
                    if e - s > 3: add(5 * min(e - s, 30) ** 0.5, s, e - s, f"{k} is {val(tw)[0]} at {A.name}, {val(tw)[1]} at {B.name}", A.where(tw))
                continue
            if not va or not vb:
                if a.id == 0 and (va or vb)[-1][0] > lo: add(3, max(lo, (va or vb)[0][0]), hi - lo, f"{k} = {(va or vb)[-1][1]} only at {(A if va else B).name}", None)
                continue
            cur = lambda v, t: v[max(0, bisect.bisect_right(v, (t, "\U0010ffff")) - 1)][1]
            ev = sorted({t0, t1, *(t for t, _ in va + vb if t0 < t < t1)}); start = None; last = None
            for t in ev:
                x, y = cur(va, t), cur(vb, t); ok = same(k, x, y)
                if not ok and start is None: start = t
                if not ok: last = (x, y)
                if start is not None and (ok or t == t1):
                    d = t - start
                    if d > LONG:
                        if k == "montage" and d < 3: pass          # the end of a short animation
                        else: add((2 if ok else 5) * min(d, 30) ** 0.5 * (0.4 if a.kind == "N" else 1), start, d, f"{name(a)}: {k} is {last[0]} at {A.name}, {last[1]} at {B.name}" + (f", equal {d:.1f} s later" if ok else ", never equal again"), a.at(start) if a.pos else None)
                    start = None
    for L, O, xs in ((A, B, oa), (B, A, ob)):
        for a in xs:
            if a.id == 0 or LOCAL.search(a.cls): continue
            ts = [t for t in (max(lo, a.t0 + 1) + 0.5 * i for i in range(int(max(0, min(hi, (a.t1 or hi)) - max(lo, a.t0 + 1)) * 2)))]
            def alone(t):
                p, w = a.at(t), O.where(t); return 1 if p and w and gap(p, w) < SURE and not any(b.kind == a.kind and b.cls == a.cls and b.alive(t) and (q := b.at(t)) and gap(p, q) < 300 for b in O.things.values()) else 0
            for s, e, _ in spells(ts, alone):
                if e - s > 3: add((8 if a.kind in "VP" else 4 if a.kind in "CT" else 1.5) * min(e - s, 60) ** 0.5 / 2, s, e - s, f"{name(a)} is only at {L.name}, not at {O.name}", a.at(s))
    return F

def link(logs):
    """the connection test on F4: [(way, from, to, text)]"""
    out = []
    for A in logs:
        for B in logs:
            if A is B: continue
            runs = [x[0] for x in A.link if x[1] == "start"]
            for n, t0 in enumerate(runs):
                t1 = runs[n + 1] - 1 if n + 1 < len(runs) else 1e18; cut = lambda L, what, way: [x for x in L.link if x[1] == what and x[2] == way and t0 - 2 < x[0] < min(t1, t0 + 25)]
                for way in ("reliable up", "reliable down", "unreliable up", "unreliable down", "field down"):
                    sent = [x for x in cut(A, "sent", way) if way != "field down" or x[3] < 50]      # the receiver of e56f8673 does not count 50 and up
                    if not sent:
                        if way == "unreliable down" and cut(A, "sent", "reliable down"): out.append((n + 1, way, A.name, B.name, "not sent: no vehicle within 150 m of the host, not a loss"))
                        continue
                    got = cut(B, "got", way); have = {x[3] for x in got}; at = {x[3]: x[0] for x in sent}; ms = sorted((x[0] - at[x[3]]) * 1000 for x in got if x[3] in at); order = [x[3] for x in got]
                    txt = f"{len(have & set(at))} of {len(at)} arrived"
                    if ms: txt += f", {ms[len(ms) // 2]:.0f} ms by the shared clock (longest {ms[-1]:.0f})"
                    if order != sorted(order): txt += ", NOT in order"
                    if len(order) != len(have): txt += f", {len(order) - len(have)} twice"
                    big = [x[3] for x in sent if x[4] > 1000]
                    if big: txt += f", long ones {len(have & set(big))} of {len(big)}"
                    e = sorted(x[5] for x in cut(A, "echo", way))
                    if e: txt += f", there and back {e[len(e) // 2]:.0f} ms (longest {e[-1]:.0f})"
                    out.append((n + 1, way, A.name, B.name, txt))
    return out

def plot(logs, F):
    pts = [(m[1], m[2]) for L in logs for m in L.me] + [f["pos"][:2] for f in F if f["pos"]]
    if not pts: return ""
    x0, x1, y0, y1 = min(p[0] for p in pts) - 2000, max(p[0] for p in pts) + 2000, min(p[1] for p in pts) - 2000, max(p[1] for p in pts) + 2000; k = min(1000 / (x1 - x0), 700 / (y1 - y0)); X = lambda p: f"{(p[0] - x0) * k:.1f},{(p[1] - y0) * k:.1f}"
    s = f'<svg viewBox="0 0 {(x1 - x0) * k:.0f} {(y1 - y0) * k:.0f}" role="img" aria-label="paths of the players and places of the differences">'
    for i, L in enumerate(logs):
        seg = [[]]
        for m in L.me:
            if seg[-1] and math.dist(seg[-1][-1][:2], m[1:3]) > 30000: seg.append([])       # a teleport is not a path
            seg[-1].append(m[1:3])
        for g in seg: s += f'<polyline class="p{i % 6}" points="{" ".join(X(p) for p in g)}"><title>{html.escape(L.name)}</title></polyline>'
    for f in F[:200]:
        if f["pos"]: x, y = X(f["pos"]).split(","); s += f'<circle cx="{x}" cy="{y}" r="{min(12, 3 + f["score"] ** 0.5):.1f}"><title>Test {f["test"]}: {html.escape(f["what"])}</title></circle>'
    return s + "</svg><p>" + " ".join(f'<b class="t{i % 6}">{html.escape(L.name)}</b>' for i, L in enumerate(logs)) + " &nbsp; red = a difference (hover). North is up; "+f"{(x1 - x0) / 100:.0f} m wide.</p>"

def steps(logs):
    """{test number: its name and how far apart the PCs began it}, from the STEP lines of dc_work/pc2/rig.py"""
    d = defaultdict(list); [d[int(x.split()[0])].append((t, x.partition(" ")[2])) for L in logs for t, w, x in L.lines if w == "step" and x.split()[0].isdigit()]
    return {n: f" {v[0][1]} (begun {max(t for t, _ in v) - min(t for t, _ in v):.1f} s apart)" if len(v) > 1 else f" {v[0][1]} (only one PC says so)" for n, v in d.items()}

def report(logs, F, path):
    col = ["#2a78d6", "#1baf7a", "#eda100", "#8a5bd6", "#e87ba4", "#6b7a80"]; by = defaultdict(list); e = html.escape
    for f in F: by[f["test"]].append(f)
    said = defaultdict(list); [said[L.test(t)].append((t, L.name, w, x)) for L in logs for t, w, x in L.lines]
    tests = sorted({n for L in logs for _, n in L.tests} | set(by) | set(said)); wrong = [(t, n, L) for L in logs for t, n in L.wrong]
    h = "<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Sync report</title><style>body{font:16px/1.45 system-ui;max-width:1050px;margin:2em auto;padding:0 1em;color:#1b2226;background:#fff}table{border-collapse:collapse;width:100%}td,th{padding:.35em .6em;border-bottom:1px solid #d5dcdf;text-align:left;vertical-align:top}td.n{white-space:nowrap}svg{width:100%;border:1px solid #d5dcdf}polyline{fill:none;stroke-width:2}circle{fill:#d03b3b99}img{max-width:100%}" + "".join(f".p{i}{{stroke:{c}}}.t{i}{{color:{c}}}" for i, c in enumerate(col)) + "</style>"
    h += f"<h1>Sync report: {len(F)} differences</h1><table><tr><th>Player<th>Recorded<th>Marked wrong</tr>" + "".join(f"<tr><td>{e(L.name)}<td>{(L.end - L.start) / 60:.1f} min<td>{len(L.wrong)}</tr>" for L in logs) + "</table>" + plot(logs, F)
    names = steps(logs)
    if link(logs): h += "<h2>Connection test (F4)</h2><table><tr><th>Run<th>Way<th>From<th>To<th>Result</tr>" + "".join(f"<tr><td>{n}<td>{w}<td>{e(a)}<td>{e(b)}<td>{e(x)}</tr>" for n, w, a, b, x in link(logs)) + "</table>"
    for n in tests:
        fs, ws = by[n], [w for w in wrong if w[1] == n]; h += f"<h2>Test {n}{e(names.get(n, ''))}: {len(fs)} differences{', ' + str(len(ws)) + ' marked by hand' if ws else ''}</h2>"
        if fs: h += "<table><tr><th>At<th>For<th>What<th>Players</tr>" + "".join(f"<tr><td class=n>{f['t'] - logs[0].start:.0f} s<td class=n>{f['dur']:.1f} s<td>{e(f['what'])}<td class=n>{e(f['who'])}</tr>" for f in fs[:60]) + "</table>" + (f"<p>and {len(fs) - 60} smaller ones</p>" if len(fs) > 60 else "")
        if said[n]: h += f"<details><summary>What our plugins wrote on each PC ({len(said[n])} lines)</summary><table>" + "".join(f"<tr><td class=n>{t - logs[0].start:.0f} s<td>{e(a)}<td>{e(w)}<td>{e(x)}</tr>" for t, a, w, x in sorted(said[n])[:1500]) + "</table></details>"
        for t, _, L in ws:
            p = L.pics.get(t, ""); h += f"<p>{e(L.name)} marked this at {t - logs[0].start:.0f} s</p>"
            if p and re.fullmatch(r"[A-Za-z0-9+/=]+", p): h += f'<img loading=lazy alt="screen of {e(L.name)}" src="data:image/jpeg;base64,{p}">'
        for L in logs:
            for t, p in L.pics.items():
                if L.test(t) == n and t not in [w[0] for w in L.wrong] and re.fullmatch(r"[A-Za-z0-9+/=]+", p): h += f'<p>{e(L.name)} at {t - logs[0].start:.0f} s</p><img loading=lazy alt="screen of {e(L.name)}" src="data:image/jpeg;base64,{p}">'
    open(path, "w", encoding="utf-8").write(h + "</html>")

def run(paths):
    logs = [Log(p) for p in paths]; seen = defaultdict(int)
    for L in logs: seen[L.name] += 1; L.name += "" if seen[L.name] == 1 else f" ({seen[L.name]})"
    F = sorted((f for i, a in enumerate(logs) for b in logs[i + 1:] for f in compare(a, b)), key=lambda f: -f["score"]); return logs, F

def selftest():
    import tempfile
    def log(me, off, gear, lamp, extra, shift=0):
        o = [f"H\tsynctest\t1", f"H\tme\t{me}", "H\tstart\t100", "T\t100\t0", "T\t130\t1", "N\t100\t1\tV\tv77\tPlane_C", "E\t100\t1\tGear.place\t0,0,0,0,0,0", "E\t100\t1\tLamp.Net_bLightOn\t0", "N\t100\t2\tV\tv78\tTruck_C", "N\t100\t4\tV\tv79\tBoat_C", "N\t100\t3\tC\t-\tSand", "S\t100\t3\t500\t0\t0\t0\t0\t0\t0"]
        for i in range(240):
            t = 100 + i / 4; o += [f"M\t{t}\t0\t0\t0"] if i % 8 == 0 else []; o.append(f"S\t{t + shift}\t1\t{i * 500}\t0\t0\t0\t0\t0\t2000"); o.append(f"S\t{t}\t4\t0\t900\t0\t0\t0\t0\t0\t{90 if off and t > 150 else 0}"); o.append(f"S\t{t}\t2\t{1000 + (off if 140 <= t < 150 else 0)}\t0\t0\t0\t{25 if off and t > 154 else 0}\t0\t0")
        if gear: o.append("E\t135\t1\tGear.place\t0,0,0,90,0,0")
        o.append(f"E\t{lamp}\t1\tLamp.Net_bLightOn\t1"); return "\n".join(o + extra) + "\n"
    d = tempfile.mkdtemp(); a, b = d + "/a.log", d + "/b.log"
    open(a, "w").write(log("P1", 0, True, 132, ["N\t110\t9\tT\t-\tMTActor:SM_Net", "S\t110\t9\t300\t300\t0\t0\t0\t0\t0", "W\t136\t1", "I\t136\t1\t/9j/", "E\t120", "E\t101\t0\telectric.job7\told", "E\t120\t0\tme.electric.paid9\tamount 900 share 500", "E\t120\t0\trestaurant0.order4\tdish 1", "E\t120\t0\trestaurant1.order5\tdish 2", "E\t125\t0\trestaurant1.order5\tgone"])); open(b, "w").write(log("P2", 700, False, 135.5, ["E\t120\t0\tme.electric.paid9\tamount 800 share 400", "E\t121\t0\trestaurant0.order4\tdish 1", "E\t140\t0\trestaurant0.order4\tdish 3", "E\t121\t0\trestaurant1.order5\tdish 2", "E\t126\t0\trestaurant1.order5\tgone"], 0.2))
    logs, F = run([a, b]); report(logs, F, d + "/r.html"); w = [(f["test"], f["what"]) for f in F]; print(*w, sep="\n")
    def one(p, n=1): m = [x for x in w if re.search(p, x[1])]; assert len(m) == n, (p, m)
    one("Truck.*7.0 m apart"); one("Truck.*turned 25"); one(r"Plane.*Gear\.place.*never"); one(r"Lamp.*equal 3\.5 s later"); one("Boat.*0.9 m higher"); one("restaurant0.order4 is dish 1 at P1, dish 3"); one("paid 900 at P1, 800"); one("SM_Net is only at P1"); one("Plane.*apart", 0); one("Sand", 0); assert len(F) == 8 and all(t == 1 or "Net" in x or "paid" in x for t, x in w), w
    def talk(p, *x): open(p, "a").write("".join("X\t%s\t%s\t%s\t%s\t%s\t%s\n" % y for y in x) + "L\t131\tboats\t18:00:00 anchor: x drop\n")
    talk(a, (140, "start", "-", 0, 0, 0), (140.1, "sent", "reliable up", 0, 40, 0), (140.1, "sent", "reliable up", 1, 1400, 0), (140.2, "sent", "reliable up", 2, 40, 0), (140.18, "echo", "reliable up", 0, 40, 80)); talk(b, (140, "start", "-", 0, 0, 0), (140.14, "got", "reliable up", 0, 40, 40), (140.3, "got", "reliable up", 2, 40, 100))
    logs, F = run([a, b]); assert [x[4] for x in link(logs)] == ["2 of 3 arrived, 100 ms by the shared clock (longest 100), long ones 0 of 1, there and back 80 ms (longest 80)"], link(logs); report(logs, F, d + "/r.html"); h = open(d + "/r.html").read(); assert "Connection test (F4)" in h and "(2 lines)" in h
    open(a, "a").write("L\t131\tstep\t1 lever down\nI\t132\t1\t/9k/\n"); open(b, "a").write("L\t131.5\tstep\t1 lever down\n"); logs, F = run([a, b]); assert steps(logs) == {1: " lever down (begun 0.5 s apart)"}, steps(logs); report(logs, F, d + "/r.html"); h = open(d + "/r.html").read(); assert "Test 1 lever down" in h and "base64,/9k/" in h
    open(a, "a").write("".join(f"N\t100\t{i}\tN\ts:Lamp_MOD\tLamp\nE\t100\t{i}\tbOpened\t{i % 2}\nS\t100\t{i}\t{i * 400}\t0\t0\t0\t0\t0\t0\n" for i in (20, 21, 22)))      # one name, three lamps
    open(b, "w").write(open(a).read().replace("P1", "P2")); assert not run([a, b])[1]; far = open(b).read().replace("P1", "P2") + "E\t130\t0\trestaurant0.order4\tdish 9\n"; open(b, "w").write(re.sub(r"(?m)^(M\t\S+)\t0", r"\1\t9000", far)); assert not run([a, b])[1]        # not in the shop together
    assert "base64,/9j/" in open(d + "/r.html").read(); print("selftest ok")

if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]: selftest(); sys.exit()
    if len(sys.argv) < 3: sys.exit(__doc__)
    logs, F = run(sys.argv[1:])
    for L in logs: print(f"{L.name}: {(L.end - L.start) / 60:.1f} min, {len(L.things) - 1} things, tests {sorted({n for _, n in L.tests})}, {len(L.wrong)} marked wrong")
    if min(L.end for L in logs) < max(L.start for L in logs): print("These logs do not overlap in server time: not the same session?")
    for n, w, a, b, x in link(logs): print(f"Connection test {n}, {w}, {a} -> {b}: {x}")
    for n in sorted({f["test"] for f in F}):
        fs = [f for f in F if f["test"] == n]; print(f"\nTest {n}{steps(logs).get(n, '')}: {len(fs)} differences"); [print(f"  {f['t'] - logs[0].start:6.0f} s  for {f['dur']:5.1f} s  {f['who']}: {f['what']}") for f in fs[:12]]
    r = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "sync_report.html"); report(logs, F, r); print("\n" + r)
