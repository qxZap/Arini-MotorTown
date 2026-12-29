"""Drives Motor Town on one of the two test PCs. Python 3.10+, Pillow for pictures (pip install pillow). Never reads, copies or writes a save.
  python rig.py check                       is everything here? (game folder, plugins, version, window)
  python rig.py addr [7879 27119]           HOST PC: the address to join: the dedicated test server with these ports, or without numbers the world this PC hosts
  python rig.py menu                        starts the game through Steam and waits for the main menu
  python rig.py join ADDRESS                from the menu, no clicks: steam.<id>:<port>; waits until the player stands in the world
  python rig.py list NAME [PASSWORD]        from the menu through the server list, with clicks: the way that worked on 10 Dec
  python rig.py friend                      from the menu through the friends list on the Join screen (first friend), with clicks: not tried yet
  python rig.py money [AMOUNT]              gives this PC's own character money and levels (default 500,000,000)
  python rig.py do "ACTION" "ACTION" ...    actions by hand (below)
  python rig.py step N A|B [HH:MM:SS]       plays step N of steps.txt as A (does it) or B (watches); with a time: begins then, by the main PC's clock.
                                            100 is added to N when the guest is A, so both files say who did it
  python rig.py steps                       the list
  python rig.py logs                        the newest SyncTest file of this PC (send it with bridge.py put)
  python rig.py close                       closes the game the gentle way, never a kill
Actions:  do LINE;LINE   PerfLab lines (JUMPTO x,y,z,yaw / TGT class|metres / MARK / BESIDE fore,right,up,yaw / PC Function|args / WHERE)
          key F [secs]   combo CTRL+SHIFT+L [secs]   click X Y (in a 1936 x 1048 window)   chat TEXT   nap SECS   pic   shot NAME   say TEXT"""
import ctypes, ctypes.wintypes as W, glob, json, os, re, socket, struct, subprocess, sys, time, urllib.request
from email.utils import parsedate_to_datetime
H = os.path.dirname(os.path.abspath(__file__)); EXE = "MotorTown-Win64-Shipping.exe"; u = ctypes.WinDLL("user32"); k32 = ctypes.WinDLL("kernel32"); u.SetProcessDPIAware()
sys.stdout.reconfigure(encoding="utf8", line_buffering=True)
VK = dict(CTRL=0x11, SHIFT=0x10, SPACE=0x20, ESC=0x1B, TAB=9, ENTER=13, F1=0x70, F2=0x71, F3=0x72, F4=0x73, WHEELUP=-1, WHEELDOWN=-2)

def game():
    """the folder that holds MotorTown: GAME=... or the first line of game.txt beside this file, else the usual Steam places"""
    f = os.path.join(H, "game.txt"); c = [os.environ.get("GAME") or (open(f).read().strip() if os.path.exists(f) else "")]
    c += [d + p + r"\steamapps\common\Motor Town" for d in "CDEFGH" for p in (r":\Program Files (x86)\Steam", r":\SteamLibrary", r":\Steam")]
    for p in c:
        if p and os.path.exists(os.path.join(p, "MotorTown", "Binaries", "Win64", EXE)): return p
    sys.exit("the game folder was not found: write it into game.txt beside rig.py")
def plug(*p): return os.path.join(game(), "MotorTown", "Binaries", "Win64", "plugins", *p)
def pids(): return {int(l.split('","')[1]) for l in subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {EXE}", "/NH", "/FO", "CSV"], capture_output=True, text=True).stdout.splitlines() if l.startswith('"Motor')}
def window():
    ps, found = pids(), []
    def f(h, _):
        p = W.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(p)); r = W.RECT(); u.GetWindowRect(h, ctypes.byref(r))
        if p.value in ps and u.IsWindowVisible(h) and r.right - r.left > 400: found.append(h)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)(f), 0); return found[0] if found else None
def front():
    """the game window, in front; stops when it cannot be: nothing may be typed into another program"""
    h = window()
    if not h: sys.exit("the game is not running")
    for _ in range(4):
        fg = u.GetForegroundWindow()
        if fg == h: return h
        a, b = k32.GetCurrentThreadId(), u.GetWindowThreadProcessId(fg, None); u.keybd_event(0x12, 0, 0, 0); u.keybd_event(0x12, 0, 2, 0); u.AttachThreadInput(a, b, True); u.ShowWindow(h, 9); u.SetForegroundWindow(h); u.AttachThreadInput(a, b, False); time.sleep(.5)
    sys.exit("another window stays in front of the game: nothing typed")
def text(p): return open(p, encoding="utf8", errors="replace").read() if p and os.path.exists(p) else ""
def newest(d): f = glob.glob(plug("logs", d, "*.log")); return max(f, key=os.path.getmtime) if f else None
def put(name, s):
    p = plug(name)
    for _ in range(50):
        if not os.path.exists(p): break
        time.sleep(.1)
    open(p + ".new", "w", encoding="ascii", errors="replace").write(s + "\n"); os.replace(p + ".new", p)
def lab(lines, secs=120):
    """PerfLab lines; returns what it answered"""
    f = newest("PerfLab"); n = len(text(f)); tag = f"r{time.time() * 10:.0f}"; put("perf_lab.cmd", f"#{tag}\n" + lines.replace(";", "\n")); end = time.time() + secs
    while f"BATCH DONE {tag}" not in text(f):
        if not pids(): sys.exit("the game is gone")
        if time.time() > end: print("   PerfLab did not finish in", secs, "s:", lines); break
        time.sleep(.15)
    return text(f)[n:]
def tap(names, secs=.15):
    front(); v = [VK.get(k) or ord(k) for k in names]
    for k in v:
        if k < 0: u.mouse_event(0x800, 0, 0, 120 if k == -1 else 0xFFFFFF88, 0)
        else: u.keybd_event(k, u.MapVirtualKeyW(k, 0), 0, 0); time.sleep(.03)
    time.sleep(secs); [u.keybd_event(k, u.MapVirtualKeyW(k, 0), 2, 0) for k in reversed(v) if k > 0]
def typed(s):
    front()
    for c in s:
        r = u.VkKeyScanW(ord(c)); v = [0x10] if r & 0x100 else []
        for k in v + [r & 255]: u.keybd_event(k, u.MapVirtualKeyW(k, 0), 0, 0)
        time.sleep(.02)
        for k in [r & 255] + v: u.keybd_event(k, u.MapVirtualKeyW(k, 0), 2, 0)
        time.sleep(.02)
def rect(): r = W.RECT(); u.GetWindowRect(window(), ctypes.byref(r)); return r.left, r.top, r.right, r.bottom
def click(x, y):
    front(); a, b, c, d = rect(); u.SetCursorPos(int(a + x * (c - a) / 1936), int(b + y * (d - b) / 1048)); time.sleep(.3); u.mouse_event(2, 0, 0, 0, 0); time.sleep(.08); u.mouse_event(4, 0, 0, 0, 0); time.sleep(.3)
def shot(name):
    from PIL import ImageGrab
    front(); os.makedirs(os.path.join(H, "shots"), exist_ok=True); p = os.path.join(H, "shots", time.strftime(f"%H%M%S_{re.sub(r'[^A-Za-z0-9_-]', '_', name)}.png")); ImageGrab.grab(bbox=rect(), all_screens=True).save(p); print("   picture", p)
def act(a):
    c, _, r = a.strip().partition(" "); print(time.strftime("%H:%M:%S"), a)
    if c == "do": print("".join("   " + l[9:].strip() + "\n" for l in lab(r).splitlines() if "> " not in l[:14] and "BATCH" not in l), end="")
    elif c in ("key", "combo"): k = r.split(); tap(k[0].split("+"), float(k[1]) if k[1:] else .15)
    elif c == "click": click(*map(float, r.split()))
    elif c == "chat": tap(["ENTER"]); time.sleep(.5); typed(r); time.sleep(.2); tap(["ENTER"])
    elif c == "nap": time.sleep(float(r))
    elif c == "shot": shot(r)
    elif c == "pic": put("sync_step.cmd", "PIC")
    elif c == "say": print("   >>>", r)
    else: sys.exit("unknown action: " + a)

def read(path=os.path.join(H, "steps.txt")):
    """{number: (name, note, {"A": [(second, action)], "B": [...]})}"""
    S, cur = {}, None
    for n, l in enumerate(open(path, encoding="utf8"), 1):
        l = l.split(" ## ")[0].rstrip()
        if not l or l[0] == "#": continue
        if m := re.match(r"\[(\d+)\] ([^|]+?)(?: \| (.*))?$", l): assert int(m[1]) not in S and int(m[1]) < 100, l; cur = S[int(m[1])] = (m[2], m[3] or "", dict(A=[], B=[])); continue
        m = re.match(r"(AB|A|B) (\d+) (\w+)(?: (.+))?$", l); assert cur and m and m[3] in ("do", "key", "combo", "click", "chat", "nap", "shot", "pic", "say"), f"line {n}: {l}"
        for w in m[1]: q = cur[2][w]; assert not q or q[-1][0] <= int(m[2]), f"line {n} goes back in time"; q.append((int(m[2]), f"{m[3]} {m[4] or ''}".strip()))
    return S
def ahead():
    """this PC's clock minus the main PC's, from the bridge (whole seconds are good enough: the files carry the game's own time)"""
    f = os.path.join(H, "..", "bridge.cfg"); f = f if os.path.exists(f) else os.path.join(H, "bridge.cfg")
    if not os.path.exists(f): return 0.0
    url, tok, me = open(f).read().split()[:3]
    if me == "main": return 0.0
    with urllib.request.urlopen(urllib.request.Request(url + "/ls", headers={"X-Token": tok, "X-Me": me}), timeout=10) as r: return time.time() - parsedate_to_datetime(r.headers["Date"]).timestamp() - .5
def step(n, who, at=None):
    S = read(); name, note, q = S[n % 100]
    if at: h, m, s = map(int, at.split(":")); t = time.localtime(); wait = time.mktime((*t[:3], h, m, s, *t[6:])) + ahead() - time.time(); assert -5 < wait < 1800, f"that is {wait:.0f} s from now"; print(f"step {n} as {who} begins in {wait:.0f} s"); time.sleep(max(0, wait))
    put("sync_step.cmd", f"STEP {n} {name}, {who} here"); t0 = time.time(); print(f"--- step {n}: {name}, {who}. {note}")
    for t, a in q[who]:
        time.sleep(max(0, t0 + t - time.time())); act(a)
    print(f"--- step {n} done after {time.time() - t0:.0f} s"); put("sync_step.cmd", f"STEP {n} {name}, {who} done")

def a2s(port):
    """the dedicated server's Steam id and game port from its query port (Valve's A2S_INFO)"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(3); q = b"\xff\xff\xff\xffTSource Engine Query\0"; s.sendto(q, ("127.0.0.1", port)); r = s.recv(2000)
    if r[4:5] == b"A": s.sendto(q + r[5:9], ("127.0.0.1", port)); r = s.recv(2000)
    return parse(r)
def parse(r):
    assert r[4:5] == b"I", r[:20]; p = 6; name = None
    for i in range(4): e = r.index(0, p); name = name or r[p:e].decode("utf8", "replace"); p = e + 1
    p += 2 + 7; p = r.index(0, p) + 1; f = r[p]; p += 1; port = None                      # app id, 7 single bytes, version, then the extra fields
    if f & 0x80: port = struct.unpack_from("<H", r, p)[0]; p += 2
    return name, struct.unpack_from("<Q", r, p)[0] if f & 0x10 else None, port
def addr(a):
    if len(a) == 2:
        name, sid, port = a2s(int(a[1])); assert sid, "the server gives no Steam id yet: wait for 'Session created' in its log"; print(f"steam.{sid}:{port or int(a[0])}"); return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\ActiveProcess") as k: n = winreg.QueryValueEx(k, "ActiveUser")[0]
    assert n, "Steam is not logged in"; print(f"steam.{76561197960265728 + n}:7777")
def until(what, f, secs):
    end = time.time() + secs
    while time.time() < end:
        if f(): return True
        time.sleep(1)
    print("waited", secs, "s in vain for", what); shot("waiting") if window() else None; sys.exit(1)
level = lambda t0: (lambda f: re.findall(r"LEVEL (\S+)|(IN_WORLD)", text(f)) if f and os.path.getmtime(f) > t0 else [])(newest("PerfLab"))
def menu():
    if pids(): sys.exit("the game is already running")
    t0 = time.time(); os.startfile("steam://rungameid/1369670"); until("the game", pids, 240); until("the menu", lambda: level(t0), 600); time.sleep(20); click(967, 744); time.sleep(2); shot("menu"); print("at the menu: look at the picture. A message in the way? Click it away, then join.")
def world(t0, secs=420):
    f = newest("PerfLab"); until("the world", lambda: "IN_WORLD" in text(f), secs); time.sleep(20); shot("world"); print(lab("WHERE")[-200:])
def join(a):
    assert re.fullmatch(r"(steam\.\d{17}|[\d.]+):\d+(\?\S+)?", a), "address like steam.<17 digits>:7879"; lab_ = r"D:\MTLiveMap\dc_work\perf\eve"; assert not os.path.isdir(lab_) or '"loadtest": true' in text(os.path.join(lab_, "state.json")), "loadtest is not chosen yet: joining now would take the user's own character (29 Dec, 13:44)"; put("sync_step.cmd", "JOIN " + a); time.sleep(40); shot("joining"); print("a question about different game data? the OK button is at 880 716"); world(time.time())
def listed(name, pw=None):
    click(210, 349); time.sleep(8); click(330, 233); time.sleep(1); typed(name); time.sleep(1); tap(["ENTER"]); time.sleep(4); shot("list"); click(275, 335); time.sleep(1); click(754, 815); time.sleep(6); shot("connect")
    if pw: typed(pw); time.sleep(.5); tap(["ENTER"])
    time.sleep(40); click(880, 716); world(time.time())
def friend(): click(210, 349); time.sleep(8); click(1550, 584); time.sleep(3); shot("friend"); click(754, 815); time.sleep(40); click(880, 716); world(time.time())
def money(n=500000000):
    lab(f"PC ClientAddMoney|Money:l={n},Context:s=rig,ChatMessage:t=rig,bAllowNegative:b=0;SLEEP 1;" + ";".join(f"PC ClientAddExp|Context:s=rig,LevelType:b={t},exp:l=2000000000,ChatMessage:t=rig" for t in range(7))); time.sleep(3); shot("money"); print("look at the picture: money and levels at the top left")
def check():
    g = game(); print("game", g); ok = True
    for f in ("mt_plugin_SyncTest.dll", "mt_plugin_PerfLab.dll", "mt_plugin_BoaterTown.dll", "mt_plugin_Explore.dll", "mt_plugin_AircraftLab.dll", "mt_plugin_Restaurants.dll"):
        e = os.path.exists(plug(f)); ok &= e; print("  ", "ok     " if e else "MISSING", f)
    if os.path.exists(plug("mt_plugin_SyncTest.dll")) and b"sync_step.cmd" not in open(plug("mt_plugin_SyncTest.dll"), "rb").read().replace(b"\0", b""): ok = False; print("   SyncTest is older than number 5: steps and join do not work")
    m = re.search(r'"buildid"\s+"(\d+)"', text(os.path.join(g, "..", "..", "appmanifest_1369670.acf"))); print("   game build", m and m[1], "(must be the same on both PCs)"); print("   steps", len(read())); print("   clock", f"{ahead():+.1f} s against the main PC")
    try: import PIL; print("   Pillow ok")
    except ImportError: ok = False; print("   Pillow missing: pip install pillow")
    print("all there" if ok else "NOT complete")
def close():
    h = window(); u.PostMessageW(h, 0x10, 0, 0) if h else None; until("the game to close", lambda: not pids(), 480); print("closed")

def selftest():
    S = read(); assert all(q["A"] and q["B"] for _, _, q in S.values()), [n for n, s in S.items() if not (s[2]["A"] and s[2]["B"])]
    r = b"\xff\xff\xff\xffI\x11BT rig\0Jeju\0mt\0Motor Town\0" + b"\0\0" + bytes([1, 2, 0, 100, 119, 1, 0]) + b"0.7.21\0" + bytes([0x91]) + struct.pack("<HQ", 7879, 90071992547409920) + b"x"
    assert parse(r) == ("BT rig", 90071992547409920, 7879); print("selftest ok,", len(S), "steps")
if __name__ == "__main__":
    a = sys.argv[1:]; c = a[0] if a else ""
    if c == "do": [act(x) for x in a[1:]]
    elif c == "step": assert a[2] in ("A", "B"); step(int(a[1]), a[2], a[3] if a[3:] else None)
    elif c == "steps": [print(f"{n:3} {s[0]}{'  -- ' + s[1] if s[1] else ''}  ({max(t for q in s[2].values() for t, _ in q)} s)") for n, s in read().items()]
    elif c == "addr": addr(a[1:])
    elif c == "list": listed(*a[1:])
    elif c == "money": money(*map(int, a[1:]))
    elif c == "logs": print(newest("SyncTest"))
    elif c == "join": join(a[1])
    elif c in ("menu", "friend", "check", "close", "selftest"): globals()[c]()
    else: print(__doc__)
