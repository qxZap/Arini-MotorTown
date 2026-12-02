"""Run build steps that share no files at the same time.

  python run_together.py import_meshes.py road_tiles.py

Each is a Python script with no arguments. Their output is printed one after the other, in the order given, and any
failure fails the call (every step is waited for first, so none is left running). MTMI_JOBS=1 runs them in turn.
"""
import subprocess
import sys

from build_jobs import pmap, workers


def run(script: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-u", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)


def main(scripts: list[str]) -> int:
    if not scripts:
        print(__doc__)
        return 2
    bad = []
    for script, r in zip(scripts, pmap(run, scripts, 1 if workers() == 1 else len(scripts))):
        sys.stdout.flush()
        sys.stdout.buffer.write(r.stdout)           # bytes: the build log's code page is not ours to re-encode for
        sys.stdout.buffer.flush()
        if r.returncode:
            bad.append(f"{script} exit {r.returncode}")
    if bad:
        print("  FAILED: " + ", ".join(bad), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
