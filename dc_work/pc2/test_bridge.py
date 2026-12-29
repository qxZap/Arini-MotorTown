"""Self-check of bridge.py on this PC: two made-up sides, a wrong token, paths outside, a cut download, sync."""
import json, os, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request
import bridge as B
d = tempfile.mkdtemp(); [os.makedirs(f"{d}/{x}") for x in ("share", "inbox", "game/MotorTown/Content/Paks", "pc/MotorTown/Content/Paks", "cl")]
open(d + "/token.txt", "w").write("t" * 24); open(d + "/secret.txt", "w").write("no"); big = os.urandom(3 << 20)
open(d + "/game/MotorTown/Content/Paks/a b.pak", "wb").write(big); open(d + "/share/x.txt", "w").write("hello")
open(d + "/pc/MotorTown/x.ini", "w").write("mine"); open(d + "/game/MotorTown/x.ini", "w").write("theirs")
json.dump([dict(path=p, size=os.path.getsize(f"{d}/game/{p}"), sha=B.sha(f"{d}/game/{p}")) for p in ("MotorTown/Content/Paks/a b.pak", "MotorTown/x.ini")], open(d + "/manifest.json", "w"))
s = B.serve("127.0.0.1", d, 8771); threading.Thread(target=s.serve_forever, daemon=True).start()
def side(me): os.environ.update(BRIDGE="http://127.0.0.1:8771", BRIDGE_TOKEN="t" * 24, BRIDGE_ME=me)
def code(f):
    try: f(); return 200
    except urllib.error.HTTPError as e: return e.code
B.H = d + "/cl"; side("main"); assert B.req("/msg", "ă one".encode(), "POST").read() == b"1"
side("second"); r = json.load(B.req("/msg?for=second&after=0")); assert r[0]["text"] == "ă one" and r[0]["frm"] == "main"
t = time.time(); threading.Timer(.5, lambda: urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8771/msg", b"two", {"X-Token": "t" * 24, "X-Me": "main"}))).start()
assert json.load(B.req("/msg?for=second&after=1&wait=20"))[0]["text"] == "two" and time.time() - t < 5
assert json.load(B.req("/msg?for=main&after=0")) == []
for p in ("/share/../secret.txt", "/share/..%2ftoken.txt", "/game/../token.txt", "/token.txt"): assert code(lambda: B.req(p)) == 404, p
assert code(lambda: B.req("/../evil.txt", b"x", "PUT")) == 400
os.environ["BRIDGE_TOKEN"] = "wrong"; assert code(lambda: B.req("/manifest")) == 403; side("second")
pk = d + "/pc/MotorTown/Content/Paks/a b.pak"; open(pk + ".part", "wb").write(big[:1000]); B.sync(d + "/pc")     # resumes the cut download
assert open(pk, "rb").read() == big and open(d + "/pc/MotorTown/x.ini").read() == "theirs" and open(d + "/pc/MotorTown/x.ini.before_bridge").read() == "mine"
assert B.req("/log one.txt".replace(" ", "%20"), b"abc", "PUT").status == 200 and open(d + "/inbox/log one.txt").read() == "abc"
print("bridge self-check passed")
