"""Which staged blueprints and tables point at objects the loader does not wait for (MTBPInjector object-arcs)?
python dc_work/tests/object_arcs.py [--fix] [--inj MTBPInjector.exe] <staging root>...      (a root holds MotorTown/Content)
A property whose import is not among its export's dependencies loads as null whenever that import is slow: the trawler
without a hull, 29 Dec 2026. Vanilla has none. Exit 1 when some are left. --fix writes them into the staged files."""
import argparse, concurrent.futures as cf, os, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import mt_paths
VAN = ROOT / "vanilla_extract" / "MotorTown" / "Content"
ap = argparse.ArgumentParser(); ap.add_argument("roots", nargs="+"); ap.add_argument("--fix", action="store_true")
ap.add_argument("--inj", default=str(ROOT / "MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")); A = ap.parse_args()

def one(job):
    f, rel, tmp = job
    d = tmp / str(abs(hash(str(f)))) / "MotorTown" / "Content" / rel.parent; d.mkdir(parents=True)
    if (VAN / rel.parent).is_dir():                      # a blueprint parses only beside its vanilla neighbours
        for n in (VAN / rel.parent).iterdir():
            if n.suffix in (".uasset", ".uexp"): os.link(n, d / n.name) if n.drive == d.drive else shutil.copy(n, d)
    for e in (".uasset", ".uexp"):
        t = d / (f.stem + e); t.unlink(missing_ok=True); shutil.copy(f.with_suffix(e), t)      # a copy, never a link: --fix writes it
    p = subprocess.run([A.inj, "object-arcs", "--uasset", str(d / f.name), "--mappings", str(mt_paths.MAPPINGS)] + ([] if A.fix else ["--check"]),
                       capture_output=True, text=True, errors="replace")
    line = next((l.strip() for l in p.stdout.splitlines() if "object arcs" in l), "")
    if A.fix and p.returncode == 0 and line:
        for e in (".uasset", ".uexp"): shutil.copy(d / (f.stem + e), f.with_suffix(e))
    return f, p.returncode, line or p.stderr.strip()[:200]

with tempfile.TemporaryDirectory(dir=ROOT / "dc_work") as t:
    jobs = []
    for r in A.roots:
        c = Path(r) / "MotorTown" / "Content"
        for f in c.rglob("*.uasset"):
            b = f.read_bytes()
            if b"BlueprintGeneratedClass" in b or b"DataTable" in b: jobs.append((f, f.relative_to(c), Path(t)))
    with cf.ThreadPoolExecutor(int(os.environ.get("MTMI_JOBS", 3))) as ex: res = list(ex.map(one, jobs))
bad = [x for x in res if x[1] or (x[2] and " 0 missing" not in x[2])]
for f, rc, l in sorted(bad): print(f"{f.name}: {l}")
print(f"{len(res)} blueprint(s) and table(s), {len(bad)} {'changed' if A.fix else 'with missing arcs or errors'}")
sys.exit(1 if any(x[1] for x in res) else 0)
