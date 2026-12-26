"""One test session of the Storm Weather plugin: installed game + the probe DLL, the throwaway character, screenshots.
    python run_weather.py <label> <script>
script lines: wait <s> | shot <tag> | ini <Section> <Key> <Value> | anything else = a probe command (storm_probe.inc)
GAME_WANTED -> GAME_LOCK (exclusive) -> build -> game -> script -> WM_CLOSE -> our files out again -> both files deleted."""
import os, re, shutil, subprocess, sys, time
W = r"D:\MTLiveMap\dc_work"; sys.path[:0] = [W + r"\update_1222\scaffold", W + r"\perf"]
argv, sys.argv = sys.argv, sys.argv[:1]
import night as N, who
sys.argv = argv
import ctypes
LABEL, SCRIPT = argv[1], [l.strip() for l in open(argv[2]) if l.strip() and l[0] != "#"]
LOCK, WANT, STOP = W + r"\GAME_LOCK", W + r"\GAME_WANTED", W + r"\STOP_PERF"
DLL, INI, CMD = (os.path.join(N.PLUG, x) for x in ("mt_plugin_StormWeather.dll", "storm_weather.ini", "storm_probe.cmd"))
SAVED = os.path.join(os.environ["LOCALAPPDATA"], r"MotorTown\Saved\SaveGames"); W0 = os.path.join(SAVED, r"Worlds\0\Island.world")
MAXMIN = 11.5
c2 = os.path.join(SAVED, r"Characters\2.sav")
if not (os.path.exists(c2) and os.path.getsize(c2) < 200000): sys.exit("no loadtest character")
if os.path.exists(DLL) or os.path.exists(INI): sys.exit("StormWeather is already installed: not mine to overwrite")
read = lambda p: open(p, errors="ignore").read()
def take():
    t = time.time()
    while time.time() - t < float(os.environ.get("LOCK_WAIT_MIN", 200)) * 60:
        if not os.path.exists(WANT): open(WANT, "w").write(f"weather agent | {time.strftime('%H:%M:%S')} | {LABEL}, ~11 min\n")
        if os.path.exists(LOCK) or os.path.exists(STOP) or os.path.exists(W + r"\BUILD_LOCK") or N.running(): time.sleep(1); continue
        mine = f"weather | {time.strftime('%H:%M:%S')} | {LABEL}\n"
        try: fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, mine.encode()); os.close(fd)
        except FileExistsError: continue
        time.sleep(5)
        if os.path.exists(LOCK) and read(LOCK) == mine and not N.running(): return mine
    (os.path.exists(WANT) and "weather" in read(WANT)) and os.remove(WANT); sys.exit("no free slot")
def left():
    if os.path.exists(STOP): raise RuntimeError("STOP_PERF")
    if time.time() - T0 > MAXMIN * 60: raise RuntimeError("time is up")
    if not N.running(): raise RuntimeError("the game is gone")
def nap(s):
    e = time.time() + s
    while time.time() < e: left(); time.sleep(min(0.5, max(0.01, e - time.time())))
def plog(): return N.text(N.probe_log(T0, "StormWeather"))
def cmd(l):
    open(CMD + ".tmp", "w").write(l + "\n"); os.replace(CMD + ".tmp", CMD)
    N.wait(lambda: not os.path.exists(CMD), 20)
mine = take(); T0 = time.time(); stuck = False; w0 = os.stat(W0).st_mtime_ns; shots = []
try:
    src = [os.path.join(r"D:\MTLiveMap", x) for x in (r"mt_loader\plugins\storm_weather.cpp", r"mt_loader\plugins\storm_model.hpp", r"mt_loader\plugins\storm_probe.inc", r"dc_work\weather\storm_selftest.cpp")]
    while True:   # compiling is only allowed while the lock is ours, so a build error is repaired in place, up to 4 min
        stamp = [os.stat(x).st_mtime_ns for x in src]
        b = subprocess.run(["cmd", "/c", r"D:\MTLiveMap\mt_loader\build_weather.bat"], capture_output=True, text=True, errors="ignore")
        print(b.stdout[-3000:], flush=True)
        if not b.returncode: break
        print("BUILD FAILED: waiting for a fix", flush=True)
        while [os.stat(x).st_mtime_ns for x in src] == stamp:
            if time.time() - T0 > 240: raise RuntimeError("build failed")
            time.sleep(0.5)
        time.sleep(0.5)
    T0 = time.time()
    ini0 = N.text(N.INI)
    if re.search(r"^\[CustomPakBootSentinel\]\s*\r?\nCount=[1-9]", ini0, re.M) or "IncompleteBootDisabled=True" in ini0: raise RuntimeError("CustomPak.ini: a boot is marked incomplete")
    shutil.copy2(r"D:\MTLiveMap\mt_loader\out_weather\probe\mt_plugin_StormWeather.dll", DLL)
    shutil.copy2(r"D:\MTLiveMap\mt_loader\out_weather\storm_weather.ini", INI) if os.path.exists(r"D:\MTLiveMap\mt_loader\out_weather\storm_weather.ini") else None
    N.cleanup(); time.sleep(30)
    os.startfile("steam://rungameid/1369670")
    if not N.wait(N.running, 180): raise RuntimeError("no start")
    if not N.wait(lambda: "ready" in plog() or "FAILED" in plog(), 300): raise RuntimeError("no engine")
    nap(28)
    N.click(967, 744); time.sleep(3); N.click(420, 111); time.sleep(5); N.click(176, 283); time.sleep(3); N.click(995, 885); time.sleep(5)
    s = N.shot(f"weather_{LABEL}_character")
    if not s or not who.is_loadtest(s): raise RuntimeError("the menu does not show the loadtest character: not entering")
    N.click(210, 225); time.sleep(6); N.click(967, 731)
    if not N.wait(lambda: "WORLD Jeju" in plog(), 240): raise RuntimeError("no world: " + plog()[-400:])
    nap(15)
    for l in SCRIPT:
        left(); k = l.split()
        if k[0] == "wait": nap(float(k[1]))
        elif k[0] == "shot":
            s = N.shot(f"weather_{LABEL}_{k[1]}"); d = os.path.join(W, "weather", "shots", LABEL); os.makedirs(d, exist_ok=True)
            if s: shutil.copy2(s, os.path.join(d, k[1] + ".png")); shots.append(k[1])
        elif k[0] == "key":   # a real key press in the game window
            import autobench as ab
            if ab.focus(ab.game_window()): v = ord(k[1]); ab.u32.keybd_event(v, ab.u32.MapVirtualKeyW(v, 0), 0, 0); time.sleep(0.08); ab.u32.keybd_event(v, ab.u32.MapVirtualKeyW(v, 0), 2, 0)
        elif k[0] == "ini": ctypes.windll.kernel32.WritePrivateProfileStringW(k[1], k[2], k[3], INI)
        else:
            cmd(l)
            if k[0] == "CAM":
                time.sleep(0.5)
                if "NOT a character" in plog(): raise RuntimeError("the body is not on foot: it could fall into the sea")
    print("SCRIPT DONE", flush=True)
except Exception as e: print("STOPPED:", e, flush=True)
finally:
    if N.running() and not N.close_gently(): stuck = True
    cr = N.newest_crash(T0)
    if cr: print("CRASH", cr); N.close_crash_reporter()
    f = N.probe_log(T0, "StormWeather")
    if f: shutil.copy2(f, os.path.join(W, "weather", f"log_{LABEL}.txt"))
    print("user world untouched:", os.stat(W0).st_mtime_ns == w0)
    if stuck: print("THE GAME DID NOT CLOSE: lock kept, needs a human")
    else:
        for p in (DLL, INI, CMD): N.remove_retry(p)
        if os.path.exists(LOCK) and read(LOCK) == mine: os.remove(LOCK)
    if os.path.exists(WANT) and "weather" in read(WANT): os.remove(WANT)
    print(f"{(time.time() - T0) / 60:.1f} min, {len(shots)} shots", flush=True)
