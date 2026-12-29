"""
Read blueprint_actors entries from map_work_changes.json and invoke
MTBPInjector's clone-cross-cell for each, using a vanilla source actor
whose byte layout the engine accepts.

Each BP entry's target cell is resolved automatically from its world
coords via MTBPInjector's find-cell-wp (walks the WP runtime hash and
returns the smallest cell whose spatial bounds contain the coords).

Add a new BP class by extending BP_TEMPLATES: point to a vanilla cell
(or the main Jeju_World.umap) that contains a working instance.
"""

import argparse
import functools
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from build_jobs import pmap, workers

from bp_registry import REGISTRY, template_for_class
from mods import wants
from mt_paths import (GAME_CONTENT, CELLS_DIR, JEJU_MAIN, MAPPINGS, WORK_DIR,
                      MOD_CONTENT_ROOT, effective_asset)

MAPPINGS = str(MAPPINGS)
INJECTOR = Path("MTBPInjector/bin/Release/net8.0/MTBPInjector.exe")

MOD_CARGOS        = MOD_CONTENT_ROOT / "DataAsset" / "Cargos.uasset"
MOD_CARGOS_01     = MOD_CONTENT_ROOT / "DataAsset" / "Cargos_01.uasset"
# Our own StringTable package. NOT the vanilla "Cargo" name: shipping a
# modified vanilla StringTable crashes MT on world load.
MOD_STRINGTABLE   = "ModCargo"

# Every mod-authored display label, not just bus stops: zone AreaName has
# the same problem, and one table is easier to reason about than one per
# actor type. Inline culture-invariant FText does not render in this build.
MOD_LABEL_STRINGTABLE = "ModLabels"
BUS_ROUTES_JSON = Path(__file__).with_name("bus_routes.json")

# Actor types whose label must go through the table. Delivery points are
# deliberately absent: PointName is MoreTuning's inline trick and it works.
LABEL_TABLE_KEYS = ("BusStop", "BusTerminal", "AreaVolume")


# 26 Dec 2026: stops a helicopter serves (label -> cm from the shelter to the pad's centre, along its open side): the stopping box moves onto
# the pad and grows from 5 x 2 m to 16 x 16 m.
HELI_STOPS = {"North Oil Rig Helideck": 940}


# 27 Dec 2026 (user: one massive stop per airport): "Mangalia Airport", the landside shelter (airport frame u 3735.1, v 671.5; its
# +X = -v, +Y = +u), is the airport's only stop. The box stays centred on its own bus bay (AI buses drive to that centre) and
# reaches u 3648-3812, v 426-917: the landside road, all four gate stands and all four helipads; it ends short of the taxi lane.
# Passengers spawn anywhere in the terminal's hall + lounge. Extents: PassengerSpawnBox 5 x 0.5 m, stop mesh a 1 m cube.
# Checked by dc_work/metropolis/airport/terminal_stop_check.py. (Jeju's is vanilla JejuAirport1F: build.bat + bus_routes.json.)
AIRPORT_STOP = "Mangalia Airport"
AIRPORT_STOP_EDITS = {
    "PassengerSpawnBoxComponent": {"vec": "RelativeLocation=-130:1690:4,RelativeScale3D=14.94:25.6:1"},
    "BusStopInteractionMesh": {"vec": "RelativeLocation=0:-520:150,RelativeScale3D=490:164:4"}}


def _label_key(label: str) -> str:
    """StringTable key for a stop label. Keys are identifiers, not prose."""
    return "".join(c if c.isalnum() else "_" for c in label).strip("_") or "BusStop"


def build_label_stringtable(entries) -> str | None:
    """Ship our own StringTable so bus stop names actually render.

    Inline culture-invariant FText does not display in this MT build -- the
    same wall the custom cargo rows hit, where they rendered blank. A bus stop
    shows "<MISSING STRING TABLE ENTRY>" instead. So the labels go in a table
    and the stops point at it.

    Separate package path, never the vanilla BusStop table: shipping a
    modified vanilla StringTable crashes MT on world load. Cloned from
    whatever the game ACTUALLY loads, so a mod that overrides the vanilla
    table does not leave ours based on a stale shell.
    """
    labels = {}
    for e in entries:
        lbl = e.get("actor_label")
        if lbl and e.get("asset_key") in LABEL_TABLE_KEYS:
            labels[_label_key(lbl)] = lbl
    if BUS_ROUTES_JSON.is_file():       # vanilla stops renamed by add-bus-routes ("stop_names") read this table too
        for lbl in json.loads(BUS_ROUTES_JSON.read_text(encoding="utf-8")).get("stop_names", {}).values():
            labels[_label_key(lbl)] = lbl
    st_dir = MOD_CONTENT_ROOT / "DataAsset" / "StringTables"
    # Table was called ModBusStop before it covered zones too.
    for _old in ("ModBusStop.uasset", "ModBusStop.uexp"):
        _q = st_dir / _old
        if _q.exists():
            _q.unlink()
            print(f"  cleaned stale {_old}")
    out = st_dir / f"{MOD_LABEL_STRINGTABLE}.uasset"
    if not labels:
        for q in (out, out.with_suffix(".uexp")):
            if q.exists():
                q.unlink()
                print(f"  cleaned stale {q.name}")
        return None
    src = effective_asset("DataAsset/StringTables/BusStop.uasset")
    if not src.is_file():
        print(f"  bus StringTable source missing at {src} — stop names will not "
              f"render", file=sys.stderr)
        return None
    st_dir.mkdir(parents=True, exist_ok=True)
    import tempfile as _tf
    with _tf.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(labels, tf); ent = tf.name
    try:
        r = subprocess.run([
            str(INJECTOR), "make-stringtable",
            "--src", str(src), "--output", str(out),
            "--namespace", MOD_LABEL_STRINGTABLE, "--entries", ent,
            "--mappings", MAPPINGS,
        ], capture_output=True, text=True)
        for line in r.stdout.splitlines():
            if line.strip(): print(f"  {line}")
        if r.returncode != 0:
            print(r.stderr, file=sys.stderr)
            return None
    finally:
        try: os.unlink(ent)
        except OSError: pass
    print(f"  bus stop labels -> {MOD_LABEL_STRINGTABLE} ({len(labels)} entries)")
    return f"/Game/DataAsset/StringTables/{MOD_LABEL_STRINGTABLE}.{MOD_LABEL_STRINGTABLE}"



def load_new_cargos() -> list[dict]:
    """Read delivery_points.json's `new_cargos` list. Each entry is shipped
    verbatim to mutate-cargos as a clone spec — every key besides the few
    reserved ones (copy_from, new_id, display_source, safety_dps, _) is
    treated as a UE cargo-row field name to set on the cloned row. Field
    names match the vanilla cargo struct exactly (PaymentPer1Km,
    BasePayment, SpawnProbability, PaymentSqrtRatio, bUseDamage, etc.) so
    a mod author can dump a vanilla cargo and copy values 1:1."""
    dp_path = Path("delivery_points.json")
    if not dp_path.exists():
        return []
    try:
        cfg = json.loads(dp_path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"  delivery_points.json parse error: {e}", file=sys.stderr)
        return []
    out = cfg.get("new_cargos") or []
    # `requires` names a mod, and only the layers that can see that mod may
    # ship the cargo. Without this the vanilla pak carried Proxy's rows,
    # whose copy_from resolves to nothing -- each one a silent skip line,
    # not a failure.
    return [c for c in out
            if isinstance(c, dict) and c.get("new_id") and wants(c)]


def materialize_new_cargos(new_cargos: list[dict]) -> bool:
    """Build the mod's Cargos_01.uasset from the new_cargos list. Each entry
    is a full row spec — copy_from + new_id + arbitrary field overrides.
    No magic keys, no implicit auto-cloning from recipe shapes — what's in
    the JSON is what ships, so a missing field can't silently default to a
    crash-inducing value."""
    # Wipe stale mod-shipped cargo assets from prior runs. Only Cargos_01
    # is safe to ship; modifying Cargos.uasset or the StringTables crashes
    # MT on world load (re-serialized bytes fail an asset-registry check).
    stale = [
        MOD_CARGOS.with_suffix(".uasset"),
        MOD_CARGOS.with_suffix(".uexp"),
        MOD_CONTENT_ROOT / "DataAsset" / "StringTables" / "Cargo.uasset",
        MOD_CONTENT_ROOT / "DataAsset" / "StringTables" / "Cargo.uexp",
        MOD_CONTENT_ROOT / "DataAsset" / "StringTables" / f"{MOD_STRINGTABLE}.uasset",
        MOD_CONTENT_ROOT / "DataAsset" / "StringTables" / f"{MOD_STRINGTABLE}.uexp",
    ]
    if not new_cargos:
        stale += [MOD_CARGOS_01.with_suffix(".uasset"),
                  MOD_CARGOS_01.with_suffix(".uexp")]
        for p in stale:
            if p.exists():
                p.unlink()
                print(f"  cleaned stale {p.name}")
        return True
    for p in stale:
        if p.exists(): p.unlink()

    # Build a mod-owned StringTable so each custom cargo shows its OWN name.
    # Borrowing display_source made Water read "Fuel" and Pezzi "Small Box";
    # a modified vanilla Cargo StringTable crashes on world load, so ours
    # lives at a separate package path and the rows point at it.
    st_dir = MOD_CONTENT_ROOT / "DataAsset" / "StringTables"
    st_dir.mkdir(parents=True, exist_ok=True)
    st_out = st_dir / f"{MOD_STRINGTABLE}.uasset"
    # Clone whatever the GAME actually loads for the cargo StringTable, not
    # the vanilla file on disk. Mods ship their own tables (MajasWheelWorks
    # does exactly this) and one could override the vanilla Cargo table; our
    # ModCargo would then be based on a stale shell.
    vanilla_st = effective_asset("DataAsset/StringTables/Cargo.uasset")
    display = {c["new_id"]: (c.get("display_name") or c["new_id"]) for c in new_cargos}
    if vanilla_st.is_file():
        import tempfile as _tf
        with _tf.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(display, tf); ent = tf.name
        try:
            r = subprocess.run([
                str(INJECTOR), "make-stringtable",
                "--src", str(vanilla_st), "--output", str(st_out),
                "--namespace", MOD_STRINGTABLE, "--entries", ent,
                "--mappings", MAPPINGS,
            ], capture_output=True, text=True)
            for line in r.stdout.splitlines():
                if line.strip(): print(f"  {line}")
            if r.returncode != 0:
                print(r.stderr, file=sys.stderr); return False
        finally:
            try: os.unlink(ent)
            except OSError: pass
    else:
        print(f"  vanilla StringTable missing at {vanilla_st} — custom cargo will "
              f"borrow display_source labels", file=sys.stderr)
        st_out = None

    # Strip pipeline-only keys (safety_dps is consumed by inject step, _ is
    # a doc comment). Everything else passes through verbatim to mutate-
    # cargos's generic field setter.
    spec = [
        {k: v for k, v in c.items() if k not in ("safety_dps", "display_name")}
        for c in new_cargos
    ]
    # Capitalist Economy stacks cargo by rewriting rows at runtime, which reaches
    # ours only after they load; baked in, they stack from game start (2 Nov 2026).
    for e in spec:
        e.update(bAllowStacking=True, PaymentSqrtRatio=0)
    if st_out is not None:
        for e in spec:
            e["display_table"] = f"/Game/DataAsset/StringTables/{MOD_STRINGTABLE}.{MOD_STRINGTABLE}"
    import tempfile
    MOD_CARGOS_01.parent.mkdir(parents=True, exist_ok=True)

    # A clone is made INSIDE its source table, never across two.
    #
    # copy_from is resolved against the rows of one asset, and a row carries
    # ObjectProperty values that index THAT asset's import table -- the mesh the
    # cargo shows, above all. Copying a row into a different asset would carry
    # those indices with it and point them at whatever happens to sit at the
    # same slot. So a cargo cloned from Proxy's table is written back into a
    # copy of Proxy's table, which is exactly what the CapitalistEconomy x Proxy
    # bridge pak does -- it ships Cargos_Proxy.uasset and nothing else.
    #
    # `source_table` on a new_cargos entry names the asset; default Cargos_01.
    groups: dict[str, list] = {}
    for e in spec:
        groups.setdefault(e.pop("source_table", "DataAsset/Cargos_01.uasset"), []).append(e)

    for rel, entries in groups.items():
        dst = MOD_CARGOS_01 if rel == "DataAsset/Cargos_01.uasset" else (MOD_CONTENT_ROOT / rel)
        dst.parent.mkdir(parents=True, exist_ok=True)
        src = effective_asset(rel)
        if not Path(src).is_file():
            print(f"  {rel} not installed -- {len(entries)} cargo(s) skipped", file=sys.stderr)
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(entries, tf); spec_path = tf.name
        try:
            r = subprocess.run([
                str(INJECTOR), "mutate-cargos",
                "--mappings",   MAPPINGS,
                # Base = whatever the game actually loads for this table: a
                # cargo/economy mod's copy if one is installed, else vanilla.
                # Mutating vanilla here would make our late pak revert theirs.
                "--src-uasset", str(src),
                "--dst-uasset", str(dst),
                "--spec",       spec_path,
            ], capture_output=True, text=True)
            if r.returncode != 0:
                print(r.stdout); print(r.stderr, file=sys.stderr); return False
            print(f"  {rel} -> {dst.name} ({len(entries)} cargo(s))")
            for line in r.stdout.splitlines():
                if line.strip(): print(f"  {line}")
            for line in r.stderr.splitlines():   # 19 Nov 2026: setter WARNs went nowhere and a dropped WeightRange shipped silently
                if line.strip(): print(f"  {line}", file=sys.stderr)
        finally:
            try: os.unlink(spec_path)
            except OSError: pass
    # 19 Nov 2026: treasure rows name their own cargo actor (/Game/DC/Treasure/BP_TR_*): ship those actors + meshes
    if any(str(c.get("ActorClass", "")).startswith("/Game/DC/Treasure/") for c in new_cargos):
        sys.path.insert(0, str(Path(__file__).parent / "dc_work" / "treasure_items"))
        import treasure_cargo
        if not treasure_cargo.stage(MOD_CONTENT_ROOT):
            print("  treasure: some items have no cooked mesh -- their rows would spawn nothing", file=sys.stderr)
            return False
    return True


def inject_new_cargos_into_safety_dps(new_cargos: list[dict]) -> bool:
    """For each entry in new_cargos that lists `safety_dps`, add the new
    cargo (by new_id) to the inputs of the named vanilla DP classes. This
    is the crash safety net — shipping a new cargo with zero vanilla
    consumers crashes MT on world load. The list is per-cargo and
    explicit; no global default. If safety_dps is omitted or empty for an
    entry, that cargo gets no vanilla coverage and you accept the crash
    risk."""
    # Group required vanilla classes by class name -> list of new cargo
    # ids that need to land in that class's inputs.
    by_class: dict[str, list[str]] = {}
    for c in new_cargos:
        for cls in c.get("safety_dps") or []:
            by_class.setdefault(cls, []).append(c["new_id"])
    if not by_class:
        return True
    import copy, tempfile
    examples_dir = Path("CargoImport/delivery_points")
    if not examples_dir.exists():
        print(f"  [boost] {examples_dir} missing — run import_cargo_data.py first", file=sys.stderr)
        return False
    dp_folder_rel = Path("Objects/Mission/Delivery/DeliveryPoint")
    src_root = GAME_CONTENT
    dst_root = MOD_CONTENT_ROOT
    affected = 0
    for ex_path in sorted(examples_dir.glob("*.example.json")):
        try:
            ex = json.loads(ex_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        cls = ex.get("_source_class")
        if cls not in by_class:
            continue
        recipes = ex.get("recipes") or []
        if not recipes:
            continue
        # Add new cargos to the FIRST inputs map we find (every vanilla
        # DP we ship safety-net coverage to has at least one input recipe).
        full_recipes = copy.deepcopy(recipes)
        target_recipe = next((r for r in full_recipes if isinstance(r, dict)
                              and isinstance(r.get("inputs"), dict)), None)
        if target_recipe is None:
            print(f"  [boost] {cls}: no inputs-recipe to attach new cargos — skipped", file=sys.stderr)
            continue
        for new_id in by_class[cls]:
            target_recipe["inputs"][new_id] = 1
        short = cls[:-2] if cls.endswith("_C") else cls
        src_uasset = src_root / dp_folder_rel / f"{short}.uasset"
        dst_uasset = dst_root / dp_folder_rel / f"{short}.uasset"
        if not src_uasset.exists():
            print(f"  [boost] vanilla {src_uasset.name} missing — skipped", file=sys.stderr)
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(full_recipes, tf); spec_path = tf.name
        try:
            r = subprocess.run([
                str(INJECTOR), "mutate-bp-cdo",
                "--mappings",   MAPPINGS,
                "--src-uasset", str(src_uasset),
                "--dst-uasset", str(dst_uasset),
                "--src-class",  cls,
                "--dst-class",  cls,
                "--recipes",    spec_path,
            ], capture_output=True, text=True)
        finally:
            try: os.unlink(spec_path)
            except OSError: pass
        if r.returncode != 0:
            print(r.stdout); print(r.stderr, file=sys.stderr); return False
        for line in r.stdout.splitlines():
            if line.strip(): print(f"    {line}")
        affected += 1
    print(f"  [boost] safety-net injection touched {affected} vanilla DP(s)")
    return True


def prepare_mod_bp_class(tpl: dict) -> bool:
    """For registry entries that ship a custom BP class:
       1. Byte-clone the source .uasset to the target path under the mod, with
          the source class name byte-replaced by the target class name (both
          must be the SAME LENGTH so file offsets stay valid).
       2. If `production_recipes` is set, invoke MTBPInjector mutate-bp-cdo
          to swap ProductionConfigs in the new BP's CDO.
       Idempotent: regenerates from source each call so registry edits take
       effect immediately."""
    tgt_path  = tpl.get("target_bp_path")
    tgt_class = tpl.get("target_bp_class")
    if not tgt_path or not tgt_class:
        return True

    src_class = tpl["bp_class"]
    src_short = src_class[:-2] if src_class.endswith("_C") else src_class
    tgt_short = tgt_class[:-2] if tgt_class.endswith("_C") else tgt_class
    if len(src_short) != len(tgt_short):
        print(f"  ERROR: byte-rename needs equal length, got "
              f"'{src_short}' ({len(src_short)}) vs '{tgt_short}' ({len(tgt_short)})",
              file=sys.stderr)
        return False

    rel = tgt_path[len("/Game/"):] if tgt_path.startswith("/Game/") else tgt_path
    src_uasset = (Path(str(tpl["preload_bp"][0]) if isinstance(tpl["preload_bp"], (list, tuple))
                       else str(tpl["preload_bp"]))).with_name(src_short + ".uasset")
    dst_uasset = MOD_CONTENT_ROOT / Path(rel).parent / (tgt_short + ".uasset")
    dst_uasset.parent.mkdir(parents=True, exist_ok=True)

    recipes = tpl.get("production_recipes")
    if recipes:
        # Mutate CDO + byte-rename in one step. Source schema is in mappings,
        # so the CDO parses correctly there; rename happens after save.
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            json.dump(recipes, tf)
            recipes_path = tf.name
        try:
            r = subprocess.run([
                str(INJECTOR), "mutate-bp-cdo",
                "--mappings",   MAPPINGS,
                "--src-uasset", str(src_uasset),
                "--dst-uasset", str(dst_uasset),
                "--src-class",  src_class,
                "--dst-class",  tgt_class,
                "--recipes",    recipes_path,
            ], capture_output=True, text=True)
        finally:
            # Keep the recipes file when the mutation FAILED: it is the only
            # copy of what was actually sent, and the failure mode is a
            # serializer NRE that says nothing about which recipe caused it.
            try:
                if r.returncode == 0:
                    os.unlink(recipes_path)
            except (OSError, NameError, UnboundLocalError): pass
        if r.returncode != 0:
            print(f"    recipes kept for inspection: {recipes_path}", file=sys.stderr)
            print(r.stdout); print(r.stderr, file=sys.stderr); return False
        for line in r.stdout.splitlines():
            if line.strip(): print(f"    {line}")
        if not _dp_storage_demand(tpl, dst_uasset): return False
    else:
        # No recipe override — just byte-clone the BP under the new name.
        needle  = src_short.encode("ascii")
        replace = tgt_short.encode("ascii")
        # rename_class_only (23 Dec 2026): only the class (<name>_C, Default__<name>_C) and the package path (/<name>).
        # Biker_Female_01's SCS component VARIABLE is also called Biker_Female_01; renaming it took the property away from
        # the new class while the cloned level actor still carries it -> CloneBatch's write died with
        # 'No valid property "Biker_Female_01" in class DiveShopStand01_C' (build_1223_full.log).
        pairs = ([(needle + b"_C", replace + b"_C"), (b"/" + needle, b"/" + replace)]
                 if tpl.get("rename_class_only") else [(needle, replace)])
        for ext in (".uasset", ".uexp"):
            s = src_uasset.with_suffix(ext)
            if not s.exists():
                print(f"  ERROR: source BP missing {s}", file=sys.stderr); return False
            data = s.read_bytes()
            for a, b in pairs: data = data.replace(a, b)
            (dst_uasset.parent / (tgt_short + ext)).write_bytes(data)
    print(f"  prepared mod BP class {tgt_class} at {tgt_path}")
    return True
def edit_vanilla_points() -> bool:
    """26 Dec 2026: delivery_points.json "_vanilla_points" {class without _C: {recipes, storage, demand}} -- the game's own
    point classes shipped with our recipes (Hallim's live fish supplier stores and hands on live fish)."""
    cfg = json.loads(Path("delivery_points.json").read_text(encoding="utf-8")).get("_vanilla_points") or {}
    d = "Objects/Mission/Delivery/DeliveryPoint/"
    return all(prepare_mod_bp_class({"bp_class": n + "_C", "target_bp_class": n + "_C", "target_bp_path": "/Game/" + d + n,
                                     "preload_bp": str(Path(str(GAME_CONTENT)) / (d + n + ".uasset")),
                                     "production_recipes": v["recipes"], "storage": v.get("storage"), "demand": v.get("demand"),
                                     "keep_storage": v.get("keep_storage")})
               for n, v in cfg.items())


def _dp_storage_demand(tpl, dst_uasset):
    """17 Nov 2026: the class's storage caps and demand list, the same injector verbs boat_dps.py uses."""
    def run(args):
        r = subprocess.run([str(INJECTOR)] + args + ["--uasset", str(dst_uasset), "--mappings", MAPPINGS], capture_output=True, text=True)
        out = (r.stdout.strip() or r.stderr.strip())
        print(f"    {out[-200:]}")
        if r.returncode: print(r.stderr, file=sys.stderr)
        return r.returncode == 0
    st = tpl.get("storage")
    # keep_storage: a vanilla class keeps its own by-type caps and general cap, ours are added
    if st and not run(["set-dp-storage"] + (["--keep-types", "1"] if tpl.get("keep_storage") else ["--max", str(max(st.values()))]) + ["--cargo", ",".join(f"{k}={v}" for k, v in st.items())]):
        return False
    dm = tpl.get("demand")
    if dm:
        donor = Path(str(GAME_CONTENT)) / "Objects/Mission/Delivery/DeliveryPoint" / (tpl.get("demand_from", "Factory_Raven") + ".uasset")
        for prop in ("DemandConfigs", "DemandPriority"):
            if not run(["copy-cdo-prop", "--donor", str(donor), "--prop", prop]): return False
        if not run(["set-dp-demand", "--cargo", ",".join(f"{k}={v}" for k, v in dm.items())]): return False
    if tpl.get("destinations_any") and not _drop_cdo_props(dst_uasset, ("DestinationTypes", "DestinationCargoLimits", "DestinationExcludeTypes")):
        return False
    if tpl.get("drop_only") and not _drop_cdo_props(dst_uasset, ("PassiveSupplies", "Supplies", "MaxPassiveDeliveries")):
        return False                                   # 24 Dec 2026: a drop-off point offers nothing (bp_registry drop_only)
    return True


def _drop_cdo_props(dst_uasset, props):
    """17 Dec 2026: take properties off the class default (absent = the native default; for Destination* that is 'any
    point type'), through the injector's own uasset-json round trip, so no new verb is needed."""
    tmp = Path(str(dst_uasset)).with_suffix(".cdo.json")
    try:
        r = subprocess.run([str(INJECTOR), "uasset-json", "--to", str(dst_uasset), "--mappings", MAPPINGS, "--out", str(tmp)],
                           capture_output=True, text=True)
        if r.returncode: print(r.stdout, r.stderr, file=sys.stderr); return False
        a = json.loads(tmp.read_text(encoding="utf-8"))
        n = 0
        for e in a["Exports"]:
            if str(e.get("ObjectName", "")).startswith("Default__") and isinstance(e.get("Data"), list):
                k = len(e["Data"]); e["Data"] = [p for p in e["Data"] if p.get("Name") not in props]; n += k - len(e["Data"])
        tmp.write_text(json.dumps(a), encoding="utf-8")
        r = subprocess.run([str(INJECTOR), "uasset-json", "--from", str(tmp), "--mappings", MAPPINGS, "--out", str(dst_uasset)],
                           capture_output=True, text=True)
        if r.returncode: print(r.stdout, r.stderr, file=sys.stderr); return False
        print(f"    class default: {n} of {', '.join(props)} dropped")
        return True
    finally:
        tmp.unlink(missing_ok=True)


# Fallback template cell used when creating a new WP cell for far coords.
# Chosen for a native-only actor list (no BP wrappers to accidentally carry
# over) and enough actor slots to host dozens of injected BP clones in a
# single cell: 35 slots. Clones replace existing Actors-list entries so the
# PersistentLevel body layout stays the size UE's ULevel::Serialize expects.
# Vanilla WP cell used as the byte-clone template for newly-registered
# mod cells. The chosen cell needs:
#   - a LevelExport with at least 1 Actors slot we can replace
#   - small enough that copying it per delivery point is cheap
#   - no DataLayers in its main-map registration (those gate streaming)
# `0V18V8JBXKXUL8YILWZKCSMB4` was hand-picked and meets all three.
# `auto_pick_template_cell()` falls back to scanning the `_Generated_`
# folder if the preferred cell is missing (e.g. game update renamed it).
_PREFERRED_TEMPLATE_CELL = "66M9SM3WAPM5J7LPZPBOHV94A"  # 0.7.21: the same container-ship cell as 0.7.20's 0V18V8JBXKXUL8YILWZKCSMB4 (cell names are not stable across updates)
_TEMPLATE_CACHE = Path(__file__).with_suffix(".template_cache")

def auto_pick_template_cell() -> str:
    """Return a usable vanilla WP cell name. Order:
       1. Cached result from a prior auto-pick.
       2. The preferred (hand-picked) cell if its .umap still exists.
       3. First scanned cell in size band [4000, 7000] bytes whose byte
          signature begins with a UE5 .umap magic (0xC1832A9E little-endian).
       4. Hardcoded preferred name (will fail later if missing — let it).
    """
    if _TEMPLATE_CACHE.exists():
        cached = _TEMPLATE_CACHE.read_text(encoding="utf-8").strip()
        if cached and (CELLS_DIR / f"{cached}.umap").exists():
            return cached
    pref = CELLS_DIR / f"{_PREFERRED_TEMPLATE_CELL}.umap"
    if pref.exists():
        _TEMPLATE_CACHE.write_text(_PREFERRED_TEMPLATE_CELL, encoding="utf-8")
        return _PREFERRED_TEMPLATE_CELL
    # Scan: small UE5 .umap files in the _Generated_ folder.
    print(f"  [template-cell] preferred '{_PREFERRED_TEMPLATE_CELL}' missing; scanning...", file=sys.stderr)
    UE5_UMAP_MAGIC = b"\x9e\x2a\x83\xc1"
    for p in sorted(CELLS_DIR.glob("*.umap")):
        sz = p.stat().st_size
        if not (4000 <= sz <= 7000): continue
        with open(p, "rb") as f:
            head = f.read(4)
        if head != UE5_UMAP_MAGIC: continue
        name = p.stem
        print(f"  [template-cell] picked '{name}' ({sz}b)", file=sys.stderr)
        _TEMPLATE_CACHE.write_text(name, encoding="utf-8")
        return name
    print(f"  [template-cell] WARNING: no candidate found, falling back to '{_PREFERRED_TEMPLATE_CELL}'", file=sys.stderr)
    return _PREFERRED_TEMPLATE_CELL


TEMPLATE_CELL = auto_pick_template_cell()


@functools.lru_cache(maxsize=None)   # 23k actors x ~10 hits stat'ed the same cells: 250k stats, ~11 s (25 Dec 2026)
def _cell_exists(name: str) -> bool:
    return (CELLS_DIR / f"{name}.umap").exists()


def _pick_owner(hits: list[dict]) -> str | None:
    owners = [(int(h["level"]), h["grid"], h["owner"]) for h in hits]
    owners = [(lvl, grid, name) for (lvl, grid, name) in owners
              if lvl <= 2 and _cell_exists(name)]
    if not owners:
        return None
    owners.sort(key=lambda t: (t[0], 0 if t[1] == "MainGrid" else 1))
    return owners[0][2]


def resolve_cells_batch(points: list[tuple[float, float]]) -> list[str | None]:
    """Resolve all (x, y) points against vanilla WP cells in ONE injector
    invocation. Previous per-point calls reloaded the 30 MB mappings + the
    main Jeju_World.umap each time and dominated pipeline runtime."""
    if not points:
        return []
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump([{"x": x, "y": y} for (x, y) in points], tf)
        in_path = tf.name
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        out_path = tf.name
    try:
        r = subprocess.run(
            [str(INJECTOR), "find-cells-batch",
             "--main", str(JEJU_MAIN),
             "--mappings", MAPPINGS,
             "--spec", in_path,
             "--output", out_path],
            capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout); print(r.stderr, file=sys.stderr)
            return [None] * len(points)
        data = json.loads(Path(out_path).read_text(encoding="utf-8"))
    finally:
        for p in (in_path, out_path):
            try: os.unlink(p)
            except OSError: pass
    return [_pick_owner(entry.get("containing", [])) for entry in data]


def resolve_cell(x: float, y: float) -> str | None:
    """Single-point wrapper (kept for backwards compat); routes through batch."""
    return resolve_cells_batch([(x, y)])[0]


def make_cell_name(seed: str) -> str:
    """Deterministic 25-char [A-Z0-9] name derived from a seed string."""
    h = hashlib.sha1(seed.encode()).hexdigest().upper()
    # Keep 25 alphanumeric chars (vanilla cell names look like base32)
    safe = "".join(c for c in h if c in "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ")[:25]
    return "MOD" + safe[:22]


def entry_seed(e: dict) -> str:
    """Content-hash seed for a BP entry — guarantees a unique cell per actor
    identity (same pose + same BP → same cell name across runs)."""
    return "|".join(str(e.get(k, "")) for k in
                    ("X", "Y", "Z", "Pitch", "Yaw", "Roll",
                     "blueprint_path", "blueprint_class"))


def cell_spec(new_cell: str, x: float, y: float, mod_gen_dir: Path,
              hier_level: int = -1, grid_levels_index: int = 0,
              extent: float | None = None) -> dict:
    """Spec for one cell registration. Consumed by register-cells-batch so N
    cells land in the main map via a single UAssetAPI load/save."""
    # DO NOT widen this to make cells stream earlier. `extent` feeds the grid
    # coordinate calculation, so raising it collapses distinct cells onto the
    # same grid key -- 2500 foliage cells landed on a handful of keys and the
    # entire island's foliage stopped rendering. Content BOUNDS are the safe
    # lever for streaming distance (see MTMI_FOLIAGE_CELL_PAD); extent is not.
    # Default follows MainGrid's hierarchy. Another grid has its own cell
    # size, so the caller states the half-cell-size outright rather than
    # having it derived from a level number that means something else there.
    if extent is None:
        extent = 6400 * (2 ** (hier_level + 1))
    return {
        "template-cell":     TEMPLATE_CELL,
        "new-cell-name":     new_cell,
        "x":                 f"{x}",
        "y":                 f"{y}",
        "extent":            str(extent),
        "grid":              "MainGrid",
        "hier-level":        str(hier_level),
        "grid-levels-index": str(grid_levels_index),
        "cells-dir":         str(CELLS_DIR),
        "mod-cells-dir":     str(mod_gen_dir),
    }


def register_cells_batch(main_in: str, main_out: str, specs: list[dict], jobs: int = 1) -> bool:
    """Register all pending cells against the main map in one load/save. jobs: threads for the cells' file copies."""
    if not specs:
        return True
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
        json.dump(specs, tf)
        spec_path = tf.name
    try:
        r = subprocess.run([
            str(INJECTOR), "register-cells-batch",
            "--main",     main_in,
            "--output",   main_out,
            "--mappings", MAPPINGS,
            "--spec",     spec_path,
            "--jobs",     str(jobs),
        ], capture_output=True, text=True)
    finally:
        try: os.unlink(spec_path)
        except OSError: pass
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr, file=sys.stderr)
        return False
    for line in r.stdout.splitlines():
        if line.strip(): print(f"    {line}")
    # The 1 km short cells load only within 256 m of their grid square: content far outside it vanishes next to the player.
    off = [m for m in re.finditer(r"Position=\((\S+?),(\S+?),0\) Extent=51200\s+New cell ContentBounds="
                                  r"\((\S+?)\.\.(\S+?), (\S+?)\.\.(\S+?)\)", r.stdout)
           for px, py, x0, x1, y0, y1 in [map(float, m.groups())]
           if max(px - x0, x1 - px, py - y0, y1 - py) > 51200 + 25600 + 12800]
    if off:
        print(f"  {len(off)} short cell(s) reach far outside their grid square, e.g. {off[0].group(0)!r}: "
              "the level's lattice moved (inject_foliage_cells.short_square)", file=sys.stderr)
        return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--gen-dir", required=True, help="Mod _Generated_ directory")
    ap.add_argument("--main-in", help="Jeju_World.umap to modify for new cells")
    ap.add_argument("--main-out", help="Output Jeju_World.umap after new-cell registrations")
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    entries = []
    for group in cfg.get("blueprint_actors", {}).values():
        if isinstance(group, list):
            entries.extend(group)

    # Slim delivery_points section — placement data + delivery_key only.
    # The actual config (label, recipes, marker/icon, storage cap) lives in
    # delivery_points.json and was loaded into REGISTRY at import time.
    for dp in cfg.get("delivery_points", []) or []:
        if not isinstance(dp, dict): continue
        # Pure-comment entries: every key starts with '_' (e.g. just a
        # standalone {"_comment": "Noksan dock test rig"}). Silently
        # skipped so authors can annotate the list inline.
        if dp and all(k.startswith("_") for k in dp.keys()):
            continue
        dp_key = dp.get("delivery_key")
        if not dp_key:
            print(f"  delivery_points entry missing delivery_key — skipped"); continue
        reg_key = f"DeliveryPoint_{dp_key}"
        if reg_key not in REGISTRY:
            print(f"  delivery_points: '{dp_key}' not in delivery_points.json — skipped")
            continue
        entries.append({
            "X": dp.get("X"), "Y": dp.get("Y"), "Z": dp.get("Z"),
            "Pitch": dp.get("Pitch", 0.0), "Roll": dp.get("Roll", 0.0), "Yaw": dp.get("Yaw", 0.0),
            "asset_key": reg_key,
            "blueprint_class": REGISTRY[reg_key]["bp_class"],
            "interaction_box": dp.get("interaction_box"),   # 23 Nov 2026: import_meshes "span"
        })

    # Roads drawn in the editor (ue.py -> roads.json) and roads generated from the
    # placed road tiles (road_tiles.py -> roads_auto.json): a cloned vanilla road
    # per spline, carrying the spline's own points and settings.
    from mt_paths import STATIC_MESHES_DIR, IMPORT_OFFSET_X, IMPORT_OFFSET_Y, IMPORT_OFFSET_Z
    # Mangalia's footprint (game cm, + 500 m), from its own design: dc_work/metropolis/design.py
    sys.path.insert(0, str(Path(__file__).resolve().parent / "dc_work" / "metropolis"))
    import design as _mdesign
    _mx, _my = _mdesign.to_world(*_mdesign.coast())
    # 24 Dec 2026: the airport's platform off the east tip (dc_work/metropolis/airport) counts as Mangalia (no shadow cells)
    _ap = Path(__file__).resolve().parent / "dc_work" / "metropolis" / "airport" / "airport_layout.json"
    if _ap.is_file():
        import numpy as _np
        _rv = _np.array(json.loads(_ap.read_text(encoding="utf-8"))["revetment"]) / 1000.0
        _ax, _ay = _mdesign.to_world(_rv[:, 0], _rv[:, 1])
        _mx, _my = _np.r_[_mx, _ax], _np.r_[_my, _ay]
    import layout_bay as _mbay
    # 16 Dec 2026: the stop actor stands SHELTER_BACK behind the bay's kerb; its stopping box goes to the bay lane's centre
    MANGALIA_STOP_REACH_CM = round((_mbay.SHELTER_BACK + _mbay.BAY_W / 2) * 100)      # 375 (was 520 at 3.6 m / 3 m bays)
    MANGALIA_BOX = (_mx.min() * 100 - 50000, _mx.max() * 100 + 50000, _my.min() * 100 - 50000, _my.max() * 100 + 50000)
    _roads = []
    for _rp in (STATIC_MESHES_DIR / "roads.json", STATIC_MESHES_DIR / "roads_auto.json",
                STATIC_MESHES_DIR / "roads_metropolis.json"):   # Constanta (dc_work/metropolis/city.py, 1 Dec 2026)
        if _rp.name == "roads_metropolis.json" and os.environ.get("MTMI_METRO_ROADS", "1").strip() == "0":
            print("  roads_metropolis.json skipped (MTMI_METRO_ROADS=0)"); continue   # 7 Dec 2026 bisect
        if _rp.is_file():
            _new = json.loads(_rp.read_text(encoding="utf-8"))
            if _rp.name == "roads_metropolis.json":   # 2,471 pieces: a road renders nothing, so no shadow cell each
                for _r in _new:
                    _r["no_shadow"] = True
            _roads += _new
    # 16 Dec 2026: the circuits' access roads as GPS roads (courses.json "gps_roads", RoadFlags 3: no traffic). Here, not
    # with the courses below, so road_nav (same order) puts them in the graph; a road renders nothing: no shadow cell
    _cj_gps = Path(__file__).resolve().parent / "dc_work" / "racetrack" / "courses.json"
    if _cj_gps.is_file() and os.environ.get("MTMI_COURSES", "1") != "0":   # MTMI_COURSES=0: no racetrack roads/courses (22 Dec scaffold ladder)
        for _c in json.loads(_cj_gps.read_text(encoding="utf-8"))["courses"].values():
            _roads += [dict(_r, no_shadow=True) for _r in _c.get("gps_roads", [])]
    for r in _roads:
        st = dict(r.get("settings") or {})
        # 7 Dec 2026: settings carry LaneWidth in METRES (road_nav reads them so); the actor property is cm, as every
        # vanilla road (300-800). The 7 Dec "0 jobs with cm" was the save, not the pak: from the same 0-job save (8 Dec)
        # cm gave 2,680 jobs by min 11 vs 1,678-2,110 for metres, and the minimap draws full-width roads. Default on.
        if "LaneWidth" in st and os.environ.get("MTMI_ROAD_LANEWIDTH_CM", "1").strip() == "1":
            st["LaneWidth"] = round(float(st["LaneWidth"]) * 100, 2)
        # MapDrawWidth (1 Dec 2026): Mangalia's invisible link road sets it ~0 so the map and minimap draw no line over the sea
        kinds = {"float": ("SpeedLimitKPH", "LaneWidth", "MapDrawWidth"), "int": ("NumForwardLanes", "NumBackwardLanes", "RoadFlags")}
        entries.append({
            "X": r["X"] + IMPORT_OFFSET_X, "Y": r["Y"] + IMPORT_OFFSET_Y, "Z": r["Z"] + IMPORT_OFFSET_Z,
            "Pitch": r.get("Pitch", 0.0), "Yaw": r.get("Yaw", 0.0), "Roll": r.get("Roll", 0.0),
            "asset_key": "Road", "blueprint_class": REGISTRY["Road"]["bp_class"],
            "spline_points": r["points"], "no_shadow": bool(r.get("no_shadow")),
            **{f"road_{k}": ",".join(f"{n}={st[n]}" for n in names if n in st) for k, names in kinds.items()},
        })
        print(f"  road: {r.get('label')} ({len(r['points'])} points) {st or ''}")

    # Race courses (2 Dec 2026): dc_work/racetrack/courses.json, written by its design/courses.py. AFTER every other
    # road, so the road clones road_nav numbers (roads.json, roads_auto, roads_metropolis) keep their numbers; the
    # course line stays out of the GPS graph that way, as vanilla's do.
    _cj = Path(__file__).resolve().parent / "dc_work" / "racetrack" / "courses.json"
    if _cj.is_file() and os.environ.get("MTMI_COURSES", "1") != "0":
        for _key, _c in json.loads(_cj.read_text(encoding="utf-8"))["courses"].items():
            r = _c["course_road"]; st = r["settings"]
            entries.append({
                "X": r["X"] + IMPORT_OFFSET_X, "Y": r["Y"] + IMPORT_OFFSET_Y, "Z": r["Z"] + IMPORT_OFFSET_Z,
                "Pitch": 0.0, "Yaw": 0.0, "Roll": 0.0, "asset_key": "Road", "blueprint_class": REGISTRY["Road"]["bp_class"],
                "spline_points": r["points"], "no_shadow": True,
                "road_float": f"LaneWidth={st['LaneWidth']}",
                "road_int": f"RoadFlags={st['RoadFlags']},NumForwardLanes={st['NumForwardLanes']},NumBackwardLanes={st['NumBackwardLanes']}",
                "actor_edits": {"enum": f"RoadType={st['RoadType']}", "fname": f"CourseKey={st['CourseKey']}"},
            })
            for sec in _c["race_sections"]:
                x, y, z = sec["location_game_cm"]
                entries.append({"X": x, "Y": y, "Z": z, "Pitch": sec.get("pitch_deg", 0.0), "Yaw": sec["yaw_deg"], "Roll": sec.get("roll_deg", 0.0),
                                "asset_key": "RaceSection", "blueprint_class": REGISTRY["RaceSection"]["bp_class"],
                                "ScaleX": sec["box_scale"][0], "ScaleY": sec["box_scale"][1], "ScaleZ": sec["box_scale"][2],
                                "no_shadow": True,
                                "actor_edits": {"fname": f"CourseName={_key}", "int": f"RaceSectionIndex={sec['RaceSectionIndex']}"}})
            ic = _c["map_icon"]; x, y, z = ic["location_game_cm"]
            entries.append({"X": x, "Y": y, "Z": z, "Pitch": 0.0, "Yaw": 0.0, "Roll": 0.0,
                            "asset_key": "RaceTrackIcon", "blueprint_class": REGISTRY["RaceTrackIcon"]["bp_class"], "no_shadow": True,
                            "component_edits": {"MTMapIconPlaceName": {"text": f"PlaceName=Courses|{_key}_Name|{ic['PlaceName']}"}}})
            for g in _c["grid"]:
                x, y, z = g["location_game_cm"]
                entries.append({"X": x, "Y": y, "Z": z, "Pitch": 0.0, "Yaw": g["yaw_deg"], "Roll": 0.0,
                                "asset_key": "RaceGrid", "blueprint_class": REGISTRY["RaceGrid"]["bp_class"],
                                "actor_edits": {"int": f"GridIndex={g['GridIndex']}"},
                                # the circuit's own grid-box markings are on the asphalt already: no second decal
                                "component_edits": {"GridDecalMesh": {"object": "StaticMesh=None"}}})
            print(f"  course {_key}: road + {len(_c['race_sections'])} race sections + map icon + {len(_c['grid'])} grid slots")

    if not entries:
        print("No blueprint_actors / delivery_points entries.")
        return 0

    gen_dir = Path(args.gen_dir)
    gen_dir.mkdir(parents=True, exist_ok=True)
    seeded: set[str] = set()

    main_in = args.main_in
    main_out = args.main_out or main_in
    created_cells: dict[tuple[int, int], str] = {}
    # For created cells we replace template slots in-place (can't grow Actors
    # list without bloating per-actor metadata, which UE rejects). Count the
    # slot index per created cell so each actor goes into the next slot.
    slot_counter: dict[str, int] = {}
    # One actor per cell. Template has 4 slots but spawning multiple BP actors
    # in the same cell has proven brittle (neighbor slots sometimes fail to
    # spawn). 1-per-cell gives reliable placement; we just register more L-1
    # tiles. User OK'd this explicitly.
    MAX_SLOTS_PER_CREATED_CELL = 1

    # DEBUG: set MAX_BP=1 to clone only the first entry.
    _max = int(os.environ.get("MAX_BP", "999999"))
    if _max < len(entries):
        print(f"  [debug] MAX_BP={_max} — limiting from {len(entries)} entries")
        entries = entries[:_max]
    # DEBUG: set BP_SKIP=ParkingSmall,Garage to skip specific BP classes
    _skip = set(k.strip() for k in os.environ.get("BP_SKIP", "").split(",") if k.strip())
    if _skip:
        before = len(entries)
        # Match on either blueprint_class or the short name derived from asset_key
        def _match(e):
            cls = e.get("blueprint_class", "")
            return cls in _skip or any(k in cls for k in _skip)
        entries = [e for e in entries if not _match(e)]
        print(f"  [debug] BP_SKIP={sorted(_skip)} — {before} -> {len(entries)} entries")
    # 2 Dec 2026: deliveries vanished game-wide on the first build with Mangalia's 659 traffic lights (bisect).
    # MTMI_TRAFFIC_LIGHTS: "probe" (default) keeps the first one only, "all" keeps every one, "0" none.
    _tl = os.environ.get("MTMI_TRAFFIC_LIGHTS", "probe").strip().lower()
    if _tl == "1": _tl = "all"   # 23 Dec: the 0.7.21 light probe uses MTMI_TRAFFIC_LIGHTS=1 (build.bat add-traffic-groups) = keep every pole
    if _tl != "all":
        _tls = [e for e in entries if e.get("asset_key") == "TrafficLight"]
        _keep = _tls[:1] if _tl == "probe" else []
        entries = [e for e in entries if e.get("asset_key") != "TrafficLight" or any(e is k for k in _keep)]
        print(f"  traffic lights: {len(_keep)} of {len(_tls)} kept (MTMI_TRAFFIC_LIGHTS={_tl})")
    # 7 Dec 2026 bisect (job generation dead since Mangalia): MTMI_MANGALIA_DPS=0 drops Mangalia's delivery points,
    # MTMI_MANGALIA_POIS=0 its POI_ actors (by the Mangalia box). Default: both on.
    _mdp_pre = ("DeliveryPoint_" + p for p in ("Constanta_", "Mangalia_", "Tomis_", "Ovidiu_", "Mamaia_", "Navodari_", "Midia_", "Agigea_"))
    _mdp_pre = tuple(_mdp_pre)
    if os.environ.get("MTMI_MANGALIA_DPS", "1").strip() == "0":
        _n = len(entries); entries = [e for e in entries if not str(e.get("asset_key", "")).startswith(_mdp_pre)]
        print(f"  Mangalia delivery points: {_n - len(entries)} dropped (MTMI_MANGALIA_DPS=0)")
    if os.environ.get("MTMI_MANGALIA_POIS", "1").strip() == "0":
        _poi = lambda e: str(e.get("asset_key", "")).startswith("POI") and MANGALIA_BOX[0] < e["X"] < MANGALIA_BOX[1] and MANGALIA_BOX[2] < e["Y"] < MANGALIA_BOX[3]
        _n = len(entries); entries = [e for e in entries if not _poi(e)]
        print(f"  Mangalia POIs: {_n - len(entries)} dropped (MTMI_MANGALIA_POIS=0)")
    # 22 Dec 2026 scaffold ladder: MTMI_DROP_KEYS=<asset_key prefixes> leaves whole BP families out of a step build
    _dk = tuple(x.strip() for x in os.environ.get("MTMI_DROP_KEYS", "").split(",") if x.strip())
    if _dk:
        _n = len(entries); entries = [e for e in entries if not str(e.get("asset_key", "")).startswith(_dk)]
        print(f"  MTMI_DROP_KEYS: {_n - len(entries)} entries dropped ({','.join(_dk)})")

    # delivery_points.json `new_cargos` list: each entry clones a vanilla
    # cargo row into a new id and applies arbitrary field overrides
    # (PaymentPer1Km, BasePayment, SpawnProbability, ...). Recipes
    # reference the new ids by name. Per-cargo `safety_dps` lists vanilla
    # DP classes whose inputs the new cargo gets injected into — required
    # because shipping a new cargo with zero vanilla consumers crashes
    # MT on world load.
    if os.environ.get("MTMI_SKIP_CARGO") == "1":
        # --skip-cargo: ignore all cargo. Still wipe any stale mod-shipped
        # cargo asset from a prior run (materialize([]) ships none), but build
        # no new Cargos_01 and run no safety-DP injection.
        print("  [--skip-cargo] ignoring cargo (new_cargos + safety_dps)")
        if not materialize_new_cargos([]): return 1
    else:
        new_cargos = load_new_cargos()
        if not materialize_new_cargos(new_cargos): return 1
        if not inject_new_cargos_into_safety_dps(new_cargos): return 1
    if not edit_vanilla_points(): return 1

    # First pass: resolve/create destination cell per entry, group entries by
    # cell. Second pass: run ONE clone-batch call per cell (all clones into
    # that cell happen in a single UAssetAPI load/save).
    grouped: dict[str, list] = {}   # cell_name -> list[(entry, tpl, is_created)]

    # Auto-shard state: when the home L-1 tile fills up, spill into adjacent
    # L-1 tiles (same hier-level, neighbor grid coords). WP streams neighbor
    # tiles together with the home tile, so the actors spawn as if in one
    # big cell — without needing higher hierarchical levels (whose key math
    # in register-new-cell isn't verified).
    # Expanding ring of tile offsets around the home tile. Generated on demand
    # so there's no cap on how many actors can be placed at one island — each
    # extra shard adds MAX_SLOTS_PER_CREATED_CELL slots. Order: center, then
    # rings of increasing Chebyshev distance (1, 2, 3, ...).
    def tile_offset(idx: int) -> tuple[int, int]:
        if idx == 0:
            return (0, 0)
        # Find ring r such that (2r-1)^2 <= idx < (2r+1)^2.
        r = 1
        while (2 * r + 1) ** 2 <= idx:
            r += 1
        local = idx - (2 * r - 1) ** 2       # 0..(8r-1)
        side = 2 * r                          # length of each ring side
        s = local // side                     # which side 0..3
        t = local %  side                     # position along side
        if s == 0: return ( r,     -r + t)    # right
        if s == 1: return ( r - t,  r)        # top
        if s == 2: return (-r,      r - t)    # left
        return (-r + t, -r)                   # bottom

    # Absolute tile (gx, gy) -> cell_name already registered for it. Shared
    # across homes so two entries whose home tiles spill into the same
    # physical neighbor tile reuse the same cell instead of registering twice.
    registered_tiles: dict[tuple[int, int], str] = {}
    # Per-home spiral progress so we deterministically fan out around each home.
    home_rings: dict[tuple[int, int], int] = {}
    # Deferred cell registrations. Flushed in ONE register-cells-batch call
    # after the first pass; registering per-actor was re-serializing the huge
    # Jeju_World.umap N times and dominated pipeline runtime.
    pending_cells: list[dict] = []

    # Materialize any mod-shipped BP classes referenced by entries: byte-clone
    # the source .uasset under the mod folder and (optionally) mutate its CDO.
    # Done once up-front so all clone-batch work that follows uses the final
    # state of the mod assets.
    # Each class is its own files and its own injector runs. Two keys on one target stay in order, on one thread.
    prepared_keys = set()
    by_target: dict[str, list] = {}
    for e in entries:
        k = e.get("asset_key")
        tpl = REGISTRY.get(k) if k else None
        if not tpl or not tpl.get("target_bp_path") or k in prepared_keys: continue
        by_target.setdefault(tpl["target_bp_path"], []).append(tpl)
        prepared_keys.add(k)
    if not all(pmap(lambda tpls: all(prepare_mod_bp_class(t) for t in tpls), by_target.values(), workers(0.6))):
        return 1

    # First-touch lazy bulk-pull: cell resolution loads vanilla cell files
    # MTBPInjector walks. The list of needed cells is runtime-determined
    # from the user's placement set, so we can't pre-extract just the
    # right subset. We pull the full tree (map_cells_all) when it's either
    # SPARSE (never pulled) or STALE (game pak changed since it was pulled,
    # per bootstrap_extract's fingerprint). Both detected here; the
    # repak+AES path means only the game install is needed. Once current,
    # this is a cheap fingerprint check that skips the 2.7GB extraction.
    cells_sparse = CELLS_DIR.is_dir() and len(list(CELLS_DIR.glob("*.umap"))) < 100
    cells_stale = False
    try:
        from bootstrap_extract import stale_bundles
        cells_stale = bool(stale_bundles(["map_cells_all"]))
    except Exception:
        pass
    if cells_sparse or cells_stale:
        why = "sparse" if cells_sparse else "stale (game pak changed)"
        print(f"  [cells] local _Generated_ is {why}; bulk-extracting all WP cells from the game pak (one-time, ~2.7GB)")
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "bootstrap_extract.py"),
                            "map_cells_all"], capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stdout); print(r.stderr, file=sys.stderr); return 1
        for line in r.stdout.splitlines():
            if line.strip(): print(f"    {line}")
    # Pre-resolve every entry's vanilla-cell membership in a single injector
    # invocation. Previously this was a per-entry subprocess call that each
    # reloaded mappings + Jeju_World.umap.
    # MTMI_LAMP_CELLS=1 (26 Dec 2026, perf): the ~13,000 lamps leave the persistent level (always loaded, ~56,000 objects; a game
    # function walks every loaded lamp each frame, 0.6 ms) for the 256 m foliage render cell of their own tile.
    # inject_foliage_cells.py clones them there: those cells are built after this step. In its own tile a lamp is loaded
    # wherever it can be seen (the 2 Dec "spiralled away" cells were not).
    lamp_file = WORK_DIR / "lamp_cells.json"
    lamp_file.unlink(missing_ok=True)
    if os.environ.get("MTMI_LAMP_CELLS", "") == "1" and os.environ.get("MTMI_NO_FOLIAGE", "") != "1":
        kinds = ("LampStreet", "LampFlood", "LampWall")
        lamps = [e for e in entries if e.get("asset_key") in kinds]
        entries = [e for e in entries if e.get("asset_key") not in kinds]
        lamp_file.write_text(json.dumps([{
            "source_umap": str(t["source_umap"]), "source_actor": t["source_actor"], "preload_bp": str(t["preload_bp"]),
            "x": e["X"], "y": e["Y"], "z": e["Z"], "pitch": e.get("Pitch", 0.0), "yaw": e.get("Yaw", 0.0),
            "roll": e.get("Roll", 0.0)} for e in lamps for t in (REGISTRY[e["asset_key"]],)]), encoding="utf-8")
        print(f"  MTMI_LAMP_CELLS: {len(lamps):,} lamps go into the foliage cells")
    resolved_cells = resolve_cells_batch([(e["X"], e["Y"]) for e in entries])

    def pick_cell_for_entry(e, i):
        # Returns (cell_name, is_created)
        bp_class = e.get("blueprint_class", "")
        tpl = template_for_class(bp_class)
        force_new = bool(tpl and tpl.get("force_new_cell"))
        cell = None if force_new else resolved_cells[i]
        if cell is not None:
            return cell, False
        home = (int(e["X"] // 12800), int(e["Y"] // 12800))
        # Try existing tiles already assigned around this home (any ring step
        # previously taken for this home, including step 0 = home tile itself).
        steps_taken = home_rings.get(home, 0)
        for i in range(steps_taken + 1):
            dx, dy = tile_offset(i) if i <= steps_taken else (0, 0)
            tile = (home[0] + dx, home[1] + dy)
            cname = registered_tiles.get(tile)
            if cname and slot_counter.get(cname, 0) < MAX_SLOTS_PER_CREATED_CELL:
                return cname, True
        # All known tiles for this home full — take the next spiral step.
        while True:
            dx, dy = tile_offset(steps_taken)
            tile = (home[0] + dx, home[1] + dy)
            steps_taken += 1
            home_rings[home] = steps_taken
            existing = registered_tiles.get(tile)
            if existing:
                # Tile already registered (by another home's spiral). Reuse if
                # it has room; otherwise keep walking.
                if slot_counter.get(existing, 0) < MAX_SLOTS_PER_CREATED_CELL:
                    return existing, True
                continue
            cx = (tile[0] + 0.5) * 12800.0
            cy = (tile[1] + 0.5) * 12800.0
            new_cell = make_cell_name(entry_seed(e))
            print(f"  [{entry_idx_ref[0]}] home {home} step {steps_taken}: queued L-1 cell '{new_cell}' at tile {tile}")
            pending_cells.append(cell_spec(new_cell, cx, cy, gen_dir))
            registered_tiles[tile] = new_cell
            seeded.add(new_cell)
            return new_cell, True

    # Sentinel for entries injected directly into the persistent level of the
    # main map instead of into a WP cell. clone-batch can target Jeju_World.umap
    # the same way it targets a cell — the underlying actor-clone code only
    # cares about LevelExport semantics, not the package name.
    MAIN_LEVEL_KEY = "__MAIN_LEVEL__"

    entry_idx_ref = [0]
    for i, e in enumerate(entries):
        entry_idx_ref[0] = i
        bp_class = e.get("blueprint_class")
        # Prefer asset_key lookup — multiple registry entries may share the
        # same blueprint_class (FarmCorn + FarmTransformer both Farm_Corn_C),
        # so class-based lookup picks the wrong one.
        key = e.get("asset_key")
        tpl_entry = REGISTRY.get(key) if key else None
        if not tpl_entry:
            tpl_entry = template_for_class(bp_class)
        if not tpl_entry:
            print(f"  [{i}] skipped — no registry entry for {key or bp_class}")
            continue

        # Heavy BPs (delivery points etc.) crash the WP cell-streaming path
        # because cells validate stricter than persistent-level load. Route
        # them straight into Jeju_World.umap — same context as vanilla
        # instances of the class.
        if tpl_entry.get("inject_into_main"):
            print(f"  [{i}] {bp_class} @ ({e['X']}, {e['Y']}, {e['Z']}) -> MAIN persistent level")
            grouped.setdefault(MAIN_LEVEL_KEY, []).append((e, tpl_entry, False, None))
            # WP-coverage shadow: a persistent-level actor only renders when
            # WP streams the area containing its coords. Vanilla cells cover
            # most of Jeju but custom-island / outside-bounds coords aren't
            # streamed unless we register a mod cell there. Reuse the same
            # spiral the parking pipeline uses (auto-dedup by tile).
            # 21 Nov 2026: not for treasure spawners -- they render nothing (the cargo they spawn is its own actor), the
            # seabed's foliage cells stream every sea tile anyway, and 600 scattered spawners each queued a cell of their
            # own: 723 registrations re-writing the 246k-export map, an hour of the v8 build's step 3
            # 1 Dec 2026: nor inside Mangalia (dc_work/metropolis): its greenery and furniture foliage cells stream every
            # city tile, and ~1,300 POIs/DPs/spawners there would each queue a tile of their own (~700 registrations)
            _in_mangalia = MANGALIA_BOX[0] < e["X"] < MANGALIA_BOX[1] and MANGALIA_BOX[2] < e["Y"] < MANGALIA_BOX[3]
            if resolved_cells[i] is None and not str(key).startswith("Treasure_") and not e.get("no_shadow") and not _in_mangalia:
                home = (int(e["X"] // 12800), int(e["Y"] // 12800))
                if home not in registered_tiles:
                    cx = (home[0] + 0.5) * 12800.0
                    cy = (home[1] + 0.5) * 12800.0
                    new_cell = make_cell_name(f"shadow_{home}")
                    print(f"        [shadow-cell] queuing WP cell '{new_cell}' at tile {home} so the persistent-level actor at ({e['X']}, {e['Y']}) gets streamed")
                    pending_cells.append(cell_spec(new_cell, cx, cy, gen_dir))
                    registered_tiles[home] = new_cell
                    seeded.add(new_cell)
            continue

        cell, needs_create = pick_cell_for_entry(e, i)
        if cell is None:
            print(f"  [{i}] failed to pick/create cell for ({e['X']},{e['Y']})", file=sys.stderr)
            return 1
        # Seed cell from vanilla once (for existing vanilla cells). The
        # bulk map_cells_all extraction above guarantees the cell is
        # present in CELLS_DIR, so this is a plain copy into the mod's
        # _Generated_ working dir.
        if not needs_create and cell not in seeded:
            for ext in (".umap", ".uexp"):
                src = CELLS_DIR / f"{cell}{ext}"
                dst = gen_dir / f"{cell}{ext}"
                if src.exists():
                    shutil.copy2(src, dst)
            seeded.add(cell)

        if os.environ.get("SKIP_BP_CLONE") == "1":
            print(f"  [{i}] SKIP_BP_CLONE=1 — cell registered, actor clone skipped")
            continue

        # Bump slot counter for created cells (used by next entry's shard check).
        if needs_create:
            slot_counter[cell] = slot_counter.get(cell, 0) + 1
            assigned_slot = slot_counter[cell] - 1
        else:
            assigned_slot = None

        print(f"  [{i}] {bp_class} @ ({e['X']}, {e['Y']}, {e['Z']}) -> cell {cell}" + (f" slot={assigned_slot}" if assigned_slot is not None else ""))
        grouped.setdefault(cell, []).append((e, tpl_entry, needs_create, assigned_slot))

    # Second pass: build a super-batch job list covering every target cell.
    # Cell registrations AND clone jobs run in ONE injector invocation via
    # register-and-clone so the 30 MB MotorTown.usmap is parsed exactly once
    # for the entire BP phase.
    import json as _json, tempfile
    label_table = build_label_stringtable([e for e, _t, _c, _s in
                                       (x for items in grouped.values() for x in items)])
    jobs = []
    for cell, items in grouped.items():
        specs = []
        for (e, tpl, is_created, assigned_slot) in items:
            spec = {
                "source_umap":  str(tpl["source_umap"]),
                "source_actor": tpl["source_actor"],
                "x": e["X"], "y": e["Y"], "z": e["Z"],
                "pitch": e.get("Pitch", 0.0),
                "yaw":   e.get("Yaw", 0.0),
                "roll":  e.get("Roll", 0.0),
            }
            # Optional: rewrite the cloned actor's class to point at a NEW
            # BP class shipped by the mod (makes the instance a distinct type
            # rather than another copy of the source's class).
            if tpl.get("target_bp_path") and tpl.get("target_bp_class"):
                spec["target_bp_path"]  = tpl["target_bp_path"]
                spec["target_bp_class"] = tpl["target_bp_class"]
            # Tell CloneBatch to synthesize the persistent-level actor
            # metadata blob (label + FGuid) when this entry targets the main
            # map; without it MT's mission/save subsystems can't key the actor.
            if tpl.get("inject_into_main"):
                spec["main_inject"] = True
            # Recipes live in the Mod* class CDO and NOWHERE else.
            #
            # They used to be written here as a per-instance override too, back
            # when it was unclear whether MT honoured the CDO. It does -- every
            # delivery point gets its own generated class -- and the duplicate
            # was what broke compat layers: a serialized instance property wins
            # over the CDO, the instance lives in the MAP, and a compat layer
            # ships no map. So the layer's CDO was correct, shipped, and mounted
            # last, and the base map's baked-in copy overrode it anyway.
            # Galati read its vanilla recipes with the Proxy pak sitting right
            # there holding the other 54.
            # Per-PLACEMENT label wins over the template's. A registry entry
            # carries one label for the whole asset type, which is right for a
            # delivery point (one entry, one point) and wrong for bus stops,
            # where every placement is a different station and they would
            # otherwise all display the same name.
            if e.get("zone_key"):
                spec["zone_key"] = e["zone_key"]
            if e.get("zone_color"):
                spec["zone_color"] = e["zone_color"]
            if e.get("outline_points"):
                spec["outline_points"] = e["outline_points"]
            _ol = e.get("outline")
            if isinstance(_ol, (list, tuple)) and len(_ol) >= 2:
                spec["outline_x"] = float(_ol[0])
                spec["outline_y"] = float(_ol[1])
            for _k, _f in (("ScaleX", "scale_x"), ("ScaleY", "scale_y"), ("ScaleZ", "scale_z")):
                if e.get(_k) is not None:
                    spec[_f] = float(e[_k])
            if e.get("bus_link"):
                spec["bus_link"] = e["bus_link"]
            if tpl.get("share_key"):
                spec["share_key"] = tpl["share_key"]
            if tpl.get("inventory_share"):
                spec["inventory_share"] = tpl["inventory_share"]
            for _k in ("spline_points", "road_float", "road_int"):
                if e.get(_k):
                    spec[_k] = e[_k]
            # per-clone property edits (19 Nov 2026, the treasure spawners): the entry's own win over the template's
            _ae = e.get("actor_edits") or tpl.get("actor_edits")
            if _ae:
                spec["actor_edits"] = _ae
            if e.get("component_edits") or tpl.get("component_edits"):   # 22 Dec 2026: a template may carry them (DiveShop)
                spec["component_edits"] = e.get("component_edits") or tpl["component_edits"]
            elif e.get("asset_key") == "BusStop" and e.get("actor_label") == AIRPORT_STOP:
                spec["component_edits"] = AIRPORT_STOP_EDITS
            elif e.get("asset_key") == "BusStop" and e.get("actor_label") in HELI_STOPS:
                spec["component_edits"] = {"BusStopInteractionMesh": {"vec": f"RelativeLocation=0:-{HELI_STOPS[e['actor_label']]}:150,RelativeScale3D=16:16:4"}}
            elif (e.get("asset_key") == "BusStop" and MANGALIA_BOX[0] < e["X"] < MANGALIA_BOX[1]
                  and MANGALIA_BOX[2] < e["Y"] < MANGALIA_BOX[3]):
                # 15 Dec 2026 (user: the stop's target sat 1-2 m up on the sidewalk): a Mangalia shelter stands 3.6 m
                # behind its bay's kerb (layout), the BP's stopping box (BusStopInteractionMesh) only 3 m in front of
                # it. Moved onto the bay lane: 3.6 m + 1.6 m (a bus centred 1.6 m off the kerb). By position, so the
                # rule also holds for stops coming back from the hand-edit levels.
                spec["component_edits"] = {"BusStopInteractionMesh": {"vec": f"RelativeLocation=0:-{MANGALIA_STOP_REACH_CM}:0"}}
            if e.get("actor_guid"):
                spec["actor_guid"] = e["actor_guid"]
            if e.get("interaction_box"):
                spec["interaction_box"] = e["interaction_box"]
            if label_table and e.get("asset_key") in LABEL_TABLE_KEYS and e.get("actor_label"):
                spec["label_table"] = label_table
                spec["label_key"]   = _label_key(e["actor_label"])
            if e.get("actor_label") or tpl.get("actor_label"):
                spec["actor_label"] = e.get("actor_label") or tpl["actor_label"]
            if tpl.get("hide_template_mesh"):
                spec["hide_template_mesh"] = True
            if tpl.get("fresh_child_actors"):
                spec["fresh_child_actors"] = True
            if tpl.get("detach_root"):
                spec["detach_root"] = True
            # 24 Dec 2026: a rename_class_only class keeps its SCS variable names, so the components' archetypes
            # (<var>_GEN_VARIABLE) can move onto the new class; on the vanilla ones the shops sold Biker 02's list.
            if tpl.get("rename_class_only") and tpl.get("target_bp_class"):
                spec["scs_archetypes"] = True
            if tpl.get("output_storage_cap") is not None:
                spec["output_storage_cap"] = tpl["output_storage_cap"]
            pb = tpl.get("preload_bp")
            if pb:
                if isinstance(pb, (list, tuple)):
                    spec["preload_bp"] = ";".join(str(x) for x in pb)
                else:
                    spec["preload_bp"] = str(pb)
            if is_created and assigned_slot is not None:
                spec["slot"] = assigned_slot
            specs.append(spec)
        if not specs:
            continue
        # MAIN_LEVEL_KEY routes the clone batch at Jeju_World.umap itself so
        # the cloned actor lands in the persistent level alongside the
        # vanilla instances of its class.
        if cell == MAIN_LEVEL_KEY:
            jobs.append({
                "dst-cell": main_out,  # main-in will already be patched by the
                "output":   main_out,  # register phase by the time clone runs
                "spec":     specs,
            })
        else:
            jobs.append({
                "dst-cell": str(gen_dir / f"{cell}.umap"),
                "output":   str(gen_dir / f"{cell}.umap"),
                "spec":     specs,
            })

    if pending_cells or jobs:
        combined = {
            "main-in":  main_in,
            "main-out": main_out,
            "register": pending_cells,
            "clone":    jobs,
        }
        # Widen WP's streaming radius if asked. Vanilla is 25600 (256 m),
        # which is far too short once every cell carries foliage.
        _lr = os.environ.get("MTMI_WP_LOADING_RANGE", "").strip()
        if _lr:
            try:
                combined["loading-range"] = float(_lr)
            except ValueError:
                print(f"  MTMI_WP_LOADING_RANGE={_lr!r} is not a number — ignored",
                      file=sys.stderr)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as tf:
            _json.dump(combined, tf)
            spec_path = tf.name
        try:
            r = subprocess.run([
                str(INJECTOR), "register-and-clone",
                "--mappings", MAPPINGS,
                "--spec",     spec_path,
            ], capture_output=True, text=True)
        finally:
            try: os.unlink(spec_path)
            except OSError: pass
        if r.returncode != 0:
            print(r.stdout)
            print(r.stderr, file=sys.stderr)
            return r.returncode
        for line in r.stdout.splitlines():
            if line.strip(): print(f"      {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
