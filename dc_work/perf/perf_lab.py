"""One long perf session driven by command files (mt_plugin_PerfLab.dll). 26 Dec 2026 evening.
    python perf_lab.py start <label> [paks=all|none|noisland|only|<pak path>] [plugs=all|none|noisland|<keep,keep>] [off=<pak;pak>] [dll=<test dll;..>]
    python perf_lab.py do <file|-|"LINE;LINE">     runs a batch, waits, prints its log
    python perf_lab.py gt <seconds> <name>         gt_profile now -> eve/<label>_<name>.txt
    python perf_lab.py shot <tag>  |  stop  |  status  |  restore (after a crash)
Rules: GAME_LOCK exclusive ("perf ..."), character "loadtest" only, saves untouched, WM_CLOSE only, everything put back + verified by
hash. The installed pak is never copied over: a variant is hard-linked in its place while the original waits, renamed.
A watchdog (started with the session) stops + restores when dc_work/STOP_PERF appears."""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
argv, sys.argv = sys.argv, sys.argv[:1]
sys.path.insert(0, r"D:\MTLiveMap\dc_work\update_1222\scaffold")
import night as N
HERE = os.path.dirname(os.path.abspath(__file__)); EVE = os.path.join(HERE, "eve"); os.makedirs(EVE, exist_ok=True)
DC = r"D:\MTLiveMap\dc_work"; LOCK, STOP, WANT = (os.path.join(DC, x) for x in ("GAME_LOCK", "STOP_PERF", "GAME_WANTED"))
STATE = os.path.join(EVE, "state.json"); ASIDE = os.path.join(os.path.dirname(N.PLUG), "_plugins_perfeve")
DLL = r"D:\MTLiveMap\mt_loader\out_perfmp\mt_plugin_PerfLab.dll"; CMD = os.path.join(N.PLUG, "perf_lab.cmd")
SAVED = N.SAVED; WORLD0 = os.path.join(SAVED, r"SaveGames\Worlds\0\Island.world"); CHAR2 = os.path.join(SAVED, r"SaveGames\Characters\2.sav")
HOLD = os.path.join(os.path.dirname(N.PAKS), "_disabled_paks", N.PAK_NAME + ".perfeve_default")
INIS = ("boater_town.ini", "performance_town.ini", "boats.ini", "fishing.ini", "aircraft.ini", "storm_weather.ini", "electrician.ini")   # the ones a session may edit live
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
ini = lambda: open(N.INI, "rb").read()


def put_ini(b):
    assert b"[CustomPakAccepted]" in b and b"[CustomPakStateV2]" in b
    t = N.INI + ".perf_tmp"; open(t, "wb").write(b); os.replace(t, N.INI); assert ini() == b


def st(): return json.load(open(STATE)) if os.path.exists(STATE) else None
def save(s): json.dump(s, open(STATE + ".t", "w"), indent=1); os.replace(STATE + ".t", STATE)
def lab_log(s): return N.text(N.probe_log(s["t0"], "PerfLab"))


def restore(s):
    ok = True
    if s.get("swapped"):
        if os.path.exists(HOLD): os.remove(N.DST); os.rename(HOLD, N.DST)   # the variant's other link stays
        i = os.stat(N.DST); ok &= [i.st_ino, i.st_size, i.st_mtime_ns] == s["pak"]
    for n, h in s.get("moved", {}).items():
        a, b = os.path.join(ASIDE, n), os.path.join(N.PLUG, n)
        if os.path.exists(a): N.remove_retry(b); os.rename(a, b)
        ok &= sha(b) == h
    for n in s.get("extra", []): N.remove_retry(os.path.join(N.PLUG, n))
    for n in INIS:
        k = os.path.join(EVE, n + ".session")
        if os.path.exists(k) and open(k, "rb").read() != open(os.path.join(N.PLUG, n), "rb").read(): shutil.copy2(k, os.path.join(N.PLUG, n)); N.log(f"{n} put back")
    pr = open(os.path.join(EVE, "CustomPak.pristine"), "rb").read(); keys = lambda b: re.findall(rb"^Pak\d+\.StableKey=.*$", b, re.M)
    if ini() != pr:
        if keys(ini()) != keys(pr): N.log("CustomPak.ini gained/lost entries during the session: kept aside as eve/CustomPak.live"); open(os.path.join(EVE, "CustomPak.live"), "wb").write(ini())
        put_ini(pr)
    N.remove_retry(os.path.join(N.PLUG, os.path.basename(DLL))); N.remove_retry(CMD)
    if os.path.exists(LOCK) and open(LOCK).read() == s["lock"]: os.remove(LOCK)
    os.replace(STATE, os.path.join(EVE, f"last_{s['label']}.json"))
    N.log(f"restored: {ok}; user's world untouched: {os.stat(WORLD0).st_mtime_ns == s['w0']}"); return ok


def stop():
    s = st()
    if not s: print("no session"); return
    if N.running() and not N.close_gently(): N.log("THE GAME DID NOT CLOSE: nothing restored, needs a human"); sys.exit(3)
    cr = N.newest_crash(s["t0"])
    if cr: N.log(f"CRASH {cr['hash']} {cr['error'][:200]}"); N.close_crash_reporter()
    shutil.copy(N.probe_log(s["t0"], "PerfLab") or DLL, os.path.join(EVE, f"log_{s['label']}.txt")); restore(s)


def start(label, **o):
    paks, plugs = o.get("paks", "all"), o.get("plugs", "all")
    assert not os.path.exists(STATE), "a session is open or was not restored"
    assert 0 < os.path.getsize(CHAR2) < 200000, "no loadtest character"
    t = time.time(); mine = f"perf | {time.strftime('%H:%M:%S')} | {label}\n"
    while True:
        if os.path.exists(STOP): sys.exit("STOP_PERF")
        if time.time() - t > 3600: sys.exit("GAME_LOCK never free")
        if os.path.exists(LOCK) or os.path.exists(WANT) or N.running(): time.sleep(4); continue
        try: fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, mine.encode()); os.close(fd)
        except FileExistsError: continue
        time.sleep(6)
        if open(LOCK).read() == mine and not N.running(): break
    pr = ini(); m = re.search(rb"\[CustomPakBootSentinel\]\s*Count=(\d+)", pr)
    if b"IncompleteBootDisabled=True" in pr or (m and int(m.group(1))): os.remove(LOCK); sys.exit("CustomPak.ini: a boot is marked incomplete")
    open(os.path.join(EVE, "CustomPak.pristine"), "wb").write(pr)
    i = os.stat(N.DST); s = dict(label=label, opts=o, lock=mine, t0=time.time(), w0=os.stat(WORLD0).st_mtime_ns, pak=[i.st_ino, i.st_size, i.st_mtime_ns], moved={}, swapped=False)
    save(s); txt = pr.decode("utf-8")
    try:
        if os.path.exists(paks):
            s["swapped"] = True; save(s); os.rename(N.DST, HOLD); os.link(paks, N.DST); txt = N.ini_with_island(txt.replace("\r\n", "\n"), os.path.getsize(N.DST)).replace("\n", "\r\n") if "\r\n" in txt else N.ini_with_island(txt, os.path.getsize(N.DST))
        elif paks == "zip":   # exactly the paks of the friends' test zip
            z = re.search(r'PAKS = """(.*?)"""', open(os.path.join(DC, "zip_mptest.py"), encoding="utf8").read(), re.S)[1].lower().split(); on = set()
            for k, v in re.findall(r"^(Pak\d+)\.StableKey=(.*?)\s*$", txt, re.M):
                n = os.path.basename(v).lower()[:-4]; want = n in z; on |= {n} & set(z)
                txt = re.sub(rf"^{k}\.UserEnabled=(True|False)", f"{k}.UserEnabled={want}", txt, flags=re.M)
            assert on == set(z), set(z) - on
        elif paks == "ours":   # the island and our labs, nobody else's paks (the multiplayer test: the server has just these)
            ours = ("qxzap_boatertown_p.pak", "aaaa_datatableframework_99_p.pak", "aircraftlab_1_p.pak", "electricianlab_p.pak", "explorelab_p.pak", "exploresites_p.pak", "stormweather_p.pak", "wildlifelab_p.pak", "explorewreck_p.pak", "exploreestate_p.pak", "exploreghost_p.pak", "restaurants_p.pak", "qxzap_moretuning_p.pak")
            for k, v in re.findall(r"^(Pak\d+)\.StableKey=(.*?)\s*$", txt, re.M):
                if not v.lower().endswith(ours): txt = re.sub(rf"^{k}\.UserEnabled=True", f"{k}.UserEnabled=False", txt, flags=re.M)
        elif paks in ("none", "noisland", "only"):
            isl = {k for k, v in re.findall(r"^(Pak\d+)\.StableKey=(.*?)\s*$", txt, re.M) if v.lower().endswith(N.PAK_NAME.lower())}; assert isl
            for k in set(re.findall(r"^(Pak\d+)\.UserEnabled=True", txt, re.M)):
                if paks == "none" or (paks == "noisland") == (k in isl): txt = re.sub(rf"^{k}\.UserEnabled=True", f"{k}.UserEnabled=False", txt, flags=re.M)
        for n in filter(None, o.get("off", "").split(";")):
            k = re.search(r"^(Pak\d+)\.StableKey=.*/" + re.escape(n.lower()) + r"\s*$", txt, re.M | re.I).group(1); txt = re.sub(rf"^{k}\.UserEnabled=True", f"{k}.UserEnabled=False", txt, flags=re.M)
        put_ini(txt.encode("utf-8")); N.log(f"paks enabled: {len(re.findall('UserEnabled=True', txt))}")
        os.makedirs(ASIDE, exist_ok=True)
        for f in sorted(glob.glob(os.path.join(N.PLUG, "*.dll"))):
            n = os.path.basename(f); short = n[10:-4]
            keep = plugs == "all" or (plugs == "noisland" and short not in ("BoaterTown", "Wildlife")) or short in plugs.split(",")
            if not keep: s["moved"][n] = sha(f); save(s); os.rename(f, os.path.join(ASIDE, n))
        for d in filter(None, o.get("dll", "").split(";")):   # a test build in place of the installed DLL of the same name
            n = os.path.basename(d); b = os.path.join(N.PLUG, n)
            if not os.path.exists(b) and n not in s["moved"]: s.setdefault("extra", []).append(n); save(s); shutil.copy2(d, b); continue   # a probe that is not installed: removed again
            if n not in s["moved"]: s["moved"][n] = sha(b); save(s); os.rename(b, os.path.join(ASIDE, n))
            shutil.copy2(d, b)
        for n in INIS: shutil.copy2(os.path.join(N.PLUG, n), os.path.join(EVE, n + ".session"))
        shutil.copy2(DLL, N.PLUG); N.remove_retry(CMD)
        N.cleanup(); time.sleep(5); os.startfile("steam://rungameid/1369670"); ts = time.time()
        if not N.wait(N.running, 180): raise RuntimeError("no start")
        if not N.wait(lambda: "LEVEL " in lab_log(s), 600): raise RuntimeError("no menu")
        N.log(f"menu after {time.time() - ts:.0f} s"); time.sleep(20)
        N.click(967, 744); time.sleep(3); N.click(420, 111); time.sleep(5); N.click(176, 283); time.sleep(3); N.click(995, 885); time.sleep(5)
        import who
        p = N.shot(f"eve_{label}_char")
        if not p or not who.is_loadtest(p): raise RuntimeError(f"the menu does not show loadtest ({p})")
        s["loadtest"] = True; save(s)   # rig.py join waits for this
        if o.get("mode") == "menu":   # stop at the main menu with loadtest chosen (joining a server is done by hand with ui.py)
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "watch"], creationflags=0x8 | 0x200, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL); N.log("at the menu"); return
        N.click(210, 225); time.sleep(6); N.click(967, 731); tc = time.time()
        if not N.wait(lambda: "IN_WORLD" in lab_log(s), 600): raise RuntimeError("no world")
        N.log(f"in the world after {time.time() - tc:.0f} s")
        subprocess.Popen([sys.executable, os.path.abspath(__file__), "watch"], creationflags=0x8 | 0x200, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        time.sleep(60)
    except BaseException as e:
        N.log(f"start failed: {e!r}"); N.shot(f"eve_{label}_fail"); stop(); sys.exit(1)


def do(x):
    s = st(); assert s and N.running(), "no session"
    t = sys.stdin.read() if x == "-" else open(x).read() if os.path.exists(x) else x.replace(";", "\n")
    tag = f"b{time.time():.0f}"; n0 = len(lab_log(s)); open(CMD + ".t", "w").write(f"#{tag}\n{t}\n"); os.rename(CMD + ".t", CMD)
    while f"BATCH DONE {tag}" not in lab_log(s):
        if not N.running(): print(lab_log(s)[n0:]); sys.exit("THE GAME IS GONE")
        time.sleep(1)
    print(lab_log(s)[n0:])


def watch():
    while os.path.exists(STATE):
        if os.path.exists(STOP): stop(); return
        time.sleep(5)


if __name__ == "__main__":
    c, a = argv[1], argv[2:]
    if c == "start": start(a[0], **dict(x.split("=", 1) for x in a[1:]))
    elif c == "do": do(a[0])
    elif c == "gt":
        f = os.path.join(EVE, f"{st()['label']}_{a[1]}.json"); subprocess.run([sys.executable, os.path.join(HERE, "gt2.py"), a[0], f]); print(f)
    elif c == "shot": print(N.shot(f"eve_{st()['label']}_{a[0]}"))
    elif c == "stop": stop()
    elif c == "watch": watch()
    elif c == "restore": assert not N.running(); restore(st())
    else: print(st(), N.running())
