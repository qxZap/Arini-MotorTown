"""Roots-blower whine, synthesized: pure partials, no noise, a seamless 1 s loop at 96 kHz.

Every frequency is a whole number of Hz, so each one completes whole cycles in the 1 s clip
and the loop point is click-free by construction. The game pitches it with boost/RPM.
"""
import math
import struct
import sys
import wave

RATE, SECONDS = 96000, 1
F0 = 600          # lobe-passing tone: a 3-lobe twin-rotor blower gives 6 pulses per rotor turn
ROTOR = F0 // 6   # 100 Hz rotor rate, a gentle amplitude flutter
GEAR = 1350       # timing-gear whine sitting above the lobe tone
PARTIALS = [(1, 1.0), (2, 0.45), (3, 0.28), (4, 0.12), (6, 0.07), (8, 0.03)]


def sample(t):
    tone = sum(a * math.sin(2 * math.pi * F0 * k * t) for k, a in PARTIALS)
    tone *= 1 + 0.12 * math.sin(2 * math.pi * ROTOR * t)
    return tone + 0.18 * math.sin(2 * math.pi * GEAR * t)


def render():
    xs = [sample(i / RATE) for i in range(RATE * SECONDS)]
    peak = max(abs(x) for x in xs)
    return [x / peak * 0.7 for x in xs]  # -3 dBFS


def main(out):
    xs = render()
    # loop check: the sample after the last must be the first one again
    assert abs(sample(RATE * SECONDS / RATE) / max(abs(x) for x in xs) * 0.7 - xs[0]) < 1e-6
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(round(x * 32767))) for x in xs))
    print("wrote", out, len(xs), "samples")


if __name__ == "__main__":
    main(sys.argv[1])
