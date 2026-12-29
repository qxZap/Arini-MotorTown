"""MAIN PC only. python host.py world   hosts the world of the throwaway character "loadtest" (GAME_LOCK, the normal harness; never the user's saves)
              python host.py server  starts the test server D:/MTTestServer_BT without a password, 2 players, a name nobody knows; its files stay as they are
              python host.py stop    ends what of the two is running"""
import os, random, re, subprocess, sys
W = r"D:\MTLiveMap\dc_work"; SYNC = r"D:\MTLiveMap\mt_loader\out_synctest6\mt_plugin_SyncTest.dll"; T = "D:/MTTestServer_BT/start.py"; HERE = os.path.dirname(os.path.abspath(__file__))
what = sys.argv[1] if len(sys.argv) > 1 else ""
def admins():   # the two test characters, as earlier logs name them: an admin may move vehicles (ServerTeleportVehicle)
    import glob; r = {}
    for f in glob.glob(r"D:\MTTestServer_BT\server\MotorTown\Saved\ServerLog\motortown.log*"): r.update({n: i for n, i in re.findall(r"Player Login: (loadtest|TestPC2) \((\d{17})\)", open(f, encoding="utf8", errors="replace").read())})
    return [dict(UniqueNetId=i, Nickname=n) for n, i in r.items()]
def server(cmd):
    s = open(T, encoding="utf8").read(); s, a = re.subn(r"Password='[^']*'", "Password=''", s, count=1); s, b = re.subn(r"ServerName='[^']*'", f"ServerName='BT rig {random.randrange(10**6):06}'", s, count=1); s, c = re.subn(r"MaxPlayers=\d+", "MaxPlayers=2", s, count=1); s, d = re.subn(r"Admins=\[\]", "Admins=" + repr(admins()), s, count=1); assert (a, b, c, d) == (1, 1, 1, 1), "start.py has changed"
    g = {"__name__": "rig"}; exec(compile(s, T, "exec"), g); g[cmd]() if cmd != "check" else None; return g
if what == "world":
    assert os.path.exists(SYNC); sys.argv = ["sess.py", "pc2"]; sys.path.insert(0, W + r"\tests"); import sess as S
    S.begin("pc2", dll=SYNC); subprocess.run([sys.executable, HERE + r"\rig.py", "addr"])
elif what == "server": server("start"); subprocess.run([sys.executable, HERE + r"\rig.py", "addr", "7879", "27119"])
elif what == "stop":
    server("stop"); sys.argv = ["perf_lab.py"]; sys.path.insert(0, W + r"\perf"); import perf_lab as P
    P.stop() if P.st() and P.st()["label"] == "pc2" else print("no hosted world of mine")
elif what == "selftest": server("check"); print("selftest ok")
else: print(__doc__)
