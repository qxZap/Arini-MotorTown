"""28 Dec 2026 (user: one zip, everything of ours inside BoaterTown_P): unpack the installed island pak + our lab paks into one stage, pack it, prove every file by sha256.
python merge.py -> dc_work/mp_pack/qxZap_BoaterTown_P.pak. Lab files win over the island's (as AircraftLab_1 did in game)."""
import os, shutil, subprocess as sp, sys
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); RP = r"D:\MTLiveMap\tools\repak.exe"; P = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Content\Paks"
LABS = "ElectricianLab_P Restaurants_P ExploreLab_P ExploreSites_P ExploreGhost_P ExploreEstate_P ExploreWreck_P WildlifeLab_P StormWeather_P AircraftLab_1_P".split()
MAIN = "qxZap_BoaterTown_P"; ST = os.path.join(H, MAIN)
def hashes(p):
    r = sp.run([RP, "hash-list", p], capture_output=True, text=True, check=True).stdout; return {l.split(None, 1)[1].strip().lower(): l.split()[0] for l in r.splitlines() if l.strip()}
if __name__ == "__main__":
    assert not os.path.exists(ST), "old stage left"; paks = {n: rf"{P}\{n}.pak" for n in [MAIN] + LABS}
    with ThreadPoolExecutor(4) as e:
        hs = dict(zip(paks, e.map(hashes, paks.values())))
        list(e.map(lambda n: sp.run([RP, "unpack", "-q", "-o", ST if n == MAIN else os.path.join(H, "u_" + n), paks[n]], check=True), paks))
    want = dict(hs[MAIN]); seen = {}
    for n in LABS:
        both = set(hs[n]) & set(seen); assert not both, (n, seen[both.pop()] if both else 0)
        seen.update({k: n for k in hs[n]}); want.update(hs[n]); shutil.copytree(os.path.join(H, "u_" + n), ST, dirs_exist_ok=True); shutil.rmtree(os.path.join(H, "u_" + n))
    sp.run([RP, "pack", "-q", ST, ST + ".pak"], check=True); got = hashes(ST + ".pak")
    assert got == want, ([k for k in want if got.get(k) != want[k]][:5], [k for k in got if k not in want][:5])
    shutil.rmtree(ST); print("OK", len(got), "files", os.path.getsize(ST + ".pak"))
