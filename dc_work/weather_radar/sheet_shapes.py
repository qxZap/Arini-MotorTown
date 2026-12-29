"""ten real storms side by side from radar_dump.exe's shape_*: python sheet_shapes.py <captions.txt (its SHAPE lines)> <out.png>"""
import sys, re, os
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); W = 460; f = ImageFont.truetype(H + "/../deck_ui_design/fonts/Roboto-Regular.ttf", 22)
L = [l.split(" ", 2) for l in open(sys.argv[1]) if l.startswith("SHAPE")]; S = Image.new("RGB", (5 * W + 60, 2 * 500 + 30), (24, 26, 30)); d = ImageDraw.Draw(S)
for _, i, cap in L:
    i = int(i); im = Image.open(f"{H}/out/BT_weatherradar_shape_{i}.png").crop((40, 86, 800, 800)).resize((W, 432), Image.LANCZOS); x, y = 10 + i % 5 * (W + 10), 10 + i // 5 * 505
    S.paste(im, (x, y)); d.text((x + W / 2, y + 455), cap.strip(), font=f, fill=(242, 243, 245), anchor="mm")
S.save(sys.argv[2])
