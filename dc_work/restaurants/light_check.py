"""Offline check of the restaurants' lights (29 Dec 2026), before and after: lux inside and outside, and a small ray-traced picture. UE 5.5's own falloff, the lamps' shadows, the eye's night floor
(EV -1, Crisp Sky). No bounce light, so a real room is a little softer.   python light_check.py  -> ren/lights_before_after.png"""
import os, re
import numpy as np
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); P = H + "/../../mt_loader/plugins/"
L = [tuple(map(float, m)) for m in re.findall(r"\{(-?\d+), (-?\d+), (\d+), ([01])\}", re.search(r"kLamps.*", open(P + "rest_places.inc").read())[0])]
K = {k: float(v) for k, v in re.findall(r"(k(?:Spot|Fill|Lamp|Sign)\w+) = ([\d.]+)f?", open(P + "restaurants.cpp", encoding="utf8").read())}
NEW = [dict(p=np.array(l[:3]) / 100, i=K["kSpotCd"] if l[3] else K["kFillLux"], r=(K["kSpotReach"] if l[3] else K["kFillReach"]) / 100, spot=bool(l[3])) for l in L]
OLD = [dict(p=np.array(p), i=1000., r=10., spot=None) for p in ((2.6, -3, 3.5), (2.6, 3, 3.5), (8.4, -3, 3.5), (8.4, 3, 3.5))]   # spot None: a round light, no shadow
RED, CREAM, DARK, WOOD, GREY, FL = (.45, .05, .06), (.75, .70, .58), (.05, .05, .07), (.3, .18, .09), (.35, .35, .36), (.45, .42, .37)
B = [((-60, -60, -1), (60, 60, -.13), (.25, .25, .25), 0), ((-.3, -6.3, -.2), (12.4, 6.3, 0), FL, 0), ((0, -6, 0), (.24, 6, 4.8), CREAM, 0), ((0, -6, 0), (11.2, -5.76, 4.8), CREAM, 0), ((0, 5.76, 0), (11.2, 6, 4.8), CREAM, 0), ((0, -6, 3.9), (11.2, 6, 4.2), CREAM, 0),
     ((5.3, -3.8, 0), (6, 5.76, 1.05), RED, 0), ((5.25, -3.8, 1.05), (6.05, 5.76, 1.1), WOOD, 0), ((.3, -4, 0), (1.3, 4, .95), GREY, 0), ((11.2, -5.95, 3.1), (12.6, 5.9, 3.15), RED, 0), ((11.18, -4.9, 3.62), (11.34, 4.9, 4.62), DARK, 0), ((11.3, -3.5, 3.9), (11.36, 3.5, 4.3), (.9, .85, .7), 2)]
xs = [-6, -5.2, -3, -2.3, -.1, .5, 2.7, 2.9, 5.1, 6]   # the front, y in game terms: door -2.3..-.1, windows on both sides
for a, b in zip(xs[::2], xs[1::2]): B.append(((10.96, a, 0), (11.2, b, 4.8), RED, 0))
for a, b, lo in ((-5.2, -3, .7), (.5, 2.7, .7), (2.9, 5.1, .7), (-2.3, -.1, 0)): B += [((10.96, a, 2.75), (11.2, b, 4.8), RED, 0)] + ([((10.96, a, 0), (11.2, b, lo), RED, 0)] if lo else [])
for y in (-3.35, 0, 3.35): B.append(((5.6, y - 1.5, 2.62), (5.68, y + 1.5, 3.42), DARK, 0))
for x in (2.6, 7.2, 9.6):
    for y in (-3.6, 0, 3.6): B.append(((x - .07, y - .8, 3.8), (x + .07, y + .8, 3.9), (1, .9, .7), 1))
LO, HI = np.array([b[0] for b in B], float), np.array([b[1] for b in B], float); COL = np.array([b[2] for b in B]); GL = np.array([b[3] for b in B])


def hit(o, d):
    best = np.full(len(o), 1e9); ix = np.full(len(o), -1); n = np.zeros_like(o); d = np.where(abs(d) < 1e-9, 1e-9, d)
    for k in range(len(B)):
        a, b = (LO[k] - o) / d, (HI[k] - o) / d; t0, t1 = np.minimum(a, b), np.maximum(a, b); t = t0.max(1); ok = (t < t1.min(1)) & (t > 1e-4) & (t < best); ax = t0.argmax(1)
        best[ok] = t[ok]; ix[ok] = k; n[ok] = 0; r = np.where(ok)[0]; n[r, ax[r]] = -np.sign(d[r, ax[r]])
    return best, ix, n


def lux(p, n, lights):
    e = np.zeros(len(p))
    for l in lights:
        v = l["p"] - p; d2 = (v ** 2).sum(1); D = np.sqrt(d2); u = v / D[:, None]; c = np.clip((u * n).sum(1), 0, 1); s = d2 / l["r"] ** 2
        if l["spot"] is False: e += l["i"] * np.clip(1 - s, 0, 1) * c; continue
        f = np.clip(1 - s ** 2, 0, 1) ** 2 / (d2 + 1e-4) * l["i"] * c
        if l["spot"]:
            co, ci = np.cos(np.radians([80, 65])); f *= np.clip((u[:, 2] - co) / (ci - co), 0, 1) ** 2; r = np.where(f > 0)[0]
            if len(r): t, _, _ = hit(p[r] + n[r] * .01, u[r]); f[r[t < D[r] - .02]] = 0
        e += f
    return e


def at(name, pts, n=(0, 0, 1)):
    p = np.array(pts, float); q = np.tile(np.array(n, float), (len(p), 1)); a, b = lux(p, q, OLD), lux(p, q, NEW); print(f"{name:34s} before {a.mean():8.2f} (max {a.max():8.1f})   after {b.mean():6.3f} (max {b.max():6.3f}) lux"); return b


g = lambda x0, x1, y0, y1, z: [(x, y, z) for x in np.arange(x0, x1, .4) for y in np.arange(y0, y1, .4)]
hall = at("floor of the hall", g(6.5, 10.8, -5.6, 5.6, .01)); at("counter top", g(5.4, 5.9, -3.6, 5.6, 1.101)); at("kitchen floor", g(1.6, 5, -5.6, 5.6, .01)); at("ceiling", g(.5, 10.8, -5.6, 5.6, 3.899), (0, 0, -1))
side = at("ground behind the closed walls", g(-6, -.4, -6, 6, -.12) + g(0, 11, 6.4, 12, -.12) + g(0, 11, -12, -6.4, -.12)); front = at("pavement in front (window, door)", g(12.6, 20, -6, 6, -.12))
assert side.max() < .03 and front.mean() < .1 * hall.mean() and .5 < hall.mean() < 4, "leaks or wrong level"


def shot(cam, to, lights, day, glow, w=560, h=330, fov=75):
    cam = np.array(cam, float); f = np.array(to, float) - cam; f /= np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); t = np.tan(np.radians(fov / 2)); X, Y = np.meshgrid(np.linspace(t, -t, w), np.linspace(t * h / w, -t * h / w, h))
    d = (f + X[..., None] * r + Y[..., None] * u).reshape(-1, 3); d /= np.linalg.norm(d, axis=1)[:, None]; o = np.tile(cam, (len(d), 1)); T, k, n = hit(o, d); p = o + d * T[:, None]; ok = k >= 0
    sun = np.array((.35, .45, .8)); sun /= np.linalg.norm(sun); inside = (p[:, 0] > .2) & (p[:, 0] < 11) & (abs(p[:, 1]) < 5.8) & (p[:, 2] < 3.95) & (p[:, 2] > -.05); amb = np.where(inside, 1500, 6000) if day else np.where(inside, .01, .05)
    e = np.zeros(len(p)); e[ok] = lux(p[ok] + n[ok] * .003, n[ok], lights); c = np.where(n[:, 2:] != 0, 1, .8) * COL[k] / np.pi; warm = np.array((1, .78, .55)); s = np.zeros(len(p))
    if day: s = 30000 * np.clip((n * sun).sum(1), 0, 1); ss, _, _ = hit(p + n * .01, np.tile(sun, (len(p), 1))); s[ss < 1e8] = 0
    I = c * (e[:, None] * warm + (amb + s)[:, None] * np.array((.9, .95, 1))); I += np.array((0, *glow))[GL[k]][:, None] * np.array((1, .9, .72)); I[~ok] = np.array((2500, 4000, 7000)) if day else np.array((.004, .006, .012))
    lum = I @ (.21, .72, .07); ex = min(1 / 1.2 / .5, .18 / np.exp(np.log(np.sort(lum)[len(lum) // 10: -len(lum) // 10] + 1e-6).mean()))   # the eye: middle grey, never lower than its night floor
    I = I.reshape(h, w, 3) * ex; over = np.clip(I - 1, 0, 30); gl = np.zeros_like(I)                                                         # the glare of what is over white
    for q in (4, 16, 48): kern = np.exp(-np.linspace(-2, 2, 2 * q + 1) ** 2); kern /= kern.sum(); a = np.apply_along_axis(np.convolve, 0, over, kern, "same"); gl += np.apply_along_axis(np.convolve, 1, a, kern, "same") * .05
    I += gl; I = I * (2.51 * I + .03) / (I * (2.43 * I + .59) + .14); return Image.fromarray((np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))


V = (("Street, night", (23, -4, 1.8), (11, 0, 2.0), 0), ("Inside, night", (10.6, -5.2, 2.3), (2, 2.6, 1.6), 0), ("Street, noon", (23, -4, 1.8), (11, 0, 2.0), 1)); im = Image.new("RGB", (560 * 3 + 20, 330 * 2 + 70), (24, 24, 28)); dr = ImageDraw.Draw(im)
for j, (nm, lights, gl) in enumerate((("BEFORE: 4 round lights, 1000 cd, 10 m, no shadows; tubes 9, letters 5", OLD, (9, 5)), ("AFTER: 4 spots 20 cd with shadows + 1 fill; tubes 1, letters 0.6", NEW, (K["kLampGlow"], K["kSignGlow"])))):
    for i, (t, a, b, day) in enumerate(V): im.paste(shot(a, b, lights, day, gl), (i * 570, 30 + j * 365)); dr.text((i * 570 + 6, 12 + j * 365), t + ("   " + nm if i == 0 else ""), (235, 235, 235))
im.save(H + "/ren/lights_before_after.png"); print("ok")
