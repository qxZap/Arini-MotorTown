"""python before_after.py <old renders> <new renders> <out.png>  (model_check.py ... cyc [old] / cyc / cyc coats Horse)"""
import sys
from PIL import Image, ImageDraw, ImageFont
o, n, out = sys.argv[1:]; F = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s); w, h = 480, 380; X, Y = 90, 90
cols = [("Old model (with its colours)", o, "q"), ("New", n, "q"), ("New, side", n, "side"), ("New, head", n, "head"), ("New, running", n, "run1"), ("New, running", n, "run4")]
names = "Horse Deer Fox Wolf Bear Tiger Boar".split(); W = Image.new("RGB", (X + 6 * (w + 6), Y + 7 * (h + 6) + 60 + h), (24, 27, 32)); d = ImageDraw.Draw(W)
d.text((X, 10), "Wildlife: old and new models, same bones and the same running. Drawn offline in Blender, not in the game.", font=F(28), fill="white")
for i, (t, _, _) in enumerate(cols): d.text((X + i * (w + 6), 52), t, font=F(24), fill=(255, 205, 100))
for r, a in enumerate(names):
    t = Image.new("RGB", (h, 40), (24, 27, 32)); ImageDraw.Draw(t).text((h // 2, 20), a, font=F(28), fill="white", anchor="mm"); W.paste(t.rotate(90, expand=True), (30, Y + r * (h + 6)))
    for i, (_, p, v) in enumerate(cols): W.paste(Image.open(f"{p}/{a}_{v}.png").convert("RGB"), (X + i * (w + 6), Y + r * (h + 6)))
y = Y + 7 * (h + 6) + 50; d.text((X, y - 42), "Horse coats (picked at random for each horse; needs the new plugin file)", font=F(24), fill=(255, 205, 100))
for i, c in enumerate("Bay Chestnut Black Grey Palomino Pinto".split()):
    W.paste(Image.open(f"{n}/Horse_coat_{c}.png").convert("RGB"), (X + i * (w + 6), y)); d.text((X + i * (w + 6) + 10, y + 6), c, font=F(22), fill=(20, 20, 20))
W.save(out)
