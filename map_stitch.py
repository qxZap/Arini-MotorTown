"""Stitch map.py's tiles into map.png (24 Dec 2026). Runs in plain Python: the editor's has no PIL.

    python map_stitch.py <tile dir>

<tile dir>/tiles.json (written by map.py) lists every tile PNG, where its crop goes, and the final size. The result is
written to map.png.tmp, re-opened and checked, and only then renamed over map.png (os.replace: a hard-linked map.png gets
a new file, the old one is never truncated). map_bounds.json is written the same way, after map.png, so the two never
disagree. Exit code 0 only when both are in place.
"""
import json
import os
import sys

from PIL import Image

Image.MAX_IMAGE_PIXELS = None       # a 12k map is no decompression bomb


def stitch(tile_dir):
    with open(os.path.join(tile_dir, "tiles.json"), encoding="utf-8") as fh:
        man = json.load(fh)
    n, margin, out_dir = man["size_px"], man["margin_px"], man["out_dir"]
    img = Image.new("RGB", (n, n))
    for t in man["tiles"]:
        with Image.open(os.path.join(tile_dir, t["file"])) as im:
            im = im.convert("RGB")
            assert im.size == (man["rt_px"], man["rt_px"]), f"{t['file']}: {im.size}, expected {man['rt_px']}"
            # a tile that is all black is a capture that did not render (the sea plane alone would be magenta)
            assert max(hi for _, hi in im.getextrema()) > 8, f"{t['file']} is black: the capture did not render"
            w, h = min(man["tile_px"], n - t["x"]), min(man["tile_px"], n - t["y"])
            img.paste(im.crop((margin, margin, margin + w, margin + h)), (t["x"], t["y"]))
    png = os.path.join(out_dir, "map.png")
    tmp = png + ".tmp"
    img.save(tmp, "PNG")
    with Image.open(tmp) as chk:
        chk.load()                                   # decodes every row: a truncated file fails here
        assert chk.size == (n, n), f"{tmp}: {chk.size}"
    os.replace(tmp, png)
    bp = os.path.join(out_dir, "map_bounds.json")
    with open(bp + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(man["bounds"], fh, indent=2)
    os.replace(bp + ".tmp", bp)
    print(f"[map_stitch] {len(man['tiles'])} tiles -> {png} ({n}x{n})")


def _selftest():
    import tempfile
    d = tempfile.mkdtemp()
    tiles, rt, m, T, n = [], 12, 2, 8, 13          # 2x2 tiles, the last row/column partial
    full = Image.new("RGB", (n + 2 * m + T, n + 2 * m + T))
    full.putdata([((x * 7) % 256, (y * 11) % 256, 100) for y in range(full.size[1]) for x in range(full.size[0])])
    for j in range(2):
        for i in range(2):
            x, y = i * T, j * T
            f = f"t_{j}_{i}.png"
            full.crop((x, y, x + rt, y + rt)).save(os.path.join(d, f))   # tile pixel m = map pixel x
            tiles.append({"file": f, "x": x, "y": y})
    json.dump({"size_px": n, "margin_px": m, "tile_px": T, "rt_px": rt, "out_dir": d, "tiles": tiles,
               "bounds": {"size_px": n}}, open(os.path.join(d, "tiles.json"), "w"))
    stitch(d)
    out = Image.open(os.path.join(d, "map.png"))
    assert out.size == (n, n) and out.tobytes() == full.crop((m, m, m + n, m + n)).tobytes()
    print("[map_stitch] self-test ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        _selftest()
    elif len(sys.argv) == 2:
        stitch(sys.argv[1])
    else:
        sys.exit(__doc__)
