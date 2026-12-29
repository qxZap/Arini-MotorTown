import sys, io, contextlib
sys.path[:0] = [r"D:\MTLiveMap\dc_work\perf", r"D:\MTLiveMap\mt_loader\tools"]
import perf_lab as P, autobench as ab
def do(s):
    f = io.StringIO()
    with contextlib.redirect_stdout(f): P.do(s)
    return [l[:170] for l in f.getvalue().splitlines() if "DWELL" in l and "end" in l or "  at " in l or "fell" in l]
for tag, at, dw in (("showroom", "-2346200,-1192900,-21700,0", 0), ("steel", "-2110290,-1270521,-21845,0", 0), ("mang_centre", "-2103216,-1309677,-19800,0", 12), ("mang_port", "-2086105,-1511202,-21500,0", 12), ("dorna_pizza", "-1081661,-17282,46320,0", 0), ("grass_hill", "-1285900,608100,-20300,-89", 12)):
    r = do(f"TP {at};CLOCK 12;SLEEP 3" + (f";DWELL {tag},{dw}" if dw else "")); ab.focus(ab.game_window()); import time; time.sleep(1); print(tag, r, P.N.shot("i1228_" + tag), flush=True)
