"""python sheet.py out.png cols a.png b.png ... : contact sheet"""
import sys; from PIL import Image, ImageDraw
o, c, F = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; I = [Image.open(f).convert("RGB") for f in F]; w, h = I[0].size
s = Image.new("RGB", (c * w, -(-len(I) // c) * h), "white"); d = ImageDraw.Draw(s)
for k, m in enumerate(I): s.paste(m.resize((w, h)), (k % c * w, k // c * h)); d.text((k % c * w + 8, k // c * h + 6), F[k].replace("\\", "/").split("/")[-1][:-4], fill="black", font_size=26)
s.thumbnail((2400, 2400)); s.save(o)
