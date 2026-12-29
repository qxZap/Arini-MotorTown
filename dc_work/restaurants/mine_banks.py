"""mine_banks.py (28 Dec 2026, user at the copper mine: "underside exposed"): one closed earth bank per highland mine, made on the real ground,
in place of the 16 edge pieces that left gaps and hung in the air; spoil heaps and ore rocks sunk until nothing shows under them.
    python dc_work/restaurants/mine_banks.py     -> banks/SM_HL_Bank_*.obj + banks.json, metropolis/level_merge/level_merge_mines.json (NOT applied)
Then (game + editor closed): ue_worker w_import_banks.py, cook_dirs /Game/DC/Highland, level_merge_apply (district Highland), export, build."""
import os; os.environ.setdefault("OMP_NUM_THREADS", "1")
import functools; print = functools.partial(print, flush=True)
from mine_fit import *
H = R + "/dc_work/restaurants/banks/"; TOPIN = 16.2; EDGE = 16.75
def bank(s, top, c):
    """closed solid, cm-free metres round c: lid under the pad, a rounded shoulder, a 1:1.5 slope to 0.8 m under the ground, bottom"""
    G = T0[s]; rng = np.random.default_rng(7); per = []; r = 1.6
    for k in range(4):                                         # a rounded square, about 1.7 m a step
        a = np.radians(90 * k); n, t = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
        for u in np.linspace(-(EDGE - r), EDGE - r, 19): per.append((n * EDGE + t * u, n))
        for f in (30, 60): b = a + np.radians(f); m = np.array([np.cos(b), np.sin(b)]); per.append((n * (EDGE - r) + t * (EDGE - r) + m * r, m))
    N = len(per); L = [];
    for p, m in per:
        q = np.arange(0, 30, .25); g = height(G, np.array(c) + p + m * q[:, None]); f = top + .03 - np.where(q < .8, .25 * q, .2 + (q - .8) / 1.5)
        under = np.nonzero(f < g - .8)[0]; assert len(under), (s, "no foot within 30 m", p); L.append(max(q[under[0]], 1.2))
    L = np.maximum.reduce([np.roll(L, 1) * .8, np.array(L), np.roll(L, -1) * .8]); rowsV = [np.array([np.r_[p * TOPIN / EDGE, top - .05] for p, _ in per])]
    for j, w in enumerate((0, .12, .35, .6, .82, 1.0)):
        x = L * w; z = top + .03 - np.where(x < .8, .25 * x, .2 + (x - .8) / 1.5); V_ = np.array([np.r_[p + m * d, h] for (p, m), d, h in zip(per, x, z)])
        if 1 < j < 5: V_[:, :2] += np.array([m for _, m in per]) * rng.uniform(-.35, .35, N)[:, None]; V_[:, 2] += rng.uniform(-.22, .05, N)
        rowsV.append(V_)
    bot = rowsV[-1].copy(); bot[:, 2] = min(rowsV[-1][:, 2].min(), height(G, np.array(c) + rowsV[-1][:, :2]).min()) - .5; rowsV.append(bot)
    V_ = np.concatenate(rowsV + [np.array([[0, 0, top - .05], [0, 0, bot[0, 2]]])]); F = []; M = len(rowsV)
    for j in range(M - 1):
        for i in range(N): a, b = j * N + i, j * N + (i + 1) % N; F += [(a, a + N, b + N), (a, b + N, b)]
    for i in range(N): F += [(M * N, i, (i + 1) % N), (M * N + 1, (M - 1) * N + (i + 1) % N, (M - 1) * N + i)]
    F = np.array(F); e = Counter(); [e.update([(x[k], x[(k + 1) % 3])]) for x in F.tolist() for k in range(3)]
    assert all(e[(b, a)] == n == 1 for (a, b), n in e.items()), "not closed"; t = V_[F]; vol = np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6; assert vol > 0, vol
    # the bank must not stand over the pad, and its foot is under the ground all round
    foot = rowsV[-2]; assert (height(G, np.array(c) + foot[:, :2]) - foot[:, 2] > .3).all(), (s, "foot shows")
    return V_, F, float(L.max())
def obj(path, V_, F, piv):                                       # meshgen.py's frame: UE (x, y, z) written as (x, -y, z); faces turn with the mirror
    v = (V_ - piv) * 100
    with open(path, "w") as f:
        f.write("o bank\nusemtl dirt\n"); f.writelines("v %.2f %.2f %.2f\n" % (a, -b, z) for a, b, z in v); f.writelines("f %d %d %d\n" % (a + 1, c + 1, b + 1) for a, b, c in F)
def main():
    from mine_see import check, shoot
    plan = {"move": [], "remove": [], "add": []}; info = {}
    for s, c in SITES.items():
        me = [r for r in rows if r["actor_label"].startswith(f"Highland_{s}_")]; before = check(s, me, T0[s])
        if s == "Concentrator": continue
        G = T0[s]; pad = next(r for r in me if r["actor_label"].endswith("_Pad")); top = pad["Z"] / 100; cc = (pad["X"] / 100 + 16.5, pad["Y"] / 100 - 16.5); V_, F, reach = bank(s, top, cc); piv = np.array([0, 0, top])
        n = f"SM_HL_Bank_{s}"; obj(H + n + ".obj", V_, F, piv); q = f"DC/Highland/{n}"; g[q] = (V_ - piv, F[:, ::-1], np.zeros((0, 2), int)); base = {k: pad[k] for k in ("Pitch", "Roll")}
        new = {**base, "Yaw": 0.0, "asset_path": f"/Game/{q}.{n}", "asset_key": n, "actor_label": f"Highland_{s}_Bank", "X": round(cc[0] * 100, 2), "Y": round(cc[1] * 100, 2), "Z": round(top * 100, 2), "ScaleX": 1.0, "ScaleY": 1.0, "ScaleZ": 1.0, "folder": f"Highland/{s}"}
        out = [new]; plan["add"].append(new); info[n] = dict(tris=len(F), reach_m=round(reach, 1), lo=((V_ - piv).min(0) * 100).round(1).tolist(), hi=((V_ - piv).max(0) * 100).round(1).tolist())
        for r in me:
            lab = r["actor_label"]
            if "_Edge_" in lab or "_Corner_" in lab: plan["remove"].append(r); continue
            if "_Spoil_" in lab or "_Ore_" in lab:
                q_ = r["asset_path"][6:].split(".")[0]; v, t, _ = geo(q_); P = xf(r, v); hgt = np.ptp(P[:, 2])
                if "_Spoil_" in lab: gap = xf(r, rim(q_)[0]); d = (gap[:, 2] - height(G, gap)).max() + .08
                else:                                            # a closed rock: its widest outline (where faces turn downward) goes under the ground
                    tr = P[t]; nz = np.cross(tr[:, 1] - tr[:, 0], tr[:, 2] - tr[:, 0]); nz = nz / (np.linalg.norm(nz, axis=1)[:, None] + 1e-12); dn = tr[(nz[:, 2] * -1) < -.35].reshape(-1, 3); d = (np.quantile(dn[:, 2] - height(G, dn), .9) if len(dn) else 0) + .05; d = min(d, .45 * hgt)
                if d > .02:
                    to = {**r, "Z": round(r["Z"] - d * 100, 2)}; plan["move"].append({"from": r, "to": to}); print(f"   {lab[9:]:20} {hgt:.1f} m tall, sunk {d:.2f} m"); r = to
            out.append(r)
        n1 = check(s, out, G)[0]; print(f"{s}: rays that see an underside {before[0]} -> {n1}; bank {info[n]}")
    json.dump(info, open(H + "banks.json", "w"), indent=1)
    json.dump({"_doc": "28 Dec 2026: the three highland mines get one closed bank each instead of the edge pieces; heaps and rocks sunk. Needs /Game/DC/Highland/SM_HL_Bank_* imported first (w_import_banks). NOT APPLIED", "levels": {"Highland": plan}}, open(R + "/dc_work/metropolis/level_merge/level_merge_mines.json", "w"), indent=1)
    print({k: len(v) for k, v in plan.items()})
if __name__ == "__main__": main()
