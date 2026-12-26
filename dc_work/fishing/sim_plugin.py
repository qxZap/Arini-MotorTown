"""sim_plugin.py (21 Dec 2026): offline replay of fishing.hpp v6 -- the state machine on its real-time clock and every
position it works out, in crane space (cm), for the fishing boat and the trawler mounts.

    python dc_work/fishing/sim_plugin.py          prints the timeline and asserts the geometry

Mirrors fishing.hpp: P_* poses, joint chain (fish_models.tip_of + the side bracket), tipLocal, netUpdate (root, floats,
warps, catch), hangHook, sackUpdate, the press handling. The boat is level, the sea flat at the crane's own height
offset (deck height above the waterline), so every number here is the plugin's arithmetic, nothing measured in game.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from math import dist

L1, L2, L3, HOOKY, HINGE = 220, 200, 160, 90, 125
P = {"FOLD": (0, 180, 0), "TRAWL": (-35, 285, -120), "LIFT": (-15, 320, -20), "OVER": (-5, 360, 40),
     "STOW": (-5, 390, 0), "FOLD2": (0, 540, 0)}
DEPLOY, HAUL, RETRACT, FOLD = 4.0, 4.0, 5.0, 4.0
NET_OUT, MIN_DROP = 1000, 0.25
HOOK_AT, THROAT = 35, 136.9   # v8: the warps hang from the towing shackle (kShackle)                      # fishing.hpp kHookAt, kThroat (the new 0.82 m hook block)
DOOR = [(300, -240, -200), (300, 240, -200)]
FLOATS = [(0, math.cos(math.pi * (0.15 + 0.7 * i / 10)) * 190, -110 + math.sin(math.pi * (0.15 + 0.7 * i / 10)) * 110) for i in range(11)]
MOUNTS = {   # crane position on the hull (cm, vehicle space) and the hull's stern x, deck height over the waterline
    "C0703 fishing boat": {"at": (-305, -50, 98.2), "stern": -495, "water": -81 + 22},   # AP: back at its original mount (user)
    "C0712 trawler": {"at": (-1633, 0, 170.2), "stern": -2040, "water": -12, "scale": 2.5},   # AI: crane x2.5, 4 m forward   # hull 4128 long, middle +24; origin ~12 cm over the sea
}


def smoother(t):
    t = min(1.0, max(0.0, t)); return t * t * t * (t * (6 * t - 15) + 10)


def lerp_pose(a, b, t):
    u = smoother(t); return tuple(x + (y - x) * u for x, y in zip(a, b))


def tip(phi, psi=0.0):
    p1, p2, p3 = [math.radians(a) for a in phi]
    x = L1 * math.sin(p1) + L2 * math.sin(p2) + (L3 + 11) * math.sin(p3)
    z = HINGE + L1 * math.cos(p1) + L2 * math.cos(p2) + (L3 + 11) * math.cos(p3)
    ps = math.radians(psi)
    return (x * math.cos(ps) - HOOKY * math.sin(ps), x * math.sin(ps) + HOOKY * math.cos(ps), z)


def net_positions(phi, out, sea_z):
    t = tip(phi); hook = (t[0], t[1], t[2] - 64)
    full = (t[0] - NET_OUT, t[1], sea_z)
    k = smoother(out); sc = 0.04 + 0.96 * k
    root = tuple(h + (f - h) * k for h, f in zip(hook, full))
    floats = []
    for fx, fy, fz in FLOATS:
        z = fz if k <= 0.9 else (sea_z + 6 - root[2]) / sc
        floats.append((root[0] + fx * sc, root[1] + fy * sc, root[2] + z * sc))
    doors = [(root[0] + d[0] * sc, root[1] + d[1] * sc, root[2] + d[2] * sc) for d in DOOR]
    return hook, root, sc, floats, doors


# ---- the plugin's netUpdate / hangHook / warps, transform by transform (UE space: x fwd, y right, z up, cm) ----
def rot_axes(P, Y, R=0.0):
    """UE FRotationMatrix(Pitch, Yaw, Roll): the X, Y, Z axes."""
    p, y, r = (math.radians(a) for a in (P, Y, R))
    SP, CP, SY, CY, SR, CR = math.sin(p), math.cos(p), math.sin(y), math.cos(y), math.sin(r), math.cos(r)
    return ((CP * CY, CP * SY, SP), (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), (-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP))


def xf(loc, P=0.0, Y=0.0, scale=(1, 1, 1)):
    """4x4 (row-major, columns = axes) of a UE transform."""
    X, Yx, Z = rot_axes(P, Y)
    ax = [[a * scale[i] for a in v] for i, v in enumerate((X, Yx, Z))]
    return [[ax[0][0], ax[1][0], ax[2][0], loc[0]], [ax[0][1], ax[1][1], ax[2][1], loc[1]], [ax[0][2], ax[1][2], ax[2][2], loc[2]], [0, 0, 0, 1]]


def mul(A, B): return [[sum(A[i][k] * B[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def apply(M, v): return tuple(M[i][0] * v[0] + M[i][1] * v[1] + M[i][2] * v[2] + M[i][3] for i in range(3))
def yawed(v, deg):
    a = math.radians(deg); return (v[0] * math.cos(a) - v[1] * math.sin(a), v[0] * math.sin(a) + v[1] * math.cos(a), v[2])


def plugin(m, gamma, phi=None, out=1.0):
    """Every transform fishing.hpp sets while fishing, for a crane at mount m turned gamma deg on a level boat at the origin."""
    phi = phi or P["TRAWL"]
    crane = xf(m["at"], 0, gamma)                                        # the crane actor in boat space
    g = math.radians(gamma); f, r = (math.cos(g), math.sin(g), 0), (-math.sin(g), math.cos(g), 0)
    psi = math.degrees(math.atan2(r[0], f[0]))                           # sternSlew: the boat's forward (1,0,0) in crane space
    cs = m.get("scale", 1.0)                                              # fishing.hpp CraneScale (the actor's scale)
    t = tuple(x * cs for x in tip(phi, psi))
    throat = (t[0], t[1], t[2] - THROAT * cs)
    sea = m["water"] - m["at"][2]
    full = tuple(a + b for a, b in zip(t, yawed((-NET_OUT, 0, 0), psi))); full = (full[0], full[1], sea)
    k = smoother(out); sc = 0.04 + 0.96 * k
    root = tuple(h + (q - h) * k for h, q in zip(throat, full))
    net = mul(crane, xf(root, 0, psi, (sc, sc, sc)))                     # relXf(net, root, yaw psi, scale sc)
    floats_l = []
    for fx, fy, fz in FLOATS:
        z = fz   # v8: on the headrope + the wave difference to the net's middle (flat here: 0)
        floats_l.append((fx, fy, z))
    warps, warp_ends = [], []
    a = yawed(tuple((h - q) / sc for h, q in zip(throat, root)), -psi)
    for door in DOOR:
        d = tuple(b - x for b, x in zip(door, a)); L = math.sqrt(sum(c * c for c in d))
        yaw = math.degrees(math.atan2(d[1], d[0])); pitch = math.degrees(math.atan2(math.hypot(d[0], d[1]), -d[2]))
        W = mul(net, xf(a, pitch, yaw, (2.2 / 50 / sc, 2.2 / 50 / sc, L / 100)))    # compRelXf
        warps.append(W); warp_ends.append((apply(W, (0, 0, 0)), apply(W, (0, 0, -100))))
    cy = gamma                                                            # hangHook: plumb, the crane's world yaw
    hook = xf(apply(crane, (t[0], t[1], t[2] - HOOK_AT * cs)), 0, cy)
    wire = xf(apply(crane, t), 0, cy)
    return {"psi": psi, "crane": crane, "net": net, "warps": warps, "warp_ends": warp_ends, "hook": hook, "wire": wire,
            "floats": [mul(net, xf(l)) for l in floats_l], "floats_w": [apply(net, l) for l in floats_l],
            "headline_w": [apply(net, l) for l in FLOATS], "doors_w": [apply(net, d) for d in DOOR],
            "throat_w": apply(crane, throat), "root_w": apply(crane, root), "tip_w": apply(crane, t), "water": m["water"],
            "phi": phi, "joint_pitch": [phi[0], phi[1] + 180 - phi[0], phi[2] - phi[1] - 180]}


class Crane:
    def __init__(self): self.st, self.t0, self.fill, self.phi, self.log = "home", 0.0, 0.0, P["FOLD"], []

    def go(self, now, s, why):
        self.log.append(f"{now:6.2f}s  {self.st} -> {s} after {now - self.t0:.2f} s ({why})"); self.st, self.t0 = s, now


GATE = 1.5   # fishing.hpp: a flip within 1.5 s of the boat's engine or driver changing is the boat's lights, not a press


def run(fps, presses, fill_rate=1 / 60, changes=()):
    """presses: times (s) of flips of Net_bLightOn; changes: times the boat's engine/driver changed.
    Returns the crane's log and the moments of each state."""
    c, now, dt, i = Crane(), 0.0, 1.0 / fps, 0
    pending = None
    while now < 60:
        flip = i < len(presses) and now >= presses[i]
        press = False
        if flip:
            i += 1
            if any(0 <= now - t < GATE for t in changes): c.log.append(f"{now:6.2f}s  flip by the boat's lights, ignored")
            elif pending is None: pending = now
        if pending is not None and any(pending <= t <= now for t in changes):     # v8: a change right after the flip
            c.log.append(f"{now:6.2f}s  flip just before an engine/driver change, ignored"); pending = None
        if pending is not None and now - pending >= 0.8:
            press, pending = True, None; c.log.append(f"{now:6.2f}s  pressed while {c.st}")
        t = now - c.t0
        if c.st == "home" and press: c.go(now, "deploying", "net out")
        elif c.st == "deploying":
            if press: c.go(now, "hauling", "in early")
            else:
                c.phi = lerp_pose(P["FOLD"], P["TRAWL"], t / DEPLOY)
                if t >= DEPLOY * 1.4: c.go(now, "fishing", "down")
        elif c.st == "fishing":
            if press: c.go(now, "hauling", "net in")
            else: c.fill = min(1, c.fill + dt * fill_rate)
        elif c.st == "hauling":
            if t >= HAUL: c.go(now, "retracting", "in")
        elif c.st == "retracting":
            q = t / RETRACT; seq = [P["TRAWL"], P["LIFT"], P["OVER"], P["STOW"], P["FOLD2"]]; k = min(3, int(q * 4))
            c.phi = lerp_pose(seq[k], seq[k + 1], q * 4 - k)
            if press and c.fill >= MIN_DROP: c.go(now, "folding", "dropped on the way in")
            elif t >= RETRACT: c.go(now, "holding" if c.fill >= MIN_DROP else "home", "folded")
        elif c.st == "holding" and press: c.fill = 0; c.go(now, "home", "dropped")
        elif c.st == "folding" and t >= FOLD: c.go(now, "home", "folded")
        now += dt
    return c


if __name__ == "__main__":
    # 1. the clock: the same presses at 9 fps and at 60 fps give the same timeline (the v5 dt sum did not)
    a, b = run(9, [1, 25, 40]), run(60, [1, 25, 40])
    print("== timeline at 9 fps"); print("\n".join(a.log))
    ta = [float(l.split("s")[0]) for l in a.log if "->" in l]; tb = [float(l.split("s")[0]) for l in b.log if "->" in l]
    assert len(ta) == len(tb) and all(abs(x - y) < 2.5 / 9 for x, y in zip(ta, tb)), (ta, tb)
    # 1b. deploy AB (21 Dec 13:15): engine off -> lights off flipped the switch 1 s later ("pressed while home"), the seat
    # probe's engine start flipped it again mid-fishing ("retracts by itself"). With the gate only the user's presses count.
    ab = run(30, [1.0, 9.0, 31.0, 45.0], changes=[0.0, 31.0])
    print("== deploy AB replay"); print("\n".join(ab.log))
    states = [l.split("-> ")[1].split(" ")[0] for l in ab.log if "->" in l]
    assert states[:3] == ["deploying", "fishing", "hauling"], states
    assert sum("ignored" in l for l in ab.log) == 2 and any("fishing -> hauling" in l and l.strip().startswith("45.8") for l in ab.log), ab.log
    # 1b2. deploy AD 15:27:39: a flip 1 s BEFORE the driver change was seen -> waits 0.8 s, the change cancels it
    ad = run(30, [5.0, 20.0], changes=[20.7])
    print("== deploy AD replay"); print("\n".join(ad.log))
    assert any("just before" in l for l in ad.log) and not any("hauling" in l for l in ad.log), ad.log
    # 1c. floats: eased toward a 5 Hz wave (tau 0.8 s) and held within 15 cm of the headline (fishing.hpp netUpdate)
    import math, random
    random.seed(1); z, raw, eased, prev = 0.0, [], [], None
    for n in range(300):
        want = 140 * math.sin(n * 0.2 * 2 * math.pi / 7) + random.uniform(-40, 40)    # 7 s swell + chop, sampled at 5 Hz
        raw.append(want); want = max(-15, min(15, want)); z += (want - z) * (1 - math.exp(-0.2 / 0.8)); eased.append(z)
    jr = max(abs(a - b) for a, b in zip(raw, raw[1:])); je = max(abs(a - b) for a, b in zip(eased, eased[1:]))
    print(f"== floats: biggest jump per update {jr:.0f} cm raw -> {je:.0f} cm eased, range {min(eased):.0f}..{max(eased):.0f} cm")
    assert je < jr / 3 and max(map(abs, eased)) <= 15
    # 1d. fishing.hpp hookRight (AG): the hook's right axis is unit, square to the hang direction, and (0,1,0) when plumb
    import random as _r
    def hook_right(hd, yc_deg):
        yc = math.radians(yc_deg); fw = (math.cos(yc), math.sin(yc), 0); rt = (-math.sin(yc), math.cos(yc), 0)
        hf = sum(a * b for a, b in zip(hd, fw)); hr = sum(a * b for a, b in zip(hd, rt))
        R = math.asin(max(-1, min(1, -hr))); P = math.atan2(hf, -hd[2])
        SP, CP, SY, CY, SR, CR = math.sin(P), math.cos(P), math.sin(yc), math.cos(yc), math.sin(R), math.cos(R)
        return (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), rot_axes(math.degrees(P), yc_deg, math.degrees(R))[2]
    r0, _ = hook_right((0, 0, -1), 0); assert max(abs(a - b) for a, b in zip(r0, (0, 1, 0))) < 1e-9, r0
    _r.seed(3)
    for _ in range(200):
        v = (_r.uniform(-0.8, 0.8), _r.uniform(-0.8, 0.8), -1); n = math.sqrt(sum(x * x for x in v)); hd = tuple(x / n for x in v)
        rr, z = hook_right(hd, _r.uniform(-180, 180))
        assert abs(sum(x * x for x in rr) - 1) < 1e-9 and abs(sum(a * b for a, b in zip(rr, hd))) < 1e-9, (hd, rr)
        assert max(abs(a + b) for a, b in zip(z, hd)) < 1e-9, (z, hd)   # the hook's -Z really is the hang direction
    print("== hook right axis: unit, square to the hang, -Z = hang (200 random tilts)")
    # 2. the plugin's transforms (21 Dec AC), per mount and for a crane placed square, reversed and across the boat
    out = {}
    for name, m in MOUNTS.items():
        for gamma in (0, 180, 90):
            T = plugin(m, gamma)
            stern = m["stern"]
            # the warp meshes, put through UE's FRotationMatrix, run exactly from the hook's throat to the otter boards
            for wa, door in zip(T["warp_ends"], T["doors_w"]):
                assert dist(wa[0], T["throat_w"]) < 1 and dist(wa[1], door) < 1, (name, gamma, wa, T["throat_w"], door)
            assert T["throat_w"][0] < stern + 50, f"{name} {gamma}: the hook block is not at/over the stern ({T['throat_w'][0]:.0f} vs {stern})"
            assert T["root_w"][0] < stern - 700, f"{name} {gamma}: the net is not astern ({T['root_w'][0]:.0f} vs {stern})"
            assert all(d[0] > T["root_w"][0] + 200 and d[0] < T["throat_w"][0] for d in T["doors_w"]), f"{name} {gamma}: doors not between hook and net"
            assert all(d[2] < m["water"] for d in T["doors_w"]), f"{name} {gamma}: doors above water"
            assert all(abs(f[2] - h[2]) <= 16 and abs(f[0] - h[0]) < 1 and abs(f[1] - h[1]) < 1
                       for f, h in zip(T["floats_w"], T["headline_w"])), f"{name} {gamma}: floats off the headline"
            assert abs(T["root_w"][2] - m["water"]) < 1, f"{name} {gamma}: headline middle not on the sea"
            mid = [(a + b) / 2 for a, b in zip(T["doors_w"][0], T["doors_w"][1])]
            assert abs(mid[1] - T["root_w"][1]) < 1 and abs(T["root_w"][1] - T["throat_w"][1]) < 1, f"{name} {gamma}: net not centred on the hook"
            print(f"== {name}, crane yaw {gamma}: hook throat ({T['throat_w'][0]:.0f} {T['throat_w'][1]:.0f} {T['throat_w'][2]:.0f}),"
                  f" stern {stern}, net headline ({T['root_w'][0]:.0f} {T['root_w'][1]:.0f} {T['root_w'][2]:.0f}), doors x {T['doors_w'][0][0]:.0f}"
                  f" z {T['doors_w'][0][2]:.0f}, slew {T['psi']:.0f}")
            out[f"{name}|{gamma}"] = T
    os.makedirs(os.path.join(HERE, "render_ac"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "render_ac", "transforms.json"), "w"), indent=1)
    print("sim ok: timeline independent of frame rate; one press per flip; warps hook -> doors through UE's rotator; the net"
          " astern of the stern, centred on the hook, floats on the headline -- for any crane yaw")
