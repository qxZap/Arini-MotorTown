"""blender -b -P view.py -- out.png Car '{"loc":[x,y,z],"pitch":p,"yaw":w,"wheel_dz":dz,"zoom":deg}' : the driver's eye with the dials AND their needles where the game puts them (dash at socket DC_Dash + DashboardMeshLocation/Rotation, needle pivot = Niddle_ socket)."""
import sys; sys.path.insert(0,"D:/MTLiveMap/dc_work/cars_m5"); A=sys.argv[sys.argv.index("--")+1:]; sys.argv=[sys.argv[0],"--","x"]; exec(open("D:/MTLiveMap/dc_work/cars_m5/look5.py").read())
out,c=A[:2]; o=json.loads(open(A[2]).read()) if len(A)>2 else {}; s=state(c); dash=o.get("dash",s["dash"]); s["dash"]="none"; G=json.load(open(o.get("spec",H+"/car_dash.json"),encoding="utf-8"))[c]["gauges"] if c in json.load(open(H+"/car_dash.json")) else {}
V,T,W,_=build(c,s); st=[float(q) for q in s["st"]["centre"]]; loc=o.get("loc",s["loc"]); p,y=o.get("pitch",s["rot"][0]),o.get("yaw",0)
R=Matrix.Rotation(-math.radians(y),4,"Z")@Matrix.Rotation(-math.radians(p),4,"Y"); M=Matrix.Translation(U([st[i]+loc[i] for i in range(3)]))@R
P,t,S_,_=tris(dash); k=.01 if max(abs(q) for a in P for q in a)>3 else 1; D=[M@(a*k) for a in P]; X=tris(s["wheel"]); N=[]
for n,g in G.items():
    cc,r,rt,up=U(g["c"]),g["r"]/100,U(g["right"])*100,U(g["up"])*100; nm=rt.cross(up).normalized(); nm=nm if nm.x<0 else -nm; a=math.radians(-35 if n=="RPM" else 0); d=(up*math.cos(a)+rt*math.sin(a)).normalized(); w=nm.cross(d)*.0035; b=cc+nm*.004; N.append([M@q for q in (b-w-d*.008,b+w-d*.008,b+d*r*.85+w*.3,b+d*r*.85-w*.3)])
bpy.ops.wm.read_factory_settings(use_empty=True); kk=[i for i,x in enumerate(W) if x not in GL]; mk("car",V,[T[i] for i in kk],[W[i] for i in kk]); mk("dash",D,t,S_)
Q=Matrix.Translation(U([st[0],st[1],st[2]+o.get("wheel_dz",0)])); mk("wheel",[Q@a for a in X[0]] if max(abs(a.x) for a in X[0])<.6 else X[0],X[1],X[2],(.08,.08,.09))
for q in N: mk("needle",q,[(0,1,2),(0,2,3),(2,1,0),(3,2,0)],["n"]*4,(1,.1,.05))
S=bpy.context.scene; S.render.engine="BLENDER_WORKBENCH"; h=S.display.shading; h.light="STUDIO"; h.color_type="MATERIAL"; h.show_backface_culling=True; h.show_cavity=True; S.world=bpy.data.worlds.new("w"); S.world.color=(.55,.7,.85); h.background_type="WORLD"
cam=bpy.data.objects.new("c",bpy.data.cameras.new("c")); S.collection.objects.link(cam); S.camera=cam; cam.data.clip_start=.03; e=U(s["eye"]); cam.data.angle=math.radians(o.get("zoom",103)); cam.location=e; z=o.get("zoom",103)<90
tg=M@U(G["RPM"]["c"]) if z and G else e+V3((1,0,-.06)); cam.rotation_euler=(tg-e).to_track_quat("-Z","Y").to_euler(); S.render.resolution_x,S.render.resolution_y=1000,562; S.render.filepath=out; bpy.ops.render.render(write_still=True)
print("DIAL", {n:[round(v*100,1) for v in (M@U(g["c"]))] for n,g in G.items()}, "eye", s["eye"], "wheel", st)
nm=(M.to_3x3()@V3((-1,0,0))) ; g=G["RPM"]; rt,up=U(g["right"])*100,U(g["up"])*100; nm=rt.cross(up); nm=M.to_3x3()@(nm if nm.x<0 else -nm); v=(e-M@U(g["c"])).normalized(); print("DIAL faces the eye within", round(math.degrees(nm.angle(v)),1),"deg")
