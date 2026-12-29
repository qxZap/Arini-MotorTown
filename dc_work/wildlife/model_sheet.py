"""python model_sheet.py <dir of model_check.py> <out.png> [names]: one row per animal"""
import sys, os
from PIL import Image
d, o = sys.argv[1:3]; ns = sys.argv[3:]; V = ["side", "front", "q", "back"]
W = Image.new("RGB", (480 * 4, len(ns) * (380 + 253)))
for r, n in enumerate(ns):
    for i, v in enumerate(V): W.paste(Image.open(f"{d}/{n}_{v}.png").convert("RGB"), (480 * i, r * 633))
    for i in range(6): W.paste(Image.open(f"{d}/{n}_run{i}.png").convert("RGB").resize((320, 253)), (320 * i, r * 633 + 380))
W.save(o)
