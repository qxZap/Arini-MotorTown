"""tow_sim.py (21 Dec 2026, v9): the towed net of fishing.hpp, step for step, through the whole sequence the user asked for --
unfold with the bundle on the hook, lower it straight down under the surface, open it into the net astern, tow (straight,
a hard turn), close it back into the bundle, reel it up, fold -- with waves. Writes render_ad/tow_<boat>.json for
render_tow.py and asserts the behaviour.

    python dc_work/fishing/tow_sim.py [fisher|trawler]

Mirrors towUpdate / towStep / easeHook (constants from fishing.hpp; world cm, s). Net size: fisher 2x its beam (x1.66),
trawler x4 (NetSize); the rope, depth and bundle scale with it.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim_plugin as sp

ROPE_W, ROPE_Z, DRAG_LIN, DRAG_Q, BOB_W, BOB_Z, YAW_RATE, SWING, HOOK_TAU = 8, 0.9, 0.4, 0.004, 7, 0.8, 2.5, 900, 0.35
NET_OUT, SHACKLE, HOOK_AT, THROAT, FLOAT_REACH, FLOAT_TAU = 1000, 136.9, 35, 115, 50, 0.5
DEPLOY, LOWER, OPEN, CLOSE, REEL, RETRACT, DEPTH = 4.0, 3.0, 6.0, 5.0, 3.0, 5.0, 250
OPEN_SPEED = 70                                   # fishing.hpp kOpenSpeed (cm/s ahead)


def morph(open_, size):
    """fishing.hpp morphScale: the net unfolds from a compressed net along its axes (length, then height, then width)."""
    st = lambda a, b, f: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, (f - a) / (b - a))))
    g = size * (0.15 + 0.85 * st(0.0, 0.25, open_))       # AI: grows out of the bundle over the first quarter
    return [(0.08 + 0.92 * st(0.0, 0.7, open_)) * g, (0.16 + 0.84 * st(0.25, 1.0, open_)) * g, (0.25 + 0.75 * st(0.1, 0.85, open_)) * g]


def bundle_scale(open_):
    """fishing.hpp bundleScale: the bundle shrinks away while the net grows out of it (gone by open 0.25)."""
    u = min(1.0, max(0.0, open_ / 0.25)); return 1.0 - 0.95 * u * u * (3 - 2 * u)
BOATS = {   # v9 mounts (centreline, forward as the reach allows), hull beam (cm), waterline in vehicle space, size
    "fisher": {"at": (-305, -50, 98.2), "stern": -495, "water": -59, "size": 2 * 316 / 380, "cruise": 400, "turn_r": 3000, "mass": 9627},
    "trawler": {"at": (-1633, 0, 170.2), "stern": -2040, "water": -12, "size": 4.0, "cruise": 450, "turn_r": 9000, "mass": 249874,
                "crane_scale": 2.5},                      # AI: the trawler's crane x2.5 (fishing.hpp CraneScale), 4 m forward
}
NAME = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in BOATS else "trawler"
B = BOATS[NAME]; SIZE = B["size"]; CS = B.get("crane_scale", 1.0)
FPS = 30
T_HAUL = 47.0                                     # the press that hauls it in
T_END = T_HAUL + CLOSE + REEL + RETRACT + 1


def add(a, b): return [x + y for x, y in zip(a, b)]
def sub(a, b): return [x - y for x, y in zip(a, b)]
def mulv(a, k): return [x * k for x in a]
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def wrap(a): return (a + 180) % 360 - 180


def sea(x, y, t):   # a gentle cross swell (cm)
    return 35 * math.sin(0.0042 * x + 0.9 * t) + 20 * math.sin(0.0031 * y - 0.0019 * x + 1.3 * t) + 8 * math.sin(0.012 * (x + y) + 2.1 * t)


def boat_at(t):
    """idle while the net goes out, cruise straight, a hard turn, straighten, ease off and stop for the haul."""
    v = 0 if t < 10 else min(B["cruise"], (t - 10) * 150) if t < 37 else max(0, B["cruise"] - (t - 37) * 60)
    w = v / B["turn_r"] * 180 / math.pi if 24 < t < 32 else 0
    return v, w


def arm_pose(t):
    """phi of the arm: unfold, trawl, then retract after the reel-up."""
    if t < DEPLOY: return sp.lerp_pose(sp.P["FOLD"], sp.P["TRAWL"], t / DEPLOY)
    t0 = T_HAUL + CLOSE + REEL
    if t < t0: return sp.P["TRAWL"]
    q = min(1.0, (t - t0) / RETRACT); seq = [sp.P["TRAWL"], sp.P["LIFT"], sp.P["OVER"], sp.P["STOW"], sp.P["FOLD2"]]
    k = min(3, int(q * 4)); return sp.lerp_pose(seq[k], seq[k + 1], q * 4 - k)


def run():
    boat = [0.0, 0.0, 0.0]; byaw = 0.0
    np_, nv = None, [0, 0, 0]; nyaw = 0; hd = [0, 0, -1]; lastS = None; floatZ = [f[2] * SIZE for f in sp.FLOATS]
    live = False; open_from = 1.0; np_from = None; open_ = 0.0; openK = 0.0
    frames, t, h = [], 0.0, 1.0 / 120
    next_frame = 0.0
    st = {"straight_len": [], "turn_side": [], "float_off": [], "hook_tilt": [], "bundle_depth": [], "force": []}
    R, deep = NET_OUT * SIZE, DEPTH * SIZE
    while t < T_END:
        v, w = boat_at(t)
        byaw += w * h
        f = [math.cos(math.radians(byaw)), math.sin(math.radians(byaw)), 0]; r = [-f[1], f[0], 0]
        boat = add(boat, mulv(f, v * h)); boat[2] = sea(boat[0], boat[1], t) * 0.4
        phi = arm_pose(t); tipL = [x * CS for x in sp.tip(phi, 0.0)]
        crane_o = add(add(boat, mulv(f, B["at"][0])), add(mulv(r, B["at"][1]), [0, 0, B["at"][2]]))
        T = add(crane_o, add(add(mulv(f, tipL[0]), mulv(r, tipL[1])), [0, 0, tipL[2]]))
        S = add(T, mulv(hd, SHACKLE * CS))
        vS = mulv(sub(S, lastS), 1 / h) if lastS else mulv(f, v)
        lastS = S
        aft = mulv(f, -1)
        seaz = lambda p: B["water"] + sea(p[0], p[1], t)
        rLow = max(200, S[2] - (seaz(S) - deep))
        tension = 0; phase = "unfold"
        if t < DEPLOY:                                                   # the bundle on the hook
            open_ = 0; np_ = add(T, [0, 0, -THROAT * CS]); nv = mulv(f, v)
        elif t < DEPLOY + LOWER:                                         # lowered straight down (mode 0)
            phase = "lower"; k = sp.smoother((t - DEPLOY) / LOWER); rope = 30 + (rLow - 30) * k
            np_ = add(S, [0, 0, -rope]); nv = mulv(f, v); open_ = 0; live = True; nyaw = math.degrees(math.atan2(-aft[1], -aft[0]))
        elif t < T_HAUL + CLOSE:                                         # open (4), tow (1), close (2): the body
            if t < T_HAUL and openK < 1:                                 # AH: it unfolds only while the boat moves ahead
                phase = "open"
                if v > OPEN_SPEED: openK = min(1.0, openK + h / OPEN)
                open_ = sp.smoother(openK)
            elif t < T_HAUL: phase = "tow"; open_ = 1; open_from = 1
            else: phase = "close"; open_ = open_from * (1 - sp.smoother((t - T_HAUL) / CLOSE))
            rope = rLow + (R - rLow) * open_
            zT = (seaz(np_) - deep) * (1 - open_) + seaz(np_) * open_
            d = sub(np_, S); L = norm(d); a = [0, 0, 0]
            if L > rope:
                u = mulv(d, 1 / L); acc = ROPE_W ** 2 * (L - rope) + 2 * ROPE_Z * ROPE_W * dot(sub(nv, vS), u)
                if acc > 0: tension = acc; a = [-u[0] * acc, -u[1] * acc, -u[2] * acc * (1 if phase == "close" else 0)]
            vh = [nv[0], nv[1], 0]; spd = norm(vh)
            a = add(a, mulv(vh, -(DRAG_LIN + DRAG_Q * spd)))
            a[2] += BOB_W ** 2 * (zT - np_[2]) - 2 * BOB_Z * BOB_W * nv[2]
            nv = add(nv, mulv(a, h)); np_ = add(np_, mulv(nv, h))
            if phase == "open" and norm(sub(np_, S)) < rope * 0.98: nv = add(nv, mulv(aft, 250 * h))   # the winch lays it astern
            toS = sub(S, np_)
            if toS[0] ** 2 + toS[1] ** 2 > 100 ** 2:
                nyaw += wrap(math.degrees(math.atan2(toS[1], toS[0])) - nyaw) * (1 - math.exp(-YAW_RATE * h))
            np_from = np_[:]
        elif t < T_HAUL + CLOSE + REEL:                                  # reeled up to the hook (mode 3)
            phase = "reel"; k = sp.smoother((t - T_HAUL - CLOSE) / REEL); open_ = 0
            np_ = add(np_from, mulv(sub(add(S, [0, 0, -(THROAT - SHACKLE) * CS]), np_from), k))
        else:
            phase = "fold"; open_ = 0; np_ = add(T, [0, 0, -THROAT * CS])
        d = sub(np_, S); L = norm(d); u = mulv(d, 1 / L) if L > 1 else [0, 0, -1]
        want = add([0, 0, -1], mulv(u, min(1.5, tension / SWING)))
        hd = add(hd, mulv(sub(want, hd), 1 - math.exp(-h / HOOK_TAU))); hd = mulv(hd, 1 / norm(hd))
        S3 = morph(open_, SIZE); sc = sum(S3) / 3
        if t >= next_frame - 1e-9:
            next_frame += 1.0 / FPS
            fl = []
            for i, (fx, fy, fz) in enumerate(sp.FLOATS):
                lx, ly, lz = fx * S3[0], fy * S3[1], fz * S3[2]                     # rig space: on the morphing headrope
                w_ = add(np_, list(sp.yawed((lx, ly, lz), nyaw)))
                wz = lz + max(-FLOAT_REACH * SIZE, min(FLOAT_REACH * SIZE, seaz(w_) - seaz(np_))) if open_ > 0.9 else lz
                floatZ[i] += (wz - floatZ[i]) * (1 - math.exp(-(1 / FPS) / FLOAT_TAU))
                fl.append(add(np_, list(sp.yawed((lx, ly, floatZ[i]), nyaw))))
            wv = min(1.0, max(0.0, open_ / 0.25)); ws = wv * wv * (3 - 2 * wv)   # AI: exactly on the boards (x mesh scale)
            doors = [add(np_, list(sp.yawed((dd[0] * S3[0] * ws, dd[1] * S3[1] * ws, dd[2] * S3[2] * ws), nyaw))) for dd in sp.DOOR]
            F = min(kg_force(tension), 0.25 * B["mass"] * 981) if phase in ("open", "tow", "close") else 0
            frames.append({"t": round(t, 4), "phase": phase, "boat": boat, "byaw": byaw, "crane": crane_o, "phi": list(phi), "T": T,
                           "hd": hd, "S": S, "np": np_, "nyaw": nyaw, "sc": sc, "S3": S3, "bundle": bundle_scale(open_) * SIZE, "cs": CS, "open": open_, "floats": fl, "doors": doors,
                           "tension": tension, "force_N": F / 100, "size": SIZE, "sea_t": t})
            if phase == "tow" and 20.5 < t < 23.5: st["straight_len"].append(norm(sub(np_, S)))
            if phase == "tow" and 27 < t < 32: st["turn_side"].append(dot(sub(np_, S), r))
            if phase == "tow" and t > 16: st["float_off"].append(abs(fl[len(fl) // 2][2] - seaz(fl[len(fl) // 2])))
            if phase == "lower" and t > DEPLOY + LOWER - 0.05: st["bundle_depth"].append(seaz(np_) - np_[2])
            if phase == "tow": st["force"].append(F / 100)
            st["hook_tilt"].append(math.degrees(math.acos(max(-1, min(1, -hd[2])))))
        t += h
    return frames, st


def kg_force(tension): return 120 * SIZE * SIZE * tension   # fishing.hpp kNetMass x size^2 x (1 + 2 fill), fill 0 here


if __name__ == "__main__":
    frames, st = run()
    L = st["straight_len"]; R = NET_OUT * SIZE
    print(f"{NAME}: net x{SIZE:.2f} (mouth {3.8 * SIZE:.1f} m), rope {R / 100:.0f} m")
    print(f"  bundle lowered to {min(st['bundle_depth']):.0f} cm under the surface before it opens")
    print(f"  straight tow: shackle -> net {min(L):.0f}..{max(L):.0f} cm")
    print(f"  hard turn: net off the line astern by {min(st['turn_side']):.0f}..{max(st['turn_side']):.0f} cm")
    print(f"  middle float off its wave: at most {max(st['float_off']):.0f} cm; hook tilt up to {max(st['hook_tilt']):.0f} deg")
    print(f"  tow force on the boat: {min(st['force']):.0f}..{max(st['force']):.0f} N ({max(st['force']) / (B['mass'] * 9.81) * 100:.1f}% of its weight)")
    assert all(not any(math.isnan(x) for x in f["np"]) for f in frames)
    assert min(st["bundle_depth"]) > 100 * SIZE, "the bundle is not under water before it opens"
    assert 0.97 * R < min(L) and max(L) < 1.06 * R, "the straight tow is not at the rope's length"
    assert max(abs(x) for x in st["turn_side"]) > 150, "the net does not swing out of line in the turn"
    assert max(st["float_off"]) < 35, "the middle float leaves its wave"
    still = [f for f in frames if f["phase"] == "open" and f["t"] < 10]      # under water, boat not moving yet
    assert still and all(f["open"] == 0 for f in still), "the net unfolded at a standstill"
    print(f"  under water and waiting: {len(still) / FPS:.1f} s before the boat moves; unfolded only while it moves ahead")
    ph = [f["phase"] for f in frames]
    assert ph.index("lower") < ph.index("open") < ph.index("tow") < ph.index("close") < ph.index("reel") < ph.index("fold"), "sequence order"
    os.makedirs(os.path.join(HERE, "render_ad"), exist_ok=True)
    json.dump({"boat": NAME, "mount": B, "fps": FPS, "frames": frames}, open(os.path.join(HERE, "render_ad", f"tow_{NAME}.json"), "w"))
    print(f"tow sim ok: {len(frames)} frames -> render_ad/tow_{NAME}.json")
