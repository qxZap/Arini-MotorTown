"""26 Dec 2026, run once with no build running: clone_bp_actors / bp_registry learn "max_send_m" and "_vanilla_points"; then fish_config writes them."""
import shutil, subprocess, sys, os
assert not os.path.exists("dc_work/BUILD_LOCK")
def edit(p, *s):
    shutil.copy2(p, p + ".bak_2026-12-26_onedock"); b = open(p, encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in b else "\n"
    for a, c in s:
        a, c = a.replace("\n", nl), c.replace("\n", nl); assert b.count(a) == 1, (p, a, b.count(a)); b = b.replace(a, c)
    open(p, "w", encoding="utf-8", newline="").write(b)
edit("bp_registry.py", ('''    if _accepts_container(entry.get("production_recipes"), cfg.get("demand"))''',
'''    # 26 Dec 2026: "max_send_m": this point's jobs reach only that far (MaxDeliveryDistance, cm)
    if cfg.get("max_send_m"):
        entry["actor_edits"]["float"] = f"MaxDeliveryDistance={cfg['max_send_m'] * 100.0}"
    if _accepts_container(entry.get("production_recipes"), cfg.get("demand"))'''))
edit("clone_bp_actors.py", ('''def _dp_storage_demand(tpl, dst_uasset):
''', '''def edit_vanilla_points() -> bool:
    """26 Dec 2026: delivery_points.json "_vanilla_points" {class without _C: {recipes, storage, demand}} -- the game's own
    point classes shipped with our recipes (Hallim's live fish supplier stores and hands on live fish)."""
    cfg = json.loads(Path("delivery_points.json").read_text(encoding="utf-8")).get("_vanilla_points") or {}
    d = "Objects/Mission/Delivery/DeliveryPoint/"
    return all(prepare_mod_bp_class({"bp_class": n + "_C", "target_bp_class": n + "_C", "target_bp_path": "/Game/" + d + n,
                                     "preload_bp": str(Path(str(GAME_CONTENT)) / (d + n + ".uasset")),
                                     "production_recipes": v["recipes"], "storage": v.get("storage"), "demand": v.get("demand")})
               for n, v in cfg.items())


def _dp_storage_demand(tpl, dst_uasset):
'''), ('''        if not inject_new_cargos_into_safety_dps(new_cargos): return 1
''', '''        if not inject_new_cargos_into_safety_dps(new_cargos): return 1
    if not edit_vanilla_points(): return 1
'''))
for p in ("bp_registry.py", "clone_bp_actors.py"): subprocess.check_call([sys.executable, "-m", "py_compile", p])
shutil.copy2("delivery_points.json", "delivery_points.json.bak_2026-12-26_onedock")
subprocess.check_call([sys.executable, "dc_work/fishing/fish_config.py"])
