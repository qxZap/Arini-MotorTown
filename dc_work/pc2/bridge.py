"""Messages and files between the two test PCs over the home network. Standard library only, Python 3.10+.
 main PC:   python bridge.py serve IP                     (runs for ever; token in token.txt beside this file)
 any PC:    set BRIDGE=http://IP:8770, BRIDGE_TOKEN=..., BRIDGE_ME=main|second   (or bridge.cfg beside this file: three lines)
   say "text" | say -            send a message to the other PC (- = from stdin)
   wait                          block until a message for me arrives, print it, exit (run it in the background, start it again after each message)
   log [n]                       the last n messages, both ways
   sync FOLDER [--dry]           make the game files in FOLDER (the one holding "MotorTown") equal to the test set; writes only files of the set, keeps your old copy as .before_bridge
   get NAME [TO] | put FILE      a file from the main PC's share folder / a file to the main PC (its inbox folder)
   ls                            what is in the share folder
"""
import hashlib, hmac, http.server, json, os, re, shutil, socketserver, sys, threading, time, urllib.parse, urllib.request
H = os.path.dirname(os.path.abspath(__file__)); PORT = 8770; NAMES = ("main", "second"); MAXMSG, MAXFILE = 1 << 20, 20 << 30
sys.stdout.reconfigure(encoding="utf8"); sys.stdin.reconfigure(encoding="utf8")

def inside(root, rel):
    """the real path of rel in root, or None when it points outside"""
    p = os.path.realpath(os.path.join(root, rel)); r = os.path.realpath(root)
    return p if p.startswith(r + os.sep) else None

class Srv(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"; root = H; token = ""; cond = threading.Condition(); msgs = []
    def log_message(self, *a): pass
    def out(self, code, body=b"", typ="text/plain; charset=utf-8"):
        body = body if isinstance(body, bytes) else body.encode()
        self.send_response(code); self.send_header("Content-Type", typ); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def ok(self):
        if hmac.compare_digest(self.headers.get("X-Token", ""), self.token): return True
        self.close_connection = True; self.out(403, "wrong token"); return False
    def file(self, p):
        if not p or not os.path.isfile(p): return self.out(404, "no such file")
        n = os.path.getsize(p); m = re.match(r"bytes=(\d+)-$", self.headers.get("Range", "")); a = min(int(m[1]), n) if m else 0
        self.send_response(206 if a else 200); self.send_header("Content-Length", str(n - a)); self.end_headers()
        with open(p, "rb") as f: f.seek(a); shutil.copyfileobj(f, self.wfile, 1 << 20)
    def do_GET(self):
        if not self.ok(): return
        u = urllib.parse.urlsplit(self.path); q = dict(urllib.parse.parse_qsl(u.query)); path = urllib.parse.unquote(u.path)
        if path == "/msg":
            to, end = q.get("for"), time.time() + min(50, float(q.get("wait", 0)))
            if "after" not in q: r = self.msgs[-int(q.get("last", 20)):]
            else:
                with self.cond:
                    while not (r := [m for m in self.msgs if m["to"] == to and m["id"] > int(q["after"])]) and time.time() < end: self.cond.wait(end - time.time())
            return self.out(200, json.dumps(r), "application/json")
        if path == "/manifest": return self.file(os.path.join(self.root, "manifest.json"))
        if path == "/ls": return self.out(200, "\n".join(f"{os.path.getsize(p):>14,}  {os.path.relpath(p, self.root + '/share')}" for d, _, fs in os.walk(self.root + "/share") for f in fs for p in [os.path.join(d, f)]))
        for k in ("share", "game"):
            if path.startswith(f"/{k}/"): return self.file(inside(os.path.join(self.root, k), path[len(k) + 2:]))
        self.out(404, "?")
    def do_POST(self):
        if not self.ok(): return
        n = int(self.headers.get("Content-Length", 0)); frm = self.headers.get("X-Me")
        if self.path != "/msg" or frm not in NAMES or n > MAXMSG: self.close_connection = True; return self.out(400, "bad message")
        t = self.rfile.read(n).decode("utf8", "replace")
        with self.cond:
            m = dict(id=len(self.msgs) + 1, at=time.strftime("%Y-%m-%d %H:%M:%S"), frm=frm, to=NAMES[1 - NAMES.index(frm)], text=t); self.msgs.append(m)
            with open(os.path.join(self.root, "messages.jsonl"), "a", encoding="utf8") as f: f.write(json.dumps(m) + "\n")
            self.cond.notify_all()
        self.out(200, str(m["id"]))
    def do_PUT(self):
        if not self.ok(): return
        n = int(self.headers.get("Content-Length", -1)); p = inside(os.path.join(self.root, "inbox"), urllib.parse.unquote(self.path).lstrip("/"))
        if not p or not 0 <= n <= MAXFILE: self.close_connection = True; return self.out(400, "bad file")
        if os.path.exists(p): b, e = os.path.splitext(p); p = f"{b}_{time.strftime('%H%M%S')}{e}"
        os.makedirs(os.path.dirname(p), exist_ok=True); left = n
        with open(p + ".part", "wb") as f:
            while left and (b := self.rfile.read(min(left, 1 << 20))): f.write(b); left -= len(b)
        if left: return self.out(400, "cut off")
        os.replace(p + ".part", p); self.out(200, os.path.relpath(p, self.root))

class Pool(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True

def serve(ip, root=H, port=PORT):
    Srv.root = root; Srv.token = open(os.path.join(root, "token.txt")).read().strip(); assert len(Srv.token) >= 20
    f = os.path.join(root, "messages.jsonl"); Srv.msgs = [json.loads(l) for l in open(f, encoding="utf8")] if os.path.exists(f) else []
    return Pool((ip, port), Srv)

def cfg():
    f = os.path.join(H, "bridge.cfg"); c = open(f).read().split() if os.path.exists(f) else []
    return [os.environ.get(k) or c[i] for i, k in enumerate(("BRIDGE", "BRIDGE_TOKEN", "BRIDGE_ME"))]
def req(path, data=None, method=None, **h):
    url, tok, me = cfg(); return urllib.request.urlopen(urllib.request.Request(url + path, data=data, method=method, headers={"X-Token": tok, "X-Me": me, **h}), timeout=90)
def show(m): print(f"--- message {m['id']} from {m['frm']}, {m['at']}\n{m['text']}\n", flush=True)
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()
def fetch(path, dst, size):
    """download with resume into dst.part"""
    part = dst + ".part"; os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    for _ in range(20):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        if size is not None and have >= size: break
        try:
            with req(path, Range=f"bytes={have}-") as r, open(part, "ab" if r.status == 206 else "wb") as f: shutil.copyfileobj(r, f, 1 << 20)
            if size is None: break
        except urllib.error.HTTPError: raise
        except OSError as e: print("again after:", e, flush=True); time.sleep(3)
    return part

def wait():
    """the last id seen is kept in seen_<me>.txt, so nothing is lost while nobody waits"""
    me = cfg()[2]; f = os.path.join(H, f"seen_{me}.txt"); seen = int(open(f).read()) if os.path.exists(f) else 0
    while True:
        try: r = json.load(req(f"/msg?for={me}&after={seen}&wait=50"))
        except urllib.error.HTTPError: raise
        except OSError: time.sleep(5); continue        # the other PC sleeps or restarts
        if r:
            for m in r: show(m)
            open(f, "w").write(str(r[-1]["id"])); return

def sync(root, dry=False):
    assert os.path.isdir(os.path.join(root, "MotorTown", "Content", "Paks")), f"{root} is not the game folder (no MotorTown\\Content\\Paks in it)"
    cache = os.path.join(H, "hashes.json"); known = json.load(open(cache)) if os.path.exists(cache) else {}; todo = []
    for m in json.load(req("/manifest")):
        p = inside(root, m["path"]); assert p, m["path"]
        if os.path.isfile(p) and os.path.getsize(p) == m["size"]:
            k = f"{p}|{m['size']}|{os.stat(p).st_mtime_ns}"
            if k not in known: known[k] = sha(p)
            if known[k] == m["sha"]: continue
        todo.append((m, p))
    json.dump(known, open(cache, "w")); print(len(todo), "files to fetch,", sum(m["size"] for m, _ in todo) >> 20, "MB", flush=True)
    for m, p in todo:
        if dry: print("  ", m["path"], m["size"]); continue
        part = fetch("/game/" + urllib.parse.quote(m["path"]), p, m["size"])
        if sha(part) != m["sha"]: os.remove(part); raise SystemExit(f"{m['path']} arrived broken; run sync again")
        if os.path.exists(p) and not os.path.exists(p + ".before_bridge") and p.lower().endswith((".ini", ".dll")): shutil.copy2(p, p + ".before_bridge")
        os.replace(part, p); print("  ok", m["path"], flush=True)
    print("nothing written (dry)" if dry else "done", flush=True)

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: print(__doc__)
    elif a[0] == "serve": print("serving", a[1], PORT, flush=True); serve(a[1]).serve_forever()
    elif a[0] == "say": print("sent, message", req("/msg", (sys.stdin.read() if a[1] == "-" else " ".join(a[1:])).encode(), "POST").read().decode())
    elif a[0] == "wait": wait()
    elif a[0] == "log": [show(m) for m in json.load(req(f"/msg?last={a[1] if a[1:] else 20}"))]
    elif a[0] == "ls": print(req("/ls").read().decode())
    elif a[0] == "sync": sync(a[1], "--dry" in a)
    elif a[0] == "get":
        dst = a[2] if a[2:] else os.path.basename(a[1]); p = "/share/" + urllib.parse.quote(a[1])
        if os.path.exists(dst + ".part"): os.remove(dst + ".part")
        os.replace(fetch(p, dst, None), dst); print("got", dst, os.path.getsize(dst))
    elif a[0] == "put":
        with open(a[1], "rb") as f: print(req("/" + urllib.parse.quote(os.path.basename(a[1])), f, "PUT", **{"Content-Length": str(os.path.getsize(a[1]))}).read().decode())
