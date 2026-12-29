"""blender -b -P dc_work/wildlife/bones_check.py : bones and clips identical to animals.py.bak_2026-12-29_models (the plugin's gait table and the clips hang on them)"""
import os, sys, importlib.util, importlib.machinery
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); R = []
for f in ("animals.py", "animals.py.bak_2026-12-29_models"):
    ld = importlib.machinery.SourceFileLoader("a", os.path.join(HERE, f)); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("a", ld)); ld.exec_module(m); m.clear(); m.GAIT.clear()
    B = m.build_all(); R.append(({n: [(b.name, b.parent and b.parent.name, tuple(b.head_local), tuple(b.tail_local)) for b in o[0].data.bones] for n, o in B.items()},
        {(n, k): [(c.data_path, c.array_index, [tuple(p.co) for p in c.keyframe_points]) for c in x.fcurves] for n, o in B.items() for k, x in o[2].items()}, dict(m.GAIT)))
    m.clear()
assert R[0] == R[1], "bones or clips changed"; print("BONES AND CLIPS IDENTICAL", sum(len(v) for v in R[0][0].values()), "bones", len(R[0][1]), "clips")
