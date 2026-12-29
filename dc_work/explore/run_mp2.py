"""The play test of the INSTALLED Explorer set (28 Dec 2026): several unattended sessions (each up to 20 min), the throwaway character "loadtest" only.
    python run_set.py check             looks whether everything is in place; starts nothing
    python run_set.py go [name ...]     the sessions of PLAN (all, or the named ones), one after the other, a pause of 2 minutes between them
    python run_set.py restore           only puts the probe's own files back, after a session that was cut off
Nothing of the game is replaced: only explore_probe.txt is added (and explore_found.txt / explore.ini put back). GAME_LOCK, WM_CLOSE only, no save touched.
Result: out/set_<name>/log.txt + *.png; every line that is not good is printed at the end of a session."""
import hashlib, json, os, re, shutil, subprocess, sys, threading, time
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W, W + r"\update_1222\scaffold", W + r"\perf"]
MODE, NAMES = (sys.argv + ["check"])[1], sys.argv[2:]; sys.argv = sys.argv[:1]
import night as N, who, install_1226m as I, autobench as ab
PLAN = {"estate1": "estate1", "wreck12": "wreck1 wreck2", "crouchonly": "wreckcrouch", "climbonly": "climb", "ledges": "wreckledges", "crouch": "wreckcrouch", "mines": "places", "pool": "pool", "tunnels": "tunnel", "house": "house", "ghost": "ghost estate1", "estates": "estate", "wrecks1": "wreck1 wreck2 wreck3", "wrecks2": "wreck4 wreck5 wreck6", "wrecks3": "wreck7 wreck8", "t28": "t28beam t28map t28sell", "t28sell": "t28sell", "t28ledges": "t28map wreckledges", "t28map": "t28map", "t28ghost": "ghost estate1", "t28a": "t28swim t28map wreckledges", "t28m": "t28circle", "t28c": "t28mark t28swim wreckledges", "t28b": "t28swim t28map ghost estate1", "t28estates": "estate2 estate3 estate4", "t28wrecks1": "wreck1 wreck2 wreck3"}
TEST = r"D:\MTLiveMap\mt_loader\out_t28\mt_plugin_Explore.dll"   # t28*: a test build of the same sources (explore/t28/make_t28.py) for this one session, the installed DLL goes back after it
NAME = NAMES[0] if NAMES else "check"; OUT, ASIDE = W + r"\explore\out\mp2_" + NAME, W + r"\explore\aside_mp2"
LOCK, STOP, MAXMIN = W + r"\GAME_LOCK", W + r"\STOP_PERF", 18 if NAME == "t28c" else 20
INI, FOUND, PROBE = (os.path.join(N.PLUG, x) for x in ("explore.ini", "explore_found.txt", "explore_probe.txt"))
DLL = os.path.join(N.PLUG, "mt_plugin_Explore.dll")
DONE = os.path.join(N.PLUG, "explore_done.txt")   # "<n> <tag>": the last key or picture this script is through with; the test DLL waits for it
AIR = os.path.join(N.PLUG, "suits_air.txt")
EDLL, EINI, ENEW = os.path.join(N.PLUG, "mt_plugin_Electrician.dll"), os.path.join(N.PLUG, "electrician.ini"), r"D:\MTLiveMap\mt_loader\out_elec_mark\mt_plugin_Electrician.dll"   # t28m: its circle too, if its new DLL is there
EPNG = os.path.join(N.PLUG, r"electrician\mark.png")
ELEC = NAME == "t28c" and os.path.exists(ENEW) and os.path.exists(EDLL)
KEEP = [INI, FOUND, PROBE, DONE, AIR] + ([DLL] if NAME.startswith("t28") else []) + ([EDLL, EINI, EPNG] if ELEC else [])      # everything this session may change; not there before = gone after
SAVED = os.path.join(os.environ["LOCALAPPDATA"], r"MotorTown\Saved\SaveGames"); W0 = os.path.join(SAVED, r"Worlds\0\Island.world"); C2 = os.path.join(SAVED, r"Characters\2.sav")
VK = {"W": 0x57, "SPACE": 0x20, "S": 0x53, "CTRL": 0x11, "E": 0x45, "Q": 0x51, "R": 0x52, "F": 0x46, "G": 0x47, "M": 0x4D, "C": 0x43, "X": 0x58}
sha = lambda p: hashlib.sha1(open(p, "rb").read()).hexdigest()
read = lambda p: open(p, errors="ignore").read()
def put():
    os.makedirs(ASIDE); was = [t for t in KEEP if os.path.exists(t)]
    for t in was: c = os.path.join(ASIDE, os.path.basename(t)); shutil.copy2(t, c); assert sha(c) == sha(t)
    open(os.path.join(ASIDE, "complete"), "w").write("\n".join(was)); open(PROBE, "w").write(PLAN[NAME])
    if DLL in KEEP: shutil.copy2(TEST, DLL)
    if ELEC:   # a job taken: Sewer junction 36 at -2214714 -1164659 (28 Dec 17:30, good for 70 min)
        shutil.copy2(ENEW, EDLL); shutil.copy2(os.path.join(os.path.dirname(ENEW), r"plugins\electrician\mark.png"), EPNG); q = open(EINI, encoding="utf-8", errors="surrogateescape").read(); q, k = re.subn(r"(?m)^Taken=.*$", f"Taken={int(time.time() // 360)}", q); assert k == 1; open(EINI, "w", encoding="utf-8", errors="surrogateescape").write(q)
def back():
    f = os.path.join(ASIDE, "complete")
    if not os.path.isdir(ASIDE): return
    if os.path.exists(f):
        was = open(f).read().split("\n")
        for t in KEEP:
            if os.path.exists(t): N.remove_retry(t)
            c = os.path.join(ASIDE, os.path.basename(t))
            if t in was: shutil.copy2(c, t); assert sha(c) == sha(t), t
    shutil.rmtree(ASIDE); print("the probe is out again", flush=True)
def problems():
    r = [f"no session called {n}" for n in NAMES if n not in PLAN]
    r += ["not installed: " + n for n in ("ExploreEstate_2_P.pak", "ExploreSites_2_P.pak", "ExploreWreck_2_P.pak") if not os.path.exists(os.path.join(I.PK, n))]
    if os.path.exists(STOP): r.append("STOP_PERF is there")
    if N.running(): r.append("the game is running")
    if os.path.exists(LOCK): r.append("GAME_LOCK is held: " + read(LOCK))
    # (a build may run beside us: the coordinator, 27 Dec 22:08)
    if os.path.exists(ASIDE): r.append("a session was cut off: run  python run_set.py restore")
    if not (os.path.exists(C2) and os.path.getsize(C2) < 200000): r.append("no loadtest character")
    i = N.text(N.INI)
    if re.search(r"^\[CustomPakBootSentinel\]\s*\r?\nCount=[1-9]", i, re.M) or "IncompleteBootDisabled=True" in i: r.append("CustomPak.ini: a boot is marked incomplete")
    return r
if MODE == "restore":
    if N.running() or os.path.exists(LOCK): sys.exit("close the game first / GAME_LOCK is held")
    back(); sys.exit()
bad = problems(); print("\n".join(bad) or "everything is in place", flush=True)
if MODE not in ("go", "one") or bad: sys.exit(bool(bad))
if MODE == "go":
    for k, n in enumerate(NAMES or ["ledges", "pool", "ghost", "estates", "wrecks1", *(n for n in PLAN if n not in ("ledges", "pool", "ghost", "estates", "wrecks1"))]):
        if k: time.sleep(120)
        if os.path.exists(STOP): sys.exit("STOP_PERF: no further session")
        print(f"== {n} {time.strftime('%H:%M')}", flush=True); r = subprocess.run([sys.executable, "-X", "utf8", __file__, "one", n]).returncode
        if r: sys.exit(f"{n} ended with {r}: no further session")
    sys.exit()

mine = f"explorer round 4 play test | {time.strftime('%H:%M:%S')} | ~20 min\n"
fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, mine.encode()); os.close(fd); time.sleep(8)
if read(LOCK) != mine or N.running(): sys.exit("lost the race for GAME_LOCK")
T0 = time.time(); stuck = False; w0 = os.stat(W0).st_mtime_ns; os.makedirs(OUT, exist_ok=True); shots = []
plog = lambda: N.text(N.probe_log(T0, "Explore"))
def left():
    if os.path.exists(STOP): raise RuntimeError("STOP_PERF")
    if time.time() - T0 > MAXMIN * 60: raise RuntimeError("time is up")
    if not N.running(): raise RuntimeError("the game is gone")
def hold(spec):   # "W+CTRL:1.5", or "W:0.75,SPACE@0.14": hold W 0.75 s, tap SPACE 0.14 s after its start
    if spec.startswith("WHEEL"):
        ab.focus(ab.game_window()); ab.u32.SetCursorPos(960, 530); time.sleep(.3)
        for _ in range(int(spec.split(":")[1])): ab.u32.mouse_event(0x800, 0, 0, (120 if spec.startswith("WHEEL:") else -120) & 0xFFFFFFFF, 0); time.sleep(.12)
        return
    first, *taps = spec.split(","); ks, t = first.split(":"); vs = [VK[k] for k in ks.split("+")]; key = lambda v, up: ab.u32.keybd_event(v, ab.u32.MapVirtualKeyW(v, 0), up, 0)
    if not any(ab.focus(ab.game_window()) or time.sleep(.5) for _ in range(4)): raise RuntimeError("another window is in front of the game")
    a = time.perf_counter(); down = lambda q: time.sleep(max(0, a + q - time.perf_counter()))
    try:
        for v in vs: key(v, 0)
        for q in taps: k, at = q.split("@"); down(float(at)); key(VK[k], 0); time.sleep(.06); key(VK[k], 2)
        down(float(t))
    finally:
        for v in vs: key(v, 2)
try:
    put(); N.cleanup(); time.sleep(30); os.startfile("steam://rungameid/1369670")
    if not N.wait(N.running, 180): raise RuntimeError("no start")
    if not N.wait(lambda: "explore ready" in plog() or "FAILED" in plog(), 300): raise RuntimeError("no engine")
    time.sleep(28); left(); h0 = ab.game_window()
    if ab.u32.GetForegroundWindow() != h0:
        import ctypes; li = (ctypes.c_uint * 2)(8, 0); ctypes.windll.user32.GetLastInputInfo(li)
        if (ctypes.windll.kernel32.GetTickCount() - li[1]) < 60000 or not ab.focus(h0): raise RuntimeError("someone is at the PC, the game is not in front")
        time.sleep(2)
    ab.game_window = lambda: h0; ab.focus = lambda h: ab.u32.GetForegroundWindow() == h0; s_ = N.shot
    def only(t):
        if not ab.focus(0): raise RuntimeError("another window is in front of the game")
        return s_(t)
    N.shot = only
    N.click(967, 744); time.sleep(3); N.click(420, 111); time.sleep(5); N.click(176, 283); time.sleep(3); N.click(995, 885); time.sleep(5)
    s = N.shot("explore_places_character")
    if not s or not who.is_loadtest(s): raise RuntimeError("the menu does not show the loadtest character: not entering")
    N.click(210, 225); time.sleep(6); N.click(967, 731)
    if not N.wait(lambda: "PROBE in the world" in plog(), 240): raise RuntimeError("no world")
    done = acts = 0
    while True:
        left(); t = plog(); t = t[:t.rfind("\n") + 1]; ev = re.findall(r"\b(SHOT|DO) (\S+) ?([A-Z+]+:[\d.]+(?:,[A-Z]+@[\d.]+)*)?", t[done:]); end = "PROBE DONE" in t; done = len(t)
        for kind, tag, spec in ev:
            if kind == "DO" and tag.startswith("swim_"): threading.Thread(target=hold, args=(spec,)).start(); continue   # its picture is taken while the key is held
            if kind == "DO": hold(spec)
            else:
                p = N.shot("explore_" + tag)
                if p: shutil.copy2(p, os.path.join(OUT, tag + ".png")); shots.append(tag)
            acts += 1; open(DONE, "w").write(f"{acts} {tag} ")
        if end: break
        time.sleep(0.2)
    print("DONE", flush=True)
except Exception as e: print("STOPPED:", e, flush=True)
finally:
    if N.running() and not N.close_gently(): stuck = True
    cr = N.newest_crash(T0)
    if cr: print("CRASH", cr); N.close_crash_reporter()
    f = N.probe_log(T0, "Explore")
    if f: shutil.copy2(f, os.path.join(OUT, "log.txt"))
    print("user's world untouched:", os.stat(W0).st_mtime_ns == w0)
    if stuck: print("THE GAME DID NOT CLOSE: lock kept, needs a human; then  python run_set.py restore")
    else:
        back()
        if os.path.exists(LOCK) and read(LOCK) == mine: os.remove(LOCK)
    if f: print("\n".join(l[:230] for l in read(os.path.join(OUT, "log.txt")).splitlines() if re.search(r"fps|HIDES|treasure:|\b(BAD|NOT|NO|TOO SHORT|STILL|DID NOT|FAILED)\b|FIT (ledges|hook|\S+ walked)|WALK|SELL|SWIM|MAP |CROUCH|WAY IN|FLOORS", l)))
    print(f"{(time.time() - T0) / 60:.1f} min, {len(shots)} shots in {OUT}", flush=True); sys.exit(1 if stuck or cr else 0)
