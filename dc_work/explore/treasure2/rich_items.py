"""rich_items.py (28 Dec 2026): six richer finds for the Explorer's expeditions, light enough to carry (so a hoard can reach 5M without more than two of a kind).
  blender -b --factory-startup -P rich_items.py        -> fbx/SM_TR_<Id>.fbx + sheet.png (with dc_work/treasure_items/build_treasure.py's own tools)
  python rich_items.py apply                           BEFORE an island build: adds them to treasure_items/research.json, then runs treasure_cargo.py config
                                                       (delivery_points.json: rows + the Dasa Treasure Office's demand and recipes). Import and cook the six meshes first.
  python rich_items.py                                 -> rich_rows.json: exactly what `apply` adds, to read"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); TI = os.path.join(HERE, "..", "..", "treasure_items")
def item(i, name, kg, size, value, look): return dict(id=i, name=name, **{"class": "light"}, mass_kg=kg, size_m=size, rarity="unique", value=value, depth="none", found_near="expeditions only", look=look)
RICH = [item("JewelledChalice", "Jewelled Chalice", 1.2, [.12, .12, .22], 600000, "gold cup on a knopped stem, rubies and emeralds round the bowl"),
        item("RoyalSceptre", "Royal Sceptre", 1.9, [.62, .09, .09], 800000, "gold rod, twisted grip, a big diamond in a crown of leaves"),
        item("GoldenCat", "Golden Cat Statue", 6.0, [.17, .12, .34], 1100000, "a sitting temple cat, blue collar, green eyes, black stone base"),
        item("JewelCasket", "Casket of Jewels", 3.5, [.24, .17, .17], 1400000, "ebony box with gold bands, the lid ajar over gold and coloured stones"),
        item("EnamelledEgg", "Enamelled Golden Egg", .9, [.10, .10, .21], 1800000, "royal blue enamel egg in a gold lattice on a three-footed stand"),
        item("GreatSapphire", "The Great Sapphire", .8, [.12, .12, .16], 2500000, "a fist-sized cut blue stone held by four gold claws")]
def rows():
    sys.path.insert(0, TI); import treasure_cargo as t; return dict(new_cargos=[t.cargo_row(q) for q in RICH], Dasa_Treasure=dict(demand={t.row_id(q): 100 for q in RICH}, storage={t.row_id(q): 1000 for q in RICH}, recipes=[{"inputs": {t.row_id(q): 1}, "outputs": {}, "speed": 1.0, "time_seconds": 10.0} for q in RICH]))
def apply():
    cooked = [q["id"] for q in RICH if not os.path.exists(os.path.join(HERE, "cooked_ok"))]; assert not cooked, "import and cook SM_TR_* of these first, then make the file cooked_ok here: %s" % cooked
    p = os.path.join(TI, "research.json"); d = json.load(open(p, encoding="utf-8")); have = {q["id"] for q in d["items"]}; d["items"] += [q for q in RICH if q["id"] not in have]; json.dump(d, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False); sys.path.insert(0, TI); import treasure_cargo as t; t.config()
    p = os.path.join(t.ROOT, "delivery_points.json"); d = json.load(open(p, encoding="utf-8")); d["Dasa_Treasure"]["storage"].update(rows()["Dasa_Treasure"]["storage"]); json.dump(d, open(p, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
if "bpy" not in sys.modules and "--factory-startup" not in sys.argv:
    if sys.argv[1:] == ["apply"]: apply()
    else: r = rows(); json.dump(r, open(os.path.join(HERE, "rich_rows.json"), "w"), indent=1); print(len(r["new_cargos"]), "rows ->", os.path.join(HERE, "rich_rows.json"))
    sys.exit()
g = {"__name__": "tools", "__file__": os.path.join(TI, "build_treasure.py")}; exec(open(g["__file__"], encoding="utf-8").read(), g); globals().update({k: v for k, v in g.items() if not k.startswith("__") and k != "HERE"})
exec(open(os.path.join(TI, "items_second.py"), encoding="utf-8").read().split("# ------", 1)[0] + "\n" + "def rot_to(d): return Vector((0, 0, 1)).rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()", globals())
RUBY, EMER, BLUE, DIA, EBONY = (.86, .07, .12), (.08, .68, .30), (.06, .16, .80), (.86, .94, 1.0), (.09, .07, .06); G_ = lambda c: lambda f, i: (c, True); two = lambda a, b_, n=1: lambda f, i: ((a if i // n % 2 else b_), True)
def ring(b, n, r, z, size, cols, ph=0):
    for k in range(n): a = TAU * (k + ph) / n; b.add(t_uvsphere(size, 6, 4), G_(cols[k % len(cols)]), hull=None, mat=M((r * math.cos(a), r * math.sin(a), z), scale=(1, 1, 1.15)))
def JewelledChalice(b):
    b.add(t_lathe([(0, 0), (.055, 0), (.058, .008), (.040, .018), (.014, .034), (.011, .062), (.024, .074), (.024, .084), (.011, .096), (.016, .112), (.046, .130), (.058, .165), (.060, .215), (.054, .215), (.052, .168), (.040, .138), (0, .128)], 18), two(GOLD, GOLD_L)); ring(b, 8, .0565, .168, .0085, (RUBY, EMER)); ring(b, 6, .0245, .079, .006, (DIA, RUBY)); ring(b, 10, .049, .011, .0055, (EMER, RUBY), .5)
def RoyalSceptre(b):
    x = [-.30, -.285, -.27, -.10, -.09, -.075, .16, .175, .19, .215]; r = [.004, .015, .009, .009, .016, .0085, .0085, .017, .010, .013]; b.add(t_sweep([(a, 0, 0) for a in x], r, 12), two(GOLD, GOLD_D, 12)); [b.add(t_sweep([(-.262 + .15 * k / 14, .0105 * math.cos(k * .9 + p), .0105 * math.sin(k * .9 + p)) for k in range(15)], [.0028 + .0006 * (p > 0)] * 15, 5 + 2 * (p > 0)), G_(GOLD_L), hull=None) for p in (0, TAU / 2)]
    for k in range(6): a = TAU * k / 6; d = Vector((0, math.cos(a), math.sin(a))); b.add(t_sweep([Vector((.205, 0, 0)) + d * .010, Vector((.235, 0, 0)) + d * .030, Vector((.270, 0, 0)) + d * .034, Vector((.300, 0, 0)) + d * .022], [.005, .006, .005, .002], 6), G_(GOLD_L), hull=None)
    b.add(t_lathe([(0, -.030), (.014, -.017), (.027, .008), (.017, .020), (0, .020)], 8), G_(DIA), mat=M((.262, 0, 0), rot=(0, 90, 0))); b.add(t_uvsphere(.011, 8, 6), G_(RUBY), hull=None, mat=M((-.306, 0, 0)))
def GoldenCat(b):
    b.add(t_box((.17, .12, .022), bevel=.004), lambda f, i: (EBONY, True), mat=M((0, 0, .011))); P = [(-.03, 0, .020), (-.028, 0, .07), (-.012, 0, .13), (.006, 0, .18), (.012, 0, .215), (.014, 0, .232)]; b.add(t_sweep(P, [(.050, .062), (.052, .058), (.043, .046), (.032, .034), (.021, .022), (.018, .018)], 14, up=(0, 1, 0)), two(GOLD, GOLD_L)); b.add(t_ico(.036, 2), two(GOLD, GOLD_L), mat=M((.026, 0, .258), scale=(1.12, .92, .92))); b.add(t_ico(.013, 1), G_(GOLD_L), hull=None, mat=M((.062, 0, .249)))
    for s in (-1, 1): b.add(t_lathe([(0, 0), (.015, 0), (.009, .026), (0, .048)], 5), G_(GOLD), hull=None, mat=M((.016, s * .021, .280), rot=(-s * 8, 0, 0), scale=(.6, 1, 1))); b.add(t_ico(.0062, 1), G_(EMER), hull=None, mat=M((.055, s * .0145, .264))); b.add(t_sweep([(.028, s * .022, .155), (.036, s * .023, .09), (.038, s * .023, .036), (.058, s * .023, .0305)], [.015, .012, .010, .008], 8), G_(GOLD), hull=None)
    b.add(t_lathe([(.024, -.006), (.028, 0), (.024, .006), (.020, 0)], 14, loop=True), G_(BLUE), hull=None, mat=M((.012, 0, .213), rot=(0, 6, 0))); b.add(t_sweep([(-.075, 0, .0315), (-.080, .035, .031), (-.045, .052, .0305), (.010, .052, .0275)], [.008, .009, .008, .004], 7), G_(GOLD_D), hull=None)
def JewelCasket(b):
    b.add(t_box((.24, .16, .095), bevel=.004), lambda f, i: (EBONY, True), mat=M((0, 0, .0475))); [b.add(t_box((.012, .172, .101), bevel=.002), G_(GOLD), hull=None, mat=M((x, 0, .0475))) for x in (-.085, .085)]; b.add(t_box((.226, .146, .02), cuts=(5, 4, 0)), lambda f, i: (GOLD_D, True), hull=None, mat=M((0, 0, .098)))
    r = b.rng; [b.add(t_ico(r.uniform(.008, .015), 1), G_(r.choice((RUBY, EMER, BLUE, DIA, GOLD_L, GOLD_L))), hull=None, mat=M((r.uniform(-.095, .095), r.uniform(-.060, .055), .1125 + r.uniform(0, .008)))) for _ in range(38)]
    lid = M((0, .080, .104), rot=(-52, 0, 0)); poly = [(-.080 + .08 * (1 - math.cos(a)) , .045 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]]; b.add(t_prism([(-u - .0, w) for u, w in [(p[0] + .080, p[1]) for p in poly]][::-1], -.120, .120), lambda f, i: (EBONY, True), mat=lid @ basis((0, 1, 0), (0, 0, 1), (1, 0, 0))); [b.add(t_prism([(-(p[0] + .080) * 1.02 + .002, p[1] * 1.10 - .004) for p in poly][::-1], x - .006, x + .006), G_(GOLD), hull=None, mat=lid @ basis((0, 1, 0), (0, 0, 1), (1, 0, 0))) for x in (-.085, .085)]
    b.add(t_box((.030, .010, .034), bevel=.002), G_(GOLD_L), hull=None, mat=M((0, -.083, .070)))
def EnamelledEgg(b):
    egg = [(0, 0), (.022, .006), (.038, .024), (.045, .050), (.042, .078), (.031, .103), (.016, .118), (0, .123)]; b.add(t_lathe(egg, 20), lambda f, i: ((.05, .12, .55) if (i + i // 20) % 2 else (.07, .17, .66), True), mat=M((0, 0, .062)))
    for k in range(6): a = TAU * k / 6; b.add(t_sweep([((r + .0018) * math.cos(a + .55 * j), (r + .0018) * math.sin(a + .55 * j), .062 + z) for j, (r, z) in enumerate(egg[1:-1])], [.0024] * 6, 5), G_(GOLD_L), hull=None)
    b.add(t_lathe([(.0445, -.004), (.050, 0), (.0445, .004), (.040, 0)], 20, loop=True), G_(GOLD), hull=None, mat=M((0, 0, .112))); ring(b, 10, .049, .112, .0048, (DIA, RUBY)); b.add(t_lathe([(0, 0), (.013, 0), (.007, .010), (.011, .018), (0, .028)], 8), G_(GOLD_L), hull=None, mat=M((0, 0, .180)))
    b.add(t_lathe([(0, 0), (.040, 0), (.042, .008), (.020, .016), (.010, .030), (.018, .050), (.030, .070), (.024, .070), (0, .058)], 16), two(GOLD, GOLD_D), mat=M((0, 0, .010))); [b.add(t_uvsphere(.010, 8, 6), G_(GOLD_D), hull=None, mat=M((.034 * math.cos(a), .034 * math.sin(a), .009))) for a in (0, TAU / 3, 2 * TAU / 3)]
def GreatSapphire(b):
    b.add(t_lathe([(0, 0), (.050, .036), (.058, .050), (.058, .056), (.044, .074), (.030, .080), (0, .080)], 10), lambda f, i: (((.05, .14, .85), (.10, .26, .95), (.03, .08, .62))[(i * 7 + i // 10) % 3], True), mat=M((0, 0, .072)))
    for k in range(4): a = TAU * (k + .5) / 4; c, s = math.cos(a), math.sin(a); b.add(t_sweep([(.016 * c, .016 * s, .040), (.044 * c, .044 * s, .070), (.064 * c, .064 * s, .112), (.061 * c, .061 * s, .134), (.050 * c, .050 * s, .141)], [.0060, .0055, .0050, .0045, .0030], 6), G_(GOLD_L), hull=None)
    b.add(t_lathe([(0, 0), (.050, 0), (.052, .008), (.026, .018), (.014, .032), (.020, .052), (.012, .066), (0, .066)], 14), two(GOLD, GOLD_D))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
g["MAT_PROP"], g["MAT_GLOW"] = make_mat("TreasureProp", False), make_mat("TreasureGlow", True); obs = []
for n, q in enumerate(RICH):
    b = Item(q["id"], 90001 + n * 7919); globals()[q["id"]](b); ob, hulls, info = b.finish(); print("RICH", q["id"], info["tris"], "tris", info["size"], "wanted", q["size_m"], "hulls", info["hulls"], "coplanar", info["coplanar"][:3]); bpy.ops.object.select_all(action="DESELECT"); [o.select_set(True) for o in [ob] + hulls]; bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(HERE, "fbx", f"SM_TR_{q['id']}.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="FACE", colors_type="SRGB", add_leaf_bones=False, bake_anim=False, use_mesh_modifiers=False); obs.append(ob)
sc = bpy.context.scene; r = sc.render; r.engine = "BLENDER_WORKBENCH"; h = sc.display.shading; h.color_type = "VERTEX"; h.light = "STUDIO"; h.show_cavity = True; r.resolution_x, r.resolution_y = 1500, 420
for n, o in enumerate(obs): k = .22 / max(max(o.dimensions), .2); o.location = ((n - 2.5) * .30, 0, 0); o.scale = (k,) * 3; o.rotation_euler = (0, 0, math.radians(-60 if n != 3 else 20) if n != 1 else .5)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.location = (0, -2.6, .62); c.rotation_euler = (Vector((0, 0, .10)) - c.location).to_track_quat("-Z", "Y").to_euler(); c.data.lens = 50; r.filepath = os.path.join(HERE, "sheet.png"); bpy.ops.render.render(write_still=True)
