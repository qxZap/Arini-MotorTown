"""paper_maps.py (28 Dec 2026): one drawn paper map per Explorer site -> lab/plugin_files/explore/maps/<id>.png + maps.txt (id|name|x0|y0|x1|y1 of its map square, world cm).
    python -X utf8 paper_maps.py [id ...]      + work/maps/report.txt (every site: how wide, how much land, which names) ; `mock` = the world-map mock
The picture is chosen per site: it grows until coast, roads and names are in it, leans towards them, and the search circle always stays well inside. The circle is the plugin's
own (cx cy of the site tables): the place is somewhere in it, never at its centre. Needs work/maps/nav.bin (MTBPInjector raw-export MotorTownNavigation_1) and dps.json."""
import sys, os, re, json, math, functools; import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter; from scipy.ndimage import distance_transform_edt, gaussian_filter, label
H = os.path.dirname(os.path.abspath(__file__)); X = os.path.dirname(H); R = os.path.dirname(os.path.dirname(X)); W = X + "/work/maps"; OUT = X + "/lab/plugin_files/explore/maps"; os.makedirs(OUT, exist_ok=True); sys.path.insert(0, R)
Image.MAX_IMAGE_PIXELS = None; SEA = -22374.; RAD = 30000.
PW, PH, MX, MY, MS = 1000, 1240, 60, 118, 880   # the sheet, and the map square on it (explore_quest.hpp: kSheet)
INK, RED, PAPER = (58, 38, 22), (168, 34, 20), np.array([226, 205, 164.])
F = lambda n, s: ImageFont.truetype("C:/Windows/Fonts/" + n, s)
NAMES = dict(mine01="Frostbite Mine", mine11="Dry Creek Mine", mine17="White Ridge Mine", mine12="Lantern Hollow", mine45="Black Pine Mine", mine20="Mole's End", mine60="Old Timber Mine", mine28="West Cape Mine", mine56="Copper Vein Mine", mine49="Broken Wheel Mine", mine39="Gull Cliff Mine",
             mine57="Salt Wind Mine", mine65="Crow's Nest Mine", mine29="East Slope Mine", mine16="Twin Shafts", mine32="Rusty Rail Mine", mine07="South Seam", mine37="Pickaxe Hill", submarine="The Silent Submarine", house="The House on the Hill", ghost="The Dark Freighter", ghostbig="The Giant",
             tanker="The Dead Tanker", ferry="The Lost Ferry", linera="The Sleeping Liner", linerb="The Last Liner", suba="Submarine in the North", subb="Submarine in the West", subc="Submarine by the Strait", estate1="The Vintner's Estate", estate2="The High Estate", estate3="The Burnt Estate", estate4="The Snow Estate",
             tunnels="The Mountain Tunnels", cave="The Sealed Rock")
def kind(i): return "mine" if i.startswith("mine") else "estate" if i.startswith("estate") else "sub" if i.startswith("sub") else "wreck" if i in ("ghost", "ghostbig", "tanker", "ferry", "linera", "linerb") else dict(house="house", tunnels="tunnel", cave="cave")[i]
def sites():
    """id -> x y z, circle x y: the same numbers the plugin uses"""
    P = R + "/mt_loader/plugins/explore_"; o = {}; rd = lambda n: open(P + n, encoding="utf8").read(); n = r"(-?[\d.]+)f?"
    for f, q in (("sites.inc", "submarine"), ("tunnels.inc", "tunnels_00"), ("house.inc", "house"), ("ghost.inc", "ghost"), ("estate.inc", r"estate\d"), ("wrecks.inc", r"\w+")):
        for m in re.finditer(r'\{"(%s)", %s, %s, %s, .*?\}, %s, %s, %s\}' % (q, n, n, n, n, n, n), rd(f)): o[m[1].split("_")[0]] = [float(m[k]) for k in (2, 3, 4, 6, 7)]
    def hsh(s):
        h = 2166136261
        for c in s.encode(): h = (h ^ c) * 16777619 & 0xffffffff
        h ^= h >> 16; h = h * 0x85ebca6b & 0xffffffff; h ^= h >> 13; h = h * 0xc2b2ae35 & 0xffffffff; return h ^ h >> 16
    for m in re.finditer(r'\{"(mine\d+)", %s, %s, %s' % (n, n, n), rd("pool.inc")[rd("pool.inc").index("kDoor[]"):]): h = hsh(m[1]); a, d = (h & 1023) * 6.2831853 / 1024, 9000 + (h >> 10 & 1023) * 9.8; x, y, z = map(float, m.groups()[1:]); o[m[1]] = [x, y, z, x + d * math.cos(a), y + d * math.sin(a)]
    q = rd("layout.inc"); c = [float(v) for v in re.findall(r"-?[\d.]+", re.search(r"kCircle\[3\] = \{(.*?)\}", rd("quest.inc"))[1])]; g = lambda k: float(re.search(k + r" = (-?[\d.]+)", q)[1]); o["cave"] = [g("kSiteX"), g("kSiteY"), 0., c[0], c[1]]; return o
B = json.load(open(R + "/worldmap_bounds.json")); UU = B["uu_per_px"]
@functools.lru_cache(None)
def world():
    c = W + "/world.png"   # a half-size copy, made while no build is writing the picture itself
    if not os.path.exists(c): Image.open(R + "/T_WorldMap_Jeju.png").convert("RGB").resize((8192, 8192), Image.BOX).save(c)
    im = Image.open(c); a = np.asarray(im).astype(np.int16); sea = np.array(a[4, 4]); land = (np.abs(a - sea).max(2) > 9); l, n = label(land); size = np.bincount(l.ravel()); land &= size[l] > 60; return a, land   # 5.6 m a pixel
@functools.lru_cache(None)
def roads():
    import road_nav as r
    _, n, _, _, _ = r.split(open(W + "/nav.bin", "rb").read()); p = np.array([q["AbsoluteLocation"] for q in n]); s = [(i, e.get("NodeIndex", 0)) for i, q in enumerate(n) for e in q.get("Edges", [])]; s = np.array(s); a, b = p[s[:, 0]], p[s[:, 1]]
    ok = (np.hypot(*(a - b).T[:2]) < 40000) & (a[:, 2] > SEA - 300) & (b[:, 2] > SEA - 300); return a[ok][:, :2], b[ok][:, :2]   # (the traffic's link between the islands runs under the sea floor: not on a map)
@functools.lru_cache(None)
def places():
    o = []; seen = {}
    for k, (l, p) in json.load(open(W + "/dps.json")).items():
        l = re.sub(r"^Arini ", "", l).split(" (")[0]; pr = next((i for i, w in enumerate(("Port|Harbour|Harbor|Dock|Pier|Jetty|Oil Rig|Airport|Terminal|Village|Fishing Grounds", "MicroVille|Hospital|Refinery|Quarry|Mine|Rescue|Factory|Steel|Resort|Speedway|Tower$|Storage|Silo|Cave|Aerotyne|Concentrator", "Gas Station|Market|Lumber|Wood|Barn|Trailer|Store|Depot|Mall")) if re.search(w, l)), 9)
        if pr < 9 and "Lobby" not in l and "Treasure" not in l and not (l in seen and math.dist(seen[l], p) < 2e5): seen[l] = p; o.append((pr, l, *p))
    return sorted(o)
DIR = ("east", "south-east", "south", "south-west", "west", "north-west", "north", "north-east")
def where(x, y):
    """'2.4 km north-east of Agigea ...': from the best known name that is not much farther than the nearest one"""
    c = [(math.hypot(x - q[2], y - q[3]), q) for q in places() if q[0] < 2]; n = min(d for d, _ in c); d, q = min(((d, q) for d, q in c if d < n * 1.35 + 20000), key=lambda t: (t[1][0], t[0])); a = math.degrees(math.atan2(y - q[3], x - q[2])) % 360   # +y is south
    return d, q, ("%.1f km" % (d / 1e5) if d >= 1e5 else "%d m" % (round(d / 5000) * 50)) + " " + DIR[int((a + 22.5) // 45) % 8] + " of " + q[1]
def view(x, y):
    """centre and half width (cm): the smallest picture with enough to recognise, leaning towards it"""
    a, land = world(); k = UU * 2; best = None
    for h in np.geomspace(190000, 2000000, 30):
        for sx in (0, -.35, .35, -.55, .55):
            for sy in (0, -.35, .35, -.55, .55):
                if max(abs(sx), abs(sy)) > .4 and h < 3e5: continue
                cx, cy = x - sx * h, y - sy * h; i0, i1, j0, j1 = [int(v) for v in ((cy - h - B["min_y"]) / k, (cy + h - B["min_y"]) / k, (cx - h - B["min_x"]) / k, (cx + h - B["min_x"]) / k)]; c = land[max(0, i0):max(0, i1):6, max(0, j0):max(0, j1):6]; f = c.sum() * 36 * k * k / (2 * h) ** 2
                n = [q for q in places() if abs(q[2] - cx) < .88 * h and abs(q[3] - cy) < .92 * h]; score = .6 * min(1, f / .02) + min(1, f / .16) + (.6 if .06 < f < .94 else 0) + min(3, sum((1, .8, .4)[q[0]] for q in n)) * .5 - .25 * (abs(sx) + abs(sy))
                if best is None or score > best[0] + 1e-9: best = (score, cx, cy, h, f, len(n)) if score >= 2.65 or best is None or score > best[0] + .15 else best
        if best[0] >= 2.65: break
    return best
def symbol(d, k, x, y, s, c=INK, w=4):
    L = lambda *p, w=w: d.line([(x + a * s, y + b * s) for a, b in p], fill=c, width=w, joint="curve"); fl = tuple(PAPER.astype(int)); P = lambda *p: (d.polygon([(x + a * s, y + b * s) for a, b in p], fill=fl), L(*p, p[0]))
    if k == "mine": L((-.8, .8), (.55, -.55), w=w + 3); L((.8, .8), (-.55, -.55), w=w + 3); [d.arc([x + (sg * .55 - .75) * s, y - 1.0 * s, x + (sg * .55 + .75) * s, y + .5 * s], 225 + 20 * sg - 25, 315 + 20 * sg + 25, fill=c, width=w + 2) for sg in (-1, 1)]
    elif k in ("wreck",): P((-1, .15), (.95, -.2), (.7, .55), (-.75, .75)); L((-.2, .02), (-.35, -.95)); L((.3, -.1), (.2, -.75)); L((-.33, -.75), (.2, -.6)); [L(*[(-1.1 + i * .12, .95 + q * .22 + .07 * math.sin(i * 1.3)) for i in range(19)], w=2) for q in (0, 1)]
    elif k == "sub": d.ellipse([x - s, y - .3 * s, x + s, y + .35 * s], fill=fl, outline=c, width=w); P((-.2, -.28), (-.12, -.7), (.3, -.7), (.35, -.28)); L((.1, -.7), (.1, -1), (.3, -1)); L((-1, -.25), (-1.2, .3))
    elif k == "house": P((-.7, .8), (-.7, -.1), (.7, -.1), (.7, .8)); P((-.95, -.05), (0, -.85), (.95, -.05)); L((-.15, .8), (-.15, .3), (.2, .3), (.2, .8)); L((.45, -.5), (.45, -.9), (.62, -.9), (.62, -.35))
    elif k == "estate": P((-1, .8), (-1, -.3), (-.6, -.75), (-.5, -.2), (.1, -.45), (.25, .0), (.8, -.6), (1, -.1), (1, .8)); d.arc([x - .35 * s, y - .02 * s, x + .35 * s, y + .7 * s], 180, 360, fill=c, width=w); L((-.35, .34), (-.35, .8)); L((.35, .34), (.35, .8))
    elif k == "tunnel": P((-1.1, .8), (-.55, -.5), (-.1, -.9), (.5, -.45), (1.1, .8)); d.pieslice([x - .5 * s, y - .1 * s, x + .5 * s, y + .9 * s + 1], 180, 360, fill=c); d.rectangle([x - .5 * s, y + .4 * s, x + .5 * s, y + .8 * s], fill=c)
    else: P((-1, .8), (-.8, -.2), (-.3, -.8), (.4, -.6), (.9, 0), (1, .8)); L((-.3, .8), (-.1, .1), (.3, .2), (.35, .8)); L((-.8, -.2), (-.2, -.1), (.4, -.6), w=2)
def sheet(id_, s, report):
    x, y, z, cx, cy = s; off = math.hypot(x - cx, y - cy); assert .25 * RAD < off < .9 * RAD or id_ == "tunnels", (id_, off); name = NAMES[id_]; k = kind(id_); score, vx, vy, h, f, nn = view(cx, cy); rng = np.random.default_rng(abs(hash(name)) % 1 + len(name) * 77 + int(abs(cx)) % 9973)
    a, land = world(); p = UU * 2; ix = ((vx - h + (np.arange(MS) + .5) / MS * 2 * h) - B["min_x"]) / p; iy = ((vy - h + (np.arange(MS) + .5) / MS * 2 * h) - B["min_y"]) / p; n = land.shape[0]; J, I = np.clip(ix, 0, n - 1).astype(int), np.clip(iy, 0, n - 1).astype(int); L = gaussian_filter(land[np.ix_(I, J)].astype(float), max(1.2, .5 * MS * p / (2 * h))) > .5; g = a[np.ix_(I, J)].mean(2).astype(float)
    base = np.zeros((PH, PW, 3)) + PAPER; no = gaussian_filter(rng.normal(size=(PH, PW)), 28) * 260 + gaussian_filter(rng.normal(size=(PH, PW)), 7) * 42; base += no[..., None] * [1, .95, .8]; yy, xx = np.mgrid[:PH, :PW]; e = np.minimum(np.minimum(xx, PW - 1 - xx), np.minimum(yy, PH - 1 - yy)) + gaussian_filter(rng.normal(size=(PH, PW)), 9) * 60; base *= (1 - .33 * np.exp(-np.clip(e, 0, None) / 26))[..., None]
    for c in (PW // 3, 2 * PW // 3): base *= (1 - .10 * np.exp(-np.abs(xx - c) / 2.) + .05 * np.exp(-np.abs(xx - c - 5) / 4.))[..., None]
    base *= (1 - .10 * np.exp(-np.abs(yy - PH // 2) / 2.))[..., None]
    M = base[MY:MY + MS, MX:MX + MS]; out = distance_transform_edt(~L); shade = np.clip((g - gaussian_filter(g, 14)) / 26, -1, 1) * L; big = np.clip((gaussian_filter(g, 3) - 60) / 220, -.3, .4) * L
    M[~L] = M[~L] * [.80, .885, .90]; M[L] = M[L] * [1.0, .965, .86]; M += (shade * 20 + big * 22)[..., None]
    for q, al in ((7, .42), (15, .3), (25, .2), (38, .12)): M -= (np.exp(-((out - q) / .9) ** 2) * al * 150 * ~L)[..., None]
    im = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); S = 2; big_ = Image.new("RGBA", (MS * S, MS * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big_); T = lambda wx, wy: ((wx - vx + h) / (2 * h) * MS * S, (wy - vy + h) / (2 * h) * MS * S)
    A, B_ = roads(); m = (np.abs(A[:, 0] - vx) < h * 1.05) & (np.abs(A[:, 1] - vy) < h * 1.05); rw = int(np.clip(9e5 / h, 1.6, 6) * S / 2 + .5)
    for q, r in zip(A[m], B_[m]): d.line([T(*q), T(*r)], fill=(*INK, 210), width=rw + 1)
    e = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).resize((MS * S, MS * S), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.5))) > 127; ed = np.zeros_like(e); ed[1:-1, 1:-1] = e[1:-1, 1:-1] & ~(e[:-2, 1:-1] & e[2:, 1:-1] & e[1:-1, :-2] & e[1:-1, 2:]); ed = np.asarray(Image.fromarray((ed * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))); big_.paste(Image.new("RGBA", big_.size, (*INK, 235)), mask=Image.fromarray(ed)); d = ImageDraw.Draw(big_)
    ax, ay = T(cx, cy); r = RAD / (2 * h) * MS * S; taken = [(ax - r - 8, ay - r - 8, ax + r + 8, ay + r + 8)]; free = lambda b: all(b[2] < t[0] or b[0] > t[2] or b[3] < t[1] or b[1] > t[3] for t in taken) and b[0] > 14 and b[1] > 14 and b[2] < MS * S - 14 and b[3] < MS * S - 14
    dist, lm, text = where(cx, cy); taken += [(0, MS * S - 130, 560, MS * S), (MS * S - 220, 0, MS * S, 250)]
    # the circle and its sign
    d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=(*RED, 38)); [d.line([(ax + (c - q) * .7071, ay + (c + q) * .7071), (ax + (c + q) * .7071, ay + (c - q) * .7071)], fill=(*RED, 105), width=3) for c in np.arange(-r + 9, r, 18) for q in [math.sqrt(max(0, r * r - c * c))]]; d.ellipse([ax - r, ay - r, ax + r, ay + r], outline=(*RED, 255), width=7)
    ss = 46; sy_ = ay - r - ss - 22 if ay - r - 2 * ss - 30 > 0 else ay + r + ss + 22; symbol(d, k, ax, sy_, ss, (*RED, 255), 6); taken.append((ax - ss - 12, sy_ - ss - 10, ax + ss + 12, sy_ + ss + 10))
    ft = F("georgiai.ttf", 42); shown = []
    inside = lambda q: abs(q[2] - vx) < h * .97 and abs(q[3] - vy) < h * .97
    for q in ([lm] if inside(lm) else []) + [q for q in places() if inside(q) and q != lm]:
        if len(shown) >= (9 if h > 4e5 else 7): break
        px, py = T(q[2], q[3]); w = d.textlength(q[1], font=ft)
        for dx, dy in ((16, -26), (-w - 16, -26), (-w / 2, 12), (-w / 2, -62)):
            b = (px + dx - 5, py + dy - 3, px + dx + w + 5, py + dy + 50)
            if free(b) and all(math.hypot(px - o[0], py - o[1]) > 26 for o in shown):
                d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=(*INK, 255)); d.text((px + dx, py + dy), q[1], font=ft, fill=(*INK, 255), stroke_width=4, stroke_fill=(226, 208, 170, 210)); taken += [b, (px - 8, py - 8, px + 8, py + 8)]; shown.append((px, py, q[1])); break
    if inside(lm) and dist > 2.2 * RAD:   # the bearing: dashed, from the name to the circle
        px, py = T(lm[2], lm[3]); n_ = math.hypot(ax - px, ay - py); ux, uy = (ax - px) / n_, (ay - py) / n_; [d.line([(px + ux * t, py + uy * t), (px + ux * min(t + 14, n_ - r), py + uy * min(t + 14, n_ - r))], fill=(*RED, 230), width=4) for t in np.arange(14, n_ - r - 6, 26)]
    qx, qy = MS * S - 110, 120   # compass
    for t in range(8): L_ = 78 if t % 2 == 0 else 40; c, s_ = math.cos(t * math.pi / 4 - math.pi / 2), math.sin(t * math.pi / 4 - math.pi / 2); w = 13 if t % 2 == 0 else 8; d.polygon([(qx + c * L_, qy + s_ * L_), (qx - s_ * w, qy + c * w), (qx, qy)], fill=(*INK, 255)); d.polygon([(qx + c * L_, qy + s_ * L_), (qx + s_ * w, qy - c * w), (qx, qy)], fill=(236, 220, 184, 255), outline=(*INK, 255))
    d.text((qx, qy - 82), "N", font=F("georgiab.ttf", 36), fill=(*INK, 255), anchor="mb")
    km = next(v for v in (.25, .5, 1, 2, 5) if v * 1e5 / (2 * h) * MS * S > 150); bl = km * 1e5 / (2 * h) * MS * S; bx, by = 40, MS * S - 44; [d.rectangle([bx + bl * i / 4, by, bx + bl * (i + 1) / 4, by + 14], fill=(*INK, 255) if i % 2 == 0 else (236, 220, 184, 255), outline=(*INK, 255), width=2) for i in range(4)]; d.text((bx, by - 8), "0", font=F("georgia.ttf", 30), fill=(*INK, 255), anchor="lb"); d.text((bx + bl, by - 8), ("%g km" % km) if km >= 1 else "%d m" % (km * 1000), font=F("georgia.ttf", 30), fill=(*INK, 255), anchor="mb")
    im.paste(big_.resize((MS, MS), Image.LANCZOS), (MX, MY), big_.resize((MS, MS), Image.LANCZOS)); d = ImageDraw.Draw(im); [d.rectangle([MX - o, MY - o, MX + MS + o - 1, MY + MS + o - 1], outline=INK, width=w) for o, w in ((2, 2), (9, 3))]
    d.text((PW // 2, 92), name, font=F("Gabriola.ttf", 74), fill=INK, anchor="ms"); w = d.textlength(name, font=F("Gabriola.ttf", 74)); [d.line([(PW // 2 + sg * (w / 2 + 24), 68), (PW // 2 + sg * (w / 2 + 110), 68)], fill=INK, width=3) for sg in (-1, 1)]
    dep = (SEA - z) / 100 if k in ("wreck", "sub") and z < SEA - 300 else None; extra = "about %d m down" % (round(dep / 5) * 5) if dep else "afloat" if k == "wreck" else ""
    line = text[0].upper() + text[1:] + (", " + extra if extra else ""); fs = 33
    while d.textlength(line, font=F("georgiai.ttf", fs)) > 880: fs -= 1
    d.text((PW // 2, 1050), line, font=F("georgiai.ttf", fs), fill=INK, anchor="mm")
    im = im.quantize(200, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE).convert("RGB"); im.save(f"{OUT}/{id_}.png", optimize=True); mrg = min(abs(v) for v in (cx - (vx - h), vx + h - cx, cy - (vy - h), vy + h - cy)) - RAD
    report.append((id_, name, h / 1e5 * 2, f, len(shown), mrg / (2 * h), off / RAD, line, os.path.getsize(f"{OUT}/{id_}.png") // 1024)); assert mrg > .1 * 2 * h, (id_, "circle near the edge"); return vx - h, vy - h, vx + h, vy + h
def mock():
    """what the plugin draws on the game's own world map (map_mark.hpp): the hatched circle, never smaller than an icon, its name under it. Two of them: yours and a friend's"""
    k = UU * 2; im = Image.open(W + "/world.png").convert("RGB"); S_ = sites(); x0, y0 = (-2.2e6 - B["min_x"]) / k, (-1.1e6 - B["min_y"]) / k; n = int(2.6e6 / k); o = im.crop((int(x0), int(y0), int(x0) + n, int(y0) + n)).resize((1400, 1400), Image.LANCZOS); z = 1400 / n; d = ImageDraw.Draw(o); c = Image.open(X + "/lab/plugin_files/explore/circle.png").convert("RGBA")
    for i in ("mine12", "submarine"):
        x, y = (S_[i][3] - B["min_x"]) / k * z - int(x0) * z, (S_[i][4] - B["min_y"]) / k * z - int(y0) * z; r = max(70 * 1080 / 3200 / 2 * 1.3, RAD / k * z); q = c.resize((int(2 * r), int(2 * r)), Image.LANCZOS); o.paste(q, (int(x - r), int(y - r)), q); d.text((x + 2, y + r + 6), NAMES[i], font=F("arialbd.ttf", 24), fill=(0, 0, 0), anchor="mt"); d.text((x, y + r + 4), NAMES[i], font=F("arialbd.ttf", 24), fill=(255, 255, 255), anchor="mt")
    o.save(W + "/mock.png")
if __name__ == "__main__":
    if sys.argv[1:] == ["mock"]: sys.exit(mock())
    S = sites(); assert set(S) == set(NAMES), set(S) ^ set(NAMES); assert len(set(NAMES.values())) == len(NAMES); want = [a for a in sys.argv[1:] if a in S] or list(S); rep = []; box = {}
    for i in want: box[i] = sheet(i, S[i], rep); print("%-10s %-24s %4.1f km wide, land %3d%%, %d names, circle %2d%% from the edge, place %.2f of the radius off its centre | %s (%d KB)" % (rep[-1][0], rep[-1][1], rep[-1][2], rep[-1][3] * 100, rep[-1][4], rep[-1][5] * 100, rep[-1][6], rep[-1][7], rep[-1][8]), flush=True)
    open(W + "/report.txt", "w").write("\n".join(map(str, sorted(rep, key=lambda q: q[3]))))
    if len(want) == len(S): open(OUT + "/maps.txt", "w", newline="\n").write("".join("%s|%s|%.0f|%.0f|%.0f|%.0f\n" % (i, NAMES[i], *box[i]) for i in S))
