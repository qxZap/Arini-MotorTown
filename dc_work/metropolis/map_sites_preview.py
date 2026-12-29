"""29 Dec 2026: before / after crops of the places map_paint.py added, on the current T_WorldMap_Jeju.png (never written).
    python dc_work/metropolis/map_sites_preview.py [out.png]"""
import json, os, sys, time
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path.insert(0, H)
import map_paint as M
Image.MAX_IMAGE_PIXELS = None
b = json.load(open(R + "/worldmap_bounds.json")); u = b["uu_per_px"]; im = Image.open(R + "/T_WorldMap_Jeju.png").convert("RGBA")
to = lambda x, y: ((x - b["min_x"]) / u, (y - b["min_y"]) / u)
S = [("American dealer", -2159584, -1357672, 60), ("European dealer", -2344239, -1197147, 60), ("Police station + uniform shop", -2181680, -1279384, 60), ("Restaurants", -2120300, -1273700, 60),
     ("Airport", -1862000, -1570000, 150), ("Agigea shops", -2338740, -1483567, 60), ("Repair shop Tomis", -2049306, -1282401, 60), ("Tin mine", -1171503, 454848, 60), ("Concentrator", -1048103, 184448, 60)]
cut = lambda: [im.crop([int(to(x, y)[0]) - w, int(to(x, y)[1]) - w, int(to(x, y)[0]) + w, int(to(x, y)[1]) + w]).convert("RGB").resize((420, 420), Image.NEAREST) for _, x, y, w in S]
a = cut(); t = time.time(); n = M.paint(im, to, u); print(n, "shapes", round(time.time() - t), "s"); c = cut()
F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 20); o = Image.new("RGB", (430 * len(S), 910), (20, 22, 28)); d = ImageDraw.Draw(o)
for i, s in enumerate(S):
    d.text((i * 430 + 8, 6), s[0], font=F, fill=(240, 240, 240)); o.paste(a[i], (i * 430, 34)); o.paste(c[i], (i * 430, 474)); d.text((i * 430 + 8, 40), "before", font=F, fill=(255, 220, 90)); d.text((i * 430 + 8, 480), "after", font=F, fill=(255, 220, 90))
o.save(sys.argv[1] if len(sys.argv) > 1 else "C:/Users/Milea/Downloads/BT_map29b_before_after.png")
