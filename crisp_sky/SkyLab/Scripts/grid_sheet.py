"""Grid comparison sheet (21 Nov 2026): rows = <time>__<view>, columns = variants, from Saved/final3-style shots
named <variant>__<time>__<view>.png.
    python grid_sheet.py <shots dir> <out.jpg> <title> --cols v1=Label,v2=Label --rows night__f10_down,... [--w 480]"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
d, out, title = Path(a[0]), a[1], a[2]
opt = dict(zip(a[3::2], a[4::2]))
cols = [c.split("=", 1) for c in opt["--cols"].split(",")]
rows = opt["--rows"].split(",")
W = int(opt.get("--w", 480))
H = W * 9 // 16
L, T = 170, 90
f = ImageFont.truetype("arialbd.ttf", 20)
sheet = Image.new("RGB", (L + len(cols) * (W + 4), T + len(rows) * (H + 4)), (12, 12, 14))
g = ImageDraw.Draw(sheet)
g.text((10, 10), title, font=ImageFont.truetype("arialbd.ttf", 28), fill=(255, 255, 255))
for j, (_, lab) in enumerate(cols):
    g.text((L + j * (W + 4) + 6, T - 30), lab, font=f, fill=(255, 215, 90))
for i, r in enumerate(rows):
    g.text((8, T + i * (H + 4) + H // 2 - 22), r.replace("__", "\n"), font=f, fill=(200, 200, 200))
    for j, (v, _) in enumerate(cols):
        p = d / ("%s__%s.png" % (v, r))
        if p.exists():
            sheet.paste(Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS), (L + j * (W + 4), T + i * (H + 4)))
sheet.save(out, quality=90)
print(out, sheet.size)
