"""ue_worker, read only: the ShaleCoupe dash after the import: needle sockets on the dials of car_dash.json, box, slots"""
import unreal, json
s = json.load(open(r"D:/MTLiveMap/dc_work/car_dash.json", encoding="utf-8"))["ShaleCoupe"]; m = unreal.load_asset("/Game/DC/Vehicles/ShaleCoupe/SM_ShaleCoupe_Dash"); b = m.get_bounding_box(); bad = 0
for k, (y, z, r) in s["gauges"].items(): q = m.find_socket("Niddle_" + k); bad += not q or (q.relative_location - unreal.Vector(s["plane_x"] - .1, y, z)).length() > .05
n = [str(x.material_slot_name) for x in m.static_materials]; bad += abs(b.max.z - 13.6) > .1 or abs(b.max.x - b.min.x) > 25 or not {"SpeedoMeter", "TachoMeter", "FuelGauge", "TempGauge"} <= set(n) or any(x.material_interface is None for x in m.static_materials)
print("DASH", b.min, b.max, n, "ok" if not bad else "BAD"); assert not bad
