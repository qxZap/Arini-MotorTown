"""pack_lab.py (25 Dec 2026): WildlifeLab_P.pak = only /Game/DC/Wildlife from the editor's cooked output (w_import_wildlife.py
+ cook_dirs.py first). Wildlife is its own mod: nothing here goes into the island or Boater Town paks, and they reference
nothing in it. Writes dc_work/wildlife/lab/WildlifeLab_P.pak; installs nothing.
    python dc_work/wildlife/pack_lab.py
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
import mt_paths

SPECIES = ("Wolf", "Fox", "Bear", "Deer", "Horse", "Tiger", "Boar")
SRC = os.path.join(str(mt_paths.COOKED_CONTENT), "DC", "Wildlife")
STAGE = os.path.join(HERE, "lab", "WildlifeLab_P")
DST = os.path.join(STAGE, "MotorTown", "Content", "DC", "Wildlife")
PAK = os.path.join(HERE, "lab", "WildlifeLab_P.pak")

need = ["M_WL_Animal"] + [f"{p}_{n}{s}" for n in SPECIES for p, s in (("SK_WL", ""), ("SK_WL", "_Skeleton"))] + \
       [f"A_WL_{n}_{a}" for n in SPECIES for a in ("Walk", "Run", "Idle")] + \
       [f"SK_WL_Horse_{c}" for c in ("Chestnut", "Black", "Grey", "Palomino", "Pinto")]
missing = [a for a in need if not os.path.isfile(os.path.join(SRC, a + ".uasset"))]
assert not missing, f"not cooked: {missing}"
shutil.rmtree(STAGE, ignore_errors=True)
shutil.copytree(SRC, DST)
if os.path.isfile(PAK):
    if not os.path.exists(PAK + ".bak_2026-12-29_models"): shutil.copy2(PAK, PAK + ".bak_2026-12-29_models")
    os.remove(PAK)
r = subprocess.run([str(mt_paths.REPAK), "pack", STAGE], capture_output=True, text=True)
assert r.returncode == 0 and os.path.isfile(PAK), r.stdout + r.stderr
lst = subprocess.run([str(mt_paths.REPAK), "list", PAK], capture_output=True, text=True).stdout.split()
assert all(p.startswith("MotorTown/Content/DC/Wildlife/") for p in lst), [p for p in lst if "DC/Wildlife" not in p]
assert all(f"MotorTown/Content/DC/Wildlife/{a}.uasset" in lst for a in need)
print(f"WildlifeLab_P.pak: {len(lst)} files, {os.path.getsize(PAK) / 1e6:.1f} MB -> {PAK}")
