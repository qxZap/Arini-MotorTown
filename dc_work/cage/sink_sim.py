"""How the plugin lets the rescue cage sink (water_physics.cpp push(), one corner = the whole body, 60 and 25 frames a second), against a car of the same mass.
python sink_sim.py: asserts no bobbing at the surface, over 2.5 m/s down, also loaded and with a swell, and that a winch lifts it out."""
import math, os, re
SRC = open(os.path.dirname(os.path.abspath(__file__)) + "/../../mt_loader/plugins/water_physics.cpp", encoding="utf-8").read()
LIFT, VZ = map(float, re.search(r"OPEN_LIFT = ([\d.]+), OPEN_VZ = ([\d.]+)", SRC).groups()); G, HZ, QUAD = 980.0, 207.0, 0.0015


def run(m, open_, fps=60, wave=0.0, v0=-500.0, secs=20, winch=0.0, z0=250.0):   # z = the middle over the sea, cm
    z, v, soak, out, dt = z0, v0, 0.0, [], 1 / fps; q = QUAD * (1500 / m) ** (1 / 3)
    for i in range(int(secs * fps)):
        s = wave * math.sin(2 * math.pi * i * dt / 6); d = min(1, max(0, (s - (z - HZ)) / (2 * HZ)))
        tf = min(60, max(6, 30 * (1000 / m) ** 0.25)); end = min(0.9, max(0.35, 0.9 - 0.12 * math.log2(m / 1000)))
        lam = LIFT if open_ else (1.05 + (end - 1.05) * soak / tf if soak < tf else end); kz = min(0.8, d * ((VZ if open_ else 2.5) + q * abs(v)) * dt)
        v += (-G + winch * max(0, 120 - v) / 120 * G) * dt; v += G * lam * d * dt - kz * v; z += v * dt; soak += dt * d; out.append((z, v))
    return out


for m in (700, 1340):
    for fps in (60, 25):
        for wave in (0, 200):
            r = run(m, True, fps, wave); assert max(v for z, v in r) <= 0, ("it came back up", m, fps, wave); assert -r[-1][1] > 250, r[-1]
    t = [next(i for i, (z, v) in enumerate(run(m, o, secs=300)) if z < -3000) / 60 for o in (True, False)]; print(f"{m} kg: 30 m down in {t[0]:.0f} s, as a car it took {t[1]:.0f} s; at {-run(m, True)[-1][1] / 100:.1f} m/s")
up = run(1340, True, winch=3.0, z0=-2000, v0=0, secs=40); assert up[-1][0] > 300 and min(b[1] for b in up) > -30; print("a winch lifts it out of the water, loaded: ok")
