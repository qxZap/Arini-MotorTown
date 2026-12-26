"""Self-check for fishing.hpp pendulum() (24 Dec 2026, crane2): the same integration, in Python.
  python pendulum_check.py   -> asserts: a swing started 30 deg off settles under 2 deg in 6 s; a pivot rolling +-1 m at
  0.15 Hz keeps the bob swinging but bounded (no runaway); a length change is followed without a jump.
Keep in step with fishing.hpp pendulum() (damping kPendDamp, 120 substeps a second, rope = no radial speed)."""
import math

G = (0.0, 0.0, -981.0)
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, k): return (a[0] * k, a[1] * k, a[2] * k)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

class P:
    def __init__(s, pivot, r, ang, damp=1.2):
        s.pb = (r * math.sin(ang), 0, -r * math.cos(ang)); s.pb = add(pivot, s.pb)
        s.pv = (0, 0, 0); s.last = pivot; s.pr = r; s.damp = damp
    def step(s, piv, r, h, ease=False):
        if ease: v = max(600.0, abs(r - s.pr) / 1.5) * h; s.pr += max(-v, min(v, r - s.pr))
        else: s.pr = r
        vP = mul(sub(piv, s.last), 1 / h)
        n = max(1, math.ceil(h * 120)); hs = h / n; keep = 1 - math.exp(-s.damp * hs)
        for i in range(n):
            Pi = add(s.last, mul(sub(piv, s.last), (i + 1) / n))
            s.pv = add(s.pv, mul(G, hs))
            s.pv = add(s.pv, mul(sub(vP, s.pv), keep))
            s.pb = add(s.pb, mul(s.pv, hs))
            d = sub(s.pb, Pi); L = math.sqrt(dot(d, d)); u = mul(d, 1 / L) if L > 1e-3 else (0, 0, -1)
            s.pb = add(Pi, mul(u, s.pr))
            s.pv = add(s.pv, mul(u, -dot(sub(s.pv, vP), u)))
        s.last = piv
    def angle(s, piv):
        d = sub(s.pb, piv); return math.degrees(math.atan2(math.hypot(d[0], d[1]), -d[2]))

def main():
    h = 1 / 60
    p = P((0, 0, 0), 342, math.radians(30))                       # the big crane's hook: kShackle x 2.5
    for k in range(int(6 / h)): p.step((0, 0, 0), 342, h)
    a = p.angle((0, 0, 0)); assert a < 2.0, f"not settled: {a:.2f} deg after 6 s"
    q = P((0, 0, 0), 1200, 0)                                      # a 12 m bundle under a rolling deck
    worst = 0
    for k in range(int(60 / h)):
        t = k * h; piv = (100 * math.sin(2 * math.pi * 0.15 * t), 0, 0)
        q.step(piv, 1200, h); worst = max(worst, q.angle(piv))
    assert 0.5 < worst < 25, f"rolling response {worst:.1f} deg"
    r = P((0, 0, 0), 342, 0)                                       # lengthening at the lever's pace: no jump
    prev = r.pb
    for k in range(int(3 / h)):
        r.step((0, 0, 0), 342 + 1200 * min(1, k * h / 3), h, ease=True)
        d = sub(r.pb, prev); assert math.sqrt(dot(d, d)) < 30, "the bob jumped"; prev = r.pb
    print(f"pendulum_check OK: settled to {a:.2f} deg in 6 s, rolling deck swing {worst:.1f} deg max")

if __name__ == "__main__":
    main()
