"""26 Dec 2026 night: installs build 1226m + night plugins + Storm Weather + Electrician + the helicopter-bus lab pak. Game closed.
    python dc_work/install_1226m.py on | off      off puts every replaced file and CustomPak.ini back"""
import json, os, re, shutil, subprocess, sys
G = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown"; PK, DIS, NX = (os.path.join(G, "Content", x) for x in ("Paks", "_disabled_paks", "_next_pak")); PL = os.path.join(G, r"Binaries\Win64\plugins")
R = r"D:\MTLiveMap"; INI = os.path.join(os.environ["LOCALAPPDATA"], r"MotorTown\Saved\Config\Windows\CustomPak.ini"); N = "qxZap_BoaterTown_P.pak"; T = ".prev_1226m"
SAFE = os.path.join(R, "install_backups", "2026-12-26_1226m")
FILES = [(rf"{R}\mt_loader\out_night\mt_plugin_BoaterTown.dll", PL), (rf"{R}\mt_loader\out_night\mt_plugin_Wildlife.dll", PL), (rf"{R}\mt_loader\out_weather\mt_plugin_StormWeather.dll", PL),
         (rf"{R}\mt_loader\out_weather\storm_weather.ini", PL), (rf"{R}\mt_loader\out_electrician\mt_plugin_Electrician.dll", PL), (rf"{R}\dc_work\metropolis\stage\mangalia_walk.bin", PL),
         (rf"{R}\dc_work\electrician\lab\ElectricianLab_P.pak", PK), (rf"{R}\dc_work\aircraft\AircraftLab_1_P.pak", PK)]


def set_ini(b, paks):
    """bytes in, bytes out: each pak accepted, enabled, its size as the fingerprint"""
    nl = "\r\n" if b"\r\n" in b else "\n"; s = b.decode("utf-8")
    assert "[CustomPakAccepted]" in s and "[CustomPakStateV2]" in s
    for p in paks:
        key = p.replace("\\", "/"); size = os.path.getsize(p)
        def add(name, line, s):
            m = re.search(r"\[" + name + r"\]\r?\n(.*?)(?=\r?\n\[|\Z)", s, re.S); b = m.group(1); n = int(re.search(r"^Count=(\d+)", b, re.M).group(1))
            b = re.sub(rf"^Pak{n}[.=].*\r?\n?", "", b, flags=re.M)      # a stale line past Count with our index
            b = re.sub(r"^Count=\d+", f"Count={n + 1}", b, count=1, flags=re.M).rstrip("\r\n") + nl + line.format(n=n).replace("\n", nl) + nl
            return s[:m.start(1)] + b + s[m.end(1):]
        acc = re.search(r"\[CustomPakAccepted\](.*?)(?=\n\[|\Z)", s, re.S).group(1)
        if key.lower() not in acc.lower(): s = add("CustomPakAccepted", "Pak{n}=" + key, s)
        m = re.search(r"Pak(\d+)\.StableKey=" + re.escape(key.lower()) + r"\r?\n", s)
        if m: s = re.sub(rf"(Pak{m.group(1)}\.LastSeenFingerprint=)\d+", rf"\g<1>{size}", s)
        else: s = add("CustomPakStateV2", "Pak{n}.StableKey=" + key.lower() + "\nPak{n}.LastSeenFingerprint=" + str(size) + "\nPak{n}.UserEnabled=True\nPak{n}.IncompleteBootDisabled=False\nPak{n}.ReviewPending=False", s)
    return s.encode("utf-8")


def write(p, b): open(p + ".t", "wb").write(b); os.replace(p + ".t", p); assert open(p, "rb").read() == b
def main(mode):
    if "MotorTown-Win64" in subprocess.run("tasklist", capture_output=True, text=True).stdout: sys.exit("close the game first")
    if os.path.exists(os.path.join(R, "dc_work", "GAME_LOCK")): sys.exit("GAME_LOCK is held")
    log = os.path.join(SAFE, "log.json")
    if mode == "on":
        assert not os.path.exists(log), "already on"; assert all(os.path.exists(a) for a, _ in FILES) and os.path.exists(os.path.join(NX, N))
        os.makedirs(SAFE, exist_ok=True); shutil.copy2(INI, os.path.join(SAFE, "CustomPak.ini")); new = []
        json.dump(new, open(log, "w"))
        for a, d in FILES:
            t = os.path.join(d, os.path.basename(a))
            if os.path.exists(t): shutil.copy2(t, os.path.join(SAFE, os.path.basename(a)))
            else: new.append(t)
        json.dump(new, open(log, "w"))
        os.rename(os.path.join(PK, N), os.path.join(DIS, N + T)); os.rename(os.path.join(NX, N), os.path.join(PK, N))
        for a, d in FILES: shutil.copy2(a, d)
        shutil.copytree(rf"{R}\dc_work\electrician\lab\plugin_files\electrician", os.path.join(PL, "electrician"), dirs_exist_ok=True)
        write(INI, set_ini(open(INI, "rb").read(), [os.path.join(PK, x) for x in (N, "ElectricianLab_P.pak", "AircraftLab_1_P.pak")]))
    else:
        for t in json.load(open(log)): os.path.exists(t) and os.remove(t)
        for a, d in FILES:
            s = os.path.join(SAFE, os.path.basename(a))
            if os.path.exists(s): shutil.copy2(s, d)
        os.rename(os.path.join(PK, N), os.path.join(NX, N)); os.rename(os.path.join(DIS, N + T), os.path.join(PK, N))
        write(INI, set_ini(open(INI, "rb").read(), [os.path.join(PK, x) for x in (N, "AircraftLab_1_P.pak")])); os.rename(log, log + ".off")
    print(mode, "done", os.path.getsize(os.path.join(PK, N)))


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:      # on a copy of the real ini, nothing written
        b = open(INI, "rb").read(); e = rf"{R}\dc_work\electrician\lab\ElectricianLab_P.pak"; o = set_ini(set_ini(b, [e]), [e]); t = o.decode()
        for sec in ("CustomPakAccepted", "CustomPakStateV2"):
            q = re.search(r"\[" + sec + r"\](.*?)(?=\n\[|\Z)", t, re.S).group(1); n = int(re.search(r"Count=(\d+)", q).group(1)); k = [int(i) for i in re.findall(r"^Pak(\d+)(?:=|\.StableKey)", q, re.M)]; assert all(k.count(i) == 1 for i in range(n)), (sec, n); assert re.search(rf"^Pak{n - 1}(=|\.StableKey=).*electricianlab", q, re.M | re.I)
        assert t.lower().count("electricianlab_p.pak") == 2 and len(o) > len(b); print("ini test ok")
    else: main(sys.argv[1])
