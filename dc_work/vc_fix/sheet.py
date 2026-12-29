# out/*_0.png (as shipped) over out/*_1.png (fixed) -> BT_vc_before_after.png
from PIL import Image, ImageDraw, ImageFont
H = "D:/MTLiveMap/dc_work/vc_fix/out/"; W, G, T = 480, 14, 40; F = lambda s: ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf", s)
N = [("crane_small", "Net crane, small"), ("crane_big", "Net crane, big"), ("roller", "Net roller"), ("winches", "Anchor winches S / M / L"), ("compressor", "Dive compressor"), ("trawl", "Trawl net"),
     ("sack", "Catch sack"), ("parachute", "Parachute (Explorer)"), ("exitems", "Chute pack, map, tracker (Explorer)"), ("deer", "Deer"), ("fox", "Fox"), ("tiger", "Tiger")]
h = W * 3 // 4; R = T + 2 * h + 34; S = Image.new("RGB", (70 + 6 * (W + G), 70 + 2 * R), (24, 27, 31)); d = ImageDraw.Draw(S); d.text((74, 14), "Now in game (top) and with the paint fixed (bottom). Drawn offline from the game's own models, same light and angle.", font=F(30), fill=(235, 235, 235))
for i, (k, t) in enumerate(N):
    x, y = 70 + i % 6 * (W + G), 70 + i // 6 * R; d.text((x + 4, y + 2), t, font=F(24), fill=(255, 205, 110))
    for a in (0, 1): S.paste(Image.open(f"{H}{k}_{a}.png").convert("RGB").resize((W, h), 3), (x, y + T + a * (h + 6)))
for r in (0, 1):
    for a, t in ((0, "NOW"), (1, "FIXED")):
        L = Image.new("RGB", (h, 60), (24, 27, 31)); ImageDraw.Draw(L).text((h // 2, 28), t, font=F(30), fill=(235, 235, 235), anchor="mm"); S.paste(L.rotate(90, expand=True), (4, 70 + r * R + T + a * (h + 6)))
S.save(H + "BT_vc_before_after.png"); print(S.size)
