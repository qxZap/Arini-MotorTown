"""How parallel the build may be, and the one thread map its steps share.

MTMI_JOBS=N sets the worker count (1 = serial). The default is a quarter of the logical CPUs, at most 8: 8 on the
32-thread build PC, which leaves the game and the editor their cores. A step whose workers are heavy passes what one
costs, and gets fewer while the machine is short of free commit (the last FREE_GB are never planned for: the level
worker stops under 12 GB too). An exception in any worker reaches the caller, so the step fails.
"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

FREE_GB = 12.0


def free_commit_gb() -> float | None:
    if os.name != "nt":
        return None
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in "abcdefg"]

    s = Status(length=ctypes.sizeof(Status))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)):
        return None
    return s.d / 2 ** 30                # ullAvailPageFile: commit still available


def workers(gb_each: float = 0.0) -> int:
    raw = os.environ.get("MTMI_JOBS", "").strip()
    if raw and (not raw.isdigit() or int(raw) < 1):
        raise SystemExit(f"MTMI_JOBS must be a whole number of at least 1, not {raw!r}")
    n = int(raw) if raw else max(1, min(8, (os.cpu_count() or 4) // 4))
    if gb_each:
        free = free_commit_gb()
        if free is not None:
            n = min(n, max(1, int((free - FREE_GB) // gb_each)))
    return n


def pmap(fn, items, n: int | None = None) -> list:
    """list(map(fn, items)) on threads, in order. For work that waits on files or on child processes."""
    items = list(items)
    n = n or workers()
    if n == 1 or len(items) < 2:
        return [fn(x) for x in items]
    with ThreadPoolExecutor(n) as pool:
        # a small chunk per task would cost more than the 100k small file calls it wraps
        size = max(1, len(items) // (n * 50))
        parts = pool.map(lambda part: [fn(x) for x in part], [items[i:i + size] for i in range(0, len(items), size)])
        return [r for part in parts for r in part]


if __name__ == "__main__":
    assert pmap(lambda x: x * 2, range(1000), 4) == list(range(0, 2000, 2))
    try:
        pmap(lambda x: 1 / x, [1, 2, 0, 3] * 20, 4)
        raise SystemExit("a worker's failure was swallowed")
    except ZeroDivisionError:
        pass
    os.environ["MTMI_JOBS"] = "3"
    assert workers() == 3 and 1 <= workers(1000.0) <= 3
    print("build_jobs self-check ok, default workers:", os.environ.pop("MTMI_JOBS") and workers())
