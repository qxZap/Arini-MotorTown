"""the cars' own dashboards: dash/car_dash27.json (staged car_dash.json entries) + dash/SM_<Car>_Dash.fbx. Mesh cm, origin = steering centre + (4, 0, 8). python dash.py [Car]"""
import json, subprocess, sys, os, cars
D = json.load(open(cars.DC + "/car_dash.json", encoding="utf8")); H = cars.HERE; S = {}; os.makedirs(H + "/dash", exist_ok=True)
def base(c, **k): e = {a: b for a, b in D[c].items() if a in ("kind", "mfd_widget", "backlight")}; e.update(k); return e
slab = lambda y0, y1, z0, z1, x0, x1, slot="DashTrim", ch=1.2: {"slot": slot, "poly": [(y0, z0), (y1, z0), (y1, z1 - ch), (y1 - ch, z1), (y0 + ch, z1), (y0, z1 - ch)], "x": [x0, x1]}
NAV = {"widget": "/Game/DC/UI/W_DC_NavTablet.W_DC_NavTablet_C", "size": [1024, 640], "housing": True}
# 1995: four plain dials in one black panel: fuel, speed, revs, water; orange light; a low hood over them, no screen
S["ShaleCoupe"] = base("ShaleCoupe", ref="1995 E36-type coupe", style="analog", digital=False, tilt=0, plane_x=7.5, back=9, panel=[-18.4, 18.4, -9.4, 4.6], panel_shape="polygon",
    panel_poly=[(-17.0, -9.4), (17.0, -9.4), (18.4, -5), (18.4, .4), (14.6, 4.6), (-14.6, 4.6), (-18.4, .4), (-18.4, -5)], mats={"panel": "DashTrim", "bezel": "DashTrim"},
    pods=[[-6.3, -1.4, 5.3], [6.3, -1.4, 5.3], [-14.4, -4.6, 2.9], [14.4, -4.6, 2.9]], gauges={"Speed": [-6.3, -1.4, 5.15], "RPM": [6.3, -1.4, 5.15], "Fuel": [-14.4, -4.6, 2.75], "Temp": [14.4, -4.6, 2.75]}, screens={"upper": [0, -8.2, 6.4, 1.5]},
    needle_scale={"Speed": .95, "RPM": .95, "Fuel": 1.18, "Temp": 1.18}, cfg={"RPM.MaxValue": 8.0, "Speed.MaxValue": 280}, solids=[slab(-19.2, 19.2, 4.9, 6.2, 5.0, 10), slab(-19.2, -18.7, -8, 4.6, 5, 10, ch=.2), slab(18.7, 19.2, -8, 4.6, 5, 10, ch=.2)])
# 2004: the same four in one pod, brushed rings round them, revs to 9
import copy
S["OnyxRacer"] = copy.deepcopy(S["ShaleCoupe"]) | {k: v for k, v in base("OnyxRacer").items()} | {"ref": "2004 E46-type coupe", "cfg": {"RPM.MaxValue": 9.0, "Speed.MaxValue": 300}, "mats": {"panel": "DashTrim", "bezel": "DashAlu"}} | {     # 28 Dec 2026: 3.5 cm closer, 1.3 up, top 6 deg toward the driver: the pod is closed at its corners, sides and floor
    "back": 13, "panel_poly": [(-18.4, -9.4), (18.4, -9.4), (18.7, -5), (18.7, 4.8), (-18.7, 4.8), (-18.7, -5)], "loc": [0.5, 0, 9.3], "tilt": -6,
    "solids": [slab(-19.2, 19.2, 4.9, 6.2, 5.0, 14), slab(-19.2, -18.7, -9.4, 4.6, 5, 14, ch=.2), slab(18.7, 19.2, -9.4, 4.6, 5, 14, ch=.2)]}
# 1996: revs left, speed right, fuel and water outside, white figures, a plain hood
S["ZenkiTourer"] = copy.deepcopy(S["ShaleCoupe"]) | {k: v for k, v in base("ZenkiTourer").items()} | {"ref": "1996 JZX100-type saloon", "cfg": {"RPM.MaxValue": 9.0, "Speed.MaxValue": 260}}
S["ZenkiTourer"]["gauges"] |= {"RPM": [-6.3, -1.4, 5.15], "Speed": [6.3, -1.4, 5.15]}
S["ZenkiTourer"]["screens"] = {}          # dials only: no screen of any kind in the real one
# 29 Dec 2026, user: hidden behind its own old dash. The same closed pod, 7 cm nearer: it stands in front of the old cowl and reaches back into it
# same day, from a screenshot (cars_r29/sight.py): the hub hid both needles. The dials stand higher now, between rim and hub, just behind the wheel's rim; only mesh numbers, so the place in the blueprint stays
S["ShaleCoupe"] |= {"plane_x": 8.6, "back": 5, "panel": [-18.4, 18.4, -7, 12.9], "panel_poly": [(-18, -7), (18, -7), (18, 5.5), (12.4, 12.9), (-12.4, 12.9), (-18, 5.5)], "loc": [-3, 0, 5.3], "tilt": 6, "screens": {"upper": [0, -3.4, 6.4, 1.5]},
    "pods": [[-6.3, 7.3, 5.3], [6.3, 7.3, 5.3], [-14.1, 2.0, 2.9], [14.1, 2.0, 2.9]], "gauges": {"Speed": [-6.3, 7.3, 5.15], "RPM": [6.3, 7.3, 5.15], "Fuel": [-14.1, 2.0, 2.75], "Temp": [14.1, 2.0, 2.75]},
    "solids": [{"slot": "DashTrim", "x": [5.8, 20.0], "poly": [(-18.6, -7), (-18, -7), (-18, 5.5), (-12.4, 12.9), (12.4, 12.9), (18, 5.5), (18, -7), (18.6, -7), (18.6, 5.7), (12.7, 13.6), (-12.7, 13.6), (-18.6, 5.7)]}]}
# 1968: four round dials side by side in a brushed panel with chrome rings, a padded lip over it, no screen
S["SunRoadster"] = base("SunRoadster", ref="1968 full-size convertible", style="analog", digital=False, tilt=0, plane_x=17.4, back=6, panel=[-23.4, 23.4, -18.6, -1.6], panel_shape="polygon",
    panel_poly=[(-22.4, -18.6), (22.4, -18.6), (23.4, -17), (23.4, -4), (21, -1.6), (-21, -1.6), (-23.4, -4), (-23.4, -17)], mats={"panel": "DashAlu", "bezel": "DashChrome"},
    pods=[[-5.9, -9.8, 5.5], [5.9, -9.8, 5.5], [-16.4, -10.6, 4.0], [16.4, -10.6, 4.0]], gauges={"Speed": [-5.9, -9.8, 5.35], "RPM": [5.9, -9.8, 5.35], "Fuel": [-16.4, -10.6, 3.85], "Temp": [16.4, -10.6, 3.85]}, screens={},
    needle_scale={"Speed": .98, "RPM": .98, "Fuel": 1.3, "Temp": 1.3}, cfg={"RPM.MaxValue": 6.0, "Speed.MaxValue": 200}, solids=[slab(-24.4, 24.4, -1.2, .6, 14.0, 22), slab(-24.4, -23.8, -16, -1.4, 14.5, 22, ch=.2), slab(23.8, 24.4, -16, -1.4, 14.5, 22, ch=.2)])
# 29 Dec 2026 b, user: the wheel hid the dials. Pinned to the body now (no more hanging in the wheel's tilted frame), 3 cm higher, facing the eye; numbers from the NEW steering centre (cars_r29b/sun.py)
_up = lambda q, dz: [q[0], round(q[1] + dz, 2), *q[2:]]
_S = S["SunRoadster"]; _D = 17.6
_S |= {"pin": True, "tilt": 8, "loc": [0, 0, 0], "plane_x": 11.4, "back": 9, "panel": [-23.4, 23.4, -18.6 + _D, -1.6 + _D], "panel_poly": [(y, round(z + _D, 2)) for y, z in _S["panel_poly"]], "pods": [[-5.7, 8.6, 5.3], [5.7, 8.6, 5.3], [-13.0, 4.4, 2.85], [13.0, 4.4, 2.85]], "gauges": {"Speed": [-5.7, 8.6, 5.15], "RPM": [5.7, 8.6, 5.15], "Fuel": [-13.0, 4.4, 2.7], "Temp": [13.0, 4.4, 2.7]}, "needle_scale": {"Speed": .95, "RPM": .95, "Fuel": 1.25, "Temp": 1.25},
    "solids": [q | {"poly": [(y, round(z + _D, 2)) for y, z in q["poly"]], "x": [q["x"][0] - 5, q["x"][1] - 1]} for q in _S["solids"]]}
# 2018: one wide screen with two dials and a centre field, a low hood; the free-standing centre screen beside it
S["HarborSport"] = base("HarborSport", ref="2018 F90-type saloon", style="wide", digital=True, tilt=0, plane_x=13, back=22, panel=[-18.8, 18.8, -11.6, 2.8], panel_shape="polygon",
    panel_poly=[(-17.8, -11.6), (17.8, -11.6), (18.8, -9), (18.8, .8), (16.6, 2.8), (-16.6, 2.8), (-18.8, .8), (-18.8, -9)], mats={"panel": "DashTrim", "bezel": "DashTrim"},
    pods=[{"rect": [0, -4.3, 35.6, 12.2]}], gauges={"Speed": [-10.8, -4.2, 5.21], "RPM": [10.8, -4.2, 5.21], "Fuel": [-3.96, 0.2, 1.36], "Temp": [3.96, 0.2, 1.36]}, screens={"mfd": [0, -3.0, 3.97, 7.6], "upper": [0, -10.9, 6.4, 1.2]},
    needle_scale=D["HarborSport"]["needle_scale"], cfg=D["HarborSport"]["cfg"], solids=[slab(-19.6, 19.6, 3.1, 4.4, 9, 24), slab(-19.6, -19.1, -10, 2.8, 9.5, 30, ch=.2), slab(19.1, 19.6, -10, 2.8, 9.5, 30, ch=.2), slab(30, 41, -7, -.6, 20, 24), slab(23.2, 47.8, -1.6, 9.0, 19.7, 20.6, ch=.4)],
    tablet=NAV | {"centre": [18, 35.5, 3.6], "w": 24, "h": 9.8, "lean": 6, "margin": .7, "depth": 1.6})
# 2014: a wide screen with two dials and a centre field under a low hood, the free-standing centre screen beside it
S["QuasarHybrid"] = copy.deepcopy(S["HarborSport"]) | {"ref": "2014 plug-in hybrid coupe", "cfg": {"RPM.MaxValue": 7.0, "Speed.MaxValue": 280}, "backlight": "blue"}
S["QuasarHybrid"]["tablet"]["centre"] = [18, 35.5, 2.4]
# 2019: the same wide screen, a larger centre screen beside it on the dash
S["LakesideXL"] = copy.deepcopy(S["HarborSport"]) | {"ref": "2019 full-size luxury SUV", "cfg": {"RPM.MaxValue": 7.0, "Speed.MaxValue": 280}}
S["LakesideXL"]["tablet"] |= {"centre": [18, 37, 3.8], "w": 27, "h": 10.4}
# 2003: a small display left, the big rev counter in the middle, a smaller speedometer right, all in one carbon pod; no map, no centre screen
S["PhoenixX"] = base("PhoenixX", ref="2003 V12 supercar", style="analog", digital=False, tilt=0, plane_x=12, back=14, panel=[-19.6, 18.6, -9.6, 4.2], panel_shape="polygon", backlight="red",
    panel_poly=[(-18.4, -8.4), (-8, -9.6), (8, -9.6), (17.4, -8.6), (18.6, -5), (17.6, -.4), (13, 1.8), (6.4, 3.2), (3, 4.2), (-3, 4.2), (-6.4, 2.4), (-16.6, 1.8), (-19.6, -.6), (-19.6, -6)], mats={"panel": "DashCarbon", "bezel": "DashAlu"},
    pods=[[0, -2.7, 5.7], [11.9, -4.2, 4.4], {"rect": [-12.6, -3.0, 10.4, 7.6]}], gauges={"RPM": [0, -2.7, 5.5], "Speed": [11.9, -4.2, 4.2], "Fuel": [-15.1, -3.0, 2.0], "Temp": [-10.1, -3.0, 2.0]}, screens={},
    needle_scale={"Fuel": .85, "Temp": .85, "RPM": .92, "Speed": .8}, cfg={"RPM.MaxValue": 10.0, "Speed.MaxValue": 400}, solids=[slab(-20.4, 19.4, 4.5, 5.7, 10.5, 20, slot="DashCarbon")])
# 2018: one big real speedometer in the middle, a small screen on each side of it (revs right, fuel and water left); no centre screen, a thin metal spine with four knobs instead
S["OnyxApex"] = base("OnyxApex", ref="2018 W16 supercar", style="analog", digital=False, tilt=0, plane_x=12, back=14, panel=[-19.2, 19.2, -9.4, 4.4], panel_shape="polygon", backlight="white",
    panel_poly=[(-17.6, -8.4), (-7, -9.4), (7, -9.4), (17.6, -8.4), (19.2, -5), (18.6, -.4), (14, 1.8), (6.2, 3.2), (3, 4.4), (-3, 4.4), (-6.2, 3.2), (-14, 1.8), (-18.6, -.4), (-19.2, -5)], mats={"panel": "DashTrim", "bezel": "DashAlu"},
    pods=[[0, -2.6, 5.7], {"rect": [-12.6, -3.2, 10.0, 8.0]}, {"rect": [12.6, -3.2, 10.0, 8.0]}], gauges={"Speed": [0, -2.6, 5.5], "RPM": [12.6, -3.2, 3.7], "Fuel": [-15.0, -3.2, 2.0], "Temp": [-10.2, -3.2, 2.0]}, screens={},
    needle_scale={"Fuel": .85, "Temp": .85, "RPM": .85, "Speed": .92}, cfg={"RPM.MaxValue": 8.0, "Speed.MaxValue": 500}, solids=[slab(-20, 20, 4.7, 5.9, 10.5, 20, slot="DashTrim")])
if __name__ == "__main__":
    json.dump(S, open(H + "/dash/car_dash27.json", "w"), indent=1)
    for c in sys.argv[1:] or S:
        r_ = subprocess.run(["bash", "bl.sh", "car_dash27.py", H + "/dash/car_dash27.json", c, f"{H}/dash/SM_{c}_Dash.fbx"], capture_output=True, text=True); print(c, [l for l in (r_.stdout + r_.stderr).splitlines() if "DASHFBX" in l or "Error" in l])
