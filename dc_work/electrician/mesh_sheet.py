"""joins mesh_blend.py's pictures into Downloads/BT_electric26_cabinet.png"""
import os
from PIL import Image, ImageDraw, ImageFont
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots"); f = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 24)
R = [[("cabinet_closed", "Working: green lamp"), ("cabinet_open", "Fault: red lamp, door open"), ("stand", "The electrician's shop")], [("tower", "Rooftop job: stair tower"), ("sewer_a", "Sewer job: from the ladder"), ("sewer_b", "Sewer job: the panel at the end")]]
rows = []
for r in R:
    ims = [(Image.open(os.path.join(H, n + ".png")).convert("RGB"), t) for n, t in r]; ims = [(i.resize((round(i.width * 760 / i.height), 760)), t) for i, t in ims]
    w = Image.new("RGB", (sum(i.width + 12 for i, _ in ims), 810), "#1c2226"); x = 6
    for i, t in ims: w.paste(i, (x, 44)); ImageDraw.Draw(w).text((x + 6, 8), t, "#eef2f4", f); x += i.width + 12
    rows.append(w)
s = Image.new("RGB", (max(w.width for w in rows), 1620), "#1c2226"); [s.paste(w, (0, i * 810)) for i, w in enumerate(rows)]; s.save(r"C:\Users\Milea\Downloads\BT_electric26_cabinet.png")
