"""ui.py (26 Dec 2026, round 2 on 27 Dec) -- the repair window's pictures (plugins\\electrician\\*.png), its layout for the plugin
(mt_loader/plugins/electric_ui.inc) and the previews Downloads/BT_electric27_ui_*.png, put together from the same pictures.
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
TABS = [(222 + i * 92, 284, 88, 30) for i in range(4)]
TESTER = (596, 284, 84, 30)
JW, JH, ROWS, ROW0, ROWH = 760, 640, 10, 58, 54
JCLOSE = (JW - 46, 10, 36, 36)
def slots(n):                                                          # 4 big holders, or 8 / 10 small ones in two rows; electric_hud.hpp slotAt is the same
    if n == 4: return SLOT
    w = 460 / (n // 2); return [(220 + i % (n // 2) * w, 90 + i // (n // 2) * 80, w - 8, 74) for i in range(n)]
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
    # generic warning mark
    p.poly([(116, 588), (148, 642), (84, 642)], AMBER); p.poly([(120, 600), (107, 622), (115, 622), (111, 637), (126, 616), (118, 616)], INK)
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


def cable_end(c, sh, sock):
    c, s = CABLE[c][0], CABLE[sh][1]; p = Pic(60, 60); p.rect(3, 3, 54, 54, "#12161a", 10, c, 4 if sock else 3)
    if not sock: p.rect(9, 9, 42, 42, c, 6); symbol(p, 30, 30, 13, s, INK)
    else: symbol(p, 30, 30, 13, s, c)
    return p


def cross(p, r): x, y, _, _ = r; p.rect(x, y, 36, 36, WELL, 6); p.line([(x + 11, y + 11), (x + 25, y + 25)], TXT, 2.5); p.line([(x + 25, y + 11), (x + 11, y + 25)], TXT, 2.5)
def plate(w, h, c, out=None, r=7): p = Pic(w, h); p.rect(0.5, 0.5, w - 1, h - 1, c, r, out, 1.5); return p
def button(c, t): p = plate(96, 34, c); p.text(48, 17, t, INK if c != WELL else TXT, 15, True); return p


pics = {"base": base(), "jobs": plate(JW, JH, INK, EDGE, 14), "row": plate(720, 48, PANEL, EDGE), "row_on": plate(720, 48, "#33301f", AMBER), "lever_on": lever("on"), "lever_off": lever("off"),
        "take": button(AMBER, "Take"), "drop": button(WELL, "Drop"), "well": plate(100, 132, "#181d21", EDGE, 6), "well_s": plate(106, 74, "#181d21", EDGE, 6),
        "tab": plate(88, 30, "#181d21", EDGE), "tab_on": plate(88, 30, "#3d4850", TXT), "tool": plate(84, 30, "#181d21", AMBER), "tool_on": plate(84, 30, AMBER)}
cross(pics["jobs"], JCLOSE)
for c in range(4):
    for h in range(4): pics[f"plug_{c}{h}"] = cable_end(c, h, False); pics[f"sock_{c}{h}"] = cable_end(c, h, True)
for k in range(3):
    for b in (0, 1): p = Pic(100, 132); part(p, k, 50, 72, bool(b)); pics[f"part_{k}_{b}"] = p
for n, c in (("red", RED), ("green", GREEN), ("off", "#4a545b")):
    p = Pic(64, 64); p.disc(32, 32, 30, "#12161a", EDGE, 2); p.disc(32, 32, 20, c); p.disc(26, 25, 6, (255, 255, 255, 90)); pics[f"lamp_{n}"] = p
p = Pic(100, 132); p.rect(2, 2, 96, 128, (0, 0, 0, 0), 7, AMBER, 3); pics["pick"] = p
p = Pic(60, 60); p.rect(1, 1, 58, 58, (0, 0, 0, 0), 11, "#ffffff", 3); pics["clip"] = p                       # the tester's clip on a cable
p = Pic(24, 24); p.disc(12, 12, 11, GREEN, INK, 1.5); pics["tag"] = p                                        # a found pair, numbered at both ends
p = Pic(24, 24); p.disc(12, 12, 11, "#59666f", INK, 1.5); p.line([(8, 8), (16, 16)], INK, 2.5); p.line([(16, 8), (8, 16)], INK, 2.5); pics["no"] = p
p = Pic(24, 30); p.poly([(1, 1), (1, 24), (7, 18), (12, 28), (16, 26), (11, 16), (20, 16)], "#ffffff"); p.line([(1, 1), (1, 24), (7, 18), (12, 28), (16, 26), (11, 16), (20, 16), (1, 1)], INK, 1.2); pics["arrow"] = p
for n, p in pics.items(): p.save(n)

# the pictures for the game's world map (map_mark.hpp): mark.png is the Electrician's, drawn about 30 px across; the hatched circle.png is the Explorer's
def circle(px=512, c=(242, 120, 20)):
    k = 2; n = px * k; im = Image.new("RGBA", (n, n), c + (0,)); d = ImageDraw.Draw(im); m = Image.new("L", (n, n), 0); e = 6 * k; ImageDraw.Draw(m).ellipse((e, e, n - e, n - e), 255)
    h = Image.new("RGBA", (n, n), c + (36,)); hd = ImageDraw.Draw(h)
    for x in range(-n, n, 34 * k): hd.line([(x, n), (x + n, 0)], c + (190,), 9 * k)
    im.paste(h, (0, 0), m); d.ellipse((e, e, n - e, n - e), None, c + (255,), 13 * k); return im.resize((px, px), Image.LANCZOS)
circle().save(os.path.join(OUT, "circle.png"))
def mark(px=256):                                                      # an open ring with a bolt, so the icon under it still shows
    n = px * 4; q = n / 100; im = Image.new("RGBA", (n, n), (255, 120, 0, 0)); d = ImageDraw.Draw(im); ring = lambda e, w, c: d.ellipse((e * q, e * q, n - e * q, n - e * q), None, c, int(w * q))
    ring(1, 17, INK); ring(4, 11, "#ff7a10"); bolt = [(57, 18), (30, 54), (47, 54), (41, 82), (70, 43), (52, 43)]; b = [(x * q, y * q) for x, y in bolt]
    d.line(b + b[:2], INK, int(9 * q), "curve"); d.polygon(b, "#ffe14a"); return im.resize((px, px), Image.LANCZOS)
mark().save(os.path.join(OUT, "mark.png"))

r = lambda name, L: f"static const URect {name}[] = {{" + ", ".join("{%d, %d, %d, %d}" % q for q in L) + "};"
hexf = lambda c: "{" + ", ".join("%.3ff" % ((int(c[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)) + ", 1}"
open(INC, "w").write("\n".join(["// GENERATED by dc_work/electrician/ui.py -- edit that, not this", "#pragma once", "struct URect { double x, y, w, h; };",
    f"static const double kWinW = {W}, kWinH = {H}, kJobsW = {JW}, kJobsH = {JH}, kRow0 = {ROW0}, kRowH = {ROWH}; static const int kRows = {ROWS};",
    r("uSlot", SLOT), r("uPlug", PLUG), r("uSock", SOCK), r("uTray", TRAY), r("uTab", TABS),
    r("uOne", [LEVER, LAMP, CLOSE, TESTER, JCLOSE]) + "   // lever, lamp, close, tester, the job list's close", "static const float kCableCol[4][4] = {" + ", ".join(hexf(c) for c, _ in CABLE) + "};",
    "static const struct { const char* n; double w, h; } kPics[] = {" + ", ".join('{"%s", %d, %d}' % (n, p.w, p.h) for n, p in pics.items()) + "};"]) + "\n")

# ---- the previews: the same pictures at the places electric_hud.hpp puts them
STEPS = ["Main switch down", "Replace the burnt parts", "Connect the cables", "Hold the main switch up"]
NAMES = ["Mains", "Branch A", "Branch B", "Branch C"]


def shot(title, step, msg, st, board, live, have, tabs=1, at=0, done=(), prog=0, drag=None, pick=None, tester=False, clip=None):
    """board = (look of the cables [(c, s)], look of the terminals, where each cable is, found {cable: terminal}, silent terminals of the clipped cable)"""
    im = pics["base"].done().convert("RGBA"); d = ImageDraw.Draw(im)
    def put(n, x, y, w=0, h=0):
        q = pics[n].done(); q = q.resize((int(w * 2), int(h * 2)), Image.LANCZOS) if w else q; im.alpha_composite(q, (int(x * 2), int(y * 2)))
    t = lambda x, y, s, c, px, b=False, a="lm": d.text((x * 2, y * 2), s, c, font(px * 2, b), anchor=a)
    t(24, 32, title, TXT, 21, True); put("lever_on" if live else "lever_off", *LEVER[:2]); put("lamp_" + ("green" if step == 4 else "red" if live else "off"), *LAMP[:2])
    for (k, s), (x, y, w, h) in zip(st, slots(len(st))):
        put("well" if len(st) == 4 else "well_s", x, y, w, h); z = h / 132
        if s != 2: put(f"part_{k}_{int(s == 1)}", x + w / 2 - 50 * z, y, 100 * z, h)
        if len(st) == 4: t(x + 50, 239, ("Fuse", "Relay", "Transistor")[k], DIM, 14, False, "mm")
    if tabs > 1:
        for i in range(tabs):
            x, y, w, h = TABS[i]; put("tab_on" if i == at else "tab", x, y); t(x + w / 2, y + h / 2, NAMES[i], GREEN if i in done else TXT if i == 0 or 0 in done else EDGE, 14, True, "mm")
    x, y, w, h = TESTER; put("tool_on" if tester else "tool", x, y); t(x + w / 2, y + h / 2, "Tester", INK if tester else AMBER, 14, True, "mm")
    look, mark, where, found, silent = board
    for c, k in enumerate(where):
        if k is not None: d.line([((PLUG[c][0] + 56) * 2, (PLUG[c][1] + 30) * 2), ((SOCK[k][0] + 4) * 2, (SOCK[k][1] + 30) * 2)], CABLE[look[c][0]][0], 16)
    if drag is not None: d.line([((PLUG[drag][0] + 56) * 2, (PLUG[drag][1] + 30) * 2), (1010, 1010)], CABLE[look[drag][0]][0], 16)
    if clip is not None: d.line([((PLUG[clip][0] + 56) * 2, (PLUG[clip][1] + 30) * 2), (1190, 904)], "#ffffff", 5)
    for i in range(4): put("plug_%d%d" % look[i], *PLUG[i][:2]); put("sock_%d%d" % mark[i], *SOCK[i][:2])
    if clip is not None: put("clip", *PLUG[clip][:2])
    for c, k in found.items():
        for x, y in ((PLUG[c][0] - 14, PLUG[c][1] - 8), (SOCK[k][0] + 48, SOCK[k][1] - 8)): put("tag", x, y); t(x + 12, y + 12, str(c + 1), INK, 14, True, "mm")
    for k in silent: put("no", SOCK[k][0] - 30, SOCK[k][1] + 18)
    if drag is not None: put("arrow", 505, 505)
    if clip is not None: put("arrow", 595, 452)
    for i, s in enumerate(STEPS):
        y = 98 + i * 58; c = GREEN if i < step else TXT if i == step else DIM
        t(749, y, "OK" if i < step else str(i + 1), c, 12 if i < step else 17, True, "mm"); t(776, y, s, c, 17)
    for k in range(3):
        put(f"part_{k}_0", TRAY[k][0] - 1, TRAY[k][1] - 16); t(TRAY[k][0] + 49, TRAY[k][1] + 104, f"{have[k]} x", TXT if have[k] else RED, 16, True, "mm")
    if pick is not None: put("pick", TRAY[pick][0] - 1, TRAY[pick][1] - 7)
    for i, m in enumerate(msg.split("|")): t(740, 562 + i * 26, m, TXT, 17)
    if prog: d.rounded_rectangle([44 * 2, 440 * 2, 188 * 2, 452 * 2], 12, "#12161a"); d.rounded_rectangle([44 * 2, 440 * 2, (44 + 144 * prog) * 2, 452 * 2], 12, GREEN)
    return im.resize((W, H), Image.LANCZOS)


DL = r"C:\Users\Milea\Downloads"
def sheet(name, ims):
    w = max(i.width for i in ims) * min(2, len(ims)) + 20 * (min(2, len(ims)) + 1); rows = (len(ims) + 1) // 2; h = max(i.height for i in ims)
    q = Image.new("RGB", (w, rows * (h + 20) + 20), "#5b6a72")
    for i, m in enumerate(ims): q.paste(m, (20 + (i % 2) * (ims[0].width + 20), 20 + i // 2 * (h + 20)), m)
    q.save(os.path.join(DL, name))
same = [(i, i) for i in range(4)]; sock = [same[i] for i in (2, 0, 3, 1)]; none = [None] * 4
S4 = [(1, 0), (0, 1), (2, 0), (1, 1)]; F4 = [(1, 0), (0, 0), (2, 0), (1, 0)]
sheet("BT_electric27_ui_4_cables.png", [
    shot("Substation 14, Tomis", 1, "Click a burnt part.", S4, (same, sock, none, {}, []), False, (6, 4, 2)),
    shot("Substation 14, Tomis", 2, "Drag each plug to its shape.", F4, (same, sock, [1, None, None, None], {}, []), False, (5, 3, 2), drag=1)])
S10 = [(0, 0), (1, 1), (2, 0), (0, 0), (1, 0), (2, 1), (0, 1), (0, 0), (1, 0), (2, 0)]; F10 = [(k, 0) for k, _ in S10]
sheet("BT_electric27_ui_16_connections.png", [
    shot("Roof feeder 39, Tomis", 1, "Click a burnt part.", S10, (same, sock, none, {}, []), False, (6, 4, 2), 4, 0),
    shot("Roof feeder 39, Tomis", 2, "Drag each plug to its shape.", F10, (same, [same[i] for i in (3, 2, 0, 1)], [2, None, 1, None], {}, []), False, (5, 3, 1), 4, 2, (0, 1))])
look, mark = [(0, 1), (2, 3), (0, 1), (1, 2)], [(2, 0), (0, 1), (1, 3), (0, 2)]                # two cables alike, no mark to be trusted
sheet("BT_electric27_ui_cowboy.png", [
    shot("Sewer junction 36, Tomis", 2, "Silent. Not this one.", [(0, 0), (1, 0), (2, 0), (0, 0), (1, 0), (0, 0), (2, 0), (1, 0)], (look, mark, none, {1: 3}, [0, 1]), False, (4, 3, 2), 3, 0, tester=True, clip=0),
    shot("Sewer junction 36, Tomis", 2, "Zap! Old wiring: the colours lie.|Use the tester. (One fuse gone.)", [(0, 0), (1, 0), (2, 0), (0, 0), (1, 0), (0, 0), (2, 0), (1, 0)], (look, mark, none, {}, []), False, (3, 3, 2), 3, 0)])

LEVEL = {"easy": GREEN, "medium": TXT, "hard": AMBER, "very hard": RED}
jb = pics["jobs"].done(); d = ImageDraw.Draw(jb); t = lambda x, y, s, c, px, b=False, a="lm": d.text((x * 2, y * 2), s, c, font(px * 2, b), anchor=a)
t(24, 30, "Electrician jobs", TXT, 21, True)
demo = [("Substation 9, Tomis", "easy", "2,450", 1), ("Substation 21, Palazu", "easy", "2,900", 0), ("Substation 3, Tomis", "easy", "3,150", 0), ("Substation 30, Mamaia", "easy", "3,800", 0), ("Substation 17, Tomis", "medium", "4,350", 0),
        ("Substation 26, Ovidiu", "medium", "5,700", 0), ("Substation 11, Tomis", "hard", "7,250", 0), ("Sewer junction 36, Tomis", "hard", "12,900", 1), ("Sewer junction 35, Tomis", "hard", "14,100", 0), ("Roof feeder 39, Tomis", "very hard", "22,650", 0)]
for i, (a, lv, m, on) in enumerate(demo):
    y = ROW0 + i * ROWH; jb.alpha_composite(pics["row_on" if on else "row"].done(), (40 // 2 * 2, y * 2)); t(38, y + 24, a, TXT, 17, True); t(400, y + 24, lv, LEVEL[lv], 16); t(600, y + 24, m, TXT, 17, True, "rm")
    jb.alpha_composite(pics["drop" if on else "take"].done(), (634 * 2, (y + 7) * 2))
d.rounded_rectangle([747 * 2, 58 * 2, 752 * 2, 594 * 2], 5, "#20262c"); d.rounded_rectangle([747 * 2, 58 * 2, 752 * 2, 470 * 2], 5, "#59666f")
t(24, 618, "The jobs you take are circled on your map.", DIM, 15)
jb.resize((JW, JH), Image.LANCZOS).save(os.path.join(DL, "BT_electric27_ui_jobs.png"))

# ---- three sounds of our own (mono, quiet): zap, hum, the tester's beep; switches, plugs and the door use the game's own sounds
import numpy as np, wave
def wav(n, x):
    with wave.open(os.path.join(OUT, n), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
q = np.arange(int(44100 * 0.45)) / 44100; rng = np.random.default_rng(4)
wav("zap.wav", 0.30 * rng.uniform(-1, 1, q.size) * (np.sin(2 * np.pi * 50 * q) > 0.2) * np.exp(-q * 7) + 0.15 * np.sign(np.sin(2 * np.pi * 100 * q)) * np.exp(-q * 9))
q = np.arange(int(44100 * 2.6)) / 44100
wav("hum.wav", 0.16 * np.minimum(1, q / 0.5) * np.minimum(1, (2.6 - q) / 0.9) * sum(a * np.sin(2 * np.pi * f * q) for f, a in ((100, 1), (200, .45), (300, .3), (400, .15), (600, .08))))
q = np.arange(int(44100 * 0.32)) / 44100
wav("beep.wav", 0.14 * np.sin(2 * np.pi * 1950 * q) * np.minimum(1, np.minimum(q, 0.32 - q) / 0.006))
print("ui ok:", len(pics), "pictures")
