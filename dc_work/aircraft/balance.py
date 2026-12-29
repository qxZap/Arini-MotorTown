"""Where each aircraft balances on its wheels (26 Dec 2026, air11). make_config.py takes the nudge and the wheel mounts from here.
Mass model, fitted to the game's own logs (measured centres of 24-26 Dec; an inference, not read from the game):
  total = body mass + KUDA_WHEELS at the four physics wheels + KUDA_HUB near the body's origin. The blueprint's COMNudge moves the body's share only.
Springs: the body rides SPRING - load/K cm over the modelled mount, so the mount sits that much higher than the tyre's centre.
    python dc_work/aircraft/balance.py                  -> table + asserts, writes air11_ini.json
    python dc_work/aircraft/balance.py --apply <ini>    -> sets those keys in an aircraft.ini, every other line kept"""
import json, math, os, sys
import engines
HERE = os.path.dirname(os.path.abspath(__file__))
# SINK: 26-28 Dec all four stood with their origin at -21871 on the airport top (-21869.5), whatever their weight: the mounts go that much lower
SINK = 1.5
KUDA_WHEELS, KUDA_HUB, HUB_X, HUB_Z, SPRING, G, PERSON = 1150.0, 385.0, -7.0, 80.0, 12.0, 9.81, 75.0
# com = the whole aircraft's centre wanted over the wheelbase; com_z = the body's own; share = allowed nose load; rot = the pitch it rotates to on take-off
CRAFT = {"cessna": dict(meta="skylark", sec="Cessna", mass=1200, k=250000, com=59, com_z=130, share=(.08, .15), rot=11, nose_y=13),
         "airliner": dict(meta="starliner", sec="Airliner", mass=14000, k=1500000, com=95, com_z=230, share=(.08, .15), rot=6.5, nose_y=16.5),
         "airfreight": dict(meta="starcargo", sec="Airliner", mass=14000, k=1500000, com=95, com_z=230, share=(.08, .15), rot=6.5, nose_y=16.5),
         "heli_medium": dict(meta="heron", sec="Helicopter", mass=5600, k=900000, com=45, com_z=160, share=(.10, .30), rot=0, nose_y=13)}
HELI_LIFT, HELI_BELLY = 100, 94      # the hidden nose wheel's lift with the gear up / the belly over it (cm)


def solve(c):
    p = CRAFT[c]; m = json.load(open(os.path.join(HERE, "fbx26", p["meta"] + "_meta.json")))
    w = m["wheels"]; xs = sorted({q[0] for q in w}); assert len(xs) == 2, xs
    xm, xn = xs; main = [q for q in w if q[0] == xm]; nose = [q for q in w if q[0] == xn]
    rm, rn = main[0][2], nose[0][2]; ym = sum(abs(q[1]) for q in main) / len(main)
    for q in w: assert any(abs(r[0] - q[0]) + abs(r[1] + q[1]) + abs(r[2] - q[2]) < .1 for r in w), ("no mirror wheel", c, q)
    M = p["mass"] + KUDA_WHEELS + KUDA_HUB
    body_x = (p["com"] * M - KUDA_WHEELS * (xm + xn) / 2 - KUDA_HUB * HUB_X) / p["mass"]
    share = lambda x: (x - xm) / (xn - xm)
    s = share(p["com"]); mount = lambda r, load: round(r + SPRING - SINK - load * G / p["k"] * 100, 1)
    zn, zm = mount(rn, M * s / 2), mount(rm, M * (1 - s) / 2)
    z = (p["mass"] * p["com_z"] + KUDA_WHEELS * (zn + zm) / 2 + KUDA_HUB * HUB_Z) / M
    def pitch(x, M):   # nose up +, deg, with this load
        q = share(x); return math.degrees(math.atan(((zm - rm - SPRING + M * (1 - q) / 2 * G / p["k"] * 100) - (zn - rn - SPRING + M * q / 2 * G / p["k"] * 100)) / (xn - xm)))
    seats = [q[0] for q in m["seats"]]; mt = xm
    loads = {"empty": [], "pilot": seats[:1], "full": seats, "back rows only": seats[:1] + sorted(seats)[:max(1, len(seats) // 3)]}
    out = {}
    for n, who in loads.items():
        M2 = M + PERSON * len(who); x = (M * p["com"] + PERSON * sum(who)) / M2
        out[n] = (share(x), math.degrees(math.atan((x - xm) / z)), pitch(x, M2))
        assert out[n][0] > .04 and out[n][1] > max(8, p["rot"] + 2), ("tips on its tail", c, n, out[n])
        assert abs(out[n][2]) < .7, ("not level", c, n, out[n])
    for i, h in enumerate(m.get("holds", [])):     # cargo, printed for the report. Spread over a hold it must stand and lift; all of it at the back may sit down (heli.hpp tailStand holds the tail)
        (cx, _, _), (lx, _, _) = h["box"]; kg = {"airliner": 2000, "airfreight": 8000, "heli_medium": 2000}[c]
        for n, x0 in (("spread", cx), ("front third", cx + lx * 100 / 3), ("back third", cx - lx * 100 / 3)):
            M2 = M + PERSON + kg; x = (M * p["com"] + PERSON * seats[0] + kg * x0) / M2; t = (share(x), math.degrees(math.atan((x - xm) / z)), pitch(x, M2)); out[f"hold {i + 1} {kg / 1000:g} t {n}"] = t
            if n == "spread" and len(m["holds"]) == 1: assert t[0] > .03 and t[1] > p["rot"], ("a full hold tips it", c, t)
    if len(m.get("holds", [])) > 1:
        M2 = M + PERSON * len(seats) + 4000; x = (M * p["com"] + PERSON * sum(seats) + sum(2000 * h["box"][0][0] for h in m["holds"])) / M2; t = out["full + 2 t each hold"] = (share(x), math.degrees(math.atan((x - xm) / z)), pitch(x, M2)); assert t[0] > .03 and t[1] > p["rot"], (c, t)
    assert p["share"][0] <= s <= p["share"][1], (c, s)
    assert abs(out["empty"][2]) < .05, (c, out["empty"])
    a = m["hull_com"]
    return dict(nudge=f"{body_x - a[0]:.0f}:{-a[1]:.0f}:{p['com_z'] - a[2]:.0f}", mass=p["mass"], loads=out, z=z,
                wheels={"Wheel0": (xn, p["nose_y"], zn, rn), "Wheel1": (xn, -p["nose_y"], zn, rn), "Wheel2": (xm, ym, zm, rm), "Wheel3": (xm, -ym, zm, rm)},
                nav=m["nav"], lift=(zn - SPRING - rn))


def lights(nav):   # 4 cm off the lens, outward (aircraft.ini: x,y,z,kind; 0 red 1 green 2 white 3 beacon 4 strobe)
    off = {"left": (0, -4, 0, 0), "right": (0, 4, 0, 1), "tail": (-4, 0, 0, 2), "beacon": (0, 0, 4, 3)}      # air18: one pulsing red on top, nothing else flashes
    return ";".join(",".join(f"{a + b:.0f}" for a, b in zip(nav[k], o)) + f",{o[3]}" for k, o in off.items() if k in nav)


def apply(path, sets):
    raw = open(path, "rb").read(); enc = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig" if raw[:3] == b"\xef\xbb\xbf" else "utf-8"
    nl = "\r\n" if b"\r" in raw.replace(b"\0", b"") else "\n"
    L = raw.decode(enc).splitlines(); keep = len(L)
    for sec, kv in sets.items():
        i = next(n for n, l in enumerate(L) if l.strip().lower() == f"[{sec.lower()}]")
        for k, v in kv.items():
            j = next((n for n in range(i + 1, len(L)) if L[n].startswith("[") or L[n].split("=")[0].strip().lower() == k.lower()), len(L))
            if j < len(L) and not L[j].startswith("["): L[j] = f"{k}={v}"
            else: L.insert(i + 1, f"{k}={v}")
    assert len(L) >= keep
    tmp = path + ".tmp"; open(tmp, "wb").write((nl.join(L) + nl).encode(enc)); os.replace(tmp, path)
    print("set", sets, "in", path)


def main():
    parts = json.load(open(os.path.join(HERE, "fbx26", "parts.json")))
    piv = [e["pivot_cm"] for e in parts.values()]
    for n, e in parts.items():     # props, gear, gear doors, flaps: every left part has a right one at its mirrored place
        if n.split("_")[-1] in ("L", "L1", "L2", "LA", "LB") and "Rail" not in n and "_Door_" not in n:
            p = e["pivot_cm"]; assert any(abs(p[0] - q[0]) + abs(p[1] + q[1]) + abs(p[2] - q[2]) < .3 for q in piv), ("not mirrored", n, p)
    sets = {}
    for c, p in CRAFT.items():
        r = solve(c); print(c, "nudge", r["nudge"], "centre", p["com"], f"{r['z']:.0f}", "mounts", r["wheels"]["Wheel0"], r["wheels"]["Wheel2"])
        for n, (s, t, a) in r["loads"].items(): print(f"   {n:15} nose {s:5.1%}  tail margin {t:4.1f} deg  attitude {a:+.2f} deg")
        # SetCenterOfMass REPLACES the blueprint's nudge: it must stay off
        sets.setdefault(p["sec"], {}).update({"Lights": lights(r["nav"]), "CenterOfMassX": "1e+09"})
        m = json.load(open(os.path.join(HERE, "fbx26", p["meta"] + "_meta.json")))
        kv = sets[p["sec"]]; NAME = {"F": ("BellyDoorF", "BellyRampF"), "A": ("BellyDoorA", "BellyRampA"), "R": ("CargoDoor", "LoaderRamp"), "Ramp": ("Ramp", "")}; LEVER = {"CargoSwitchF": "BellySwitchF", "CargoSwitchA": "BellySwitchA", "CargoSwitch": "CargoSwitch"}
        for h in m.get("holds", []):       # hold keys MainDoor / LoaderDoor / LoaderFoot, then the same + 2, 3 (one section serves both Starliners: a hold whose door the aircraft lacks is skipped)
            k = sum(q.startswith("MainDoor") for q in kv) + 1; k = "" if k == 1 else str(k); d, l = NAME[h["door"].split("_")[-1]]
            kv.update({"MainDoor" + k: d, "LoaderDoor" + k: l, "LoaderFoot" + k: ",".join(f"{v:.0f}" for v in h["foot"]), "LoaderSwitch" + k: LEVER[h["switch"].split("_")[-1]]})
        kv.update({"FactoryHp": engines.FACTORY[p["sec"]], "LegacyEngine": engines.BASE})
        if m.get("aisle"): kv["Aisle"] = ",".join(f"{v:.0f}" for v in m["aisle"])      # both Starliners share the section: the same walkway
        if c == "heli_medium":
            assert r["lift"] + HELI_LIFT >= HELI_BELLY; sets[p["sec"]]["GearLift"] = HELI_LIFT
    json.dump(sets, open(os.path.join(HERE, "air11_ini.json"), "w"), indent=1); print(json.dumps(sets, indent=1))
    return sets


if __name__ == "__main__":
    sets = main()
    if "--apply" in sys.argv: apply(sys.argv[sys.argv.index("--apply") + 1], sets)
