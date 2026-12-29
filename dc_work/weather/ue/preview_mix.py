"""What the plugin would play, without the game: the lists of thunder_replay.exe mixed with the plugin's volumes, pitch and low pass, one gain.
python preview_mix.py -> Downloads/BT_storm_A/B/C*.mp3 (the game's own rain, wind and engine sounds are not in them)"""
import os, re, subprocess
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter, resample_poly
H = os.path.dirname(os.path.abspath(__file__)) + "/"; T = H + "../snd3/"; OUT = "C:/Users/Milea/Downloads/"; R = 44100; GAIN = 0.62


def snd(n):
    r, x = wavfile.read(H + ("snd/SW_Thunder_" + n[4:] if n.startswith("old_") else "snd2/SW_WX_" + n) + ".wav"); x = x / 32768.0
    if x.ndim == 1: x = np.stack([x, x], 1)
    return x if r == R else resample_poly(x, R // r, 1, axis=0)


C = {k: float(v) for k, v in re.findall(r"(RAINVOL|HOWLVOL) = ([0-9.]+)", open(H + "../../../mt_loader/plugins/storm_thunder.hpp").read())}   # the plugin's own numbers


def strikes(lst, secs):
    y = np.zeros((int(secs * R), 2))
    for l in open(T + lst + ".txt"):
        t, n, v, p, lp = l.split(); x = snd(n); k = np.arange(0, len(x) - 1, float(p)); x = np.stack([np.interp(k, np.arange(len(x)), x[:, c]) for c in (0, 1)], 1) * float(v)
        if float(lp): x = lfilter(*butter(2, float(lp) / (R / 2)), x, axis=0)
        i = int(float(t) * R); m = min(len(x), len(y) - i)
        if m > 0: y[i:i + m] += x[:m]
    return y * GAIN


def loops(secs):   # as ambienceTick: eased over 0.9 s
    a = np.loadtxt(T + "amb.txt"); t = np.arange(int(secs * R)) / R; al = 1 - np.exp(-0.1 / 0.9); r, h = snd("HeavyRain"), snd("Howl"); pos = np.cumsum(np.interp(t, a[:, 0], a[:, 3]))
    rain, howl = (np.interp(t, a[:, 0], lfilter([al], [1, al - 1], a[:, c] * C[g]))[:, None] for c, g in ((1, "RAINVOL"), (2, "HOWLVOL")))
    return r[np.arange(len(t)) % len(r)] * rain * GAIN, np.stack([np.interp(pos % len(h), np.arange(len(h)), h[:, c]) for c in (0, 1)], 1) * howl * GAIN


def dba(x):
    x = x.mean(1); f = np.maximum(np.fft.rfftfreq(len(x), 1 / R), 1e-3) ** 2; w = 1.2589 * 12194 ** 2 * f * f / ((f + 20.6 ** 2) * np.sqrt((f + 107.7 ** 2) * (f + 737.9 ** 2)) * (f + 12194 ** 2)); return np.fft.irfft(np.fft.rfft(x) * w, len(x))


def save(name, y):
    assert abs(y).max() < 0.99, (name, "clips", abs(y).max()); w = T + name + ".wav"; wavfile.write(w, R, (y * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", w, "-b:a", "256k", OUT + name + ".mp3"], check=True); print(f"{name:22s} {len(y) / R:.0f} s  peak {abs(y).max():.2f}  rms {y.std():.3f}")


# his own 100 s in the storm on 29 Dec, from the moment the core reaches him. One gain for all; B and C are A's own parts, louder so they can be judged
S0, S1 = 8, 100; th = strikes("after", S1); rain, wind = loops(S1); bed = rain + wind; a, b = dba(th), dba(bed); L = lambda y, s, e: 20 * np.log10(y[int(s * R):int(e * R)].std() + 1e-9)
ev = sorted((float(l.split()[0]), l.split()[1]) for l in open(T + "after.txt") if not l.startswith("Roll") and l.split()[1][:4] != "Roll"); over = {"Near": [], "Mid": [], "Far": []}
for t, n in ev:
    if 26 < t < S1 - 2: over[n.rstrip("12345")].append(L(a, t, t + 1.5) - L(b, t, t + 1.5))
print("strikes over rain + wind, dB(A):", {k: np.round(v).astype(int).tolist() for k, v in over.items()}, "| a strike every %.1f s" % ((ev[-1][0] - ev[0][0]) / (len(ev) - 1)), "| rain %.0f wind %.0f dB(A)" % (L(dba(rain), 40, 90), L(dba(wind), 40, 90)))
assert min(over["Near"]) >= 8, "near strikes must stand clear"
cut = lambda y, s=S0: y[s * R:] * np.minimum(1, np.minimum(np.arange(len(y) - s * R), np.arange(len(y) - s * R)[::-1]) / (0.3 * R))[:, None]
up = 0.5 / max(abs(rain).max(), abs(wind).max())
save("BT_storm_A_full", cut(th + bed)); save("BT_storm_B_rain_only", cut(rain * up, 20)); save("BT_storm_C_wind_only", cut(wind * up, 20)); print("B and C are %.0f dB louder than in A" % (20 * np.log10(up)))
