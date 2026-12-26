"""icon_netcrane.py (21 Dec 2026, AL): the Fishing Net Crane's item icon in the vanilla item-icon style (flat fills, a darker
band on one side, thick black outline with a few breaks, transparent background, 512 x 512 like /Game/UI/Icons/Item/*).

    python dc_work/fishing/icon_netcrane.py [out.png]     default fbx_game/T_BT_NetCraneIcon.png
"""
import os, sys
# AP: argv[1] = crane | big | roll (default crane), argv[2] = out png
VARIANT = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ("crane", "big", "roll") else "crane"
ARGS = [a for a in sys.argv[1:] if a not in ("crane", "big", "roll")]
from PIL import Image, ImageDraw

S = 4                                  # supersample, downscaled at the end
W = 512 * S
OL = 15 * S                            # outline width (vanilla ~14-16 px at 512)
K = (22, 22, 24, 255)
ORANGE, ORANGE_D = (242, 165, 65, 255), (214, 128, 44, 255)
GREY, GREY_D, GREY_L = (170, 176, 186, 255), (122, 128, 138, 255), (228, 233, 242, 255)
NET, NET_D, NET_L = (112, 186, 120, 255), (70, 140, 84, 255), (160, 214, 160, 255)
FLOAT = (232, 84, 60, 255)
if VARIANT == "big":    # the trawler's crane: heavier, in the deeper red-orange of the trawler's own deck gear
    ORANGE, ORANGE_D = (228, 104, 56, 255), (186, 72, 36, 255)


def s(*v): return [x * S for x in v]


fill = Image.new("RGBA", (W, W), (0, 0, 0, 0)); F = ImageDraw.Draw(fill)
line = Image.new("RGBA", (W, W), (0, 0, 0, 0)); L = ImageDraw.Draw(line)


def rrect(box, r, col, shade=None, band=0.22):
    global F
    if col[3]:
        m = Image.new("L", (W, W), 0); ImageDraw.Draw(m).rounded_rectangle(s(*box), r * S, fill=255)
        t = Image.new("RGBA", (W, W), col)
        if shade:   # the darker band down the left side, as on every vanilla icon
            x0, y0, x1, y1 = box
            ImageDraw.Draw(t).rectangle(s(x0, y0, x0 + (x1 - x0) * band, y1), fill=shade)
        fill.paste(t, (0, 0), m); F = ImageDraw.Draw(fill)
    L.rounded_rectangle(s(*box), r * S, outline=K, width=OL)


def beams(pts, w, col, shade):
    for a, b in zip(pts, pts[1:]):
        F.line(s(*a, *b), fill=K, width=int((w + 2 * OL / S) * S))
    for p in pts: F.ellipse(s(p[0] - w / 2 - OL / S, p[1] - w / 2 - OL / S, p[0] + w / 2 + OL / S, p[1] + w / 2 + OL / S), fill=K)
    for a, b in zip(pts, pts[1:]):
        F.line(s(*a, *b), fill=col, width=w * S)
        F.line(s(a[0], a[1] + w * 0.25, b[0], b[1] + w * 0.25), fill=shade, width=int(w * 0.32 * S))   # underside shade
    for p in pts: F.ellipse(s(p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=col)


def disc(c, r, col, ol=True):
    F.ellipse(s(c[0] - r, c[1] - r, c[0] + r, c[1] + r), fill=col)
    if ol: L.ellipse(s(c[0] - r, c[1] - r, c[0] + r, c[1] + r), outline=K, width=OL)


if VARIANT == "crane":
    # --- the folded net bundle on the deck (right), floats on top, a strap round it
    rrect((272, 292, 486, 452), 46, NET, NET_D, 0.2)
    F.rounded_rectangle(s(300, 306, 470, 330), 10 * S, fill=NET_L)                 # highlight along the top
    for i in range(-6, 8):                                                         # the mesh, clipped to the bundle below
        x = 272 + i * 30
        F.line(s(x, 292, x + 160, 452), fill=NET_D, width=5 * S); F.line(s(x + 160, 292, x, 452), fill=NET_D, width=5 * S)
    mask = Image.new("L", (W, W), 0); ImageDraw.Draw(mask).rounded_rectangle(s(272 + 8, 292 + 8, 486 - 8, 452 - 8), 40 * S, fill=255)
    keep = Image.new("RGBA", (W, W), (0, 0, 0, 0)); keep.paste(fill, (0, 0), mask)
    ImageDraw.Draw(fill).rectangle(s(0, 0, 512, 512), fill=(0, 0, 0, 0))   # (nothing else is drawn yet)
    fill.alpha_composite(keep); F = ImageDraw.Draw(fill)
    rrect((272, 292, 486, 452), 46, (0, 0, 0, 0))                                  # its outline
    rrect((362, 286, 396, 458), 6, GREY, GREY_D, 0.35)                             # the strap
    for x in (306, 446): disc((x, 268), 22, FLOAT)                                 # floats on the headrope

    # --- the crane: base plate, column, slew head, folded arm, hook on the bundle
    rrect((40, 432, 300, 474), 12, GREY, GREY_D, 0.12)                             # base plate
    rrect((116, 236, 196, 436), 10, ORANGE, ORANGE_D, 0.28)                        # column
    beams([(156, 214), (84, 80), (390, 118)], 44, ORANGE, ORANGE_D)              # first section up, second folded out to the tip
    disc((156, 214), 11, GREY_L); disc((84, 80), 11, GREY_L); disc((390, 118), 11, GREY_L)
    rrect((88, 206, 224, 258), 18, GREY, GREY_D, 0.18)                             # slew head
    F.rounded_rectangle(s(112, 216, 200, 228), 5 * S, fill=GREY_L)
    L.line(s(392, 132, 392, 228), fill=K, width=7 * S)                             # the whip line
    rrect((370, 222, 414, 262), 10, GREY, GREY_D, 0.3)                             # hook block
    L.arc(s(364, 250, 412, 300), 200, 90, fill=K, width=OL)                        # the hook, into the bundle's strap


elif VARIANT == "big":
    # --- the folded net bundle on the deck (right), floats on top, a strap round it
    rrect((246, 262, 496, 462), 46, NET, NET_D, 0.2)
    F.rounded_rectangle(s(274, 278, 480, 302), 10 * S, fill=NET_L)                 # highlight along the top
    for i in range(-6, 8):                                                         # the mesh, clipped to the bundle below
        x = 246 + i * 30
        F.line(s(x, 262, x + 200, 462), fill=NET_D, width=5 * S); F.line(s(x + 200, 262, x, 462), fill=NET_D, width=5 * S)
    mask = Image.new("L", (W, W), 0); ImageDraw.Draw(mask).rounded_rectangle(s(246 + 8, 262 + 8, 496 - 8, 462 - 8), 40 * S, fill=255)
    keep = Image.new("RGBA", (W, W), (0, 0, 0, 0)); keep.paste(fill, (0, 0), mask)
    ImageDraw.Draw(fill).rectangle(s(0, 0, 512, 512), fill=(0, 0, 0, 0))   # (nothing else is drawn yet)
    fill.alpha_composite(keep); F = ImageDraw.Draw(fill)
    rrect((246, 262, 496, 462), 46, (0, 0, 0, 0))                                  # its outline
    rrect((356, 256, 394, 468), 6, GREY, GREY_D, 0.35)                             # the strap
    for x in (282, 372, 462): disc((x, 240), 22, FLOAT)                                 # floats on the headrope

    # --- the crane: base plate, column, slew head, folded arm, hook on the bundle
    rrect((40, 432, 300, 474), 12, GREY, GREY_D, 0.12)                             # base plate
    rrect((108, 236, 204, 436), 10, ORANGE, ORANGE_D, 0.28)                        # column
    beams([(156, 214), (84, 74), (380, 104)], 56, ORANGE, ORANGE_D)              # first section up, second folded out to the tip
    disc((156, 214), 11, GREY_L); disc((84, 80), 11, GREY_L); disc((380, 104), 13, GREY_L)
    rrect((88, 206, 224, 258), 18, GREY, GREY_D, 0.18)                             # slew head
    F.rounded_rectangle(s(112, 216, 200, 228), 5 * S, fill=GREY_L)
    L.line(s(380, 122, 380, 198), fill=K, width=7 * S)                             # the whip line
    rrect((356, 192, 404, 232), 10, GREY, GREY_D, 0.3)                             # hook block
    L.arc(s(350, 220, 398, 268), 200, 90, fill=K, width=OL)                        # the hook, into the bundle's strap


else:
    # --- AP: the roll net -- a drum seen side on (no shape overlaps another: outlines draw on top), net wound on it,
    # stands under the flanges, fairlead arm and roller, the net leading off right
    rrect((52, 424, 372, 466), 12, GREY, GREY_D, 0.12)                         # skid
    for x in (96, 306):                                                        # stands, from the skid up to the flanges
        F.polygon(s(x - 34, 426, x + 34, 426, x + 14, 350, x - 14, 350), fill=ORANGE)
        L.line(s(x - 34, 426, x - 14, 350, x + 14, 350, x + 34, 426), fill=K, width=OL)
    rrect((74, 150, 118, 348), 22, ORANGE, ORANGE_D, 0.3)                      # flanges
    rrect((284, 150, 328, 348), 22, ORANGE, ORANGE_D, 0.3)
    rrect((126, 186, 276, 312), 26, NET, NET_D, 0.18)                          # the wound net, between them
    for k in range(1, 7):                                                      # its turns
        F.line(s(126 + k * 22, 190, 126 + k * 22 - 8, 308), fill=NET_D, width=5 * S)
    rrect((126, 186, 276, 312), 26, (0, 0, 0, 0))                              # its outline
    for x in (160, 201, 242): disc((x, 180), 15, FLOAT)                        # floats in the wrap
    disc((96, 249), 12, GREY_L); disc((306, 249), 12, GREY_L)                  # hubs
    rrect((336, 214, 420, 232), 8, GREY, GREY_D, 0.2)                          # fairlead arm
    disc((440, 224), 28, (70, 72, 78, 255))                                    # fairlead roller
    for dy, w in ((0, 11), (16, 8), (-16, 8)):                                 # the net leading off over the roller
        L.line(s(276, 200 + dy * 0.5, 440, 194 + dy * 0.3, 500, 300 + dy * 3), fill=(46, 110, 62, 255), width=w * S)
# vanilla's broken outline: a few short gaps (the fill shows through)
gap = Image.new("L", (W, W), 255); G = ImageDraw.Draw(gap)
for c in ((40, 446), (196, 330), (486, 380), (220, 474), (430, 452), (116, 400)):
    G.rectangle(s(c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5), fill=0)
line.putalpha(Image.fromarray(__import__("numpy").minimum(__import__("numpy").array(line.getchannel("A")), __import__("numpy").array(gap))))

img = fill.copy(); img.alpha_composite(line)
img = img.resize((512, 512), Image.LANCZOS)
out = ARGS[0] if ARGS else os.path.join(os.path.dirname(os.path.abspath(__file__)), "fbx_game",
                                        {"crane": "T_BT_NetCraneIcon", "big": "T_BT_NetCraneBigIcon", "roll": "T_BT_RollNetIcon"}[VARIANT] + ".png")
img.save(out)
a = img.getchannel("A")
assert a.getpixel((0, 0)) == 0 and a.getpixel((511, 511)) == 0, "corners must be transparent"
assert 0.25 < sum(1 for p in a.get_flattened_data() if p > 0) / 512 ** 2 < 0.75, "coverage like the vanilla icons (0.46-0.72)"
print("ICON", out)
