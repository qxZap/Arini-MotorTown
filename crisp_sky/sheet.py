"""Labelled comparison sheets from overnight variant shots (10 Nov 2026), for the user's morning Telegram review.
    python crisp_sky/sheet.py <out.jpg> <title> <shot.jpg>=<label> [...] [--crop x0,y0,x1,y1]
Each tile is the shot (or its crop, scaled up) with the label in a bar on top."""
import sys
from PIL import Image, ImageDraw, ImageFont

a = sys.argv[1:]
crop = None
if "--crop" in a:
    i = a.index("--crop")
    crop = tuple(int(v) for v in a[i + 1].split(","))
    del a[i:i + 2]
out, title, items = a[0], a[1], [x.rsplit("=", 1) for x in a[2:]]
font = ImageFont.truetype("arialbd.ttf", 30)
big = ImageFont.truetype("arialbd.ttf", 38)
TW = 960
tiles = []
for path, label in items:
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    im = im.resize((TW, round(im.height * TW / im.width)), Image.LANCZOS)
    t = Image.new("RGB", (TW, im.height + 48), (20, 20, 24))
    t.paste(im, (0, 48))
    ImageDraw.Draw(t).text((14, 7), label, font=font, fill=(255, 215, 90))
    tiles.append(t)
cols = 2
rows = (len(tiles) + cols - 1) // cols
th = max(t.height for t in tiles)
sheet = Image.new("RGB", (cols * TW + (cols - 1) * 8, 64 + rows * (th + 8)), (10, 10, 12))
ImageDraw.Draw(sheet).text((16, 10), title, font=big, fill=(255, 255, 255))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (TW + 8), 64 + (i // cols) * (th + 8)))
sheet.save(out, quality=88)
print(out, sheet.size)
