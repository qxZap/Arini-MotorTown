"""T_BT_WeatherRadarIcon.png: the item's icon in the deck gear's style (icon_deck.py)."""
import os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(H, "..", "..", "anchor"))
from icon_deck import *
im = canvas(); d = ImageDraw.Draw(im)
shape(im, "rect", (150, 428, 440, 466), DARK, 8); shape(im, "poly", (232, 432, 358, 432, 338, 372, 252, 372), DARK)        # plate, pedestal
shape(im, "poly", (176, 336, 414, 336, 372, 386, 218, 386), ORANGE)                                                          # band
import math
dome = [(295 + 142 * math.cos(math.radians(a)), 262 - 130 * math.sin(math.radians(a))) for a in range(0, 181, 5)]
shape(im, "poly", [v for p in dome + [(153, 340), (437, 340)] for v in p], WHITE); d.line(s(160, 296, 430, 296), fill=K, width=8 * S)
d.arc(s(196, 160, 330, 290), 190, 265, fill=(205, 210, 216, 255), width=12 * S)
d.line(s(236, 402, 84, 402, 84, 120), fill=K, width=22 * S, joint="curve")                                                   # the wind sensor's arm
shape(im, "ell", (28, 150, 76, 198), DARK); shape(im, "ell", (94, 150, 142, 198), DARK)
shape(im, "poly", (24, 62, 74, 62, 74, 112, 24, 112), ORANGE); d.line(s(60, 88, 150, 88), fill=K, width=14 * S); shape(im, "poly", (138, 66, 176, 88, 138, 110), ORANGE)
im.resize((512, 512), Image.LANCZOS).save(os.path.join(H, "T_BT_WeatherRadarIcon.png"))
