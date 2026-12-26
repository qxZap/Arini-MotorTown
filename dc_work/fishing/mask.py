"""T_BT_NetMask.png: the netting's opacity mask (diamond twine, alpha = twine). python mask.py <out.png>"""
import sys
import numpy as np
from PIL import Image
size, lines = 256, 0.12   # 21 Dec AC: thicker twine, so it survives the mips at range
y, x = np.mgrid[0:size, 0:size] / size
d1 = np.abs(((x + y) % 0.5) - 0.25) / 0.25
d2 = np.abs(((x - y) % 0.5) - 0.25) / 0.25
a = np.clip((np.maximum(d1, d2) - (1 - lines * 2)) / (lines * 2), 0, 1)
assert 0.1 < a.mean() < 0.5, a.mean()
Image.fromarray(np.stack([a * 255] * 4, -1).astype("uint8"), "RGBA").save(sys.argv[1])
print("mask", sys.argv[1], round(float(a.mean()), 3))
