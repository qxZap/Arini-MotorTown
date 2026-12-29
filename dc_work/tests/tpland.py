"""tpland.py [rounds]: in the open session, the players' chat #tp to the sheet's land spots: does he stand on the ground or fall through it?"""
import sys; n = int(sys.argv[1]) if len(sys.argv) > 1 else 2; sys.argv = ["sess.py", "plan"]
import time, sess as S
S.LOG = open(S.OUT + r"\tpland.txt", "a", encoding="utf8")
T = [("stinger", 35259, -160488, -21800), ("dealer", -76600, 149500, -20750), ("airport", -1860000, -1586000, -21600), ("dasa", -812030, 1199708, -21800), ("wok", -2114365, -1273241, -21757), ("shops", -2336690, -1485900, -21700), ("arini", -1253603, 415248, -5460)]
bad = 0
for r in range(n):
    for k, x, y, z in T:
        S.on_foot(); S.chat_line(f"#tp {x} {y} {z}"); time.sleep(11); m = S.me()
        ok = m and abs(m[1] - x) < 1500 and abs(m[2] - y) < 1500 and -400 < m[3] - z < 300; bad += not ok
        S.say("ok  " if ok else "FELL OR MISSED", k, m[1:4] if m else m, "wanted z", z)
        if not ok: S.shot("tpland_" + k)
S.say("bad:", bad, "of", n * len(T))
