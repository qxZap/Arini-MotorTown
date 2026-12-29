"""sheet.py out.jpg shot shot ... : this session's pictures on one sheet, 640 wide each (names without the time are looked up, newest first)"""
import sys, glob, os
from PIL import Image, ImageDraw
D = r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins\logs\autobench"
F = [max(glob.glob(f"{D}\\*_{n}.png"), key=os.path.getmtime) for n in sys.argv[2:]]; W, H = 760, 412
S = Image.new("RGB", (W * 2, H * ((len(F) + 1) // 2)))
for i, f in enumerate(F): S.paste(Image.open(f).convert("RGB").resize((W, H)), (i % 2 * W, i // 2 * H)); ImageDraw.Draw(S).text((i % 2 * W + 6, i // 2 * H + 4), sys.argv[2 + i], fill="yellow")
S.save(sys.argv[1], quality=82)
