"""Storm sounds, all synthesized (29 Dec 2026): 16 thunder recordings + 2 loops -> snd2/*.wav (stereo; near/roll 44.1 kHz, the dull ones 22 kHz).
Thunder = physics: a crooked channel with branches; every few metres of it sends an N-shaped shock wave that arrives after its own way to the ear, and air
eats the high notes with distance. Close by the nearest metres arrive together (the crack), the rest rolls in for 10-20 s. The old set (thunder.py) had
92 % of its energy under 100 Hz: no crack, and nearly nothing on small speakers, so every one here is checked for that."""
import os, sys, numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
from scipy.io import wavfile
SR = 44100; H = os.path.dirname(os.path.abspath(__file__)) + "/snd2/"
bw = lambda n, f, k, x: sosfilt(butter(n, f, k, fs=SR, output="sos"), x)
def path(r, p, d, L, step, bend):   # a crooked line: small kinks on big bends
    n = int(L / step); k = np.cumsum(r.normal(0, bend, (n, 3)), 0) * 0.12 + r.normal(0, bend, (n, 3)) + r.normal(0, bend * 1.4, (n // 12 + 1, 3)).repeat(12, 0)[:n]
    v = d + k - k.mean(0) * 0.7; v /= np.linalg.norm(v, axis=1)[:, None]; return p + np.cumsum(v * step, 0), v
def thunder(seed, dist, secs, top, sizzle=False, boom=0.0, start=0.03):
    r = np.random.default_rng(seed); n = int(SR * secs); up = np.array([0, 0, 1.0]); q = r.normal(0, 1, 3) * [1, 1, 0]; q /= np.linalg.norm(q)
    P, V = path(r, np.array([dist, 0, 0.0]), up, 2200, 4, 0.5); C = [(P, V, 1.0)]
    for g in (1.0, 0.8, 0.6): w = r.normal(0, 1, 3) * [1, 1, 0]; w = w / np.linalg.norm(w) + [0.7, 0, 0.05]; C.append((*path(r, P[-r.integers(1, 200)], w / np.linalg.norm(w), r.uniform(0.5, 1) * max(1500, (secs - 3) * 343), 7, 0.45), g))   # on through the cloud, away from you: the long roll
    for _ in range(r.integers(4, 9)): i = r.integers(60, len(P) - 60); b = r.normal(0, 1, 3) * [1, 1, 0.3] - 0.5 * up; C.append((*path(r, P[i], b / np.linalg.norm(b), r.uniform(150, 900), 5, 0.6), r.uniform(0.25, 0.55)))
    t, a, D = [], [], []
    for p, v, g in C:
        d = np.linalg.norm(p, axis=1); side = np.sqrt(np.clip(1 - (np.sum(p * v, 1) / d) ** 2, 0, 1)); t.append(d / 343); D.append(d)      # a piece sounds loudest square to itself
        a.append(g * (0.15 + side ** 2) * r.gamma(0.6, 1.5, len(d)) / d ** 0.75 * np.interp(np.arange(len(d)), np.arange(len(d) // 40 + 2) * 40, r.gamma(1.1, 1, len(d) // 40 + 2)))
    t, a, D = map(np.concatenate, (t, a, D)); t = t - t.min() + start; a /= a.max(); out = np.zeros((2, n)); d0 = D.min()
    for lo, hi in zip(*(lambda e: (e[:-1], e[1:]))(d0 * np.array([0.99, 1.15, 1.5, 2.2, 4, 8, 1e4]))):                                          # by distance: the farther, the duller
        m = (D >= lo) & (D < hi); f = min(top, 6500 * (300 / max(D[m].mean() if m.any() else hi, 60)) ** 0.75)
        for w in (0.0025, 0.006, 0.014, 0.030):
            s = m & (r.random(len(t)) < 0.6); x = np.zeros((2, n)); i = (t[s] * SR).astype(int); ok = i < n - 4000
            for c in (0, 1): np.add.at(x[c], i[ok] + r.integers(0, 14, ok.sum()), a[s][ok] * r.choice([-0.35, 1], ok.sum(), p=[0.25, 0.75]) * (0.7 + 0.6 * r.random(ok.sum())) * (0.03 / w) ** 0.25)
            k = int(SR * w); out += bw(2, f, "low", fftconvolve(x, np.linspace(1, -1, k)[None], axes=1)[:, :n])
    e = np.arange(int(SR * 3.5)) / SR; tail = np.stack([r.normal(0, 1, len(e)) for _ in "LR"]) * np.exp(-e / 0.9) * (1 - np.exp(-e / 0.05)); tail = bw(1, min(top, 900), "low", tail); tail /= np.sqrt((tail ** 2).sum(1))[:, None]
    out += 0.9 * fftconvolve(out, tail, axes=1)[:, :n]                                                                  # hills, sea and cloud base throw it back
    T = np.arange(n) / SR; e = np.sqrt(np.clip(fftconvolve((out ** 2).mean(0), np.ones(SR // 2) / (SR // 2), "same"), 0, None)) + 1e-9; pk = e[: int(SR * 2)].max()
    want = 0.34 * np.exp(-np.clip(T - start, 0, None) / (secs * 0.36)) * slow(r, n, 1.3, 0.35, 1.25) * slow(r, n, 0.45, 0.7, 1.15); out *= (want / pk) * (pk / e) ** 0.8            # the roll swells and sinks but lasts; what the channel does shows through
    if boom:   # the pressure hit in the chest: a falling tone under the crack, with a rough body so small speakers carry it
        u = np.clip(T - start, 0, None); f = 34 + 60 * np.exp(-u / 0.10); b = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-u / 0.55) * (T >= start); body = bw(2, [70, 420], "band", r.normal(0, 1, n)) * np.exp(-u / 0.35) * (T >= start)
        out += boom * (0.55 * np.tanh(1.8 * b) + 0.5 * body / np.percentile(abs(body), 99.5))
    if sizzle:   # the leader's tearing, then the snap: only within a few hundred metres
        s = int(start * SR); g = np.zeros(n); rate = np.clip((T - 0.0) / start, 0, 1) ** 3 * 0.10; g[:s] = (r.random(s) < rate[:s]) * r.normal(0, 1, s); tear = bw(2, 1500, "high", g); tear /= abs(tear).max() + 1e-9
        k = np.clip(T - start, 0, None); snap = (r.normal(0, 1, (2, n)) * (np.exp(-k / 0.014) + 0.50 * np.exp(-k / 0.10) * (0.3 + (r.random(n) < 0.2))) * (T >= start)); snap = bw(1, 700, "high", snap); snap /= np.percentile(abs(snap[:, s:s + 900]), 99)
        out += 0.3 * tear + 0.95 * snap
        for c in range(r.integers(2, 5)): j = s + int(SR * r.uniform(0.06, 0.55)); L = int(SR * 0.16); out[:, j:j + L] += r.uniform(0.3, 0.75) * bw(1, 500, "high", r.normal(0, 1, (2, L))) * np.exp(-np.arange(L) / SR / r.uniform(0.012, 0.035)) * 0.5   # it cracks more than once
    return out
def finish(name, x, rate, drive, fade=2.5, attack=0.0, loud=None):
    if fade > 1: k = np.nonzero(abs(x).max(0) > 0.006)[0][-1]; x = x[:, :k + 1]
    circ = name in ("Howl", "HeavyRain")
    if circ: x = np.concatenate([x, x, x], 1)
    n = x.shape[1]; T = np.arange(n) / SR; x = bw(2, 28, "high", x); x = np.tanh(drive * x) / np.tanh(drive); x *= np.clip((n / SR - T) / fade, 0, 1) ** 1.5
    if attack: x *= np.clip(T / attack, 0, 1) ** 1.5
    if rate != SR: x = resample_poly(x, 1, SR // rate, axis=1)
    if circ: x = x[:, x.shape[1] // 3: x.shape[1] // 3 * 2]; j = abs(x[:, 0] - x[:, -1]).max(); assert j < 6 * abs(np.diff(x, axis=1)).std(), 'seam'
    x *= 0.95 / abs(x).max(); f = np.fft.rfftfreq(x.shape[1], 1 / rate); p = (abs(np.fft.rfft(x)) ** 2).sum(0); band = lambda a, b: 100 * p[(f >= a) & (f < b)].sum() / p.sum()
    assert np.isfinite(x).all() and (name[:2] in ("He", "Ho") or abs(x[:, -20:]).max() < 0.01); assert band(100, 20000) > 25, (name, band(100, 20000))          # audible on small speakers
    wavfile.write(H + f"SW_WX_{name}.wav", rate, (x.T * 32767).astype(np.int16)); print(f"{name:10s} {x.shape[1] / rate:5.1f} s  <100 Hz {band(0, 100):3.0f} %  100-300 {band(100, 300):3.0f} %  300-1k {band(300, 1000):3.0f} %  >1k {band(1000, 2e4):4.1f} %  rms first second {np.sqrt((x[:, :rate] ** 2).mean()):.2f} all {x.std():.2f}")
def slow(r, n, T, lo, hi):   # a smooth wander between lo and hi, one bend per T s
    m = int(n / SR / T) + 4; k = r.random(m); q = np.arange(n) / SR / T; i = q.astype(int); u = q - i; u = u * u * (3 - 2 * u); return lo + (hi - lo) * (k[i] * (1 - u) + k[i + 1] * u)
# the two loops are made as circles (everything in whole turns per LOOP seconds), so there is no seam to hear. First version, thrown out by the user on
# 29 Dec: rain with 91 % of its energy over 1 kHz (hiss) and a wind with three whistling tones, both nearly as loud as a strike.
LOOP = 60
def noise(r, n, shape): f = np.fft.rfftfreq(n, 1 / SR); y = np.fft.irfft(np.fft.rfft(r.normal(0, 1, n)) * shape(np.maximum(f, 1)), n); return y / y.std()
def drift(r, n, lo, hi, a, b):   # a slow circular wander between lo and hi, a..b turns per loop
    q = np.arange(n) / n * 2 * np.pi; y = sum(np.sin(k * q + r.uniform(0, 6.283)) * r.uniform(0.5, 1) for k in range(a, b)); y = (y - y.min()) / (y.max() - y.min()); return lo + (hi - lo) * y
def bandg(lo, hi): return lambda f: 1 / np.sqrt((1 + (lo / f) ** 4) * (1 + (f / hi) ** 4))
def howl():   # wind over an open deck: only broad, soft bands; gusts of 5 to 15 s open the higher one. No tone, no whistle
    r = np.random.default_rng(77); n = LOOP * SR; g = drift(r, n, 0, 1, 4, 12); out = []
    for c in (0, 1): q = 0.8 * g + 0.2 * drift(r, n, 0, 1, 6, 16); out.append(0.55 * noise(r, n, bandg(45, 150)) * (0.7 + 0.3 * q) + 0.75 * noise(r, n, bandg(130, 380)) * (0.35 + 0.65 * q) + 0.38 * noise(r, n, bandg(320, 850)) * q ** 2)
    return np.array(out)
def rain():   # a downpour on deck and sea: a dark, wide rush (less and less with height), and many soft single drops inside it
    r = np.random.default_rng(78); n = LOOP * SR; out = []; sw = drift(r, n, 0.86, 1, 3, 8)
    for c in (0, 1):
        x = noise(r, n, lambda f: f ** -0.55 / np.sqrt((1 + (170 / f) ** 4) * (1 + (f / 2600) ** 2) * (1 + (f / 7500) ** 4)))
        for rate, lo, hi, amp, ms in ((1500, 900, 4500, 0.30, 2.0), (220, 400, 2000, 0.30, 5)):
            k = np.zeros(n); m = int(SR * ms * 5 / 1000); k[:m] = np.exp(-np.arange(m) / SR * 1000 / ms) * r.normal(0, 1, m); d = (r.random(n) < rate / SR) * r.gamma(2, 0.5, n) * r.choice([-1, 1], n)
            y = np.fft.irfft(np.fft.rfft(d) * np.fft.rfft(k) * bandg(lo, hi)(np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)), n); x += amp * y / y.std()
        out.append(x * sw)
    return np.array(out)
if __name__ == "__main__":
    os.makedirs(H, exist_ok=True)
    if "loops" in sys.argv: finish("Howl", howl() / 6, 22050, 0.3, 1e-9); finish("HeavyRain", rain() / 6, SR, 0.3, 1e-9); sys.exit()   # the strikes are approved: leave them
    for i, (d, s, st) in enumerate(((60, 19, 0.16), (130, 24, 0.12), (220, 21, 0.09), (340, 26, 0.03), (90, 17, 0.2))): finish(f"Near{i + 1}", thunder(100 + i, d, s, 15000, d < 300, 1.0 if d < 300 else 0.75, st), SR, 1.15)
    for i, (d, s) in enumerate(((1300, 21), (1900, 26), (2500, 24), (1600, 29))): finish(f"Mid{i + 1}", thunder(200 + i, d, s, 2200, False, 0.45, 0.05), 22050, 1.3, attack=0.02)
    for i, (d, s) in enumerate(((5200, 19), (6500, 25), (8000, 22), (7000, 29))): finish(f"Far{i + 1}", thunder(300 + i, d, s, 480), 22050, 1.5, 4, 0.9)
    for i, (d, s) in enumerate(((1500, 20), (2600, 27), (3400, 34))): finish(f"Roll{i + 1}", thunder(400 + i, d, s, 900), 22050, 1.4, 5, 1.2)
    finish("Howl", howl() / 6, 22050, 0.3, 1e-9); finish("HeavyRain", rain() / 6, SR, 0.3, 1e-9)
