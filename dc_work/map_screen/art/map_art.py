"""The Map Screen's pictures (29 Dec 2026):  python dc_work/map_screen/art/map_art.py
  T_MS_Kinds.png  what you drive, seen from above, pointing right (= world yaw 0): car, truck, boat, plane, helicopter, motorbike, on foot (map_page.hpp Kind); 1024 x 128
  T_MS_Map.png    the game's world map picture at 4096 px, for the device's own small screen (rerun after a new T_WorldMap_Jeju.png)
  T_BT_MapScreenIcon.png  the item's icon"""
import math, os, sys
from PIL import Image, ImageDraw
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, "..", "..", ".."))
k = 8; big = Image.new("RGBA", (1024 * k, 128 * k), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
W, D, G = (245, 246, 248, 255), (40, 44, 52, 255), (150, 156, 166, 255); cell = 0
def P(l): return [((cell * 128 + 64 + x) * k, (64 + y) * k) for x, y in l]
def poly(l, c=W): d.polygon(P(l), fill=c)
def rr(x0, y0, x1, y1, r, c=W): a, b = P([(x0, y0), (x1, y1)]); d.rounded_rectangle([*a, *b], r * k, fill=c)
def ell(x, y, a, b, c=W): p, q = P([(x - a, y - b), (x + a, y + b)]); d.ellipse([*p, *q], fill=c)
def mir(l): return l + [(x, -y) for x, y in reversed(l)]
# car: body, glass, lamps
for x in (-30, 28):
    for y in (-25, 25): rr(x - 9, y - 4, x + 9, y + 4, 3, D)
rr(-52, -24, 52, 24, 15); poly(mir([(12, -19), (24, -15)]), D); poly(mir([(-34, -15), (-24, -18)]), D); rr(-20, -21, 8, -17, 2, D); rr(-20, 17, 8, 21, 2, D)
# truck: cab and box
cell = 1
for x in (-42, -28, 36):
    for y in (-25, 25): rr(x - 7, y - 4, x + 7, y + 4, 3, D)
rr(-58, -24, 26, 24, 4); rr(30, -23, 56, 23, 8); poly(mir([(43, -19), (51, -16)]), D); rr(24, -8, 32, 8, 1, G)
for x in (-44, -30, -16, -2, 12): rr(x - 1, -20, x + 1, 20, 0, G)
# boat
cell = 2; hull = [(-54, -20), (10, -23), (34, -17), (48, -8), (58, 0)]; poly(mir(hull)); poly(mir([(-46, -13), (10, -15), (28, -11), (40, 0)]), G); rr(-22, -11, 10, 11, 4); rr(4, -9, 9, 9, 2, D)
# plane
cell = 3; poly([(8, -8), (-8, -58), (-20, -58), (-12, -8), (-12, 8), (-20, 58), (-8, 58), (8, 8)]); poly([(-42, -5), (-52, -22), (-60, -22), (-55, 0), (-60, 22), (-52, 22), (-42, 5)])
rr(-54, -7, 54, 7, 7); ell(42, 0, 15, 7); poly(mir([(43, -5), (50, -3.5)]), D)
# helicopter: rotor behind, cabin, boom
cell = 4
for a in (35, 125): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); d.line(P([(8 - 54 * c, -54 * s), (8 + 54 * c, 54 * s)]), fill=G, width=6 * k)
rr(-60, -4, 0, 4, 3); rr(-62, -15, -54, 15, 3); ell(12, 0, 28, 18); poly(mir([(24, -12), (33, -9), (37, 0)]), D); ell(8, 0, 6, 6, D)
# motorbike
cell = 5; rr(-48, -5, -18, 5, 5, D); rr(18, -5, 48, 5, 5, D); rr(-34, -8, 28, 8, 8); rr(16, -25, 23, 25, 3); ell(-8, 0, 13, 15, G); ell(-4, 0, 9, 9)
# on foot
cell = 6; rr(-14, -34, 14, 34, 14); ell(0, 0, 17, 17, D); ell(0, 0, 13, 13)
o = big.resize((1024, 128), Image.LANCZOS); o.save(H + "/T_MS_Kinds.png")
for i in range(7): b = o.crop((i * 128, 0, i * 128 + 128, 128)).getchannel("A").point(lambda v: 255 * (v > 8)).getbbox(); assert b[0] >= 1 and b[1] >= 1 and b[2] <= 127 and b[3] <= 127, (i, b)      # nothing runs into its neighbour
Image.MAX_IMAGE_PIXELS = None; m = Image.open(ROOT + "/T_WorldMap_Jeju.png").convert("RGB").resize((4096, 4096), Image.LANCZOS); m.save(H + "/T_MS_Map.png")
# the icon: the unit's front with a piece of the map on it
sys.path.insert(0, os.path.join(H, "..", "..", "anchor")); import icon_deck as I
im = I.canvas(); I.shape(im, "rect", (150, 420, 362, 462), I.DARK, 8); I.shape(im, "poly", (228, 424, 284, 424, 276, 330, 236, 330), I.DARK); I.shape(im, "rect", (44, 70, 468, 350), I.BLACK, 26)
import json; B = json.load(open(ROOT + "/worldmap_bounds.json")); x, y = [(v - B[a]) / (B["max_x"] - B["min_x"]) * 4096 for v, a in ((-170000, "min_x"), (560000, "min_y"))]
s = m.crop((int(x - 250), int(y - 153), int(x + 250), int(y + 153))).resize((372 * I.S, 228 * I.S), Image.LANCZOS); im.paste(s, (70 * I.S, 96 * I.S))
dr = ImageDraw.Draw(im); q = [(256 + 62 * math.cos(a) * r, 210 + 62 * math.sin(a) * r) for a, r in ((-.9, 1), (math.pi - .9 + .75, 1), (math.pi - .9, .45), (math.pi - .9 - .75, 1))]; dr.polygon([v * I.S for p in q for v in p], fill=I.ORANGE); dr.line([v * I.S for p in q + q[:2] for v in p], fill=I.K, width=11 * I.S, joint="curve")
im.resize((512, 512), Image.LANCZOS).save(H + "/T_BT_MapScreenIcon.png"); print("art ok")
