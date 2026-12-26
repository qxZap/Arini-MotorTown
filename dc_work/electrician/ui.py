"""ui.py (26 Dec 2026) -- the repair window's pictures (plugins\\electrician\\*.png), its layout for the plugin
(mt_loader/plugins/electric_ui.inc) and the preview Downloads/BT_electric26_ui.png, put together from the same pictures.
All numbers are pixels at 1080p; the plugin scales by canvas height / 1080. Run: python ui.py
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "lab", "plugin_files", "electrician"); os.makedirs(OUT, exist_ok=True)
INC = os.path.join(HERE, "..", "..", "mt_loader", "plugins", "electric_ui.inc")
SS = 4
W, H = 1090, 690
INK, PANEL, WELL, EDGE, TXT, DIM, AMBER, GREEN, RED = "#14181c", "#20262c", "#2b333a", "#3d4850", "#eef2f4", "#9fb0ba", "#f2a72c", "#3fbf6c", "#e24b3b"
# colour + symbol: the four stay apart for every kind of colour blindness by shape, and by lightness too
CABLE = [("#e8c21a", "tri"), ("#2f7fe0", "ring"), ("#d8432f", "square"), ("#f2f2f2", "cross")]
SLOT = [(232 + i * 116, 96, 100, 132) for i in range(4)]
PLUG = [(238, 322 + i * 76, 60, 60) for i in range(4)]
SOCK = [(622, 322 + i * 76, 60, 60) for i in range(4)]
LEVER, LAMP, CLOSE = (52, 128, 128, 300), (84, 500, 64, 64), (W - 50, 10, 36, 36)
TRAY = [(740 + i * 110, 372, 98, 118) for i in range(3)]


def font(px, bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if bold else "segoeui.ttf"), px)


class Pic:
    def __init__(s, w, h, fill=(0, 0, 0, 0)):
        s.w, s.h = w, h; s.im = Image.new("RGBA", (w * SS, h * SS), fill); s.d = ImageDraw.Draw(s.im)
    def k(s, *v): return [x * SS for x in v]
    def rect(s, x, y, w, h, c, r=0, out=None, t=1): s.d.rounded_rectangle(s.k(x, y, x + w, y + h), r * SS, c, out, int(t * SS))
    def disc(s, x, y, r, c, out=None, t=1): s.d.ellipse(s.k(x - r, y - r, x + r, y + r), c, out, int(t * SS))
    def poly(s, p, c): s.d.polygon([(x * SS, y * SS) for x, y in p], c)
    def line(s, p, c, t): s.d.line([(x * SS, y * SS) for x, y in p], c, int(t * SS), joint="curve")
    def text(s, x, y, t, c, px, bold=False, a="mm"): s.d.text((x * SS, y * SS), t, c, font(px * SS, bold), anchor=a)
    def done(s): return s.im.resize((s.w * 2, s.h * 2), Image.LANCZOS)          # stored at 2x: sharp up to 4K
    def save(s, n): s.done().save(os.path.join(OUT, n + ".png")); return s


def symbol(p, x, y, r, kind, c):
    if kind == "tri": p.poly([(x, y - r), (x + r * 0.95, y + r * 0.72), (x - r * 0.95, y + r * 0.72)], c)
    elif kind == "ring": p.disc(x, y, r, None, c, r * 0.42)
    elif kind == "square": p.rect(x - r * 0.82, y - r * 0.82, r * 1.64, r * 1.64, c)
    else:
        p.line([(x - r * 0.8, y - r * 0.8), (x + r * 0.8, y + r * 0.8)], c, r * 0.5); p.line([(x - r * 0.8, y + r * 0.8), (x + r * 0.8, y - r * 0.8)], c, r * 0.5)


def part(p, kind, x, y, burnt=False):
    """a fuse, relay or transistor centred on x, y (about 60 x 76)"""
    if kind == 0:
        p.rect(x - 9, y - 38, 18, 76, "#b87a3c", 3); p.rect(x - 15, y - 24, 30, 48, "#4a403a" if burnt else "#e9e4d6", 5)
        p.rect(x - 15, y - 5, 30, 10, "#2a2320" if burnt else "#c4402f")
    elif kind == 1:
        for dx in (-16, 0, 16): p.rect(x + dx - 3, y + 22, 6, 16, "#b87a3c")
        p.rect(x - 28, y - 32, 56, 56, "#4d3428" if burnt else "#e08433", 6); p.rect(x - 19, y - 22, 38, 20, "#30241d" if burnt else "#f7efe2", 3)
    else:
        for dx in (-13, 0, 13): p.rect(x + dx - 2, y + 12, 5, 26, "#b9c0c4")
        p.rect(x - 22, y - 38, 44, 20, "#7c868c", 3); p.disc(x, y - 28, 5, "#20262c"); p.rect(x - 24, y - 20, 48, 36, "#30241d" if burnt else "#101316", 4)
        p.rect(x - 14, y - 11, 28, 4, "#4d3428" if burnt else "#cfd6da")
    if burnt:                                                          # scorch + a crack: read by shape, not only by colour
        p.line([(x - 13, y - 27), (x + 5, y - 10), (x - 7, y + 3), (x + 12, y + 22)], "#ff7a2e", 3)
        for dx, dy, r in ((-22, -36, 5), (-13, -45, 7), (0, -52, 5)): p.disc(x + dx, y + dy, r, (150, 150, 150, 150))


def base():
    p = Pic(W, H); p.rect(0, 0, W, H, INK, 14, EDGE, 1.5); p.rect(20, 62, 684, 608, PANEL, 10, EDGE, 1.5)
    for x, y in ((34, 76), (690, 76), (34, 656), (690, 656)): p.disc(x, y, 5, "#59666f"); p.line([(x - 3, y - 3), (x + 3, y + 3)], "#20262c", 1.2)
    p.rect(40, 92, 152, 486, WELL, 8, EDGE); p.text(116, 112, "MAIN", DIM, 15, True); p.text(116, 476, "FEED", DIM, 13, True)
    p.rect(212, 84, 476, 168, WELL, 8, EDGE); p.rect(212, 278, 476, 350, WELL, 8, EDGE)
    p.text(450, 294, "Match the shape", DIM, 14)
    # generic warning mark
    p.poly([(116, 588), (148, 642), (84, 642)], AMBER); p.poly([(120, 600), (107, 622), (115, 622), (111, 637), (126, 616), (118, 616)], INK)
    for x, y, w, h in SLOT: p.rect(x, y, w, h, "#181d21", 6, EDGE)
    p.rect(720, 62, 350, 250, PANEL, 10, EDGE); p.rect(720, 326, 350, 190, PANEL, 10, EDGE); p.text(740, 348, "Your spares", TXT, 16, True, "lm")
    for x, y, w, h in TRAY: p.rect(x, y, w, h, WELL, 8, EDGE)
    p.rect(720, 530, 350, 140, PANEL, 10, EDGE)
    x, y, w, h = CLOSE; p.rect(x, y, w, h, WELL, 6); p.line([(x + 11, y + 11), (x + 25, y + 25)], TXT, 2.5); p.line([(x + 25, y + 11), (x + 11, y + 25)], TXT, 2.5)
    return p


def lever(state):                                                      # on (up) / off (down)
    w, h = LEVER[2:]; p = Pic(w, h); p.rect(34, 20, 60, 260, "#12161a", 8, EDGE)
    p.text(64, 38, "ON", GREEN if state == "on" else DIM, 14, True); p.text(64, 262, "OFF", AMBER if state == "off" else DIM, 14, True)
    y = 88 if state == "on" else 212
    p.rect(57, min(y, 150), 14, abs(y - 150), "#8d989f", 4); p.disc(64, 150, 13, "#59666f"); p.rect(8, y - 19, 112, 38, RED, 10); p.rect(16, y - 13, 96, 8, "#f07b6e", 4)
    return p


def cable_end(i, sock):
    c, s = CABLE[i]; p = Pic(60, 60); p.rect(3, 3, 54, 54, "#12161a", 10, c, 4 if sock else 3)
    if not sock: p.rect(9, 9, 42, 42, c, 6); symbol(p, 30, 30, 13, s, INK)
    else: symbol(p, 30, 30, 13, s, c)
    return p


def jobs():
    p = Pic(860, 610); p.rect(0, 0, 860, 610, INK, 14, EDGE, 1.5)
    for i in range(3): p.rect(20, 62 + i * 178, 820, 166, PANEL, 10, EDGE)
    x, y = 810, 10; p.rect(x, y, 36, 36, WELL, 6); p.line([(x + 11, y + 11), (x + 25, y + 25)], TXT, 2.5); p.line([(x + 25, y + 11), (x + 11, y + 25)], TXT, 2.5)
    return p


def button(c, t): p = Pic(150, 40); p.rect(0, 0, 150, 40, c, 8); p.text(75, 20, t, INK if c != WELL else TXT, 16, True); return p


pics = {"base": base(), "jobs": jobs(), "lever_on": lever("on"), "lever_off": lever("off"), "take": button(AMBER, "Take the job"), "drop": button(WELL, "Leave it")}
for i in range(4): pics[f"plug_{i}"] = cable_end(i, False); pics[f"sock_{i}"] = cable_end(i, True)
for k in range(3):
    for b in (0, 1): p = Pic(100, 132); part(p, k, 50, 72, bool(b)); pics[f"part_{k}_{b}"] = p
for n, c in (("red", RED), ("green", GREEN), ("off", "#4a545b")):
    p = Pic(64, 64); p.disc(32, 32, 30, "#12161a", EDGE, 2); p.disc(32, 32, 20, c); p.disc(26, 25, 6, (255, 255, 255, 90)); pics[f"lamp_{n}"] = p
p = Pic(100, 132); p.rect(2, 2, 96, 128, (0, 0, 0, 0), 7, AMBER, 3); pics["pick"] = p
p = Pic(24, 30); p.poly([(1, 1), (1, 24), (7, 18), (12, 28), (16, 26), (11, 16), (20, 16)], "#ffffff"); p.line([(1, 1), (1, 24), (7, 18), (12, 28), (16, 26), (11, 16), (20, 16), (1, 1)], INK, 1.2); pics["arrow"] = p
for n, p in pics.items(): p.save(n)

r = lambda name, L: f"static const URect {name}[] = {{" + ", ".join("{%d, %d, %d, %d}" % q for q in L) + "};"
hexf = lambda c: "{" + ", ".join("%.3ff" % ((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + ", 1}"
open(INC, "w").write("\n".join(["// GENERATED by dc_work/electrician/ui.py -- edit that, not this", "#pragma once", "struct URect { double x, y, w, h; };",
    f"static const double kWinW = {W}, kWinH = {H}, kJobsW = 860, kJobsH = 610;", r("uSlot", SLOT), r("uPlug", PLUG), r("uSock", SOCK), r("uTray", TRAY),
    r("uOne", [LEVER, LAMP, CLOSE]) + "   // lever, lamp, close", "static const float kCableCol[4][4] = {" + ", ".join(hexf(c) for c, _ in CABLE) + "};",
    "static const struct { const char* n; double w, h; } kPics[] = {" + ", ".join('{"%s", %d, %d}' % (n, p.w, p.h) for n, p in pics.items()) + "};"]) + "\n")

# ---- the preview: five moments of one repair, plus the job list
STEPS = ["Pull the main switch down", "Take out the burnt parts, fit new ones", "Plug the four cables: same shape", "Hold the main switch up for two seconds"]


def shot(step, msg, st, cable, live, have, prog=0, drag=None, pick=None):
    im = pics["base"].done().convert("RGBA"); d = ImageDraw.Draw(im)
    put = lambda n, x, y: im.alpha_composite(pics[n].done(), (int(x * 2), int(y * 2)))
    t = lambda x, y, s, c, px, b=False, a="lm": d.text((x * 2, y * 2), s, c, font(px * 2, b), anchor=a)
    t(24, 32, "Substation 14, Tomis (easy)", TXT, 21, True)
    put("lever_on" if live else "lever_off", *LEVER[:2]); put("lamp_" + ("green" if step == 4 else "red" if live else "off"), *LAMP[:2])
    for i, (k, s) in enumerate(st):
        if s != 2: put(f"part_{k}_{int(s == 1)}", *SLOT[i][:2])
        t(SLOT[i][0] + 50, 238, ("Fuse", "Relay", "Transistor")[k], DIM, 14, False, "mm")
    sock = [2, 0, 3, 1]
    for c, at in enumerate(cable):
        if at is not None: d.line([((PLUG[c][0] + 60) * 2, (PLUG[c][1] + 30) * 2), (SOCK[at][0] * 2, (SOCK[at][1] + 30) * 2)], CABLE[c][0], 16)
    if drag is not None: d.line([((PLUG[drag][0] + 60) * 2, (PLUG[drag][1] + 30) * 2), (1010, 900)], CABLE[drag][0], 16); put("arrow", 505, 450)
    for i in range(4): put(f"plug_{i}", *PLUG[i][:2]); put(f"sock_{sock[i]}", *SOCK[i][:2])
    for i, s in enumerate(STEPS):
        y = 92 + i * 56; c = GREEN if i < step else TXT if i == step else DIM
        d.ellipse([738 * 2, (y - 11) * 2, 760 * 2, (y + 11) * 2], c if i <= step else None, c, 3); t(749, y, "OK" if i < step else str(i + 1), INK if i <= step else c, 11 if i < step else 14, True, "mm")
        words, ln, yy = s.split(), "", y - (10 if len(s) > 34 else 0)
        for w in words:
            if len(ln + w) > 33: t(772, yy, ln, c, 16); yy += 21; ln = ""
            ln += w + " "
        t(772, yy, ln, c, 16)
    for k in range(3):
        put(f"part_{k}_0", TRAY[k][0] - 1, TRAY[k][1] - 16); t(TRAY[k][0] + 49, TRAY[k][1] + 104, f"{have[k]} x", TXT if have[k] else RED, 16, True, "mm")
    if pick is not None: put("pick", TRAY[pick][0] - 1, TRAY[pick][1] - 7)
    for i, m in enumerate(msg.split("|")): t(740, 562 + i * 28, m, TXT, 17)
    if prog: d.rounded_rectangle([44 * 2, 440 * 2, 188 * 2, 452 * 2], 12, "#12161a"); d.rounded_rectangle([44 * 2, 440 * 2, (44 + 144 * prog) * 2, 452 * 2], 12, GREEN)
    return im.resize((W, H), Image.LANCZOS)


G = [(1, 0), (0, 1), (2, 0), (1, 1)]
E1 = [(1, 0), (0, 2), (2, 0), (1, 1)]; F = [(1, 0), (0, 3), (2, 0), (1, 3)]
shots = [shot(0, "The feed is live.|Pull the main switch down first,|or it bites.", G, [None] * 4, True, (2, 1, 0)),
         shot(1, "Pick a spare, then the empty holder.", E1, [None] * 4, False, (2, 1, 0), pick=0),
         shot(2, "Drag each plug to its shape.", F, [1, None, None, None], False, (1, 0, 0), drag=1),
         shot(3, "Hold the main switch up.", F, [1, 3, 0, 2], False, (1, 0, 0), prog=0.6),
         shot(4, "It hums. The lights are back.|Paid 4,200.", F, [1, 3, 0, 2], True, (1, 0, 0))]
jb = pics["jobs"].done(); d = ImageDraw.Draw(jb); t = lambda x, y, s, c, px, b=False, a="lm": d.text((x * 2, y * 2), s, c, font(px * 2, b), anchor=a)
t(24, 32, "Electrician: faults right now", TXT, 21, True)
demo = [("Substation 9, Tomis (easy)", "Burnt relay: old wiring gave up. 63 buildings dark.", "Street cabinet, 140 m north-west of Tomis Tower 1 Lobby.", "Bring 1 relay. Pay 2,450.", "2,190 m"),
        ("Sewer junction 35, Tomis (hard)", "Blown fuse and burnt relay: the drain pump flooded the junction. 98 buildings dark.", "Manhole by Tomis Cityhall. Climb down, follow the tunnel to its end. Bring a light.", "Bring 1 fuse and 1 relay. Pay 8,600.", "2,010 m"),
        ("Roof feeder 36, Tomis (very hard)", "2 blown fuses and dead transistor: salt wind got into the box. 96 buildings dark.", "330 m north-east of Palazu Pizza: the stair tower beside the building goes all the way up.", "Bring 2 fuses and 1 transistor. Pay 14,300.", "2,470 m")]
for i, q in enumerate(demo):
    y = 62 + i * 178; t(40, y + 26, q[0], AMBER, 18, True); t(40, y + 58, q[1], TXT, 15); t(40, y + 84, q[2], DIM, 15); t(40, y + 128, q[3], TXT, 16, True); t(820, y + 26, q[4], DIM, 16, False, "rm")
    jb.alpha_composite(pics["take" if i else "drop"].done(), (670 * 2, (y + 108) * 2))
sheet = Image.new("RGB", (W * 2 + 60, H * 3 + 80), "#5b6a72")
for i, s in enumerate(shots): sheet.paste(s, (20 + (i % 2) * (W + 20), 20 + (i // 2) * (H + 20)), s)
j = jb.resize((860, 610), Image.LANCZOS); sheet.paste(j, (W + 40 + 115, H * 2 + 60 + 40), j)
sheet.save(r"C:\Users\Milea\Downloads\BT_electric26_ui.png")

# ---- two sounds of our own (mono, quiet): the zap and the hum; switches, plugs and the door use the game's own sounds
import numpy as np, wave
def wav(n, x):
    with wave.open(os.path.join(OUT, n), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
q = np.arange(int(44100 * 0.45)) / 44100; rng = np.random.default_rng(4)
wav("zap.wav", 0.30 * rng.uniform(-1, 1, q.size) * (np.sin(2 * np.pi * 50 * q) > 0.2) * np.exp(-q * 7) + 0.15 * np.sign(np.sin(2 * np.pi * 100 * q)) * np.exp(-q * 9))
q = np.arange(int(44100 * 2.6)) / 44100
wav("hum.wav", 0.16 * np.minimum(1, q / 0.5) * np.minimum(1, (2.6 - q) / 0.9) * sum(a * np.sin(2 * np.pi * f * q) for f, a in ((100, 1), (200, .45), (300, .3), (400, .15), (600, .08))))
print("ui ok:", len(pics), "pictures")
