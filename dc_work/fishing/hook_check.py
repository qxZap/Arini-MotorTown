"""hook_check.py (25 Dec 2026, crane7): every rope of the net crane ends exactly on its attach point, in every pose.

    python dc_work/fishing/hook_check.py            asserts; writes work/crane7/poses.json for render_crane7.py

Mirrors fishing.hpp crane7 line for line (gearRot, gearW, eyeW, sheaveW, the net lines in towUpdate, pendulum, cylinder)
and checks it against the MESHES' own attach points, placed with the transforms the plugin gives each mesh:
  whip       S3's tip sheave centre (fish_models: S3 local (0, HOOK_Y, L3 + 0.05) m)  ->  the gear's eye (hook_ring: origin)
  net lines  the gear's two thimbles (hook_ring EYE_Y / EYE_Z)  ->  the bundle's ring (while it is a bundle), then the
             otter boards (fish_models DOORS in the NET mesh's frame, under the net's yaw, pitch, roll and morph scale)
  cylinder   the wire mesh (a 1 m line along -Z) as the plugin turns and scales it: its two ends ARE the rope's ends
over simulated boat motion (roll, pitch, yaw, heave), the pendulum the gear hangs on, every crane pose from folded to the
trawl pose, open 0 .. 1, nets riding the waves, for the small crane on the fishing boat, the small crane x2.5 on the trawler
(CraneScale) and the big crane (its Base x2.5). Also: fishing.hpp's kGeoNew / kGeoOld equal hook_ring.py / fish_models.py.
"""
import json, math, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TOL = 0.05   # cm: an end is "on" its point within half a millimetre

# ---- the mesh numbers (UE metres in the .py files -> cm) ----
src = open(os.path.join(HERE, "hook_ring.py"), encoding="utf-8").read()
def num(name, text):
    return float(re.search(rf"^{name}\s*=\s*(.+?)(?:\s*#|$)", text, re.M).group(1).split(",")[0])
RING_C, RING_R = -0.22, 0.10
EYE_ANG = 40.0
assert abs(num("EYE_ANG", src) - EYE_ANG) < 1e-9
EYE_Y = RING_R * math.cos(math.radians(EYE_ANG)) * 100
EYE_Z = (RING_C - RING_R * math.sin(math.radians(EYE_ANG))) * 100
THROAT_N = (-0.66 - 0.08) * 100
fm_src = open(os.path.join(HERE, "fish_models.py"), encoding="utf-8").read()
L1, L2, L3, HOOK_Y = 220, 200, 160, 90
assert "L1, L2, L3 = 2.2, 2.0, 1.6" in fm_src and "HOOK_Y = 0.90" in fm_src
SHEAVE_S3 = (0.0, HOOK_Y, L3 + 5)                        # fish_models _section(tip): the sheave cylinder at z L + 0.05
DOORS = [(300, -240, -200), (300, 240, -200)]            # fish_models DOORS = U(3.0, +-2.4, -2.0)
assert "DOORS = [U(3.0, y, -2.0) for y in (-2.4, 2.4)]" in fm_src
OLD_EYE_Y, OLD_EYE_Z = 0.055 * 100, (1.005 + 0.014) * 100   # fish_models EYE_Y, -(EYE_Z - EYE_R)

# ---- fishing.hpp's numbers, read from the source so they cannot drift ----
hpp = open(os.path.join(os.path.dirname(os.path.dirname(HERE)), "mt_loader", "plugins", "fishing.hpp"), encoding="utf-8").read()
m = re.search(r"kGeoNew\{(\d+), (\d+) \+ (\d+), ([\d.]+), ([\d.]+)\}", hpp)
GEO_NEW = dict(at=float(m.group(1)), throat=float(m.group(2)) + float(m.group(3)), eyeY=float(m.group(4)), eyeZ=float(m.group(5)))
GEO_OLD = dict(at=35.0, throat=115.0, eyeY=5.5, eyeZ=101.9)
assert "kHookAt = 35, kThroat = 35 + 80, kShackle = 35 + 101.9, kWarpSide = 5.5" in hpp
assert abs(GEO_NEW["eyeY"] - EYE_Y) < 0.01 and abs(GEO_NEW["eyeZ"] + EYE_Z) < 0.01, (GEO_NEW, EYE_Y, EYE_Z)
assert abs(GEO_NEW["throat"] - GEO_NEW["at"] + THROAT_N) < 1e-6, (GEO_NEW, THROAT_N)
assert abs(GEO_OLD["eyeY"] - OLD_EYE_Y) < 1e-6 and abs(GEO_OLD["eyeZ"] - OLD_EYE_Z) < 1e-6
SHEAVE_UP = float(re.search(r"kSheaveUp = ([\d.]+);", hpp).group(1))
assert abs((L3 + 11) - SHEAVE_UP - SHEAVE_S3[2]) < 1e-9


# ---- vectors / UE transforms ----
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def mul(a, k): return tuple(x * k for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def norm(a): return math.sqrt(dot(a, a))
def unit(a): n = norm(a); return mul(a, 1 / n)
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def rot_axes(P, Y, R):
    """UE FRotationMatrix(Pitch, Yaw, Roll) axes X, Y, Z (degrees) -- fishing.hpp rotAxes."""
    k = math.pi / 180; SP, CP, SY, CY, SR, CR = math.sin(P * k), math.cos(P * k), math.sin(Y * k), math.cos(Y * k), math.sin(R * k), math.cos(R * k)
    return ((CP * CY, CP * SY, SP), (SR * SP * CY - CR * SY, SR * SP * SY + CR * CY, -SR * CP), (-(CR * SP * CY + SR * SY), CY * SR - CR * SP * SY, CR * CP))


class Xf:
    """A UE transform: location, axes (rotation), scale. world(p) = loc + sum(axis_i * p_i * scale_i)."""
    def __init__(self, loc=(0, 0, 0), axes=((1, 0, 0), (0, 1, 0), (0, 0, 1)), scale=(1, 1, 1)):
        self.loc, self.ax, self.sc = tuple(loc), axes, tuple(scale)
    @staticmethod
    def rot(loc, P, Y, R, scale=(1, 1, 1)): return Xf(loc, rot_axes(P, Y, R), scale)
    def world(self, p): return add(self.loc, add(add(mul(self.ax[0], p[0] * self.sc[0]), mul(self.ax[1], p[1] * self.sc[1])), mul(self.ax[2], p[2] * self.sc[2])))
    def dir(self, v): return add(add(mul(self.ax[0], v[0]), mul(self.ax[1], v[1])), mul(self.ax[2], v[2]))
    def child(self, loc, P=0, Y=0, R=0, scale=(1, 1, 1)):
        """a component attached under this one (UE relative transform, uniform scales here)"""
        a = rot_axes(P, Y, R)
        return Xf(self.world(loc), tuple(unit(self.dir(v)) for v in a), tuple(self.sc[i] * scale[i] for i in range(3)))


# ---- the crane (fishing.hpp pose / tipLocal), UE components as fish_bp.py builds them ----
P_FOLD, P_TRAWL = (0, 180, 0), (-35, 285, -120)
def smoother(t): t = min(1.0, max(0.0, t)); return t * t * t * (t * (6 * t - 15) + 10)
def s3_xf(F, phi, psi):
    a2 = phi[1] + 180; th = (phi[0], a2 - phi[0], phi[2] - a2)
    slew = F.child((0, 0, 100), 0, psi, 0)
    s1 = slew.child((0, 0, 25), -th[0], 0, 0); s2 = s1.child((0, 0, 220), -th[1], 0, 0); return s2.child((0, 0, -200), -th[2], 0, 0)


def tipW(S3, s):        # fishing.hpp tipLocal: S3 loc + up (L3 + 11) s + right HOOKY s
    return add(add(S3.loc, mul(S3.ax[2], (L3 + 11) * s)), mul(S3.ax[1], HOOK_Y * s))


def sheaveW(S3, s): return add(tipW(S3, s), mul(S3.ax[2], -SHEAVE_UP * s))     # fishing.hpp sheaveW


def gear_rot(Ff, hd):   # fishing.hpp gearRot
    yc = math.atan2(Ff[1], Ff[0]); dg = 180 / math.pi
    fw, rt = (math.cos(yc), math.sin(yc), 0), (-math.sin(yc), math.cos(yc), 0)
    hf, hr = dot(hd, fw), dot(hd, rt)
    return math.atan2(hf, -hd[2]) * dg, yc * dg, math.asin(max(-1, min(1, -hr))) * dg


def gearW(T, Ff, hd, geo, s, l):   # fishing.hpp gearW
    P, Y, R = gear_rot(Ff, hd); X, Yv, Z = rot_axes(P, Y, R)
    return add(add(T, mul(hd, geo["at"] * s)), mul(add(add(mul(X, l[0]), mul(Yv, l[1])), mul(Z, l[2])), s))


def eyeW(T, Ff, hd, geo, s, side): return gearW(T, Ff, hd, geo, s, (0, side * geo["eyeY"], -geo["eyeZ"]))


def morph(open_, size):   # fishing.hpp morphScale
    st = lambda a, b, f: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, (f - a) / (b - a))))
    g = size * (0.15 + 0.85 * st(0.0, 0.25, open_))
    return ((0.08 + 0.92 * st(0.0, 0.7, open_)) * g, (0.16 + 0.84 * st(0.25, 1.0, open_)) * g, (0.25 + 0.75 * st(0.1, 0.85, open_)) * g)


def net_lines(T, Ff, hd, geo, s, np_, nyaw, npitch, nroll, open_, size):   # fishing.hpp towUpdate, the crane7 block
    NX, NY, NZ = rot_axes(npitch, nyaw, nroll)
    P, Y, R = gear_rot(Ff, hd); GX, GY, GZ = rot_axes(P, Y, R)
    side = 1 if dot(NY, GY) >= 0 else -1
    w = min(1.0, max(0.0, open_ / 0.25)); ws = w * w * (3 - 2 * w)
    S3 = morph(open_, size); out = []
    for i in range(2):
        sg = -1 if i == 0 else 1
        eye = eyeW(T, Ff, hd, geo, s, sg * side)
        ring, board = (0, sg * 6 * size, 0), (DOORS[i][0] * S3[0], DOORS[i][1] * S3[1], DOORS[i][2] * S3[2])
        l = tuple(ring[k] * (1 - ws) + board[k] * ws for k in range(3))
        out.append((eye, add(np_, add(add(mul(NX, l[0]), mul(NY, l[1])), mul(NZ, l[2]))), sg * side))
    return out


def cylinder(a, b, r):   # fishing.hpp cylinder: the wire mesh (1 m along -Z) from a to b
    d = sub(b, a); L = norm(d); dg = 180 / math.pi
    rot = (math.atan2(math.hypot(d[0], d[1]), -d[2]) * dg, math.atan2(d[1], d[0]) * dg, 0)
    return Xf.rot(a, rot[0], rot[1], rot[2], (r / 50, r / 50, L / 100))


def pendulum(st, P, r, pull, h, damp=1.2):   # fishing.hpp pendulum (no easing of the length)
    if st.get("pb") is None:
        st.update(pb=add(P, mul(st["hd"], r)), pv=(0, 0, 0), lastP=P); return
    vP = mul(sub(P, st["lastP"]), 1 / h); n = max(1, math.ceil(h * 120)); hs = h / n; keep = 1 - math.exp(-damp * hs)
    for i in range(n):
        Pi = add(st["lastP"], mul(sub(P, st["lastP"]), (i + 1) / n))
        pv = add(st["pv"], mul(add((0, 0, -981), pull), hs)); pv = add(pv, mul(sub(vP, pv), keep))
        pb = add(st["pb"], mul(pv, hs)); d = sub(pb, Pi); L = norm(d); u = mul(d, 1 / L) if L > 1e-3 else (0, 0, -1)
        pb = add(Pi, mul(u, r)); pv = sub(pv, mul(u, dot(sub(pv, vP), u)))
        st["pb"], st["pv"] = pb, pv
    st["lastP"] = P; d = sub(st["pb"], P); st["hd"] = unit(d)


# ---- the boats (sim_plugin / tow_sim mounts) ----
CASES = {
    "fisher_small": dict(mount=(-305, -50, 98.2), s=1.0, size=2 * 316 / 380, water=-59),
    "trawler_small_x2.5": dict(mount=(-1633, 0, 170.2), s=2.5, size=4.0, water=-12),
    "trawler_big": dict(mount=(-1633, 0, 170.2), s=2.5, size=4.0, water=-12),
}
fails, worst = [], 0.0
def on(name, got, want, ctx):
    global worst
    e = norm(sub(got, want)); worst = max(worst, e)
    if e > TOL: fails.append(f"{ctx}: {name} off by {e:.3f} cm (got {tuple(round(x, 2) for x in got)} want {tuple(round(x, 2) for x in want)})")


def check_cyl(a, b, r, ctx, what):
    C = cylinder(a, b, r)
    on(what + " start", C.world((0, 0, 0)), a, ctx); on(what + " end", C.world((0, 0, -100)), b, ctx)


poses_out, n_checks = [], 0
rng = random.Random(25122026)
for case, cfg in CASES.items():
    for geo_name, geo in (("ring", GEO_NEW), ("old", GEO_OLD)):
        s = cfg["s"]
        for run in range(6):                                                   # six boat motions per case
            st = {"hd": (0, 0, -1)}
            roll_a, pitch_a, heave_a = rng.uniform(2, 22), rng.uniform(1, 10), rng.uniform(10, 120)
            Tr, Tp, yaw_rate = rng.uniform(5, 11), rng.uniform(4, 9), rng.uniform(-6, 6)
            T_END, h = 40.0, 1 / 60
            t = 0.0
            while t < T_END:
                t += h
                yaw = yaw_rate * t + run * 47
                roll = roll_a * math.sin(2 * math.pi * t / Tr); pitch = pitch_a * math.sin(2 * math.pi * t / Tp + 1)
                boat = Xf.rot((t * 300 * math.cos(math.radians(yaw)), t * 300 * math.sin(math.radians(yaw)), heave_a * math.sin(2 * math.pi * t / Tp)), pitch, yaw, roll)
                F = boat.child(cfg["mount"], 0, 0, 0, (s, s, s))               # the crane's frame (its slew's world scale)
                Ff = F.ax[0]
                armK = min(1.0, t / 6)                                         # unfolding over the first 6 s
                phi = tuple(a + (b - a) * smoother(armK) for a, b in zip(P_FOLD, P_TRAWL))
                bf = boat.ax[0]
                psi = math.degrees(math.atan2(dot(bf, F.ax[1]), dot(bf, F.ax[0]))) * smoother(min(1.0, armK * 2))
                S3 = s3_xf(F, phi, psi)
                T = tipW(S3, s)
                open_ = min(1.0, max(0.0, (t - 14) / 9))                       # the net opens from 14 s
                pendulum(st, T, (geo["at"] + geo["eyeZ"]) * s, (0, 0, 0) if open_ <= 0 else mul(sub(add(T, mul(bf, -1500 * cfg["size"])), T), 300 / (1500 * cfg["size"])), h)
                hd = st["hd"]
                ctx = f"{case}/{geo_name}/run{run}/t{t:.2f}"
                # the gear mesh as hangHook places it (location, rotator): its -Z is the line, its eye where the whip ends
                gP, gY, gR = gear_rot(Ff, hd)
                G = Xf.rot(add(T, mul(hd, geo["at"] * s)), gP, gY, gR, (s, s, s))
                if norm(sub(mul(G.ax[2], -1), hd)) > 1e-6: fails.append(f"{ctx}: the gear's -Z is not the line")
                # whip: sheave (S3 mesh) -> the gear's eye (gear mesh origin)
                a_w, b_w = sheaveW(S3, s), gearW(T, Ff, hd, geo, s, (0, 0, 0))
                on("whip start (S3 sheave)", a_w, S3.world(SHEAVE_S3), ctx); on("whip end (gear eye)", b_w, G.world((0, 0, 0)), ctx)
                check_cyl(a_w, b_w, 1.6 * s, ctx, "whip mesh")
                # the bundle / sack hang from the throat: the gear's hook throat
                thr = add(T, mul(hd, geo["throat"] * s))
                if geo is GEO_NEW: on("throat (hook bend)", thr, G.world((0, 0, THROAT_N)), ctx)
                # net lines
                if open_ > 0 or t > 9:
                    npitch, nroll = 20 * math.sin(t * 0.9 + run), 18 * math.sin(t * 1.3 + 2 * run)
                    nyaw = yaw + 8 * math.sin(t * 0.4)
                    if open_ <= 0: np_ = add(T, mul(hd, (geo["at"] + geo["eyeZ"]) * s + 240 * math.sqrt(cfg["size"])))   # the bundle, lowered
                    else: np_ = add(T, add(mul(bf, -1000 * cfg["size"] * open_), (0, 0, -300 - 200 * open_)))
                    lines = net_lines(T, Ff, hd, geo, s, np_, nyaw, npitch, nroll, open_, cfg["size"])
                    NET = Xf.rot(np_, npitch, nyaw, nroll, morph(open_, cfg["size"]))      # the net mesh (actorXf + SetActorScale3D)
                    RIG = Xf.rot(np_, npitch, nyaw, nroll)                                 # the rig (unscaled)
                    w = min(1.0, max(0.0, open_ / 0.25)); ws = w * w * (3 - 2 * w)
                    for i, (eye, end, sd) in enumerate(lines):
                        mesh_eye = G.world((0, sd * (EYE_Y if geo is GEO_NEW else OLD_EYE_Y), EYE_Z if geo is GEO_NEW else -OLD_EYE_Z))
                        on(f"net line {i} start (gear thimble)", eye, mesh_eye, ctx)
                        if ws >= 1: on(f"net line {i} end (otter board)", end, NET.world(DOORS[i]), ctx)
                        elif ws <= 0: on(f"net line {i} end (bundle ring)", end, RIG.world((0, (-1 if i == 0 else 1) * 6 * cfg["size"], 0)), ctx)
                        check_cyl(eye, end, 2.2, ctx, f"net line {i} mesh")
                    # the two lines never cross between the gear and the net: the eye on the -Y side takes door 0
                    e0, e1 = lines[0][0], lines[1][0]
                    if ws >= 1 and dot(sub(e1, e0), RIG.ax[1]) < -1e-6: fails.append(f"{ctx}: the net lines cross")
                n_checks += 1
                if run == 0 and geo is GEO_NEW and any(abs(t - k) < h / 2 for k in (3.0, 7.0, 12.0, 18.0, 30.0)):
                    poses_out.append(dict(case=case, t=round(t, 2), s=s, size=cfg["size"], phi=phi, psi=psi, boat=[boat.loc, boat.ax], F=[F.loc, F.ax],
                                          S3=[S3.loc, S3.ax], hd=hd, gear=[G.loc, G.ax], whip=[a_w, b_w], throat=thr, open=open_,
                                          lines=[[l[0], l[1]] for l in lines] if (open_ > 0 or t > 9) else [],
                                          net=[np_, NET.ax, NET.sc] if (open_ > 0 or t > 9) else None))

print(f"hook_check: {n_checks} frames, {len(CASES)} cases x 2 gears x 6 boat motions, worst end error {worst:.4f} cm")
os.makedirs(os.path.join(HERE, "work", "crane7"), exist_ok=True)
json.dump(poses_out, open(os.path.join(HERE, "work", "crane7", "poses.json"), "w"))
if fails:
    print(f"hook_check FAILED: {len(fails)}"); [print("  " + f) for f in fails[:20]]; sys.exit(1)
print("hook_check OK")
