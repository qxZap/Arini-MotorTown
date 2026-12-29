import sys; H=sys.argv[1]                      # dealership folder: one texture per board instead of one shared atlas (29 Dec 2026)
def ed(f,*rs):
    b=open(f"{H}/{f}",'rb').read().decode('utf8'); crlf='\r\n' in b; s=b.replace('\r\n','\n')
    for a,c in rs: assert s.count(a)==1,(f,s.count(a),a[:70]); s=s.replace(a,c)
    open(f"{H}/{f}",'wb').write((s.replace('\n','\r\n') if crlf else s).encode('utf8'))
split='''\ndef singles(tag):
    """each board as its own power-of-two picture, out/prints/T_DLR_P_<tag>_<board>.png: what the meshes use since 29 Dec 2026"""
    os.makedirs(H + "/out/prints", exist_ok=True)
    for n, b in BOX.items(): w, h = b[2] - b[0], b[3] - b[1]; IM.crop(b).resize((w, 1024 if h == 768 else h), Image.LANCZOS).save(f"{H}/out/prints/T_DLR_P_{tag}_{n}.png")\n'''
ed('prints.py',('\ndef mid(d, xy',split+'def mid(d, xy'),('IM.save(H + "/out/T_DLR_Prints.png")','singles("US"); IM.save(H + "/out/T_DLR_Prints.png")'))
b=open(f"{H}/prints_eu.py",encoding='utf8').read(); L=b.split('\n'); i=next(k for k,l in enumerate(L) if '"COLOUR LIBRARY"' in l); assert L[i+1].startswith('for i, c in enumerate(P)')
L[i:i+2]=['''s = grad(512, 512, (24, 36, 62), (206, 150, 120)); d = ImageDraw.Draw(s); d.ellipse((196, 150, 316, 270), fill=(250, 214, 160))      # one picture (it was a wall of colour swatches, which read as a texture sheet)''',
 '''for y0, col, q in ((300, (92, 92, 120), ((0, 60), (90, 150), (170, 40), (260, 130), (350, 20), (440, 120), (512, 70))), (350, (52, 58, 84), ((0, 90), (120, 20), (230, 110), (330, 60), (420, 130), (512, 40)))): d.polygon([(x, y0 - h) for x, h in q] + [(512, 512), (0, 512)], fill=col)''',
 '''d.rectangle((0, 386, 512, 512), fill=(22, 24, 30)); k = fit(car("ApexGT3"), 440); s.paste(k, (36, 448 - k.height), k); sp(d, (256, 58), "ALTAMONTE", F("GOTHICB", 40), IVORY, 12); d.line((206, 92, 306, 92), fill=BRONZE, width=3); sp(d, (256, 484), "MADE TO ORDER", F("GOTHIC", 24), IVORY, 6)''']
s='\n'.join(L); assert s.count('\ndef fit(c, w)')==1; s=s.replace('\ndef fit(c, w)',split+'def fit(c, w)').replace('IM.save(H + "/out/T_DLR_Prints_EU.png")','singles("EU"); IM.save(H + "/out/T_DLR_Prints_EU.png")'); open(f"{H}/prints_eu.py",'w',encoding='utf8',newline='').write(s)
ed('dealership.py',('''    """a flat printed board: closed box, its front face mapped to the atlas, the other faces to a dark texel of it"""
''','''    """a flat printed board: closed box, its front face shows its own whole picture (own texture and slot per board), the other faces are dark"""
    if "print_" + name not in C: C["print_" + name] = picture(name)
'''),
('C["print"], (-w / 2, -h / 2, -t / 2)','C["print_" + name], (-w / 2, -h / 2, -t / 2)'),
('''uv = o.data.uv_layers.new(name="UVMap"); x0, y0, x1, y1 = [v / 2048 for v in PB[name]]''','''uv = o.data.uv_layers.new(name="UVMap"); o.data.materials.append(C["dark"]); front = 0'''),
('''    for p in o.data.polygons:
        for li in p.loop_indices:
            v = o.data''','''    for p in o.data.polygons:
        p.material_index = 0 if p.normal.z > .5 else 1; front += p.normal.z > .5
        for li in p.loop_indices:
            v = o.data'''),
('(x0 + (x1 - x0) * (v.x / w + .5), 1 - (y1 + (y0 - y1) * (v.y / h + .5))) if p.normal.z > .5 else (.02, 1 - .60)','(v.x / w + .5, v.y / h + .5)'),
('''    o.data.transform(M); o.data.update(); return o
PRINTS''','''    assert front in (1, 2); o.data.transform(M); o.data.update(); return o
def picture(name):
    m = mat("Print_" + name, (.8, .8, .8), .5); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(HERE, "out", "prints", f"T_DLR_P_{CFG['id']}_{name}.png"))
    nt.links.new(t.outputs[0], b.inputs["Base Color"]); nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .35; return m
PRINTS'''))
s=open(f"{H}/dealership.py",'rb').read().decode('utf8'); a=s.index('    m = C["print"]; nt = m.node_tree'); e=s.index('b.inputs["Emission Strength"].default_value = .35',a)+len('b.inputs["Emission Strength"].default_value = .35'); s=s[:a].rstrip()+s[e:]; open(f"{H}/dealership.py",'wb').write(s.encode('utf8'))
ed('w_import_dealer.py',
('''"Print", TEX); assert mel.get_material_instance_texture_parameter_value(mi, "Print") == TEX ''','''"Print", TEX[slot]); assert mel.get_material_instance_texture_parameter_value(mi, "Print") == TEX[slot] '''),
('''tk = unreal.AssetImportTask(); tk.filename = "D:/MTLiveMap/dc_work/dealership/out/" + INFO["prints"] + ".png"; tk.destination_path = DM; tk.destination_name = INFO["prints"]
tk.automated = True; tk.replace_existing = True; tk.save = True
at.import_asset_tasks([tk]); TEX = unreal.load_asset(DM + "/" + INFO["prints"]); assert TEX
''','''TEX = {}                                                     # one picture per board (29 Dec 2026): slot M_BT_Print_<board> -> T_DLR_P_<ID>_<board>
for slot in [q for q in MATS if q.startswith("M_BT_Print_")]:
    n = f"T_DLR_P_{ID}_{slot[11:]}"; tk = unreal.AssetImportTask(); tk.filename = f"D:/MTLiveMap/dc_work/dealership/out/prints/{n}.png"; tk.destination_path = DM; tk.destination_name = n
    tk.automated = True; tk.replace_existing = True; tk.save = True; at.import_asset_tasks([tk]); TEX[slot] = unreal.load_asset(DM + "/" + n); assert TEX[slot], n
assert TEX, "no pictures in dealer.json"
'''),
('unreal.load_asset(DM + "/T_DLR_Prints") or TEX)','next(iter(TEX.values())))'),
('PRINT if slot == "M_BT_Print" else','PRINT if slot in TEX else'))
