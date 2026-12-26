"""cull_check.py (21 Dec 2026, AK): why the net drew only up close. Reads Jeju_World's CullDistanceVolume_0 straight from the
vanilla map and shows what a StaticMeshActor spawned with no mesh yet (bounds 0, the plugin's net) is given at construction.

    python dc_work/fishing/cull_check.py
UE 5.5: AActor::PostActorConstruction -> UWorld::UpdateCullDistanceVolumes; only Static, visible primitives (an SMA's
component is Static at construction); the pair whose Size is closest to the bounds' diameter wins (CullDistanceVolume.cpp).
"""
import os, struct, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAP = os.path.join(ROOT, "vanilla_extract", "MotorTown", "Content", "Maps", "Jeju", "Jeju_World")
SERIAL_OFFSET, SERIAL_SIZE = 162500546, 204          # export CullDistanceVolume_0 (inspect-export)
d = open(MAP + ".uexp", "rb").read()[SERIAL_OFFSET - os.path.getsize(MAP + ".umap"):][:SERIAL_SIZE]
i = next(k for k in range(40) if struct.unpack_from("<i", d, k)[0] == 11)
pairs = [struct.unpack_from("<ff", d, i + 4 + 10 * n + 2) for n in range(11)]
print("CullDistanceVolume_0 (size cm -> cull distance cm):", ", ".join(f"{s:.0f}->{c:.0f}" for s, c in pairs))
pick = lambda diam: min(pairs, key=lambda p: abs(diam - p[0]))[1]
for what, diam in (("net SMA at spawn (no mesh yet)", 0), ("x1 net mesh (10.4 x 5.2 x 2.8 m)", 1210), ("x4 net mesh", 4840)):
    print(f"  {what}: diameter {diam} cm -> drawn to {pick(diam):.0f} cm")
assert pick(0) == 1000, "the empty-bounds case is no longer the 10 m entry"
print("=> the net (spawned empty, then given its mesh) was cut at 10 m + its own radius; SetCullDistance(0) lifts it")
