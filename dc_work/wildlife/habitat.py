"""Arini wildlife habitat map (25 Dec 2026) -> plugins\\arini_wild.bin for mt_plugin_Wildlife (mt_loader/plugins/wildlife.hpp).

Inputs, both already in the repo:
  dc_work/farforest/blobs.npz         every Arini tree/bush, merged per 16 m cell (l0_*: EDITOR cm, count, colour)
  dc_work/seabed_v2/survey_arini.json first hit straight down at 25 m (editor cm; buildings and ramps count)
Grid = the survey's (25 m), moved to world by MTMI_OFFSET. Per cell:
  z      ground, world cm (int16 x 4 cm + Z0), NO_Z where the survey has no mesh
  trees  trees+bushes within 37.5 m (3x3 cells), 0..255
  flags  1 land, 2 snow forest, 4 green forest, 8 meadow, 16 wet, 32 rough (building/cliff: no animal stands there),
         64 snowfield (open ground in the winter zone; meadow/wet are only outside it)
Wet = flat land within 100 m of the water and 3 m of the sea, or a flat basin >= 2.5 m under its 175 m surroundings, few trees.
File: 'AWLD' u32 ver=1, u32 nx, u32 ny, f32 cell, f64 x0, f64 y0 (world cm, cell 0 corner), f32 z0, then nx*ny x
(i16 zq, u8 trees, u8 flags), row-major (y outer). The plugin reads it with the same struct.
    python dc_work/wildlife/habitat.py          -> dc_work/wildlife/arini_wild.bin, habitat.png, habitat_stats.json
"""
import json, struct, os
import numpy as np
from scipy import ndimage

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "dc_work", "wildlife")
OFF = (-512003.0, 123148.0, -22180.0)          # .env MTMI_OFFSET: world = editor + OFF
SEA = -22374.0                                  # world cm, the ocean's flat level
Z0, ZQ, NO_Z = -40000.0, 4.0, -32768

def build():
    s = json.load(open(os.path.join(ROOT, "dc_work/seabed_v2/survey_arini.json")))
    nx, ny, step = s["nx"], s["ny"], float(s["step"])
    z = np.array([[np.nan if v is None else v for v in r] for r in s["z"]], dtype=np.float64) + OFF[2]
    x0, y0 = s["x0"] + OFF[0], s["y0"] + OFF[1]
    land = np.isfinite(z) & (z > SEA + 60)
    zf = np.where(np.isfinite(z), z, SEA - 500)
    # rough: buildings, walls, cliffs -- the cell sticks out of its 3x3 median, or the slope is steep
    med = ndimage.median_filter(zf, size=3)
    gy, gx = np.gradient(ndimage.uniform_filter(zf, 3), step)
    slope = np.hypot(gx, gy)
    rough = land & ((np.abs(zf - med) > 250) | (slope > 0.6))
    # the race circuits (their foliage-free discs, editor cm, + 20 m) are no habitat: flat and treeless, they read as meadow
    rt = json.load(open(os.path.join(ROOT, "dc_work/racetrack/foliage_exclusion.json")))
    gx, gy = np.meshgrid(np.arange(nx), np.arange(ny))
    for ch in rt["chains"]:
        if ch["name"].startswith("Entrance"): continue      # single plants at the mine doors, no bare ground
        for px, py, pr in ch["pts"]:
            cx, cy, rr = (px + OFF[0] - x0) / step - 0.5, (py + OFF[1] - y0) / step - 0.5, (pr + 2000) / step
            i0, i1, j0, j1 = int(max(0, cx - rr)), int(min(nx, cx + rr + 2)), int(max(0, cy - rr)), int(min(ny, cy + rr + 2))
            if i0 >= i1 or j0 >= j1: continue
            sub = (gx[j0:j1, i0:i1] - cx) ** 2 + (gy[j0:j1, i0:i1] - cy) ** 2 <= rr * rr
            rough[j0:j1, i0:i1] |= sub & land[j0:j1, i0:i1]
    # trees per cell from the far-forest blobs (l0: 16 m cells, n = trees+bushes merged)
    b = np.load(os.path.join(ROOT, "dc_work/farforest/blobs.npz"))
    # blobs.npz is in EDITOR coordinates (farforest reads the shards raw): + OFF, or the forests land 5.1 km off (25 Dec)
    ix = ((b["l0_cx"] + OFF[0] - x0) // step).astype(int); iy = ((b["l0_cy"] + OFF[1] - y0) // step).astype(int)
    ok = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
    cnt = np.zeros((ny, nx)); snow = np.zeros((ny, nx))
    np.add.at(cnt, (iy[ok], ix[ok]), b["l0_n"][ok])
    white = b["l0_c"][ok].mean(axis=1) > 0.33         # farforest: snow set 0.40-0.47 (SNOW_RGB x species), greens 0.14-0.30
    np.add.at(snow, (iy[ok], ix[ok]), b["l0_n"][ok] * white)
    # the survey's first hit can be a tree crown (23% of tree cells > 3 m over the trees' own ground): take the lower one
    tz = np.full((ny, nx), np.inf)
    np.minimum.at(tz, (iy[ok], ix[ok]), b["l0_z0"][ok] + OFF[2])
    lower = np.isfinite(tz) & np.isfinite(z) & (tz < z)
    z = np.where(lower, tz, z); zf = np.where(lower, tz, zf)
    trees = ndimage.uniform_filter(cnt, 3) * 9
    snowy = ndimage.uniform_filter(snow, 3) * 9 > 0.5 * np.maximum(trees, 1e-9)
    forest = land & ~rough & (trees >= 6)
    flat = slope < 0.04
    basin = zf < ndimage.uniform_filter(zf, 7) - 250
    shore = ndimage.distance_transform_edt(land) * step < 10000          # within 100 m of the water
    wet = land & ~rough & flat & (trees < 6) & ((shore & (zf < SEA + 300)) | basin)
    meadow = land & ~rough & ~forest & ~wet & (slope < 0.25)
    # winter zone: the snow trees' share round each cell (~300 m; ~1 km where trees are sparse). Open ground there is
    # SNOWFIELD (foxes, wolves), never meadow -- the 25 Dec "meadow" spot landed on a snowy plateau (user)
    s1, t1 = ndimage.gaussian_filter(snow, 12), ndimage.gaussian_filter(cnt, 12)
    s2, t2 = ndimage.gaussian_filter(snow, 40), ndimage.gaussian_filter(cnt, 40)
    share = np.where(t1 > 0.5, s1 / np.maximum(t1, 1e-9), s2 / np.maximum(t2, 1e-9))
    winter = land & (share > 0.5)
    snowfield = (meadow | wet) & winter
    meadow, wet = meadow & ~winter, wet & ~winter
    flags = (land * 1 | (forest & snowy) * 2 | (forest & ~snowy) * 4 | meadow * 8 | wet * 16 | rough * 32 | snowfield * 64).astype(np.uint8)
    zq = np.where(np.isfinite(z), np.clip(np.round((z - Z0) / ZQ), -32767, 32767), NO_Z).astype(np.int16)
    tr = np.clip(np.round(trees), 0, 255).astype(np.uint8)
    return dict(nx=nx, ny=ny, step=step, x0=x0, y0=y0, z=z, zq=zq, trees=tr, flags=flags)

def write(h, path):
    rec = np.zeros((h["ny"], h["nx"]), dtype=[("zq", "<i2"), ("t", "u1"), ("f", "u1")])
    rec["zq"], rec["t"], rec["f"] = h["zq"], h["trees"], h["flags"]
    with open(path, "wb") as f:
        f.write(b"AWLD" + struct.pack("<IIIfddf", 1, h["nx"], h["ny"], h["step"], h["x0"], h["y0"], Z0))
        f.write(rec.tobytes())

def read(path):   # the plugin's view of the file, for the self-check
    d = open(path, "rb").read()
    assert d[:4] == b"AWLD"
    ver, nx, ny, cell, x0, y0, z0 = struct.unpack_from("<IIIfddf", d, 4)
    hdr = 4 + struct.calcsize("<IIIfddf")
    assert ver == 1 and hdr == 40 and len(d) == hdr + 4 * nx * ny, (hdr, len(d))
    rec = np.frombuffer(d, dtype=[("zq", "<i2"), ("t", "u1"), ("f", "u1")], offset=hdr).reshape(ny, nx)
    return dict(nx=nx, ny=ny, cell=cell, x0=x0, y0=y0, z0=z0, rec=rec)

def plot(h, path):
    from PIL import Image
    f = h["flags"]; img = np.zeros(f.shape + (3,), np.uint8); img[:] = (20, 40, 80)
    img[(f & 1) > 0] = (120, 110, 90)
    img[(f & 8) > 0] = (150, 170, 90)
    img[(f & 4) > 0] = (30, 100, 40)
    img[(f & 2) > 0] = (200, 210, 215)
    img[(f & 16) > 0] = (60, 170, 190)
    img[(f & 32) > 0] = (90, 60, 60)
    img[(f & 64) > 0] = (235, 240, 245)
    Image.fromarray(img).save(path)       # +Y is down in the image = south in game, as the world map

if __name__ == "__main__":
    h = build()
    path = os.path.join(OUT, "arini_wild.bin"); write(h, path)
    r = read(path)
    assert (r["rec"]["f"] == h["flags"]).all() and (r["rec"]["t"] == h["trees"]).all()
    i, j = np.argwhere((h["flags"] & 4) > 0)[len(np.argwhere((h["flags"] & 4) > 0)) // 2]
    back = r["z0"] + r["rec"]["zq"][i, j] * ZQ
    assert abs(back - h["z"][i, j]) <= ZQ, (back, h["z"][i, j])
    f = h["flags"]; ha = (h["step"] / 100) ** 2 / 1e4
    st = {k: round(float(((f & b) > 0).sum() * ha), 1) for k, b in
          (("land_ha", 1), ("snow_forest_ha", 2), ("green_forest_ha", 4), ("meadow_ha", 8), ("wet_ha", 16), ("rough_ha", 32), ("snowfield_ha", 64))}
    json.dump(st, open(os.path.join(OUT, "habitat_stats.json"), "w"), indent=1)
    plot(h, os.path.join(OUT, "habitat.png"))
    print("wrote", path, os.path.getsize(path), "bytes;", st)
