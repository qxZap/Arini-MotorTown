# Draws the Capitalist Economy cover image (1280x720).
# Usage: python make_cover.py <out.png>
import math, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1280, 720
F = r"C:\Windows\Fonts"
def font(name, size): return ImageFont.truetype(f"{F}\\{name}", size)

img = Image.new("RGB", (W, H))
px = img.load()
for y in range(H):                      # night-blue to deep green gradient
    t = y / H
    for x in range(W):
        u = x / W
        px[x, y] = (int(12 + 10 * u), int(22 + 30 * t + 10 * u), int(38 + 20 * (1 - t)))
d = ImageDraw.Draw(img, "RGBA")

# map grid on the right half
for gx in range(640, W, 40): d.line([(gx, 0), (gx, H)], fill=(255, 255, 255, 12))
for gy in range(0, H, 40): d.line([(640, gy), (W, gy)], fill=(255, 255, 255, 12))

# winding road between two delivery points, and the straight line pay now follows
A, B = (720, 560), (1170, 170)
road = []
for i in range(201):
    t = i / 200
    off = 150 * math.sin(t * math.pi * 2) * math.sin(t * math.pi)  # S-bend, zero at both pins
    nx, ny = -(B[1] - A[1]), B[0] - A[0]; L = math.hypot(nx, ny)
    x = A[0] + (B[0] - A[0]) * t + off * nx / L
    y = A[1] + (B[1] - A[1]) * t + off * ny / L
    road.append((x, y))
d.line(road, fill=(70, 80, 95, 255), width=22, joint="curve")
d.line(road, fill=(120, 130, 145, 255), width=16, joint="curve")
for i in range(0, 200, 8): d.line(road[i:i + 4], fill=(240, 220, 120, 200), width=2)

glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
g = ImageDraw.Draw(glow)
g.line([A, B], fill=(80, 255, 170, 255), width=10)
img.paste(glow.filter(ImageFilter.GaussianBlur(8)), (0, 0), glow.filter(ImageFilter.GaussianBlur(8)))
n = 22
for i in range(n):
    if i % 2: continue
    p = (A[0] + (B[0] - A[0]) * i / n, A[1] + (B[1] - A[1]) * i / n)
    q = (A[0] + (B[0] - A[0]) * (i + 1) / n, A[1] + (B[1] - A[1]) * (i + 1) / n)
    d.line([p, q], fill=(110, 255, 185, 255), width=5)

def pin(c, label, left=False):
    x, y = c
    d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(255, 196, 0, 255), outline=(30, 30, 30, 255), width=3)
    d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(30, 30, 30, 255))
    f = font("segoeuib.ttf", 22)
    tx = x - 24 - d.textlength(label, font=f) if left else x + 24
    d.text((tx, y - 46 if left else y + 18), label, font=f, fill=(255, 255, 255, 230))
pin(A, "Pickup"); pin(B, "Drop-off", left=True)
d.text((905, 395), "paid by the straight line", font=font("segoeuii.ttf", 22), fill=(130, 255, 195, 255))

# title block
d.text((70, 70), "MOTOR TOWN", font=font("segoeuib.ttf", 26), fill=(255, 196, 0, 255))
d.text((66, 100), "Capitalist", font=font("segoeuib.ttf", 86), fill=(255, 255, 255, 255))
d.text((66, 190), "Economy", font=font("segoeuib.ttf", 86), fill=(255, 255, 255, 255))
d.text((70, 300), "A tiny DLL. No paks to collide, no UE4SS.", font=font("segoeui.ttf", 24), fill=(200, 215, 230, 255))

bullets = ["Cargo pay by straight-line distance",
           "Weight, size and fragility count",
           "One key sends your vehicles home"]
for i, b in enumerate(bullets):
    y = 360 + i * 46
    d.ellipse([72, y + 10, 84, y + 22], fill=(80, 255, 170, 255))
    d.text((98, y), b, font=font("segoeui.ttf", 26), fill=(235, 240, 245, 255))

def key(x, y, label, w):
    d.rounded_rectangle([x, y + 6, x + w, y + 66], 12, fill=(15, 15, 20, 255))
    d.rounded_rectangle([x, y, x + w, y + 60], 12, fill=(235, 238, 242, 255), outline=(120, 125, 135, 255), width=2)
    tw = d.textlength(label, font=font("segoeuib.ttf", 28))
    d.text((x + (w - tw) / 2, y + 10), label, font=font("segoeuib.ttf", 28), fill=(25, 28, 35, 255))
key(70, 535, "Ctrl", 110)
d.text((196, 543), "+", font=font("segoeuib.ttf", 34), fill=(255, 255, 255, 255))
key(232, 535, "F10", 100)
d.text((352, 548), "despawn all but your campers", font=font("segoeui.ttf", 24), fill=(200, 215, 230, 255))

img.save(sys.argv[1])
print("wrote", sys.argv[1])
