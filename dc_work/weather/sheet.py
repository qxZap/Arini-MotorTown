"""python sheet.py <out.png> <cols> <label:path> ... : a labelled contact sheet"""
import sys
from PIL import Image, ImageDraw, ImageFont
out, cols, items = sys.argv[1], int(sys.argv[2]), [a.rsplit(":", 1) for a in sys.argv[3:]]
W, H = 960, 520; F = ImageFont.truetype("arialbd.ttf", 26)
im = Image.new("RGB", (W * cols, H * -(-len(items) // cols)))
for i, (t, p) in enumerate(items):
    a = Image.open(p).convert("RGB").resize((W, H), Image.LANCZOS); d = ImageDraw.Draw(a)
    d.rectangle((0, H - 38, 20 + d.textlength(t, F), H), fill=(0, 0, 0)); d.text((10, H - 34), t, fill="white", font=F); im.paste(a, (i % cols * W, i // cols * H))
im.save(out)
