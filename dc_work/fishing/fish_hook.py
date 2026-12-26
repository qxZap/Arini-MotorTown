"""fish_hook.py: boats.cpp + the 4 fishing hook lines -> <out>/boats.cpp (the live boats.cpp is never edited here).
    python dc_work/fishing/fish_hook.py <boats.cpp> <out dir>"""
import os, sys
HOOKS = [  # (anchor line, line inserted after it)
    ("static double kIdleCreep = 0.25, kTowedDrag = 0.3;",
     "namespace fishing { double dragScale(uintptr_t v); }   // fishing.hpp: the nets' drag (defined there)"),
    ("    if (kTowedDrag < 1 && oPawnCtrl >= 0 && !get<uintptr_t>(v + oPawnCtrl) && !engineRunning(v)) fwdDrag *= kTowedDrag;",
     "    fwdDrag *= fishing::dragScale(v);   // fishing.hpp: a net out drags the boat, more as it fills"),
    ('#include "swallow.hpp"',
     '#include "fishing.hpp"   // 20 Dec 2026: fishing nets (fishing::tick below, fishing::dragScale in the drag step)'),
    ("    if (dt > 0 && alive(ctxVeh) && sea::base != 0) swallow::tick();",
     "    fishing::tick();"),
]
src, out = sys.argv[1], sys.argv[2]
lines = open(src, encoding="utf-8-sig").read().split("\n")
text = "\n".join(lines)
for anchor, add in HOOKS:
    if add.split("//")[0].strip() in text:                # already hooked (the plugin agent added it to boats.cpp)
        print("fish hooks: present:", add.split("//")[0].strip()); continue
    hits = [i for i, l in enumerate(lines) if l.rstrip("\r").startswith(anchor)]
    assert len(hits) == 1, (anchor, len(hits))
    lines.insert(hits[0] + 1, add)
os.makedirs(out, exist_ok=True)
open(os.path.join(out, "boats.cpp"), "w", encoding="utf-8").write("\n".join(lines))
print("fish hooks: 4 lines into", os.path.join(out, "boats.cpp"))
