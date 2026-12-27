"""Thunder: every bend of a long lightning channel sends an N-shaped shock wave; they arrive spread over seconds, and air eats the
high notes with distance. near (0.3 km), mid (2 km), far (6 km), 44.1 kHz mono -> snd/."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
from scipy.io import wavfile
SR = 44100
def make(name, dist, secs, seed, cut, crack):
    r = np.random.default_rng(seed); n = int(SR * secs); x = np.zeros(n)
    h = np.linspace(0, 4500, 900); lat = np.cumsum(r.normal(0, 28, 900)); lat -= lat[0]            # the channel, up and sideways
    lat[h > 700] += (h[h > 700] - 700) * 0.9 * r.choice([-1, 1])
    d = np.hypot(np.hypot(dist + lat, np.cumsum(r.normal(0, 28, 900))), h); t = (d - d.min()) / 343 + 0.02
    a = (d.min() / d) ** 1.1 * r.gamma(0.45, 1.6, 900)
    for ti, ai in zip(t, a):
        w = int(SR * r.uniform(0.004, 0.022)); i = int(ti * SR)
        if i + w < n: x[i:i + w] += ai * np.linspace(1, -1, w) * r.choice([-1, 1], p=[0.15, 0.85])
    air = np.exp(-np.linspace(0, 5, int(SR * 2.2))) * r.normal(0, 1, int(SR * 2.2)); air[0] = 14   # hills and sea throw it back
    x = 0.75 * x + 0.05 * fftconvolve(x, air)[:n]
    x = sosfilt(butter(2, cut, "low", fs=SR, output="sos"), x)
    lo = sosfilt(butter(2, [22, 95], "band", fs=SR, output="sos"), x); x = x + 1.6 * lo
    if crack:   # the tearing sound right before a close hit
        k = int(SR * 0.35); e = np.exp(-np.linspace(0, 6, k)) * (r.random(k) < 0.02) * r.normal(0, 1, k)
        x[:k] += 0.5 * abs(x).max() * sosfilt(butter(2, 1800, "high", fs=SR, output="sos"), e) * 3
    env = np.minimum(1, np.arange(n)[::-1] / (SR * 1.5)) * (1 if crack else np.minimum(1, np.arange(n) / (SR * (0.15 if dist < 4000 else 0.8))))
    x *= env; x = np.tanh(1.6 * x / np.percentile(abs(x), 99.7)); x *= 0.92 / abs(x).max()
    assert np.isfinite(x).all() and abs(x[-50:]).max() < 0.01 and x.std() > 0.03
    wavfile.write(f"snd/{name}.wav", SR, (x * 32767).astype(np.int16)); print(name, secs, "s rms", round(float(x.std()), 3))
make("SW_Thunder_Near", 300, 11, 5, 5200, True); make("SW_Thunder_Mid", 2000, 13, 9, 900, False); make("SW_Thunder_Far", 6000, 14, 12, 220, False)
