"""(copy of weather_radar/render_page.py) Draws map_dump.exe's lists as the game's canvas would (pictures times colour in linear light, shown in sRGB, mixed there):
    python render_page.py <dump dir> <out dir>        -> BT_mapscreen_<name>.png"""
import glob, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); D, O = sys.argv[1:3]
Image.MAX_IMAGE_PIXELS = None; R0 = H + "/../weather_radar/art/T_WX_Atlas.png"; W0 = Image.open(H + "/../../T_WorldMap_Jeju.png").convert("RGBA")
tex = [Image.open(R0).convert("RGBA"), None, None, W0, Image.open(H + "/art/T_MS_Map.png").convert("RGBA"), Image.open(H + "/art/T_MS_Kinds.png").convert("RGBA")]
srgb = lambda v: (v * 12.92 if v <= .0031308 else 1.055 * v ** (1 / 2.4) - .055)
font = {}
for f in sorted(glob.glob(D + "/*.txt")):
    face = os.path.basename(f).startswith("face"); im = Image.new("RGB", (512, 320)) if face else Image.open(H + "/../deck_ui_design/bg_dasa.jpg").convert("RGB").resize((1920, 1080))
    for l in open(f, encoding="utf-8"):
        q = l.rstrip("\n").split(" ")
        if q[0] == "P":
            t = int(q[1]); x, y, w, h, u, v, uw, vh, r, g, b, a, deg = map(float, q[2:15]); W, G = tex[t].size
            k = 4 if t in (0, 5) and max(w, h) < 60 else 1; x0, y0 = math.floor(x) - 1, math.floor(y) - 1
            if t == 0 and u * W < 20 and v * G < 20 and deg == 0:                             # a plain bar
                P = Image.new("L", (math.ceil(w) + 3, math.ceil(h) + 3), 0); X0, Y0, X1, Y1 = x - x0, y - y0, x + w - x0, y + h - y0
                gx = np.clip(np.minimum(np.arange(P.width) + 1, X1) - np.maximum(np.arange(P.width), X0), 0, 1); gy = np.clip(np.minimum(np.arange(P.height) + 1, Y1) - np.maximum(np.arange(P.height), Y0), 0, 1)
                gx, gy = (gx >= .5) * 1., (gy >= .5) * 1.                                     # the GPU covers whole pixels
                al = Image.fromarray((np.outer(gy, gx) * 255).astype(np.uint8)); s = Image.merge("RGBA", [Image.new("L", al.size, 255)] * 3 + [al]); px, py = x0, y0
            else:
                s = tex[t].resize((max(1, round(w * k)), max(1, round(h * k))), Image.BICUBIC, box=(u * W, v * G, (u + uw) * W, (v + vh) * G), reducing_gap=3)
                if deg: s = s.rotate(-deg, Image.BICUBIC, expand=True)
                s = s.resize((max(1, round(s.width / k)), max(1, round(s.height / k))), Image.BOX) if k > 1 else s; px, py = round(x + w / 2 - s.width / 2), round(y + h / 2 - s.height / 2)
            c = [srgb(z) for z in (r, g, b)]; R, Gg, B, A = s.split()
            if min(r, g, b) < .999: R, Gg, B = (z.point(lambda p, m=m: round(p * m)) for z, m in zip((R, Gg, B), c))
            im.paste(Image.merge("RGB", (R, Gg, B)), (px, py), A.point(lambda p: round(p * a)))
        else:
            x, y, size, r, g, b, a = map(float, q[1:8]); al = int(q[8]); s = " ".join(q[9:]); n = round(size * .92, 1)
            font.setdefault(n, ImageFont.truetype(H + "/../deck_ui_design/fonts/Roboto-Regular.ttf", n)); ImageDraw.Draw(im).text((x, y), s, font=font[n], fill=tuple(round(255 * srgb(z)) for z in (r, g, b)), anchor="lmr"[al] + "m")
    (im if face else im.crop((380, 120, 1540, 960))).save(f"{O}/BT_mapscreen_{os.path.basename(f)[:-4]}.png"); print(f)
