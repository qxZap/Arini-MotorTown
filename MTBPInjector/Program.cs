using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using UAssetAPI;
using UAssetAPI.ExportTypes;
using UAssetAPI.PropertyTypes.Objects;
using UAssetAPI.PropertyTypes.Structs;
using UAssetAPI.UnrealTypes;
using UAssetAPI.Unversioned;

namespace MTBPInjector;

internal static class Program
{
    private const EngineVersion EngineVer = EngineVersion.VER_UE5_5;

    public static int Main(string[] args)
    {
        if (args.Length == 0) { PrintHelp(); return 1; }

        // The dedicated-server cook is VERSIONED where the client cook is
        // unversioned, and the two need opposite treatment:
        //
        //   Assets we BUILD (a Mod* delivery-point class, a cargo table) are
        //   made of properties this tool constructs, and a constructed
        //   property has no PropertyTypeName -- which a versioned write
        //   requires and dies without. Those must be written UNVERSIONED.
        //   PKG_UnversionedProperties is per-package, so that is legal inside
        //   an otherwise-versioned pak.
        //
        //   Assets we EDIT (cells, the map) are mostly properties READ from
        //   the source, which already carry their type names. Those must keep
        //   the source's format: an unversioned write resolves every class
        //   through the .usmap, and Blueprint classes like Ship_01_C are not
        //   in it -- "Failed to find a valid schema for parent name".
        //
        // Hence per-command, not global.
        if (Environment.GetEnvironmentVariable("MTMI_FORCE_UNVERSIONED") == "1")
        {
            UAsset.ForceUnversionedOnWrite = args[0] switch
            {
                "mutate-bp-cdo" or "mutate-cargos" or "set-row-slots"
                    or "clone-vehicle-row" or "make-material-instance"
                    or "set-material-physmat" or "rename-package"
                    or "set-props" or "unlock-vehicles" => true,
                _ => false,
            };
        }

        try
        {
            return Dispatch(args);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"FATAL: {ex.GetType().Name}: {ex.Message}");
            Console.Error.WriteLine(ex.StackTrace);
            return 2;
        }
    }

    private static int Dispatch(string[] args) =>
        args[0] switch
            {
                "inject-cell"  => InjectCell(args.Skip(1).ToArray()),
                "inject-batch" => InjectBatch(args.Skip(1).ToArray()),
                "inject-main"  => InjectMain(args.Skip(1).ToArray()),
                "inject-static" => InjectStatic(args.Skip(1).ToArray()),
                "dump-extras"   => DumpExtras(args.Skip(1).ToArray()),
                "reencode-foliage" => ReencodeFoliage(args.Skip(1).ToArray()),
                "inject-foliage-probe" => InjectFoliageProbe(args.Skip(1).ToArray()),
                "make-foliage-cell" => MakeFoliageCell(args.Skip(1).ToArray()),
                "foliage-refs" => FoliageRefs(args.Skip(1).ToArray()),
                "make-stringtable" => MakeStringTable(args.Skip(1).ToArray()),
                "make-material-instance" => MakeMaterialInstance(args.Skip(1).ToArray()),
                "rename-package" => RenamePackageCmd(args.Skip(1).ToArray()),
                "add-map-entry" => AddMapEntry(args.Skip(1).ToArray()),
                "make-particle-variant" => MakeParticleVariant(args.Skip(1).ToArray()),
                "set-material-physmat" => SetMaterialPhysMat(args.Skip(1).ToArray()),
                "remap-mesh-material" => RemapMeshMaterial(args.Skip(1).ToArray()),
                "clone-actor"  => CloneActor(args.Skip(1).ToArray()),
                "clone-cross-cell" => CloneCrossCell(args.Skip(1).ToArray()),
                "clone-batch"      => CloneBatch(args.Skip(1).ToArray()),
                "clone-super-batch"=> CloneSuperBatch(args.Skip(1).ToArray()),
                "inspect-cell" => InspectCell(args.Skip(1).ToArray()),
                "inspect-export" => InspectExport(args.Skip(1).ToArray()),
                "inspect-imports" => InspectImports(args.Skip(1).ToArray()),
                "inspect-by-class" => InspectByClass(args.Skip(1).ToArray()),
                "check-extras" => CheckExtras(args.Skip(1).ToArray()),
                "level-has-actors" => LevelHasActors(args.Skip(1).ToArray()),
                "check-spline-reparam" => CheckSplineReparam(args.Skip(1).ToArray()),
                "find-cell-wp" => FindCellWP(args.Skip(1).ToArray()),
                "find-cells-batch" => FindCellsBatch(args.Skip(1).ToArray()),
                "dump-level-extras" => DumpLevelExtras(args.Skip(1).ToArray()),
                "dump-streaming-grids" => DumpStreamingGridsCmd(args.Skip(1).ToArray()),
                "decode-layer-keys" => DecodeLayerKeys(args.Skip(1).ToArray()),
                "register-new-cell" => RegisterNewCell(args.Skip(1).ToArray()),
                "register-cells-batch" => RegisterCellsBatch(args.Skip(1).ToArray()),
                "register-and-clone" => RegisterAndClone(args.Skip(1).ToArray()),
                "mutate-bp-cdo" => MutateBpCdo(args.Skip(1).ToArray()),
                "mutate-cargos" => MutateCargos(args.Skip(1).ToArray()),
                "dump-cargo-row" => DumpCargoRow(args.Skip(1).ToArray()),
                "mesh-collision" => MeshCollision(args.Skip(1).ToArray()),
                "dump-cargo-weights" => DumpCargoWeights(args.Skip(1).ToArray()),
                "dump-table" => DumpTable(args.Skip(1).ToArray()),
                "set-worldmap" => SetWorldMap(args.Skip(1).ToArray()),
                "set-loading-range" => SetLoadingRangeCmd(args.Skip(1).ToArray()),
                "set-server-streaming" => SetServerStreamingCmd(args.Skip(1).ToArray()),
                "register-parent-tables" => RegisterParentTablesCmd(args.Skip(1).ToArray()),
                "extend-stringtable" => ExtendStringTableCmd(args.Skip(1).ToArray()),
                "add-mesh-sockets" => AddMeshSocketsCmd(args.Skip(1).ToArray()),
                "verify-typenames" => VerifyTypeNames(args.Skip(1).ToArray()),
                "clone-vehicle-row" => CloneVehicleRow(args.Skip(1).ToArray()),
                "vehicle-bulk-economy" => VehicleBulkEconomy(args.Skip(1).ToArray()),
                "vehicle-awd" => VehicleAllWheelDrive(args.Skip(1).ToArray()),
                "vehicle-ride-height" => VehicleRideHeight(args.Skip(1).ToArray()),
                "copy-cdo-prop" => CopyCdoProp(args.Skip(1).ToArray()),
                "set-dp-storage" => SetDpStorage(args.Skip(1).ToArray()),
                "set-dp-demand" => SetDpDemand(args.Skip(1).ToArray()),
                "set-diff-lockings" => SetDiffLockings(args.Skip(1).ToArray()),
                "set-lift-axles" => SetLiftAxles(args.Skip(1).ToArray()),
                "vehicle-fuel-pump" => VehicleFuelPump(args.Skip(1).ToArray()),
                "vehicle-constraint" => VehicleConstraint(args.Skip(1).ToArray()),
                "vehicle-cargo-fuels" => VehicleCargoFuels(args.Skip(1).ToArray()),
                "unlock-vehicles" => UnlockVehicles(args.Skip(1).ToArray()),
                "dump-schema" => DumpSchema(args.Skip(1).ToArray()),
                "unversioned-header" => PrintUnversionedHeader(args.Skip(1).ToArray()),
                "dump-enum" => DumpEnum(args.Skip(1).ToArray()),
                "dump-row" => DumpRow(args.Skip(1).ToArray()),
                "set-props" => SetProps(args.Skip(1).ToArray()),
                "add-slot-queries" => AddSlotQueries(args.Skip(1).ToArray()),
                "set-row-tag-query" => SetRowTagQuery(args.Skip(1).ToArray()),
                "set-row-array" => SetRowArray(args.Skip(1).ToArray()),
                "edit-row-map" => EditRowMap(args.Skip(1).ToArray()),
                "set-row-partvalues" => SetRowPartValues(args.Skip(1).ToArray()),
                "add-color-slot" => AddColorSlot(args.Skip(1).ToArray()),
                "set-body-mass" => SetBodyMass(args.Skip(1).ToArray()),
                "vehicle-utility-slot" => VehicleUtilitySlot(args.Skip(1).ToArray()),
                "vehicle-mesh-component" => VehicleMeshComponent(args.Skip(1).ToArray()),
                "vehicle-add-wheel" => VehicleAddWheel(args.Skip(1).ToArray()),
                "vehicle-clone-component" => VehicleCloneComponent(args.Skip(1).ToArray()),
                "rename-mesh-socket" => RenameMeshSocket(args.Skip(1).ToArray()),
                "set-mesh-socket" => SetMeshSocket(args.Skip(1).ToArray()),
                "set-row-slots" => SetRowSlots(args.Skip(1).ToArray()),
                "vehicle-interactable" => VehicleInteractable(args.Skip(1).ToArray()),
                "vehicle-crane-winch" => VehicleCraneWinch(args.Skip(1).ToArray()),
                "dump-names" => DumpNames(args.Skip(1).ToArray()),
                "dump-mesh-bounds" => DumpMeshBounds(args.Skip(1).ToArray()),
                "remove-scs-node" => RemoveScsNode(args.Skip(1).ToArray()),
                "remove-scs-by-slot" => RemoveScsBySlot(args.Skip(1).ToArray()),
                "vehicle-crane-joint" => VehicleCraneJoint(args.Skip(1).ToArray()),
                "vehicle-seat-controls" => VehicleSeatControls(args.Skip(1).ToArray()),
                "vehicle-gauges" => VehicleGauges(args.Skip(1).ToArray()),
                "vehicle-donor-component" => VehicleDonorComponent(args.Skip(1).ToArray()),
                "set-component-props" => SetComponentProps(args.Skip(1).ToArray()),
                "set-collision" => SetCollision(args.Skip(1).ToArray()),
                "move-scs-node" => MoveScsNode(args.Skip(1).ToArray()),
                "shift-root-children" => ShiftRootChildren(args.Skip(1).ToArray()),
                "set-export-prop" => SetExportProp(args.Skip(1).ToArray()),
                "set-spawn-setting" => SetSpawnSetting(args.Skip(1).ToArray()),
                "add-fog-volumes" => AddFogVolumes(args.Skip(1).ToArray()),
                "add-bus-routes" => AddBusRoutes(args.Skip(1).ToArray()),
                "add-traffic-groups" => AddTrafficGroups(args.Skip(1).ToArray()),
                "water-zone" => WaterZoneCmd(args.Skip(1).ToArray()),
                "world-bounds" => WorldBoundsCmd(args.Skip(1).ToArray()),
                "set-mi-vector" => SetMiVector(args.Skip(1).ToArray()),
                "raw-export" => RawExportIO(args.Skip(1).ToArray()),
                "nav-json" => NavJson(args.Skip(1).ToArray()),
                "uasset-json" => UassetJson(args.Skip(1).ToArray()),
                "clear-cell-actor" => ClearCellActor(args.Skip(1).ToArray()),
                "extras-scan" => ExtrasScan(args.Skip(1).ToArray()),
                "run-chain" => RunChain(args.Skip(1).ToArray()),
                "object-arcs" => ObjectArcs(args.Skip(1).ToArray()),
                _ => Fail($"Unknown command: {args[0]}"),
            };

    /// <summary>
    /// A whole edit chain on one asset in ONE process: --ops is a JSON list of op argument lists (verb first,
    /// no --uasset/--output/--mappings). Each step reads the previous step's file and writes the next, beside
    /// the input (a blueprint parses properly only next to its vanilla neighbours); a step with nothing to do
    /// writes nothing and the file carries over. One process per op cost ~0.45 s each -- 4000 ops, half an
    /// hour of every vehicle build was process start and mappings load (6 Nov 2026).
    /// </summary>
    private static int RunChain(string[] args)
    {
        var f = ParseFlags(args);
        var ops = System.Text.Json.JsonSerializer.Deserialize<List<List<string>>>(File.ReadAllText(f["ops"]))!;
        string src = f["uasset"], output = f["output"], map = f["mappings"];
        string dir = Path.GetDirectoryName(Path.GetFullPath(src))!, stem = Path.GetFileNameWithoutExtension(src);
        var litter = new List<string>();
        string Twin(int i, string ext) => Path.Combine(dir, $"{stem}__chain{i}{ext}");
        string cur = src;
        try
        {
            for (int i = 0; i < ops.Count; i++)
            {
                bool last = i == ops.Count - 1;
                string dst = last ? output : Twin(i, ".uasset");
                foreach (var ext in new[] { ".uasset", ".uexp", ".ubulk" })
                {
                    var p = Path.ChangeExtension(dst, ext); File.Delete(p);
                    if (!last) litter.Add(p);
                }
                if (Environment.GetEnvironmentVariable("MTMI_FORCE_UNVERSIONED") == "1")     // Main's per-command rule
                    UAsset.ForceUnversionedOnWrite = ops[i][0] is "mutate-bp-cdo" or "mutate-cargos" or "set-row-slots"
                        or "clone-vehicle-row" or "make-material-instance" or "set-material-physmat" or "rename-package"
                        or "set-props" or "unlock-vehicles";
                var a = new List<string> { ops[i][0], "--uasset", cur, "--output", dst, "--mappings", map };
                a.AddRange(ops[i].Skip(1));
                int rc = Dispatch(a.ToArray());
                if (rc != 0) { Console.Error.WriteLine($"run-chain: step {i} ({string.Join(" ", ops[i].Take(3))}) failed with {rc}"); return rc; }
                if (!File.Exists(dst))      // "already present": nothing written, the file carries over
                    foreach (var ext in new[] { ".uasset", ".uexp", ".ubulk" })
                        if (File.Exists(Path.ChangeExtension(cur, ext))) File.Copy(Path.ChangeExtension(cur, ext), Path.ChangeExtension(dst, ext), true);
                cur = dst;
            }
            return ops.Count == 0 ? 0 : ObjectArcs(new[] { "--uasset", output, "--output", output, "--mappings", map });
        }
        finally { foreach (var p in litter) File.Delete(p); }
    }

    /// <summary>
    /// Every import an export's properties point at goes into that export's CreateBeforeSerializationDependencies, as the
    /// cooker does it. Without it the loader (AsyncLoading.cpp: EventDrivenSerializeExport reads Imp(i).XObject as it is)
    /// silently hands the property a null when the import is not created yet: 29 Dec 2026, the trawler without its hull on
    /// a slower PC. --check only reports.
    /// </summary>
    private static int ObjectArcs(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        int added = 0; var names = new SortedSet<string>();
        foreach (var e in asset.Exports.OfType<NormalExport>())
        {
            var have = new HashSet<int>(new[] { e.CreateBeforeSerializationDependencies, e.SerializationBeforeSerializationDependencies,
                e.CreateBeforeCreateDependencies, e.SerializationBeforeCreateDependencies }.SelectMany(l => l).Select(x => x.Index));
            void Walk(PropertyData? p)
            {
                switch (p)
                {
                    case ObjectPropertyData o when o.Value != null && o.Value.Index < 0 && have.Add(o.Value.Index):
                        e.CreateBeforeSerializationDependencies.Add(new FPackageIndex(o.Value.Index)); added++;
                        names.Add(o.Value.ToImport(asset).ObjectName.ToString()); break;
                    case StructPropertyData s: foreach (var x in s.Value ?? new()) Walk(x); break;
                    case ArrayPropertyData a: foreach (var x in a.Value ?? Array.Empty<PropertyData>()) Walk(x); break;   // sets too
                    case MapPropertyData m: foreach (var kv in m.Value) { Walk(kv.Key); Walk(kv.Value); } break;
                }
            }
            foreach (var p in e.Data) Walk(p);
            if (e is DataTableExport t) foreach (var r in t.Table.Data) Walk(r);
        }
        bool check = f.ContainsKey("check");
        if (added > 0 && !check) asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        if (added > 0 || check) Console.WriteLine($"  object arcs: {added} {(check ? "missing" : "added")}{(asset.Exports.Count(e => e is RawExport) is > 0 and var raw ? $", {raw} unparsed export(s) not looked at" : "")}{(added > 0 ? ": " + string.Join(" ", names.Take(12)) : "")}");
        return check && added > 0 ? 3 : 0;
    }

    private static int Fail(string msg) { Console.Error.WriteLine(msg); PrintHelp(); return 1; }

    private static void PrintHelp() => Console.WriteLine(
        "Usage:\n" +
        "  MTBPInjector inject-cell --cell <in.umap> --output <out.umap> --mappings <usmap>\n" +
        "                           --x N --y N --z N [--pitch N] [--yaw N] [--roll N]\n" +
        "                           --bp <BlueprintPath>\n" +
        "  MTBPInjector inject-batch --config <map_work_changes.json>\n" +
        "                            --mappings <usmap>\n" +
        "                            --game-content <path>\n" +
        "                            --mod-content <path>\n" +
        "  MTBPInjector inject-main --main <Jeju_World.umap> --output <out.umap>\n" +
        "                           --mappings <usmap> --config <map_work_changes.json>\n" +
        "                           --content-root <ContentDir>\n" +
        "  MTBPInjector inject-static --main <Jeju_World.umap> --output <out.umap>\n" +
        "                             --mappings <usmap> --config <map_work_changes.json>\n" +
        "        Injects dealerships + static meshes directly into the .umap binary\n" +
        "        (replaces convert2.py + UAssetGUI fromjson). Static meshes are\n" +
        "        streamed from the JSONL sidecar shards named in the config marker.\n" +
        "  MTBPInjector inspect-cell --cell <in.umap> --mappings <usmap>\n");

    private static Dictionary<string, string> ParseFlags(string[] args)
    {
        var d = new Dictionary<string, string>();
        int i = 0;
        while (i < args.Length)
        {
            if (!args[i].StartsWith("--")) throw new ArgumentException($"Bad flag: {args[i]}");
            var key = args[i].Substring(2);
            if (i + 1 < args.Length && !args[i + 1].StartsWith("--"))
            {
                d[key] = args[i + 1];
                i += 2;
            }
            else
            {
                d[key] = "true";
                i += 1;
            }
        }
        return d;
    }

    // cached: run-chain calls many commands in one process, each of which loads the mappings (~0.3 s)
    private static readonly Dictionary<string, Usmap> _usmaps = new();
    private static Usmap LoadMappings(string path) => _usmaps.TryGetValue(path, out var m) ? m : (_usmaps[path] = new Usmap(path));

    // ----------------------------------------------------------------------
    // INSPECT
    // ----------------------------------------------------------------------
    private static int InspectCell(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        Console.WriteLine($"NameMap: {asset.GetNameMapIndexList().Count}");
        Console.WriteLine($"Imports: {asset.Imports.Count}");
        Console.WriteLine($"Exports: {asset.Exports.Count}");
        foreach (var (e, i) in asset.Exports.Select((e, i) => (e, i)))
        {
            var typeName = e.GetType().Name;
            Console.WriteLine($"  {i + 1}: {e.ObjectName} ({typeName})");
        }
        return 0;
    }

    // ----------------------------------------------------------------------
    // INJECT-CELL: add a parking actor to one cell, write output
    // ----------------------------------------------------------------------
    private static int InjectCell(string[] args)
    {
        var f = ParseFlags(args);
        var cellPath = f["cell"];
        var outPath = f["output"];
        var mappings = LoadMappings(f["mappings"]);

        var asset = new UAsset(cellPath, EngineVer, mappings);
        Console.WriteLine($"Loaded {cellPath}: {asset.Exports.Count} exports, {asset.Imports.Count} imports");

        var bpPath = f["bp"];
        var x = double.Parse(f["x"]);
        var y = double.Parse(f["y"]);
        var z = double.Parse(f["z"]);
        var pitch = f.GetValueOrDefault("pitch", "0") is var ps ? double.Parse(ps) : 0;
        var yaw   = f.GetValueOrDefault("yaw",   "0") is var ys ? double.Parse(ys) : 0;
        var roll  = f.GetValueOrDefault("roll",  "0") is var rs ? double.Parse(rs) : 0;
        var label = f.GetValueOrDefault("label", "ParkingLot_MOD");

        InjectParkingActor(asset, bpPath, x, y, z, pitch, yaw, roll, label);

        Directory.CreateDirectory(Path.GetDirectoryName(outPath)!);
        asset.Write(outPath);
        Console.WriteLine($"Wrote {outPath}");
        return 0;
    }

    // ----------------------------------------------------------------------
    // INJECT-BATCH: read JSON, group by cell, inject + write
    // ----------------------------------------------------------------------
    private static int InjectBatch(string[] args)
    {
        var f = ParseFlags(args);
        var configJson = JObject.Parse(File.ReadAllText(f["config"]));
        var mappings = LoadMappings(f["mappings"]);
        var gameContent = f["game-content"];
        var modContent = f["mod-content"];
        var noInject = f.ContainsKey("no-inject");

        var bpEntries = new List<JObject>();
        var bpSection = configJson["blueprint_actors"] as JObject;
        if (bpSection != null)
            foreach (var group in bpSection.Properties())
                if (group.Value is JArray arr)
                    foreach (var e in arr) bpEntries.Add((JObject)e);

        if (bpEntries.Count == 0) { Console.WriteLine("No blueprint_actors entries."); return 0; }

        // Pre-load each referenced BP .uasset so its real schema is registered in mappings.
        var contentRoot = f.TryGetValue("content-root", out var cr) ? cr
            : DeriveContentRoot(gameContent);
        foreach (var bpPath in bpEntries.Select(e => (string)e["blueprint_path"]!).Distinct())
        {
            var bpUasset = ResolveBpUasset(contentRoot, bpPath);
            if (bpUasset == null)
            {
                Console.Error.WriteLine($"  Warning: BP .uasset not found for {bpPath} (expected under {contentRoot})");
                continue;
            }
            try
            {
                var _ = new UAsset(bpUasset, EngineVer, mappings);
                Console.WriteLine($"  Loaded BP schema from {bpUasset}");
            }
            catch (Exception ex)
            {
                Console.Error.WriteLine($"  Failed to load {bpUasset}: {ex.Message}");
            }
        }

        // Group by closest cell (simple approach — find cell whose center is closest)
        // Optional override: --target-cell <name> forces all entries into a specific cell.
        // Useful when we've identified the cell via WP bounds (find-cell-wp) and want
        // to bypass the bbox-scan heuristic.
        string? targetCellOverride = f.TryGetValue("target-cell", out var tc) ? tc : null;

        var byCell = new Dictionary<string, List<JObject>>();
        foreach (var entry in bpEntries)
        {
            var ex = (double)entry["X"]!;
            var ey = (double)entry["Y"]!;
            var cell = targetCellOverride ?? FindCellForCoords(gameContent, ex, ey);
            if (cell == null)
            {
                Console.Error.WriteLine($"  No cell found for ({ex:F0}, {ey:F0})");
                continue;
            }
            Console.WriteLine($"  ({ex:F0}, {ey:F0}) -> cell {cell}");
            if (!byCell.ContainsKey(cell)) byCell[cell] = new List<JObject>();
            byCell[cell].Add(entry);
        }

        Directory.CreateDirectory(modContent);
        foreach (var kv in byCell)
        {
            var cellName = kv.Key;
            var srcUmap = Path.Combine(gameContent, cellName + ".umap");
            var dstUmap = Path.Combine(modContent, cellName + ".umap");
            Console.WriteLine($"\n[cell {cellName}] {kv.Value.Count} parking actors");
            var asset = new UAsset(srcUmap, EngineVer, mappings);

            int idx = 0;
            if (!noInject)
            {
                foreach (var e in kv.Value)
                {
                    var x = (double)e["X"]!;
                    var y = (double)e["Y"]!;
                    var z = (double)e["Z"]!;
                    var pitch = e["Pitch"]?.Value<double>() ?? 0;
                    var yaw   = e["Yaw"]?.Value<double>()   ?? 0;
                    var roll  = e["Roll"]?.Value<double>()  ?? 0;
                    var bp = (string)e["blueprint_path"]!;
                    InjectParkingActor(asset, bp, x, y, z, pitch, yaw, roll, $"ParkingLot_MOD_{idx++}");
                }

                // Convert our newly-added NormalExports to RawExports by pre-serializing them
                // with the current mappings/schema context. This locks in the bytes, and stops
                // UAssetAPI from re-serializing them during asset.Write (which is where subtle
                // schema-context issues could creep in and break engine load).
                ConvertTrailingNormalExportsToRaw(asset, countJustAdded: idx * 5);
            }
            else
            {
                Console.WriteLine("  --no-inject: round-trip only (no parking actor added)");
            }

            asset.Write(dstUmap);
            Console.WriteLine($"  Wrote {dstUmap}");
            // Copy ubulk if exists
            var srcUbulk = Path.Combine(gameContent, cellName + ".ubulk");
            if (File.Exists(srcUbulk))
                File.Copy(srcUbulk, Path.Combine(modContent, cellName + ".ubulk"), true);
        }

        return 0;
    }

    private static string DumpStruct(UAssetAPI.PropertyTypes.Structs.StructPropertyData sp)
    {
        if (sp.Value == null || sp.Value.Count == 0) return $" <Struct {sp.StructType?.Value} empty>";
        var inner = sp.Value[0];
        return inner switch
        {
            UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp => $" = Vec({vp.Value.X},{vp.Value.Y},{vp.Value.Z})",
            UAssetAPI.PropertyTypes.Structs.RotatorPropertyData rp => $" = Rot(P{rp.Value.Pitch},Y{rp.Value.Yaw},R{rp.Value.Roll})",
            _ => $" <Struct {sp.StructType?.Value} fields={sp.Value.Count}>"
        };
    }

    private static void DumpField(PropertyData field, string indent, int maxDepth = 10)
    {
        if (maxDepth <= 0) { Console.WriteLine($"{indent}{field.Name}: <depth-limited>"); return; }
        switch (field)
        {
            case ArrayPropertyData ap:
                Console.WriteLine($"{indent}{field.Name}: [Array {ap.ArrayType} count={ap.Value?.Length ?? 0}]");
                if (ap.Value != null && ap.Value.Length > 0)
                {
                    // Three was fine for eyeballing; it is useless for reading
                    // geometry back out. A zone's TopViewLines is 16 points and
                    // the first three tell you nothing about its shape.
                    int cap = ArrayDumpLimit;
                    for (int i = 0; i < Math.Min(ap.Value.Length, cap); i++)
                    {
                        Console.WriteLine($"{indent}  [{i}]:");
                        DumpField(ap.Value[i], indent + "    ", maxDepth - 1);
                    }
                    if (ap.Value.Length > cap) Console.WriteLine($"{indent}  ... {ap.Value.Length - cap} more");
                }
                break;
            case UAssetAPI.PropertyTypes.Structs.StructPropertyData sp:
                Console.WriteLine($"{indent}{field.Name}: Struct {sp.StructType?.Value} ({sp.Value?.Count ?? 0} fields)");
                if (sp.Value != null)
                    foreach (var sub in sp.Value) DumpField(sub, indent + "  ", maxDepth - 1);
                break;
            // A tag container printed only its own type name, so a part's
            // GameplayTags -- the thing a slot's SlotSupportedPartsQueries
            // matches against -- read as "(GameplayTagContainerPropertyData)".
            case UAssetAPI.PropertyTypes.Structs.GameplayTagContainerPropertyData gtc:
                Console.WriteLine($"{indent}{field.Name}: tags[" +
                    string.Join(", ", (gtc.Value ?? Array.Empty<FName>())
                        .Select(t => t?.ToString() ?? "")) + "]");
                break;
            case UAssetAPI.PropertyTypes.Objects.NamePropertyData np:
                Console.WriteLine($"{indent}{field.Name}: \"{np.Value}\""); break;
            case UAssetAPI.PropertyTypes.Objects.IntPropertyData ip:
                Console.WriteLine($"{indent}{field.Name}: {ip.Value}"); break;
            case UAssetAPI.PropertyTypes.Objects.Int64PropertyData i64:
                Console.WriteLine($"{indent}{field.Name}: {i64.Value}"); break;
            case UAssetAPI.PropertyTypes.Objects.FloatPropertyData fp:
                Console.WriteLine($"{indent}{field.Name}: {fp.Value}"); break;
            case UAssetAPI.PropertyTypes.Objects.DoublePropertyData dp:
                Console.WriteLine($"{indent}{field.Name}: {dp.Value}"); break;
            case UAssetAPI.PropertyTypes.Objects.BoolPropertyData bp:
                Console.WriteLine($"{indent}{field.Name}: {bp.Value}"); break;
            // A byte array printed one blank line per element, which made a
            // GameplayTagQuery's QueryTokenStream -- five bytes that decide
            // whether a slot accepts ALL or NONE of a tag -- unreadable.
            case UAssetAPI.PropertyTypes.Objects.BytePropertyData byp:
                Console.WriteLine($"{indent}{field.Name}: {(byp.EnumValue != null ? byp.EnumValue.ToString() : byp.Value.ToString())}");
                break;
            case UAssetAPI.PropertyTypes.Objects.ObjectPropertyData op:
                Console.WriteLine($"{indent}{field.Name}: -> {op.Value?.Index}"); break;
            case UAssetAPI.PropertyTypes.Objects.SoftObjectPropertyData sop:
                Console.WriteLine($"{indent}{field.Name}: {sop.Value.AssetPath.PackageName}.{sop.Value.AssetPath.AssetName}"); break;
            case UAssetAPI.PropertyTypes.Objects.TextPropertyData tp:
                Console.WriteLine($"{indent}{field.Name}: Text hist={tp.HistoryType} flags={tp.Flags} ns={tp.Namespace} val={tp.Value} table={tp.TableId} cinv={tp.CultureInvariantString}");
                break;
            case UAssetAPI.PropertyTypes.Objects.StrPropertyData sp:
                Console.WriteLine($"{indent}{field.Name}: \"{sp.Value}\""); break;
            // Third place an enum fell through to the type-name default, and
            // the one that mattered: verify_build reads rows through here, so
            // a build that correctly cleared CargoType failed its own
            // integrity check with "(EnumPropertyData) (want None)".
            case UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep:
                Console.WriteLine($"{indent}{field.Name}: {ep.Value}"); break;
            // Vector2D printed as its own type name and nothing else, which is
            // how a physical material's DiggingDepth -- the range a wheel sinks
            // into it -- stayed unreadable.
            case UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData v2:
                Console.WriteLine($"{indent}{field.Name}: ({v2.Value.X}, {v2.Value.Y})"); break;
            // Nested rotators printed their type name only, which hid the AngularRotationOffset
            // that shifts a constraint's twist limit off centre.
            case UAssetAPI.PropertyTypes.Structs.RotatorPropertyData rot:
                Console.WriteLine($"{indent}{field.Name}: Rot(P{rot.Value.Pitch}, Y{rot.Value.Yaw}, R{rot.Value.Roll})"); break;
            case UAssetAPI.PropertyTypes.Structs.LinearColorPropertyData lcp:
                Console.WriteLine($"{indent}{field.Name}: rgba({lcp.Value.R}, {lcp.Value.G}, {lcp.Value.B}, {lcp.Value.A})"); break;
            case UAssetAPI.PropertyTypes.Objects.MapPropertyData mp:
                Console.WriteLine($"{indent}{field.Name}: Map key={mp.KeyType} value={mp.ValueType} entries={mp.Value?.Count ?? 0}");
                if (mp.Value != null)
                {
                    int shown = 0;
                    foreach (var kv in mp.Value)
                    {
                        if (shown++ >= Math.Max(3, ArrayDumpLimit)) { Console.WriteLine($"{indent}  ..."); break; }
                        Console.WriteLine($"{indent}  key:");
                        DumpField(kv.Key, indent + "    ", maxDepth - 1);
                        Console.WriteLine($"{indent}  val:");
                        DumpField(kv.Value, indent + "    ", maxDepth - 1);
                    }
                }
                break;
            case UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp:
                Console.WriteLine($"{indent}{field.Name}: ({vp.Value.X}, {vp.Value.Y}, {vp.Value.Z})"); break;
            default:
                Console.WriteLine($"{indent}{field.Name}: ({field.GetType().Name})"); break;
        }
    }

    // ----------------------------------------------------------------------
    // REGISTER-NEW-CELL: clone the 3 WP registration exports for a template
    // vanilla cell (cell, CellDataSpatialHash, WorldPartitionLevelStreaming)
    // with a new cell name + new Position/Extent, and append to the MainGrid
    // StreamingGrids[0].GridLevels[0]. Also copies the template's content
    // .umap file under _Generated_/<new-name>.umap so WP has something to
    // stream.
    // ----------------------------------------------------------------------
    private static int RegisterNewCell(string[] args)
    {
        var f = ParseFlags(args);
        string mainPath = f["main"];
        string outPath  = f["output"];
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(mainPath, EngineVer, mappings);
        RegisterOneCell(asset, f);
        asset.Write(outPath);
        Console.WriteLine($"  Wrote {outPath}");
        return 0;
    }

    // Register N cells in a SINGLE Jeju_World load/save. Spec JSON is an array
    // of objects, each with the same keys as register-new-cell flags
    // (template-cell, new-cell-name, x, y, extent, grid, hier-level,
    // grid-levels-index, cells-dir, mod-cells-dir).
    private static int RegisterCellsBatch(string[] args)
    {
        var f = ParseFlags(args);
        string mainPath = f["main"];
        string outPath  = f["output"];
        string specPath = f["spec"];
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(mainPath, EngineVer, mappings);
        var spec = Newtonsoft.Json.Linq.JArray.Parse(File.ReadAllText(specPath));
        int jobs = f.TryGetValue("jobs", out var js) ? Math.Max(1, int.Parse(js)) : 1;
        var batch = new RegisterBatch { Deferred = true };
        int n = 0;
        foreach (var entry in spec)
        {
            var flags = new Dictionary<string, string>();
            foreach (var prop in ((Newtonsoft.Json.Linq.JObject)entry).Properties())
                flags[prop.Name] = prop.Value.ToString();
            RegisterOneCell(asset, flags, batch);
            n++;
        }
        // Plain file work, no UAssetAPI in it. A failure throws out of here, before the map is written.
        Parallel.ForEach(batch.Seeds, new ParallelOptions { MaxDegreeOfParallelism = jobs },
            c => SeedCellContent(c.CellsDir, c.Tpl, c.ModDir, c.NewCell));
        asset.Write(outPath);
        Console.WriteLine($"  Wrote {outPath} ({n} cells registered)");
        return 0;
    }

    // Body of register-new-cell, reusable against an already-loaded asset so
    // a batch command can register N cells in one save.
    // UE 5.5 FSquare2DGridHelper (RuntimeSpatialHashGridHelper.cpp/.h): the level's coords of (x, y), its width in
    // cells, its cell size and the grid origin.
    internal static (long cx, long cy, long levelG, long levelCell, double ox, double oy) GridCoords(
        UAsset asset, UAssetAPI.PropertyTypes.Structs.StructPropertyData sgrid, int level, double x, double y)
    {
        PropertyData P(UAssetAPI.PropertyTypes.Structs.StructPropertyData s, string n) => s.Value.First(p => p.Name.ToString() == n);
        long cell = ((UAssetAPI.PropertyTypes.Objects.IntPropertyData)P(sgrid, "CellSize")).Value;
        var o = (sgrid.Value.FirstOrDefault(p => p.Name.ToString() == "Origin") as UAssetAPI.PropertyTypes.Structs.StructPropertyData)?.Value
                    .OfType<UAssetAPI.PropertyTypes.Structs.VectorPropertyData>().FirstOrDefault()?.Value ?? new FVector(0, 0, 0);
        var wbs = sgrid.Value.FirstOrDefault(p => p.Name.ToString() == "WorldBounds") as UAssetAPI.PropertyTypes.Structs.StructPropertyData;
        // Aligned or not is decided from the grid's own data: the vanilla mapping entries' keys against their cells'
        // RuntimeCellData.Position, tried both ways (Settings.bUseAlignedGridLevels may be omitted as a default).
        // shortcut: Jeju's WorldBounds reads back empty, so the 13,107,200 cm world 0.7.20 decoded stands in for it
        // (MainGrid 1024 / Landscape 256 cells); read the box if a future map carries one.
        double ext = 6_553_600;
        if (wbs != null && wbs.Value.Count > 0 && wbs.Value[0] is UAssetAPI.PropertyTypes.Structs.BoxPropertyData bx && bx.Value.IsValid != 0)
        {
            var wb = bx.Value;
            ext = new[] { Math.Abs(wb.Min.X - o.X), Math.Abs(wb.Min.Y - o.Y), Math.Abs(wb.Max.X - o.X), Math.Abs(wb.Max.Y - o.Y) }.Max();
        }
        long g = Math.Max(1, 2 * (long)Math.Ceiling(ext / cell));
        if ((g & (g - 1)) != 0) g = 1L << (int)Math.Ceiling(Math.Log2(g));
        int levels = (int)Math.Log2(g) + 1;
        long levelG = g >> level, levelCell = cell << level;
        if (level != levels - 1 && !AlignedFromData(asset, sgrid, level, levelG, levelCell, o.X, o.Y)) levelG += 1;
        long cx = (long)Math.Floor((x - o.X) / levelCell + levelG * 0.5);
        long cy = (long)Math.Floor((y - o.Y) / levelCell + levelG * 0.5);
        return (cx, cy, levelG, levelCell, o.X, o.Y);
    }

    static readonly Dictionary<(UAsset, string, int), bool> _alignedCache = new();
    // True when the level's existing LayerCellsMapping keys follow a G-wide lattice, false when they follow G+1.
    static bool AlignedFromData(UAsset asset, UAssetAPI.PropertyTypes.Structs.StructPropertyData sgrid, int level,
                                long g, long cell, double ox, double oy)
    {
        string gname = ((UAssetAPI.PropertyTypes.Objects.NamePropertyData)sgrid.Value.First(p => p.Name.ToString() == "GridName")).Value.ToString();
        if (_alignedCache.TryGetValue((asset, gname, level), out var hit)) return hit;
        var lvl = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)((ArrayPropertyData)sgrid.Value.First(p => p.Name.ToString() == "GridLevels")).Value[level];
        var cells = (ArrayPropertyData)lvl.Value.First(p => p.Name.ToString() == "LayerCells");
        var map = (UAssetAPI.PropertyTypes.Objects.MapPropertyData)lvl.Value.First(p => p.Name.ToString() == "LayerCellsMapping");
        int[] votes = new int[2];   // [aligned, non-aligned]
        int seen = 0;
        foreach (var kv in map.Value)
        {
            if (seen >= 200) break;
            if (kv.Key is not UAssetAPI.PropertyTypes.Objects.Int64PropertyData k64 || kv.Value is not UAssetAPI.PropertyTypes.Objects.IntPropertyData vi) continue;
            if (vi.Value < 0 || vi.Value >= cells.Value.Length) continue;
            var gc = (ArrayPropertyData)((UAssetAPI.PropertyTypes.Structs.StructPropertyData)cells.Value[vi.Value]).Value.First(p => p.Name.ToString() == "GridCells");
            if (gc.Value.Length == 0 || gc.Value[0] is not UAssetAPI.PropertyTypes.Objects.ObjectPropertyData op || op.Value.Index <= 0) continue;
            if (asset.Exports[op.Value.Index - 1] is not NormalExport ce) continue;
            var rcdRef = ce.Data.OfType<UAssetAPI.PropertyTypes.Objects.ObjectPropertyData>().FirstOrDefault(p => p.Name.ToString() == "RuntimeCellData");
            if (rcdRef == null || rcdRef.Value.Index <= 0 || asset.Exports[rcdRef.Value.Index - 1] is not NormalExport rcd) continue;
            var pos = rcd.Data.OfType<UAssetAPI.PropertyTypes.Structs.StructPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Position");
            if (pos == null || pos.Value.Count == 0 || pos.Value[0] is not UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp) continue;
            for (int h = 0; h < 2; h++)
            {
                long G = g + h;
                long cx = (long)Math.Floor((vp.Value.X - ox) / cell + G * 0.5), cy = (long)Math.Floor((vp.Value.Y - oy) / cell + G * 0.5);
                if (cy * G + cx == k64.Value) votes[h]++;
            }
            seen++;
        }
        if (votes[0] == votes[1]) throw new InvalidOperationException($"grid {gname} level {level}: cannot tell the lattice from {seen} cells ({votes[0]}/{votes[1]})");
        Console.WriteLine($"  grid {gname} level {level}: {(votes[0] > votes[1] ? "aligned" : "non-aligned (+1)")} lattice ({votes[0]}/{votes[1]} of {seen} cells)");
        return _alignedCache[(asset, gname, level)] = votes[0] > votes[1];
    }

    private static void RegisterOneCell(UAsset asset, Dictionary<string, string> f, RegisterBatch? batch = null)
    {
        batch ??= new RegisterBatch();
        string tplCell  = f["template-cell"];       // e.g. 0W5HFJERQNYIKT4TIFEZBU4PD
        string newCell  = f["new-cell-name"];       // e.g. MODCELLISLAND000000000000
        double tx = double.Parse(f["x"], System.Globalization.CultureInfo.InvariantCulture);
        double ty = double.Parse(f["y"], System.Globalization.CultureInfo.InvariantCulture);
        float extent = float.Parse(f.TryGetValue("extent", out var ex) ? ex : "6400", System.Globalization.CultureInfo.InvariantCulture);
        string gridName = f.TryGetValue("grid", out var gn) ? gn : "MainGrid";
        int hierLevel = int.Parse(f.TryGetValue("hier-level", out var hl) ? hl : "-1");
        int gridLevelsIndex = int.Parse(f.TryGetValue("grid-levels-index", out var gli) ? gli : "0");
        string cellsDir = f["cells-dir"]; // vanilla cells source, e.g. D:\MT\...\_Generated_
        string modCellsDir = f["mod-cells-dir"]; // output _Generated_ dir in mod

        // Find the 3 template exports by name
        // Found once per template: exports are only appended while a batch runs, and a new cell never takes a
        // template's name. Scanning every export for every cell was 10k x 100k name builds.
        if (!batch.Templates.TryGetValue(tplCell, out var found))
        {
            found = (-1, -1);
            string lsName = "WorldPartitionLevelStreaming_" + tplCell;
            for (int i = 0; i < asset.Exports.Count; i++)
            {
                var nm = asset.Exports[i].ObjectName.ToString();
                if (nm == tplCell) found.Cell = i;
                else if (nm == lsName) found.Ls = i;
            }
            batch.Templates[tplCell] = found;
        }
        int tplCellIdx = found.Cell, tplLevelStreamIdx = found.Ls;
        if (tplCellIdx < 0 || tplLevelStreamIdx < 0)
            throw new InvalidOperationException($"Template cell '{tplCell}' registration exports not found in main map");
        var tplCellExp = (NormalExport)asset.Exports[tplCellIdx];
        var tplLsExp = (NormalExport)asset.Exports[tplLevelStreamIdx];
        int tplRuntimeCellDataIdx = tplCellExp.Data.OfType<UAssetAPI.PropertyTypes.Objects.ObjectPropertyData>()
            .First(p => p.Name.ToString() == "RuntimeCellData").Value.Index - 1;
        var tplRcdExp = (NormalExport)asset.Exports[tplRuntimeCellDataIdx];

        Console.WriteLine($"Template: cell#{tplCellIdx+1} rcd#{tplRuntimeCellDataIdx+1} levelstream#{tplLevelStreamIdx+1}");

        // Pre-compute new export indices
        int newCellIdx      = asset.Exports.Count;     // 0-based
        int newRcdIdx       = asset.Exports.Count + 1;
        int newLsIdx        = asset.Exports.Count + 2;
        int newCellNum      = newCellIdx + 1;
        int newRcdNum       = newRcdIdx + 1;
        int newLsNum        = newLsIdx + 1;

        // Helper to deep-clone a NormalExport in place in the same asset.
        NormalExport Clone(NormalExport src, string newName)
        {
            EnsureName(asset, newName);
            var dst = new NormalExport
            {
                Asset = asset,
                Data = src.Data.Select(p => (PropertyData)p.Clone()).ToList(),
                ObjectGuid = src.ObjectGuid,
                SerializationControl = src.SerializationControl,
                Operation = src.Operation,
                HasLeadingFourNullBytes = src.HasLeadingFourNullBytes,
                ObjectName = FName.FromString(asset, newName),
                ClassIndex = new FPackageIndex(src.ClassIndex.Index),
                SuperIndex = new FPackageIndex(src.SuperIndex.Index),
                TemplateIndex = new FPackageIndex(src.TemplateIndex.Index),
                OuterIndex = new FPackageIndex(src.OuterIndex.Index),
                ObjectFlags = src.ObjectFlags,
                bForcedExport = src.bForcedExport,
                bNotForClient = src.bNotForClient,
                bNotForServer = src.bNotForServer,
                PackageGuid = src.PackageGuid,
                PackageFlags = src.PackageFlags,
                bNotAlwaysLoadedForEditorGame = src.bNotAlwaysLoadedForEditorGame,
                bIsAsset = src.bIsAsset,
                GeneratePublicHash = src.GeneratePublicHash,
                IsInheritedInstance = src.IsInheritedInstance,
                SerializationBeforeSerializationDependencies = new List<FPackageIndex>(src.SerializationBeforeSerializationDependencies),
                CreateBeforeSerializationDependencies = new List<FPackageIndex>(src.CreateBeforeSerializationDependencies),
                SerializationBeforeCreateDependencies = new List<FPackageIndex>(src.SerializationBeforeCreateDependencies),
                CreateBeforeCreateDependencies = new List<FPackageIndex>(src.CreateBeforeCreateDependencies),
                Extras = src.Extras != null ? (byte[])src.Extras.Clone() : null,
            };
            return dst;
        }

        // Clone the 3 exports
        var newCellExp = Clone(tplCellExp, newCell);
        var newRcdExp  = Clone(tplRcdExp, tplRcdExp.ObjectName.ToString()); // keep generic name for CellData
        var newLsExp   = Clone(tplLsExp,  "WorldPartitionLevelStreaming_" + newCell);

        // Fix cross-refs: cell.LevelStreaming -> newLs, cell.RuntimeCellData -> newRcd
        foreach (var p in newCellExp.Data)
        {
            if (p is UAssetAPI.PropertyTypes.Objects.ObjectPropertyData op && op.Value != null)
            {
                if (p.Name.ToString() == "LevelStreaming") op.Value = new FPackageIndex(newLsNum);
                if (p.Name.ToString() == "RuntimeCellData") op.Value = new FPackageIndex(newRcdNum);
            }
            // Regenerate CellGuid if present
            if (p is UAssetAPI.PropertyTypes.Structs.StructPropertyData sp && p.Name.ToString() == "CellGuid"
                && sp.Value.Count > 0 && sp.Value[0] is UAssetAPI.PropertyTypes.Structs.GuidPropertyData gp)
                gp.Value = Guid.NewGuid();
        }

        // Fix newLs: StreamingCell (weak) -> newCell, PackageNameToLoad to new path
        foreach (var p in newLsExp.Data)
        {
            if (p is UAssetAPI.PropertyTypes.Objects.WeakObjectPropertyData wop && p.Name.ToString() == "StreamingCell")
                wop.Value = new FPackageIndex(newCellNum);
            if (p is UAssetAPI.PropertyTypes.Objects.NamePropertyData np && p.Name.ToString() == "PackageNameToLoad")
            {
                string pkgName = $"/Game/Maps/Jeju/Jeju_World/_Generated_/{newCell}";
                EnsureName(asset, pkgName);
                np.Value = FName.FromString(asset, pkgName);
            }
            if (p is UAssetAPI.PropertyTypes.Objects.SoftObjectPropertyData sopd && p.Name.ToString() == "WorldAsset")
            {
                // Rewrite only the PackageName field of the existing soft path;
                // leave the rest (sub-path + asset name) alone so its internal
                // shape matches what UE expects for a WP cell WorldAsset ref.
                string newPkg = $"/Game/Maps/Jeju/Jeju_World/_Generated_/{newCell}";
                EnsureName(asset, newPkg);
                if (sopd.Value != null)
                {
                    var old = sopd.Value;
                    sopd.Value = new UAssetAPI.PropertyTypes.Objects.FSoftObjectPath(
                        FName.FromString(asset, newPkg),
                        old.AssetPath.AssetName,
                        old.SubPathString);
                }
            }
        }

        // Append to StreamingGrids[0].GridLevels[gridLevelsIndex].LayerCells
        // + mapping entry key = (gridX + 524800) + gridY * 1024
        int hashIdx = batch.HashIdx;
        for (int i = 0; hashIdx < 0 && i < asset.Exports.Count; i++)
        {
            var cls = asset.Exports[i].ClassIndex.IsImport() ? asset.Exports[i].ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            if (cls == "WorldPartitionRuntimeSpatialHash") hashIdx = i;
        }
        batch.HashIdx = hashIdx;
        if (hashIdx < 0) throw new InvalidOperationException("No RuntimeSpatialHash export");
        var hash = (NormalExport)asset.Exports[hashIdx];
        // Mark new cell export as dep of hash (CBSD chain)
        hash.CreateBeforeSerializationDependencies.Add(new FPackageIndex(newCellNum));

        var grids = hash.Data.OfType<ArrayPropertyData>().First(a => a.Name.ToString() == "StreamingGrids");
        int gridEntryIdx = -1;
        for (int i = 0; i < grids.Value.Length; i++)
        {
            var s = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)grids.Value[i];
            var gn2 = (UAssetAPI.PropertyTypes.Objects.NamePropertyData)s.Value.First(p => p.Name.ToString() == "GridName");
            if (gn2.Value.ToString() == gridName) { gridEntryIdx = i; break; }
        }
        if (gridEntryIdx < 0) throw new InvalidOperationException($"No grid '{gridName}'");
        var sgrid = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)grids.Value[gridEntryIdx];
        var gridLevels = (ArrayPropertyData)sgrid.Value.First(p => p.Name.ToString() == "GridLevels");
        var level0 = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)gridLevels.Value[gridLevelsIndex];
        var layerCells = (ArrayPropertyData)level0.Value.First(p => p.Name.ToString() == "LayerCells");
        var mapping = (UAssetAPI.PropertyTypes.Objects.MapPropertyData)level0.Value.First(p => p.Name.ToString() == "LayerCellsMapping");

        // 22 Dec 2026 (0.7.21): grid coords the way UE's FSquare2DGridHelper does them. 0.7.21 is cooked with
        // Settings.bUseAlignedGridLevels off, so every level but the top one is GridSize+1 cells wide and the cells
        // sit half a cell off 0.7.20's lattice (key = coords.Y * G + coords.X, coords = floor(p/cell + G/2)).
        var (gcx, gcy, levelG, levelCell, gOx, gOy) = GridCoords(asset, sgrid, gridLevelsIndex, tx, ty);
        long key = gcy * levelG + gcx;
        // Fix RCD: Position + Extent + ContentBounds + GridName + HierarchicalLevel.
        // Cell center aligned to grid (cell width = extent*2).
        double ccx = gOx + (gcx - levelG * 0.5 + 0.5) * levelCell;
        double ccy = gOy + (gcy - levelG * 0.5 + 0.5) * levelCell;
        if (Math.Abs(levelCell - extent * 2) > 1) Console.WriteLine($"  WARNING extent {extent} is not half the level cell {levelCell}");
        foreach (var p in newRcdExp.Data)
        {
            if (p is UAssetAPI.PropertyTypes.Structs.StructPropertyData sp && p.Name.ToString() == "Position"
                && sp.Value.Count > 0 && sp.Value[0] is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp)
            {
                vp.Value = new FVector(ccx, ccy, 0);
                Console.WriteLine($"  New cell Position=({ccx},{ccy},0) Extent={extent}");
            }
            if (p is UAssetAPI.PropertyTypes.Objects.FloatPropertyData fp && p.Name.ToString() == "Extent") fp.Value = extent;
            // ContentBounds — WP uses this for the cell's streaming/cull bounds.
            // Left at the template's (origin) value, WP won't stream the cell at
            // the new location. Defaults to the cell's own grid region; callers
            // whose content reaches FURTHER than the cell (a foliage IFA spans a
            // 25600 tile while sitting on the 12800 lattice) pass the real AABB
            // via cb-*, otherwise the overhang gets culled at cell edges.
            if (p is UAssetAPI.PropertyTypes.Structs.StructPropertyData spc && p.Name.ToString() == "ContentBounds"
                && spc.Value.Count > 0 && spc.Value[0] is UAssetAPI.PropertyTypes.Structs.BoxPropertyData bpd)
            {
                double bx0 = ccx - extent, by0 = ccy - extent, bz0 = -100000;
                double bx1 = ccx + extent, by1 = ccy + extent, bz1 = 100000;
                if (f.TryGetValue("cb-min-x", out var cbx0))
                {
                    var ic = System.Globalization.CultureInfo.InvariantCulture;
                    bx0 = double.Parse(cbx0, ic);          by0 = double.Parse(f["cb-min-y"], ic);
                    bx1 = double.Parse(f["cb-max-x"], ic); by1 = double.Parse(f["cb-max-y"], ic);
                }
                bpd.Value = new UAssetAPI.UnrealTypes.TBox<FVector>(
                    new FVector(bx0, by0, bz0), new FVector(bx1, by1, bz1), 1);
                Console.WriteLine($"  New cell ContentBounds=({bx0}..{bx1}, {by0}..{by1})");
            }
            if (p is UAssetAPI.PropertyTypes.Objects.NamePropertyData np && p.Name.ToString() == "GridName")
            {
                EnsureName(asset, gridName);
                np.Value = FName.FromString(asset, gridName);
            }
            if (p is UAssetAPI.PropertyTypes.Objects.IntPropertyData ip && p.Name.ToString() == "HierarchicalLevel")
                ip.Value = hierLevel;
        }

        // Also patch RCD Extras: vanilla had "<Jeju_World_MainGrid_L-1_X_Y>\0" ish string+null.
        // Easiest: derive a fresh label and write count(=len+1)+string+null.
        long gridX = gcx, gridY = gcy;
        string rcdName = $"Jeju_World_{gridName}_L{hierLevel}_X{gridX}_Y{gridY}";
        newRcdExp.Extras = MakeCStringExtras(rcdName);

        // Cell's own Extras: similar "cell name" string
        newCellExp.Extras = tplCellExp.Extras != null ? (byte[])tplCellExp.Extras.Clone() : null;
        // LevelStreaming has no Extras normally

        // Fix OuterIndex of RCD to point at the new cell (was tplCellNum)
        newRcdExp.OuterIndex = new FPackageIndex(newCellNum);

        asset.Exports.Add(newCellExp);
        asset.Exports.Add(newRcdExp);
        asset.Exports.Add(newLsExp);

        // Build a new LayerCell struct with GridCells array containing our new cell ref
        var tplLayerCell = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)layerCells.Value[0];
        var newLayerCell = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)tplLayerCell.Clone();
        var newGridCells = (ArrayPropertyData)newLayerCell.Value.First(p => p.Name.ToString() == "GridCells");
        // Replace value with one ObjectProperty -> newCellNum
        var tplObj = (UAssetAPI.PropertyTypes.Objects.ObjectPropertyData)newGridCells.Value[0];
        var newObj = (UAssetAPI.PropertyTypes.Objects.ObjectPropertyData)tplObj.Clone();
        newObj.Value = new FPackageIndex(newCellNum);
        newGridCells.Value = new PropertyData[] { newObj };

        // LayerCellsMapping key: computed above (GridCoords), per grid and per level from the grid's own
        // WorldBounds/Origin/Settings -- 0.7.20's hardcoded 13,107,200 world and aligned levels broke on 0.7.21.
        // A GRID cell can hold MANY content cells -- GridCells is an array for
        // exactly that reason. Blindly adding a second mapping entry under the
        // same key silently drops one of them, because the map keeps one value
        // per key: register N cells into one grid square and N-1 never stream.
        // That is what stopped the whole island's foliage rendering the last
        // time a bigger cell size was tried, and it is what stands between us
        // and putting foliage on a grid with a longer loading range.
        UAssetAPI.PropertyTypes.Objects.IntPropertyData? existingIdx = null;
        foreach (var kv in mapping.Value)
            if (kv.Key is UAssetAPI.PropertyTypes.Objects.Int64PropertyData k64
                && k64.Value == key
                && kv.Value is UAssetAPI.PropertyTypes.Objects.IntPropertyData vi)
            { existingIdx = vi; break; }

        if (existingIdx != null && existingIdx.Value >= 0 && existingIdx.Value < layerCells.Value.Length)
        {
            var lc = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)layerCells.Value[existingIdx.Value];
            var gc = (ArrayPropertyData)lc.Value.First(p => p.Name.ToString() == "GridCells");
            var grown = new PropertyData[gc.Value.Length + 1];
            Array.Copy(gc.Value, grown, gc.Value.Length);
            grown[gc.Value.Length] = newObj;
            gc.Value = grown;
            Console.WriteLine($"  Registered cell in Grid '{gridName}' level[{gridLevelsIndex}] at grid=({gridX},{gridY}) key=0x{key:X16} appended to layerIdx={existingIdx.Value} (now {grown.Length} cell(s))");
        }
        else
        {
            var newLayerCellsArr = new PropertyData[layerCells.Value.Length + 1];
            Array.Copy(layerCells.Value, newLayerCellsArr, layerCells.Value.Length);
            int newLayerCellIdxInArr = layerCells.Value.Length;
            newLayerCellsArr[newLayerCellIdxInArr] = newLayerCell;
            layerCells.Value = newLayerCellsArr;
            var keyProp = new UAssetAPI.PropertyTypes.Objects.Int64PropertyData(FName.FromString(asset, "LayerCellsMapping")) { Value = key };
            var valProp = new UAssetAPI.PropertyTypes.Objects.IntPropertyData(FName.FromString(asset, "LayerCellsMapping")) { Value = newLayerCellIdxInArr };
            mapping.Value.Add(keyProp, valProp);
            Console.WriteLine($"  Registered cell in Grid '{gridName}' level[{gridLevelsIndex}] at grid=({gridX},{gridY}) key=0x{key:X16} layerIdx={newLayerCellIdxInArr}");
        }

        // Also copy template cell content .umap + .uexp to new name in mod dir,
        // then rewrite its internal FolderName so UE's package identity matches
        // the new filename (otherwise streaming crashes with EXCEPTION_ACCESS_VIOLATION).
        if (newCell.Length != tplCell.Length)
            throw new InvalidOperationException(
                $"Cell name length mismatch: tpl '{tplCell}' ({tplCell.Length}) vs new '{newCell}' ({newCell.Length}). " +
                "Byte-replace requires equal length.");
        Directory.CreateDirectory(modCellsDir);
        // seed-content=0: the caller puts the finished cell there itself (the foliage delta cache).
        if (f.TryGetValue("seed-content", out var sc) && sc == "0") return;
        if (batch.Deferred) batch.Seeds.Add((cellsDir, tplCell, modCellsDir, newCell));
        else SeedCellContent(cellsDir, tplCell, modCellsDir, newCell);
    }

    private sealed class RegisterBatch
    {
        public readonly Dictionary<string, (int Cell, int Ls)> Templates = new();
        public readonly List<(string CellsDir, string Tpl, string ModDir, string NewCell)> Seeds = new();
        public int HashIdx = -1;
        // true = the caller writes Seeds itself, once every cell is registered.
        public bool Deferred;
    }

    private static void SeedCellContent(string cellsDir, string tplCell, string modCellsDir, string newCell)
    {
        string srcBase = Path.Combine(cellsDir, tplCell);
        string dstBase = Path.Combine(modCellsDir, newCell);
        // Delete, never overwrite: a cell left by the last build is a hard link into .foliage_cache, and writing
        // through it would replace the cached cell with this empty template.
        foreach (var ext in new[] { ".umap", ".uexp" })
        {
            if (!File.Exists(srcBase + ext)) continue;
            File.Delete(dstBase + ext);
            File.Copy(srcBase + ext, dstBase + ext, true);
        }
        // Raw byte-replace the template cell name with the new cell name in
        // both .umap and .uexp. Both names are 25 chars (our make_cell_name
        // produces 25-char base32-ish IDs), so the file layout is preserved
        // without UAssetAPI re-serialization (which corrupts offsets).
        foreach (var ext in new[] { ".umap", ".uexp" })
        {
            var path = dstBase + ext;
            if (!File.Exists(path)) continue;
            var bytes = File.ReadAllBytes(path);
            var needle = System.Text.Encoding.ASCII.GetBytes(tplCell);
            var replace = System.Text.Encoding.ASCII.GetBytes(newCell);
            int hits = 0;
            for (int i = 0; i <= bytes.Length - needle.Length; i++)
            {
                bool ok = true;
                for (int j = 0; j < needle.Length; j++) if (bytes[i + j] != needle[j]) { ok = false; break; }
                if (ok) { Array.Copy(replace, 0, bytes, i, replace.Length); hits++; i += needle.Length - 1; }
            }
            File.WriteAllBytes(path, bytes);
            Console.WriteLine($"  {Path.GetFileName(path)}: replaced {hits} occurrence(s) of template name");
        }
    }

    // Stamp a scene component's transform. Location/rotation/scale are each
    // a struct wrapping one typed property, which is how UE serialises them
    // and what the mappings expect. Scale matters for fog volumes: the
    // component's scale IS the volume's radius.
    private static void AddTransform(UAsset asset, NormalExport comp,
                                     double x, double y, double z,
                                     double pitch, double yaw, double roll,
                                     double sx, double sy, double sz)
    {
        EnsureName(asset, "RelativeLocation");
        EnsureName(asset, "RelativeRotation");
        EnsureName(asset, "RelativeScale3D");
        EnsureName(asset, "Vector");
        EnsureName(asset, "Rotator");
        comp.Data.Add(new StructPropertyData(FName.FromString(asset, "RelativeLocation"),
                                             FName.FromString(asset, "Vector"))
        {
            Value = new List<PropertyData> {
                new VectorPropertyData(FName.FromString(asset, "RelativeLocation"))
                    { Value = new FVector(x, y, z) } }
        });
        if (pitch != 0 || yaw != 0 || roll != 0)
            comp.Data.Add(new StructPropertyData(FName.FromString(asset, "RelativeRotation"),
                                                 FName.FromString(asset, "Rotator"))
            {
                Value = new List<PropertyData> {
                    new RotatorPropertyData(FName.FromString(asset, "RelativeRotation"))
                        { Value = new FRotator(pitch, yaw, roll) } }
            });
        if (sx != 1 || sy != 1 || sz != 1)
            comp.Data.Add(new StructPropertyData(FName.FromString(asset, "RelativeScale3D"),
                                                 FName.FromString(asset, "Vector"))
            {
                Value = new List<PropertyData> {
                    new VectorPropertyData(FName.FromString(asset, "RelativeScale3D"))
                        { Value = new FVector(sx, sy, sz) } }
            });
    }

    // Set one scalar property on the first export of a given class. Written
    // for switching volumetric fog on at Jeju's ExponentialHeightFog, which
    // is a vanilla actor we do not clone -- we just need one bool flipped on
    // a component that already exists.
    //
    // Unversioned serialization only writes NON-default values, so a property
    // sitting at its default is simply absent from the export: the property
    // is added when missing rather than assumed present.
    //
    //   --cell <umap> --output <umap> --mappings <usmap>
    //   --class <ComponentClass> --prop <Name> --bool 1 | --float 1.5 | --int 3
    // raw-export --cell M --mappings U --name N (--dump out.bin | --data in.bin --output O [--cbsd-add 1,2,3])
    // Reads or replaces the bytes of an export UAssetAPI keeps raw -- MotorTownNavigation's
    // road graph (road_nav.py builds the bytes). --cbsd-add lists exports it now references.
    // 9 Dec 2026 (server agent): road_nav for a VERSIONED map. The dedicated server's MotorTownNavigation_1 parses as
    // properties, not raw bytes, so road_nav had skipped it and the server's graph held none of our roads (no traffic,
    // no routes in Mangalia on a dedicated server). This dumps GraphData as road_nav's own dicts and writes them back.
    //     nav-json --cell M --mappings U --dump out.json
    //     nav-json --cell M --mappings U --load in.json --output out.umap [--cbsd-add 1,2,3]
    // JSON: {"nodes": [{field: value}], "bounds": [minx,miny,minz,maxx,maxy,maxz]}; a missing field = struct default.
    /// <summary>uasset-json --to in.uasset out.json --mappings U | --from in.json out.uasset [--mappings U]: UAssetGUI's
    /// tojson/fromjson on this repo's UAssetAPI. The vendored UAssetGUI mis-writes VERSIONED (server-cooked) blueprints
    /// (SimpleConstructionScript serial size 42 vs 43, a fatal load on the dedicated server, 9 Dec 2026).</summary>
    /// <summary>Rebinds the FNames of a versioned tagged-property stream (UE 5.5 FPropertyTag: name, type name tree,
    /// int32 size, flags byte, value) from src's name map to dst's. Values are skipped, not rebased. null = not a stream.</summary>
    private static byte[]? RebaseTaggedStream(byte[] x, int start, UAsset src, UAsset dst)
    {
        var names = src.GetNameMapIndexList();
        var o = (byte[])x.Clone(); int p = start;
        string? Name()
        {
            if (p + 8 > o.Length) return null;
            int i = BitConverter.ToInt32(o, p);
            if (i < 0 || i >= names.Count) return null;
            string s = names[i].Value;
            BitConverter.GetBytes(dst.AddNameReference(new FString(s))).CopyTo(o, p);
            p += 8; return s;
        }
        bool Type(int depth)
        {
            if (depth > 8 || Name() == null || p + 4 > o.Length) return false;
            int n = BitConverter.ToInt32(o, p); p += 4;
            if (n < 0 || n > 8) return false;
            for (int k = 0; k < n; k++) if (!Type(depth + 1)) return false;
            return true;
        }
        for (int guard = 0; guard < 64; guard++)
        {
            string? pn = Name();
            if (pn == null) return null;
            if (pn == "None") return p == o.Length || o.Skip(p).All(b => b == 0) ? o : null;
            if (!Type(0) || p + 5 > o.Length) return null;
            int size = BitConverter.ToInt32(o, p); p += 4;
            byte fl = o[p]; p += 1;
            if ((fl & 0x04) != 0) return null;      // property extensions: not handled
            if ((fl & 0x01) != 0) p += 4;           // array index
            if ((fl & 0x02) != 0) p += 16;          // property guid
            if (size < 0 || p + size > o.Length) return null;
            p += size;
        }
        return null;
    }

    /// <summary>extras-scan --cell M --mappings U: per class, how many exports' Extras hold a versioned tag stream
    /// whose names decode (ending in None) at offset 0/4/8, split vanilla vs _MOD clones. Read-only diagnostic.</summary>
    private static int ExtrasScan(string[] args)
    {
        var f = ParseFlags(args);
        var a = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var names = a.GetNameMapIndexList();
        bool Decodes(byte[] x, int start)
        {
            int p = start;
            string? Nm() { if (p + 8 > x.Length) return null; int i = BitConverter.ToInt32(x, p); if (i < 0 || i >= names.Count) return null; p += 8; return names[i].Value; }
            bool Ty(int d) { if (d > 8 || Nm() == null || p + 4 > x.Length) return false; int n = BitConverter.ToInt32(x, p); p += 4; if (n < 0 || n > 8) return false; for (int k = 0; k < n; k++) if (!Ty(d + 1)) return false; return true; }
            for (int g = 0; g < 64; g++)
            {
                string? pn = Nm(); if (pn == null) return false;
                if (pn == "None") return g > 0 || p == x.Length;
                if (!pn.EndsWith("Property") && !Ty(0)) return false;
                if (p + 5 > x.Length) return false;
                int size = BitConverter.ToInt32(x, p); p += 5;
                if ((x[p - 1] & 0x04) != 0) return false;
                if ((x[p - 1] & 0x01) != 0) p += 4; if ((x[p - 1] & 0x02) != 0) p += 16;
                if (size < 0 || p + size > x.Length) return false; p += size;
            }
            return false;
        }
        var stat = new SortedDictionary<string, int[]>();   // class -> [vanilla n, vanilla decodes, mod n, mod decodes]
        for (int i = 0; i < a.Exports.Count; i++)
        {
            var e = a.Exports[i];
            if (e.Extras == null || e.Extras.Length <= 16 || e.IsInheritedInstance) continue;
            string c = e.GetExportClassType()?.Value?.Value ?? "?";
            bool mod = false; for (var o = e; o != null; o = o.OuterIndex.IsExport() ? o.OuterIndex.ToExport(a) : null) if (o.ObjectName.ToString().Contains("_MOD")) { mod = true; break; }
            bool dec = Decodes(e.Extras, 0) || Decodes(e.Extras, 4) || Decodes(e.Extras, 8);
            if (!stat.TryGetValue(c, out var s)) stat[c] = s = new int[4];
            s[mod ? 2 : 0]++; if (dec) s[mod ? 3 : 1]++;
        }
        Console.WriteLine("class	vanilla	vanilla_tagged	mod	mod_tagged");
        foreach (var kv in stat) Console.WriteLine($"{kv.Key}	{kv.Value[0]}	{kv.Value[1]}	{kv.Value[2]}	{kv.Value[3]}");
        return 0;
    }

    // 28 Dec 2026: take one vanilla actor out of its streaming cell (user: the plane that takes off at Jeju airport).
    //   clear-cell-actor --cells <vanilla _Generated_> --class Plane_01_C --actor Plane_01_0 --out-dir <mod _Generated_> --mappings <usmap>
    // Its slot in the level's actor list becomes 0, as vanilla's own empty slots: four bytes of the .uexp, every other byte stays, so the
    // cell cannot come out "corrupt". An actor outside the list is never registered, ticked or replicated, nor are its components.
    // The cell is looked up by class, not by name: cell names change with every game update.
    private static int ClearCellActor(string[] args)
    {
        var f = ParseFlags(args);
        byte[] cls = System.Text.Encoding.ASCII.GetBytes(f["class"]);
        var maps = LoadMappings(f["mappings"]);
        foreach (var vanilla in Directory.EnumerateFiles(f["cells"], "*.umap"))
        {
            if (IndexOfSeq(File.ReadAllBytes(vanilla), cls) < 0) continue;
            string dst = Path.Combine(f["out-dir"], Path.GetFileName(vanilla));
            string src = File.Exists(dst) ? dst : vanilla;                      // the build may have put things into this cell already
            var asset = new UAsset(src, EngineVer, maps);
            int num = asset.Exports.FindIndex(e => e.ObjectName.ToString() == f["actor"] && e.GetExportClassType().ToString() == f["class"]) + 1;
            if (num == 0) continue;
            int count, slot;
            if (asset.Exports.FirstOrDefault(e => e is LevelExport) is not LevelExport lvl || (slot = lvl.Actors.FindIndex(a => a.Index == num)) < 0)
            { Console.Error.WriteLine($"  {src}: {f["actor"]} is not in a typed level's actor list"); return 1; }
            count = lvl.Actors.Count;
            byte[] body = File.ReadAllBytes(Path.ChangeExtension(src, ".uexp"));
            int at = (int)(lvl.SerialOffset - new FileInfo(src).Length), end = at + (int)lvl.SerialSize, hit = -1;
            for (int o = at; o + 4 + count * 4 <= end; o++)                     // the count, then exactly this list
            {
                if (BitConverter.ToInt32(body, o) != count) continue;
                int k = 0;
                while (k < count && BitConverter.ToInt32(body, o + 4 + k * 4) == lvl.Actors[k].Index) k++;
                if (k == count) { hit = o; break; }
            }
            if (hit < 0) { Console.Error.WriteLine($"  {src}: actor list not found"); return 1; }
            BitConverter.GetBytes(0).CopyTo(body, hit + 4 + slot * 4);
            Directory.CreateDirectory(f["out-dir"]);
            if (src != dst) File.Copy(src, dst);
            string tmp = Path.ChangeExtension(dst, ".uexp") + ".tmp";           // never in place: staged cells can be hard links
            File.WriteAllBytes(tmp, body);
            File.Move(tmp, Path.ChangeExtension(dst, ".uexp"), true);
            var back = new UAsset(dst, EngineVer, maps).Exports.First(e => e.ObjectName.ToString() == "PersistentLevel") as LevelExport;
            if (back == null || back.Actors.Count != count || back.Actors.Where((a, i) => a.Index != (i == slot ? 0 : lvl.Actors[i].Index)).Any())
            { Console.Error.WriteLine($"  {dst}: does not read back as the same level"); return 1; }
            Console.WriteLine($"  {f["actor"]} out of {Path.GetFileName(dst)}: slot {slot} of {count} cleared, read back typed");
            return 0;
        }
        Console.Error.WriteLine($"  no cell holds {f["actor"]} ({f["class"]})");
        return 1;
    }

    private static int UassetJson(string[] args)
    {
        var f = ParseFlags(args);
        if (f.TryGetValue("to", out var src))
        {
            var a = new UAsset(src, EngineVer, LoadMappings(f["mappings"]));
            File.WriteAllText(f["out"], a.SerializeJson());
        }
        else
        {
            var a = UAsset.DeserializeJson(File.ReadAllText(f["from"]));
            if (f.TryGetValue("mappings", out var m)) a.Mappings = LoadMappings(m);
            a.Write(f["out"]);
        }
        return 0;
    }

    private static int NavJson(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var ex = asset.Exports.FirstOrDefault(e => e.ObjectName.ToString() == "MotorTownNavigation_1") as NormalExport
                 ?? throw new Exception("MotorTownNavigation_1 is missing or not a NormalExport");
        var graph = (StructPropertyData)ex.Data.First(p => p.Name.ToString() == "GraphData");
        var nodesProp = (ArrayPropertyData)graph.Value.First(p => p.Name.ToString() == "Nodes");
        var boundsProp = (StructPropertyData)graph.Value.First(p => p.Name.ToString() == "Bounds");
        var box = boundsProp.Value.OfType<BoxPropertyData>().FirstOrDefault()
                  ?? throw new Exception("nav-json: Bounds holds " + string.Join(",", boundsProp.Value.Select(p => p.Name + ":" + p.GetType().Name)));

        JToken Val(PropertyData p) => p switch
        {
            IntPropertyData i => i.Value,
            FloatPropertyData fl => fl.Value,
            UInt32PropertyData u => u.Value,
            ObjectPropertyData o => o.Value.Index,
            StructPropertyData s when s.Value.Count == 1 && s.Value[0] is VectorPropertyData v => new JArray(v.Value.X, v.Value.Y, v.Value.Z),
            ArrayPropertyData a => new JArray(a.Value.Select(x => (JToken)StructJ((StructPropertyData)x))),
            _ => throw new Exception($"nav-json: unhandled {p.Name} {p.GetType().Name}")
        };
        JObject StructJ(StructPropertyData s)
        {
            var o = new JObject();
            foreach (var p in s.Value) if (p.Name.ToString() != "Debug_NavPoints") o[p.Name.ToString()] = Val(p);
            return o;
        }

        if (f.TryGetValue("dump", out var dump))
        {
            FVector bmin = box.Value.Min, bmax = box.Value.Max;
            var root = new JObject
            {
                ["nodes"] = new JArray(nodesProp.Value.Select(n => (JToken)StructJ((StructPropertyData)n))),
                ["bounds"] = new JArray(bmin.X, bmin.Y, bmin.Z, bmax.X, bmax.Y, bmax.Z),
            };
            File.WriteAllText(dump, root.ToString(Formatting.None));
            Console.WriteLine($"nav-json: {nodesProp.Value.Length} nodes -> {dump}");
            return 0;
        }

        // one prototype per field name (node and edge), taken from the vanilla graph
        var proto = new Dictionary<string, PropertyData>();
        StructPropertyData? nodeTpl = null, edgeTpl = null;
        foreach (StructPropertyData n in nodesProp.Value)
        {
            nodeTpl ??= n;
            foreach (var p in n.Value)
            {
                proto.TryAdd(p.Name.ToString(), p);
                if (p is ArrayPropertyData a) foreach (StructPropertyData e in a.Value)
                {
                    edgeTpl ??= e;
                    foreach (var q in e.Value) proto.TryAdd("Edge." + q.Name.ToString(), q);
                }
            }
        }
        PropertyData Make(string key, JToken v)
        {
            if (!proto.TryGetValue(key, out var pr)) throw new Exception($"nav-json: no vanilla node carries {key}");
            var c = (PropertyData)pr.Clone();
            switch (c)
            {
                case IntPropertyData i: i.Value = (int)v; break;
                case FloatPropertyData fl: fl.Value = (float)v; break;
                case UInt32PropertyData u: u.Value = (uint)(long)v; break;
                case ObjectPropertyData o: o.Value = new FPackageIndex((int)v); break;
                case StructPropertyData s when s.Value.Count == 1 && s.Value[0] is VectorPropertyData:
                    var vp = (VectorPropertyData)s.Value[0].Clone();
                    vp.Value = new FVector((double)v[0]!, (double)v[1]!, (double)v[2]!);
                    s.Value = new List<PropertyData> { vp }; break;
                case ArrayPropertyData a:
                    a.Value = ((JArray)v).Select(e => (PropertyData)Build(edgeTpl!, (JObject)e, "Edge.")).ToArray(); break;
                default: throw new Exception($"nav-json: cannot set {key} ({c.GetType().Name})");
            }
            return c;
        }
        StructPropertyData Build(StructPropertyData tpl, JObject j, string prefix)
        {
            var s = (StructPropertyData)tpl.Clone();
            s.Value = j.Properties().Select(p => Make(prefix + p.Name, p.Value)).ToList();
            return s;
        }

        var root2 = JObject.Parse(File.ReadAllText(f["load"]));
        var jn = (JArray)root2["nodes"]!;
        var old = nodesProp.Value;
        var outNodes = new PropertyData[jn.Count];
        for (int k = 0; k < jn.Count; k++)
        {
            var built = Build(nodeTpl!, (JObject)jn[k], "");
            // a vanilla node keeps its debug points (road_nav does not read them)
            if (k < old.Length && ((StructPropertyData)old[k]).Value.FirstOrDefault(p => p.Name.ToString() == "Debug_NavPoints") is PropertyData dbg)
                built.Value.Add(dbg);
            outNodes[k] = built;
        }
        nodesProp.Value = outNodes;
        var bj = (JArray)root2["bounds"]!;
        box.Value = new TBox<FVector>(new FVector((double)bj[0]!, (double)bj[1]!, (double)bj[2]!),
                                      new FVector((double)bj[3]!, (double)bj[4]!, (double)bj[5]!), 1);
        if (f.TryGetValue("cbsd-add", out var adds) && adds.Length > 0)
            foreach (var s in adds.Split(','))
            {
                var pi = new FPackageIndex(int.Parse(s));
                if (!ex.CreateBeforeSerializationDependencies.Any(p => p.Index == pi.Index))
                    ex.CreateBeforeSerializationDependencies.Add(pi);
            }
        asset.Write(f["output"]);
        Console.WriteLine($"nav-json: {old.Length} -> {outNodes.Length} nodes -> {f["output"]}");
        return 0;
    }

    private static int RawExportIO(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var ex = asset.Exports.FirstOrDefault(e => e.ObjectName.ToString() == f["name"])
                 ?? throw new Exception($"no export named {f["name"]}");
        if (ex is not RawExport re) throw new Exception($"{f["name"]} is {ex.GetType().Name}, not raw");
        if (f.TryGetValue("dump", out var dump))
        {
            File.WriteAllBytes(dump, re.Data);
            Console.WriteLine($"{f["name"]} = export {asset.Exports.IndexOf(ex) + 1}, {re.Data.Length} bytes -> {dump}");
            return 0;
        }
        re.Data = File.ReadAllBytes(f["data"]);
        if (f.TryGetValue("cbsd-add", out var adds) && adds.Length > 0)
            foreach (var s in adds.Split(','))
            {
                var pi = new FPackageIndex(int.Parse(s));
                if (!ex.CreateBeforeSerializationDependencies.Any(p => p.Index == pi.Index))
                    ex.CreateBeforeSerializationDependencies.Add(pi);
            }
        asset.Write(f["output"]);
        Console.WriteLine($"{f["name"]}: {re.Data.Length} bytes, CBSD {ex.CreateBeforeSerializationDependencies.Count} -> {f["output"]}");
        return 0;
    }

    // Set one vector parameter on a MaterialInstanceConstant (it must already override it): the boats' red and
    // green nav lights are copies of vanilla M_SideMarkerLight_White with another "Light Color" (11 Nov 2026).
    //     set-mi-vector --uasset X.uasset --mappings M --param "Light Color" --rgba 1,0,0,1 [--output Y.uasset]
    private static int SetMiVector(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var c = f["rgba"].Split(',').Select(x => float.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        int hit = 0;
        foreach (var ne in asset.Exports.OfType<NormalExport>())
            foreach (var arr in ne.Data.OfType<ArrayPropertyData>().Where(a => a.Name.ToString() == "VectorParameterValues"))
                foreach (var v in arr.Value.OfType<StructPropertyData>())
                {
                    var info = v.Value.OfType<StructPropertyData>().FirstOrDefault(x => x.Name.ToString() == "ParameterInfo");
                    var pn = info?.Value.OfType<NamePropertyData>().FirstOrDefault(x => x.Name.ToString() == "Name");
                    if (pn?.Value?.ToString() != f["param"]) continue;
                    var pv = v.Value.OfType<StructPropertyData>().FirstOrDefault(x => x.Name.ToString() == "ParameterValue");
                    if (pv?.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.LinearColorPropertyData lc)
                    { lc.Value = new UAssetAPI.UnrealTypes.FLinearColor(c[0], c[1], c[2], c[3]); hit++; }
                }
        if (hit == 0) { Console.Error.WriteLine($"  no overridden vector parameter '{f["param"]}'"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {f["param"]} = ({f["rgba"]}) x{hit}");
        return 0;
    }

    // 18 Nov 2026 (user: "the moment I go outside the map bounds, water is flat"): the ocean's waves are drawn only inside
    // its WaterZone's ZoneExtent (a Vector2D, cm, centred on the zone's WaterMesh); beyond it the WaterMesh's flat far-distance
    // mesh takes over. Lists every WaterZone (label from its actor Extras, extent, centre); --label L --extent X,Y sets one.
    //     water-zone --cell Jeju_World.umap --mappings M [--label WaterZone --extent 4000000,4000000 --output out.umap]
    private static int WaterZoneCmd(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        string? want = f.GetValueOrDefault("label", null);
        double[]? ext = f.TryGetValue("extent", out var es) ? es.Split(',').Select(v => double.Parse(v, ic)).ToArray() : null;
        int changed = 0;
        foreach (var ex in asset.Exports)
        {
            if (ex.GetExportClassType()?.Value?.Value != "WaterZone" || ex is not NormalExport ne) continue;
            string label = ex.ObjectName.ToString();
            var x = ne.Extras;
            if (x != null && x.Length > 8) { int n = BitConverter.ToInt32(x, 4); if (n > 1 && 8 + n <= x.Length) label = System.Text.Encoding.UTF8.GetString(x, 8, n - 1); }
            var sp = ne.Data.FirstOrDefault(p => p.Name.ToString() == "ZoneExtent") as StructPropertyData;
            var v2 = sp?.Value?.FirstOrDefault() as UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData;
            string centre = "";
            if (ne.Data.FirstOrDefault(p => p.Name.ToString() == "WaterMesh") is ObjectPropertyData wm && wm.Value.IsExport()
                && wm.Value.ToExport(asset) is NormalExport mc
                && mc.Data.FirstOrDefault(p => p.Name.ToString() == "RelativeLocation") is StructPropertyData rl
                && rl.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vl)
                centre = $" centre ({vl.Value.X:F0}, {vl.Value.Y:F0}, {vl.Value.Z:F0})";
            Console.WriteLine($"  {label}: extent {(v2 == null ? "(class default)" : $"{v2.Value.X:F0} x {v2.Value.Y:F0}")}{centre}");
            if (want != null && ext != null && label == want)
            {
                if (v2 == null) { Console.Error.WriteLine("  no ZoneExtent on that zone (class default) -- not handled"); return 1; }
                v2.Value = new FVector2D(ext[0], ext[1]);
                Console.WriteLine($"  -> {label} extent set to {ext[0]:F0} x {ext[1]:F0}");
                changed++;
                // 18 Nov 2026 (user: performance tanked once the zone grew to 60 km): local-only tessellation builds the
                // water quadtree in a window that follows the view, so its cost is the window's, not the zone's
                if (f.TryGetValue("local-tess", out var lt))
                {
                    var lv = lt.Split(',').Select(v => double.Parse(v, ic)).ToArray();
                    EnsureName(asset, "bEnableLocalOnlyTessellation"); EnsureName(asset, "LocalTessellationExtent"); EnsureName(asset, "Vector");
                    ne.Data.RemoveAll(p => p.Name.ToString() is "bEnableLocalOnlyTessellation" or "LocalTessellationExtent");
                    ne.Data.Add(new BoolPropertyData(FName.FromString(asset, "bEnableLocalOnlyTessellation")) { Value = true });
                    ne.Data.Add(new StructPropertyData(FName.FromString(asset, "LocalTessellationExtent"), FName.FromString(asset, "Vector"))
                    {
                        Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "LocalTessellationExtent"))
                            { Value = new FVector(lv[0], lv[1], lv[2]) } }
                    });
                    Console.WriteLine($"  -> {label} local-only tessellation, window {lv[0]:F0} x {lv[1]:F0} x {lv[2]:F0}");
                }
            }
        }
        // --ocean: the ocean body's own extents follow the zone (OceanExtents, CollisionExtents and its collision box), so the
        // wider zone has an ocean under it rather than tiles the body says are dry
        if (want != null && ext != null && f.ContainsKey("ocean"))
            foreach (var ex in asset.Exports)
            {
                if (ex is not NormalExport oe) continue;
                string c = ex.GetExportClassType()?.Value?.Value ?? "";
                foreach (var p in oe.Data)
                {
                    string n = p.Name.ToString();
                    if (c == "WaterBodyOceanComponent" && n == "OceanExtents" && p is StructPropertyData o2
                        && o2.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData ov)
                    { Console.WriteLine($"  -> OceanExtents {ov.Value.X:F0} x {ov.Value.Y:F0} -> {ext[0]:F0} x {ext[1]:F0}"); ov.Value = new FVector2D(ext[0], ext[1]); }
                    if ((c == "WaterBodyOceanComponent" && n == "CollisionExtents") || (ex.ObjectName.ToString().StartsWith("OceanCollisionBoxComponent") && n == "BoxExtent"))
                        if (p is StructPropertyData o3 && o3.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vv)
                        { double dz = f.TryGetValue("ocean-depth", out var ods) ? double.Parse(ods, System.Globalization.CultureInfo.InvariantCulture) : vv.Value.Z;
                          Console.WriteLine($"  -> {ex.ObjectName}.{n} {vv.Value.X:F0} x {vv.Value.Y:F0} x {vv.Value.Z:F0} -> {ext[0]:F0} x {ext[1]:F0} x {dz:F0}"); vv.Value = new FVector(ext[0], ext[1], dz); }
                }
            }
        // 18 Nov 2026 (user: holes, and the low flat sheet, outside the old box): the ocean writes its height into the water
        // info texture through a COOKED water info mesh (+ a dilated twin) sized to vanilla's 1.6M x 2.2M box; outside it the
        // waves have no water to draw. The ocean's spline is a 200 m square, so the mesh is a plain rectangle. Scaling the
        // info meshes themselves does nothing: AWaterBody re-attaches them with SnapToTargetIncludingScale on load, wiping
        // their relative scale. So the OCEAN COMPONENT is scaled (base size from the info mesh's cooked bounds in Extras:
        // centre xyz, half-extent xyz as doubles from byte 8). The engine is built for that: OceanExtents and the collision
        // are divided by the component scale; only the cooked collision box, a child, needs its extent divided here.
        if (want != null && ext != null && f.ContainsKey("ocean"))
        {
            NormalExport? ocean = null; FVector sc = default;
            foreach (var ex in asset.Exports)
            {
                string c = ex.GetExportClassType()?.Value?.Value ?? "";
                if (c != "WaterBodyInfoMeshComponent" || ex is not NormalExport me || me.Extras == null || me.Extras.Length < 48) continue;
                if (me.Data.FirstOrDefault(p => p.Name.ToString() == "AttachParent") is not ObjectPropertyData ap || !ap.Value.IsExport()
                    || ap.Value.ToExport(asset) is not NormalExport oc || oc.GetExportClassType()?.Value?.Value != "WaterBodyOceanComponent") continue;
                me.Data.RemoveAll(p => p.Name.ToString() is "RelativeScale3D" or "bComputedBoundsOnceForGame");
                double bx = BitConverter.ToDouble(me.Extras, 32) * 2, by = BitConverter.ToDouble(me.Extras, 40) * 2;
                if (bx < 1000 || by < 1000) { Console.Error.WriteLine($"  {ex.ObjectName}: unreadable cooked bounds -- not scaled"); return 1; }
                ocean = oc; sc = new FVector(ext[0] / bx, ext[1] / by, 1.0);
            }
            // a server cook has no water info mesh (render-only class): keep scale 1, the box below still gets size + depth
            if (ocean == null && !asset.HasUnversionedProperties)
            {
                ocean = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.GetExportClassType()?.Value?.Value == "WaterBodyOceanComponent");
                sc = new FVector(1, 1, 1);
                if (ocean != null) Console.WriteLine($"  -> {ocean.ObjectName}: no water info mesh (server cook), scale stays 1");
            }
            else if (ocean != null) {
            EnsureName(asset, "RelativeScale3D"); EnsureName(asset, "Vector");
            ocean.Data.RemoveAll(p => p.Name.ToString() == "RelativeScale3D");
            ocean.Data.Add(new StructPropertyData(FName.FromString(asset, "RelativeScale3D"), FName.FromString(asset, "Vector"))
            { Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "RelativeScale3D")) { Value = sc } } });
            Console.WriteLine($"  -> {ocean.ObjectName} scale {sc.X:F3} x {sc.Y:F3} (water info mesh now covers {ext[0]:F0} x {ext[1]:F0})");
            }
            if (ocean == null) { Console.Error.WriteLine("  no ocean water info mesh found -- ocean not scaled"); return 1; }
            foreach (var ex in asset.Exports)
            {
                if (ex is not NormalExport be || !ex.ObjectName.ToString().StartsWith("OceanCollisionBoxComponent")) continue;
                if (be.Data.FirstOrDefault(p => p.Name.ToString() == "AttachParent") is not ObjectPropertyData bp || !bp.Value.IsExport()
                    || bp.Value.ToExport(asset) != ocean) continue;
                if (be.Data.FirstOrDefault(p => p.Name.ToString() == "BoxExtent") is StructPropertyData bs
                    && bs.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.VectorPropertyData bv)
                {
                    // 20 Nov 2026 (user: "the 3D water cancels out" 215 m down): the box is the underwater volume, half-height Z
                    // centred Z under the surface (vanilla 10000 at -10000: 0..200 m). --ocean-depth D keeps that shape, 2D deep.
                    double bz = bv.Value.Z;
                    if (f.TryGetValue("ocean-depth", out var obs))
                    {
                        bz = double.Parse(obs, System.Globalization.CultureInfo.InvariantCulture);
                        if (be.Data.FirstOrDefault(p => p.Name.ToString() == "RelativeLocation") is StructPropertyData bl
                            && bl.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.VectorPropertyData blv)
                        { blv.Value = new FVector(blv.Value.X, blv.Value.Y, -bz); }
                        else { Console.Error.WriteLine("  ocean collision box has no RelativeLocation -- depth not set"); return 1; }
                    }
                    bv.Value = new FVector(ext[0] / sc.X, ext[1] / sc.Y, bz);
                    Console.WriteLine($"  -> {ex.ObjectName}.BoxExtent {bv.Value.X:F0} x {bv.Value.Y:F0} x {bz:F0} local ({ext[0]:F0} x {ext[1]:F0} world, {2 * bz / 100:F0} m deep)");
                }
            }
        }
        if (want != null && ext != null)
        {
            if (changed == 0) { Console.Error.WriteLine($"  no WaterZone labelled '{want}'"); return 1; }
            asset.Write(f.GetValueOrDefault("output", f["cell"]));
        }
        return 0;
    }

    /// <summary>
    /// add-bus-routes --cell M --mappings U --routes bus_routes.json [--output O] [--list]
    /// Appends (or replaces, by Key) MTBusSystem.Routes rows from bus_routes.json "routes":
    /// {key, name, payment, stops: [label, ...]}. A stop is found by its shown label (BusStopName.Texts[0] or
    /// BusStopDisplayName: inline string or StringTable key), spaces == underscores, case ignored. A label that
    /// matches no stop or several fails the whole run: a route with a hole would ship silently broken.
    /// The row is a copy of a vanilla route whose DisplayName is a Base text (Gang-Jung_Town_1): its source string
    /// shows when no culture has the key, the form vanilla routes display with.
    /// </summary>
    private static int AddBusRoutes(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        static string Norm(string s) => s.Trim().Replace(' ', '_').ToLowerInvariant();
        string? TextOf(PropertyData p) => p is TextPropertyData t ? (t.CultureInvariantString?.Value ?? t.Value?.Value) : null;

        var byLabel = new Dictionary<string, List<int>>();
        NormalExport? sys = null; int sysNum = 0;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (asset.Exports[i] is not NormalExport ne) continue;
            if (ne.GetExportClassType()?.Value?.Value == "MTBusSystem") { sys = ne; sysNum = i + 1; continue; }
            if (!ne.Data.Any(p => p.Name.ToString() == "BusStopGuid")) continue;
            var labels = new HashSet<string>();
            foreach (var p in ne.Data)
            {
                string pn = p.Name.ToString();
                if (pn == "BusStopDisplayName" && TextOf(p) is string a) labels.Add(Norm(a));
                if (pn == "BusStopName" && p is StructPropertyData sp)
                    foreach (var ap in sp.Value.OfType<ArrayPropertyData>())
                        foreach (var t in ap.Value) if (TextOf(t) is string b) labels.Add(Norm(b));
            }
            foreach (var l in labels) { if (!byLabel.TryGetValue(l, out var lst)) byLabel[l] = lst = new(); lst.Add(i + 1); }
        }
        if (sys == null) { Console.Error.WriteLine("  add-bus-routes: no MTBusSystem export"); return 1; }
        if (f.ContainsKey("list"))
            foreach (var kv in byLabel.OrderBy(k => k.Key)) Console.WriteLine($"  {kv.Key}: #{string.Join(", #", kv.Value)}");

        var routesProp = sys.Data.OfType<ArrayPropertyData>().First(p => p.Name.ToString() == "Routes");
        var routes = routesProp.Value.Cast<StructPropertyData>().ToList();
        PropertyData Get(StructPropertyData r, string n) => r.Value.First(p => p.Name.ToString() == n);
        var tpl = routes.First(r => Get(r, "DisplayName") is TextPropertyData t && t.HistoryType == TextHistoryType.Base);
        PropertyData Deep(PropertyData p)
        {
            var c = (PropertyData)p.Clone();
            if (c is StructPropertyData s2) s2.Value = s2.Value.Select(Deep).ToList();
            else if (c is ArrayPropertyData a2 && a2.Value != null) a2.Value = a2.Value.Select(Deep).ToArray();
            return c;
        }

        var cfg = JObject.Parse(File.ReadAllText(f["routes"]));
        int bad = 0, added = 0;
        foreach (var jr in (JArray?)cfg["routes"] ?? new JArray())
        {
            string key = (string)jr["key"]!, name = (string?)jr["name"] ?? key;
            var stops = new List<int>();
            foreach (var lbl in (JArray)jr["stops"]!)
            {
                byLabel.TryGetValue(Norm((string)lbl!), out var hits);
                // "#JejuAirport1F" = the stop actor itself, by export name: vanilla stops often share one label in pairs
                if (((string)lbl!).StartsWith('#'))
                    hits = byLabel.Values.SelectMany(l => l).Distinct().Where(n => asset.Exports[n - 1].ObjectName.ToString() == ((string)lbl!)[1..]).ToList();
                // a mod stop may share a vanilla stop's name (Arini's "Hospital"): our clones carry _MOD in the export name
                if (hits?.Count > 1 && hits.Count(n => asset.Exports[n - 1].ObjectName.ToString().Contains("_MOD")) == 1)
                    hits = hits.Where(n => asset.Exports[n - 1].ObjectName.ToString().Contains("_MOD")).ToList();
                if (hits == null || hits.Count != 1)
                {
                    Console.Error.WriteLine($"  route {key}: stop '{lbl}' " + (hits == null ? "matches no stop" : $"matches {hits.Count} stops (#{string.Join(", #", hits)})"));
                    bad++; continue;
                }
                stops.Add(hits[0]);
            }
            if (stops.Count < 2) { Console.Error.WriteLine($"  route {key}: fewer than 2 stops"); bad++; continue; }

            var row = (StructPropertyData)Deep(tpl);
            EnsureName(asset, key);
            ((NamePropertyData)Get(row, "Key")).Value = FName.FromString(asset, key);
            var dn = (TextPropertyData)Get(row, "DisplayName");
            dn.Namespace = new FString("BusRoute"); dn.Value = new FString("Mod_" + key); dn.CultureInvariantString = new FString(name);
            ((FloatPropertyData)Get(row, "PaymentMultiplier")).Value = (float?)jr["payment"] ?? 1f;
            var arr = (ArrayPropertyData)Get(row, "BusStops");
            var proto = arr.Value[0];
            arr.Value = stops.Select(n => { var o = (ObjectPropertyData)proto.Clone(); o.Value = new FPackageIndex(n); return (PropertyData)o; }).ToArray();
            foreach (var n in stops.Distinct())
                if (!sys.CreateBeforeSerializationDependencies.Any(d => d.Index == n))
                    sys.CreateBeforeSerializationDependencies.Add(new FPackageIndex(n));

            int at = routes.FindIndex(r => ((NamePropertyData)Get(r, "Key")).Value.ToString() == key);
            if (at >= 0) routes[at] = row; else routes.Add(row);
            Console.WriteLine($"  route {key} '{name}': {stops.Count} stops (#{string.Join(", #", stops)})" + (at >= 0 ? " (replaced)" : ""));
            added++;
        }
        // 27 Dec 2026: "stop_names" {vanilla stop actor: shown name}. Inline text shows as a missing entry on a stop, so the name
        // is a StringTable reference into ModLabels (clone_bp_actors adds the entry), imported or the table is never loaded.
        foreach (var kv in (JObject?)cfg["stop_names"] ?? new JObject())
        {
            const string Pkg = "/Game/DataAsset/StringTables/ModLabels";
            var stop = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == kv.Key);
            var texts = (stop?.Data.FirstOrDefault(p => p.Name.ToString() == "BusStopName") as StructPropertyData)?.Value.OfType<ArrayPropertyData>().FirstOrDefault();
            if (texts == null || texts.Value.Length == 0 || texts.Value[0] is not TextPropertyData txt || txt.HistoryType != TextHistoryType.StringTableEntry)
            { Console.Error.WriteLine($"  stop_names: {kv.Key} has no StringTable BusStopName"); bad++; continue; }
            FindOrAddImport(asset, "ModLabels", FindOrAddImport(asset, Pkg, 0, "/Script/CoreUObject", "Package"), "/Script/Engine", "StringTable");
            EnsureName(asset, Pkg + ".ModLabels");
            txt.TableId = FName.FromString(asset, Pkg + ".ModLabels");
            txt.Value = new FString(string.Concat(((string)kv.Value!).Select(c => char.IsLetterOrDigit(c) ? c : '_')));   // = clone_bp_actors._label_key
            texts.Value = new PropertyData[] { txt };
            Console.WriteLine($"  stop {kv.Key} shown as '{(string)kv.Value!}'");
        }
        if (bad > 0) { Console.Error.WriteLine($"  add-bus-routes: {bad} problem(s), nothing written"); return 1; }
        routesProp.Value = routes.ToArray();
        Console.WriteLine($"  MTBusSystem #{sysNum}: {routes.Count} routes ({added} from {Path.GetFileName(f["routes"])})");
        asset.Write(f.GetValueOrDefault("output", f["cell"]));
        return 0;
    }

    /// <summary>
    /// add-traffic-groups --cell M --mappings U --json mangalia_lights.json [--output O]
    /// 0.7.21 traffic lights (23 Dec 2026, Mangalia probe). Per JSON group: clones a vanilla MTTrafficLightGroup
    /// ("template", by export name) and its Root into the persistent level, then rewrites Approaches (Road = export by
    /// name, Lane, Approach/StopLine/Exit, bNorthSouth, Signals) and SignalBindings. "lights" are world positions of
    /// TrafficLightModular_C poles already cloned into the persistent level (clone_bp_actors, bp_registry TrafficLight):
    /// each is matched to the nearest pole within 3 m and referenced by soft path
    /// /Game/Maps/Jeju/Jeju_World.Jeju_World:PersistentLevel.<pole>. Runs after road_nav (road exports are final).
    /// Any unresolved road or pole fails the run with nothing written.
    /// </summary>
    private static int AddTrafficGroups(string[] args)
    {
        var f = ParseFlags(args);
        string cellPath = f["cell"];
        var asset = new UAsset(cellPath, EngineVer, LoadMappings(f["mappings"]));
        var cfg = JObject.Parse(File.ReadAllText(f["json"]));
        string Name(int i) => asset.Exports[i - 1].ObjectName.ToString();
        var byName = new Dictionary<string, int>();
        for (int i = 0; i < asset.Exports.Count; i++) byName.TryAdd(asset.Exports[i].ObjectName.ToString(), i + 1);
        int lvl = byName.GetValueOrDefault("PersistentLevel");
        if (lvl == 0) { Console.Error.WriteLine("  add-traffic-groups: no PersistentLevel"); return 1; }
        PropertyData? Prop(NormalExport e, string n) => e.Data.FirstOrDefault(p => p.Name.ToString() == n);
        // persistent-level poles, located by their Root: the BP actor itself reads back raw (its class is not in the
        // mappings without a preload), its native Root SceneComponent parses
        var poleActors = new HashSet<int>();
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i].OuterIndex.Index == lvl && asset.Exports[i].GetExportClassType()?.Value?.Value == "TrafficLightModular_C")
                poleActors.Add(i + 1);
        var poles = new List<(int idx, FVector loc)>();
        for (int i = 0; i < asset.Exports.Count; i++)
            if (poleActors.Contains(asset.Exports[i].OuterIndex.Index) && asset.Exports[i] is NormalExport r0 && r0.ObjectName.ToString() == "Root"
                && Prop(r0, "RelativeLocation") is StructPropertyData sl && sl.Value.OfType<VectorPropertyData>().FirstOrDefault()?.Value is FVector v)
                poles.Add((asset.Exports[i].OuterIndex.Index, v));
        Console.WriteLine($"  {poles.Count} TrafficLightModular_C pole(s) in the persistent level");
        PropertyData Deep(PropertyData p)
        {
            var c = (PropertyData)p.Clone();
            if (c is StructPropertyData s2) s2.Value = s2.Value.Select(Deep).ToList();
            else if (c is ArrayPropertyData a2 && a2.Value != null) a2.Value = a2.Value.Select(Deep).ToArray();
            return c;
        }
        FVector Vec(JToken t) => new FVector((double)t[0]!, (double)t[1]!, (double)t[2]!);
        void SetVec(StructPropertyData s, FVector v) => s.Value.OfType<VectorPropertyData>().First().Value = v;
        const string Pkg = "/Game/Maps/Jeju/Jeju_World", Asset = "Jeju_World";
        EnsureName(asset, Pkg); EnsureName(asset, Asset);

        int bad = 0, made = 0;
        foreach (var jg in (JArray)cfg["groups"]!)
        {
            string label = (string)jg["label"]!;
            if (byName.ContainsKey(label)) { Console.Error.WriteLine($"  group {label}: already in the map"); bad++; continue; }
            if (!byName.TryGetValue((string)jg["template"]!, out int tplIdx) || asset.Exports[tplIdx - 1] is not NormalExport tpl)
            { Console.Error.WriteLine($"  group {label}: template {jg["template"]} not found / not typed"); bad++; continue; }
            int tplRoot = ((ObjectPropertyData)Prop(tpl, "RootComponent")!).Value.Index;
            // lights -> pole exports
            var light = new List<int>();
            foreach (var jl in (JArray)jg["lights"]!)
            {
                var w = Vec(jl);
                var hit = poles.Select(p => (p.idx, d: Math.Sqrt(Math.Pow(p.loc.X - w.X, 2) + Math.Pow(p.loc.Y - w.Y, 2))))
                               .OrderBy(p => p.d).FirstOrDefault();
                if (hit.idx == 0 || hit.d > 300) { Console.Error.WriteLine($"  group {label}: no TrafficLightModular_C within 3 m of {w.X:F0},{w.Y:F0} (nearest {hit.d:F0} cm)"); bad++; light.Add(0); continue; }
                light.Add(hit.idx);
            }
            if (light.Contains(0)) continue;
            PropertyData Soft(PropertyData proto, int pole)
            {
                var o = (SoftObjectPropertyData)proto.Clone();
                o.Value = new FSoftObjectPath(FName.FromString(asset, Pkg), FName.FromString(asset, Asset), new FString("PersistentLevel." + Name(pole)));
                return o;
            }
            var apArr = (ArrayPropertyData)Deep(Prop(tpl, "Approaches")!);
            var apProto = (StructPropertyData)apArr.Value[0];
            var softProto = ((ArrayPropertyData)apProto.Value.First(p => p.Name.ToString() == "Signals")).Value[0];
            var roads = new List<int>();
            var aps = new List<PropertyData>();
            foreach (var ja in (JArray)jg["approaches"]!)
            {
                if (!byName.TryGetValue((string)ja["road"]!, out int road)) { Console.Error.WriteLine($"  group {label}: road {ja["road"]} not in the map"); bad++; continue; }
                roads.Add(road);
                var ap = (StructPropertyData)Deep(apProto);
                foreach (var p in ap.Value)
                    switch (p.Name.ToString())
                    {
                        case "Road": ((ObjectPropertyData)p).Value = new FPackageIndex(road); break;
                        case "Lane": ((IntPropertyData)p).Value = (int)ja["lane"]!; break;
                        case "ApproachLocation": SetVec((StructPropertyData)p, Vec(ja["approach"]!)); break;
                        case "StopLineLocation": SetVec((StructPropertyData)p, Vec(ja["stop"]!)); break;
                        case "ExitLocation": SetVec((StructPropertyData)p, Vec(ja["exit"]!)); break;
                        case "bNorthSouth": ((BoolPropertyData)p).Value = (bool)ja["north_south"]!; break;
                        case "bProtectedLeftTurn": ((BoolPropertyData)p).Value = false; break;
                        case "Signals": ((ArrayPropertyData)p).Value = ((JArray)ja["signals"]!).Select(s => Soft(softProto, light[(int)s!])).ToArray(); break;
                    }
                aps.Add(ap);
            }
            apArr.Value = aps.ToArray();
            var bArr = (ArrayPropertyData)Deep(Prop(tpl, "SignalBindings")!);
            var bProto = (StructPropertyData)bArr.Value[0];
            bArr.Value = ((JArray)jg["bindings"]!).Select(jb =>
            {
                var b = (StructPropertyData)Deep(bProto);
                foreach (var p in b.Value)
                    switch (p.Name.ToString())
                    {
                        case "Signal": ((SoftObjectPropertyData)p).Value = ((SoftObjectPropertyData)Soft(p, light[(int)jb["light"]!])).Value; break;
                        case "ComponentName": EnsureName(asset, (string)jb["component"]!); ((NamePropertyData)p).Value = FName.FromString(asset, (string)jb["component"]!); break;
                        case "ApproachIndex": ((IntPropertyData)p).Value = (int)jb["approach"]!; break;
                        case "LeftTurnApproachIndex": ((IntPropertyData)p).Value = (int?)jb["left"] ?? -1; break;
                    }
                return (PropertyData)b;
            }).ToArray();
            if (bad > 0) continue;

            // clone actor + Root, both appended
            var g = (NormalExport)CloneExport(tpl, asset);
            var r = (NormalExport)CloneExport(asset.Exports[tplRoot - 1], asset);
            int gi = asset.Exports.Count + 1, ri = gi + 1;
            EnsureName(asset, label);
            g.ObjectName = FName.FromString(asset, label);
            g.Extras = MakeActorExtras(label);
            g.Data = g.Data.Select(p => p.Name.ToString() switch
            {
                "Approaches" => apArr,
                "SignalBindings" => bArr,
                _ => p,
            }).ToList();
            ((ObjectPropertyData)Prop(g, "RootComponent")!).Value = new FPackageIndex(ri);
            if (Prop(g, "Tags") is ArrayPropertyData tags && tags.Value.Length > 0)
            {
                EnsureName(asset, label + ".Group");
                ((NamePropertyData)tags.Value[0]).Value = FName.FromString(asset, label + ".Group");
            }
            g.CreateBeforeSerializationDependencies = roads.Distinct().Select(n => new FPackageIndex(n)).Append(new FPackageIndex(ri)).ToList();
            r.OuterIndex = new FPackageIndex(gi);
            r.CreateBeforeCreateDependencies = new List<FPackageIndex> { new FPackageIndex(gi) };
            SetVec((StructPropertyData)Prop(r, "RelativeLocation")!, Vec(jg["root"]!));
            asset.Exports.Add(g); asset.Exports.Add(r);
            asset.DependsMap?.Add(Array.Empty<int>()); asset.DependsMap?.Add(Array.Empty<int>());
            if (AppendActorSlotInLevel(asset, cellPath, gi) < 0) { Console.Error.WriteLine($"  group {label}: actor list not patched"); return 1; }
            var lv = asset.Exports[lvl - 1];
            if (!lv.CreateBeforeSerializationDependencies.Any(d => d.Index == gi)) lv.CreateBeforeSerializationDependencies.Add(new FPackageIndex(gi));
            byName[label] = gi;
            Console.WriteLine($"  group {label} #{gi} (root #{ri}) from {tpl.ObjectName}: {aps.Count} approaches, {bArr.Value.Length} bindings, " +
                              $"poles #{string.Join(", #", light)}");
            made++;
        }
        if (bad > 0) { Console.Error.WriteLine($"  add-traffic-groups: {bad} problem(s), nothing written"); return 1; }
        asset.Write(f.GetValueOrDefault("output", cellPath));
        Console.WriteLine($"  add-traffic-groups: {made} group(s) written");
        return 0;
    }

    /// false only when the mappings know the class and it has no such property (unknown class: true, as before)
    private static bool ClassMayHave(UAsset a, string? cls, string prop)
    {
        if (a.Mappings == null || cls == null) return true;
        try { var all = a.Mappings.GetAllProperties(cls, null, a).ToList(); return all.Count == 0 || all.Any(q => q.Name == prop); }
        catch { return true; }
    }

    // SET-SPAWN-SETTING (23 Dec 2026): MinCount/MaxCount of rows of MTAIVehicleSpawnSystem.SpawnSettings, found by
    // SettingKey (e.g. the tow-job caps, dc_work/metropolis/wrecker/WRECKER_CAP.md). A missing key writes nothing.
    //     set-spawn-setting --cell M --mappings U --output O --class MTAIVehicleSpawnSystem --row Tow:9:18 [--row ...]
    private static int SetSpawnSetting(string[] args)
    {
        // --row repeats, which ParseFlags would collapse to the last one
        var rows = new List<(string key, int min, int max)>();
        var rest = new List<string>();
        for (int i = 0; i < args.Length; i++)
        {
            if (args[i] == "--row" && i + 1 < args.Length)
            {
                var parts = args[++i].Split(':');
                if (parts.Length != 3) throw new ArgumentException($"--row {args[i]}: want <SettingKey>:<MinCount>:<MaxCount>");
                rows.Add((parts[0], int.Parse(parts[1]), int.Parse(parts[2])));
            }
            else rest.Add(args[i]);
        }
        var f = ParseFlags(rest.ToArray());
        if (f.Keys.FirstOrDefault(k => k.Contains('=')) is string bad)
            throw new ArgumentException($"--{bad}: write '--flag value', not '--flag=value'");
        if (rows.Count == 0) { Console.Error.WriteLine("  need at least one --row <SettingKey>:<Min>:<Max>"); return 1; }
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        string cls = f.GetValueOrDefault("class", "MTAIVehicleSpawnSystem");
        var ne = asset.Exports.OfType<NormalExport>().Where(e => e.GetExportClassType()?.Value?.Value == cls).ToList();
        if (ne.Count != 1) { Console.Error.WriteLine($"  want exactly one NormalExport of class '{cls}', found {ne.Count}"); return 1; }
        var arr = ne[0].Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "SpawnSettings");
        if (arr?.Value == null) { Console.Error.WriteLine($"  {ne[0].ObjectName} has no SpawnSettings"); return 1; }
        var byKey = new Dictionary<string, StructPropertyData>();
        foreach (var st in arr.Value.OfType<StructPropertyData>())
            if (st.Value.OfType<NamePropertyData>().FirstOrDefault(p => p.Name.ToString() == "SettingKey") is NamePropertyData k)
                byKey[k.Value.ToString()] = st;
        var missing = rows.Where(r => !byKey.ContainsKey(r.key)).Select(r => r.key).ToList();
        if (missing.Count > 0)
        {
            Console.Error.WriteLine($"  SettingKey not found: {string.Join(", ", missing)} (have: {string.Join(", ", byKey.Keys)}); nothing written");
            return 1;
        }
        foreach (var (key, min, max) in rows)
        {
            var st = byKey[key];
            IntPropertyData Get(string n) => st.Value.OfType<IntPropertyData>().FirstOrDefault(p => p.Name.ToString() == n)
                ?? throw new InvalidOperationException($"{key}: no {n} int (row default not serialized?)");
            var mn = Get("MinCount"); var mx = Get("MaxCount");
            Console.WriteLine($"  {key}: Min {mn.Value} -> {min}, Max {mx.Value} -> {max}");
            mn.Value = min; mx.Value = max;
        }
        asset.Write(f.GetValueOrDefault("output", f["cell"]));
        return 0;
    }

    private static int SetExportProp(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        string cls = f["class"], prop = f["prop"];
        int changed = 0;
        foreach (var ex in asset.Exports)
        {
            if (ex.GetExportClassType()?.Value?.Value != cls) continue;
            if (ex is not NormalExport ne) continue;
            EnsureName(asset, prop);
            PropertyData? existing = null;
            foreach (var p in ne.Data)
                if (p.Name.ToString() == prop) { existing = p; break; }

            if (f.TryGetValue("bool", out var bv))
            {
                bool val = bv == "1" || bv.Equals("true", StringComparison.OrdinalIgnoreCase);
                if (existing is BoolPropertyData bp) bp.Value = val;
                else ne.Data.Add(new BoolPropertyData(FName.FromString(asset, prop)) { Value = val });
            }
            else if (f.TryGetValue("float", out var fv))
            {
                float val = float.Parse(fv);
                if (existing is FloatPropertyData fp) fp.Value = val;
                else ne.Data.Add(new FloatPropertyData(FName.FromString(asset, prop)) { Value = val });
            }
            else if (f.TryGetValue("int", out var iv))
            {
                int val = int.Parse(iv);
                if (existing is IntPropertyData ip) ip.Value = val;
                else ne.Data.Add(new IntPropertyData(FName.FromString(asset, prop)) { Value = val });
            }
            else { Console.Error.WriteLine("  need one of --bool/--float/--int"); return 1; }

            Console.WriteLine($"  {ex.ObjectName}.{prop} set "
                              + (existing == null ? "(property was absent — added)" : "(overwrote existing)"));
            changed++;
        }
        if (changed == 0) { Console.Error.WriteLine($"  no export of class '{cls}' found"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["cell"]));
        return 0;
    }

    // Take a component out of a blueprint by dropping its SCS node whose
// template's PartSlot matches, hitting every node list (RootNodes, AllNodes,
// ChildNodes). The template stays in the package unreferenced, so no export
// index shifts; the component is simply never constructed.
//
//     remove-scs-by-slot --uasset Longhorn_Semi.uasset --output ...
//                        --slot Utility0
//
// Same shape as remove-scs-node, but the lookup is by the slot the template
// declares. Vanilla Longhorn_Semi stores its two utility slots under SCS var
// names "MTVehicleUtilitySlot" (Utility0) and "MTVehicleUtilitySlot1" (Utility1),
// names the catalog cannot predict from slot ids alone -- so a slot-based lookup
// is the right level of abstraction. Used by vehicle_mod/build.py to reclaim
// BP-owned slots before adding its own.
private static int RemoveScsBySlot(string[] args)
{
    var f = ParseFlags(args);
    var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
    string slot = f["slot"];
    if (!slot.Contains("::")) slot = "EMTVehiclePartSlot::" + slot;

    int nodeIdx = 0;
    foreach (var ne in asset.Exports.OfType<NormalExport>())
    {
        if (!ne.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal)) continue;
        var tplRef = ne.Data.OfType<ObjectPropertyData>()
            .FirstOrDefault(p => p.Name.ToString() == "ComponentTemplate");
        if (tplRef == null || tplRef.Value.Index <= 0 || tplRef.Value.Index - 1 >= asset.Exports.Count) continue;
        if (asset.Exports[tplRef.Value.Index - 1] is not NormalExport tplNe) continue;
        var ps = tplNe.Data.OfType<EnumPropertyData>()
            .FirstOrDefault(p => p.Name.ToString() == "PartSlot");
        if (ps == null) continue;
        // The cooked BP stores the slot's enum value as a BARE FName ("Utility0"),
        // while freshly-written ones have it qualified ("EMTVehiclePartSlot::Utility0").
        // Match either form.
        string psName = ps.Value?.Value?.Value ?? "";
        string slotBare = slot.Contains("::") ? slot.Substring(slot.IndexOf("::") + 2) : slot;
        if (psName != slot && psName != slotBare) continue;
        nodeIdx = asset.Exports.IndexOf(ne) + 1;
        break;
    }
    if (nodeIdx == 0) { Console.Error.WriteLine($"  no SCS node for slot '{slot}'"); return 1; }

    int removed = 0;
    foreach (var ex in asset.Exports.OfType<NormalExport>())
        foreach (var p in ex.Data)
            if (p is ArrayPropertyData ap && p.Name.ToString() is "RootNodes" or "AllNodes" or "ChildNodes")
            {
                var before = ap.Value ?? Array.Empty<PropertyData>();
                var keep = before.Where(x => !(x is ObjectPropertyData op && op.Value.Index == nodeIdx)).ToArray();
                removed += before.Length - keep.Length;
                ap.Value = keep;
            }
    if (removed == 0) { Console.Error.WriteLine($"  '{slot}' is listed in no node array - nothing to remove"); return 1; }
    asset.Write(f.GetValueOrDefault("output", f["uasset"]));
    Console.WriteLine($"  {slot}: SCS node {nodeIdx} dropped from {removed} node list(s)");
    return 0;
}


// Take a component out of a blueprint by dropping its SCS node from every
    // node list (RootNodes, AllNodes, a parent's ChildNodes). The node and its
    // template stay in the package unreferenced, so no export index shifts;
    // the component is simply never constructed.
    //
    //     remove-scs-node --uasset Crany.uasset --output ... --name MTCrane
    //
    // Written for Crany: its winch spawns on Boom4 but never reels, and the one
    // component no working winch vehicle carries is MTCraneComponent.
    private static int RemoveScsNode(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string name = f["name"];
        int nodeIdx = 0;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (asset.Exports[i] is not NormalExport ne) continue;
            if (!ne.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal)) continue;
            if (ne.Data.Any(p => p.Name.ToString() == "InternalVariableName"
                                 && p is NamePropertyData np && np.Value.ToString() == name))
            { nodeIdx = i + 1; break; }
        }
        if (nodeIdx == 0) { Console.Error.WriteLine($"  no SCS node named '{name}'"); return 1; }

        int removed = 0;
        foreach (var ex in asset.Exports.OfType<NormalExport>())
            foreach (var p in ex.Data)
                if (p is ArrayPropertyData ap && p.Name.ToString() is "RootNodes" or "AllNodes" or "ChildNodes")
                {
                    var before = ap.Value ?? Array.Empty<PropertyData>();
                    var keep = before.Where(x => !(x is ObjectPropertyData op && op.Value.Index == nodeIdx)).ToArray();
                    removed += before.Length - keep.Length;
                    ap.Value = keep;
                }
        if (removed == 0) { Console.Error.WriteLine($"  '{name}' is listed in no node array - nothing to remove"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name}: SCS node {nodeIdx} dropped from {removed} node list(s)");
        return 0;
    }

    // Copy a tuned MTConstraintComponent from another vehicle and aim it at this
    // one's parts.
    //
    //     vehicle-crane-joint --uasset Crany.uasset --output ... --donor GolimaRotator.uasset
    //         --donor-component Constraint_Crane1 --name Constraint_Top
    //         --component1 CraneTop --component2 Mesh --loc -221.6,0,187.2 --rot 90,0,0
    //         [--drop CollisionLocks,DisableCollisionComponentNames]
    //         [--bool bPTOHydraulic=0] [--float AngularMaxForce=120000,ConstraintInstance.ProfileInstance.TwistLimit.TwistLimitDegrees=180]
    //         [--vec2 LimitLinearRange=0:500] [--names DisableCollisionComponentNames=Boom1:Boom2]   (see ApplyPathEdits)
    //
    // --rot is pitch,yaw,roll. vehicle-constraint builds a joint from scratch and
    // leaves out the frame, the limits and the hydraulic strengths -- everything
    // that decides whether it holds a load. GolimaRotator's joints are tuned and
    // work, so they are copied field for field and only re-aimed. The donor's own
    // part names (CollisionLocks, DisableCollisionComponentNames) point at parts
    // this vehicle does not have: drop them. --float takes dotted paths into
    // structs; a leaf left at its default is simply absent, so it is added.
    private static int VehicleCraneJoint(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, mappings);
        var donor = new UAsset(f["donor"], EngineVer, mappings);
        string varName = f["name"], n1 = f["component1"], n2 = f["component2"];
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        if (asset.Exports.Any(e => e.ObjectName.ToString() == varName + "_GEN_VARIABLE"))
        { Console.WriteLine($"  {varName} already present"); return 0; }
        var src = donor.Exports.OfType<NormalExport>()
            .FirstOrDefault(e => e.ObjectName.ToString() == f["donor-component"] + "_GEN_VARIABLE");
        if (src == null) { Console.Error.WriteLine($"  donor has no {f["donor-component"]}_GEN_VARIABLE"); return 1; }

        NormalExport? scs = null, sampleNode = null, shell = null;
        foreach (var e in asset.Exports.OfType<NormalExport>())
        {
            string n = e.ObjectName.ToString();
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = e;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= e;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) shell ??= e;
        }
        if (scs == null || sampleNode == null || shell == null)
        { Console.Error.WriteLine("  no SCS / node / template shell to model on"); return 1; }

        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTConstraintComponent", pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTConstraintComponent", pkg, "/Script/MotorTown", "MTConstraintComponent");
        foreach (var nm in new[] { varName, varName + "_GEN_VARIABLE", "SCS_Node_" + varName, n1, n2 })
            EnsureName(asset, nm);

        var data = src.Data.Select(p => { var c = DeepCloneProp(p); RebindNames(c, asset); return c; }).ToList();
        data.RemoveAll(p => p.Name.ToString() is "RelativeLocation" or "RelativeRotation");

        foreach (var (prop, comp) in new[] { ("ComponentName1", n1), ("ComponentName2", n2) })
        {
            var np = data.OfType<StructPropertyData>().FirstOrDefault(x => x.Name.ToString() == prop)
                         ?.Value?.OfType<NamePropertyData>().FirstOrDefault();
            if (np == null) { Console.Error.WriteLine($"  donor joint has no {prop}"); return 1; }
            np.Value = FName.FromString(asset, comp);
        }

        if (ApplyPathEdits(asset, data, f) is string err) { Console.Error.WriteLine("  " + err); return 1; }

        var tpl = (NormalExport)CloneExport(shell, asset);
        tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.Data = data;
        tpl.Extras = src.Extras != null ? (byte[])src.Extras.Clone() : new byte[4];
        double[] V3(string key) => f[key].Split(',').Select(x => double.Parse(x, ic)).ToArray();
        var loc = V3("loc");
        var rot = V3("rot");
        AddTransform(asset, tpl, loc[0], loc[1], loc[2], rot[0], rot[1], rot[2], 1, 1, 1);
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        // A root node, like GolimaRotator's joints: no parent, so the frame is in
        // vehicle space whatever the sample node happened to hang off.
        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
        node.Data = sampleNode.Data
            .Where(p => p.Name.ToString() is not ("ParentComponentOrVariableName" or "bIsParentComponentNative"))
            .Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        foreach (var p in node.Data)
        {
            switch (p.Name.ToString())
            {
                case "ComponentTemplate" when p is ObjectPropertyData op: op.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when p is ObjectPropertyData cp: cp.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when p is NamePropertyData np: np.Value = FName.FromString(asset, varName); break;
                case "VariableGuid" when p is StructPropertyData gp && gp.Value != null:
                    foreach (var gg in gp.Value) if (gg is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when p is ArrayPropertyData cn: cn.Value = Array.Empty<PropertyData>(); break;
            }
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;
        int reg = 0;
        foreach (var p in scs.Data)
            if (p is ArrayPropertyData ap && p.Name.ToString() is "RootNodes" or "AllNodes")
            {
                ap.Value = (ap.Value ?? Array.Empty<PropertyData>())
                    .Append(new ObjectPropertyData(ap.Name) { Value = new FPackageIndex(nodeIdx) }).ToArray();
                reg++;
            }
        if (reg < 2) { Console.Error.WriteLine($"  registered in {reg} of 2 node arrays - refusing to write"); return 1; }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  + {varName}: {n1} <-> {n2}, from {f["donor-component"]}, at ({f["loc"]}) rot ({f["rot"]})");
        return 0;
    }

    // Turn a seat into a control panel and give it controls copied from another
    // vehicle's panel.
    //
    //     vehicle-seat-controls --uasset Crany.uasset --output ... --seat CraneSeat
    //         --donor GolimaRotator.uasset --donor-seat CraneControlPanelSeat_L
    //         --pick "Crane Turn Left>Constraint_Top>Swing Left;Top Left Winch In>>Winch In"
    //         [--seat-type ControlPanel]
    //
    // A pick is  donor control name > component override > new label > key number.
    // The component may be "Joint1+Joint2": one control driving several joints.
    // KeyMapping is resolved in native code; vanilla uses 1-6 (GolimaRotator: 1 Crane In,
    // 2 Crane Out, 3 Up, 4 Down -- in game 1 is V and 2 is F). Leave the
    // middle empty to keep the donor's component (winch controls name none) and the
    // end empty to keep its label. MTSeatComponent carries Controls whatever its
    // SeatType, but a CraneOperator seat drives MTCraneComponent -- Crany's is gone.
    // A dashboard's GaugeConfigs (EMTDashboardGaugeType -> widget, needle, range): keep the
    // listed gauges and copy others from a donor blueprint, its widget class and needle mesh
    // imported along. A gauge left in the map without a dial on the dashboard mesh draws its
    // needle at the mesh origin, so a bike with two clocks keeps exactly two entries.
    //   vehicle-gauges --uasset X --mappings M [--export Dashboard] --keep RPM
    //                  [--donor Ambi.uasset --from-donor Speed]
    private static int VehicleGauges(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, mappings);
        string want = f.GetValueOrDefault("export", "Dashboard") ?? "Dashboard";
        var comp = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == want);
        var map = comp?.Data.OfType<MapPropertyData>().FirstOrDefault(p => p.Name.ToString() == "GaugeConfigs");
        if (map == null) { Console.Error.WriteLine($"  {want} has no GaugeConfigs"); return 1; }
        string Kind(PropertyData k) { var v = (k as EnumPropertyData)?.Value?.ToString() ?? ""; return v[(v.LastIndexOf(':') + 1)..]; }
        var keep = new HashSet<string>((f.GetValueOrDefault("keep", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries));
        foreach (var kv in map.Value.ToList())
            if (!keep.Contains(Kind(kv.Key))) map.Value.Remove(kv.Key);
        if (f.TryGetValue("donor", out var dpath))
        {
            var donor = new UAsset(dpath, EngineVer, mappings);
            var dmap = donor.Exports.OfType<NormalExport>().Where(e => e.GetExportClassType()?.ToString() == "MTDashboard")
                .Select(e => e.Data.OfType<MapPropertyData>().FirstOrDefault(p => p.Name.ToString() == "GaugeConfigs"))
                .FirstOrDefault(m => m != null);
            if (dmap == null) { Console.Error.WriteLine("  donor has no MTDashboard GaugeConfigs"); return 1; }
            foreach (var g in f["from-donor"].Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                var src = dmap.Value.FirstOrDefault(kv => Kind(kv.Key) == g);
                if (src.Key == null) { Console.Error.WriteLine($"  donor has no {g} gauge"); return 1; }
                var k = DeepCloneProp(src.Key); RebindNames(k, asset);
                var v = DeepCloneProp(src.Value); RebindNames(v, asset);
                CarryObjectRefs(src.Value, v, donor, asset);
                foreach (var kv in map.Value.ToList()) if (Kind(kv.Key) == g) map.Value.Remove(kv.Key);
                map.Value.Add(k, v);
            }
        }
        // --copy-props UpperMFDWidgetClass,UpperMFDSize,MFDParams --props-from Ambi.uasset: the dash's screens from a
        // vanilla dashboard (telltale strip on slot DashboardUpperMFD, MFD on Dashboard_MFD_01), widget classes imported along
        if (f.TryGetValue("copy-props", out var cps))
        {
            var names = cps.Split(',', StringSplitOptions.RemoveEmptyEntries);
            var pd = new UAsset(f["props-from"], EngineVer, mappings);
            var pdash = pd.Exports.OfType<NormalExport>().FirstOrDefault(e => e.GetExportClassType()?.ToString() == "MTDashboard"
                && names.All(n => e.Data.Any(p => p.Name.ToString() == n)));
            if (pdash == null) { Console.Error.WriteLine($"  props-from has no MTDashboard with all of {cps}"); return 1; }
            foreach (var n in names)
            {
                var src = pdash.Data.First(p => p.Name.ToString() == n);
                var c = DeepCloneProp(src); RebindNames(c, asset); CarryObjectRefs(src, c, pd, asset);
                comp!.Data.RemoveAll(p => p.Name.ToString() == n);
                comp.Data.Add(c);
            }
        }
        // --needle-scale RPM=0.6,Speed=0.6: the needle mesh is sized per dial (Muscle_01 Niddle is 4.4 cm long at 1)
        foreach (var e in (f.GetValueOrDefault("needle-scale", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            var kv2 = e.Split('='); double sc = double.Parse(kv2[1], System.Globalization.CultureInfo.InvariantCulture);
            var val = map.Value.FirstOrDefault(kv => Kind(kv.Key) == kv2[0].Trim()).Value as StructPropertyData;
            if (val == null || !PathSet(asset, val.Value, "NiddleMeshScale", "vec", $"{sc}:{sc}:1"))
            { Console.Error.WriteLine($"  no {kv2[0]} gauge with a NiddleMeshScale"); return 1; }
        }
        // --float RPM.MaxValue=7,Speed.NiddleEndDegree=380: a gauge's range and sweep, matched to the real car
        foreach (var e in (f.GetValueOrDefault("float", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            var kv2 = e.Split('='); var dot = kv2[0].IndexOf('.');
            var val = map.Value.FirstOrDefault(kv => Kind(kv.Key) == kv2[0][..dot].Trim()).Value as StructPropertyData;
            if (val == null || !PathSet(asset, val.Value, kv2[0][(dot + 1)..].Trim(), "float", kv2[1].Trim()))
            { Console.Error.WriteLine($"  no gauge field {kv2[0]}"); return 1; }
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {want}.GaugeConfigs: " + string.Join(", ", map.Value.Keys.Select(Kind)));
        return 0;
    }

    // RebindNames clears object references (an index means something else in another package);
    // put them back by re-importing each one's package + object here. Walks src and dst in step.
    private static void CarryObjectRefs(PropertyData src, PropertyData dst, UAsset from, UAsset to)
    {
        if (src is ObjectPropertyData so && dst is ObjectPropertyData d0 && so.Value != null && so.Value.Index < 0)
        {
            var imp = from.Imports[-so.Value.Index - 1];
            var pkg = from.Imports[-imp.OuterIndex.Index - 1];
            int pi = FindOrAddImport(to, pkg.ObjectName.ToString(), 0, "/Script/CoreUObject", "Package");
            d0.Value = new FPackageIndex(FindOrAddImport(to, imp.ObjectName.ToString(), pi, imp.ClassPackage.ToString(), imp.ClassName.ToString()));
        }
        else if (src is StructPropertyData ss && dst is StructPropertyData ds && ss.Value != null && ds.Value != null)
            for (int i = 0; i < Math.Min(ss.Value.Count, ds.Value.Count); i++) CarryObjectRefs(ss.Value[i], ds.Value[i], from, to);
        else if (src is ArrayPropertyData sa && dst is ArrayPropertyData da && sa.Value != null && da.Value != null)
            for (int i = 0; i < Math.Min(sa.Value.Length, da.Value.Length); i++) CarryObjectRefs(sa.Value[i], da.Value[i], from, to);
    }

    // Copy a component (template + SCS node) from a donor vehicle blueprint, hung off the same native
    // parent as in the donor, with the donor's object references (sounds, meshes) re-imported here.
    //
    //     vehicle-donor-component --uasset X.uasset --mappings M --donor Dabo.uasset
    //         --donor-component Tailgate --name Tailgate [--mesh /Game/DC/.../SM_X_Tailgate]
    //
    // Built for pickup tailgates and van doors (6 Nov 2026): vanilla's MTVehicleDoorComponent turns its mesh
    // about the DoorHinge_* socket ON that mesh, so a door modelled in body space needs no transform.
    private static int VehicleDonorComponent(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, mappings);
        var donor = new UAsset(f["donor"], EngineVer, mappings);
        string name = f["name"], dname = f["donor-component"];
        if (asset.Exports.Any(e => e.ObjectName.ToString() == name + "_GEN_VARIABLE"))
        { Console.Error.WriteLine($"  {name} already present - refusing (build from a fresh clone)"); return 1; }
        var src = donor.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == dname + "_GEN_VARIABLE");
        if (src == null) { Console.Error.WriteLine($"  donor has no {dname}_GEN_VARIABLE"); return 1; }
        int srcIdx = donor.Exports.IndexOf(src) + 1;
        var dnode = donor.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal)
            && e.Data.Any(p => p.Name.ToString() == "ComponentTemplate" && p is ObjectPropertyData o && o.Value.Index == srcIdx));
        NormalExport? scs = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SimpleConstructionScript", StringComparison.Ordinal));
        NormalExport? sampleNode = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal));
        NormalExport? shell = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().EndsWith("_GEN_VARIABLE", StringComparison.Ordinal));
        if (dnode == null || scs == null || sampleNode == null || shell == null)
        { Console.Error.WriteLine("  donor node, or SCS / node / template shell here, missing"); return 1; }

        var ci = donor.Imports[-src.ClassIndex.Index - 1];
        var cp = donor.Imports[-ci.OuterIndex.Index - 1];
        int pkg = FindOrAddImport(asset, cp.ObjectName.ToString(), 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, ci.ObjectName.ToString(), pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__" + ci.ObjectName, pkg, cp.ObjectName.ToString(), ci.ObjectName.ToString());
        foreach (var nm in new[] { name, name + "_GEN_VARIABLE", "SCS_Node_" + name }) EnsureName(asset, nm);

        var data = new List<PropertyData>();
        foreach (var p in src.Data)
        {
            var c = DeepCloneProp(p); RebindNames(c, asset); CarryObjectRefs(p, c, donor, asset); data.Add(c);
        }
        if (f.TryGetValue("mesh", out var mesh))
        {
            int mp = FindOrAddImport(asset, mesh, 0, "/Script/CoreUObject", "Package");
            int mo = FindOrAddImport(asset, mesh[(mesh.LastIndexOf('/') + 1)..], mp, "/Script/Engine", "StaticMesh");
            var sm = data.OfType<ObjectPropertyData>().FirstOrDefault(x => x.Name.ToString() == "StaticMesh");
            if (sm == null) { Console.Error.WriteLine("  donor component has no StaticMesh to replace"); return 1; }
            sm.Value = new FPackageIndex(mo);
            data.RemoveAll(x => x.Name.ToString() == "OverrideMaterials");    // the donor mesh's slots, not ours
        }
        if (ApplyPathEdits(asset, data, f) is string err) { Console.Error.WriteLine("  " + err); return 1; }

        var tpl = (NormalExport)CloneExport(shell, asset);
        tpl.ObjectName = FName.FromString(asset, name + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.Data = data;
        tpl.Extras = src.Extras != null ? (byte[])src.Extras.Clone() : new byte[4];
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + name);
        node.Data = sampleNode.Data.Where(p => p.Name.ToString() is not ("ParentComponentOrVariableName" or "bIsParentComponentNative" or "AttachToName"))
                                   .Select(DeepCloneProp).ToList();
        foreach (var p in dnode.Data.Where(p => p.Name.ToString() is "ParentComponentOrVariableName" or "bIsParentComponentNative" or "AttachToName"))
        { var c = DeepCloneProp(p); RebindNames(c, asset); node.Data.Add(c); }
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        foreach (var p in node.Data)
            switch (p.Name.ToString())
            {
                case "ComponentTemplate" when p is ObjectPropertyData op: op.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when p is ObjectPropertyData cc: cc.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when p is NamePropertyData np: np.Value = FName.FromString(asset, name); break;
                case "VariableGuid" when p is StructPropertyData gp && gp.Value != null:
                    foreach (var gg in gp.Value) if (gg is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when p is ArrayPropertyData cn: cn.Value = Array.Empty<PropertyData>(); break;
            }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;
        // a native parent (Body): the node is a ROOT node, like the donor's; a parent node would need ChildNodes
        int reg = 0;
        foreach (var p in scs.Data)
            if (p is ArrayPropertyData ap && p.Name.ToString() is "RootNodes" or "AllNodes")
            {
                ap.Value = (ap.Value ?? Array.Empty<PropertyData>()).Append(new ObjectPropertyData(ap.Name) { Value = new FPackageIndex(nodeIdx) }).ToArray();
                reg++;
            }
        if (reg < 2) { Console.Error.WriteLine($"  registered in {reg} of 2 node arrays - refusing to write"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  + {name} ({ci.ObjectName}) from {dname}" + (mesh != null ? $", mesh {mesh}" : ""));
        return 0;
    }

    private static int VehicleSeatControls(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, mappings);
        var donor = new UAsset(f["donor"], EngineVer, mappings);
        var seat = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == f["seat"] + "_GEN_VARIABLE");
        var dseat = donor.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == f["donor-seat"] + "_GEN_VARIABLE");
        if (seat == null || dseat == null) { Console.Error.WriteLine("  seat or donor seat not found"); return 1; }
        var dcontrols = dseat.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Controls");
        if (dcontrols?.Value == null) { Console.Error.WriteLine("  donor seat has no Controls"); return 1; }

        // 0.7.21 moved most control names into /Game/DataAsset/StringTables/Vehicle: "Crane Turn Left" is now the key
        // ControlPanelCraneTurnLeft. A pick matches the old English label or the key, spaces and case ignored.
        string Label(StructPropertyData c)
        {
            var t = c.Value?.OfType<TextPropertyData>().FirstOrDefault(t => t.Name.ToString() == "ControlName");
            return t?.CultureInvariantString?.Value ?? t?.Value?.Value ?? "";
        }
        static string Norm(string x) => new string(x.Where(char.IsLetterOrDigit).ToArray()).ToLowerInvariant();
        bool Matches(StructPropertyData c, string from)
        {
            string l = Label(c), n = Norm(l), w = Norm(from);
            return l == from || n == w || n == "controlpanel" + w;
        }
        var picked = new List<PropertyData>();
        foreach (var pick in f["pick"].Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            var parts = pick.Split('>');
            string from = parts[0].Trim();
            string comp = parts.Length > 1 ? parts[1].Trim() : "";
            string label = parts.Length > 2 ? parts[2].Trim() : "";
            string key = parts.Length > 3 ? parts[3].Trim() : "";
            // 5th field "door+" / "door-" (23 Nov 2026, Boater Town door panels): the control becomes ControlType Door
            // driving the MTVehicleDoorComponent named in field 2 with DoorControl +1 / -1 -- vanilla Brutus_FireEngine's
            // water-cannon controls (doors driven from a panel), whose labels are string-table texts the picker cannot match
            string door = parts.Length > 4 ? parts[4].Trim() : "";
            var srcCtl = dcontrols.Value.OfType<StructPropertyData>().FirstOrDefault(c => Matches(c, from));
            if (srcCtl == null)
            {
                Console.Error.WriteLine($"  donor seat has no control '{from}' (has: "
                    + string.Join(", ", dcontrols.Value.OfType<StructPropertyData>().Select(Label)) + ")");
                return 1;
            }
            var c = (StructPropertyData)DeepCloneProp(srcCtl);
            RebindNames(c, asset);
            if (comp.Length > 0)
            {
                // "A+B": A is the control's joint and B rides along in ComponentNames -- how
                // GolimaRotator's outrigger controls move two or three joints with one key.
                var comps = comp.Split('+', StringSplitOptions.RemoveEmptyEntries).Select(x => x.Trim()).ToArray();
                var np = c.Value.OfType<NamePropertyData>().FirstOrDefault(x => x.Name.ToString() == "ComponentName");
                if (np == null) { Console.Error.WriteLine($"  control '{from}' has no ComponentName"); return 1; }
                EnsureName(asset, comps[0]);
                np.Value = FName.FromString(asset, comps[0]);
                if (comps.Length > 1)
                {
                    var names = c.Value.OfType<ArrayPropertyData>().FirstOrDefault(x => x.Name.ToString() == "ComponentNames");
                    if (names == null) { Console.Error.WriteLine($"  control '{from}' has no ComponentNames"); return 1; }
                    names.Value = comps.Skip(1).Select(n =>
                    {
                        EnsureName(asset, n);
                        return (PropertyData)new NamePropertyData(names.Name) { Value = FName.FromString(asset, n) };
                    }).ToArray();
                }
            }
            if (label.Length > 0)
            {
                var tx = c.Value.OfType<TextPropertyData>().First(t => t.Name.ToString() == "ControlName");
                tx.CultureInvariantString = new FString(label);
                if (tx.HistoryType == TextHistoryType.StringTableEntry)   // 0.7.21 donor: our own label, not the table's
                {
                    tx.HistoryType = TextHistoryType.Base;
                    tx.TableId = null;
                    tx.Namespace = new FString("");
                    tx.Value = new FString("MT_" + Norm(label));
                }
            }
            if (key.Length > 0)
            {
                int kv = int.Parse(key);
                if (c.Value.OfType<IntPropertyData>().FirstOrDefault(x => x.Name.ToString() == "KeyMapping") is IntPropertyData ip) ip.Value = kv;
                else { EnsureName(asset, "KeyMapping"); c.Value.Add(new IntPropertyData(FName.FromString(asset, "KeyMapping")) { Value = kv }); }
            }
            if (door.Length > 0)
            {
                if (door is not ("door+" or "door-")) { Console.Error.WriteLine($"  pick '{pick}': 5th field must be door+ or door-"); return 1; }
                var ct = c.Value.OfType<EnumPropertyData>().FirstOrDefault(x => x.Name.ToString() == "ControlType");
                if (ct == null) { Console.Error.WriteLine($"  control '{from}' has no ControlType to turn into Door"); return 1; }
                string cur = ct.Value?.ToString() ?? "";
                string val = cur.Contains("::") ? cur[..(cur.IndexOf("::") + 2)] + "Door" : "Door";
                EnsureName(asset, val);
                ct.Value = FName.FromString(asset, val);
                float dv = door == "door+" ? 1f : -1f;
                if (c.Value.OfType<FloatPropertyData>().FirstOrDefault(x => x.Name.ToString() == "DoorControl") is FloatPropertyData fp) fp.Value = dv;
                else { EnsureName(asset, "DoorControl"); c.Value.Add(new FloatPropertyData(FName.FromString(asset, "DoorControl")) { Value = dv }); }
            }
            picked.Add(c);
        }
        var controls = (ArrayPropertyData)DeepCloneProp(dcontrols);
        RebindNames(controls, asset);
        controls.Value = picked.ToArray();
        seat.Data.RemoveAll(p => p.Name.ToString() == "Controls");
        seat.Data.Add(controls);

        string want = f.GetValueOrDefault("seat-type", "ControlPanel") ?? "ControlPanel";
        // "keep": the seat stays what it is (a cab passenger seat reached by seat switching, as vanilla
        // Brutus_FireEngine's PassengerSeat2 carries its cannon Controls); a ControlPanel needs a walk-up interaction
        if (want == "keep") { }
        else if (seat.Data.OfType<EnumPropertyData>().FirstOrDefault(p => p.Name.ToString() == "SeatType") is EnumPropertyData st)
        {
            string cur = st.Value?.ToString() ?? "";
            string val = cur.Contains("::") ? cur[..(cur.IndexOf("::") + 2)] + want : want;
            EnsureName(asset, val);
            st.Value = FName.FromString(asset, val);
        }
        else
        {
            // A seat left at the default type stores no SeatType at all -- Atlas_6x2_Garbage's
            // rear standing seats. Take the property's shape from the donor seat, then set it.
            var dst = dseat.Data.OfType<EnumPropertyData>().FirstOrDefault(p => p.Name.ToString() == "SeatType");
            if (dst == null) { Console.Error.WriteLine("  neither seat has a SeatType to copy"); return 1; }
            var st2 = (EnumPropertyData)DeepCloneProp(dst);
            RebindNames(st2, asset);
            string cur2 = st2.Value?.ToString() ?? "";
            string val2 = cur2.Contains("::") ? cur2[..(cur2.IndexOf("::") + 2)] + want : want;
            EnsureName(asset, val2);
            st2.Value = FName.FromString(asset, val2);
            seat.Data.Add(st2);
        }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {f["seat"]}: SeatType {want}, {picked.Count} control(s): "
                          + string.Join(", ", picked.OfType<StructPropertyData>().Select(Label)));
        return 0;
    }

    // Edit properties on one component template of a blueprint, by dotted path.
    //
    //     set-component-props --uasset Crany.uasset --output ... --component Boom1
    //         [--float BodyInstance.MassInKgOverride=1200] [--bool BodyInstance.bOverrideMass=1]
    //         [--vec2 Path=x:y] [--rotator Path=pitch:yaw:roll] [--names Path=a:b:c] [--drop Path]
    //
    // Written for Crany's booms, which carry no mass override: once a joint makes
    // them simulate, their mass comes from their collision volume, and hydraulics
    // borrowed from GolimaRotator (tuned for 1000-1500 kg pieces) cannot lift that.
    // A component's collision, channel by channel (12 Nov 2026, Boater Town). The boats' physics hull must not block the
    // player (its dozen coarse hulls would wall off every room) while it still blocks vehicles and cargo; the detailed walk
    // mesh must block the player and wheel rays but take no part in the simulation (QueryOnly: no contact pairs when two
    // boats touch). Neither is a named profile, so: profile Custom, the object type, CollisionEnabled, and every listed
    // channel's response. A BodyInstance without a CollisionResponses struct gets one cloned from --like <export>.
    //   set-collision --export Mesh --like CargoSpace_GEN_VARIABLE --enabled QueryAndPhysics --object-type ECC_Vehicle
    //                 --responses "Pawn=Ignore,WorldStatic=Block,..."
    private static int SetCollision(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        NormalExport? Find(string n) => asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == n);
        var comp = Find(f["export"]);
        if (comp == null) { Console.Error.WriteLine($"  no export {f["export"]}"); return 1; }
        StructPropertyData? BI(NormalExport e) => e.Data.FirstOrDefault(x => x.Name.ToString() == "BodyInstance") as StructPropertyData;
        var bi = BI(comp);
        var like = f.TryGetValue("like", out var ln) ? Find(ln) : null;
        if (bi == null)
        {
            var lb = like != null ? BI(like) : null;
            if (lb == null) { Console.Error.WriteLine("  no BodyInstance on the export, and no --like export carrying one"); return 1; }
            bi = (StructPropertyData)DeepCloneProp(lb); comp.Data.Add(bi);
        }
        bi.Value ??= new List<PropertyData>();
        string Swap(string cur, string leaf) => cur.Contains("::") ? cur[..(cur.LastIndexOf("::") + 2)] + leaf : leaf;
        void SetEnum(string prop, string enumType, string leaf)
        {
            var e = bi!.Value.FirstOrDefault(x => x.Name.ToString() == prop) as EnumPropertyData;
            if (e == null)
            {
                EnsureName(asset, prop); EnsureName(asset, enumType);
                e = new EnumPropertyData(FName.FromString(asset, prop)) { EnumType = FName.FromString(asset, enumType) };
                bi.Value.Insert(0, e);
            }
            var nv = e.Value == null ? enumType + "::" + leaf : Swap(e.Value.ToString(), leaf);
            EnsureName(asset, nv); e.Value = FName.FromString(asset, nv);
        }
        if (f.TryGetValue("enabled", out var en)) SetEnum("CollisionEnabled", "ECollisionEnabled", en);
        if (f.TryGetValue("object-type", out var ot)) SetEnum("ObjectType", "ECollisionChannel", ot);
        EnsureName(asset, "CollisionProfileName"); EnsureName(asset, "Custom");
        bi.Value.RemoveAll(x => x.Name.ToString() == "CollisionProfileName");
        bi.Value.Add(new NamePropertyData(FName.FromString(asset, "CollisionProfileName")) { Value = FName.FromString(asset, f.GetValueOrDefault("profile", "Custom")) });
        if (f.TryGetValue("responses", out var rs))
        {
            var cr = bi.Value.FirstOrDefault(x => x.Name.ToString() == "CollisionResponses") as StructPropertyData;
            if (cr == null)
            {
                var lb = like != null ? BI(like) : null;
                var lcr = lb?.Value?.FirstOrDefault(x => x.Name.ToString() == "CollisionResponses");
                if (lcr == null) { Console.Error.WriteLine("  no CollisionResponses here, and no --like export carrying one"); return 1; }
                cr = (StructPropertyData)DeepCloneProp(lcr); bi.Value.Add(cr);
            }
            var arr = cr.Value.OfType<ArrayPropertyData>().First();
            var list = (arr.Value ?? Array.Empty<PropertyData>()).ToList();
            if (list.Count == 0) { Console.Error.WriteLine("  ResponseArray is empty: nothing to clone an entry from"); return 1; }
            foreach (var kv in rs.Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                var (ch, resp) = (kv.Split('=')[0].Trim(), "ECR_" + kv.Split('=')[1].Trim());
                var entry = list.OfType<StructPropertyData>().FirstOrDefault(c =>
                    c.Value.Any(q => q.Name.ToString() == "Channel" && q is NamePropertyData np && np.Value.ToString() == ch));
                if (entry == null)
                {
                    entry = (StructPropertyData)DeepCloneProp(list[0]);
                    EnsureName(asset, ch);
                    foreach (var q in entry.Value) if (q.Name.ToString() == "Channel" && q is NamePropertyData np) np.Value = FName.FromString(asset, ch);
                    entry.Name = FName.FromString(asset, list.Count.ToString()); EnsureName(asset, list.Count.ToString());
                    list.Add(entry);
                }
                foreach (var q in entry.Value)
                    if (q.Name.ToString() == "Response" && q is EnumPropertyData re)
                    { var nv = Swap(re.Value?.ToString() ?? "ECollisionResponse::ECR_Block", resp); EnsureName(asset, nv); re.Value = FName.FromString(asset, nv); }
            }
            arr.Value = list.ToArray();
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {comp.ObjectName}: collision {f.GetValueOrDefault("profile", "Custom")} {f.GetValueOrDefault("enabled", "")} {f.GetValueOrDefault("object-type", "")} [{f.GetValueOrDefault("responses", "")}]");
        return 0;
    }

    private static int SetComponentProps(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        // --export NAME edits any export by name -- a class's defaults (Default__X_C) included.
        // --owns PROP finds whichever export carries that property, for when the component's
        // name is not predictable: the cargo space is MTVehicleCargoSpace_GEN_VARIABLE on one
        // vehicle and CargoSpace_GEN_VARIABLE on the next.
        NormalExport? comp;
        string want;
        if (f.TryGetValue("owns", out var owns))
        {
            var hits = asset.Exports.OfType<NormalExport>()
                            .Where(e => e.Data.Any(d => d.Name.ToString() == owns)).ToList();
            if (hits.Count == 0) { Console.Error.WriteLine($"  no export carries {owns}"); return 1; }
            if (hits.Count > 1)
            {
                Console.Error.WriteLine($"  {hits.Count} exports carry {owns} "
                    + $"({string.Join(", ", hits.Select(h => h.ObjectName))}) -- name one with --export");
                return 1;
            }
            comp = hits[0];
            want = comp.ObjectName.ToString();
        }
        else
        {
            want = f.TryGetValue("export", out var exn) ? exn : f["component"] + "_GEN_VARIABLE";
            // --outer ACTOR: the one named `want` under that export, for levels where every component shares
            // a name (the 11 LocalFogVolumeComponents of Jeju_World, 20 Dec 2026)
            string? outer = f.GetValueOrDefault("outer");
            comp = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == want
                && (outer == null || (e.OuterIndex.IsExport() && e.OuterIndex.ToExport(asset).ObjectName.ToString() == outer)));
        }
        if (comp == null) { Console.Error.WriteLine($"  no export {want}"); return 1; }
        if (ApplyPathEdits(asset, comp.Data, f) is string err) { Console.Error.WriteLine("  " + err); return 1; }
        foreach (var en in (f.GetValueOrDefault("objects", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))      // loaded before the defaults are read
            foreach (var o in comp.Data.OfType<ArrayPropertyData>().First(x => x.Name.ToString() == en[..en.IndexOf('=')].Trim()).Value.OfType<ObjectPropertyData>())
                if (!comp.CreateBeforeSerializationDependencies.Any(x => x.Index == o.Value.Index)) comp.CreateBeforeSerializationDependencies.Add(new FPackageIndex(o.Value.Index));
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {want}: "
            + string.Join(" ", new[] { "drop", "bool", "float", "vec", "vec2", "rotator", "object", "objects", "names", "enums" }
                .Where(k => f.ContainsKey(k)).Select(k => $"{k} {f[k]}")));
        return 0;
    }

    // --drop / --bool / --float / --vec2 / --names, each a comma-separated list of
    // dotted paths into a property tree ("ConstraintInstance.ProfileInstance.
    // TwistLimit.TwistLimitDegrees=180"). Structs are walked by name. A scalar leaf
    // left at its default is simply absent from the asset, so it is added; a
    // missing struct on the way is an error, never guessed. Returns null or why not.
    // An object a clone is repointed at must be created before the clone is read, or the loader may hand it a null
    // (27 Dec 2026, the police station's door leaves): vanilla lists every referenced import there.
    private static void AddObjectArcs(NormalExport e, Dictionary<string, string> edits)
    {
        foreach (var en in (edits.GetValueOrDefault("object", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
            if (e.Data.OfType<ObjectPropertyData>().FirstOrDefault(x => x.Name.ToString() == en[..en.IndexOf('=')].Trim()) is { } o
                && o.Value.Index < 0 && !e.CreateBeforeSerializationDependencies.Any(x => x.Index == o.Value.Index))
                e.CreateBeforeSerializationDependencies.Add(new FPackageIndex(o.Value.Index));
    }

    private static string? ApplyPathEdits(UAsset asset, List<PropertyData> data, Dictionary<string, string> f)
    {
        foreach (var kind in new[] { "drop", "keep", "bool", "float", "int", "vec", "vec2", "rotator", "object", "objects", "names", "fname", "enum", "enums", "textkey", "text" })
            foreach (var entry in (f.GetValueOrDefault(kind, "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                int eq = entry.IndexOf('=');
                string path = kind == "drop" ? entry.Trim() : entry[..eq].Trim();
                string raw = kind == "drop" ? "" : entry[(eq + 1)..].Trim();
                // a drop that finds nothing is already done: builds re-edit their own last output
                if (!PathSet(asset, data, path, kind, raw) && kind != "drop")
                    return $"--{kind} {path}: path not found, or the property there is another type";
            }
        return null;
    }

    private static bool PathSet(UAsset asset, List<PropertyData> root, string path, string kind, string raw)
    {
        var parts = path.Split('.');
        var list = root;
        for (int i = 0; i < parts.Length - 1; i++)
        {
            // an array of structs by index: Configs.0.CargoKey (19 Nov 2026, the treasure spawners' cargo)
            if (i + 1 < parts.Length - 1 && int.TryParse(parts[i + 1], out int ai)
                && list.OfType<ArrayPropertyData>().FirstOrDefault(x => x.Name.ToString() == parts[i]) is ArrayPropertyData arr)
            {
                if (arr.Value == null || ai < 0 || ai >= arr.Value.Length || arr.Value[ai] is not StructPropertyData el || el.Value == null) return false;
                list = el.Value; i++;
                continue;
            }
            var sp = list.OfType<StructPropertyData>().FirstOrDefault(x => x.Name.ToString() == parts[i]);
            if (sp?.Value == null) return false;
            list = sp.Value;
        }
        string leaf = parts[^1];
        var hit = list.FirstOrDefault(x => x.Name.ToString() == leaf);
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        EnsureName(asset, leaf);
        var fn = FName.FromString(asset, leaf);
        switch (kind)
        {
            case "drop":
                return list.RemoveAll(x => x.Name.ToString() == leaf) > 0;
            case "keep":      // an object array cut down to the elements naming these exports (Wheels=Wheel2:Wheel3)
                if (hit is not ArrayPropertyData ap) return false;
                var names = raw.Split(':').ToHashSet();
                var kept = ap.Value.OfType<UAssetAPI.PropertyTypes.Objects.ObjectPropertyData>()
                    .Where(o => o.Value.Index > 0 && names.Contains(asset.Exports[o.Value.Index - 1].ObjectName.ToString())).ToList();
                if (kept.Count != names.Count) return false;
                for (int k = 0; k < kept.Count; k++) { EnsureName(asset, k.ToString()); kept[k].Name = FName.FromString(asset, k.ToString()); }
                ap.Value = kept.Cast<PropertyData>().ToArray();
                return true;
            case "text":      // Namespace|Key|Source: a Base text, shown by its source string when no culture has the key
            {                 // (2 Dec 2026: a race course's map name; vanilla course names are Base texts in "Courses")
                var tparts = raw.Split('|');
                if (tparts.Length != 3) return false;
                var tpd = hit as TextPropertyData;
                if (hit != null && tpd == null) return false;
                if (tpd == null) { tpd = new TextPropertyData(fn); list.Add(tpd); }
                tpd.HistoryType = TextHistoryType.Base;
                tpd.Flags = 0;
                tpd.TableId = null;
                tpd.Namespace = new FString(tparts[0]);
                tpd.Value = new FString(tparts[1]);
                tpd.CultureInvariantString = new FString(tparts[2]);
                return true;
            }
            case "textkey":   // re-key an existing StringTable text, same table (LSDSlotName RearLSD -> FrontLSD)
                if (hit is TextPropertyData tp && tp.TableId != null) { tp.Value = new FString(raw); return true; }
                return false;
            case "float":
                float fv = float.Parse(raw, ic);
                if (hit is FloatPropertyData fp) { fp.Value = fv; return true; }
                if (hit != null) return false;
                list.Add(new FloatPropertyData(fn) { Value = fv });
                return true;
            case "int":
                int iv = int.Parse(raw, ic);
                if (hit is IntPropertyData ip) { ip.Value = iv; return true; }
                if (hit != null) return false;
                list.Add(new IntPropertyData(fn) { Value = iv });
                return true;
            case "bool":
                bool bv = raw == "1" || raw.Equals("true", StringComparison.OrdinalIgnoreCase);
                if (hit is BoolPropertyData bp) { bp.Value = bv; return true; }
                if (hit != null) return false;
                list.Add(new BoolPropertyData(fn) { Value = bv });
                return true;
            case "vec2":
                var xy = raw.Split(':').Select(x => double.Parse(x, ic)).ToArray();
                if (hit is StructPropertyData vs
                    && vs.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData v2)
                { v2.Value = new FVector2D(xy[0], xy[1]); return true; }
                if (hit != null) return false;
                EnsureName(asset, "Vector2D");       // absent (at its default): added, as "vec" does (UpperMFDSize)
                list.Add(new StructPropertyData(fn, FName.FromString(asset, "Vector2D"))
                {
                    Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData(fn) { Value = new FVector2D(xy[0], xy[1]) } }
                });
                return true;
            case "vec":
                // x:y:z into a Vector struct, e.g. a wheel's RelativeLocation. An absent one
                // (still at the zero default) is added.
                var xyz = raw.Split(':').Select(x => double.Parse(x, ic)).ToArray();
                if (hit is StructPropertyData v3s && v3s.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.VectorPropertyData v3)
                { v3.Value = new FVector(xyz[0], xyz[1], xyz[2]); return true; }
                if (hit is StructPropertyData empty && (empty.Value == null || empty.Value.Count == 0))
                {
                    EnsureName(asset, "Vector");
                    empty.Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(fn) { Value = new FVector(xyz[0], xyz[1], xyz[2]) } };
                    return true;
                }
                if (hit != null) return false;
                EnsureName(asset, "Vector");
                list.Add(new StructPropertyData(fn, FName.FromString(asset, "Vector"))
                {
                    Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(fn) { Value = new FVector(xyz[0], xyz[1], xyz[2]) } }
                });
                return true;
            case "object":
                // /Game/Pkg/Asset or /Game/Pkg/Asset@Class (default StaticMesh): repoint an object
                // reference, adding the package + object imports when the asset is new to this file.
                // "None": a null reference -- the Zero bike's spare wheels carry StaticMesh None, which is
                // how a wheel component exists for physics without being a fittable wheel (15 Nov 2026)
                if (raw.Equals("None", StringComparison.OrdinalIgnoreCase))
                {
                    if (hit is ObjectPropertyData nop) { nop.Value = new FPackageIndex(0); return true; }
                    if (hit != null) return false;
                    list.Add(new ObjectPropertyData(fn) { Value = new FPackageIndex(0) });
                    return true;
                }
                string cls = "StaticMesh", opath = raw;
                if (raw.Contains('@')) { opath = raw[..raw.IndexOf('@')]; cls = raw[(raw.IndexOf('@') + 1)..]; }
                int odot = opath.IndexOf('.', opath.LastIndexOf('/'));
                string opkg = odot >= 0 ? opath[..odot] : opath;
                string oname = opkg[(opkg.LastIndexOf('/') + 1)..];
                // @UMG.WidgetBlueprintGeneratedClass: a class from another script package (a dash screen's
                // widget class, 11 Nov 2026); the object is then the generated class, Name_C
                string cpkg = "/Script/Engine";
                if (cls.Contains('.')) { cpkg = "/Script/" + cls[..cls.IndexOf('.')]; cls = cls[(cls.IndexOf('.') + 1)..]; }
                if (odot >= 0) oname = opath[(odot + 1)..];
                int pkgImp = FindOrAddImport(asset, opkg, 0, "/Script/CoreUObject", "Package");
                int objImp = FindOrAddImport(asset, oname, pkgImp, cpkg, cls);
                if (hit is ObjectPropertyData op) { op.Value = new FPackageIndex(objImp); return true; }
                if (hit != null) return false;
                list.Add(new ObjectPropertyData(fn) { Value = new FPackageIndex(objImp) });
                return true;
            case "objects":
                // a whole array of object references, colon-separated, each as --object takes it (28 Dec 2026: SirenSounds)
                if (hit != null && hit is not ArrayPropertyData) return false;
                var refs = new List<PropertyData>();
                foreach (var one in raw.Split(':', StringSplitOptions.RemoveEmptyEntries))
                    if (!PathSet(asset, refs, "Ref" + refs.Count, "object", one)) return false;
                for (int k = 0; k < refs.Count; k++) { EnsureName(asset, k.ToString()); refs[k].Name = FName.FromString(asset, k.ToString()); }
                EnsureName(asset, "ObjectProperty");
                var oa = hit as ArrayPropertyData ?? new ArrayPropertyData(fn) { ArrayType = FName.FromString(asset, "ObjectProperty") };
                oa.Value = refs.ToArray();
                if (hit == null) list.Add(oa);
                return true;
            case "rotator":
                // pitch:yaw:roll. A constraint's AngularRotationOffset is one: it moves the centre
                // of a twist limit, which Unreal otherwise keeps symmetric around the frame.
                var pyr = raw.Split(':').Select(x => double.Parse(x, ic)).ToArray();
                if (hit is StructPropertyData rs
                    && rs.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.RotatorPropertyData rp)
                { rp.Value = new FRotator(pyr[0], pyr[1], pyr[2]); return true; }
                // absent (at the zero default), as "vec" does: a lamp's RelativeRotation, aimed down its lens
                if (hit is StructPropertyData remp && (remp.Value == null || remp.Value.Count == 0))
                {
                    EnsureName(asset, "Rotator");
                    remp.Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.RotatorPropertyData(fn) { Value = new FRotator(pyr[0], pyr[1], pyr[2]) } };
                    return true;
                }
                if (hit != null) return false;
                EnsureName(asset, "Rotator");
                list.Add(new StructPropertyData(fn, FName.FromString(asset, "Rotator"))
                {
                    Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.RotatorPropertyData(fn) { Value = new FRotator(pyr[0], pyr[1], pyr[2]) } }
                });
                return true;
            case "enum":
                // one enum value, keeping the existing Type:: prefix (a tail light's TailLightType
                // LeftBlinker -> None makes it a plain tail lamp: European blinkers are separate)
                if (hit == null && raw.Contains("::"))
                {
                    // absent (still at the class default): add it, "EnumType::Value" (13 Nov 2026: a seat's
                    // SeatExitType=EMTSeatExitType::StandUp, so you get out where you sit, not beside the hull)
                    string et = raw[..raw.IndexOf("::")], evv = raw[(raw.IndexOf("::") + 2)..];
                    EnsureName(asset, et); EnsureName(asset, evv);
                    list.Add(new EnumPropertyData(fn) { EnumType = FName.FromString(asset, et), Value = FName.FromString(asset, evv) });
                    return true;
                }
                if (hit is not EnumPropertyData ev) return false;
                string evcur = ev.Value?.ToString() ?? "";
                string evfull = raw.Contains("::") || !evcur.Contains("::") ? raw : evcur[..(evcur.LastIndexOf("::") + 2)] + raw;
                EnsureName(asset, evfull);
                ev.Value = FName.FromString(asset, evfull);
                return true;
            case "enums":
                // A+B: an array of enum values rebuilt from its own first element, keeping the
                // Type:: prefix. A class's ExControls is one -- Atlas_6x2_Garbage's lists the dump
                // buttons that must go once the dump itself is removed.
                var etmpl = (hit as ArrayPropertyData)?.Value?.OfType<EnumPropertyData>().FirstOrDefault();
                if (etmpl == null) return false;
                string cur = etmpl.Value?.ToString() ?? "";
                string prefix = cur.Contains("::") ? cur[..(cur.LastIndexOf("::") + 2)] : "";
                ((ArrayPropertyData)hit!).Value = raw.Split('+', StringSplitOptions.RemoveEmptyEntries).Select(v =>
                {
                    var c = (EnumPropertyData)etmpl.Clone();
                    string full = v.Contains("::") ? v.Trim() : prefix + v.Trim();
                    EnsureName(asset, full);
                    c.Value = FName.FromString(asset, full);
                    return (PropertyData)c;
                }).ToArray();
                return true;
            case "fname":
                // one FName leaf ("fname", not "name": vehicle-donor-component's own --name is the new component's
                // name, and a path edit of that name crashed every door/tailgate car's chain, 7 Nov 2026) (a hidden truck frame's BodyInstance.CollisionProfileName=NoCollision)
                EnsureName(asset, raw);
                if (hit is NamePropertyData snp) { snp.Value = FName.FromString(asset, raw); return true; }
                if (hit != null) return false;
                list.Add(new NamePropertyData(fn) { Value = FName.FromString(asset, raw) });
                return true;
            case "names":
                var tmpl = (hit as ArrayPropertyData)?.Value?.OfType<NamePropertyData>().FirstOrDefault();
                if (hit == null)
                {   // absent (Kira's joints carry no DisableCollisionComponentNames, 7 Nov 2026): a new NameProperty array
                    EnsureName(asset, "NameProperty");
                    var arr = new ArrayPropertyData(fn) { ArrayType = FName.FromString(asset, "NameProperty") };
                    arr.Value = raw.Split(':', StringSplitOptions.RemoveEmptyEntries).Select(n =>
                    { EnsureName(asset, n); return (PropertyData)new NamePropertyData(FName.FromString(asset, "0")) { Value = FName.FromString(asset, n) }; }).ToArray();
                    list.Add(arr);
                    return true;
                }
                if (tmpl == null) return false;
                ((ArrayPropertyData)hit!).Value = raw.Split(':', StringSplitOptions.RemoveEmptyEntries).Select(n =>
                {
                    var c = (NamePropertyData)tmpl.Clone();
                    EnsureName(asset, n);
                    c.Value = FName.FromString(asset, n);
                    return (PropertyData)c;
                }).ToArray();
                return true;
        }
        return false;
    }

    // Move a component to a new parent inside a blueprint's construction script, and
    // optionally give it a new relative transform. Its own child nodes come with it.
    //
    //     move-scs-node --uasset Atlas_6x2_Garbage.uasset --output ... --name Standing_RearLeft_Interaction
    //         (--parent Mesh | --parent-node Boom2) [--loc x,y,z] [--rot pitch,yaw,roll]
    //
    // --parent names a component the blueprint INHERITS (Mesh, Body): the node becomes a
    // root node pointing at it. --parent-node names a component this blueprint's own
    // construction script adds: the node goes into that node's ChildNodes. Written for the
    // Atlas garbage-truck crane: its rear standing seats hang off the garbage footsteps,
    // which the conversion removes, so the seats are re-homed onto the truck first.
    // Move a vehicle's actor origin without touching any mesh (15 Nov 2026: MT drops a vehicle's interactables
    // more than ~20 m from the actor origin, so the 145 m ship's tower could not be used): every component hanging
    // directly under the root (native ones by AttachParent, SCS root nodes with no parent or the root as parent)
    // and the root's own BottomLocations move by --by dx,dy,dz. Everything keeps its place relative to the hull;
    // only the origin moves. Run it LAST, so every earlier op keeps hull-space coordinates.
    //   shift-root-children --uasset X --mappings M --by dx,dy,dz [--root Body]
    private static int ShiftRootChildren(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        var d = f["by"].Split(',').Select(x => double.Parse(x, ic)).ToArray();
        string rootName = f.GetValueOrDefault("root", "Body") ?? "Body";
        int cdoIdx = asset.Exports.FindIndex(e => e.ObjectName.ToString().StartsWith("Default__")) + 1;
        int rootIdx = asset.Exports.FindIndex(e => e.ObjectName.ToString() == rootName && e.OuterIndex.Index == cdoIdx) + 1;
        if (cdoIdx == 0 || rootIdx == 0) { Console.Error.WriteLine($"  no CDO or no root '{rootName}' under it"); return 1; }
        var moved = new List<string>();
        void Shift(NormalExport ne)
        {
            var hit = ne.Data.FirstOrDefault(p => p.Name.ToString() == "RelativeLocation") as StructPropertyData;
            var v = hit?.Value?.FirstOrDefault() as VectorPropertyData;
            if (v != null) v.Value = new FVector(v.Value.X + d[0], v.Value.Y + d[1], v.Value.Z + d[2]);
            else
            {
                var cls = ne.GetExportClassType()?.Value?.Value ?? "";
                if (asset.Mappings == null || !asset.Mappings.GetAllProperties(cls, null, asset).Any(q => q.Name == "RelativeLocation"))
                { moved.Add(ne.ObjectName + "(skipped: " + cls + " is not a scene component)"); return; }
                if (hit != null) ne.Data.Remove(hit);
                EnsureName(asset, "RelativeLocation"); EnsureName(asset, "Vector");
                ne.Data.Add(new StructPropertyData(FName.FromString(asset, "RelativeLocation"), FName.FromString(asset, "Vector"))
                { Value = new List<PropertyData> { new VectorPropertyData(FName.FromString(asset, "RelativeLocation")) { Value = new FVector(d[0], d[1], d[2]) } } });
            }
            moved.Add(ne.ObjectName.ToString() + (v == null ? "(was 0)" : ""));
        }
        foreach (var ne in asset.Exports.OfType<NormalExport>())
            if (ne.Data.FirstOrDefault(p => p.Name.ToString() == "AttachParent") is ObjectPropertyData ap && ap.Value.Index == rootIdx)
                Shift(ne);
        var scs = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SimpleConstructionScript"));
        var roots = scs?.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "RootNodes");
        foreach (var r in roots?.Value ?? Array.Empty<PropertyData>())
        {
            if (r is not ObjectPropertyData rp || !rp.Value.IsExport() || rp.Value.ToExport(asset) is not NormalExport node) continue;
            var par = node.Data.FirstOrDefault(p => p.Name.ToString() == "ParentComponentOrVariableName") as NamePropertyData;
            if (par != null && par.Value.ToString() != rootName) continue;
            var tr = node.Data.OfType<ObjectPropertyData>().FirstOrDefault(p => p.Name.ToString() == "ComponentTemplate");
            if (tr != null && tr.Value.IsExport() && tr.Value.ToExport(asset) is NormalExport tpl) Shift(tpl);
        }
        // the root sphere's own bottom contact points
        var root = (NormalExport)asset.Exports[rootIdx - 1];
        if (root.Data.FirstOrDefault(p => p.Name.ToString() == "BottomLocations") is ArrayPropertyData bl)
            foreach (var e in bl.Value ?? Array.Empty<PropertyData>())
                if (e is StructPropertyData sp && sp.Value?.FirstOrDefault() is VectorPropertyData bv)
                    bv.Value = new FVector(bv.Value.X + d[0], bv.Value.Y + d[1], bv.Value.Z + d[2]);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  shifted {moved.Count} root children by ({f["by"]}): {string.Join(", ", moved)}");
        return 0;
    }

    private static int MoveScsNode(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string name = f["name"];
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        NormalExport? scs = null;
        var nodes = new Dictionary<string, (NormalExport ex, int idx)>();
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (asset.Exports[i] is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)
                     && ne.Data.FirstOrDefault(p => p.Name.ToString() == "InternalVariableName") is NamePropertyData vn)
                nodes[vn.Value.ToString()] = (ne, i + 1);
        }
        if (scs == null || !nodes.TryGetValue(name, out var me))
        { Console.Error.WriteLine($"  no SCS node named '{name}'"); return 1; }

        // Detach from wherever it hangs now: the root list or another node's ChildNodes.
        bool IsMe(PropertyData x) => x is ObjectPropertyData op && op.Value.Index == me.idx;
        foreach (var ex in asset.Exports.OfType<NormalExport>())
            foreach (var p in ex.Data)
                if (p is ArrayPropertyData ap && (p.Name.ToString() == "RootNodes" || p.Name.ToString() == "ChildNodes"))
                    ap.Value = (ap.Value ?? Array.Empty<PropertyData>()).Where(x => !IsMe(x)).ToArray();
        me.ex.Data.RemoveAll(p => p.Name.ToString() == "ParentComponentOrVariableName"
                                  || p.Name.ToString() == "bIsParentComponentNative");

        string where;
        if (f.TryGetValue("parent-node", out var pn))
        {
            if (!nodes.TryGetValue(pn, out var par)) { Console.Error.WriteLine($"  no SCS node named '{pn}'"); return 1; }
            var kids = par.ex.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "ChildNodes");
            if (kids == null)
            {
                EnsureName(asset, "ChildNodes");
                EnsureName(asset, "ObjectProperty");
                kids = new ArrayPropertyData(FName.FromString(asset, "ChildNodes"))
                { ArrayType = FName.FromString(asset, "ObjectProperty"), Value = Array.Empty<PropertyData>() };
                par.ex.Data.Add(kids);
            }
            kids.Value = (kids.Value ?? Array.Empty<PropertyData>())
                .Append(new ObjectPropertyData(kids.Name) { Value = new FPackageIndex(me.idx) }).ToArray();
            where = "node " + pn;
        }
        else
        {
            string parent = f.GetValueOrDefault("parent", "Mesh") ?? "Mesh";
            var roots = scs.Data.OfType<ArrayPropertyData>().First(p => p.Name.ToString() == "RootNodes");
            roots.Value = (roots.Value ?? Array.Empty<PropertyData>())
                .Append(new ObjectPropertyData(roots.Name) { Value = new FPackageIndex(me.idx) }).ToArray();
            EnsureName(asset, "ParentComponentOrVariableName");
            EnsureName(asset, "bIsParentComponentNative");
            EnsureName(asset, parent);
            me.ex.Data.Add(new NamePropertyData(FName.FromString(asset, "ParentComponentOrVariableName"))
            { Value = FName.FromString(asset, parent) });
            me.ex.Data.Add(new BoolPropertyData(FName.FromString(asset, "bIsParentComponentNative")) { Value = true });
            where = "inherited " + parent;
        }

        if (f.ContainsKey("loc") || f.ContainsKey("rot"))
        {
            var tplRef = me.ex.Data.OfType<ObjectPropertyData>().FirstOrDefault(p => p.Name.ToString() == "ComponentTemplate");
            if (tplRef == null || !tplRef.Value.IsExport() || tplRef.Value.ToExport(asset) is not NormalExport tpl)
            { Console.Error.WriteLine($"  '{name}' has no component template to move"); return 1; }
            double[] V3(string key) => (f.GetValueOrDefault(key, "0,0,0") ?? "0,0,0")
                .Split(',').Select(x => double.Parse(x, ic)).ToArray();
            var loc = V3("loc");
            var rot = V3("rot");
            tpl.Data.RemoveAll(p => p.Name.ToString() == "RelativeLocation" || p.Name.ToString() == "RelativeRotation");
            AddTransform(asset, tpl, loc[0], loc[1], loc[2], rot[0], rot[1], rot[2], 1, 1, 1);
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name}: moved under {where}" + (f.ContainsKey("loc") ? $" at ({f["loc"]}) rot ({f.GetValueOrDefault("rot", "0,0,0")})" : ""));
        return 0;
    }

    // A StaticMesh's ExtendedBounds, which is where its pivot sits relative to
    // its geometry. A placeholder whose bounds origin is high above the pivot
    // places its actor that far below where the mesh appears to sit -- the
    // reason identically-placed delivery points land at different heights.
    //   --list <file of .uasset paths> --mappings <usmap>
    // Prints "<path>	<originZ>	<extentZ>" (--xyz: the whole origin and extent too).
    private static int DumpMeshBounds(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        foreach (var line in File.ReadAllLines(f["list"]))
        {
            var path = line.Trim();
            if (path.Length == 0) continue;
            double oz = 0, ez = 0; FVector? o3 = null, e3 = null;
            try
            {
                var asset = new UAsset(path, EngineVer, mappings);
                foreach (var ex in asset.Exports)
                {
                    if (ex is not NormalExport ne) continue;
                    foreach (var p in ne.Data)
                    {
                        if (p.Name.ToString() != "ExtendedBounds" || p is not StructPropertyData sp) continue;
                        foreach (var sub in sp.Value ?? new List<PropertyData>())
                        {
                            var n = sub.Name.ToString();
                            if (sub is StructPropertyData inner)
                                foreach (var v in inner.Value ?? new List<PropertyData>())
                                    if (v is VectorPropertyData vp)
                                    {
                                        if (n == "Origin") { oz = vp.Value.Z; o3 = vp.Value; }
                                        if (n == "BoxExtent") { ez = vp.Value.Z; e3 = vp.Value; }
                                    }
                            if (sub is VectorPropertyData dvp)
                            {
                                if (n == "Origin") { oz = dvp.Value.Z; o3 = dvp.Value; }
                                if (n == "BoxExtent") { ez = dvp.Value.Z; e3 = dvp.Value; }
                            }
                        }
                    }
                }
            }
            catch (Exception ex) { Console.Error.WriteLine($"  {path}: {ex.Message}"); }
            Console.WriteLine($"{path}	{oz}	{ez}" + (f.ContainsKey("xyz") && o3 != null && e3 != null ? $"	origin {o3.Value.X:0.#},{o3.Value.Y:0.#},{o3.Value.Z:0.#} extent {e3.Value.X:0.#},{e3.Value.Y:0.#},{e3.Value.Z:0.#}" : ""));
        }
        return 0;
    }

    // What properties does a class have, according to the mappings? The
    // .usmap knows every class in the shipped build, including engine
    // classes with no asset anywhere, which is the only way to find out
    // what you can set on something like LocalFogVolumeComponent.

    // Print an enum's members from the .usmap.
    //
    // Cooked assets store enum values as byte indices and the member names
    // live only in the mappings, so "what can this field be set to" is not
    // answerable from an asset at all. dump-schema covers classes and structs
    // and says "no schema matching" for an enum, which reads like the enum
    // does not exist rather than like the wrong tool was used.


    private static string Brief(PropertyData p) => p switch
    {
        UAssetAPI.PropertyTypes.Objects.EnumPropertyData e => e.Value.ToString(),
        UAssetAPI.PropertyTypes.Objects.NamePropertyData n => n.Value.ToString(),
        UAssetAPI.PropertyTypes.Objects.StrPropertyData st => st.Value?.ToString() ?? "",
        UAssetAPI.PropertyTypes.Objects.BoolPropertyData b => b.Value ? "true" : "false",
        UAssetAPI.PropertyTypes.Objects.SoftObjectPropertyData so => so.Value.AssetPath.PackageName.ToString(),
        UAssetAPI.PropertyTypes.Structs.StructPropertyData sd =>
            "{" + string.Join(",", (sd.Value ?? new System.Collections.Generic.List<PropertyData>()).Select(Brief)) + "}",
        UAssetAPI.PropertyTypes.Objects.ArrayPropertyData a =>
            "[" + string.Join(",", (a.Value ?? Array.Empty<PropertyData>()).Take(6).Select(Brief)) + "]",
        _ => p.RawValue?.ToString() ?? "",
    };

    // How many map/set entries a Brief dump prints. 12 hid the half of
    // Golima's Parts map that mattered; MTMI_DUMP_CAP raises it on demand.
    private static readonly int BriefCap =
        int.TryParse(Environment.GetEnvironmentVariable("MTMI_DUMP_CAP"), out var _bc) && _bc > 0 ? _bc : 12;

    private static string DescribeSet(UAssetAPI.PropertyTypes.Objects.SetPropertyData sp)
    {
        var items = sp.Value ?? Array.Empty<PropertyData>();
        if (items.Length == 0) return "{}";
        return "{" + string.Join(", ", items.Take(BriefCap).Select(Brief))
             + (items.Length > BriefCap ? $", +{items.Length - BriefCap}" : "") + "}";
    }

    private static string DescribeMap(UAssetAPI.PropertyTypes.Objects.MapPropertyData mp)
    {
        if (mp.Value == null || mp.Value.Count == 0) return "{}";
        var parts = new System.Collections.Generic.List<string>();
        int n = 0;
        foreach (var kv in mp.Value)
        {
            if (n++ >= BriefCap) { parts.Add($"+{mp.Value.Count - BriefCap}"); break; }
            parts.Add($"{Brief(kv.Key)} -> {Brief(kv.Value)}");
        }
        return "{" + string.Join(", ", parts) + "}";
    }


    // What an array actually CONTAINS, not just how many. "count=1" is the
    // answer to a question nobody asked -- reading an asset, the thing you
    // need is which enum members are in the set, or which actor the
    // ObjectProperty points at.
    private static string DescribeArray(UAssetAPI.PropertyTypes.Objects.ArrayPropertyData ap)
    {
        var v = ap.Value;
        string head = $" [Array {ap.ArrayType} count={v?.Length ?? 0}]";
        if (v == null || v.Length == 0 || v.Length > ArrayDumpLimit) return head;

        if (v.All(x => x is UAssetAPI.PropertyTypes.Objects.EnumPropertyData
                    || x is UAssetAPI.PropertyTypes.Objects.NamePropertyData))
            return head + " = " + string.Join(", ", v.Select(x =>
                x is UAssetAPI.PropertyTypes.Objects.EnumPropertyData e
                    ? e.Value.ToString()
                    : ((UAssetAPI.PropertyTypes.Objects.NamePropertyData)x).Value.ToString()));

        if (v.All(x => x is UAssetAPI.PropertyTypes.Objects.ObjectPropertyData))
            return head + " -> " + string.Join(", ", v.Select(x =>
                ((UAssetAPI.PropertyTypes.Objects.ObjectPropertyData)x).Value.Index));

        if (v.All(x => x is UAssetAPI.PropertyTypes.Structs.StructPropertyData))
            return head + " = {" + string.Join(" | ",
                v.Cast<UAssetAPI.PropertyTypes.Structs.StructPropertyData>().Select(sp =>
                    string.Join(",", (sp.Value ?? new System.Collections.Generic.List<PropertyData>())
                        .Select(q => q is UAssetAPI.PropertyTypes.Objects.EnumPropertyData qe ? qe.Value?.ToString() ?? "null"
                                   : q is UAssetAPI.PropertyTypes.Objects.NamePropertyData qn ? qn.Value?.ToString() ?? "null"
                                   // A recipe's cargo lists are Maps nested in a struct array. Printing
                                   // just the field name says "there is a recipe" and nothing about what
                                   // it makes, which is the only part anyone reads this for.
                                   : q is UAssetAPI.PropertyTypes.Objects.MapPropertyData qm ? $"{q.Name}={DescribeMap(qm)}"
                                   : q is UAssetAPI.PropertyTypes.Objects.ArrayPropertyData qa && (qa.Value?.Length ?? 0) > 0 ? $"{q.Name}={DescribeArray(qa)}"
                                   : q.Name.ToString())))) + "}";
        return head;
    }


    // The package's name table, in order. RawExports keep the SOURCE map's
    // name INDICES in their byte-copied bodies, so if a rewrite reorders this
    // table every byte-copied actor starts reading different names -- which is
    // invisible until something like a string-table lookup resolves to the
    // wrong FName and the UI shows a missing entry.
    private static int DumpNames(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var map = asset.GetNameMapIndexList();
        Console.WriteLine($"# {map.Count} names");
        for (int i = 0; i < map.Count; i++)
            Console.WriteLine($"{i}	{map[i]}");
        return 0;
    }


    // Set scalar properties on an asset's exports, creating them when absent.
    //
    //     set-props --uasset PM_Snow.uasset --set "DiggingSpeed=0.85"
    //
    // Unversioned serialization omits any property sitting at its default, so
    // "absent" and "zero" look identical in a dump and the missing one is
    // usually the interesting case. PM_Snow allows digging and declares a
    // depth range, and simply has no DiggingSpeed -- which is why snow never
    // gives under a wheel however hard it is driven.
    // "(1,5)" -> FVector2D. Anything else -> null, so plain numbers still take
    // the float path.
    private static FVector2D? ParseVec2(string val, System.Globalization.CultureInfo ic)
    {
        val = val.Trim();
        if (!val.StartsWith("(") || !val.EndsWith(")")) return null;
        var parts = val[1..^1].Split(';', StringSplitOptions.RemoveEmptyEntries);
        if (parts.Length != 2) return null;
        if (!float.TryParse(parts[0].Trim(), System.Globalization.NumberStyles.Float, ic, out float x)) return null;
        if (!float.TryParse(parts[1].Trim(), System.Globalization.NumberStyles.Float, ic, out float y)) return null;
        return new FVector2D(x, y);
    }

    private static int SetProps(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        string? only = f.GetValueOrDefault("export", null);

        var sets = new List<(string name, string val)>();
        foreach (var pair in (f.GetValueOrDefault("set", "") ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            int eq = pair.IndexOf('=');
            if (eq <= 0) { Console.Error.WriteLine($"  bad --set '{pair}', want Name=Value"); return 1; }
            sets.Add((pair[..eq].Trim(), pair[(eq + 1)..].Trim()));
        }
        if (sets.Count == 0) { Console.Error.WriteLine("  nothing to set"); return 1; }

        int touched = 0;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            if (only != null && ne.ObjectName.ToString() != only) continue;
            foreach (var (name, val) in sets)
            {
                EnsureName(asset, name);
                var cur = ne.Data.FirstOrDefault(p => p.Name.ToString() == name);
                bool isBool = val.Equals("true", StringComparison.OrdinalIgnoreCase)
                           || val.Equals("false", StringComparison.OrdinalIgnoreCase);
                // "(X,Y)" writes a Vector2D struct. DiggingDepth is one, and a
                // digging material without it sinks to a depth of zero -- which
                // is why the float/bool gates alone changed nothing.
                var vec = ParseVec2(val, ic);
                if (vec != null)
                {
                    EnsureName(asset, "Vector2D");
                    if (cur != null) ne.Data.Remove(cur);
                    ne.Data.Add(new StructPropertyData(FName.FromString(asset, name),
                                                       FName.FromString(asset, "Vector2D"))
                    {
                        Value = new List<PropertyData> {
                            new Vector2DPropertyData(FName.FromString(asset, name)) { Value = (FVector2D)vec }
                        }
                    });
                    Console.WriteLine($"  {ne.ObjectName}.{name}: {(cur == null ? "(absent)" : "struct")} -> {val}");
                    touched++;
                }
                else if (cur is FloatPropertyData fp && !isBool)
                {
                    Console.WriteLine($"  {ne.ObjectName}.{name}: {fp.Value} -> {val}");
                    fp.Value = float.Parse(val, ic); touched++;
                }
                else if (cur is BoolPropertyData bp && isBool)
                {
                    bool b = val.Equals("true", StringComparison.OrdinalIgnoreCase);
                    Console.WriteLine($"  {ne.ObjectName}.{name}: {bp.Value} -> {b}");
                    bp.Value = b; touched++;
                }
                else if (cur == null)
                {
                    // Created, not skipped. A property at its default is not
                    // serialized, so the ones worth setting are usually the
                    // ones that are not there.
                    if (isBool)
                        ne.Data.Add(new BoolPropertyData(FName.FromString(asset, name))
                        { Value = val.Equals("true", StringComparison.OrdinalIgnoreCase) });
                    else
                        ne.Data.Add(new FloatPropertyData(FName.FromString(asset, name))
                        { Value = float.Parse(val, ic) });
                    Console.WriteLine($"  {ne.ObjectName}.{name}: (absent) -> {val}");
                    touched++;
                }
                else
                {
                    Console.Error.WriteLine($"  {ne.ObjectName}.{name} is {cur.GetType().Name}, "
                                          + $"which this verb does not write");
                }
            }
        }
        if (touched == 0) { Console.Error.WriteLine("  nothing matched"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }


    // Add enum members to a Set field on a DataTable row.
    //
    //     set-row-slots --uasset Vehicles_Test.uasset --row Crany
    //                   --field NotOptionalPartSlots
    //                   --add "EMTVehiclePartSlot::Utility0,EMTVehiclePartSlot::Crane0"
    //
    // Crany's crane never pulls because MTCraneComponent.Winch is never set,
    // and it is never set because a winch is not a component you author -- it
    // is spawned at runtime from a PART fitted to a SLOT. Pulio, which winches
    // cars for a living, declares:
    //
    //     NotOptionalPartSlots = {Utility0, Utility1, Crane0}
    //
    // Crany declares none, so there is nowhere for a winch to go. This writes
    // that field, which is data -- no Blueprint surgery, and nothing bolted
    // under an arm something else is already moving.

    // Declare a vehicle's OPTIONAL slots by writing SlotSupportedPartsQueries.
    //
    //     add-slot-queries --uasset Vehicles_Truck.uasset --row Golima_Semi
    //         --add "Utility2=all:VehiclePart.Utility.Small;Utility4=none:VehiclePart.VehicleKeySpecific"
    //
    // WHAT DECLARES A SLOT (measured across every vanilla vehicle, 9 Sep 2026).
    // Not the mesh socket. Golima got eight correctly-shaped Utility sockets
    // and the tuning menu still offered no Utility category at all. The socket
    // only says WHERE a part hangs. Four vehicles settle it the other way:
    // Trailer_Carry, Vulcan, Tavan and EVan have working utility slots with NO
    // Utility socket on any mesh and NO MTVehicleUtilitySlotComponent -- their
    // only utility declaration is this map on the vehicle row.
    //
    // The value is an FGameplayTagQuery matched against the PART's GameplayTags,
    // so the query has to admit the parts you want. Every generic utility part
    // (Inventory_01/02, FuelTank_01) carries NO tags at all, which means any
    // ALL(...) query rejects them -- ALL( VehiclePart.Utility.Small ) admits
    // exactly one row in the whole game. NONE( VehiclePart.VehicleKeySpecific )
    // is the permissive form: untagged parts pass, and other vehicles' bespoke
    // parts are already excluded by their VehicleKeys anyway.
    //
    // The query struct is CLONED from one already in the table rather than
    // built from scratch: its QueryTokenStream is five raw bytes and the
    // TagDictionary is a nested struct array, and getting either shape wrong
    // is silent. Only three leaves are then rewritten -- the tag name, the
    // expression byte, and the description.
    private static int AddSlotQueries(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"];
        const string FIELD = "SlotSupportedPartsQueries";
        var specs = f["add"].Split(';', StringSplitOptions.RemoveEmptyEntries)
                     .Select(x => x.Trim()).Where(x => x.Length > 0).ToList();
        if (specs.Count == 0) { Console.Error.WriteLine("  nothing to --add"); return 1; }

        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }

        // A donor: any row in this table that already carries a query -- or, with --donor <table.uasset>, in that one
        // (a mod's own table of two boats has none to clone; 12 Nov 2026)
        PropertyData? donorKey = null, donorVal = null;
        UAssetAPI.PropertyTypes.Objects.MapPropertyData? donorMap = null;
        var donorTable = table;
        bool foreign = f.ContainsKey("donor");
        if (foreign)
        {
            var da = new UAsset(f["donor"], EngineVer, LoadMappings(f["mappings"]));
            donorTable = da.Exports.OfType<UAssetAPI.ExportTypes.DataTableExport>().First();
        }
        foreach (var row in donorTable.Table.Data)
        {
            foreach (var p in row.Value)
                if (p.Name.ToString() == FIELD &&
                    p is UAssetAPI.PropertyTypes.Objects.MapPropertyData m && m.Value.Count > 0)
                {
                    donorMap = m;
                    foreach (var kv in m.Value) { donorKey = kv.Key; donorVal = kv.Value; break; }
                    break;
                }
            if (donorVal != null) break;
        }
        if (donorVal == null)
        {
            Console.Error.WriteLine("  no row in this table carries a " + FIELD + " to clone from");
            return 1;
        }

        foreach (var row in table.Table.Data)
        {
            if (row.Name.ToString() != wantRow) continue;
            var cur = row.Value.FirstOrDefault(p => p.Name.ToString() == FIELD)
                      as UAssetAPI.PropertyTypes.Objects.MapPropertyData;
            if (cur == null)
            {
                cur = new UAssetAPI.PropertyTypes.Objects.MapPropertyData(
                        FName.FromString(asset, FIELD))
                { KeyType = FName.FromString(asset, donorMap!.KeyType.ToString()), ValueType = FName.FromString(asset, donorMap.ValueType.ToString()) };
                var old = row.Value.FirstOrDefault(p => p.Name.ToString() == FIELD);
                if (old != null) row.Value.Remove(old);
                row.Value.Add(cur);
            }

            foreach (var spec in specs)
            {
                var eq = spec.Split('=', 2);
                string slot = eq[0].Trim();
                var rest = (eq.Length > 1 ? eq[1] : "none:VehiclePart.VehicleKeySpecific").Split(':', 2);
                string expr = rest[0].Trim().ToLowerInvariant();
                string tag = rest.Length > 1 ? rest[1].Trim() : "VehiclePart.VehicleKeySpecific";
                byte code = expr switch { "any" => 1, "all" => 2, "none" => 3, _ => 3 };
                if (!slot.Contains("::")) slot = "EMTVehiclePartSlot::" + slot;

                EnsureEnumMember(asset, slot);
                EnsureName(asset, slot);
                EnsureName(asset, "EMTVehiclePartSlot");
                EnsureName(asset, tag);

                var key = (UAssetAPI.PropertyTypes.Objects.EnumPropertyData)DeepCloneProp(donorKey!);
                var valClone = DeepCloneProp(donorVal);
                if (foreign) { RebindNames(key, asset); RebindNames(valClone, asset); }
                key.EnumType = FName.FromString(asset, "EMTVehiclePartSlot");
                key.Value = FName.FromString(asset, slot);

                var val = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)valClone;
                RewriteTagQuery(asset, val, tag, code, expr.ToUpperInvariant());

                bool replaced = false;
                foreach (var kv in cur.Value.ToList())
                    if (kv.Key is UAssetAPI.PropertyTypes.Objects.EnumPropertyData ek &&
                        ek.Value.ToString() == slot)
                    { cur.Value.Remove(kv.Key); replaced = true; }
                cur.Value.Add(key, val);
                Console.WriteLine("  " + wantRow + "." + FIELD + "[" + slot + "] = "
                                  + expr.ToUpperInvariant() + "( " + tag + " )"
                                  + (replaced ? "  (replaced)" : ""));
            }
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            Console.WriteLine("  " + wantRow + ": " + cur.Value.Count + " slot quer(ies) total");
            return 0;
        }
        Console.Error.WriteLine("  row '" + wantRow + "' not in this table");
        return 1;
    }

    // One FGameplayTagQuery field on a row, cloned from a donor row and re-aimed at one tag (24 Dec 2026).
    //
    //     set-row-tag-query --uasset Vehicles_BoaterTown.uasset --mappings M --row C0703_FishingBoat
    //         --field GarageGameplayTagQuery --donor Vehicles.uasset --donor-row Terra --tag Vehicle.Boat.Small [--expr any]
    //
    // Terra's GarageGameplayTagQuery is ANY( Vehicle.MineTruck ): Tow to Garage / summon only take a garage whose
    // GameplayTags match a non-empty query, so the boats get ANY( Vehicle.Boat.<Size> ).
    private static int SetRowTagQuery(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"], field = f["field"], tag = f["tag"];
        string expr = (f.GetValueOrDefault("expr", "any") ?? "any").ToLowerInvariant();
        byte code = expr switch { "any" => 1, "all" => 2, "none" => 3, _ => throw new ArgumentException("--expr any|all|none") };
        var donor = new UAsset(f["donor"], EngineVer, LoadMappings(f["mappings"]));
        var src = donor.Exports.OfType<UAssetAPI.ExportTypes.DataTableExport>().First().Table.Data
                       .FirstOrDefault(r => r.Name.ToString() == f["donor-row"])?.Value
                       .FirstOrDefault(p => p.Name.ToString() == field) as StructPropertyData;
        if (src == null) { Console.Error.WriteLine("  donor row " + f["donor-row"] + " has no " + field); return 1; }
        var table = asset.Exports.OfType<UAssetAPI.ExportTypes.DataTableExport>().FirstOrDefault();
        var row = table?.Table.Data.FirstOrDefault(r => r.Name.ToString() == wantRow);
        if (row == null) { Console.Error.WriteLine("  row '" + wantRow + "' not in this table"); return 1; }
        var val = (StructPropertyData)DeepCloneProp(src);
        RebindNames(val, asset);
        EnsureName(asset, tag);
        RewriteTagQuery(asset, val, tag, code, expr.ToUpperInvariant());
        int at = row.Value.FindIndex(p => p.Name.ToString() == field);
        if (at >= 0) row.Value[at] = val; else row.Value.Add(val);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine("  " + wantRow + "." + field + " = " + expr.ToUpperInvariant() + "( " + tag + " )" + (at >= 0 ? "  (replaced)" : ""));
        return 0;
    }

    // Move a property tree cloned out of ANOTHER package into this one. Every
    // FName is looked up in the owning asset's name map when written, so each
    // one is re-created against the destination. An object reference cannot be
    // carried across at all -- its index means something else here -- so it is
    // cleared rather than left pointing at an unrelated import.
    private static void RebindNames(PropertyData p, UAsset dst)
    {
        FName Re(FName? n) { string v = n?.ToString() ?? "None"; EnsureName(dst, v); return FName.FromString(dst, v); }
        p.Name = Re(p.Name);
        switch (p)
        {
            case StructPropertyData sp:
                sp.StructType = Re(sp.StructType);
                foreach (var c in sp.Value ?? new List<PropertyData>()) RebindNames(c, dst);
                break;
            case ArrayPropertyData ap:
                ap.ArrayType = Re(ap.ArrayType);
                foreach (var c in ap.Value ?? Array.Empty<PropertyData>()) RebindNames(c, dst);
                break;
            case EnumPropertyData ep:
                if (ep.EnumType != null) ep.EnumType = Re(ep.EnumType);   // map values carry none: keep it absent
                ep.Value = Re(ep.Value);
                break;
            case NamePropertyData np:
                np.Value = Re(np.Value);
                break;
            case MapPropertyData mp:
                if (mp.KeyType != null) mp.KeyType = Re(mp.KeyType);
                if (mp.ValueType != null) mp.ValueType = Re(mp.ValueType);
                foreach (var kv in mp.Value ?? new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>())
                { RebindNames(kv.Key, dst); RebindNames(kv.Value, dst); }
                break;
            case TextPropertyData tp:
                if (tp.TableId != null) tp.TableId = Re(tp.TableId);
                break;
            case ObjectPropertyData op:
                op.Value = new FPackageIndex(0);
                break;
        }
    }

    // Copy one property of a donor blueprint's CDO onto this blueprint's CDO, names re-bound.
    //
    //     copy-cdo-prop --uasset V1234.uasset --mappings M --donor Duro.uasset --prop DiffLockings
    //
    // Duro's DiffLockings (2WD / 4H / 4L / 4L-Lock: per-differential lock states and the low-range
    // ratio) is plain data naming differentials by component name, so it carries over to any car
    // whose differentials have the same names. Object references cannot cross packages and are refused.
    // A delivery point's storage caps on its CDO (user 15 Nov 2026: the Harbor Depot held 6 coils / 10 pallets).
    // set-dp-storage --uasset X --mappings M [--max N] [--keep-types 1] --cargo Key=N,Key=N : writes MaxStorage and StorageConfigs
    // (one FMTDeliveryStorageConfig per cargo key), replacing whatever the CDO had.
    private static int SetDpStorage(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var cdo = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        if (cdo == null) { Console.Error.WriteLine("  no CDO"); return 1; }
        var pairs = f.GetValueOrDefault("cargo", "")!.Split(',', StringSplitOptions.RemoveEmptyEntries).Select(x => x.Split('=')).ToList();
        if (pairs.Count == 0 || pairs.Any(x => x.Length != 2 || !int.TryParse(x[1], out _))) { Console.Error.WriteLine("  want --cargo Key=N,Key=N"); return 1; }
        foreach (var n in new[] { "MaxStorage", "StorageConfigs", "MTDeliveryStorageConfig", "CargoKey", "StructProperty" }) EnsureName(asset, n);
        bool IsKeyed(PropertyData e) => e is StructPropertyData sp && sp.Value.OfType<NamePropertyData>().Any(n => n.Name.ToString() == "CargoKey" && n.Value != null && n.Value.ToString() != "None");
        // --keep-types 1: the by-CargoType caps stay (the vanilla meat factory's 5 containers), only by-key ones are replaced
        var kept = f.GetValueOrDefault("keep-types", "0") != "1" ? Array.Empty<PropertyData>()
            : cdo.Data.OfType<ArrayPropertyData>().Where(p => p.Name.ToString() == "StorageConfigs").SelectMany(p => p.Value).Where(e => !IsKeyed(e)).ToArray();
        cdo.Data.RemoveAll(p => p.Name.ToString() is "StorageConfigs");
        var items = pairs.Select(x => { EnsureName(asset, x[0]); return (PropertyData)new StructPropertyData(FName.FromString(asset, "StorageConfigs"), FName.FromString(asset, "MTDeliveryStorageConfig"))
        {
            Value = new List<PropertyData> {
                new NamePropertyData(FName.FromString(asset, "CargoKey")) { Value = FName.FromString(asset, x[0]) },
                new IntPropertyData(FName.FromString(asset, "MaxStorage")) { Value = int.Parse(x[1]) } }
        }; }).Concat(kept).ToArray();
        cdo.Data.Add(new ArrayPropertyData(FName.FromString(asset, "StorageConfigs")) { ArrayType = FName.FromString(asset, "StructProperty"), Value = items });
        if (f.TryGetValue("max", out var mx) && int.TryParse(mx, out int max))
        {
            cdo.Data.RemoveAll(p => p.Name.ToString() == "MaxStorage");
            cdo.Data.Add(new IntPropertyData(FName.FromString(asset, "MaxStorage")) { Value = max });
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {cdo.ObjectName}: StorageConfigs {string.Join(",", pairs.Select(x => x[0] + "=" + x[1]))}" + (f.ContainsKey("max") ? $", MaxStorage {f["max"]}" : ""));
        return 0;
    }

    // A delivery point's demand list (17 Nov 2026, user: the harbour takes every cargo there is). The CDO's
    // DemandConfigs must already hold one entry (copy-cdo-prop from a vanilla factory): it is the template, cloned once
    // per cargo with its CargoKey and MaxStorage set; the list is replaced.
    // set-dp-demand --uasset X --mappings M --cargo Key=N,Key=N
    private static int SetDpDemand(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var cdo = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        var arr = cdo?.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "DemandConfigs");
        if (arr?.Value == null || arr.Value.Length == 0 || arr.Value[0] is not StructPropertyData tmpl) { Console.Error.WriteLine("  no DemandConfigs entry to clone (copy-cdo-prop first)"); return 1; }
        var pairs = f.GetValueOrDefault("cargo", "")!.Split(',', StringSplitOptions.RemoveEmptyEntries).Select(x => x.Split('=')).ToList();
        if (pairs.Count == 0 || pairs.Any(x => x.Length != 2 || !int.TryParse(x[1], out _))) { Console.Error.WriteLine("  want --cargo Key=N,Key=N"); return 1; }
        if (!tmpl.Value.Any(p => p is NamePropertyData && p.Name.ToString() == "CargoKey")) { Console.Error.WriteLine("  template has no CargoKey"); return 1; }
        EnsureName(asset, "MaxStorage");
        arr.Value = pairs.Select(x =>
        {
            EnsureName(asset, x[0]);
            var c = (StructPropertyData)DeepCloneProp(tmpl);
            foreach (var q in c.Value)
                if (q is NamePropertyData np && q.Name.ToString() == "CargoKey") np.Value = FName.FromString(asset, x[0]);
            c.Value.RemoveAll(q => q.Name.ToString() == "MaxStorage");
            c.Value.Add(new IntPropertyData(FName.FromString(asset, "MaxStorage")) { Value = int.Parse(x[1]) });
            return (PropertyData)c;
        }).ToArray();
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {cdo!.ObjectName}: DemandConfigs {pairs.Count} cargo(s)");
        return 0;
    }

    private static int CopyCdoProp(string[] args)
    {
        var f = ParseFlags(args);
        var map = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, map);
        var donor = new UAsset(f["donor"], EngineVer, map);
        string prop = f["prop"];
        NormalExport? Cdo(UAsset a) => a.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        var src = Cdo(donor)?.Data.FirstOrDefault(p => p.Name.ToString() == prop);
        var cdo = Cdo(asset);
        if (src == null || cdo == null) { Console.Error.WriteLine($"  no {prop} on the donor CDO, or no CDO here"); return 1; }
        bool HasObj(PropertyData p) => p switch
        {
            ObjectPropertyData o => o.Value != null && o.Value.Index != 0,
            StructPropertyData sp => (sp.Value ?? new List<PropertyData>()).Any(HasObj),
            ArrayPropertyData ap => (ap.Value ?? Array.Empty<PropertyData>()).Any(HasObj),
            MapPropertyData mp => (mp.Value ?? new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>()).Any(kv => HasObj(kv.Key) || HasObj(kv.Value)),
            _ => false,
        };
        if (HasObj(src)) { Console.Error.WriteLine($"  {prop} holds object references; refusing"); return 1; }
        var c = DeepCloneProp(src);
        // --rename A=B,C=D: name VALUES to swap (our differentials are DifferentialF/R, Duro's DiffFront/Differential)
        var ren = f.GetValueOrDefault("rename", "")!.Split(',', StringSplitOptions.RemoveEmptyEntries)
                   .Select(x => x.Split('=')).ToDictionary(x => x[0], x => x[1]);
        void Ren(PropertyData p)
        {
            switch (p)
            {
                case NamePropertyData np when np.Value != null && ren.TryGetValue(np.Value.ToString(), out var to):
                    np.Value = FName.FromString(donor, to); EnsureName(donor, to); break;
                case StructPropertyData sp: foreach (var x in sp.Value ?? new List<PropertyData>()) Ren(x); break;
                case ArrayPropertyData ap: foreach (var x in ap.Value ?? Array.Empty<PropertyData>()) Ren(x); break;
                case MapPropertyData mp: foreach (var kv in mp.Value ?? new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>()) { Ren(kv.Key); Ren(kv.Value); } break;
            }
        }
        Ren(c);
        // --drop-first N: drop the array's first N entries (Duro's DiffLockings starts with 2WD; an off-roader that is
        // always four-wheel driven keeps only 4H / 4L / 4L-Lock, user 13 Nov 2026)
        if (int.TryParse(f.GetValueOrDefault("drop-first", "0"), out int dropN) && dropN > 0 && c is ArrayPropertyData dap && dap.Value != null)
        {
            dap.Value = dap.Value.Skip(dropN).ToArray();
            Console.WriteLine($"  {prop}: first {dropN} entr(ies) dropped, {dap.Value.Length} left");
        }
        // --clone-key A>B: in every map, a copy of key A's entry under key B (a 6x6's middle differential follows
        // the rear one in each drive mode, so 2WD drives the four rear wheels; user 6 Nov night)
        foreach (var spec in f.GetValueOrDefault("clone-key", "")!.Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            var ab = spec.Split('>'); int added = 0;
            void Walk(PropertyData p)
            {
                switch (p)
                {
                    case MapPropertyData mp when mp.Value != null:
                        var hit = mp.Value.FirstOrDefault(kv => kv.Key is NamePropertyData kn && kn.Value?.ToString() == ab[0]);
                        if (hit.Key != null && !mp.Value.Any(kv => kv.Key is NamePropertyData kn && kn.Value?.ToString() == ab[1]))
                        {
                            var nk = (NamePropertyData)DeepCloneProp(hit.Key); EnsureName(donor, ab[1]); nk.Value = FName.FromString(donor, ab[1]);
                            mp.Value.Add(nk, DeepCloneProp(hit.Value)); added++;
                        }
                        break;
                    case StructPropertyData sp: foreach (var x in sp.Value ?? new List<PropertyData>()) Walk(x); break;
                    case ArrayPropertyData ap: foreach (var x in ap.Value ?? Array.Empty<PropertyData>()) Walk(x); break;
                }
            }
            Walk(c);
            Console.WriteLine($"  {ab[0]} -> {ab[1]}: {added} entr(ies)");
        }
        RebindNames(c, asset);
        cdo.Data.RemoveAll(p => p.Name.ToString() == prop);
        cdo.Data.Add(c);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {cdo.ObjectName}.{prop} copied from {System.IO.Path.GetFileName(f["donor"])}");
        return 0;
    }

    // Write a blueprint's drive modes (the T-key DiffLockings list) from a spec, using a donor's
    // DiffLockings only as the struct template.
    //
    //     set-diff-lockings --uasset A.uasset --mappings M --donor Jemusi.uasset
    //         --modes "RWD-Open|1|0|Differential1=Open,Differential3=Disconnect;AWD-Lock|3.19|1|..."
    //
    // Each mode: label | GearRatio | bDisableBrakeTCS (0/1) | diff=Open/Locked/Disconnect,...
    // Labels are inline culture-invariant text (the form Crany's panel labels display in game),
    // so any name works without a string table.
    private static int SetDiffLockings(string[] args)
    {
        var f = ParseFlags(args);
        var map = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, map);
        var donor = new UAsset(f["donor"], EngineVer, map);
        NormalExport? Cdo(UAsset a) => a.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        var src = Cdo(donor)?.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "DiffLockings");
        var cdo = Cdo(asset);
        if (src?.Value is not { Length: > 0 } || cdo == null) { Console.Error.WriteLine("  no DiffLockings on the donor CDO, or no CDO here"); return 1; }
        var arr = (ArrayPropertyData)DeepCloneProp(src);
        var tmpl = (StructPropertyData)arr.Value[0];
        var modes = new List<PropertyData>();
        foreach (var spec in f["modes"].Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            var part = spec.Split('|');
            if (part.Length != 4) { Console.Error.WriteLine($"  bad mode '{spec}' (want label|ratio|tcs|diffs)"); return 1; }
            var m = (StructPropertyData)DeepCloneProp(tmpl);
            for (int i = 0; i < m.Value.Count; i++)
            {
                var p = m.Value[i];
                switch (p.Name.ToString())
                {
                    case "Name":
                        m.Value[i] = new TextPropertyData(p.Name)
                        { HistoryType = TextHistoryType.None, CultureInvariantString = new FString(part[0]), Flags = ETextFlag.CultureInvariant };
                        break;
                    case "GearRatio" when p is FloatPropertyData fp: fp.Value = float.Parse(part[1], System.Globalization.CultureInfo.InvariantCulture); break;
                    case "bDisableBrakeTCS" when p is BoolPropertyData bp: bp.Value = part[2] == "1"; break;
                    case "Differentials" when p is MapPropertyData mp && mp.Value.Count > 0:
                        var kv0 = mp.Value.First();
                        mp.Value.Clear();
                        foreach (var d in part[3].Split(',', StringSplitOptions.RemoveEmptyEntries))
                        {
                            var dv = d.Split('=');
                            var k = (NamePropertyData)DeepCloneProp(kv0.Key);
                            EnsureName(donor, dv[0]); k.Value = FName.FromString(donor, dv[0]);
                            var v = (EnumPropertyData)DeepCloneProp(kv0.Value);
                            string ev = "EMTDiffLockStateType::" + dv[1];
                            EnsureName(donor, ev); v.Value = FName.FromString(donor, ev);
                            mp.Value.Add(k, v);
                        }
                        break;
                }
            }
            modes.Add(m);
        }
        arr.Value = modes.ToArray();
        RebindNames(arr, asset);
        cdo.Data.RemoveAll(p => p.Name.ToString() == "DiffLockings");
        cdo.Data.Add(arr);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {cdo.ObjectName}.DiffLockings: {modes.Count} mode(s)");
        return 0;
    }

    // Write a blueprint's axle-lift list (the "-" key LiftAxles) from a spec, with a donor's
    // LiftAxles (Atlas_6x2_Tanker: "Axle 3") as the struct template.
    //
    //     set-lift-axles --uasset A.uasset --mappings M --donor Atlas_6x2_Tanker.uasset
    //         --axles "Lower|2=15,3=15,4=15,5=15"
    //
    // Each axle: label | wheelSlotIndex=height,... -- height moves the wheel up into the body
    // (the tanker lifts W4/5 by 20 and pushes W2/3 down 2 to carry the load).
    private static int SetLiftAxles(string[] args)
    {
        var f = ParseFlags(args);
        var map = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["uasset"], EngineVer, map);
        var donor = new UAsset(f["donor"], EngineVer, map);
        NormalExport? Cdo(UAsset a) => a.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        var src = Cdo(donor)?.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "LiftAxles");
        var cdo = Cdo(asset);
        if (src?.Value is not { Length: > 0 } || cdo == null) { Console.Error.WriteLine("  no LiftAxles on the donor CDO, or no CDO here"); return 1; }
        var arr = (ArrayPropertyData)DeepCloneProp(src);
        var tmpl = (StructPropertyData)arr.Value[0];
        var axles = new List<PropertyData>();
        foreach (var spec in f["axles"].Split(';', StringSplitOptions.RemoveEmptyEntries))
        {
            var part = spec.Split('|');
            if (part.Length != 2) { Console.Error.WriteLine($"  bad axle '{spec}' (want label|idx=h,...)"); return 1; }
            var m = (StructPropertyData)DeepCloneProp(tmpl);
            for (int i = 0; i < m.Value.Count; i++)
            {
                var p = m.Value[i];
                if (p.Name.ToString() == "Name")
                    m.Value[i] = new TextPropertyData(p.Name)
                    { HistoryType = TextHistoryType.None, CultureInvariantString = new FString(part[0]), Flags = ETextFlag.CultureInvariant };
                else if (p.Name.ToString() == "WheelIndexToHeight" && p is MapPropertyData mp && mp.Value.Count > 0)
                {
                    var kv0 = mp.Value.First();
                    mp.Value.Clear();
                    foreach (var w in part[1].Split(',', StringSplitOptions.RemoveEmptyEntries))
                    {
                        var wv = w.Split('=');
                        var k = (IntPropertyData)DeepCloneProp(kv0.Key); k.Value = int.Parse(wv[0]);
                        var v = (FloatPropertyData)DeepCloneProp(kv0.Value);
                        v.Value = float.Parse(wv[1], System.Globalization.CultureInfo.InvariantCulture);
                        mp.Value.Add(k, v);
                    }
                }
            }
            axles.Add(m);
        }
        arr.Value = axles.ToArray();
        RebindNames(arr, asset);
        cdo.Data.RemoveAll(p => p.Name.ToString() == "LiftAxles");
        cdo.Data.Add(arr);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {cdo.ObjectName}.LiftAxles: {axles.Count} axle(s)");
        return 0;
    }

    // The three leaves of a cloned FGameplayTagQuery that actually vary.
    // QueryTokenStream for a one-tag expression is five bytes and reads
    //   [0] stream version   [1] 1 = has a root expression
    //   [2] EGameplayTagQueryExprType   [3] tag count   [4] tag index
    // Every query shipped in the game is ALL of one tag, i.e. 0,1,2,1,0, so
    // byte 2 is the only one that has to change to flip ALL into NONE.
    private static void RewriteTagQuery(UAsset asset,
        UAssetAPI.PropertyTypes.Structs.StructPropertyData query,
        string tag, byte exprCode, string exprName)
    {
        foreach (var field in query.Value)
        {
            switch (field.Name.ToString())
            {
                case "TagDictionary":
                    if (field is ArrayPropertyData dict && dict.Value is { Length: > 0 } &&
                        dict.Value[0] is UAssetAPI.PropertyTypes.Structs.StructPropertyData tagStruct)
                        foreach (var tf in tagStruct.Value)
                            if (tf is UAssetAPI.PropertyTypes.Objects.NamePropertyData np)
                                np.Value = FName.FromString(asset, tag);
                    break;
                case "QueryTokenStream":
                    if (field is ArrayPropertyData stream && stream.Value is { Length: >= 3 } &&
                        stream.Value[2] is UAssetAPI.PropertyTypes.Objects.BytePropertyData b)
                        b.Value = exprCode;
                    break;
                case "AutoDescription":
                    if (field is UAssetAPI.PropertyTypes.Objects.StrPropertyData sd)
                        sd.Value = new FString(" " + exprName + "( " + tag + " )");
                    break;
            }
        }
    }


    // Overwrite an ARRAY field on a DataTable row.
    //
    //     set-row-array --uasset UtilityParts.uasset --row Golima_Semi_FuelTank
    //         --field Slots --kind enum --enum-type EMTVehiclePartSlot
    //         --values Utility2,Utility3,Utility4
    //     set-row-array --uasset ... --field VehicleKeys --kind name
    //         --values Golima_Semi
    //
    // set-row-slots writes a SET (NotOptionalPartSlots); this writes the two
    // ARRAYS that decide where a part may be fitted and to what. A part's
    // Slots is how the Atlas 8x8 mod puts utility mounts on a truck that had
    // none: every one of its utility rows names Slots=[Utility4] and
    // VehicleKeys=[its three truck rows], and nothing else on that vehicle
    // declares the slot.
    private static int SetRowArray(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"], field = f["field"];
        string kind = (f.GetValueOrDefault("kind", "name") ?? "name").ToLowerInvariant();
        string enumType = f.GetValueOrDefault("enum-type", "") ?? "";
        var values = (f.GetValueOrDefault("values", "") ?? "")
            .Split(',', StringSplitOptions.RemoveEmptyEntries)
            .Select(x => x.Trim()).Where(x => x.Length > 0).ToList();

        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }

        EnsureName(asset, field);
        EnsureName(asset, kind == "enum" ? "EnumProperty" : "NameProperty");
        if (enumType.Length > 0) EnsureName(asset, enumType);
        foreach (var v in values)
        {
            EnsureName(asset, v);
            if (kind == "enum" && enumType.Length == 0 && v.Contains("::"))
                EnsureName(asset, v.Split("::")[0]);
        }

        foreach (var row in table.Table.Data)
        {
            if (row.Name.ToString() != wantRow) continue;
            var items = new List<PropertyData>();
            foreach (var v in values)
            {
                if (kind == "enum")
                {
                    string full = v.Contains("::") || enumType.Length == 0 ? v : enumType + "::" + v;
                    string et = enumType.Length > 0 ? enumType
                              : (full.Contains("::") ? full.Split("::")[0] : "");
                    EnsureEnumMember(asset, full);
                    EnsureName(asset, full);
                    items.Add(new UAssetAPI.PropertyTypes.Objects.EnumPropertyData(
                        FName.FromString(asset, field))
                    { EnumType = FName.FromString(asset, et), Value = FName.FromString(asset, full) });
                }
                else
                {
                    items.Add(new UAssetAPI.PropertyTypes.Objects.NamePropertyData(
                        FName.FromString(asset, field))
                    { Value = FName.FromString(asset, v) });
                }
            }
            var old = row.Value.FirstOrDefault(x => x.Name.ToString() == field);
            if (old != null) row.Value.Remove(old);
            row.Value.Add(new ArrayPropertyData(FName.FromString(asset, field))
            {
                ArrayType = FName.FromString(asset, kind == "enum" ? "EnumProperty" : "NameProperty"),
                Value = items.ToArray(),
            });
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            Console.WriteLine("  " + wantRow + "." + field + " = [" + string.Join(", ", values) + "]");
            return 0;
        }
        Console.Error.WriteLine("  row '" + wantRow + "' not in this table");
        return 1;
    }



    // Write one PartValues entry on a vehicle row (MTVehicleRowPartValues), replacing any at that slot.
    //
    //     set-row-partvalues --uasset Vehicles_Biceps.uasset --row C0700_Tugboat --slot EMTVehiclePartSlot::Invalid
    //         --strings Boat --floats 1.619,0.125,... --vectors -1192:-597:-485;1352:597:300 [--int64s 0,8]
    //
    // The Boats plugin (moretuning-d8, 11 Nov 2026) reads a boat's physics from PartValues[Invalid]: a slot no part
    // fills, so the game never reads it. Shape as vanilla Longhorn_Rollback's PartValues[Attachment0].
    private static int SetRowPartValues(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"], slot = f["slot"];
        var inv = System.Globalization.CultureInfo.InvariantCulture;
        string[] Split(string k, char c) => (f.GetValueOrDefault(k, "") ?? "").Split(c, StringSplitOptions.RemoveEmptyEntries);
        DataTableExport? table = asset.Exports.OfType<DataTableExport>().FirstOrDefault();
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }
        var row = table.Table.Data.FirstOrDefault(r => r.Name.ToString() == wantRow);
        if (row == null) { Console.Error.WriteLine($"  row '{wantRow}' not in this table"); return 1; }
        foreach (var n in new[] { "PartValues", "MTVehicleRowPartValues", "FloatValues", "Int64Values", "StringValues", "VectorValues",
                                  "FloatProperty", "Int64Property", "StrProperty", "StructProperty", "Vector", "EnumProperty", "MapProperty",
                                  "ArrayProperty", "EMTVehiclePartSlot", slot })
            EnsureName(asset, n);
        EnsureEnumMember(asset, slot);
        FName N(string x) => FName.FromString(asset, x);
        ArrayPropertyData Arr(string name, string type, IEnumerable<PropertyData> items) =>
            new ArrayPropertyData(N(name)) { ArrayType = N(type), Value = items.ToArray() };
        int i = 0;
        var floats = Split("floats", ',').Select(x => (PropertyData)new FloatPropertyData(N((i++).ToString())) { Value = float.Parse(x, inv) }).ToList();
        i = 0;
        var ints = Split("int64s", ',').Select(x => (PropertyData)new Int64PropertyData(N((i++).ToString())) { Value = long.Parse(x, inv) }).ToList();
        i = 0;
        var strs = Split("strings", ',').Select(x => (PropertyData)new StrPropertyData(N((i++).ToString())) { Value = new FString(x) }).ToList();
        i = 0;
        var vecs = Split("vectors", ';').Select(x =>
        {
            var c = x.Split(':').Select(v => double.Parse(v, inv)).ToArray();
            var name = N((i++).ToString());
            return (PropertyData)new StructPropertyData(name, N("Vector"))
            { SerializeNone = true, Value = new List<PropertyData> { new VectorPropertyData(name) { Value = new FVector(c[0], c[1], c[2]) } } };
        }).ToList();
        var val = new StructPropertyData(N("PartValues"), N("MTVehicleRowPartValues"))
        {
            SerializeNone = true,
            Value = new List<PropertyData> { Arr("FloatValues", "FloatProperty", floats), Arr("Int64Values", "Int64Property", ints),
                                             Arr("StringValues", "StrProperty", strs), Arr("VectorValues", "StructProperty", vecs) }
        };
        var key = new EnumPropertyData(N("PartValues")) { Value = N(slot) };
        var map = row.Value.FirstOrDefault(x => x.Name.ToString() == "PartValues") as MapPropertyData;
        if (map == null)
        {
            map = new MapPropertyData(N("PartValues")) { KeyType = N("EnumProperty"), ValueType = N("StructProperty") };
            row.Value.Add(map);
        }
        foreach (var kv in map.Value.ToList())
            if (kv.Key is EnumPropertyData ek && ek.Value.ToString() == slot) map.Value.Remove(kv.Key);
        map.Value.Add(key, val);
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {wantRow}.PartValues[{slot}] = {strs.Count} str, {floats.Count} float, {ints.Count} int64, {vecs.Count} vec ({map.Value.Count} entries)");
        return 0;
    }

    // Remove entries from a MAP field on a DataTable row.
    //
    //     edit-row-map --uasset Vehicles_Truck.uasset --row Golima_Semi
    //         --field Parts --remove EMTVehiclePartSlot::Utility0,EMTVehiclePartSlot::Utility1
    //
    // --set "key=value" adds an entry, the value's type taken from the map:
    // Parts is enum->name, LevelRequirementToDrive (the skill level a vehicle
    // asks for) is enum->int.
    //
    // The row's Parts map is the FACTORY BUILD -- which part is fitted to each
    // slot when the vehicle is made. Golima arrives with Utility0 and Utility1
    // already holding its two cab boxes, and it is the only truck tested that
    // shows no Utility category at all. Every other lever has been tried and
    // shipped: sockets named Utility2..9, sockets named Utility0/Utility1,
    // SlotSupportedPartsQueries, cleared NotOptionalPartSlots, and unrestricted
    // parts that name the slots. All of them verified present in the winning
    // pak; none moved a number in the menu. A slot that is already filled by
    // the factory is what is left.
    private static int EditRowMap(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"], field = f["field"];
        var drop = (f.GetValueOrDefault("remove", "") ?? "")
            .Split(',', StringSplitOptions.RemoveEmptyEntries)
            .Select(x => x.Trim()).Where(x => x.Length > 0).ToHashSet();
        // --set "EMTVehiclePartSlot::Crane0=Winch_Tow_00": fit a part at the
        // factory. This is how Dory_Wrecker declares its SECOND winch slot --
        // Parts[Crane0] = Winch_Tow_00 with NotOptionalPartSlots left empty,
        // so the slot exists and stays swappable. The entry is cloned from one
        // already in the map so the key/value property shapes come out right.
        var sets = (f.GetValueOrDefault("set", "") ?? "")
            .Split(';', StringSplitOptions.RemoveEmptyEntries)
            .Select(x => x.Trim()).Where(x => x.Contains('=')).ToList();
        if (drop.Count == 0 && sets.Count == 0)
        { Console.Error.WriteLine("  nothing to --remove or --set"); return 1; }

        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }

        foreach (var row in table.Table.Data)
        {
            if (row.Name.ToString() != wantRow) continue;
            if (row.Value.FirstOrDefault(x => x.Name.ToString() == field)
                is not UAssetAPI.PropertyTypes.Objects.MapPropertyData map)
            {
                Console.Error.WriteLine($"  {wantRow} has no map field '{field}'");
                return 1;
            }
            int gone = 0;
            foreach (var kv in map.Value.ToList())
            {
                string key = kv.Key switch
                {
                    UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep => ep.Value.ToString(),
                    UAssetAPI.PropertyTypes.Objects.NamePropertyData np => np.Value.ToString(),
                    _ => kv.Key.RawValue?.ToString() ?? "",
                };
                if (!drop.Contains(key)) continue;
                map.Value.Remove(kv.Key);
                Console.WriteLine($"  {wantRow}.{field} -= {key}");
                gone++;
            }
            foreach (var spec in sets)
            {
                var kvs = spec.Split('=', 2);
                string k = kvs[0].Trim(), v = kvs[1].Trim();
                PropertyData? dk = null, dv = null;
                foreach (var kv in map.Value)
                    if (kv.Key is UAssetAPI.PropertyTypes.Objects.EnumPropertyData)
                    { dk = kv.Key; dv = kv.Value; break; }
                if (dk == null)
                { Console.Error.WriteLine($"  no enum-keyed entry in {field} to clone from"); return 1; }
                EnsureEnumMember(asset, k);
                EnsureName(asset, k);
                var nk = (UAssetAPI.PropertyTypes.Objects.EnumPropertyData)DeepCloneProp(dk);
                nk.Value = FName.FromString(asset, k);
                // the value's type follows the map: Parts is enum->name, LevelRequirementToDrive enum->int
                PropertyData nv;
                if (dv is UAssetAPI.PropertyTypes.Objects.IntPropertyData dvInt)
                {
                    if (!int.TryParse(v, out var iv))
                    { Console.Error.WriteLine($"  {field}[{k}]: '{v}' is not an int"); return 1; }
                    var ni = (UAssetAPI.PropertyTypes.Objects.IntPropertyData)DeepCloneProp(dvInt);
                    ni.Value = iv;
                    nv = ni;
                }
                else
                {
                    EnsureName(asset, v);
                    var nn = (UAssetAPI.PropertyTypes.Objects.NamePropertyData)DeepCloneProp(dv!);
                    nn.Value = FName.FromString(asset, v);
                    nv = nn;
                }
                foreach (var kv in map.Value.ToList())
                    if (kv.Key is UAssetAPI.PropertyTypes.Objects.EnumPropertyData ek
                        && ek.Value.ToString() == k)
                        map.Value.Remove(kv.Key);
                map.Value.Add(nk, nv);
                Console.WriteLine($"  {wantRow}.{field}[{k}] = {v}");
            }
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            Console.WriteLine($"  {wantRow}.{field}: removed {gone}, {map.Value.Count} entries");
            return 0;
        }
        Console.Error.WriteLine($"  row '{wantRow}' not in this table");
        return 1;
    }


    // Pin a vehicle's root physics mass and nudge its centre of mass.
    //
    //     set-body-mass --uasset V519CD4.uasset --export Body --mass 1187 --com 35:0:-15
    //
    // A Stinger-based car sets no mass on its root (MTVehicleRootComponent), so its weight falls out
    // of whatever collision the body mesh has, plus every fitted part's MassKg. A swapped body with
    // other hulls weighs something accidental. This writes BodyInstance{bOverrideMass,
    // MassInKgOverride, COMNudge} so the root is (real curb weight - parts), and the nudge moves the
    // centre of mass to the real front/rear split.
    private static int SetBodyMass(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string name = f.GetValueOrDefault("export", "Body") ?? "Body";
        var exp = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == name);
        if (exp == null) { Console.Error.WriteLine($"  no export '{name}'"); return 1; }
        foreach (var n in new[] { "BodyInstance", "bOverrideMass", "MassInKgOverride", "COMNudge", "Vector" }) EnsureName(asset, n);
        // edit the existing BodyInstance in place: vanilla Stinger's Mesh carries InertiaTensorScale beside its mass
        // and nudge, and replacing the struct dropped it
        var bi = exp.Data.OfType<StructPropertyData>().FirstOrDefault(p => p.Name.ToString() == "BodyInstance");
        if (bi == null) { bi = new StructPropertyData(FName.FromString(asset, "BodyInstance"), FName.FromString(asset, "BodyInstance")) { Value = new List<PropertyData>() }; exp.Data.Add(bi); }
        void Put(PropertyData p) { bi.Value.RemoveAll(x => x.Name.ToString() == p.Name.ToString()); bi.Value.Add(p); }
        Put(new BoolPropertyData(FName.FromString(asset, "bOverrideMass")) { Value = true });
        Put(new FloatPropertyData(FName.FromString(asset, "MassInKgOverride")) { Value = float.Parse(f["mass"], System.Globalization.CultureInfo.InvariantCulture) });
        if (f.TryGetValue("com", out var com))
        {
            var c = com.Split(':').Select(s => double.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            Put(new StructPropertyData(FName.FromString(asset, "COMNudge"), FName.FromString(asset, "Vector"))
            { Value = new List<PropertyData> { new VectorPropertyData(FName.FromString(asset, "COMNudge")) { Value = new FVector(c[0], c[1], c[2]) } } });
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name}.BodyInstance: mass {f["mass"]} kg" + (com != null ? $", COM nudge {com}" : ""));
        return 0;
    }

    // Add paint channels to a vehicle blueprint's CDO ColorSlots map.
    //
    //     add-color-slot --uasset V519CD4.uasset --from Body_1
    //         --add "Seat_01=Seat Outer=60:60:60;Seat_02=Seat Inner=140:140:140"
    //
    // Each key is a MATERIAL SLOT name on the car's meshes (vanilla: Body_01, Seat_01, Seat_02,
    // Window); the paint menu shows one colour per entry. Entries are cloned from --from, so the
    // struct shape (MTVehicleColorSlot) comes out right; the label becomes inline text.
    private static int AddColorSlot(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string from = f.GetValueOrDefault("from", "Body_1") ?? "Body_1";
        var specs = f["add"].Split(';', StringSplitOptions.RemoveEmptyEntries).Select(x => x.Trim()).Where(x => x != "-").ToList();     // "-": none (with --only 1, clears the map)
        var cdo = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("Default__"));
        var map = cdo?.Data.OfType<UAssetAPI.PropertyTypes.Objects.MapPropertyData>().FirstOrDefault(p => p.Name.ToString() == "ColorSlots");
        if (map == null) { Console.Error.WriteLine("  no ColorSlots map on the CDO"); return 1; }
        var src = map.Value.FirstOrDefault(kv => kv.Key is UAssetAPI.PropertyTypes.Objects.NamePropertyData n && n.Value.ToString() == from);
        if (src.Key == null) { Console.Error.WriteLine($"  ColorSlots has no '{from}' to clone"); return 1; }
        EnsureName(asset, "TextProperty");
        foreach (var spec in specs)
        {
            var parts = spec.Split('=');
            string key = parts[0], label = parts.Length > 1 ? parts[1] : parts[0];
            // colour r:g:b[:a][+slot+slot]: an alpha makes it a glass tint (bUseColorAlpha), +slots are painted with it (ExtraMaterialSlotNames)
            var col = (parts.Length > 2 ? parts[2] : "255:255:255").Split('+');
            var rgb = col[0].Split(':').Select(byte.Parse).ToArray();
            EnsureName(asset, key);
            foreach (var kv in map.Value.ToList())
                if (kv.Key is UAssetAPI.PropertyTypes.Objects.NamePropertyData kn && kn.Value.ToString() == key)
                    map.Value.Remove(kv.Key);
            var nk = (UAssetAPI.PropertyTypes.Objects.NamePropertyData)DeepCloneProp(src.Key);
            nk.Value = FName.FromString(asset, key);
            var nv = (StructPropertyData)DeepCloneProp(src.Value);
            for (int i = 0; i < nv.Value.Count; i++)
            {
                var p = nv.Value[i];
                // Inline culture-invariant text. Vanilla's own entries are StringTable-backed: keeping
                // that history with a new key showed <MISSING STRING TABLE ENTRY> in game (4 Nov 2026),
                // while a part row's inline label ("Soft Top") displayed correctly.
                if (p.Name.ToString() == "DisplayName" && p is TextPropertyData)
                    nv.Value[i] = new TextPropertyData(p.Name)
                    { HistoryType = TextHistoryType.None, CultureInvariantString = new FString(label), Flags = ETextFlag.CultureInvariant };
                else if (p.Name.ToString() == "DefaultColor" && p is StructPropertyData cs)
                    foreach (var c in cs.Value)
                        if (c is ColorPropertyData cp)
                            cp.Value = System.Drawing.Color.FromArgb(rgb.Length > 3 ? rgb[3] : 255, rgb[0], rgb[1], rgb[2]);
                if (rgb.Length > 3 && p is BoolPropertyData ba && p.Name.ToString() == "bUseColorAlpha") ba.Value = true;
                if (col.Length > 1 && p is ArrayPropertyData ex && p.Name.ToString() == "ExtraMaterialSlotNames")
                {
                    EnsureName(asset, "NameProperty");
                    ex.ArrayType = FName.FromString(asset, "NameProperty");
                    ex.Value = col.Skip(1).Select((x, j) => { EnsureName(asset, x); return (PropertyData)new UAssetAPI.PropertyTypes.Objects.NamePropertyData(FName.FromString(asset, j.ToString())) { Value = FName.FromString(asset, x) }; }).ToArray();
                }
            }
            map.Value.Add(nk, nv);
            Console.WriteLine($"  ColorSlots[{key}] = \"{label}\" ({string.Join(",", rgb)})");
        }
        // --only 1: drop every slot not in --add (a boat on a truck base: the truck's Body_01..Window slots
        // named nothing on the hull and showed as dead "Paint 1..7"; user round 7, 13 Nov 2026)
        if (f.GetValueOrDefault("only") == "1")
        {
            var keep = specs.Select(sp => sp.Split('=')[0]).ToHashSet();
            foreach (var kv in map.Value.ToList())
                if (kv.Key is UAssetAPI.PropertyTypes.Objects.NamePropertyData kn && !keep.Contains(kn.Value.ToString()))
                { map.Value.Remove(kv.Key); Console.WriteLine($"  ColorSlots[{kn.Value}] removed"); }
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }

    // Give a vehicle blueprint MTVehicleUtilitySlotComponent slots.
    //
    //     vehicle-utility-slot --uasset Golima_Semi.uasset --parent Body
    //         --add "Utility2:-270,0,80.6:0,180,0;Utility3:300,0,370"
    //
    // THE LAST MECHANISM. Everything a DataTable can say was shipped, verified
    // in the pak that wins on patch index, and changed nothing on Golima:
    // sockets named Utility2..9, sockets named Utility0/Utility1,
    // SlotSupportedPartsQueries, an emptied NotOptionalPartSlots, unrestricted
    // parts naming every slot, and finally emptying the two factory-filled
    // Utility entries out of the row's Parts map. The same parts visibly added
    // rows to the Dory-Wrecker and the Atlas 8x8, so the parts side works and
    // Golima specifically has no utility slot to put them in.
    //
    // 26 vanilla vehicle blueprints declare their slots as COMPONENTS instead
    // -- every Atlas, Jemusi, Kira, Kuda, Longhorn and Shobed. The component
    // carries PartSlot plus a relative transform, and its SCS node attaches it
    // to the native Body component. Atlas_6x4_Semi does this with no Utility
    // socket on any of its meshes and no query on its row, which makes it the
    // one worked example of a slot that exists because the BLUEPRINT says so.
    private static int VehicleUtilitySlot(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string parent = f.GetValueOrDefault("parent", "Body") ?? "Body";
        var specs = f["add"].Split(';', StringSplitOptions.RemoveEmptyEntries)
                     .Select(x => x.Trim()).Where(x => x.Length > 0).ToList();
        if (specs.Count == 0) { Console.Error.WriteLine("  nothing to --add"); return 1; }

        NormalExport? scs = null, sampleNode = null, sampleTpl = null, cdoExp = null;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (asset.Exports[i] is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.StartsWith("Default__", StringComparison.Ordinal)) cdoExp = ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) sampleTpl ??= ne;
        }
        if (scs == null || sampleNode == null || sampleTpl == null || cdoExp == null)
        { Console.Error.WriteLine("  no SCS / node / template / CDO to model on"); return 1; }

        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTVehicleUtilitySlotComponent", pkg,
                                  "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTVehicleUtilitySlotComponent", pkg,
                                  "/Script/MotorTown", "MTVehicleUtilitySlotComponent");
        foreach (var nm in new[] { "MTVehicleUtilitySlot", "PartSlot", "EMTVehiclePartSlot",
                                   "RelativeLocation", "RelativeRotation", "RelativeScale3D",
                                   "Vector", "Rotator", "ParentComponentOrVariableName",
                                   "bIsParentComponentNative", "InternalVariableName",
                                   "ComponentClass", "ComponentTemplate", "ChildNodes", parent })
            EnsureName(asset, nm);

        int added = 0;
        foreach (var spec in specs)
        {
            var bits = spec.Split(':');
            string slot = bits[0].Trim();
            if (!slot.Contains("::")) slot = "EMTVehiclePartSlot::" + slot;
            string varName = "MTVehicleUtilitySlot_" + bits[0].Trim();
            // Already there (a base cloned from an installed mod that adds the same slots): MOVE it to the given
            // seat rather than skip, so a DC_Utility_N socket still places it (Metro Box Van, 9 Nov 2026).
            var have = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == varName + "_GEN_VARIABLE");
            if (have != null)
            {
                var hl = (bits.Length > 1 ? bits[1] : "0,0,0").Split(',').Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                var hr = (bits.Length > 2 ? bits[2] : "0,0,0").Split(',').Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                EnsureName(asset, "RelativeLocation"); EnsureName(asset, "RelativeRotation"); EnsureName(asset, "Vector"); EnsureName(asset, "Rotator");
                have.Data.RemoveAll(p => p.Name.ToString() is "RelativeLocation" or "RelativeRotation");
                have.Data.Add(new UAssetAPI.PropertyTypes.Structs.StructPropertyData(FName.FromString(asset, "RelativeLocation"), FName.FromString(asset, "Vector"))
                { Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "RelativeLocation")) { Value = new FVector(hl[0], hl[1], hl[2]) } } });
                have.Data.Add(new UAssetAPI.PropertyTypes.Structs.StructPropertyData(FName.FromString(asset, "RelativeRotation"), FName.FromString(asset, "Rotator"))
                { Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.RotatorPropertyData(FName.FromString(asset, "RelativeRotation")) { Value = new FRotator(hr[0], hr[1], hr[2]) } } });
                Console.WriteLine($"  {varName} already present - moved"); added++; continue;
            }
            EnsureEnumMember(asset, slot);
            EnsureName(asset, slot);
            EnsureName(asset, varName);
            EnsureName(asset, varName + "_GEN_VARIABLE");
            EnsureName(asset, "SCS_Node_" + varName);

            var loc = (bits.Length > 1 ? bits[1] : "0,0,0").Split(',')
                        .Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            var rot = (bits.Length > 2 ? bits[2] : "0,0,0").Split(',')
                        .Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();

            var tpl = (NormalExport)CloneExport(sampleTpl, asset);
            tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
            tpl.ClassIndex = new FPackageIndex(cls);
            tpl.TemplateIndex = new FPackageIndex(cdo);
            // OuterIndex STAYS whatever the cloned sample had -- the CLASS
            // export, not the CDO. Pointing it at the CDO produced
            //   Missing Dependency, request for ...Default__Golima_Semi_C
            //   but it was still waiting for creation
            // on load: the CDO cannot be created until its outer children are,
            // and the SCS the CDO serialises now reaches back into them. Atlas
            // parents its utility component at export 6, Atlas_6x4_Semi_C,
            // while its CDO is export 1.
            tpl.ObjectFlags = EObjectFlags.RF_Public | EObjectFlags.RF_Transactional
                            | EObjectFlags.RF_ArchetypeObject;
            tpl.bNotForClient = false; tpl.bNotForServer = false;
            tpl.Extras = new byte[4];
            tpl.Data = new List<PropertyData>
            {
                new EnumPropertyData(FName.FromString(asset, "PartSlot"))
                { EnumType = FName.FromString(asset, "EMTVehiclePartSlot"),
                  Value = FName.FromString(asset, slot) },
                new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(
                    FName.FromString(asset, "RelativeLocation"))
                { Value = new FVector(loc[0], loc[1], loc[2]) },
                new UAssetAPI.PropertyTypes.Structs.RotatorPropertyData(
                    FName.FromString(asset, "RelativeRotation"))
                { Value = new FRotator(rot[0], rot[1], rot[2]) },
                new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(
                    FName.FromString(asset, "RelativeScale3D"))
                { Value = new FVector(1, 1, 1) },
            };
            asset.Exports.Add(tpl);
            int tplIdx = asset.Exports.Count;

            var node = (NormalExport)CloneExport(sampleNode, asset);
            node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
            node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
            node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
            void Put(PropertyData pd)
            {
                var old = node.Data.FirstOrDefault(x => x.Name.ToString() == pd.Name.ToString());
                if (old != null) node.Data.Remove(old);
                node.Data.Add(pd);
            }
            foreach (var q in node.Data.ToList())
            {
                switch (q.Name.ToString())
                {
                    case "VariableGuid" when q is StructPropertyData qg && qg.Value != null:
                        foreach (var g in qg.Value)
                            if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                        break;
                    case "ChildNodes" when q is ArrayPropertyData qa:
                        qa.Value = Array.Empty<PropertyData>(); break;
                }
            }
            Put(new ObjectPropertyData(FName.FromString(asset, "ComponentClass"))
            { Value = new FPackageIndex(cls) });
            Put(new ObjectPropertyData(FName.FromString(asset, "ComponentTemplate"))
            { Value = new FPackageIndex(tplIdx) });
            Put(new NamePropertyData(FName.FromString(asset, "ParentComponentOrVariableName"))
            { Value = FName.FromString(asset, parent) });
            Put(new BoolPropertyData(FName.FromString(asset, "bIsParentComponentNative"))
            { Value = true });
            Put(new NamePropertyData(FName.FromString(asset, "InternalVariableName"))
            { Value = FName.FromString(asset, varName) });
            asset.Exports.Add(node);
            int nodeIdx = asset.Exports.Count;

            int reg = 0;
            foreach (var q in scs.Data)
                if (q is ArrayPropertyData qa2
                    && (q.Name.ToString() == "RootNodes" || q.Name.ToString() == "AllNodes"))
                {
                    var list = (qa2.Value ?? Array.Empty<PropertyData>()).ToList();
                    list.Add(new ObjectPropertyData(qa2.Name) { Value = new FPackageIndex(nodeIdx) });
                    qa2.Value = list.ToArray();
                    reg++;
                }
            if (reg < 2)
            { Console.Error.WriteLine($"  {varName}: registered in {reg} of 2 arrays; refusing"); return 1; }
            Console.WriteLine($"  {varName} -> {slot} at ({loc[0]},{loc[1]},{loc[2]}) on {parent}");
            added++;
        }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {added} utility slot component(s) added");
        return 0;
    }


    // Add a child StaticMeshComponent to a vehicle blueprint.
    //
    //     vehicle-mesh-component --uasset Golima_Semi.uasset --output ...
    //         --name WinchMount --mesh /Game/Cars/Models/Dory/Wrecker_Crane
    //         --parent Mesh --loc -270,0,80 --rot 0,180,0
    //
    // Dory_Wrecker's second winch slot, copied field for field on Golima,
    // still did not appear: Parts[Crane0] = Winch_Tow_00, NotOptionalPartSlots
    // empty, no query, and a Crane0 socket on the body mesh. Parent class is
    // the same MTVehicleBaseBP_C on every vehicle checked. What is left is
    // WHERE the socket lives -- Dory keeps Crane0 on a separate child component,
    // Wrecker_Crane, a plain StaticMeshComponent attached to the native Mesh,
    // never on the body mesh itself.
    //
    // The template is cloned from a StaticMeshComponent the blueprint already
    // has, keeping its class, archetype and OUTER (the class export -- the CDO
    // as outer crashed the game at t=0 last time). Collision and overlap
    // settings ride along from that sample so a new mesh cannot start pushing
    // the truck around.
    // Add a wheel to a vehicle blueprint, the way vanilla CheetahMk1 adds its
    // third axle: an SCS MHWheelComponent template (outer = the class export,
    // archetype Default__MHWheelComponent) under the native Body, carrying a
    // WheelSlotIndex. Everything else -- tyre physics, springs, brake,
    // differential, mesh, scale -- is copied from an existing wheel override.
    //
    //     vehicle-add-wheel --uasset X --output Y --mappings M
    //         --from Wheel2 --name Wheel4 --slot 4 --loc -60,111.8,33
    private static int VehicleAddWheel(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string from = f.GetValueOrDefault("from", "Wheel2") ?? "Wheel2";
        string name = f["name"];
        int slot = int.Parse(f["slot"]);
        var loc = f["loc"].Split(',').Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        string parent = f.GetValueOrDefault("parent", "Body") ?? "Body";
        if (asset.Exports.Any(e => e.ObjectName.ToString() == name + "_GEN_VARIABLE"))
        { Console.WriteLine($"  {name} already present"); return 0; }

        NormalExport? scs = null, sampleNode = null, shell = null, src = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) shell ??= ne;
            else if (n == from) src = ne;
        }
        if (scs == null || sampleNode == null || shell == null || src == null || !src.ClassIndex.IsImport())
        { Console.Error.WriteLine($"  no SCS / node / template shell / wheel '{from}' to model on"); return 1; }

        var clsImp = src.ClassIndex.ToImport(asset);
        string clsPkg = clsImp.OuterIndex.ToImport(asset).ObjectName.ToString();
        int cdo = FindOrAddImport(asset, "Default__" + clsImp.ObjectName, clsImp.OuterIndex.Index, clsPkg, clsImp.ObjectName.ToString());
        foreach (var nm in new[] { name, name + "_GEN_VARIABLE", "SCS_Node_" + name, "WheelSlotIndex", "IntProperty",
                                   "RelativeLocation", "Vector", "ParentComponentOrVariableName", "bIsParentComponentNative",
                                   "InternalVariableName", "ComponentClass", "ComponentTemplate", parent })
            EnsureName(asset, nm);

        var tpl = (NormalExport)CloneExport(src, asset);
        tpl.ObjectName = FName.FromString(asset, name + "_GEN_VARIABLE");
        tpl.OuterIndex = shell.OuterIndex;                 // the class export, never the CDO
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.ObjectFlags = EObjectFlags.RF_Public | EObjectFlags.RF_Transactional | EObjectFlags.RF_ArchetypeObject;
        tpl.IsInheritedInstance = false; tpl.bNotAlwaysLoadedForEditorGame = false;
        var attach = tpl.Data.FirstOrDefault(x => x.Name.ToString() == "AttachParent") as ObjectPropertyData;
        tpl.Data.RemoveAll(x => x.Name.ToString() is "AttachParent" or "RelativeLocation" or "WheelSlotIndex");
        if (attach != null) tpl.CreateBeforeSerializationDependencies.RemoveAll(d => d.Index == attach.Value.Index);
        tpl.SerializationBeforeCreateDependencies = new List<FPackageIndex> { src.ClassIndex, new FPackageIndex(cdo) };
        tpl.CreateBeforeCreateDependencies = new List<FPackageIndex>(shell.CreateBeforeCreateDependencies);
        tpl.Data.Insert(0, new IntPropertyData(FName.FromString(asset, "WheelSlotIndex")) { Value = slot });
        tpl.Data.Add(new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "RelativeLocation"))
        { Value = new FVector(loc[0], loc[1], loc[2]) });
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + name);
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        node.Data.RemoveAll(x => x.Name.ToString() is "ComponentClass" or "ComponentTemplate" or "ParentComponentOrVariableName"
                                 or "bIsParentComponentNative" or "InternalVariableName" or "ChildNodes");
        foreach (var q in node.Data)
            if (q.Name.ToString() == "VariableGuid" && q is StructPropertyData qg && qg.Value != null)
                foreach (var g in qg.Value) if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
        node.Data.InsertRange(0, new PropertyData[] {
            new ObjectPropertyData(FName.FromString(asset, "ComponentClass")) { Value = src.ClassIndex },
            new ObjectPropertyData(FName.FromString(asset, "ComponentTemplate")) { Value = new FPackageIndex(tplIdx) },
            new NamePropertyData(FName.FromString(asset, "ParentComponentOrVariableName")) { Value = FName.FromString(asset, parent) },
            new BoolPropertyData(FName.FromString(asset, "bIsParentComponentNative")) { Value = true } });
        node.Data.Add(new NamePropertyData(FName.FromString(asset, "InternalVariableName")) { Value = FName.FromString(asset, name) });
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        int reg = 0;
        foreach (var q in scs.Data)
            if (q is ArrayPropertyData qa && (q.Name.ToString() is "RootNodes" or "AllNodes"))
            {
                var list = (qa.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(qa.Name) { Value = new FPackageIndex(nodeIdx) });
                qa.Value = list.ToArray(); reg++;
            }
        if (reg < 2) { Console.Error.WriteLine($"  {name}: registered in {reg} of 2 arrays; refusing"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name} (slot {slot}) from {from} at ({loc[0]},{loc[1]},{loc[2]}) on {parent}");
        return 0;
    }

    // Clone a blueprint-added component (an SCS *_GEN_VARIABLE template) under a new name, same parent,
    // with its own SCS node: a second pair of headlights (bHighBeamOnly) for pop-up high beams.
    //
    //     vehicle-clone-component --uasset X --output Y --mappings M
    //         --from HeadLight_Left_GEN_VARIABLE --name HighBeam_Left --loc 180,-60,62 [--bool bHighBeamOnly=1]
    private static int VehicleCloneComponent(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string from = f["from"], name = f["name"];
        if (asset.Exports.Any(e => e.ObjectName.ToString() == name + "_GEN_VARIABLE"))
        { Console.WriteLine($"  {name} already present"); return 0; }
        var srcTpl = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString() == from);
        var scs = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SimpleConstructionScript", StringComparison.Ordinal));
        int srcIdx = srcTpl == null ? -1 : asset.Exports.IndexOf(srcTpl) + 1;
        var srcNode = asset.Exports.OfType<NormalExport>().FirstOrDefault(e => e.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal)
            && e.Data.Any(p => p.Name.ToString() == "ComponentTemplate" && p is ObjectPropertyData o && o.Value.Index == srcIdx));
        if (srcTpl == null || scs == null || srcNode == null)
        { Console.Error.WriteLine($"  no SCS template '{from}' with its SCS node to clone"); return 1; }
        foreach (var nm in new[] { name, name + "_GEN_VARIABLE", "SCS_Node_" + name, "RelativeLocation", "Vector" }) EnsureName(asset, nm);

        var tpl = (NormalExport)CloneExport(srcTpl, asset);
        tpl.ObjectName = FName.FromString(asset, name + "_GEN_VARIABLE");
        tpl.Data = srcTpl.Data.Select(DeepCloneProp).ToList();
        if (f.TryGetValue("loc", out var ls))
        {
            var l = ls.Split(',').Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            tpl.Data.RemoveAll(p => p.Name.ToString() == "RelativeLocation");
            tpl.Data.Add(new UAssetAPI.PropertyTypes.Structs.StructPropertyData(FName.FromString(asset, "RelativeLocation"), FName.FromString(asset, "Vector"))
            { Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "RelativeLocation")) { Value = new FVector(l[0], l[1], l[2]) } } });
        }
        if (ApplyPathEdits(asset, tpl.Data, f) is string err) { Console.Error.WriteLine("  " + err); return 1; }
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(srcNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + name);
        node.Data = srcNode.Data.Select(DeepCloneProp).ToList();
        foreach (var q in node.Data)
        {
            if (q.Name.ToString() == "ComponentTemplate" && q is ObjectPropertyData ct) ct.Value = new FPackageIndex(tplIdx);
            else if (q.Name.ToString() == "InternalVariableName" && q is NamePropertyData iv) iv.Value = FName.FromString(asset, name);
            else if (q.Name.ToString() == "VariableGuid" && q is StructPropertyData qg && qg.Value != null)
                foreach (var g in qg.Value) if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
            else if (q.Name.ToString() == "ChildNodes" && q is ArrayPropertyData ca) ca.Value = Array.Empty<PropertyData>();
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;
        // register beside the source: in RootNodes if the source is a root, else in its parent's ChildNodes
        int reg = 0;
        foreach (var e in asset.Exports.OfType<NormalExport>())
            foreach (var q in e.Data)
                if (q is ArrayPropertyData qa && (q.Name.ToString() is "RootNodes" or "AllNodes" or "ChildNodes") && qa.Value != null
                    && qa.Value.OfType<ObjectPropertyData>().Any(o => o.Value.Index == asset.Exports.IndexOf(srcNode) + 1))
                {
                    qa.Value = qa.Value.Append(new ObjectPropertyData(qa.Name) { Value = new FPackageIndex(nodeIdx) }).ToArray(); reg++;
                }
        if (reg == 0) { Console.Error.WriteLine($"  {name}: source node is registered nowhere; refusing"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name} cloned from {from} ({reg} node list(s))");
        return 0;
    }

    private static int VehicleMeshComponent(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string name = f.GetValueOrDefault("name", "ExtraMesh") ?? "ExtraMesh";
        string meshPath = f["mesh"];
        // Git Bash rewrites a bare /Game/... argument into a Windows path
        // ("C:/Program Files/Git/Game/..."), and an import written from that
        // is a package nothing can load. Refuse anything not rooted in /.
        if (!meshPath.StartsWith("/", StringComparison.Ordinal))
        {
            Console.Error.WriteLine($"  --mesh must be a /Game/... package path, got '{meshPath}'"
                                    + " (from Git Bash, prefix the command with MSYS_NO_PATHCONV=1)");
            return 2;
        }
        string parent = f.GetValueOrDefault("parent", "Mesh") ?? "Mesh";
        double[] V3(string key, string def) => (f.GetValueOrDefault(key, def) ?? def).Split(',')
            .Select(x => double.Parse(x, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        var loc = V3("loc", "0,0,0");
        var rot = V3("rot", "0,0,0");

        if (asset.Exports.Any(e => e.ObjectName.ToString() == name + "_GEN_VARIABLE"))
        { Console.WriteLine($"  {name} already present"); return 0; }

        // --sample NAME picks the template to model on. Without it the first
        // StaticMeshComponent wins, and on the Atlas semis that is the FRAME
        // (6x4_Semi_GEN_VARIABLE), whose body carries the truck's own mass
        // settings -- not something to copy onto an invisible socket carrier.
        //
        // --sample-from PATH takes that template from ANOTHER blueprint. Hana
        // and Ranch have no StaticMeshComponent template at all, so there is
        // nothing local to clone. The export SHELL still comes from this
        // blueprint (flags, outer = the class export); only the property
        // values are borrowed, and every name in them is re-bound to this
        // asset's name map.
        string wantSample = f.GetValueOrDefault("sample", "") ?? "";
        UAsset donor = f.TryGetValue("sample-from", out var sfp) && !string.IsNullOrWhiteSpace(sfp)
            ? new UAsset(sfp, EngineVer, LoadMappings(f["mappings"])) : asset;
        bool borrowed = !ReferenceEquals(donor, asset);

        NormalExport? scs = null, sampleNode = null, shell = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) shell ??= ne;
        }
        NormalExport? sampleTpl = null;
        foreach (var e in donor.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (wantSample.Length > 0) { if (n == wantSample) { sampleTpl = ne; break; } continue; }
            if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal) && ne.ClassIndex.IsImport()
                && ne.ClassIndex.ToImport(donor).ObjectName.ToString() == "StaticMeshComponent")
            { sampleTpl = ne; break; }
        }
        if (scs == null || sampleNode == null || sampleTpl == null || (borrowed && shell == null))
        { Console.Error.WriteLine("  no SCS / node / StaticMeshComponent template to model on"
                                  + (wantSample.Length > 0 ? $" (--sample {wantSample} not found)" : "")); return 1; }

        string leaf = meshPath[(meshPath.LastIndexOf('/') + 1)..];
        int meshPkg = FindOrAddImport(asset, meshPath, 0, "/Script/CoreUObject", "Package");
        int meshObj = FindOrAddImport(asset, leaf, meshPkg, "/Script/Engine", "StaticMesh");
        foreach (var nm in new[] { name, name + "_GEN_VARIABLE", "SCS_Node_" + name, "StaticMesh",
                                   "RelativeLocation", "RelativeRotation", "Vector", "Rotator",
                                   "ParentComponentOrVariableName", "bIsParentComponentNative",
                                   "InternalVariableName", "ComponentClass", "ComponentTemplate",
                                   parent })
            EnsureName(asset, nm);

        var tpl = (NormalExport)CloneExport(borrowed ? shell! : sampleTpl, asset);
        tpl.ObjectName = FName.FromString(asset, name + "_GEN_VARIABLE");
        tpl.Extras = sampleTpl.Extras != null ? (byte[])sampleTpl.Extras.Clone() : new byte[4];
        if (borrowed)
        {
            int eng = FindOrAddImport(asset, "/Script/Engine", 0, "/Script/CoreUObject", "Package");
            tpl.ClassIndex = new FPackageIndex(
                FindOrAddImport(asset, "StaticMeshComponent", eng, "/Script/CoreUObject", "Class"));
            tpl.TemplateIndex = new FPackageIndex(
                FindOrAddImport(asset, "Default__StaticMeshComponent", eng, "/Script/Engine", "StaticMeshComponent"));
        }
        var data = new List<PropertyData>
        {
            new ObjectPropertyData(FName.FromString(asset, "StaticMesh"))
            { Value = new FPackageIndex(meshObj) },
            new UAssetAPI.PropertyTypes.Structs.VectorPropertyData(FName.FromString(asset, "RelativeLocation"))
            { Value = new FVector(loc[0], loc[1], loc[2]) },
            new UAssetAPI.PropertyTypes.Structs.RotatorPropertyData(FName.FromString(asset, "RelativeRotation"))
            { Value = new FRotator(rot[0], rot[1], rot[2]) },
        };
        foreach (var keep in new[] { "BodyInstance", "bGenerateOverlapEvents",
                                     "bCanEverAffectNavigation", "ComponentTags" })
        {
            var src = sampleTpl.Data.FirstOrDefault(x => x.Name.ToString() == keep);
            if (src == null) continue;
            var copy = DeepCloneProp(src);
            if (borrowed) RebindNames(copy, asset);
            data.Add(copy);
        }
        // --no-collision: this component exists to CARRY A SOCKET and nothing
        // else. Measured 9 Sep: Dory's crane mesh attached with the hook
        // lever's QueryOnly/Interaction body gave Golima its second winch and
        // also pushed the truck forward -- the mesh was sunk 132 cm into the
        // underside to land its Crane0 on the rear point, right where the
        // truck's own traces run.
        if (f.ContainsKey("no-collision"))
        {
            EnsureName(asset, "NoCollision");
            EnsureName(asset, "ECollisionEnabled::NoCollision");
            bool hit = false;
            foreach (var pd in data)
                if (pd.Name.ToString() == "BodyInstance" && pd is StructPropertyData bi && bi.Value != null)
                    foreach (var q in bi.Value)
                    {
                        if (q.Name.ToString() == "CollisionEnabled" && q is EnumPropertyData ce)
                        {
                            string cur = ce.Value?.ToString() ?? "";
                            string nv = cur.Contains("::") ? cur[..(cur.LastIndexOf("::") + 2)] + "NoCollision"
                                                           : "NoCollision";
                            EnsureName(asset, nv);
                            ce.Value = FName.FromString(asset, nv); hit = true;
                        }
                        else if (q.Name.ToString() == "CollisionProfileName" && q is NamePropertyData cp)
                            cp.Value = FName.FromString(asset, "NoCollision");
                    }
            if (!hit) { Console.Error.WriteLine("  --no-collision: sample has no BodyInstance.CollisionEnabled to set"); return 1; }
            Console.WriteLine("  collision: NoCollision");
        }
        // --weld-ghost: a body that exists ONLY so things weld through it.
        //
        // MTWinchComponent is itself a StaticMeshComponent, spawned onto the
        // component that owns the slot's socket. On a component with a physics
        // body (the truck's Mesh, Dory's Wrecker_Crane: ECC_Vehicle, 400 kg)
        // the winch WELDS into the vehicle's rigid body and cannot collide
        // with it. On a NoCollision or QueryOnly carrier there is no body to
        // weld to, the winch becomes its own physics object inside the truck,
        // and it pushes the truck -- measured 10 Sep, at X -270 and X -330,
        // with a tow hook and with a plain winch alike.
        //
        // So: PhysicsOnly (a body exists, welding happens), every listed
        // channel Ignore (the borrowed mesh, which may be sunk into the
        // underside, touches nothing), and a 10 kg mass override so an
        // invisible mesh cannot add its own volume's weight to the truck.
        if (f.ContainsKey("weld-ghost"))
        {
            var biProp = data.FirstOrDefault(x => x.Name.ToString() == "BodyInstance") as StructPropertyData;
            if (biProp?.Value == null) { Console.Error.WriteLine("  --weld-ghost: sample has no BodyInstance"); return 1; }
            string Swap(string cur, string leaf) => cur.Contains("::") ? cur[..(cur.LastIndexOf("::") + 2)] + leaf : leaf;
            int ignored = 0; bool enabledSet = false;
            foreach (var q in biProp.Value)
            {
                if (q.Name.ToString() == "CollisionEnabled" && q is EnumPropertyData ce)
                { var nv = Swap(ce.Value?.ToString() ?? "", "PhysicsOnly"); EnsureName(asset, nv); ce.Value = FName.FromString(asset, nv); enabledSet = true; }
                else if (q.Name.ToString() == "CollisionProfileName" && q is NamePropertyData cp)
                { EnsureName(asset, "Custom"); cp.Value = FName.FromString(asset, "Custom"); }
                else if (q.Name.ToString() == "CollisionResponses" && q is StructPropertyData cr && cr.Value != null)
                    foreach (var arr in cr.Value.OfType<ArrayPropertyData>())
                        foreach (var ch in (arr.Value ?? Array.Empty<PropertyData>()).OfType<StructPropertyData>())
                            foreach (var r in ch.Value ?? new List<PropertyData>())
                                if (r.Name.ToString() == "Response" && r is EnumPropertyData re)
                                { var nv = Swap(re.Value?.ToString() ?? "", "ECR_Ignore"); EnsureName(asset, nv); re.Value = FName.FromString(asset, nv); ignored++; }
            }
            if (!enabledSet) { Console.Error.WriteLine("  --weld-ghost: no CollisionEnabled in sample BodyInstance"); return 1; }
            EnsureName(asset, "bOverrideMass"); EnsureName(asset, "MassInKgOverride");
            biProp.Value.RemoveAll(x => x.Name.ToString() is "bOverrideMass" or "MassInKgOverride");
            biProp.Value.Add(new FloatPropertyData(FName.FromString(asset, "MassInKgOverride")) { Value = 10f });
            biProp.Value.Add(new BoolPropertyData(FName.FromString(asset, "bOverrideMass")) { Value = true });
            Console.WriteLine($"  collision: PhysicsOnly weld-ghost, {ignored} channel(s) Ignore, 10 kg");
        }
        // --hidden: nobody should SEE the socket carrier either. It is a borrowed
        // mesh positioned only so its socket lands on the right point, which
        // can leave most of it sunk into the truck -- visible from outside,
        // and exactly what gave the first working winch test away.
        if (f.ContainsKey("hidden"))
        {
            foreach (var (pn, pv) in new[] { ("bVisible", false), ("bHiddenInGame", true), ("CastShadow", false) })
            {
                EnsureName(asset, pn);
                data.RemoveAll(x => x.Name.ToString() == pn);
                data.Add(new BoolPropertyData(FName.FromString(asset, pn)) { Value = pv });
            }
            Console.WriteLine("  visibility: hidden, no shadow");
        }
        tpl.Data = data;
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + name);
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        void Put(PropertyData pd)
        {
            var old = node.Data.FirstOrDefault(x => x.Name.ToString() == pd.Name.ToString());
            if (old != null) node.Data.Remove(old);
            node.Data.Add(pd);
        }
        foreach (var q in node.Data.ToList())
        {
            if (q.Name.ToString() == "VariableGuid" && q is StructPropertyData qg && qg.Value != null)
                foreach (var g in qg.Value)
                    if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
            if (q.Name.ToString() == "ChildNodes" && q is ArrayPropertyData qa)
                qa.Value = Array.Empty<PropertyData>();
        }
        Put(new ObjectPropertyData(FName.FromString(asset, "ComponentClass")) { Value = tpl.ClassIndex });
        Put(new ObjectPropertyData(FName.FromString(asset, "ComponentTemplate")) { Value = new FPackageIndex(tplIdx) });
        // --parent-node NAME attaches under a component this blueprint's own construction
        // script adds (Boom3 under Boom2): the node joins that node's ChildNodes, not the roots.
        string? parentNode = f.TryGetValue("parent-node", out var pnv) ? pnv : null;
        if (parentNode == null)
        {
            Put(new NamePropertyData(FName.FromString(asset, "ParentComponentOrVariableName"))
            { Value = FName.FromString(asset, parent) });
            Put(new BoolPropertyData(FName.FromString(asset, "bIsParentComponentNative")) { Value = true });
        }
        else
            node.Data.RemoveAll(x => x.Name.ToString() == "ParentComponentOrVariableName"
                                     || x.Name.ToString() == "bIsParentComponentNative");
        Put(new NamePropertyData(FName.FromString(asset, "InternalVariableName"))
        { Value = FName.FromString(asset, name) });
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        int reg = 0;
        foreach (var q in scs.Data)
            if (q is ArrayPropertyData qa2 && ((q.Name.ToString() == "RootNodes" && parentNode == null)
                                            || q.Name.ToString() == "AllNodes"))
            {
                var list = (qa2.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(qa2.Name) { Value = new FPackageIndex(nodeIdx) });
                qa2.Value = list.ToArray();
                reg++;
            }
        if (parentNode != null)
        {
            var pnode = asset.Exports.OfType<NormalExport>().FirstOrDefault(e =>
                e.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal)
                && e.Data.OfType<NamePropertyData>().Any(p => p.Name.ToString() == "InternalVariableName"
                                                          && p.Value.ToString() == parentNode));
            if (pnode == null) { Console.Error.WriteLine($"  --parent-node {parentNode}: no such construction node"); return 1; }
            var kids = pnode.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "ChildNodes");
            if (kids == null)
            {
                EnsureName(asset, "ChildNodes");
                EnsureName(asset, "ObjectProperty");
                kids = new ArrayPropertyData(FName.FromString(asset, "ChildNodes"))
                { ArrayType = FName.FromString(asset, "ObjectProperty"), Value = Array.Empty<PropertyData>() };
                pnode.Data.Add(kids);
            }
            kids.Value = (kids.Value ?? Array.Empty<PropertyData>())
                .Append(new ObjectPropertyData(kids.Name) { Value = new FPackageIndex(nodeIdx) }).ToArray();
            reg++;
        }
        if (reg < 2) { Console.Error.WriteLine($"  registered in {reg} of 2 arrays; refusing"); return 1; }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {name}: StaticMeshComponent {meshPath} on {parent} at ({loc[0]},{loc[1]},{loc[2]})"
                          + $"  [cloned from {sampleTpl.ObjectName}]");
        return 0;
    }


    // Rename a socket on a StaticMesh.
    //
    //     rename-mesh-socket --uasset SM_CraneCarrier_1.uasset --from Crane0 --to Crane1
    //
    // The rear winch carrier that works is Dory's Wrecker_Crane mesh, whose only
    // crane socket is Crane0. A left and right winch need carriers answering to
    // Crane1 and Crane2 -- the same proven mesh, collision and all, with nothing
    // changed but the socket's name. Done through UAssetAPI rather than as a
    // same-length byte patch, because the name map carries hashes a byte edit
    // would leave stale.
    private static int RenameMeshSocket(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string from = f["from"], to = f["to"];
        EnsureName(asset, to);
        int hit = 0;
        foreach (var e in asset.Exports)
            if (e is NormalExport ne)
                foreach (var pd in ne.Data)
                    if (pd.Name.ToString() == "SocketName" && pd is NamePropertyData np
                        && np.Value.ToString() == from)
                    { np.Value = FName.FromString(asset, to); hit++; }
        if (hit == 0) { Console.Error.WriteLine($"  no socket named {from}"); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  socket {from} -> {to} ({hit})");
        return 0;
    }


    // Move or rotate a socket a StaticMesh ALREADY has.
    //
    //     set-mesh-socket --uasset Wrecker_Crane.uasset --name Crane1 --loc -271.8,-60,213.3
    //
    // Measured 10 Sep: the game reads edits to a mesh's EXISTING cooked sockets --
    // renaming Dory's Crane0 to Crane9 removed the rear winch on every truck -- but
    // ignores sockets ADDED to it, even ordered first, registered as a dependency and
    // byte-identical in structure. So new winch points are made by repurposing the
    // sockets a mesh already has: rename them, then move them here. Dory's Utility0 and
    // Utility1 sit at the mesh origin with no stored location at all, so the property is
    // added when the cook left it out as a default.
    private static int SetMeshSocket(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string want = f["name"];
        string locArg = f.GetValueOrDefault("loc", "") ?? "";
        string rotArg = f.GetValueOrDefault("rot", "") ?? "";
        double[] Triple(string v) => v.Split(',')
            .Select(x => double.Parse(x.Trim(), System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        int hit = 0;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            bool named = ne.Data.Any(pd => pd.Name.ToString() == "SocketName"
                                           && pd is NamePropertyData sn && sn.Value.ToString() == want);
            if (!named) continue;
            void Put(string prop, string type, double[] v, int after)
            {
                ne.Data.RemoveAll(pd => pd.Name.ToString() == prop);
                int i = Math.Min(after + 1, ne.Data.Count);
                ne.Data.Insert(i, MathStruct(asset, prop, type, v[0], v[1], v[2]));
            }
            int nameAt = ne.Data.FindIndex(pd => pd.Name.ToString() == "SocketName");
            if (locArg.Length > 0) Put("RelativeLocation", "Vector", Triple(locArg), nameAt);
            if (rotArg.Length > 0)
            {
                int locAt = ne.Data.FindIndex(pd => pd.Name.ToString() == "RelativeLocation");
                Put("RelativeRotation", "Rotator", Triple(rotArg), locAt >= 0 ? locAt : nameAt);
            }
            hit++;
        }
        if (hit == 0) { Console.Error.WriteLine("  no socket named " + want); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine("  socket " + want + ":" + (locArg.Length > 0 ? " loc (" + locArg + ")" : "")
                          + (rotArg.Length > 0 ? " rot (" + rotArg + ")" : ""));
        return 0;
    }

    private static int SetRowSlots(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string wantRow = f["row"], field = f["field"];
        var add = f.GetValueOrDefault("add", "").Split(',', StringSplitOptions.RemoveEmptyEntries)
                   .Select(x => x.Trim()).Where(x => x.Length > 0).ToList();
        // --clear writes the set EMPTY. Needed because the set is what marks a
        // slot MANDATORY, and a mandatory slot is the one difference left
        // between Golima (no Utility category) and the Atlas 8x8 (which has
        // one): both carry the socket, the SlotSupportedPartsQueries entry and
        // now parts naming the slot, but Golima also lists Utility0 and
        // Utility1 in NotOptionalPartSlots and Atlas lists nothing.
        bool clear = f.ContainsKey("clear");
        if (add.Count == 0 && !clear) { Console.Error.WriteLine("  nothing to --add"); return 1; }

        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }

        foreach (var nm in add) EnsureName(asset, nm);
        EnsureName(asset, field);
        EnsureName(asset, "EnumProperty");

        foreach (var row in table.Table.Data)
        {
            if (row.Name.ToString() != wantRow) continue;
            var cur = row.Value.FirstOrDefault(p => p.Name.ToString() == field);
            var have = new List<PropertyData>();
            string enumType = add.Count > 0 && add[0].Contains("::")
                            ? add[0].Split("::")[0] : "EMTVehiclePartSlot";
            EnsureName(asset, enumType);
            if (!clear && cur is UAssetAPI.PropertyTypes.Objects.SetPropertyData sp
                && sp.Value != null)
                have.AddRange(sp.Value);
            var already = have.OfType<UAssetAPI.PropertyTypes.Objects.EnumPropertyData>()
                              .Select(x => x.Value.ToString()).ToHashSet();
            foreach (var nm in add)
            {
                if (already.Contains(nm)) { Console.WriteLine($"  {nm} already present"); continue; }
                have.Add(new UAssetAPI.PropertyTypes.Objects.EnumPropertyData(
                    FName.FromString(asset, field))
                { EnumType = FName.FromString(asset, enumType), Value = FName.FromString(asset, nm) });
            }
            if (cur != null) row.Value.Remove(cur);
            row.Value.Add(new UAssetAPI.PropertyTypes.Objects.SetPropertyData(
                FName.FromString(asset, field))
            { ArrayType = FName.FromString(asset, "EnumProperty"), Value = have.ToArray() });
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            Console.WriteLine($"  {wantRow}.{field} = {{{string.Join(", ", have.OfType<UAssetAPI.PropertyTypes.Objects.EnumPropertyData>().Select(x => x.Value.ToString()))}}}");
            return 0;
        }
        Console.Error.WriteLine($"  row '{wantRow}' not in this table");
        return 1;
    }


    // Give a vehicle an interactable exposing one or more interaction types.
    //
    //     vehicle-interactable --uasset Crany.uasset --name CraneControl
    //                          --types "Crane0_In,Crane0_Out"
    //
    // Crany has a crane SEAT and no crane INTERACTION. GolimaRotator, whose
    // crane works, carries CraneInteraction_L and _R as dedicated components;
    // Crany's only interactables are DriverSeatInteractable and
    // PassengerSeatInteractable. EMotorTownInteractableType has Crane0_In (50)
    // and Crane0_Out (51) -- the winch in/out for crane slot 0, which is the
    // slot the vehicle now declares -- and nothing on the vehicle exposes them.
    private static int VehicleInteractable(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string varName = f.GetValueOrDefault("name", "MTInteractableExtra");
        var types = f["types"].Split(',', StringSplitOptions.RemoveEmptyEntries)
                     .Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();

        NormalExport scs = null, sampleNode = null, sampleTpl = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n == varName + "_GEN_VARIABLE")
            { Console.WriteLine("  " + varName + " already present"); return 0; }
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) sampleTpl ??= ne;
        }
        if (scs == null || sampleNode == null || sampleTpl == null)
        { Console.Error.WriteLine("  no SCS/node/template to model on"); return 1; }

        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTInteractableComponent", pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTInteractableComponent", pkg,
                                  "/Script/MotorTown", "MTInteractableComponent");
        foreach (var nm in new[] { varName, varName + "_GEN_VARIABLE", "SCS_Node_" + varName,
                                   "InteractionParams", "InteractionType", "MTInteractionParams",
                                   "bHideOnList", "StructProperty" })
            EnsureName(asset, nm);
        foreach (var t in types) EnsureName(asset, t);

        var prm = new ArrayPropertyData(FName.FromString(asset, "InteractionParams"))
        { ArrayType = FName.FromString(asset, "StructProperty") };
        prm.Value = types.Select(t => (PropertyData)new StructPropertyData(
                FName.FromString(asset, "InteractionParams"),
                FName.FromString(asset, "MTInteractionParams"))
        {
            Value = new List<PropertyData> {
                // BARE member name: a byte index inside a struct, the same
                // serialization the fuel pump slots use.
                new EnumPropertyData(FName.FromString(asset, "InteractionType")) {
                    EnumType = FName.FromString(asset, "EMotorTownInteractableType"),
                    Value    = FName.FromString(asset, t) },
                new BoolPropertyData(FName.FromString(asset, "bHideOnList")) { Value = false },
            }
        }).ToArray();

        var tpl = (NormalExport)CloneExport(sampleTpl, asset);
        tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.Data = new List<PropertyData> { prm };
        tpl.Extras = new byte[4];
        tpl.bNotForClient = false; tpl.bNotForServer = true;
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        foreach (var q in node.Data)
        {
            switch (q.Name.ToString())
            {
                case "ComponentTemplate" when q is ObjectPropertyData qo:
                    qo.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when q is ObjectPropertyData qc:
                    qc.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when q is NamePropertyData qn:
                    qn.Value = FName.FromString(asset, varName); break;
                case "VariableGuid" when q is StructPropertyData qg && qg.Value != null:
                    foreach (var g in qg.Value)
                        if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when q is ArrayPropertyData qa:
                    qa.Value = Array.Empty<PropertyData>(); break;
            }
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        int reg = 0;
        foreach (var q in scs.Data)
            if (q is ArrayPropertyData qa2
                && (q.Name.ToString() == "RootNodes" || q.Name.ToString() == "AllNodes"))
            {
                var list = (qa2.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(qa2.Name) { Value = new FPackageIndex(nodeIdx) });
                qa2.Value = list.ToArray();
                reg++;
            }
        if (reg < 2) { Console.Error.WriteLine($"  registered in {reg} of 2 arrays; refusing"); return 1; }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  + {varName} exposing {string.Join(", ", types)}");
        return 0;
    }


    // Give a vehicle's crane an actual Winch object to drive.
    //
    // MTCraneComponent has a Winch ObjectProperty and Crany never sets it. The
    // symptom that names the cause: the rope's tension refreshes the moment the
    // controller is picked up and never changes in between. So tension IS
    // computed -- on discrete interaction events -- and nothing updates it
    // per-frame. A crane with a null Winch has nothing to tick.
    //
    // MTWinchComponent is a real class (StaticMeshComponent, 20 properties), so
    // it can be added like any other component and the crane pointed at it,
    // rather than waiting for one the vehicle's Blueprint never spawns.
    private static int VehicleCraneWinch(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string varName = f.GetValueOrDefault("name", "MTWinch");
        string craneName = f.GetValueOrDefault("crane", "MTCrane_GEN_VARIABLE");

        NormalExport scs = null, sampleNode = null, sampleTpl = null, crane = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n == varName + "_GEN_VARIABLE")
            { Console.WriteLine("  " + varName + " already present"); return 0; }
            if (n == craneName) crane = ne;
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) sampleTpl ??= ne;
        }
        if (crane == null) { Console.Error.WriteLine($"  no '{craneName}' on this vehicle"); return 1; }
        if (scs == null || sampleNode == null || sampleTpl == null)
        { Console.Error.WriteLine("  no SCS/node/template to model on"); return 1; }

        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTWinchComponent", pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTWinchComponent", pkg,
                                  "/Script/MotorTown", "MTWinchComponent");
        foreach (var nm in new[] { varName, varName + "_GEN_VARIABLE", "SCS_Node_" + varName, "Winch" })
            EnsureName(asset, nm);

        var tpl = (NormalExport)CloneExport(sampleTpl, asset);
        tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.Data = new List<PropertyData>();      // everything at its default
        tpl.Extras = new byte[] { 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0 };
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        foreach (var q in node.Data)
        {
            switch (q.Name.ToString())
            {
                case "ComponentTemplate" when q is ObjectPropertyData qo:
                    qo.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when q is ObjectPropertyData qc:
                    qc.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when q is NamePropertyData qn:
                    qn.Value = FName.FromString(asset, varName); break;
                case "VariableGuid" when q is StructPropertyData qg && qg.Value != null:
                    foreach (var g in qg.Value)
                        if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when q is ArrayPropertyData qa:
                    qa.Value = Array.Empty<PropertyData>(); break;
            }
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        int reg = 0;
        foreach (var q in scs.Data)
            if (q is ArrayPropertyData qa2
                && (q.Name.ToString() == "RootNodes" || q.Name.ToString() == "AllNodes"))
            {
                var list = (qa2.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(qa2.Name) { Value = new FPackageIndex(nodeIdx) });
                qa2.Value = list.ToArray();
                reg++;
            }
        if (reg < 2) { Console.Error.WriteLine($"  registered in {reg} of 2 arrays; refusing"); return 1; }

        // The point of the whole exercise: the crane now has something to tick.
        var w = crane.Data.FirstOrDefault(q => q.Name.ToString() == "Winch");
        if (w is ObjectPropertyData wop) wop.Value = new FPackageIndex(tplIdx);
        else crane.Data.Add(new ObjectPropertyData(FName.FromString(asset, "Winch"))
        { Value = new FPackageIndex(tplIdx) });

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  + {varName} (MTWinchComponent), and {craneName}.Winch -> #{tplIdx}");
        return 0;
    }

    private static int DumpEnum(string[] args)
    {
        var f = ParseFlags(args);
        var maps = LoadMappings(f["mappings"]);

        void Print(string name)
        {
            Console.WriteLine($"== {name} ==");
            foreach (var v in maps.EnumMap[name].Values.OrderBy(v => v.Key))
                Console.WriteLine($"   {v.Key,3} = {v.Value}");
        }

        // --member finds the enum that CONTAINS a value. That is the common
        // direction when reading an asset: it shows "Tanker_FuelPump" and
        // never names the type the value belongs to.
        if (f.TryGetValue("member", out var mem))
        {
            foreach (var kv in maps.EnumMap)
                if (kv.Value.Values.Any(v => string.Equals(v.Value, mem, StringComparison.OrdinalIgnoreCase)))
                { Print(kv.Key); return 0; }
            Console.Error.WriteLine($"  no enum contains a member named '{mem}'");
            return 1;
        }

        string want = f["enum"];
        var hit = maps.EnumMap.Keys.FirstOrDefault(k => k == want)
               ?? maps.EnumMap.Keys.FirstOrDefault(k => k.EndsWith("." + want, StringComparison.Ordinal))
               ?? maps.EnumMap.Keys.FirstOrDefault(k => k.Contains(want, StringComparison.OrdinalIgnoreCase));
        if (hit == null)
        {
            Console.Error.WriteLine($"  no enum matching '{want}'");
            return 1;
        }
        Print(hit);
        return 0;
    }


    // Dump a single DataTable row's full property tree. Used to inspect
    // rows whose declaration is non-obvious from the catalog alone --
    // e.g., vehicles that declare utility slots only via the
    // SlotSupportedPartsQueries map on the row, with no
    // MTVehicleUtilitySlotComponent anywhere in the BP.
    //
    //     dump-row --uasset Vehicles_Trailers.uasset --row Trailer_Carry
    //              --mappings MotorTown719.usmap
    private static int DumpRow(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string want = f["row"];
        bool deep = f.ContainsKey("deep");
        foreach (var e in asset.Exports)
        {
            if (e is not UAssetAPI.ExportTypes.DataTableExport dte) continue;
            foreach (var r in dte.Table.Data)
            {
                if (r.Name.ToString() != want) continue;
                Console.WriteLine($"== row {r.Name} ==");
                foreach (var p in r.Value)
                {
                    if (deep) DumpField(p, "  ");
                    else Console.WriteLine($"  prop: {p.Name} ({p.GetType().Name})");
                }
                return 0;
            }
        }
        Console.Error.WriteLine($"  no row named '{want}'");
        return 1;
    }


    //   --mappings <usmap> --class <Name> [--all]
    // unversioned-header --mappings X --class C --props a,b,c  -> hex header bytes
    private static int PrintUnversionedHeader(string[] args)
    {
        var f = ParseFlags(args);
        var h = UnversionedHeader(LoadMappings(f["mappings"]), f["class"], f["props"].Split(','));
        Console.WriteLine(Convert.ToHexString(h).ToLowerInvariant());
        return 0;
    }

    private static int DumpSchema(string[] args)
    {
        var f = ParseFlags(args);
        var maps = LoadMappings(f["mappings"]);
        string want = f.GetValueOrDefault("class", "");
        int shown = 0;
        foreach (var kv in maps.Schemas)
        {
            if (!string.IsNullOrEmpty(want)
                && !kv.Key.Contains(want, StringComparison.OrdinalIgnoreCase)) continue;
            var s = kv.Value;
            Console.WriteLine($"== {kv.Key} (super={s.SuperType}, {s.PropCount} props) ==");
            foreach (var p in s.Properties)
                Console.WriteLine($"   [{p.Value.SchemaIndex}] {p.Value.Name} : {p.Value.PropertyData?.Type}{(p.Value.PropertyData is UsmapStructData sd ? " " + sd.StructType : "")}");
            shown++;
            if (shown >= 6 && !f.ContainsKey("all")) break;
        }
        if (shown == 0) Console.Error.WriteLine($"  no schema matching '{want}'");
        return 0;
    }

    // Un-hide every vehicle in a Vehicles* DataTable and drop the role and
    // part restrictions, so a player can buy and fit anything the game
    // actually ships. Port of DoubleEconomy/VehicleBulk/run.py, with the
    // same rules:
    //   bHidden / bDisabled  -> false        (deprecated stock becomes stock)
    //   was hidden           -> bIsRaceCar   (marks what used to be locked)
    //   taxi / limo / bus    -> true         (no role gating)
    //   Not*PartTypes        -> emptied      (fit any part)
    //   CompanyAIConditionUsageMultiplier[Offroad] -> tunable
    // Police vehicles are deliberately LEFT ALONE: they stay unbuyable, and
    // the map hands them out through spawn points instead.
    //
    //   --uasset <in> --output <out> --mappings <usmap>
    //   [--ai-mult 0.25] [--ai-mult-offroad 0.4] [--include-police]
    private static int UnlockVehicles(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        float aiMult = float.Parse(f.GetValueOrDefault("ai-mult", "0.25"));
        float aiOff = float.Parse(f.GetValueOrDefault("ai-mult-offroad", "0.4"));
        bool inclPolice = f.ContainsKey("include-police");

        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport"); return 1; }

        int unlocked = 0, touched = 0, police = 0;
        foreach (var row in table.Table.Data)
        {
            // Police detection: the gameplay tag is authoritative, the name
            // is the fallback for rows whose container we cannot read.
            bool isPolice = row.Name.ToString()
                .Contains("Police", StringComparison.OrdinalIgnoreCase);
            foreach (var p in row.Value)
            {
                if (p.Name.ToString() != "GameplayTags" || p is not StructPropertyData sp) continue;
                foreach (var sub in sp.Value ?? new List<PropertyData>())
                    if ((sub.RawValue?.ToString() ?? "").Contains("Police",
                            StringComparison.OrdinalIgnoreCase)) isPolice = true;
            }
            if (isPolice && !inclPolice) { police++; continue; }

            bool wasLocked = false;
            foreach (var p in row.Value)
            {
                var n = p.Name.ToString();
                if ((n == "bHidden" || n == "bDisabled") && p is BoolPropertyData b && b.Value)
                    wasLocked = true;
            }
            foreach (var p in row.Value)
            {
                switch (p.Name.ToString())
                {
                    case "bHidden":
                    case "bDisabled":
                        if (p is BoolPropertyData off) off.Value = false;
                        break;
                    case "bIsTaxiable":
                    case "bIsLimoable":
                    case "bIsBusable":
                        if (p is BoolPropertyData on) on.Value = true;
                        break;
                    case "bIsRaceCar":
                        if (wasLocked && p is BoolPropertyData rc) rc.Value = true;
                        break;
                    case "NotSupportedPartTypes":
                    case "NotOptionalPartTypes":
                        if (p is ArrayPropertyData ap) ap.Value = Array.Empty<PropertyData>();
                        break;
                    // NotOptionalPartSlots is NOT cleared. Those two are lists of
                    // part TYPES a vehicle refuses, so emptying them is purely
                    // permissive. This one is a list of SLOTS, and on Golima it
                    // holds Utility0 and Utility1 -- its cab inventory mounts.
                    // Wiping it took those away on every vehicle in the game, and
                    // it is why adding slots to Golima produced a set containing
                    // only the new ones. Capitalist Economy's own script clears
                    // the two type lists and deliberately leaves this alone.
                    case "CompanyAIConditionUsageMultiplier":
                        if (p is FloatPropertyData f1) f1.Value = aiMult;
                        break;
                    case "CompanyAIConditionUsageMultiplierOffroad":
                        if (p is FloatPropertyData f2) f2.Value = aiOff;
                        break;
                }
            }
            touched++;
            if (wasLocked) { unlocked++; Console.WriteLine($"    unlocked {row.Name}"); }
        }
        asset.Write(f["output"]);
        Console.WriteLine($"  {Path.GetFileName(f["uasset"])}: {touched} row(s) opened up, "
                          + $"{unlocked} previously locked, {police} police left alone");
        return 0;
    }

    // Row names plus chosen scalar fields from any DataTable. Generic
    // counterpart to dump-cargo-row: that one dumps a single row in full,
    // this walks the whole table so you can diff it against something else.
    //   --uasset <X.uasset> --mappings <usmap> [--fields A,B,C]
    // Prints "<row>\t<A>\t<B>..." — soft-object fields print their path.

    // Shared deep clone for property trees. The original lived as a local
    // function inside mutate-cargos; row cloning needs the same thing.
    private static PropertyData DeepCloneProp(PropertyData p)
    {
        var c = (PropertyData)p.Clone();
        if (c is StructPropertyData scp && scp.Value != null)
            scp.Value = scp.Value.Select(DeepCloneProp).ToList();
        else if (c is ArrayPropertyData acp && acp.Value != null)
            acp.Value = acp.Value.Select(DeepCloneProp).ToArray();
        else if (c is MapPropertyData mcp && mcp.Value != null)
        {
            var newMap = new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>();
            foreach (var kv in mcp.Value)
                newMap.Add(DeepCloneProp(kv.Key), DeepCloneProp(kv.Value));
            mcp.Value = newMap;
        }
        return c;
    }

    // Clone one vehicle DataTable row into a new row, applying field overrides
    // and repointing VehicleClass at a mod-shipped class. The row NAME is
    // free-form -- unlike a BP class name, which byte-rename forces to the
    // source's length -- so Spawn_<new_id> can be spelled however you like.
    private static int CloneVehicleRow(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string baseRow = f["base"], newRow = f["new-id"];
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport"); return 1; }

        StructPropertyData? src = null;
        foreach (var row in table.Table.Data)
            if (row.Name.ToString() == baseRow) { src = row; break; }
        if (src == null) { Console.Error.WriteLine($"  base row '{baseRow}' not found"); return 1; }
        // REPLACE, never skip. The mod's own table is the input on any build
        // after the first, so skipping an existing row means every later edit
        // to vehicles.json is silently ignored -- a display name or a changed
        // Cost would never reach the game and the build would look fine.
        int existing = -1;
        for (int i = 0; i < table.Table.Data.Count; i++)
            if (table.Table.Data[i].Name.ToString() == newRow) { existing = i; break; }

        var clone = (StructPropertyData)DeepCloneProp(src);
        EnsureName(asset, newRow);
        clone.Name = FName.FromString(asset, newRow);

        // Repoint the class. Without this the new row drives the SAME actor as
        // the base and every modification to the cloned class is invisible.
        if (f.TryGetValue("class-path", out var clsPath) && !string.IsNullOrWhiteSpace(clsPath))
        {
            EnsureName(asset, clsPath);
            foreach (var pd in clone.Value)
                if (pd.Name.ToString() == "VehicleClass" && pd is SoftObjectPropertyData sop)
                {
                    sop.Value = new FSoftObjectPath(
                        new FTopLevelAssetPath(FName.FromString(asset, clsPath),
                                               FName.FromString(asset, clsPath[(clsPath.LastIndexOf('/') + 1)..] + "_C")),
                        new FString(""));
                    Console.WriteLine($"  VehicleClass -> {clsPath}");
                }
        }

        // Display name. VehicleName is a TextProperty pointing into a
        // StringTable ("Vista_VehicleName"), so a cloned row shows the BASE
        // car's name in the dealership. Rewriting it as CultureInvariant
        // inline text bypasses the table lookup entirely -- the same trick the
        // delivery point labels use on PointName. VehicleName2 is the
        // MTTextByTexts variant the newer UI reads; set both or the two
        // screens disagree.
        if (f.TryGetValue("display-name", out var disp) && !string.IsNullOrWhiteSpace(disp))
        {
            TextPropertyData InlineText(FName n) => new TextPropertyData(n)
            {
                HistoryType = TextHistoryType.None,
                CultureInvariantString = new FString(disp),
                Flags = ETextFlag.CultureInvariant,
            };
            EnsureName(asset, "VehicleName");
            EnsureName(asset, "Texts");
            EnsureName(asset, "TextProperty");
            bool named = false;
            for (int i = 0; i < clone.Value.Count; i++)
            {
                var pd = clone.Value[i];
                if (pd.Name.ToString() == "VehicleName")
                {
                    clone.Value[i] = InlineText(FName.FromString(asset, "VehicleName"));
                    named = true;
                }
                else if (pd.Name.ToString() == "VehicleName2" && pd is StructPropertyData vn2)
                {
                    foreach (var inner in vn2.Value ?? new List<PropertyData>())
                        if (inner is ArrayPropertyData ap && inner.Name.ToString() == "Texts")
                        {
                            ap.Value = new PropertyData[] { InlineText(FName.FromString(asset, "Texts")) };
                            ap.ArrayType = FName.FromString(asset, "TextProperty");
                            named = true;
                        }
                }
            }
            Console.WriteLine(named ? $"  display name -> \"{disp}\""
                                    : "  WARN: no VehicleName/VehicleName2 on the row");
        }

        // Field overrides, "Name=Value,Name=Value". Typed off whatever the row
        // already holds, so a float stays a float.
        foreach (var kv in (f.GetValueOrDefault("set", "") ?? "")
                     .Split(',', StringSplitOptions.RemoveEmptyEntries))
        {
            var bits = kv.Split('=', 2);
            if (bits.Length != 2) continue;
            string fn = bits[0].Trim(), fv = bits[1].Trim();
            bool hit = false;
            foreach (var pd in clone.Value)
            {
                if (pd.Name.ToString() != fn) continue;
                hit = true;
                switch (pd)
                {
                    case IntPropertyData ip when int.TryParse(fv, out var iv): ip.Value = iv; break;
                    case Int64PropertyData lp when long.TryParse(fv, out var lv): lp.Value = lv; break;
                    case FloatPropertyData fp when float.TryParse(fv, out var vv): fp.Value = vv; break;
                    case BoolPropertyData bp: bp.Value = fv is "1" or "true" or "True"; break;
                    case EnumPropertyData ep:      // VehicleType=Motorhome: the row's own Type:: prefix kept (camper, 7 Nov 2026)
                        string cur = ep.Value?.ToString() ?? "";
                        string full = fv.Contains("::") || !cur.Contains("::") ? fv : cur[..(cur.LastIndexOf("::") + 2)] + fv;
                        EnsureName(asset, full); ep.Value = FName.FromString(asset, full); break;
                    // GameplayTags=+Vehicle.EV|Vehicle.Foo appends, without "+" replaces ("|" as "," splits --set):
                    // vanilla EVs carry Vehicle.EV on the row (Pulse, EVan; Teslas, 11 Nov 2026)
                    case StructPropertyData tsp when fn == "GameplayTags":
                        var gtc = tsp.Value?.OfType<UAssetAPI.PropertyTypes.Structs.GameplayTagContainerPropertyData>().FirstOrDefault();
                        if (gtc == null) { Console.Error.WriteLine("  WARN: GameplayTags has no tag container"); break; }
                        bool add = fv.StartsWith('+');
                        var tags = (add ? gtc.Value?.Select(t => t.ToString()) ?? Enumerable.Empty<string>() : Enumerable.Empty<string>())
                            .Concat(fv.TrimStart('+').Split('|', StringSplitOptions.RemoveEmptyEntries)).Distinct().ToList();
                        foreach (var t in tags) EnsureName(asset, t);
                        gtc.Value = tags.Select(t => FName.FromString(asset, t)).ToArray();
                        break;
                    default:
                        Console.Error.WriteLine($"  WARN: {fn} is {pd.GetType().Name} — not settable here");
                        break;
                }
                Console.WriteLine($"  {fn} = {fv}");
            }
            if (!hit) Console.Error.WriteLine($"  WARN: field '{fn}' not on row '{baseRow}' — ignored");
        }

        if (existing >= 0) table.Table.Data[existing] = clone;
        else table.Table.Data.Add(clone);
        // --only: the output carries just the new row -- a DataTableFramework channel
        // file (/Game/DataTableFramework/Vehicles/ChNNNN), built on a vanilla table as template.
        if (f.ContainsKey("only"))
        {
            // --only a,b: also keep rows cloned earlier into this same file (a mod table with several cars).
            var keep = new HashSet<string>(f["only"].Split(',', StringSplitOptions.RemoveEmptyEntries)) { newRow };
            table.Table.Data = table.Table.Data.Where(r => keep.Contains(r.Name.ToString())).ToList();
            // A mod table must be a PLAIN DataTable. Vehicles.uasset (the row source) is a
            // CompositeDataTable, which rebuilds its rows from ParentTables at load and throws
            // its own away -- so a cloned-from-composite table loaded with the row gone.
            foreach (var imp in asset.Imports)
            {
                string n = imp.ObjectName.ToString();
                if (n == "CompositeDataTable" || n == "Default__CompositeDataTable")
                {
                    string nn = n.Replace("CompositeDataTable", "DataTable");
                    EnsureName(asset, nn);
                    imp.ObjectName = FName.FromString(asset, nn);
                }
                if (imp.ClassName.ToString() == "CompositeDataTable")
                {
                    EnsureName(asset, "DataTable");
                    imp.ClassName = FName.FromString(asset, "DataTable");
                }
            }
            table.Data.RemoveAll(p => p.Name.ToString() == "ParentTables");
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {(existing >= 0 ? "refreshed" : "cloned")} row {baseRow} -> {newRow} "
                          + $"({table.Table.Data.Count} rows total)");
        return 0;
    }

    // Rewire a cloned vehicle class's drivetrain.
    //
    // Three shapes, selected by flags:
    //
    //   (default)        SPOOL. Every wheel on the one differential the driven
    //                    pair already used. Adds no components.
    //   --each-set-awd   Front and rear each get their OWN differential. The
    //                    existing one becomes the rear; the front is cloned
    //                    from it so inertia and the data asset carry over.
    //   --center-diff    Adds a centre differential that front and rear both
    //                    feed. This is vanilla's shape: Neo has Wheel0/1 ->
    //                    DifferentialF, Wheel2/3 -> DifferentialR, F and R ->
    //                    DifferentialC.
    //
    // Adding a differential means adding a Blueprint component: a
    // <Name>_GEN_VARIABLE template, an SCS_Node pointing at it with a fresh
    // VariableGuid, and that node registered in SimpleConstructionScript's
    // RootNodes AND AllNodes. Miss either array and the component is never


    // Say which liquids a vehicle's tanker cargo space will ACCEPT.
    //
    // Two different gates, and both have to open. MTTankerFuelPumpComponent's
    // Slots decide what a vehicle can DISPENSE; AllowedFuelTypes on its cargo
    // space decides what it can RECEIVE. Give a tanker a Water pump slot and
    // nothing else and a hydrant still refuses it with "wrong fuel type",
    // because the tank has no opinion recorded and the class default does not
    // include water.
    //
    // The fire engine is the worked example: its cargo space carries exactly
    // one AllowedFuelTypes entry, Water, which is why it can be filled from a
    // hydrant and why nothing else can.
    private static int VehicleCargoFuels(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var types = f.GetValueOrDefault("types", "Water").Split(',')
                     .Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();
        string wantSpace = f.GetValueOrDefault("space-type", "Tanker");

        EnsureName(asset, "AllowedFuelTypes");
        EnsureName(asset, "EMTFuelType");
        // QUALIFIED here, "EMTFuelType::Water", not the bare "Water" the pump
        // slots take. The two are serialized differently and want opposite
        // spellings: a slot's FuelType is a byte index resolved against the
        // usmap's member list, so a qualified name there throws outright,
        // while AllowedFuelTypes is an array of FNames and vanilla writes
        // them qualified. Bare names here serialize fine and the game then
        // cannot resolve them, which it reports as "wrong fuel type" at the
        // pump -- a silent write, a wrong read, and nothing in between.
        foreach (var t in types) EnsureName(asset, "EMTFuelType::" + t);

        int touched = 0;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            // Only the cargo spaces of the requested kind. A vehicle can carry
            // several spaces and a box or a flatbed has no business accepting
            // a liquid.
            var st = ne.Data.FirstOrDefault(p => p.Name.ToString() == "CargoSpaceType");
            if (st is not EnumPropertyData ep || ep.Value.Value.Value != wantSpace) continue;

            var arr = new ArrayPropertyData(FName.FromString(asset, "AllowedFuelTypes"))
            { ArrayType = FName.FromString(asset, "EnumProperty") };
            arr.Value = types.Select(t => (PropertyData)new EnumPropertyData(
                FName.FromString(asset, "AllowedFuelTypes"))
            {
                EnumType = FName.FromString(asset, "EMTFuelType"),
                Value    = FName.FromString(asset, "EMTFuelType::" + t)
            }).ToArray();

            var cur = ne.Data.FirstOrDefault(p => p.Name.ToString() == "AllowedFuelTypes");
            if (cur != null) ne.Data.Remove(cur);
            ne.Data.Add(arr);
            touched++;
            Console.WriteLine($"  {ne.ObjectName}: AllowedFuelTypes = {string.Join(", ", types)}");
        }
        if (touched == 0)
        {
            // Not fatal. A vehicle can be a tanker in every way that matters
            // and still not say so here -- Kira_Tanker carries liquids in game
            // with no CargoSpaceType serialized at all, inheriting it from its
            // class. Failing the build over that would block the eight vehicles
            // this DID work on.
            Console.Error.WriteLine("  no cargo space with CargoSpaceType=" + wantSpace
                                  + " on " + Path.GetFileNameWithoutExtension(f["uasset"])
                                  + " - it may inherit one; left unchanged");
            return 0;
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }



    // Give a vehicle a hydraulic constraint between two of its components.
    //
    // Crany's boom moves but pulls nothing: it is driven kinematically by
    // MTCraneComponent, whose Winch property is never set, so the rope is
    // decoration and raising the arm applies no force to whatever is hooked.
    // Every wrecker that DOES lift -- Brutus_Wrecker with 4, GolimaRotator
    // with 24 -- builds its arm out of MTConstraintComponent instead, and
    // tension is then a physical consequence rather than something to author.
    //
    // The shape is copied from Brutus_Wrecker, which is the closest working
    // example in scale. Its rotating joints are the simple case and the one
    // worth starting from:
    //
    //     UpperArm <-> Mesh       bHydraulic, AngularSpeed 0.015
    //     LowerArm <-> UpperArm   bHydraulic, AngularSpeed 0.05
    //
    // Note what is NOT there: no OverridePos2. An angular constraint just
    // names two components, which matters because Crany's booms carry no
    // authored transforms at all -- MTCraneComponent positions them from
    // BoomParams lengths at runtime, so there is no pivot geometry to hang a
    // linear constraint off yet.
    private static int VehicleConstraint(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string n1 = f["component1"], n2 = f["component2"];
        string varName = f.GetValueOrDefault("name", "Constraint_" + n1);
        var ic = System.Globalization.CultureInfo.InvariantCulture;
        float angSpeed = float.Parse(f.GetValueOrDefault("angular-speed", "0.03"), ic);

        NormalExport scs = null, sampleNode = null, sampleTpl = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n == varName + "_GEN_VARIABLE")
            { Console.WriteLine("  " + varName + " already present - nothing to do"); return 0; }
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) sampleTpl ??= ne;
        }
        if (scs == null || sampleNode == null || sampleTpl == null)
        {
            Console.Error.WriteLine("  need a SimpleConstructionScript, an SCS_Node and a "
                                  + "_GEN_VARIABLE to model the constraint on");
            return 1;
        }

        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTConstraintComponent", pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTConstraintComponent", pkg,
                                  "/Script/MotorTown", "MTConstraintComponent");

        foreach (var nm in new[] { varName, varName + "_GEN_VARIABLE", "SCS_Node_" + varName,
                                   "bHydraulic", "AngularSpeed", "ComponentName1", "ComponentName2",
                                   "ComponentName", "ConstrainComponentPropName", n1, n2 })
            EnsureName(asset, nm);

        StructPropertyData Side(string prop, string comp) =>
            new StructPropertyData(FName.FromString(asset, prop),
                                   FName.FromString(asset, "ConstrainComponentPropName"))
            {
                Value = new List<PropertyData> {
                    new NamePropertyData(FName.FromString(asset, "ComponentName"))
                        { Value = FName.FromString(asset, comp) } }
            };

        var tpl = (NormalExport)CloneExport(sampleTpl, asset);
        tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        tpl.Data = new List<PropertyData> {
            new BoolPropertyData(FName.FromString(asset, "bHydraulic")) { Value = true },
            new FloatPropertyData(FName.FromString(asset, "AngularSpeed")) { Value = angSpeed },
            Side("ComponentName1", n1),
            Side("ComponentName2", n2),
        };
        tpl.Extras = new byte[4];
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        node.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
        foreach (var p in node.Data)
        {
            switch (p.Name.ToString())
            {
                case "ComponentTemplate" when p is ObjectPropertyData op:
                    op.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when p is ObjectPropertyData cp:
                    cp.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when p is NamePropertyData np:
                    np.Value = FName.FromString(asset, varName); break;
                case "VariableGuid" when p is StructPropertyData gp && gp.Value != null:
                    foreach (var gg in gp.Value)
                        if (gg is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when p is ArrayPropertyData cn:
                    cn.Value = Array.Empty<PropertyData>(); break;
            }
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        int reg = 0;
        foreach (var p in scs.Data)
            if (p is ArrayPropertyData ap
                && (p.Name.ToString() == "RootNodes" || p.Name.ToString() == "AllNodes"))
            {
                var list = (ap.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(ap.Name) { Value = new FPackageIndex(nodeIdx) });
                ap.Value = list.ToArray();
                reg++;
            }
        if (reg < 2)
        {
            Console.Error.WriteLine("  registered in " + reg + " of 2 node arrays - the constraint "
                                  + "would not be constructed; refusing to write");
            return 1;
        }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  + {varName}: {n1} <-> {n2}, hydraulic, angular speed {angSpeed}");
        return 0;
    }


    // Give a vehicle the tanker fuel pump, so it can refuel others.
    //
    // What separates the Brutus fire engine from the 30ft tanker trailer is
    // one component: MTTankerFuelPumpComponent. bHasFuelPump on the DataTable
    // row only advertises it -- set that alone and nothing happens, because
    // the flag describes a component that has to exist on the Blueprint.
    //
    // The component builds its own interaction point at runtime from
    // InteractionMeshRelativeLocation, so no hatch mesh has to be modelled or
    // copied across. Slots is the only thing worth authoring: an array of
    // MTFuelPumpSlot carrying one FuelType each, which is how a tanker ends up
    // able to dispense more than one liquid. EMTFuelType has exactly two
    // members, Gasoline and Diesel -- water is not one of them, so a water
    // tanker cannot be built this way.
    private static int VehicleFuelPump(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string varName = f.GetValueOrDefault("name", "MTTankerFuelPump");
        var fuels = f.GetValueOrDefault("fuel-types", "Diesel").Split(',')
                     .Select(x => x.Trim()).Where(x => x.Length > 0).ToArray();

        NormalExport scs = null, sampleNode = null, sampleTpl = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            if (n == varName + "_GEN_VARIABLE")
            { Console.WriteLine("  " + varName + " already present - nothing to do"); return 0; }
            if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
            else if (n.StartsWith("SCS_Node", StringComparison.Ordinal)) sampleNode ??= ne;
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)) sampleTpl ??= ne;
        }
        if (scs == null || sampleNode == null || sampleTpl == null)
        {
            Console.Error.WriteLine("  need a SimpleConstructionScript, an SCS_Node and a "
                                  + "_GEN_VARIABLE to model the new component on");
            return 1;
        }

        // Imports for a C++ component class: the module package, the class and
        // its CDO, shaped exactly as the fire engine carries them.
        int pkg = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
        int cls = FindOrAddImport(asset, "MTTankerFuelPumpComponent", pkg, "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__MTTankerFuelPumpComponent", pkg,
                                  "/Script/MotorTown", "MTTankerFuelPumpComponent");

        foreach (var nm in new[] { varName, varName + "_GEN_VARIABLE", "SCS_Node_" + varName,
                                   "Slots", "FuelType", "MTFuelPumpSlot", "EMTFuelType" })
            EnsureName(asset, nm);

        var slots = new ArrayPropertyData(FName.FromString(asset, "Slots"))
        { ArrayType = FName.FromString(asset, "StructProperty") };
        var items = new List<PropertyData>();
        foreach (var ft in fuels)
        {
            // The BARE member name, not "EMTFuelType::Diesel". Unversioned
            // enums serialise as a byte index that UAssetAPI resolves by
            // matching this string against the usmap's enum member list, and
            // the usmap stores members unqualified.
            EnsureName(asset, ft);
            items.Add(new StructPropertyData(FName.FromString(asset, "Slots"),
                                             FName.FromString(asset, "MTFuelPumpSlot"))
            {
                Value = new List<PropertyData> {
                    new EnumPropertyData(FName.FromString(asset, "FuelType")) {
                        EnumType = FName.FromString(asset, "EMTFuelType"),
                        Value    = FName.FromString(asset, ft) }
                }
            });
        }
        slots.Value = items.ToArray();

        // Template: an existing component's skeleton, so outer, flags and
        // extras are already right for this asset, re-pointed at the new class.
        var tpl = (NormalExport)CloneExport(sampleTpl, asset);
        tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
        tpl.ClassIndex = new FPackageIndex(cls);
        tpl.TemplateIndex = new FPackageIndex(cdo);
        // Must exist on BOTH sides. The skeleton is whatever component came
        // first in the asset, and a cosmetic one -- a blinker light -- is
        // marked bNotForServer, which would leave a dedicated server with no
        // pump at all while clients drew one. The fire engine's own pump
        // carries both flags false.
        tpl.bNotForServer = false;
        tpl.bNotForClient = false;
        // Extras must match the CLASS, not whichever component was cloned for
        // its skeleton. A scene or primitive component carries 16 bytes here; a
        // plain ActorComponent, which this is, carries 4. Inheriting 16 makes
        // the export header claim twelve bytes more than the loader reads and
        // the game dies on load with "Serial size mismatch: Got 46, Expected
        // 58" -- 58 - 46 being exactly that 16 - 4. Whether it happened at all
        // depended on which component sorted first in the asset, so it hit two
        // of nine vehicles and looked random. The fire engine's own pump
        // carries four zero bytes.
        tpl.Extras = new byte[4];
        tpl.Data = new List<PropertyData> { slots };
        if (f.TryGetValue("rel-x", out var rx))
        {
            EnsureName(asset, "InteractionMeshRelativeLocation");
            EnsureName(asset, "Vector");
            var ic = System.Globalization.CultureInfo.InvariantCulture;
            double X = double.Parse(rx, ic);
            double Y = double.Parse(f.GetValueOrDefault("rel-y", "0"), ic);
            double Z = double.Parse(f.GetValueOrDefault("rel-z", "0"), ic);
            tpl.Data.Add(new StructPropertyData(
                FName.FromString(asset, "InteractionMeshRelativeLocation"),
                FName.FromString(asset, "Vector"))
            {
                Value = new List<PropertyData> {
                    new VectorPropertyData(FName.FromString(asset, "InteractionMeshRelativeLocation"))
                        { Value = new FVector(X, Y, Z) } }
            });
            Console.WriteLine("  interaction point at (" + X + ", " + Y + ", " + Z + ")");
        }
        asset.Exports.Add(tpl);
        int tplIdx = asset.Exports.Count;

        var node = (NormalExport)CloneExport(sampleNode, asset);
        node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
        node.bNotForServer = false;
        node.bNotForClient = false;
        node.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
        foreach (var p in node.Data)
        {
            switch (p.Name.ToString())
            {
                case "ComponentTemplate" when p is ObjectPropertyData op:
                    op.Value = new FPackageIndex(tplIdx); break;
                case "ComponentClass" when p is ObjectPropertyData cp:
                    cp.Value = new FPackageIndex(cls); break;
                case "InternalVariableName" when p is NamePropertyData np:
                    np.Value = FName.FromString(asset, varName); break;
                case "VariableGuid" when p is StructPropertyData gp && gp.Value != null:
                    foreach (var g in gp.Value)
                        if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
                    break;
                case "ChildNodes" when p is ArrayPropertyData cn:
                    cn.Value = Array.Empty<PropertyData>(); break;
            }
        }
        asset.Exports.Add(node);
        int nodeIdx = asset.Exports.Count;

        // BOTH arrays. RootNodes alone leaves the component unconstructed and
        // nothing warns about it.
        int reg = 0;
        foreach (var p in scs.Data)
            if (p is ArrayPropertyData ap
                && (p.Name.ToString() == "RootNodes" || p.Name.ToString() == "AllNodes"))
            {
                var list = (ap.Value ?? Array.Empty<PropertyData>()).ToList();
                list.Add(new ObjectPropertyData(ap.Name) { Value = new FPackageIndex(nodeIdx) });
                ap.Value = list.ToArray();
                reg++;
            }
        if (reg < 2)
        {
            Console.Error.WriteLine("  registered in " + reg + " of 2 node arrays - the component "
                                  + "would not be constructed; refusing to write");
            return 1;
        }


        // The pump also needs an INTERACTION, or nothing can use it.
        //
        // MTTankerFuelPumpComponent holds the fuel; MTInteractableComponent
        // with an InteractionParams entry of Tanker_FuelPump is what exposes
        // it. All three vanilla pump vehicles carry both -- Brutus_Tanker,
        // Brutus_FireEngine and Jemusi_Tanker -- and a tanker with the
        // component but no interaction is refused by a hydrant with "wrong
        // fuel type", which reads like a fuel problem and is not one.
        //
        // Mirrors vanilla's shape exactly, including bNotForServer, which is
        // TRUE here where it was false on the pump. Extras is 4 bytes, as for
        // any non-primitive component.
        // Reuse the vehicle's existing interactable when it has one. Most
        // trailers already carry an MTInteractable for the hitch, with no
        // InteractionParams at all -- adding a second component would leave
        // the pump exposed by neither, so the entry goes onto the one that is
        // already there.
        var haveInteractable = asset.Exports.OfType<NormalExport>()
            .FirstOrDefault(e => e.ObjectName.ToString() == "MTInteractable_GEN_VARIABLE");
        {
            foreach (var nm in new[] { "MTInteractable", "MTInteractable_GEN_VARIABLE",
                                       "SCS_Node_MTInteractable", "InteractionParams",
                                       "InteractionType", "MTInteractionParams",
                                       "bHideOnList", "Tanker_FuelPump" })
                EnsureName(asset, nm);

            int icls = FindOrAddImport(asset, "MTInteractableComponent", pkg,
                                       "/Script/CoreUObject", "Class");
            int icdo = FindOrAddImport(asset, "Default__MTInteractableComponent", pkg,
                                       "/Script/MotorTown", "MTInteractableComponent");

            var prm = new ArrayPropertyData(FName.FromString(asset, "InteractionParams"))
            { ArrayType = FName.FromString(asset, "StructProperty") };
            prm.Value = new PropertyData[] {
                new StructPropertyData(FName.FromString(asset, "InteractionParams"),
                                       FName.FromString(asset, "MTInteractionParams"))
                {
                    Value = new List<PropertyData> {
                        // BARE member name: this is a byte index inside a
                        // struct, the same serialization the pump slots use.
                        new EnumPropertyData(FName.FromString(asset, "InteractionType")) {
                            EnumType = FName.FromString(asset, "EMotorTownInteractableType"),
                            Value    = FName.FromString(asset, "Tanker_FuelPump") },
                        new BoolPropertyData(FName.FromString(asset, "bHideOnList")) { Value = false },
                    }
                }
            };

            if (haveInteractable != null)
            {
                var cur = haveInteractable.Data.FirstOrDefault(q => q.Name.ToString() == "InteractionParams");
                if (cur is ArrayPropertyData curArr)
                {
                    var merged = (curArr.Value ?? Array.Empty<PropertyData>()).ToList();
                    merged.AddRange(prm.Value);
                    curArr.Value = merged.ToArray();
                }
                else haveInteractable.Data.Add(prm);
                asset.Write(f.GetValueOrDefault("output", f["uasset"]));
                Console.WriteLine("  + Tanker_FuelPump on the existing MTInteractable");
                return 0;
            }

            var itpl = (NormalExport)CloneExport(sampleTpl, asset);
            itpl.ObjectName = FName.FromString(asset, "MTInteractable_GEN_VARIABLE");
            itpl.ClassIndex = new FPackageIndex(icls);
            itpl.TemplateIndex = new FPackageIndex(icdo);
            itpl.Data = new List<PropertyData> { prm };
            itpl.Extras = new byte[4];
            itpl.bNotForClient = false;
            itpl.bNotForServer = true;          // as vanilla has it
            asset.Exports.Add(itpl);
            int itplIdx = asset.Exports.Count;

            var inode = (NormalExport)CloneExport(sampleNode, asset);
            inode.ObjectName = FName.FromString(asset, "SCS_Node_MTInteractable");
            inode.Data = sampleNode.Data.Select(DeepCloneProp).ToList();
            inode.Extras = sampleNode.Extras != null ? (byte[])sampleNode.Extras.Clone() : null;
            foreach (var q in inode.Data)
            {
                switch (q.Name.ToString())
                {
                    case "ComponentTemplate" when q is ObjectPropertyData qo:
                        qo.Value = new FPackageIndex(itplIdx); break;
                    case "ComponentClass" when q is ObjectPropertyData qc:
                        qc.Value = new FPackageIndex(icls); break;
                    case "InternalVariableName" when q is NamePropertyData qn:
                        qn.Value = FName.FromString(asset, "MTInteractable"); break;
                    case "VariableGuid" when q is StructPropertyData qg && qg.Value != null:
                        foreach (var g in qg.Value)
                            if (g is GuidPropertyData gd2) gd2.Value = Guid.NewGuid();
                        break;
                    case "ChildNodes" when q is ArrayPropertyData qa:
                        qa.Value = Array.Empty<PropertyData>(); break;
                }
            }
            asset.Exports.Add(inode);
            int inodeIdx = asset.Exports.Count;

            int ireg = 0;
            foreach (var q in scs.Data)
                if (q is ArrayPropertyData qa2
                    && (q.Name.ToString() == "RootNodes" || q.Name.ToString() == "AllNodes"))
                {
                    var list = (qa2.Value ?? Array.Empty<PropertyData>()).ToList();
                    list.Add(new ObjectPropertyData(qa2.Name) { Value = new FPackageIndex(inodeIdx) });
                    qa2.Value = list.ToArray();
                    ireg++;
                }
            if (ireg < 2)
            {
                Console.Error.WriteLine("  interactable registered in " + ireg + " of 2 node arrays");
                return 1;
            }
            Console.WriteLine("  + MTInteractable (Tanker_FuelPump) so the pump can be used");
        }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine("  + " + varName + " (" + string.Join(", ", fuels) + ") on "
                        + Path.GetFileNameWithoutExtension(f["uasset"]));
        return 0;
    }


    // constructed and nothing warns.
    private static int VehicleAllWheelDrive(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        bool eachSet = f.ContainsKey("each-set-awd");
        bool centre  = f.ContainsKey("center-diff");
        bool lockable = f.ContainsKey("lockable");   // bAllowLockableLSD=True on every differential

        var wheels = new List<NormalExport>();
        NormalExport diffTpl = null, diffNode = null, scs = null;
        string diffName = "";
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString();
            // 0.7.20: WheelVisualComponent is an MTVehicleWheelVisualComponent with no
            // DifferentialComponentName, so writing one fails serialization.
            if (n.StartsWith("Wheel", StringComparison.Ordinal) && !n.StartsWith("WheelVisual", StringComparison.Ordinal))
            {
                wheels.Add(ne);
                foreach (var p in ne.Data)
                    if (p.Name.ToString() == "DifferentialComponentName" && p is NamePropertyData np)
                        diffName = np.Value.ToString();
            }
            else if (n.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal)
                     && n.StartsWith("Differential", StringComparison.Ordinal)) diffTpl = ne;
            else if (n.StartsWith("SimpleConstructionScript", StringComparison.Ordinal)) scs = ne;
        }
        if (wheels.Count == 0) { Console.Error.WriteLine("  no Wheel* exports"); return 1; }
        if (string.IsNullOrEmpty(diffName))
        { Console.Error.WriteLine("  no wheel names a differential"); return 1; }
        foreach (var e in asset.Exports)
            if (e is NormalExport n2 && n2.ObjectName.ToString().StartsWith("SCS_Node", StringComparison.Ordinal))
                foreach (var p in n2.Data)
                    if (p.Name.ToString() == "InternalVariableName" && p is NamePropertyData ivn
                        && ivn.Value.ToString() == diffName) diffNode = n2;

        EnsureName(asset, "DifferentialComponentName");

        void PointWheels(IEnumerable<NormalExport> ws, string target)
        {
            EnsureName(asset, target);
            foreach (var w in ws)
            {
                var cur = w.Data.FirstOrDefault(p => p.Name.ToString() == "DifferentialComponentName");
                if (cur is NamePropertyData np) np.Value = FName.FromString(asset, target);
                else w.Data.Add(new NamePropertyData(FName.FromString(asset, "DifferentialComponentName"))
                { Value = FName.FromString(asset, target) });
                Console.WriteLine("  " + w.ObjectName + " -> " + target);
            }
        }

        // --lockable: let every differential be locked in game (the "small flag
        // in the drive component"). The clones inherit it only if the source
        // template already has it, so set it on all of them after the fact.
        void MakeLockable()
        {
            if (!lockable) return;
            EnsureName(asset, "bAllowLockableLSD");
            foreach (var e in asset.Exports)
                if (e is NormalExport d && d.ObjectName.ToString().StartsWith("Differential", StringComparison.Ordinal)
                    && d.ObjectName.ToString().EndsWith("_GEN_VARIABLE", StringComparison.Ordinal))
                {
                    var cur = d.Data.FirstOrDefault(p => p.Name.ToString() == "bAllowLockableLSD");
                    if (cur is BoolPropertyData bp) bp.Value = true;
                    else d.Data.Add(new BoolPropertyData(FName.FromString(asset, "bAllowLockableLSD")) { Value = true });
                    Console.WriteLine("  " + d.ObjectName + " lockable");
                }
        }

        if (!eachSet && !centre)
        {
            PointWheels(wheels, diffName);
            MakeLockable();
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            Console.WriteLine("  spool: " + wheels.Count + " wheel(s) on " + diffName);
            return 0;
        }

        if (diffTpl == null || diffNode == null || scs == null)
        {
            Console.Error.WriteLine("  need the differential template, its SCS node and the "
                                  + "construction script to add components - falling back to spool");
            PointWheels(wheels, diffName);
            MakeLockable();
            asset.Write(f.GetValueOrDefault("output", f["uasset"]));
            return 0;
        }

        void SetStr(NormalExport ex, string prop, string val)
        {
            EnsureName(asset, prop);
            EnsureName(asset, val);
            var cur = ex.Data.FirstOrDefault(p => p.Name.ToString() == prop);
            if (cur is StrPropertyData sd) sd.Value = new FString(val);
            else ex.Data.Add(new StrPropertyData(FName.FromString(asset, prop)) { Value = new FString(val) });
        }

        void AddDifferential(string varName, string feedsInto)
        {
            EnsureName(asset, varName);
            EnsureName(asset, varName + "_GEN_VARIABLE");
            var tpl = (NormalExport)CloneExport(diffTpl, asset);
            tpl.ObjectName = FName.FromString(asset, varName + "_GEN_VARIABLE");
            tpl.Data = diffTpl.Data.Select(DeepCloneProp).ToList();
            if (feedsInto != null) SetStr(tpl, "DifferentialComponentName", feedsInto);
            asset.Exports.Add(tpl);
            int tplIdx = asset.Exports.Count;

            var node = (NormalExport)CloneExport(diffNode, asset);
            node.ObjectName = FName.FromString(asset, "SCS_Node_" + varName);
            node.Data = diffNode.Data.Select(DeepCloneProp).ToList();
            foreach (var p in node.Data)
            {
                if (p.Name.ToString() == "ComponentTemplate" && p is ObjectPropertyData op)
                    op.Value = new FPackageIndex(tplIdx);
                else if (p.Name.ToString() == "InternalVariableName" && p is NamePropertyData np)
                    np.Value = FName.FromString(asset, varName);
                else if (p.Name.ToString() == "VariableGuid" && p is StructPropertyData gp && gp.Value != null)
                    foreach (var g in gp.Value)
                        if (g is GuidPropertyData gd) gd.Value = Guid.NewGuid();
            }
            asset.Exports.Add(node);
            int nodeIdx = asset.Exports.Count;

            foreach (var p in scs.Data)
                if (p is ArrayPropertyData ap
                    && (p.Name.ToString() == "RootNodes" || p.Name.ToString() == "AllNodes"))
                {
                    var list = (ap.Value ?? Array.Empty<PropertyData>()).ToList();
                    list.Add(new ObjectPropertyData(ap.Name) { Value = new FPackageIndex(nodeIdx) });
                    ap.Value = list.ToArray();
                }
            Console.WriteLine("  + component " + varName + (feedsInto != null ? " -> " + feedsInto : ""));
        }

        string rear = "DifferentialR", front = "DifferentialF", cen = "DifferentialC";
        EnsureName(asset, rear);
        diffTpl.ObjectName = FName.FromString(asset, rear + "_GEN_VARIABLE");
        foreach (var p in diffNode.Data)
            if (p.Name.ToString() == "InternalVariableName" && p is NamePropertyData np)
                np.Value = FName.FromString(asset, rear);
        Console.WriteLine("  " + diffName + " renamed -> " + rear);

        if (centre)
        {
            AddDifferential(cen, null);
            SetStr(diffTpl, "DifferentialComponentName", cen);
        }
        AddDifferential(front, centre ? cen : null);

        // the front axle is Wheel0/Wheel1, the rear Wheel2/Wheel3; an added axle (Wheel4/5 on a 6x6) gets its own
        // differential: a differential splits torque between TWO sides, and four wheels on one pulled the 6x6 to
        // the right (user, 6 Nov 2026)
        wheels = wheels.OrderBy(w => w.ObjectName.ToString().Replace("_GEN_VARIABLE", ""), StringComparer.Ordinal).ToList();
        PointWheels(wheels.Take(2), front);
        PointWheels(wheels.Skip(2).Take(2), rear);
        // Every further axle gets its OWN 2-wheel differential (DifferentialM,
        // DifferentialM2, ...), so an 8x8 ends up with four axle diffs rather
        // than four wheels crammed onto one M (which pulls to one side).
        var extra = wheels.Skip(4).ToList();
        for (int i = 0; i < extra.Count; i += 2)
        {
            string mid = "DifferentialM" + (i == 0 ? "" : (i / 2 + 1).ToString());
            AddDifferential(mid, centre ? cen : null);
            PointWheels(extra.Skip(i).Take(2), mid);
        }

        MakeLockable();
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine("  all-wheel drive: front/rear differentials"
                          + (centre ? " feeding a centre differential" : "")
                          + ", " + wheels.Count + " wheel(s)");
        return 0;
    }


    // Lower (or raise) named wheels by setting DefaultRideHeightAdjust on their
    // MHWheelComponent. One pass, so it can read the blueprint from vanilla
    // (beside its neighbours, or it parses RawExport) and write the stage in a
    // single call -- chained set-component-props would re-read the bare stage.
    //
    //     vehicle-ride-height --uasset V.uasset --mappings M
    //         --wheels Wheel2,Wheel3,Wheel4,Wheel5 --adjust -5 --output ...
    //
    // Negative lowers the ride height, positive raises it. A wheel name matches
    // both the SCS template (Wheel2 / Wheel4_GEN_VARIABLE) and any CDO copy.
    private static int VehicleRideHeight(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        var names = f["wheels"].Split(',').Select(x => x.Trim()).Where(x => x.Length > 0).ToHashSet();
        float adjust = float.Parse(f["adjust"], System.Globalization.CultureInfo.InvariantCulture);
        EnsureName(asset, "DefaultRideHeightAdjust");
        int touched = 0;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            string n = ne.ObjectName.ToString().Replace("_GEN_VARIABLE", "");
            if (!names.Contains(n)) continue;
            var cur = ne.Data.FirstOrDefault(p => p.Name.ToString() == "DefaultRideHeightAdjust");
            if (cur is FloatPropertyData fp) fp.Value = adjust;
            else ne.Data.Add(new FloatPropertyData(FName.FromString(asset, "DefaultRideHeightAdjust")) { Value = adjust });
            Console.WriteLine("  " + ne.ObjectName + " DefaultRideHeightAdjust = " + adjust);
            touched++;
        }
        if (touched == 0) { Console.Error.WriteLine("  no wheels matched " + f["wheels"]); return 1; }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }


    // Move the in-game world map's world rectangle.
    //
    // DataAsset/GameResource.uasset holds DriveMaps, an array of MTMap. Entry 0
    // is Jeju, and its WorldMap struct is what converts a world position into a
    // map pixel:
    //
    //     WorldMapTexture   the texture drawn
    //     WorldMapLocation  the world-space CENTRE  (-180000, 780000, 100000)
    //     WorldMapSize      the world-space SIZE    2200000  (22 km square)
    //
    // Centre and size, NOT four corners -- which is why searching every cooked
    // asset for min/max values found nothing. Those two reproduce the numbers
    // the original live map used exactly: -180000 +/- 1100000 gives
    // -1280000..920000, and 780000 +/- 1100000 gives -320000..1880000.
    //
    // Editing them is what lets a LARGER map texture line up: grow the texture
    // and move these to match, and every marker the game draws follows.
    private static int SetWorldMap(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        int index = int.Parse(f.GetValueOrDefault("index", "0"));
        string arrayName = f.GetValueOrDefault("array", "DriveMaps");

        ArrayPropertyData? maps = null;
        foreach (var e in asset.Exports)
            if (e is NormalExport ne)
                foreach (var p in ne.Data)
                    if (p is ArrayPropertyData ap && p.Name.ToString() == arrayName)
                        maps = ap;
        if (maps?.Value == null || maps.Value.Length <= index)
        { Console.Error.WriteLine($"  {arrayName}[{index}] not found"); return 1; }

        if (maps.Value[index] is not StructPropertyData entry || entry.Value == null)
        { Console.Error.WriteLine($"  {arrayName}[{index}] is not a struct"); return 1; }

        StructPropertyData? wm = null;
        foreach (var p in entry.Value)
            if (p is StructPropertyData sp && p.Name.ToString() == "WorldMap") wm = sp;
        if (wm?.Value == null)
        { Console.Error.WriteLine("  no WorldMap struct on that entry"); return 1; }

        // Read what is there first, so the log shows the move rather than just
        // the destination -- a wrong index would otherwise look like a success.
        foreach (var p in wm.Value)
        {
            if (p.Name.ToString() == "WorldMapSize" && p is FloatPropertyData fs)
                Console.WriteLine($"  current WorldMapSize   {fs.Value}");
            if (p.Name.ToString() == "WorldMapLocation" && p is StructPropertyData ls)
                foreach (var v in ls.Value ?? new List<PropertyData>())
                    if (v is VectorPropertyData vp)
                        Console.WriteLine($"  current WorldMapLocation ({vp.Value.X}, {vp.Value.Y}, {vp.Value.Z})");
        }

        bool changed = false;
        if (f.TryGetValue("size", out var szs) && float.TryParse(szs, out float sz))
        {
            EnsureName(asset, "WorldMapSize");
            var cur = wm.Value.FirstOrDefault(p => p.Name.ToString() == "WorldMapSize");
            if (cur is FloatPropertyData fp) fp.Value = sz;
            else wm.Value.Add(new FloatPropertyData(FName.FromString(asset, "WorldMapSize")) { Value = sz });
            Console.WriteLine($"  WorldMapSize -> {sz}");
            changed = true;
        }
        if (f.TryGetValue("center-x", out var cxs) && f.TryGetValue("center-y", out var cys)
            && double.TryParse(cxs, out double cx) && double.TryParse(cys, out double cy))
        {
            double cz = f.TryGetValue("center-z", out var czs) && double.TryParse(czs, out double z) ? z : 100000.0;
            EnsureName(asset, "WorldMapLocation");
            EnsureName(asset, "Vector");
            var cur = wm.Value.FirstOrDefault(p => p.Name.ToString() == "WorldMapLocation");
            if (cur is StructPropertyData sp2 && sp2.Value != null
                && sp2.Value.FirstOrDefault(v => v is VectorPropertyData) is VectorPropertyData vp2)
                vp2.Value = new FVector(cx, cy, cz);
            else
                wm.Value.Add(new StructPropertyData(FName.FromString(asset, "WorldMapLocation"),
                                                    FName.FromString(asset, "Vector"))
                {
                    Value = new List<PropertyData> {
                        new VectorPropertyData(FName.FromString(asset, "WorldMapLocation"))
                            { Value = new FVector(cx, cy, cz) } }
                });
            Console.WriteLine($"  WorldMapLocation -> ({cx}, {cy}, {cz})");
            changed = true;
        }
        if (!changed) { Console.Error.WriteLine("  nothing to set — pass --size and/or --center-x/--center-y"); return 1; }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }

    private static int DumpTable(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport"); return 1; }
        var want = (f.GetValueOrDefault("fields", "") ?? "")
            .Split(',', StringSplitOptions.RemoveEmptyEntries)
            .Select(s => s.Trim()).Where(s => s.Length > 0).ToList();

        // --row NAME: print every field on one row, name and value. The row
        // struct of a DataTable is often a BLUEPRINT struct (VehicleRow is),
        // and the .usmap holds C++ types only -- so dump-schema cannot list
        // its fields and there was no way to find out what a row even has
        // without guessing field names one at a time.
        if (f.TryGetValue("row", out var wantRow) && !string.IsNullOrWhiteSpace(wantRow))
        {
            foreach (var row in table.Table.Data)
            {
                if (row.Name.ToString() != wantRow) continue;
                Console.WriteLine($"=== row {row.Name} ({row.Value.Count} fields) ===");
                // --deep expands nested structs. Without it a row printed
                // "<struct MTVehiclePartAero>" and "<struct GameplayTagContainer>",
                // which is exactly where a utility part says WHICH SLOT it
                // claims and WHICH MESH it hangs -- the two things anyone
                // reading a parts row is actually after.
                bool deepRow = f.ContainsKey("deep");
                ArrayDumpLimit = f.TryGetValue("array-limit", out var rals)
                    ? int.Parse(rals) : 16;
                foreach (var p in row.Value)
                {
                    if (deepRow) { DumpField(p, "  "); continue; }
                    string val = p switch
                    {
                        SoftObjectPropertyData so => so.Value.AssetPath.PackageName.ToString(),
                        BoolPropertyData bp => bp.Value ? "true" : "false",
                        StructPropertyData sp2 => $"<struct {sp2.StructType}>",
                        // Same dead-arm bug as the Set/Map ones below: an enum
                        // has no RawValue, so CargoType -- which decides whether
                        // a warehouse ever generates the cargo -- printed blank.
                        UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep => ep.Value.ToString(),
                        // Sets and maps were rendered as nothing at all, which
                        // is how a vehicle's PART SLOTS stayed invisible: the
                        // fields that say which winch a truck can carry are a
                        // Set and two Maps, and every one printed blank.
                        // SetPropertyData derives from ArrayPropertyData, so it
                        // has to be matched BEFORE it or the arm is dead.
                        UAssetAPI.PropertyTypes.Objects.SetPropertyData stp => DescribeSet(stp),
                        UAssetAPI.PropertyTypes.Objects.MapPropertyData mp => DescribeMap(mp),
                        ArrayPropertyData ap2 => DescribeArray(ap2),
                        _ => p.RawValue?.ToString() ?? "",
                    };
                    Console.WriteLine($"  {p.Name,-40} {p.GetType().Name,-24} {val}");
                }
                return 0;
            }
            Console.Error.WriteLine($"  row '{wantRow}' not found");
            return 1;
        }

        foreach (var row in table.Table.Data)
        {
            var cells = new List<string> { row.Name.ToString() };
            foreach (var name in want)
            {
                string val = "";
                foreach (var p in row.Value)
                {
                    if (p.Name.ToString() != name) continue;
                    val = p switch
                    {
                        SoftObjectPropertyData so => so.Value.AssetPath.PackageName.ToString(),
                        BoolPropertyData bp => bp.Value ? "1" : "0",
                        // Same dead arms the --row branch already grew: an
                        // enum, a set and a map all fell through to RawValue
                        // and printed nothing, so --fields could not be used
                        // to sweep a whole table for SlotSupportedPartsQueries
                        // -- one invocation per table instead of one per row.
                        UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep2 => ep2.Value.ToString(),
                        UAssetAPI.PropertyTypes.Objects.SetPropertyData stp2 => DescribeSet(stp2),
                        UAssetAPI.PropertyTypes.Objects.MapPropertyData mp2 => DescribeMap(mp2),
                        ArrayPropertyData ap3 => DescribeArray(ap3),
                        _ => p.RawValue?.ToString() ?? "",
                    };
                    break;
                }
                cells.Add(val.Replace('\t', ' '));
            }
            Console.WriteLine(string.Join("\t", cells));
        }
        return 0;
    }

    // Every cargo's WeightRange, for pricing by weight. import_cargo_data.py
    // cannot get this: the vendored UAssetGUI falls back to RawExport on the
    // current mappings, so the whole table is opaque to it. UAssetAPI here
    // parses it fine.
    //   --uasset <Cargos.uasset> --mappings <usmap>
    // Prints "<name>\t<weightMin>\t<weightMax>" per row.
    private static int DumpCargoWeights(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport"); return 1; }
        foreach (var row in table.Table.Data)
        {
            string wmin = "", wmax = "";
            foreach (var p in row.Value)
            {
                if (p.Name.ToString() != "WeightRange") continue;
                // WeightRange is a Vector2D property, not a struct with X/Y
                // children -- reach into the struct's single inner value.
                PropertyData? inner = p;
                if (p is StructPropertyData sp)
                    inner = (sp.Value != null && sp.Value.Count > 0) ? sp.Value[0] : null;
                if (inner is UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData v2)
                {
                    wmin = v2.Value.X.ToString();
                    wmax = v2.Value.Y.ToString();
                }
            }
            Console.WriteLine($"{row.Name}\t{wmin}\t{wmax}");
        }
        return 0;
    }

    // Read collision off the COOKED mesh, which is the only copy that
    // matters at runtime. ue.py reads the same thing in the editor, but that
    // snapshot goes stale the moment you re-cook a mesh without re-exporting
    // the scene -- and a stale snapshot silently reverts a collision change
    // you just made. This reads the shipped .uasset instead, so re-cooking a
    // mesh is enough for the change to reach the game.
    //   --list <file with one .uasset disk path per line> --mappings <usmap>
    // Prints "<path>\t<profile>\t<prims>" per line. Profile is NoCollision,
    // the mesh's own named preset, or BlockAll.
    private static int MeshCollision(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        foreach (var line in File.ReadAllLines(f["list"]))
        {
            var path = line.Trim();
            if (path.Length == 0) continue;
            string profile = "";
            int prims = -1;
            try
            {
                var asset = new UAsset(path, EngineVer, mappings);
                foreach (var ex in asset.Exports)
                {
                    if (ex.GetExportClassType()?.Value?.Value != "BodySetup") continue;
                    if (ex is not NormalExport ne) continue;
                    string enabled = "", named = "";
                    foreach (var p in ne.Data)
                    {
                        if (p.Name.ToString() == "AggGeom" && p is StructPropertyData agg)
                        {
                            prims = 0;
                            foreach (var sub in agg.Value ?? new List<PropertyData>())
                                if (sub is ArrayPropertyData ap) prims += ap.Value?.Length ?? 0;
                        }
                        if (p.Name.ToString() != "DefaultInstance" || p is not StructPropertyData di) continue;
                        foreach (var sub in di.Value ?? new List<PropertyData>())
                        {
                            var n = sub.Name.ToString();
                            if (n == "CollisionEnabled") enabled = sub.RawValue?.ToString() ?? "";
                            if (n == "CollisionProfileName") named = sub.RawValue?.ToString() ?? "";
                        }
                    }
                    // The mesh having collision switched off beats any
                    // leftover primitive still sitting in AggGeom.
                    if (enabled.Contains("NoCollision")) profile = "NoCollision";
                    else if (named.Length > 0 && named != "None" && named != "Default"
                             && named != "Custom") profile = named;
                    else if (prims == 0) profile = "NoCollision";
                    else profile = "BlockAll";
                    break;
                }
            }
            catch (Exception ex) { Console.Error.WriteLine($"  mesh-collision: {path}: {ex.Message}"); }
            Console.WriteLine($"{path}\t{profile}\t{prims}");
        }
        return 0;
    }

    // Diagnostic: dump one row of a Cargos DataTable in detail. Use to
    // compare the field shape of a row produced by a working mod (e.g.
    // OversizedCargos) against our cloned row, to spot missing imports
    // / string-table refs / namespaces that explain blank UI labels.
    //   --uasset <Cargos.uasset> --row <RowName>  [--imports] [--names]
    //   --mappings <usmap>
    private static int DumpCargoRow(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        Console.WriteLine($"== {f["uasset"]} ==");
        Console.WriteLine($"NameMap entries: {asset.GetNameMapIndexList().Count}");
        Console.WriteLine($"Imports: {asset.Imports.Count}");
        if (f.ContainsKey("imports"))
            for (int i = 0; i < asset.Imports.Count; i++)
            {
                var im = asset.Imports[i];
                Console.WriteLine($"  -{i+1}: {im.ObjectName} (class={im.ClassName} pkg={im.ClassPackage} outer={im.OuterIndex.Index})");
            }
        if (f.ContainsKey("names"))
        {
            var names = asset.GetNameMapIndexList();
            for (int i = 0; i < names.Count; i++)
                Console.WriteLine($"  N{i}: {names[i]}");
        }
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport"); return 1; }
        string rowName = f.GetValueOrDefault("row", "");
        StructPropertyData? row = null;
        if (string.IsNullOrEmpty(rowName) && table.Table.Data.Count > 0)
            row = table.Table.Data[0];
        else
            foreach (var r in table.Table.Data)
                if (string.Equals(r.Name.ToString(), rowName, StringComparison.OrdinalIgnoreCase))
                { row = r; break; }
        if (row == null) { Console.Error.WriteLine($"  Row '{rowName}' not found"); return 1; }
        Console.WriteLine($"-- Row '{row.Name}' ({row.Value.Count} fields) --");
        if (f.ContainsKey("rawtext"))
        {
            // Re-serialize the Name + Name2 properties using THIS asset's
            // context so we can byte-compare two assets without UAssetAPI's
            // dump abstraction hiding subtle differences (NameMap indices,
            // FString encoding, terminator length).
            foreach (var p in row.Value)
            {
                if (p.Name.ToString() != "Name" && p.Name.ToString() != "Name2") continue;
                using var ms = new MemoryStream();
                using var w = new AssetBinaryWriter(ms, asset);
                p.Write(w, true);
                var bytes = ms.ToArray();
                Console.WriteLine($"  {p.Name} ({bytes.Length} bytes):");
                for (int i = 0; i < bytes.Length; i += 16)
                {
                    int n = Math.Min(16, bytes.Length - i);
                    var hex = new System.Text.StringBuilder();
                    var asc = new System.Text.StringBuilder();
                    for (int j = 0; j < n; j++)
                    {
                        hex.Append(bytes[i + j].ToString("x2")).Append(' ');
                        byte b = bytes[i + j];
                        asc.Append(b >= 0x20 && b < 0x7f ? (char)b : '.');
                    }
                    Console.WriteLine($"    {i:x4}  {hex,-48}  {asc}");
                }
            }
            return 0;
        }
        if (f.ContainsKey("json"))
        {
            var settings = new JsonSerializerSettings
            {
                TypeNameHandling = TypeNameHandling.Auto,
                Formatting = Formatting.Indented
            };
            Console.WriteLine(JsonConvert.SerializeObject(row, settings));
        }
        else
        {
            foreach (var p in row.Value) DumpField(p, "  ");
        }
        return 0;
    }

    // Append boosted cargo rows to a copy of vanilla Cargos.uasset.
    // Each spec entry deep-clones a source row, renames it, and multiplies
    // PaymentPer1Km. The cloned rows ship in the mod's pak under the same
    // /Game/DataAsset/Cargos path so MT's mission system picks them up
    // alongside vanilla cargos. Spec format:
    //   [{"source":"CornPallet","target":"CornPallet_x2_5","payment_multiplier":2.5}]
    //
    // Args:
    //   --src-uasset <vanilla Cargos.uasset>
    //   --dst-uasset <mod   Cargos.uasset>
    //   --spec       <JSON array path>
    //   --mappings   <usmap>
    private static int MutateCargos(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        string srcPath = f["src-uasset"];
        string dstPath = f["dst-uasset"];
        var spec = JArray.Parse(File.ReadAllText(f["spec"]));

        var asset = new UAsset(srcPath, EngineVer, mappings);
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  No DataTableExport in Cargos.uasset"); return 1; }

        // Index existing rows by name so we can both find sources and skip
        // duplicate target inserts (idempotent re-runs).
        var existingRows = new Dictionary<string, StructPropertyData>(StringComparer.OrdinalIgnoreCase);
        foreach (var r in table.Table.Data)
            existingRows[r.Name.ToString()] = r;

        // Recursive deep clone of PropertyData (UAssetAPI's Clone is shallow
        // for nested struct/array values).
        PropertyData DeepClone(PropertyData p)
        {
            var c = (PropertyData)p.Clone();
            if (c is StructPropertyData scp && scp.Value != null)
                scp.Value = scp.Value.Select(DeepClone).ToList();
            else if (c is ArrayPropertyData acp && acp.Value != null)
                acp.Value = acp.Value.Select(DeepClone).ToArray();
            else if (c is MapPropertyData mcp && mcp.Value != null)
            {
                var newMap = new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>();
                foreach (var kv in mcp.Value)
                    newMap.Add(DeepClone(kv.Key), DeepClone(kv.Value));
                mcp.Value = newMap;
            }
            return c;
        }

        // Reserved keys in a spec entry — anything ELSE on the entry is
        // treated as a row-field name to set verbatim. This lets the JSON
        // mirror the actual cargo row schema instead of inventing a
        // separate dialect for each setter.
        // The list used to be enumerated, so every new build-time-only key
        // (display_name, weight_kg, batch, base_payment ...) had to be added
        // here or it reached the setter and warned about a field that was
        // never meant to exist on the row. UE field names are PascalCase or
        // b+PascalCase and never contain an underscore, so the shape of the
        // key is the rule: snake_case is ours, PascalCase is the game's.
        // ("batch" has no underscore, hence the all-lowercase arm; UE's own
        // boolean fields like bUseDamage always carry a capital after the b.)
        static bool IsReservedKey(string k) => k.Contains('_') || k.ToLowerInvariant() == k;

        // Generic per-field setter. Looks up `fieldName` on the row and
        // assigns the JSON value into the matching property. Property-type
        // dispatch on the actual UAssetAPI class — Float/Int/Int64/Bool/
        // Name covers every editable cargo-row field. Unknown fields or
        // fields that resolve to a complex struct (Vector2D, GameplayTags,
        // ObjectProperty actor refs) are skipped with a warning so a typo
        // is never silently ignored AND can never crash the writer.
        bool SetField(StructPropertyData row, string fieldName, JToken value, string label)
        {
            foreach (var p in row.Value)
            {
                if (p.Name.ToString() != fieldName) continue;
                switch (p)
                {
                    case FloatPropertyData fp:
                        fp.Value = (float)value!;
                        Console.WriteLine($"  {fieldName}={fp.Value} {label}");
                        return true;
                    case Int64PropertyData i64:
                        i64.Value = (long)value!;
                        Console.WriteLine($"  {fieldName}={i64.Value} {label}");
                        return true;
                    case IntPropertyData ip:
                        // Warn if a fractional JSON value is being silently
                        // truncated to int — usually means the JSON has the
                        // wrong type for this field (e.g. 0.5 on an Int
                        // counter). Lossless casts (5, 5.0) stay quiet.
                        if (value!.Type == JTokenType.Float)
                        {
                            double dv = (double)value!;
                            if (dv != Math.Truncate(dv))
                                Console.Error.WriteLine($"  WARN: field '{fieldName}' on {label} is Int — JSON value {dv} truncated to {(int)dv}");
                        }
                        ip.Value = (int)value!;
                        Console.WriteLine($"  {fieldName}={ip.Value} {label}");
                        return true;
                    case BoolPropertyData bp:
                        bp.Value = (bool)value!;
                        Console.WriteLine($"  {fieldName}={bp.Value} {label}");
                        return true;
                    // a Vector2D range as [min, max] (19 Nov 2026: WeightRange, the heavy treasure a diver cannot carry)
                    case UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData v2d when value is JArray v2b && v2b.Count == 2:
                        v2d.Value = new UAssetAPI.UnrealTypes.FVector2D((double)v2b[0], (double)v2b[1]);
                        Console.WriteLine($"  {fieldName}=({v2b[0]}, {v2b[1]}) {label}");
                        return true;
                    case StructPropertyData v2s when value is JArray v2a && v2a.Count == 2
                                                   && v2s.Value?.FirstOrDefault() is UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData v2:
                        v2.Value = new UAssetAPI.UnrealTypes.FVector2D((double)v2a[0], (double)v2a[1]);
                        Console.WriteLine($"  {fieldName}=({v2a[0]}, {v2a[1]}) {label}");
                        return true;
                    // the same range when the source row holds (0, 0): unversioned stores it in the zero mask, so it reads
                    // back as an empty Vector2D struct (MilitarySupplyBox_01.WeightRange, 19 Nov 2026 -- the heavy treasure)
                    case StructPropertyData v2e when value is JArray v2c && v2c.Count == 2 && v2e.StructType?.Value?.ToString() == "Vector2D"
                                                   && (v2e.Value == null || v2e.Value.Count == 0):
                        v2e.Value = new List<PropertyData> { new UAssetAPI.PropertyTypes.Structs.Vector2DPropertyData(v2e.Name)
                            { Value = new UAssetAPI.UnrealTypes.FVector2D((double)v2c[0], (double)v2c[1]) } };
                        v2e.IsZero = false;
                        Console.WriteLine($"  {fieldName}=({v2c[0]}, {v2c[1]}) {label}");
                        return true;
                    case NamePropertyData np:
                        EnsureName(asset, (string)value!);
                        np.Value = FName.FromString(asset, (string)value!);
                        Console.WriteLine($"  {fieldName}={np.Value} {label}");
                        return true;
                    // a soft class/object path as "/Game/Pkg/Name.Name_C" (19 Nov 2026: ActorClass, each treasure's own mesh actor)
                    case UAssetAPI.PropertyTypes.Objects.SoftObjectPropertyData sop when value!.Type == JTokenType.String:
                    {
                        string full = (string)value!;
                        int dot = full.LastIndexOf('.');
                        if (dot < 0) { Console.Error.WriteLine($"  WARN: {fieldName} '{full}' needs Package.Asset"); return false; }
                        string pkg = full[..dot], an = full[(dot + 1)..];
                        EnsureName(asset, pkg); EnsureName(asset, an);
                        sop.Value = new UAssetAPI.PropertyTypes.Objects.FSoftObjectPath(
                            FName.FromString(asset, pkg), FName.FromString(asset, an), sop.Value.SubPathString);
                        Console.WriteLine($"  {fieldName}={full} {label}");
                        return true;
                    }
                    // CargoType is an enum, and a delivery point that accepts a
                    // TYPE takes every row wearing it -- 20 Jeju points accept
                    // LargePackage. Clearing the type is how a cargo is kept to
                    // the island, so it has to be settable.
                    case UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep:
                    {
                        string want = (string)value!;
                        // Keep whatever qualification the existing value used:
                        // some enums serialize bare ("None"), others fully
                        // ("EDeliveryCargoType::None"), and writing the wrong
                        // shape resolves to nothing at all.
                        string cur = ep.Value.ToString() ?? "";
                        int sep = cur.LastIndexOf("::", StringComparison.Ordinal);
                        if (sep >= 0 && !want.Contains("::"))
                            want = cur[..(sep + 2)] + want;
                        EnsureName(asset, want);
                        ep.Value = FName.FromString(asset, want);
                        Console.WriteLine($"  {fieldName}={ep.Value} {label}");
                        return true;
                    }
                    default:
                        Console.Error.WriteLine($"  WARN: field '{fieldName}' on {label} is type {p.GetType().Name} — not supported by mutate-cargos generic setter");
                        return false;
                }
            }
            Console.Error.WriteLine($"  WARN: field '{fieldName}' not found on {label}");
            return false;
        }

        void SetDisplayName(StructPropertyData row, string sourceKey, string? tablePath = null)
        {
            EnsureName(asset, "Texts");
            EnsureName(asset, "TextProperty");
            // Reuse vanilla's StringTableEntry pointing at the source
            // cargo's key. Inline FText (None / Base history) renders
            // blank in MT's mission UI; shipping a modified vanilla
            // StringTable crashes on world load. Until a separate-path
            // StringTable is wired up, the boosted row shows the source
            // cargo's localized name (e.g. Fuelx5 -> "Fuel").
            string tp2 = string.IsNullOrWhiteSpace(tablePath)
                ? "/Game/DataAsset/StringTables/Cargo.Cargo" : tablePath!;
            EnsureName(asset, tp2);
            var tableId = FName.FromString(asset, tp2);
            // A StringTable id is only an FName — it creates NO package
            // dependency, so the table is never loaded and the text resolves
            // to nothing. Vanilla rows work because the engine already loads
            // /Game/DataAsset/StringTables/Cargo. Add the real package +
            // object import for our table so it loads with Cargos_01.
            if (!string.IsNullOrWhiteSpace(tablePath))
            {
                string pkg = tp2.Split('.')[0];
                string obj = pkg.Substring(pkg.LastIndexOf('/') + 1);
                int pkgImp = FindOrAddImport(asset, pkg, 0, "/Script/CoreUObject", "Package");
                int stImp = FindOrAddImport(asset, obj, pkgImp, "/Script/Engine", "StringTable");
                foreach (var ex in asset.Exports)
                {
                    if (ex is not UAssetAPI.ExportTypes.DataTableExport) continue;
                    var dep = new FPackageIndex(stImp);
                    if (!ex.CreateBeforeSerializationDependencies.Any(x => x.Index == stImp))
                        ex.CreateBeforeSerializationDependencies.Add(dep);
                }
            }
            foreach (var p in row.Value)
            {
                if (p.Name.ToString() == "Name" && p is TextPropertyData tp)
                {
                    tp.HistoryType = TextHistoryType.StringTableEntry;
                    tp.Flags = 0;
                    tp.Namespace = null;
                    tp.TableId = tableId;
                    tp.Value = new FString(sourceKey);
                    tp.CultureInvariantString = null;
                    tp.SourceFmt = null; tp.Arguments = null; tp.ArgumentsData = null;
                }
                else if (p.Name.ToString() == "Name2" && p is StructPropertyData sp && sp.Value != null)
                {
                    // Vanilla rows leave Name2.Texts empty — match that.
                    foreach (var inner in sp.Value)
                    {
                        if (inner is ArrayPropertyData ap && inner.Name.ToString() == "Texts")
                        {
                            ap.Value = Array.Empty<PropertyData>();
                            ap.ArrayType = FName.FromString(asset, "TextProperty");
                            break;
                        }
                    }
                }
            }
        }

        int added = 0, skipped = 0;
        foreach (var entry in spec.Cast<JObject>())
        {
            string copyFrom = (string)entry["copy_from"]!;
            string newId    = (string)entry["new_id"]!;
            string displaySource = (string?)entry["display_source"] ?? copyFrom;
            // display_name + display_table: use OUR StringTable and the new
            // cargo's own key, instead of borrowing the source cargo's label.
            string? displayTable = (string?)entry["display_table"];
            if (!string.IsNullOrWhiteSpace(displayTable)) displaySource = newId;
            if (!existingRows.TryGetValue(copyFrom, out var srcRow))
            {
                Console.Error.WriteLine($"  copy_from '{copyFrom}' not found in Cargos table — skipped");
                continue;
            }
            if (existingRows.ContainsKey(newId))
            {
                skipped++;
                continue;
            }
            var newRow = (StructPropertyData)DeepClone(srcRow);
            EnsureName(asset, newId);
            newRow.Name = FName.FromString(asset, newId);
            SetDisplayName(newRow, displaySource, displayTable);
            string label = $"+cargo {newId} (clone of {copyFrom})";
            Console.WriteLine($"  {label}");
            // Iterate every non-reserved key on the entry as a row-field
            // override. JSON keys must match the cargo row's UE field
            // names exactly (PaymentPer1Km, BasePayment, SpawnProbability,
            // PaymentSqrtRatio, bUseDamage, etc.) so the mod author writes
            // values that map 1:1 to a vanilla-cargo dump.
            foreach (var prop in entry.Properties())
            {
                if (IsReservedKey(prop.Name)) continue;
                SetField(newRow, prop.Name, prop.Value, newId);
            }
            table.Table.Data.Add(newRow);
            existingRows[newId] = newRow;
            added++;
        }

        Directory.CreateDirectory(Path.GetDirectoryName(dstPath)!);
        asset.Write(dstPath);
        Console.WriteLine($"  Wrote {dstPath} ({added} new, {skipped} dedup)");
        return 0;
    }

    // Build a mod-shipped BP class from a vanilla BP source: load the source
    // (where UAssetAPI has its schema in mappings, so the CDO parses as
    // NormalExport), mutate the CDO's ProductionConfigs to the supplied
    // recipes, save, then byte-rename the source class name to the target
    // name in the saved bytes (preserves file offsets — both names must be
    // the same length).
    // Args:
    //   --src-uasset path to vanilla BP .uasset
    //   --dst-uasset path to write the mod BP .uasset (and matching .uexp)
    //   --src-class  e.g. "Farm_Corn_C"
    //   --dst-class  e.g. "ModFarmTr_C" (must be the same length as src,
    //                including the trailing _C)
    //   --recipes    path to JSON array of recipe specs
    //   --mappings   usmap
    // MT reads ProductionConfigs from the BP CDO only — instance overrides
    // are silently ignored, so this is the only path that actually changes
    // a delivery point's behavior.
    private static int MutateBpCdo(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        string srcUasset = f["src-uasset"];
        string dstUasset = f["dst-uasset"];
        string srcClass  = f["src-class"];
        string dstClass  = f["dst-class"];
        // Strip trailing _C for the byte-rename — we replace the bare class
        // name everywhere it appears, which catches "Farm_Corn", "Farm_Corn_C",
        // "Default__Farm_Corn_C", and the package-name string in references.
        string srcShort = srcClass.EndsWith("_C") ? srcClass[..^2] : srcClass;
        string dstShort = dstClass.EndsWith("_C") ? dstClass[..^2] : dstClass;
        if (srcShort.Length != dstShort.Length)
        {
            Console.Error.WriteLine($"  byte-rename needs equal length: '{srcShort}' ({srcShort.Length}) vs '{dstShort}' ({dstShort.Length})");
            return 1;
        }
        var recipes = (JArray)JToken.Parse(File.ReadAllText(f["recipes"]));

        var asset = new UAsset(srcUasset, EngineVer, mappings);
        string cdoName = "Default__" + srcClass;
        int cdoIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i].ObjectName.ToString() == cdoName) { cdoIdx = i; break; }
        if (cdoIdx < 0) { Console.Error.WriteLine($"  CDO {cdoName} not found in {srcUasset}"); return 1; }
        if (asset.Exports[cdoIdx] is not NormalExport cdo)
        { Console.Error.WriteLine("  CDO is not a NormalExport — schema missing for src-class?"); return 1; }

        var newProd = BuildProductionConfigs(recipes, asset);
        int existing = -1;
        for (int i = 0; i < cdo.Data.Count; i++)
            if (cdo.Data[i].Name.ToString() == "ProductionConfigs") { existing = i; break; }

        bool appendMode = f.ContainsKey("append-recipes");
        if (appendMode && existing >= 0
            && cdo.Data[existing] is ArrayPropertyData prevArr
            && prevArr.Value != null)
        {
            // Concatenate vanilla + new recipes so the modified DP keeps
            // its original recipes AND also accepts/produces the boosted
            // variants. Used when mod-overriding vanilla DPs to flow
            // boosted-clone cargos through their normal mission graph.
            var combined = new PropertyData[prevArr.Value.Length + newProd.Value.Length];
            Array.Copy(prevArr.Value, 0, combined, 0, prevArr.Value.Length);
            Array.Copy(newProd.Value, 0, combined, prevArr.Value.Length, newProd.Value.Length);
            // Re-number array entries (Name field is the index).
            for (int i = 0; i < combined.Length; i++)
                if (combined[i] is StructPropertyData spd)
                    spd.Name = FName.FromString(asset, i.ToString());
            prevArr.Value = combined;
            Console.WriteLine($"  Appended {newProd.Value.Length} recipe(s) to {cdoName} (kept {prevArr.Value.Length - newProd.Value.Length} vanilla)");
        }
        else if (existing >= 0)
        {
            cdo.Data[existing] = newProd;
            Console.WriteLine($"  Replaced ProductionConfigs on {cdoName}");
        }
        else
        {
            cdo.Data.Add(newProd);
            Console.WriteLine($"  Added ProductionConfigs to {cdoName}");
        }

        Directory.CreateDirectory(Path.GetDirectoryName(dstUasset)!);
        // Regenerate PackageGuid so multiple byte-clones of the same source
        // BP don't share an identity — UE's loader treats same-GUID
        // packages as duplicates and silently drops all but the first,
        // which is why a 2nd cloned delivery point would fail to spawn.
        // EXCEPTION: when we're shipping a mod-override of a vanilla DP
        // (src-class == dst-class), keep the original PackageGuid so the
        // pak override semantics stay intact.
        if (srcClass != dstClass)
            asset.PackageGuid = Guid.NewGuid();
        // Save to dst path first so UAssetAPI handles offsets cleanly. Then
        // byte-rename the source class in both .uasset and .uexp.
        asset.Write(dstUasset);
        var needle  = System.Text.Encoding.ASCII.GetBytes(srcShort);
        var replace = System.Text.Encoding.ASCII.GetBytes(dstShort);
        foreach (var ext in new[] { ".uasset", ".uexp" })
        {
            string p = Path.ChangeExtension(dstUasset, ext);
            if (!File.Exists(p)) continue;
            var bytes = File.ReadAllBytes(p);
            int hits = 0;
            for (int i = 0; i <= bytes.Length - needle.Length; i++)
            {
                bool ok = true;
                for (int j = 0; j < needle.Length; j++) if (bytes[i + j] != needle[j]) { ok = false; break; }
                if (ok) { Array.Copy(replace, 0, bytes, i, replace.Length); hits++; i += needle.Length - 1; }
            }
            File.WriteAllBytes(p, bytes);
            Console.WriteLine($"  {Path.GetFileName(p)}: byte-renamed {hits} occurrence(s) of '{srcShort}'");
        }
        return 0;
    }

    // Build a ProductionConfigs ArrayPropertyData for instance-level override
    // of MTDeliveryPoint's recipe table. Each recipe is a partial
    // MTProductionConfig — fields not specified fall back to struct defaults.
    private static ArrayPropertyData BuildProductionConfigs(JArray recipes, UAsset dst)
    {
        EnsureName(dst, "ProductionConfigs");
        EnsureName(dst, "MTProductionConfig");
        EnsureName(dst, "InputCargos");
        EnsureName(dst, "OutputCargos");
        EnsureName(dst, "InputCargoTypes");
        EnsureName(dst, "OutputCargoTypes");
        EnsureName(dst, "EDeliveryCargoType");
        EnsureName(dst, "ProductionSpeedMultiplier");
        EnsureName(dst, "ProductionTimeSeconds");
        EnsureName(dst, "StructProperty");
        EnsureName(dst, "NameProperty");
        EnsureName(dst, "IntProperty");
        EnsureName(dst, "EnumProperty");

        MapPropertyData BuildCargoMap(string fieldName, JObject entries)
        {
            var map = new MapPropertyData(FName.FromString(dst, fieldName))
            {
                KeyType   = FName.FromString(dst, "NameProperty"),
                ValueType = FName.FromString(dst, "IntProperty"),
            };
            foreach (var kv in entries)
            {
                EnsureName(dst, kv.Key);
                var k = new NamePropertyData(FName.FromString(dst, fieldName))
                    { Value = FName.FromString(dst, kv.Key) };
                var v = new IntPropertyData(FName.FromString(dst, fieldName))
                    { Value = (int)kv.Value! };
                map.Value.Add(k, v);
            }
            return map;
        }
        // Cargo-type filter: enum-keyed map. JSON form is either a flat
        // array ["LargePackage", "Log"] (count defaults to 1) or an object
        // {"LargePackage": 1, "Log": 2}.
        MapPropertyData BuildCargoTypeMap(string fieldName, JToken types)
        {
            var map = new MapPropertyData(FName.FromString(dst, fieldName))
            {
                KeyType   = FName.FromString(dst, "EnumProperty"),
                ValueType = FName.FromString(dst, "IntProperty"),
            };
            void Add(string typeName, int cnt)
            {
                string fq = "EDeliveryCargoType::" + typeName;
                EnsureName(dst, fq);
                var k = new EnumPropertyData(FName.FromString(dst, fieldName))
                    { Value = FName.FromString(dst, fq) };
                var v = new IntPropertyData(FName.FromString(dst, fieldName))
                    { Value = cnt };
                map.Value.Add(k, v);
            }
            if (types is JArray arr)
                foreach (var t in arr) Add((string)t!, 1);
            else if (types is JObject obj)
                foreach (var kv in obj) Add(kv.Key, (int)kv.Value!);
            return map;
        }

        var configs = new PropertyData[recipes.Count];
        for (int i = 0; i < recipes.Count; i++)
        {
            var r = (JObject)recipes[i];
            var cfg = new StructPropertyData(
                FName.FromString(dst, i.ToString()),
                FName.FromString(dst, "MTProductionConfig"))
            {
                Value = new List<PropertyData>(),
            };
            if (r["inputs"] is JObject ins && ins.Count > 0)
                cfg.Value.Add(BuildCargoMap("InputCargos", ins));
            if (r["outputs"] is JObject outs && outs.Count > 0)
                cfg.Value.Add(BuildCargoMap("OutputCargos", outs));
            if (r["input_types"] is JToken intypes && intypes.Type != JTokenType.Null)
                cfg.Value.Add(BuildCargoTypeMap("InputCargoTypes", intypes));
            if (r["output_types"] is JToken outtypes && outtypes.Type != JTokenType.Null)
                cfg.Value.Add(BuildCargoTypeMap("OutputCargoTypes", outtypes));
            if (r["speed"] != null)
                cfg.Value.Add(new FloatPropertyData(FName.FromString(dst, "ProductionSpeedMultiplier"))
                    { Value = (float)r["speed"]! });
            if (r["time_seconds"] != null)
                cfg.Value.Add(new FloatPropertyData(FName.FromString(dst, "ProductionTimeSeconds"))
                    { Value = (float)r["time_seconds"]! });
            configs[i] = cfg;
        }
        return new ArrayPropertyData(FName.FromString(dst, "ProductionConfigs"))
        {
            ArrayType = FName.FromString(dst, "StructProperty"),
            Value     = configs,
        };
    }

    private static byte[] MakeCStringExtras(string s)
    {
        var b = System.Text.Encoding.UTF8.GetBytes(s);
        var ms = new MemoryStream();
        var bw = new BinaryWriter(ms);
        bw.Write((uint)(b.Length + 1)); // count including null
        bw.Write(b);
        bw.Write((byte)0);
        return ms.ToArray();
    }

    // Decode the first few LayerCellsMapping keys + cross-reference the pointed
    // LayerCell's GridCells[0] -> RuntimeLevelStreamingCell -> RuntimeCellData
    // to extract Position, so we can reverse-engineer the int64 key packing.
    private static int DecodeLayerKeys(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["main"], EngineVer, LoadMappings(f["mappings"]));
        int hashIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var cls = asset.Exports[i].ClassIndex.IsImport() ? asset.Exports[i].ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            if (cls == "WorldPartitionRuntimeSpatialHash") { hashIdx = i; break; }
        }
        var hash = (NormalExport)asset.Exports[hashIdx];
        var grids = hash.Data.OfType<ArrayPropertyData>().First(a => a.Name.ToString() == "StreamingGrids");
        int gridIdx = f.TryGetValue("grid", out var gs) ? int.Parse(gs) : 0;
        int levelIdx = f.TryGetValue("level", out var ls) ? int.Parse(ls) : 0;
        int limit = f.TryGetValue("limit", out var lim) ? int.Parse(lim) : 10;

        var sgrid = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)grids.Value[gridIdx];
        var gridName = ((UAssetAPI.PropertyTypes.Objects.NamePropertyData)sgrid.Value.First(p => p.Name.ToString() == "GridName")).Value.ToString();
        var cellSize = ((UAssetAPI.PropertyTypes.Objects.IntPropertyData)sgrid.Value.First(p => p.Name.ToString() == "CellSize")).Value;
        var gridLevels = (ArrayPropertyData)sgrid.Value.First(p => p.Name.ToString() == "GridLevels");
        var lvl = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)gridLevels.Value[levelIdx];
        var layerCells = (ArrayPropertyData)lvl.Value.First(p => p.Name.ToString() == "LayerCells");
        var mapping = (UAssetAPI.PropertyTypes.Objects.MapPropertyData)lvl.Value.First(p => p.Name.ToString() == "LayerCellsMapping");

        Console.WriteLine($"Grid={gridName} CellSize={cellSize} level={levelIdx} LayerCells={layerCells.Value.Length} mapEntries={mapping.Value.Count}");
        int shown = 0;
        foreach (var kv in mapping.Value)
        {
            if (shown++ >= limit) break;
            long key = ((UAssetAPI.PropertyTypes.Objects.Int64PropertyData)kv.Key).Value;
            int val = ((UAssetAPI.PropertyTypes.Objects.IntPropertyData)kv.Value).Value;
            // fetch the cell referenced via layerCells[val] -> GridCells[0] -> CellDataSpatialHash
            var layerCellStruct = (UAssetAPI.PropertyTypes.Structs.StructPropertyData)layerCells.Value[val];
            var gridCells = (ArrayPropertyData)layerCellStruct.Value.First(p => p.Name.ToString() == "GridCells");
            int cellExpIdx = ((UAssetAPI.PropertyTypes.Objects.ObjectPropertyData)gridCells.Value[0]).Value.Index;
            var cellExp = asset.Exports[cellExpIdx - 1];
            // RuntimeCellData object ref is on cellExp.Data
            double px = 0, py = 0, ext = 0;
            if (cellExp is NormalExport cne)
            {
                var rcd = cne.Data.OfType<UAssetAPI.PropertyTypes.Objects.ObjectPropertyData>().FirstOrDefault(p => p.Name.ToString() == "RuntimeCellData");
                if (rcd != null)
                {
                    var rcdExp = (NormalExport)asset.Exports[rcd.Value.Index - 1];
                    var pos = rcdExp.Data.OfType<UAssetAPI.PropertyTypes.Structs.StructPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Position");
                    if (pos != null && pos.Value.Count > 0 && pos.Value[0] is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp)
                    {
                        px = vp.Value.X; py = vp.Value.Y;
                    }
                    var extF = rcdExp.Data.OfType<UAssetAPI.PropertyTypes.Objects.FloatPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Extent");
                    if (extF != null) ext = extF.Value;
                }
            }
            int gridX = (int)Math.Floor(px / (ext * 2));
            int gridY = (int)Math.Floor(py / (ext * 2));
            Console.WriteLine($"  key=0x{key:X16} ({key,20}) -> layerIdx={val,5}  pos=({px,12:F0},{py,12:F0}) ext={ext,6}  guessed grid=({gridX,4},{gridY,4})");
        }
        return 0;
    }

    private static int DumpStreamingGridsCmd(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["main"], EngineVer, LoadMappings(f["mappings"]));
        int hashIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var cls = asset.Exports[i].ClassIndex.IsImport() ? asset.Exports[i].ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            if (cls == "WorldPartitionRuntimeSpatialHash") { hashIdx = i; break; }
        }
        if (hashIdx < 0) { Console.Error.WriteLine("No RuntimeSpatialHash"); return 1; }
        var hash = (NormalExport)asset.Exports[hashIdx];
        var grids = hash.Data.OfType<ArrayPropertyData>().FirstOrDefault(a => a.Name.ToString() == "StreamingGrids");
        if (grids == null) { Console.Error.WriteLine("No StreamingGrids"); return 1; }
        Console.WriteLine($"StreamingGrids: Array of {grids.ArrayType?.Value}, count={grids.Value.Length}");
        for (int g = 0; g < grids.Value.Length; g++)
        {
            var sp = grids.Value[g] as UAssetAPI.PropertyTypes.Structs.StructPropertyData;
            if (sp == null) { Console.WriteLine($"  [{g}] ?? {grids.Value[g].GetType().Name}"); continue; }
            Console.WriteLine($"  [{g}] Struct {sp.StructType?.Value} ({sp.Value.Count} fields):");
            foreach (var field in sp.Value)
            {
                DumpField(field, "      ");
            }
        }
        return 0;
    }

    // ----------------------------------------------------------------------
    // CLONE-BATCH: load dst cell ONCE, clone N source actors into it (each
    // with its own source .umap + slot + target coords), save dst ONCE.
    // Avoids the integrity drift caused by N separate load/save cycles.
    //
    // --spec <json> with array of:
    //   { "source_umap": "...", "source_actor": "...",
    //     "x": N, "y": N, "z": N,
    //     "pitch": N?, "yaw": N?, "roll": N?,
    //     "slot": N?, "preload_bp": "..." | null, "label": "..." }
    // ----------------------------------------------------------------------
    // Fused: registers N new cells in Jeju_World.umap AND runs N clone-batches
    // on target cell .umaps — ONE mappings load for the entire BP phase
    // (mappings parse ~30s each was the last remaining redundancy in step 5).
    // Spec: {
    //   "main-in":  "<Jeju_World.umap path>",
    //   "main-out": "<Jeju_World.umap path>",
    //   "register": [ ...register-cells-batch spec... ],  // may be empty
    //   "clone":    [ ...clone-super-batch spec... ],     // may be empty
    // }
    // Set LoadingRange on one named streaming grid. Raising it makes WP keep
    // cells resident further out, which is the only lever for "see further" —
    // instance cull distance can't help when the whole cell is unloaded.
    // Costs memory: the resident cell count grows with the square of this.
    private static void SetGridLoadingRange(UAsset asset, string gridName, float range)
    {
        int hashIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var ci = asset.Exports[i].ClassIndex;
            var cls = ci.IsImport() ? ci.ToImport(asset).ObjectName.ToString() : "";
            if (cls == "WorldPartitionRuntimeSpatialHash") { hashIdx = i; break; }
        }
        if (hashIdx < 0) { Console.WriteLine("  loading-range: no RuntimeSpatialHash"); return; }
        var grids = ((NormalExport)asset.Exports[hashIdx]).Data
            .OfType<ArrayPropertyData>().FirstOrDefault(a => a.Name.ToString() == "StreamingGrids");
        if (grids == null) { Console.WriteLine("  loading-range: no StreamingGrids"); return; }
        foreach (var g in grids.Value)
        {
            if (g is not StructPropertyData sp) continue;
            var nameProp = sp.Value.OfType<NamePropertyData>().FirstOrDefault(p => p.Name.ToString() == "GridName");
            if (nameProp == null || nameProp.Value.ToString() != gridName) continue;
            var lr = sp.Value.OfType<FloatPropertyData>().FirstOrDefault(p => p.Name.ToString() == "LoadingRange");
            if (lr == null) { Console.WriteLine($"  loading-range: '{gridName}' has no LoadingRange"); return; }
            Console.WriteLine($"  LoadingRange '{gridName}': {lr.Value} -> {range}");
            lr.Value = range;
            return;
        }
        Console.WriteLine($"  loading-range: grid '{gridName}' not found");
    }

    // Patch one grid's LoadingRange on an ALREADY BUILT map, so changing it
    // costs a repack instead of a 12-minute rebuild.
    //
    // Foliage cells live on the Landscape grid (inject_foliage_cells.py sets
    // grid="Landscape"), whose range is 409600 -- chosen so nothing ever pops.
    // The bill for that: ~996k instances and ~519k physics bodies resident at
    // ALL times, 29% of the island. It is the whole RAM and teleport-time
    // cost. MTMI_WP_LOADING_RANGE never reached it -- that only ever wrote
    // MainGrid.
    // Check the DERIVED PropertyTypeName against the real one, on an asset
    // that already has them.
    //
    // A versioned package carries a type name for every property. When this
    // toolchain constructs a property it has none, so MainSerializer derives
    // one -- and a derived name that is subtly wrong produces a package the
    // game accepts and then crashes on, with an access violation and no
    // symbols. That is a 40-minute build and a server restart per guess.
    //
    // So: take an asset whose names are REAL, derive one for every property,
    // and diff. Thousands of samples, two seconds, and it names the property
    // type that is wrong instead of leaving it to bisection.
    private static int VerifyTypeNames(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        int ok = 0, bad = 0;
        var seen = new SortedDictionary<string, string>();

        string Render(FPropertyTypeName t) => t?.Nodes == null ? "(null)"
            : "[" + string.Join(" ", t.Nodes.Select(n => $"{n.Name}:{n.InnerCount}")) + "]";

        void Walk(IList<PropertyData> data)
        {
            if (data == null) return;
            foreach (var prop in data)
            {
                if (prop == null) continue;
                if (prop.PropertyTypeName?.Nodes is { Count: > 0 })
                {
                    string real = Render(prop.PropertyTypeName);
                    var saved = prop.PropertyTypeName;
                    prop.PropertyTypeName = null;
                    string got;
                    try { got = Render(MainSerializer.DeriveTypeName(prop, asset)); }
                    catch (Exception e) { got = "THREW: " + e.Message; }
                    prop.PropertyTypeName = saved;
                    if (real == got) ok++;
                    else
                    {
                        bad++;
                        string key = prop.GetType().Name + "  real=" + real;
                        if (!seen.ContainsKey(key)) seen[key] = got;
                    }
                }
            }
        }

        // TOP-LEVEL properties only. A nested property's stored chain is a
        // GetParameter SLICE of its parent's -- it legitimately carries
        // trailing nodes belonging to its siblings, so comparing it against a
        // standalone derivation compares two different things.
        foreach (var e in asset.Exports)
            if (e is NormalExport ne && ne.Data != null)
                foreach (var prop in ne.Data) Walk(new List<PropertyData> { prop });
        Console.WriteLine($"  {ok} match, {bad} MISMATCH");
        foreach (var kv in seen)
        {
            Console.WriteLine($"    {kv.Key}");
            Console.WriteLine($"      derived={kv.Value}");
        }
        return bad == 0 ? 0 : 1;
    }

    // Turn WORLD PARTITION SERVER STREAMING on, in the map itself.
    //
    // A dedicated server loads every cell at once, which is what makes foliage
    // unaffordable: one Chaos body per colliding instance, 117+ seconds on the
    // game thread, and the Steam game-server logon expires before the server
    // ever registers (SERVER.md section 5b). With streaming on, the server
    // holds only the cells near a player, so the bodies arrive a few thousand
    // at a time instead of two million at once.
    //
    // UWorldPartition::ServerStreamingMode defaults to ProjectDefault, which
    // is supposed to defer to wp.Runtime.EnableServerStreaming. On this build
    // it does not: that cvar measured a flat line whether set through
    // [SystemSettings] or -dpcvars, with and without the island pak. Writing
    // the enum onto the object leaves nothing to defer to.
    //
    // The property is absent from the vanilla map (it is at its default), so
    // this ADDS it. Versioned packages need a PropertyTypeName on every
    // property; UAsset.Write derives them in a pre-pass, so nothing is needed
    // here beyond the value.
    private static void SetServerStreaming(UAsset asset, string mode, string outMode)
    {
        int wpIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var ci = asset.Exports[i].ClassIndex;
            var cls = ci.IsImport() ? ci.ToImport(asset).ObjectName.ToString() : "";
            if (cls == "WorldPartition") { wpIdx = i; break; }
        }
        if (wpIdx < 0) { Console.WriteLine("  server-streaming: no WorldPartition export"); return; }
        var wp = (NormalExport)asset.Exports[wpIdx];

        void Set(string prop, string enumType, string value)
        {
            if (value.Length == 0) return;
            string fq = enumType + "::" + value;
            EnsureName(asset, prop); EnsureName(asset, enumType); EnsureName(asset, fq);
            var existing = wp.Data.OfType<EnumPropertyData>()
                             .FirstOrDefault(p => p.Name.ToString() == prop);
            if (existing != null)
            {
                Console.WriteLine($"  {prop}: {existing.Value} -> {fq}");
                existing.EnumType = FName.FromString(asset, enumType);
                existing.Value = FName.FromString(asset, fq);
                return;
            }
            wp.Data.Add(new EnumPropertyData(FName.FromString(asset, prop))
            {
                EnumType = FName.FromString(asset, enumType),
                Value = FName.FromString(asset, fq),
            });
            Console.WriteLine($"  {prop}: (absent, was ProjectDefault) -> {fq}");
        }

        Set("ServerStreamingMode", "EWorldPartitionServerStreamingMode", mode);
        Set("ServerStreamingOutMode", "EWorldPartitionServerStreamingOutMode", outMode);
    }

    // AActor::CheckStillInWorld destroys any actor whose bounds leave +-HALF_WORLD_MAX
    // (1,048,576 cm, 10.5 km) while WorldSettings.bEnableWorldBoundsChecks is on (its
    // default). Arini's water reaches past that, so ships vanished at vanilla's water
    // edge (19 Nov 2026). --show only prints.
    //   world-bounds --umap <map> --mappings <usmap> [--checks 0|1] [--show]
    private static int WorldBoundsCmd(string[] args)
    {
        var f = ParseFlags(args);
        var path = f["umap"];
        var asset = new UAsset(path, EngineVer, LoadMappings(f["mappings"]));
        NormalExport ws = null;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var ci = asset.Exports[i].ClassIndex;
            var cls = ci.IsImport() ? ci.ToImport(asset).ObjectName.ToString() : "";
            if (asset.Exports[i] is NormalExport ne && ne.Data.Any(p => p.Name.ToString() == "KillZ"
                    || cls.EndsWith("WorldSettings")))
            {
                Console.WriteLine($"  export {i + 1} {ne.ObjectName} class={cls}");
                foreach (var p in ne.Data.Where(p => p.Name.ToString() is "KillZ" or "bEnableWorldBoundsChecks"))
                    Console.WriteLine($"    {p.Name} = {p.RawValue}");
                ws ??= ne;
            }
        }
        if (ws == null) { Console.Error.WriteLine("FAIL: no WorldSettings export"); return 1; }
        if (f.ContainsKey("show")) return 0;
        bool on = f.GetValueOrDefault("checks", "0") == "1";
        EnsureName(asset, "bEnableWorldBoundsChecks");
        var b = ws.Data.OfType<BoolPropertyData>().FirstOrDefault(p => p.Name.ToString() == "bEnableWorldBoundsChecks");
        if (b == null) { b = new BoolPropertyData(FName.FromString(asset, "bEnableWorldBoundsChecks")); ws.Data.Add(b); }
        b.Value = on;
        Console.WriteLine($"  {ws.ObjectName}.bEnableWorldBoundsChecks = {on}");
        asset.Write(f.GetValueOrDefault("output", path));
        return 0;
    }

    private static int SetServerStreamingCmd(string[] args)
    {
        var f = ParseFlags(args);
        var path = f["umap"];
        var asset = new UAsset(path, EngineVer, LoadMappings(f["mappings"]));
        SetServerStreaming(asset, f.GetValueOrDefault("mode", "Enabled"),
                                  f.GetValueOrDefault("out-mode", ""));
        asset.Write(path);
        return 0;
    }

    // Register parent tables on a CompositeDataTable.
    //
    // DataAsset/VehicleParts/VehicleParts is a COMPOSITE table: it holds no
    // parts, it names the tables that do. Every parts mod ships its own copy
    // listing the parents IT knows about, and paks mount in filename order, so
    // the last one wins and silently unregisters everybody else's tables. The
    // assets are still installed and the game never looks at them -- the parts
    // simply are not offered, with no error anywhere.
    //
    // Atlas 8x8 (six leading z's) lists 21 parents and omits Wheels_PT, which
    // is ProxyTechWheels', so those wheels cannot be fitted to anything.
    //
    // This appends missing parents to whatever the effective table already has,
    // rather than writing a list of our own -- the next mod to ship a composite
    // would only overwrite that anyway. Ours mounts last, so the union wins.
    private static int RegisterParentTablesCmd(string[] args)
    {
        var f = ParseFlags(args);
        var path = f["uasset"];
        var asset = new UAsset(path, EngineVer, LoadMappings(f["mappings"]));

        var wanted = (f.GetValueOrDefault("add", "") ?? "")
            .Split(',', StringSplitOptions.RemoveEmptyEntries)
            .Select(s => s.Trim()).Where(s => s.Length > 0).ToList();
        if (wanted.Count == 0)
        { Console.Error.WriteLine("  register-parent-tables: --add is required"); return 1; }

        NormalExport? table = null;
        foreach (var ex in asset.Exports)
            if (ex is NormalExport ne &&
                ne.Data.Any(p => p.Name.ToString() == "ParentTables")) { table = ne; break; }
        if (table == null)
        { Console.Error.WriteLine("  register-parent-tables: no ParentTables property"); return 1; }

        var arr = table.Data.OfType<ArrayPropertyData>()
                       .First(p => p.Name.ToString() == "ParentTables");

        var have = new HashSet<string>();
        foreach (var v in arr.Value)
            if (v is ObjectPropertyData op && op.Value.IsImport())
                have.Add(op.Value.ToImport(asset).ObjectName.ToString());

        var added = new List<PropertyData>(arr.Value);
        int n = 0;
        foreach (var full in wanted)
        {
            var leaf = full.Substring(full.LastIndexOf('/') + 1);
            if (have.Contains(leaf)) { Console.WriteLine($"  already registered: {leaf}"); continue; }
            int pkg = FindOrAddImport(asset, full, 0, "/Script/CoreUObject", "Package");
            int tbl = FindOrAddImport(asset, leaf, pkg, "/Script/Engine", "DataTable");
            added.Add(ObjProp(asset, "ParentTables", tbl));
            Console.WriteLine($"  registered: {leaf}");
            n++;
        }
        arr.Value = added.ToArray();
        Console.WriteLine($"  ParentTables: {have.Count} -> {have.Count + n}");
        asset.Write(path);
        return 0;
    }

    // Add entries to an existing StringTable, keeping its identity.
    //
    // make-stringtable CLONES a table under a new namespace and clears it --
    // right for inventing ModCargo, wrong for patching a vanilla table, where
    // the package path and namespace ARE the lookup and must not move.
    //
    // Existing keys are never overwritten. We are adding what vanilla never
    // defined, not restating what it did, and a mod that already supplied a
    // key should keep its wording.
    private static int ExtendStringTableCmd(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["src"], EngineVer, LoadMappings(f["mappings"]));
        var entries = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(f["entries"]));

        UAssetAPI.ExportTypes.StringTableExport? ste = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.StringTableExport t2) { ste = t2; break; }
        if (ste == null) { Console.Error.WriteLine("  no StringTableExport in source"); return 1; }

        var have = new HashSet<string>();
        foreach (var kv in ste.Table) have.Add(kv.Key.Value);

        int added = 0;
        foreach (var prop in entries.Properties())
        {
            string key = prop.Name, val = prop.Value.ToString();
            if (have.Contains(key)) { Console.WriteLine($"  already present: {key}"); continue; }
            EnsureName(asset, key); EnsureName(asset, val);
            ste.Table.Add(new FString(key), new FString(val));
            Console.WriteLine($"  added: {key} = \"{val}\"");
            added++;
        }
        asset.Write(f["output"]);
        Console.WriteLine($"  StringTable '{ste.Table.TableNamespace}': {have.Count} -> {have.Count + added} entries");
        return 0;
    }

    // Add StaticMeshSockets to a cooked StaticMesh.
    //
    // Motor Town mounts equipment at sockets NAMED AFTER THE PART SLOT --
    // "Winch0", "Crane0", "Utility0".."Utility9". Atlas 8x8 is the reference:
    // its rails mesh carries Hook_6x4/Crane0/Utility4/Winch0, its flanker bed
    // carries Utility2/Utility3/Utility4. A winch socket and a utility socket
    // are different things; the name IS the slot.
    //
    // Socket names must be unique WITHIN a mesh -- two sockets called Winch0
    // on one body is not a second winch mount, it is an ambiguity. That is why
    // Atlas spreads them across part meshes rather than piling them on the cab.
    //
    // --add takes Name:X,Y,Z[:Pitch,Yaw,Roll] entries separated by ';'.
    private static int AddMeshSocketsCmd(string[] args)
    {
        var f = ParseFlags(args);
        var path = f["uasset"];
        var asset = new UAsset(path, EngineVer, LoadMappings(f["mappings"]));

        int meshIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i].GetExportClassType()?.Value?.Value == "StaticMesh") { meshIdx = i; break; }
        if (meshIdx < 0) { Console.Error.WriteLine("  add-mesh-sockets: no StaticMesh export"); return 1; }
        var mesh = (NormalExport)asset.Exports[meshIdx];

        var arr = mesh.Data.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Sockets");
        if (arr == null)
        {
            EnsureName(asset, "Sockets");
            arr = new ArrayPropertyData(FName.FromString(asset, "Sockets"))
            { ArrayType = FName.FromString(asset, "ObjectProperty"), Value = Array.Empty<PropertyData>() };
            mesh.Data.Add(arr);
        }
        var have = new HashSet<string>();
        foreach (var v in arr.Value)
            if (v is ObjectPropertyData op && op.Value.IsExport())
                foreach (var pd in ((NormalExport)op.Value.ToExport(asset)).Data)
                    if (pd.Name.ToString() == "SocketName" && pd is NamePropertyData np)
                        have.Add(np.Value.ToString());

        int cls = FindOrAddImport(asset, "StaticMeshSocket", FindOrAddImport(
                      asset, "/Script/Engine", 0, "/Script/CoreUObject", "Package"),
                  "/Script/CoreUObject", "Class");
        int cdo = FindOrAddImport(asset, "Default__StaticMeshSocket", FindOrAddImport(
                      asset, "/Script/Engine", 0, "/Script/CoreUObject", "Package"),
                  "/Script/Engine", "StaticMeshSocket");

        var added = new List<PropertyData>(arr.Value);
        var newRefs = new List<PropertyData>();
        int n = 0;
        foreach (var spec in (f.GetValueOrDefault("add", "") ?? "").Split(';',
                     StringSplitOptions.RemoveEmptyEntries))
        {
            var bits = spec.Split(':');
            string nm = bits[0].Trim();
            if (have.Contains(nm)) { Console.WriteLine($"  already present: {nm}"); continue; }
            double[] L = bits[1].Split(',').Select(s => double.Parse(s.Trim(),
                             System.Globalization.CultureInfo.InvariantCulture)).ToArray();
            double[] R = bits.Length > 2
                ? bits[2].Split(',').Select(s => double.Parse(s.Trim(),
                      System.Globalization.CultureInfo.InvariantCulture)).ToArray()
                : new double[] { 0, 0, 0 };

            EnsureName(asset, nm); EnsureName(asset, "SocketName");
            var props = new List<PropertyData>
            {
                new NamePropertyData(FName.FromString(asset, "SocketName")) { Value = FName.FromString(asset, nm) },
                MathStruct(asset, "RelativeLocation", "Vector", L[0], L[1], L[2]),
                MathStruct(asset, "RelativeRotation", "Rotator", R[0], R[1], R[2]),
                MathStruct(asset, "RelativeScale", "Vector", 1, 1, 1),
            };
            // Shaped to match the sockets the cook already produces, checked
            // against MajasTrailerworks' working Winch0 in the same file:
            // RF_Transactional (not RF_Public), and a create-before-create
            // dependency on the owning mesh. Ours had RF_Public and CBCD=0 and
            // the mounts never appeared in the garage -- the socket existed and
            // read back correctly, and the game still would not use it.
            var ex = NewTyped(asset, props, Array.Empty<byte>(),
                              $"StaticMeshSocket_{asset.Exports.Count}", meshIdx + 1, cls, cdo,
                              EObjectFlags.RF_Transactional, false,
                              null, new[] { cls, cdo }, new[] { meshIdx + 1 });
            asset.Exports.Add(ex);
            // A cooked mesh lists every socket sub-object in its CreateBeforeSerialization
            // dependencies: vanilla Semi_Body has 4 sockets and 16 entries, Majas copy with
            // a cooked Winch0 has 5 and 17. Without the entry the loader never creates the
            // socket before the mesh is read, so FindSocket misses it -- Crane1/Crane2 added
            // to the Dory crane mesh were present in the file and invisible to the game.
            mesh.CreateBeforeSerializationDependencies.Add(new FPackageIndex(asset.Exports.Count));
            newRefs.Add(ObjProp(asset, "Sockets", asset.Exports.Count));
            Console.WriteLine($"  socket {nm} at ({L[0]}, {L[1]}, {L[2]})"
                              + (R.Any(x => x != 0) ? $" rot ({R[0]}, {R[1]}, {R[2]})" : ""));
            n++;
        }
        // --after NAME: insert the new sockets right after an existing one instead of
        // appending. Every working mesh lists its crane sockets first (GolimaRotator
        // Crane3: Crane0, Crane1; Body: Crane2 then exhausts), while Crane1/Crane2
        // appended after the Dory crane Utility0/Utility1 never became winches.
        int at = added.Count;
        if (f.TryGetValue("after", out var afterName) && !string.IsNullOrWhiteSpace(afterName))
        {
            int hit = added.FindIndex(v => v is ObjectPropertyData o && o.Value.IsExport()
                && ((NormalExport)o.Value.ToExport(asset)).Data.Any(pd => pd.Name.ToString() == "SocketName"
                    && pd is NamePropertyData sn && sn.Value.ToString() == afterName));
            if (hit < 0) { Console.Error.WriteLine($"  --after: no socket named {afterName}"); return 1; }
            at = hit + 1;
        }
        added.InsertRange(at, newRefs);
        arr.Value = added.ToArray();
        Console.WriteLine($"  Sockets: {have.Count} -> {have.Count + n}");
        asset.Write(path);
        return 0;
    }

    private static int SetLoadingRangeCmd(string[] args)
    {
        var f = ParseFlags(args);
        var path = f["umap"];
        var asset = new UAsset(path, EngineVer, LoadMappings(f["mappings"]));
        if (!f.TryGetValue("range", out var rs) ||
            !float.TryParse(rs, System.Globalization.NumberStyles.Float,
                            System.Globalization.CultureInfo.InvariantCulture, out var range))
        { Console.Error.WriteLine("  set-loading-range: --range is required"); return 1; }
        SetGridLoadingRange(asset, f.GetValueOrDefault("grid", "MainGrid"), range);
        asset.Write(path);
        return 0;
    }

    private static int RegisterAndClone(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var cfg = (JObject)JToken.Parse(File.ReadAllText(f["spec"]));
        string mainIn  = (string)cfg["main-in"]!;
        string mainOut = (string)cfg["main-out"]!;
        var reg = (JArray?)cfg["register"] ?? new JArray();
        var clo = (JArray?)cfg["clone"]    ?? new JArray();

        if (reg.Count > 0)
        {
            var asset = new UAsset(mainIn, EngineVer, mappings);
            // Optional: widen WP's streaming radius. Vanilla MainGrid is
            // LoadingRange=25600 (256 m) over CellSize=12800 — fine for
            // sparse vanilla content, far too short once every cell carries
            // foliage, because a cell's worth of trees appears ~256 m ahead
            // of a moving vehicle. Applied once here, on the small map.
            if (cfg["loading-range"] != null)
            {
                double lr = (double)cfg["loading-range"]!;
                if (lr > 0) SetGridLoadingRange(asset, "MainGrid", (float)lr);
            }
            var batch = new RegisterBatch();        // the scans once; content is seeded cell by cell, as before
            foreach (var entry in reg)
            {
                var flags = new Dictionary<string, string>();
                foreach (var prop in ((JObject)entry).Properties())
                    flags[prop.Name] = prop.Value.ToString();
                RegisterOneCell(asset, flags, batch);
            }
            asset.Write(mainOut);
            Console.WriteLine($"  Wrote {mainOut} ({reg.Count} cells registered)");
        }

        foreach (var job in clo)
        {
            string dstPath = (string)job["dst-cell"]!;
            string outPath = (string)job["output"]!;
            var specArr = (JArray)job["spec"]!;
            Console.WriteLine($"  -- cell {Path.GetFileName(dstPath)} ({specArr.Count} clone(s))");
            CloneBatchBody(mappings, specArr, dstPath, outPath);
        }
        return 0;
    }

    // Run clone-batch over MANY cells in one process. Input JSON is an array of
    // {dst-cell, output, spec} objects. The big MotorTown.usmap mappings file
    // is loaded once — subprocess startup + mappings parse was the dominant
    // cost of calling clone-batch N times.
    private static int CloneSuperBatch(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var jobs = JArray.Parse(File.ReadAllText(f["spec"]));
        int n = 0;
        foreach (var job in jobs)
        {
            string dstPath = (string)job["dst-cell"]!;
            string outPath = (string)job["output"]!;
            var specArr = (JArray)job["spec"]!;
            Console.WriteLine($"  -- cell {Path.GetFileName(dstPath)} ({specArr.Count} clone(s))");
            CloneBatchBody(mappings, specArr, dstPath, outPath);
            n++;
        }
        Console.WriteLine($"clone-super-batch: processed {n} cell(s)");
        return 0;
    }

    private static int CloneBatch(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        string dstPath = f["dst-cell"];
        string outPath = f["output"];
        string specPath = f["spec"];
        var specArr = JArray.Parse(File.ReadAllText(specPath));
        return CloneBatchBody(mappings, specArr, dstPath, outPath);
    }

    private static int CloneBatchBody(Usmap mappings, JArray specArr, string dstPath, string outPath)
    {

        // Pre-load all BP .uasset files once into the shared mappings so
        // schema lookups succeed during cloning. preload_bp may be a single
        // path or semicolon-separated list (used when BP wrappers spawn
        // inner BPs via ChildActorComponents, both schemas must be loaded).
        var preloads = new HashSet<string>();
        foreach (var s in specArr)
        {
            var p = (string?)s["preload_bp"];
            if (string.IsNullOrEmpty(p)) continue;
            foreach (var path in p.Split(';'))
                if (!string.IsNullOrWhiteSpace(path)) preloads.Add(path);
        }
        foreach (var p in preloads)
        {
            try { _ = new UAsset(p, EngineVer, mappings); Console.WriteLine($"  Preloaded BP schema {Path.GetFileName(p)}"); }
            catch (Exception ex) { Console.Error.WriteLine($"  preload failed {p}: {ex.Message}"); }
        }

        var dst = new UAsset(dstPath, EngineVer, mappings);

        // Cache source assets (reload once per unique source file)
        var srcCache = new Dictionary<string, UAsset>();
        int dstLevelIdx = -1;
        for (int i = 0; i < dst.Exports.Count; i++)
            if (dst.Exports[i] is LevelExport) { dstLevelIdx = i; break; }
        if (dstLevelIdx < 0) throw new InvalidOperationException("No LevelExport in dst");
        int dstLevelNum = dstLevelIdx + 1;

        var replaceOps = new List<(int slot, int newActorNum)>();
        // Export names for the unique-label check, synced with exports appended since (22 Nov 2026): scanning every
        // export per suffix try made a batch of N same-source clones O(N^2 x exports) -- 1,200 treasure spawners, 68 min.
        var exportNames = new HashSet<string>(); int namesSynced = 0;
        // Bus stops asking to be wired to a terminal -- resolved after the
        // loop, when every stop's export index is known.
        var busLinks = new List<(int actorNum, string terminal)>();
        // InputInventoryShare (17 Nov 2026): a point lists the sibling points whose INPUT stock it draws on -- the vanilla
        // steel mill carries [its three drops]. Specs name each other by "share_key" within this batch.
        var shareKeys = new Dictionary<string, int>();
        var shareLinks = new List<(int actorNum, List<string> targets)>();

        for (int idx = 0; idx < specArr.Count; idx++)
        {
            var s = specArr[idx];
            string srcPath = (string)s["source_umap"]!;
            string srcActorName = (string)s["source_actor"]!;
            double tx = (double)s["x"]!;
            double ty = (double)s["y"]!;
            double tz = (double)s["z"]!;
            double? tsx = (double?)s["scale_x"];
            double? tsy = (double?)s["scale_y"];
            double? tsz = (double?)s["scale_z"];
            double? tPitch = (double?)s["pitch"];
            double? tYaw   = (double?)s["yaw"];
            double? tRoll  = (double?)s["roll"];

            if (!srcCache.TryGetValue(srcPath, out var src))
            {
                src = new UAsset(srcPath, EngineVer, mappings);
                srcCache[srcPath] = src;
            }

            // Locate source actor
            int srcIdx = -1;
            for (int i = 0; i < src.Exports.Count; i++)
                if (src.Exports[i].ObjectName.ToString().Contains(srcActorName)) { srcIdx = i; break; }
            if (srcIdx < 0)
            {
                Console.Error.WriteLine($"  [{idx}] source actor '{srcActorName}' not found");
                continue;
            }
            int srcActorNum = srcIdx + 1;
            var srcActor = src.Exports[srcIdx];
            // 27 Dec 2026 (police station seats): vanilla only has some seat classes ATTACHED to another actor (a chair on a table).
            // "detach_root" clones one as a free-standing actor; left attached, the closure below would drag the parent's component along.
            if (((bool?)s["detach_root"] ?? false) && srcActor is NormalExport dra
                && dra.Data.OfType<ObjectPropertyData>().FirstOrDefault(x => x.Name.ToString() == "RootComponent") is ObjectPropertyData drp
                && drp.Value.Index > 0 && src.Exports[drp.Value.Index - 1] is NormalExport drc
                && drc.Data.OfType<ObjectPropertyData>().FirstOrDefault(x => x.Name.ToString() == "AttachParent") is ObjectPropertyData dap)
            {
                foreach (var l in new[] { drc.SerializationBeforeSerializationDependencies, drc.CreateBeforeSerializationDependencies,
                                          drc.SerializationBeforeCreateDependencies, drc.CreateBeforeCreateDependencies })
                    l.RemoveAll(x => x.Index == dap.Value.Index);
                drc.Data.Remove(dap);
                Console.WriteLine($"  detach_root: {srcActor.ObjectName} freed from export #{dap.Value.Index}");
            }

            // BFS: transitive closure of exports the clone brings along.
            // (a) direct children via OuterIndex, always.
            // (b) ObjectProperty refs into the source package — skipped when
            //     RECURSE_REFS is false; in that case the cloned ref becomes
            //     null (FPackageIndex 0) and UE respawns ChildActor targets
            //     from the class archetype at runtime.
            bool mainInject = (bool?)s["main_inject"] ?? false;
            // Same package (a persistent-level source cloned into the persistent
            // level): refs to sibling actors (e.g. InputInventoryShare -> other
            // delivery points) stay valid via pass-through in RemapIdx, and
            // recursing would duplicate them as new actors. A source from a CELL
            // cloned into the main map is a different package and needs the
            // normal remap -- main_inject alone used to mean "same package".
            bool srcEqDst = mainInject && string.Equals(src.FolderName?.Value, dst.FolderName?.Value,
                                                        StringComparison.OrdinalIgnoreCase);
            bool recurseRefs = !srcEqDst
                && !("1" == Environment.GetEnvironmentVariable("CLONE_NO_RECURSE_REFS"));
            var cloneSet = new List<int> { srcIdx };
            var seen = new HashSet<int> { srcIdx };
            void AddRefsFromProp(PropertyData p)
            {
                if (!recurseRefs) return;
                if (p is ObjectPropertyData op && op.Value != null)
                {
                    int idxRef = op.Value.Index;
                    if (idxRef > 0 && idxRef - 1 < src.Exports.Count && !seen.Contains(idxRef - 1))
                    {
                        var tgt = src.Exports[idxRef - 1];
                        // Never recurse into the Level itself or package-level stuff
                        if (tgt is LevelExport) return;
                        seen.Add(idxRef - 1);
                        cloneSet.Add(idxRef - 1);
                    }
                }
                else if (p is ArrayPropertyData ap && ap.Value != null)
                    foreach (var inner in ap.Value) AddRefsFromProp(inner);
                else if (p is StructPropertyData sp2 && sp2.Value != null)
                    foreach (var inner in sp2.Value) AddRefsFromProp(inner);
            }
            for (int qi = 0; qi < cloneSet.Count; qi++)
            {
                int srcExpZero = cloneSet[qi];
                // (a) direct children
                int srcExpOne = srcExpZero + 1;
                for (int i = 0; i < src.Exports.Count; i++)
                {
                    if (src.Exports[i].OuterIndex.Index == srcExpOne && !seen.Contains(i))
                    { seen.Add(i); cloneSet.Add(i); }
                }
                // (b) Property refs in Data (NormalExport only)
                if (src.Exports[srcExpZero] is NormalExport nexp)
                    foreach (var p in nexp.Data) AddRefsFromProp(p);
            }

            int newActorNum = dst.Exports.Count + 1;
            if ((string?)s["bus_link"] is string blTerm && blTerm.Length > 0)
                busLinks.Add((newActorNum, blTerm));
            if ((string?)s["share_key"] is string shKey && shKey.Length > 0)
                shareKeys[shKey] = newActorNum;
            if (s["inventory_share"] is JArray shArr && shArr.Count > 0)
                shareLinks.Add((newActorNum, shArr.Select(t => (string)t!).ToList()));
            // Assign new indices in cloneSet order. cloneSet[0] = actor.
            var idxMap = new Dictionary<int, int>();  // 1-based src -> 1-based dst
            for (int k = 0; k < cloneSet.Count; k++)
                idxMap[cloneSet[k] + 1] = newActorNum + k;
            // Legacy aliases used below
            var srcChildren = cloneSet.Skip(1).ToList();
            int[] newChildNums = Enumerable.Range(1, cloneSet.Count - 1).Select(k => newActorNum + k).ToArray();

            var importRemap = new Dictionary<int, int>();
            int RemapImport(int srcImportIdx1Based)
            {
                int zero = -srcImportIdx1Based - 1;
                if (importRemap.TryGetValue(zero, out var cached)) return cached;
                var simp = src.Imports[zero];
                int outer = simp.OuterIndex.Index;
                int mappedOuter = outer < 0 ? RemapImport(outer) : 0;
                string objName = simp.ObjectName.ToString();
                string className = simp.ClassName.ToString();
                string classPkg  = simp.ClassPackage.ToString();
                int dstIdx = -1;
                for (int i = 0; i < dst.Imports.Count; i++)
                {
                    var di = dst.Imports[i];
                    if (di.ObjectName.ToString() == objName && di.ClassName.ToString() == className && di.OuterIndex.Index == mappedOuter)
                    { dstIdx = -(i + 1); break; }
                }
                if (dstIdx == -1)
                {
                    EnsureName(dst, objName); EnsureName(dst, className); EnsureName(dst, classPkg);
                    dst.Imports.Add(SplitImport(classPkg, className, new FPackageIndex(mappedOuter), objName, simp.bImportOptional, dst));
                    dstIdx = -dst.Imports.Count;
                }
                importRemap[zero] = dstIdx;
                return dstIdx;
            }
            // For main-injection src and dst are the same package — imports
            // are identical so pass them through (avoids creating duplicate
            // import entries). Export refs still go through idxMap; refs to
            // sibling actors we didn't clone get nulled rather than pointing
            // at source-side runtime state.
            int RemapIdx(int i)
            {
                if (i == 0) return 0;
                if (i > 0)
                {
                    if (idxMap.TryGetValue(i, out var mapped)) return mapped;
                    if (i - 1 < src.Exports.Count && src.Exports[i - 1] is LevelExport) return dstLevelNum;
                    if (srcEqDst) return i;  // sibling persistent-level actor — keep ref valid
                    return 0;
                }
                if (srcEqDst) return i;
                return RemapImport(i);
            }
            // UAssetAPI's PropertyData.Clone() is MemberwiseClone → shallow.
            // For StructPropertyData the .Value List<PropertyData> is the SAME
            // reference as source's. If we later mutate refs inside those
            // structs (e.g. RemapPropRefs recursing through Array/Struct),
            // we corrupt the source and any subsequent clone of the same
            // source sees the mutated state. Recursive deep-clone fixes it.
            // Re-bind an FName to the destination package. Clone() keeps
            // FNames bound to the SOURCE asset (Asset + source NameMap
            // index); written into a DIFFERENT package (a WP cell) those
            // indices point at the wrong/out-of-range NameMap slot, which
            // the engine dereferences as a garbage pointer -> world-load
            // EXCEPTION_ACCESS_VIOLATION. Reading .Value (still src-bound)
            // yields the correct string; we rebuild the FName against dst,
            // which adds the string to dst's NameMap and fixes the index.
            FName RebaseName(FName f)
            {
                // a versioned dst writes property names, so a dummy (name parsed unversioned) must be bound too
                if (f == null || (f.IsDummy && dst.HasUnversionedProperties)) return f;
                string s;
                try { s = f.Value?.Value; } catch { return f; }
                if (string.IsNullOrEmpty(s)) return f;
                return new FName(dst, s, f.Number);
            }
            PropertyData DeepCloneProp(PropertyData p)
            {
                var c = (PropertyData)p.Clone();
                c.Name = RebaseName(c.Name);
                switch (c)
                {
                    case NamePropertyData npd:   npd.Value = RebaseName(npd.Value); break;
                    case EnumPropertyData epd:
                        epd.Value = RebaseName(epd.Value);
                        epd.EnumType = RebaseName(epd.EnumType);
                        epd.InnerType = RebaseName(epd.InnerType);
                        break;
                    case BytePropertyData bpd:
                        bpd.EnumType  = RebaseName(bpd.EnumType);
                        bpd.EnumValue = RebaseName(bpd.EnumValue);
                        break;
                    case StructPropertyData spd2: spd2.StructType = RebaseName(spd2.StructType); break;
                    case ArrayPropertyData apd:   apd.ArrayType   = RebaseName(apd.ArrayType);   break;
                    case MapPropertyData mpd:
                        mpd.KeyType   = RebaseName(mpd.KeyType);
                        mpd.ValueType = RebaseName(mpd.ValueType);
                        break;
                    // own copies (a clone shares the source's array, and the remap would hit the source too) with
                    // the bound function's name rebased into dst
                    case MulticastDelegatePropertyData mdd when mdd.Value != null:
                        mdd.Value = mdd.Value.Select(x => new FDelegate(x.Object, RebaseName(x.Delegate))).ToArray(); break;
                    case DelegatePropertyData ddp when ddp.Value != null:
                        ddp.Value = new FDelegate(ddp.Value.Object, RebaseName(ddp.Value.Delegate)); break;
                }
                if (c is StructPropertyData scp && scp.Value != null)
                    scp.Value = scp.Value.Select(DeepCloneProp).ToList();
                else if (c is ArrayPropertyData acp && acp.Value != null)
                    acp.Value = acp.Value.Select(DeepCloneProp).ToArray();
                else if (c is MapPropertyData mcp && mcp.Value != null)
                {
                    var nm = new UAssetAPI.UnrealTypes.TMap<PropertyData, PropertyData>();
                    foreach (var kv in mcp.Value) nm.Add(DeepCloneProp(kv.Key), DeepCloneProp(kv.Value));
                    mcp.Value = nm;
                }
                return c;
            }
            Export DeepClone(Export e)
            {
                Export d;
                if (e is NormalExport ne)
                {
                    d = new NormalExport
                    {
                        Data = ne.Data.Select(DeepCloneProp).ToList(),
                        ObjectGuid = ne.ObjectGuid,
                        SerializationControl = ne.SerializationControl,
                        Operation = ne.Operation,
                        HasLeadingFourNullBytes = ne.HasLeadingFourNullBytes,
                    };
                }
                else if (e is RawExport re)
                {
                    d = new RawExport { Data = re.Data != null ? (byte[])re.Data.Clone() : Array.Empty<byte>() };
                }
                else throw new InvalidOperationException($"Unsupported {e.GetType().Name}");
                d.Asset = dst;
                string objName = e.ObjectName.ToString();
                EnsureName(dst, objName);
                d.ObjectName = FName.FromString(dst, objName);
                d.ClassIndex    = new FPackageIndex(RemapIdx(e.ClassIndex.Index));
                d.SuperIndex    = new FPackageIndex(RemapIdx(e.SuperIndex.Index));
                d.TemplateIndex = new FPackageIndex(RemapIdx(e.TemplateIndex.Index));
                d.OuterIndex    = new FPackageIndex(RemapIdx(e.OuterIndex.Index));
                d.ObjectFlags = e.ObjectFlags;
                d.bForcedExport = e.bForcedExport;
                d.bNotForClient = e.bNotForClient; d.bNotForServer = e.bNotForServer;
                d.PackageGuid = e.PackageGuid; d.PackageFlags = e.PackageFlags;
                d.bNotAlwaysLoadedForEditorGame = e.bNotAlwaysLoadedForEditorGame;
                d.bIsAsset = e.bIsAsset; d.GeneratePublicHash = e.GeneratePublicHash;
                d.IsInheritedInstance = e.IsInheritedInstance;
                d.SerializationBeforeSerializationDependencies = e.SerializationBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIdx(x.Index))).ToList();
                d.CreateBeforeSerializationDependencies        = e.CreateBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIdx(x.Index))).ToList();
                d.SerializationBeforeCreateDependencies        = e.SerializationBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIdx(x.Index))).ToList();
                d.CreateBeforeCreateDependencies               = e.CreateBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIdx(x.Index))).ToList();
                d.Extras = e.Extras != null ? (byte[])e.Extras.Clone() : null;
                // a versioned dst keeps a MID's trailing tagged properties with NAME-MAP INDICES (ParentLayerIndexRemap,
                // ArrayProperty, ...): copied verbatim from another package they name garbage -> "Serial size mismatch" on load
                if (!srcEqDst && !dst.HasUnversionedProperties && d.Extras != null && d.Extras.Length > 16
                    && e.GetExportClassType()?.Value?.Value == "MaterialInstanceDynamic")
                {
                    var rb = RebaseTaggedStream(d.Extras, 8, src, dst);
                    if (rb != null) d.Extras = rb;
                    else Console.WriteLine($"  WARN {objName}: MID extras not a tag stream at 8 -- copied verbatim");
                }
                return d;
            }
            void RemapPropRefs(PropertyData p)
            {
                if (p is ObjectPropertyData op && op.Value != null)
                    op.Value = new FPackageIndex(RemapIdx(op.Value.Index));
                else if (p is ArrayPropertyData ap && ap.Value != null)
                    foreach (var inner in ap.Value) RemapPropRefs(inner);
                else if (p is StructPropertyData sp2 && sp2.Value != null)
                    foreach (var inner in sp2.Value) RemapPropRefs(inner);
                else if (p is MapPropertyData mp2 && mp2.Value != null)
                    foreach (var kv in mp2.Value) { RemapPropRefs(kv.Key); RemapPropRefs(kv.Value); }
                // Event bindings (20 Nov 2026, learnt from XeX-ObliViion's mappatch): a light's MTComponentLOD.OnUpdate
                // names the light actor by export index; left unmapped it named whatever export had that index in the
                // destination, and copied lights never switched on. Multicast covers the inline and sparse kinds too.
                else if (p is MulticastDelegatePropertyData md && md.Value != null)
                    foreach (var dg in md.Value) dg.Object = new FPackageIndex(RemapIdx(dg.Object.Index));
                else if (p is DelegatePropertyData dp && dp.Value != null)
                    dp.Value.Object = new FPackageIndex(RemapIdx(dp.Value.Object.Index));
            }

            // Clone every export in the closure. DeepClone preserves OuterIndex
            // via RemapIdx (which looks at idxMap); this works naturally for
            // both direct children (OuterIndex == srcActorNum -> newActorNum)
            // AND transitively-discovered refs whose Outer is PersistentLevel
            // or another cloned export.
            Export? newActor = null;
            for (int k = 0; k < cloneSet.Count; k++)
            {
                var cloned = DeepClone(src.Exports[cloneSet[k]]);
                if (k == 0)
                {
                    cloned.OuterIndex = new FPackageIndex(dstLevelNum);
                    newActor = cloned;
                    string label = (string?)s["label"] ?? $"{srcActor.ObjectName}_MOD";
                    int suffix = 0; string finalLabel = label;
                    for (; namesSynced < dst.Exports.Count; namesSynced++)
                        exportNames.Add(dst.Exports[namesSynced].ObjectName.ToString());
                    while (exportNames.Contains(finalLabel))
                        finalLabel = $"{label}_{++suffix}";
                    cloned.ObjectName = FName.FromString(dst, finalLabel);
                    EnsureName(dst, finalLabel);
                }
                dst.Exports.Add(cloned);
            }

            // Optional: repoint the cloned actor at a NEW BP class shipped by
            // the mod (makes it a distinct delivery-point type rather than
            // another copy of the source's class). ClassIndex/TemplateIndex
            // are remapped to imports that resolve to /Game/<target_bp_path>.
            string? tgtPath  = (string?)s["target_bp_path"];
            string? tgtClass = (string?)s["target_bp_class"];
            // Hoisted so the child-component pass below can add the same arcs.
            int arcClsIdx = 0, arcTplIdx = 0;
            string arcSrcCls = "";
            if (newActor != null && !string.IsNullOrEmpty(tgtPath) && !string.IsNullOrEmpty(tgtClass))
            {
                int srcClsZ = -srcActor.ClassIndex.Index - 1;
                int srcTplZ = -srcActor.TemplateIndex.Index - 1;
                var srcClsImp = src.Imports[srcClsZ];
                var srcTplImp = src.Imports[srcTplZ];
                int srcPkgZ  = -srcClsImp.OuterIndex.Index - 1;
                var srcPkgImp = src.Imports[srcPkgZ];

                // New package import (/Game/.../ModDrop_1)
                EnsureName(dst, tgtPath!);
                EnsureName(dst, srcPkgImp.ClassPackage.ToString());
                EnsureName(dst, srcPkgImp.ClassName.ToString());
                dst.Imports.Add(SplitImport(
                    srcPkgImp.ClassPackage.ToString(), srcPkgImp.ClassName.ToString(),
                    new FPackageIndex(0), tgtPath!, srcPkgImp.bImportOptional, dst));
                int newPkgIdx = -dst.Imports.Count;

                // New class import (ModDrop_1_C, outer = new package)
                EnsureName(dst, tgtClass!);
                EnsureName(dst, srcClsImp.ClassPackage.ToString());
                EnsureName(dst, srcClsImp.ClassName.ToString());
                dst.Imports.Add(SplitImport(
                    srcClsImp.ClassPackage.ToString(), srcClsImp.ClassName.ToString(),
                    new FPackageIndex(newPkgIdx), tgtClass!, srcClsImp.bImportOptional, dst));
                int newClsIdx = -dst.Imports.Count;

                // New template import (Default__ModDrop_1_C, classpkg = new path)
                string tplName = "Default__" + tgtClass;
                EnsureName(dst, tplName);
                dst.Imports.Add(SplitImport(
                    tgtPath!, tgtClass!,
                    new FPackageIndex(newPkgIdx), tplName, srcTplImp.bImportOptional, dst));
                int newTplIdx = -dst.Imports.Count;

                newActor.ClassIndex    = new FPackageIndex(newClsIdx);
                newActor.TemplateIndex = new FPackageIndex(newTplIdx);

                // EDL preload arcs. The cloned actor's dependency lists still
                // reference the SOURCE class/template imports (Farm_Corn_C),
                // remapped — but the actor's class is now Mod*_C. Without an
                // arc to the NEW class import, the event-driven loader may
                // create the actor before the rewritten BP package finishes
                // serializing -> LowLevelFatalError "request for <Class> but
                // it was still waiting for serialization" on world load.
                // (Latent bug; load-order luck masked it until the base-map
                // regen shifted ordering.) Add explicit arcs to the new class
                // + template imports so the BP package is always serialized
                // before the actor is created. The stale source-class arc is
                // left in place — harmless, that import still exists.
                newActor.SerializationBeforeCreateDependencies ??= new System.Collections.Generic.List<FPackageIndex>();
                if (!newActor.SerializationBeforeCreateDependencies.Any(d => d.Index == newClsIdx))
                    newActor.SerializationBeforeCreateDependencies.Add(new FPackageIndex(newClsIdx));
                if (!newActor.SerializationBeforeCreateDependencies.Any(d => d.Index == newTplIdx))
                    newActor.SerializationBeforeCreateDependencies.Add(new FPackageIndex(newTplIdx));
                arcClsIdx = newClsIdx;
                arcSrcCls = srcClsImp.ObjectName.ToString();
                arcTplIdx = newTplIdx;
                Console.WriteLine($"  Rewrote actor class {srcClsImp.ObjectName} -> {tgtClass} ({tgtPath}) + EDL preload arc to new class");
            }
            // Remap prop refs on every newly-added export (they still hold
            // source-side FPackageIndex values until now).
            for (int k = 0; k < cloneSet.Count; k++)
            {
                int dstIdx = idxMap[cloneSet[k] + 1] - 1;
                if (dst.Exports[dstIdx] is NormalExport nc)
                    foreach (var p in nc.Data) RemapPropRefs(p);
            }
            // 9 Dec 2026: a same-package clone passes ChildActor through, so its ChildActorComponent names the SOURCE's
            // child actor and takes it over at OnRegister (UChildActorComponent re-attaches an existing ChildActor).
            // fresh_child_actors nulls those refs: UE then spawns a new child from ChildActorClass.
            if ((bool?)s["fresh_child_actors"] ?? false)
                for (int k = 0; k < cloneSet.Count; k++)
                    if (dst.Exports[idxMap[cloneSet[k] + 1] - 1] is NormalExport nc2)
                        foreach (var p in nc2.Data.OfType<ObjectPropertyData>())
                            if (p.Name.ToString() == "ChildActor" && p.Value.Index > 0 && p.Value.Index < newActorNum)
                            {
                                Console.WriteLine($"  fresh_child_actors: {nc2.ObjectName}.ChildActor #{p.Value.Index} -> null");
                                p.Value = new FPackageIndex(0);
                            }

            // Normalize component Extras. Source-side Extras for primitive
            // components sometimes embed extra FPackageIndex values pointing
            // into the source package (observed 44-byte Extras with negative
            // import + positive export int32s). We can't safely remap those
            // bytes because we don't know the layout; since the engine
            // accepts the minimal SCS Extras pattern (16 bytes for primitives,
            // 4 bytes for scene-only components), force that shape on every
            // NON-actor cloned export so the dst has no dangling refs.
            // NO extra arcs on the child components. Adding them was tried
            // and made things worse rather than better.
            //
            // The reasoning was sound -- a component's archetype is the
            // like-named subobject of the class default object, so the CDO
            // must be serialized before the component is created, or the
            // load fatals with "had RF_NeedLoad when being set up as an
            // archetype". But the arcs did not deliver it. Vanilla children
            // carry SBCD=2, pointing at package-local EXPORTS; the added
            // pair pointed at IMPORTS and took them to 4, and the crash
            // simply moved to a different delivery point instead of going
            // away. Everything else was checked and matches vanilla exactly:
            // the cloned class package is arc-for-arc identical to its
            // source, it ships, the children have the same outers, and the
            // 688 CDO-subobject imports are the same on both sides.
            //
            // So the ordering problem is real and this is not the lever for
            // it. Removed rather than left in, because an arc table holding
            // index values the loader does not expect there is not a
            // harmless no-op to leave lying around while the real cause is
            // still open.

            // Import for Default__<tgtClass>:<name>, i.e. the new CDO's like-named subobject.
            int NewCdoSub(UAssetAPI.Import like)
            {
                string subName = like.ObjectName.ToString();
                for (int q = 0; q < dst.Imports.Count; q++)
                    if (dst.Imports[q].OuterIndex.Index == arcTplIdx && dst.Imports[q].ObjectName.ToString() == subName)
                        return -(q + 1);
                EnsureName(dst, subName);
                EnsureName(dst, like.ClassPackage.ToString());
                EnsureName(dst, like.ClassName.ToString());
                dst.Imports.Add(SplitImport(like.ClassPackage.ToString(), like.ClassName.ToString(),
                    new FPackageIndex(arcTplIdx), subName, like.bImportOptional, dst));
                return -dst.Imports.Count;
            }
            bool IsOldCdoSub(FPackageIndex x)
            {
                if (!x.IsImport()) return false;
                var o = dst.Imports[-x.Index - 1].OuterIndex;
                return o.IsImport() && o.Index != arcTplIdx
                    && dst.Imports[-o.Index - 1].ObjectName.ToString().StartsWith("Default__", StringComparison.Ordinal);
            }

            // The ACTOR is what needs the subobject arcs. Vanilla's SBCD names every CDO
            // subobject (Default__FastFood_Storage_C:SceneComponent, :NavLocationComponent),
            // because creating the actor instantiates its default subobjects from them. The
            // clone kept the vanilla ones and never got Default__<Mod>_C's, so creation raced
            // the Mod package: "had RF_NeedLoad when being set up as an archetype ... in
            // FastFood_Storage2_11_MOD" (2 Nov 2026).
            if (arcTplIdx != 0)
                foreach (var d in newActor.SerializationBeforeCreateDependencies.Where(IsOldCdoSub).ToList())
                {
                    int sub = NewCdoSub(dst.Imports[-d.Index - 1]);
                    if (!newActor.SerializationBeforeCreateDependencies.Any(x => x.Index == sub))
                        newActor.SerializationBeforeCreateDependencies.Add(new FPackageIndex(sub));
                }

            for (int k = 1; k < cloneSet.Count; k++)  // skip k=0 (the actor itself)
            {
                int dstIdx = idxMap[cloneSet[k] + 1] - 1;
                var exp = dst.Exports[dstIdx];

                // Move the child's ARCHETYPE onto the new class's CDO.
                //
                // Rewriting the actor's class repointed the actor and left its
                // components behind: ConstructionSite2_MOD_1 became a
                // Mod979A7326D725B_C while its SceneComponent kept an archetype
                // whose outer was Default__ConstructionSite_C -- the vanilla
                // class. UE does not follow that stale import. It resolves the
                // archetype by NAME inside the actor's class, reaches
                // Default__Mod979A7326D725B_C:SceneComponent in a package
                // nothing forced to serialize, and fatals: "had RF_NeedLoad
                // when being set up as an archetype".
                //
                // This is why the earlier attempt failed. Arcs were added to
                // the class and template imports, which serializes the CDO but
                // not the CDO's SUBOBJECTS -- and the subobject is what the
                // archetype lookup lands on. The arc has to name the subobject
                // itself, which first requires an import for it to exist.
                if (arcTplIdx != 0 && IsOldCdoSub(exp.TemplateIndex))
                {
                    var timp = dst.Imports[-exp.TemplateIndex.Index - 1];
                    {
                        string subName = timp.ObjectName.ToString();
                        int subIdx = NewCdoSub(timp);
                        exp.TemplateIndex = new FPackageIndex(subIdx);
                        exp.SerializationBeforeCreateDependencies ??= new System.Collections.Generic.List<FPackageIndex>();
                        if (!exp.SerializationBeforeCreateDependencies.Any(d => d.Index == subIdx))
                            exp.SerializationBeforeCreateDependencies.Add(new FPackageIndex(subIdx));
                        Console.WriteLine($"    archetype: {subName} -> Default__{tgtClass}:{subName}");
                    }
                }
                // 24 Dec 2026: same for SCS components, whose archetype is <var>_GEN_VARIABLE under the CLASS. The
                // cooked loader serializes against TemplateIndex (AsyncLoading.cpp EventDrivenIndexToObject), so a
                // vanilla template meant the vanilla defaults (the dive shop sold Biker 02's SellItems). Opt-in: only
                // a class that kept its SCS variable names (rename_class_only) is sure to have the like-named template.
                else if (arcClsIdx != 0 && ((bool?)s["scs_archetypes"] ?? false) && exp.TemplateIndex.IsImport())
                {
                    var timp = dst.Imports[-exp.TemplateIndex.Index - 1];
                    string subName = timp.ObjectName.ToString();
                    // only the source class's OWN templates: one inherited from a parent class stays the parent's (the police vendor, 28 Dec 2026)
                    if (timp.OuterIndex.IsImport() && dst.Imports[-timp.OuterIndex.Index - 1].ObjectName.ToString() == arcSrcCls
                        && subName.EndsWith("_GEN_VARIABLE", StringComparison.Ordinal))
                    {
                        int subIdx = 0;
                        for (int q = 0; q < dst.Imports.Count && subIdx == 0; q++)
                            if (dst.Imports[q].OuterIndex.Index == arcClsIdx && dst.Imports[q].ObjectName.ToString() == subName)
                                subIdx = -(q + 1);
                        if (subIdx == 0)
                        {
                            EnsureName(dst, subName);
                            EnsureName(dst, timp.ClassPackage.ToString());
                            EnsureName(dst, timp.ClassName.ToString());
                            dst.Imports.Add(SplitImport(timp.ClassPackage.ToString(), timp.ClassName.ToString(),
                                new FPackageIndex(arcClsIdx), subName, timp.bImportOptional, dst));
                            subIdx = -dst.Imports.Count;
                        }
                        exp.TemplateIndex = new FPackageIndex(subIdx);
                        exp.SerializationBeforeCreateDependencies ??= new System.Collections.Generic.List<FPackageIndex>();
                        if (!exp.SerializationBeforeCreateDependencies.Any(d => d.Index == subIdx))
                            exp.SerializationBeforeCreateDependencies.Add(new FPackageIndex(subIdx));
                        Console.WriteLine($"    archetype: {subName} -> {tgtClass}:{subName}");
                    }
                }

                if (exp is NormalExport ncn)
                {
                    // Inherited DefaultSubObjects (Box on a BP actor, Root etc.)
                    // use 4-byte extras — their source's Extras is already safe.
                    if (exp.IsInheritedInstance) continue;

                    // Keep the SOURCE's Extras whenever they carry nothing to
                    // remap. All-zero bytes hold no package indices, so copying
                    // them verbatim is exact -- and exact beats inferring a
                    // shape from a class name. BusStop_01's Box is a
                    // BoxComponent with FOUR zero bytes, not the sixteen the
                    // rule below assumes for anything primitive-shaped, and
                    // forcing sixteen made its export header claim twelve bytes
                    // more than the loader reads: "Serial size mismatch: Got
                    // 21, Expected 33". The normalization is still needed for
                    // the 44-byte extras that DO embed source-package indices;
                    // it just should not touch the ones that are plainly safe.
                    if (exp.Extras != null && exp.Extras.Length <= 16
                        && exp.Extras.All(b => b == 0))
                        continue;
                    // The SCS-primitive pattern holds no indices either. Its
                    // owners are not all "*MeshComponent" by name
                    // (MTTrafficLightComponent carries it), and the name rule
                    // below cut that one to 4 bytes.
                    if (exp.Extras != null && exp.Extras.SequenceEqual(new byte[] { 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0 }))
                        continue;

                    string className = exp.ClassIndex.IsImport() ? exp.ClassIndex.ToImport(dst).ObjectName.ToString() : "";

                    // COMPONENTS ONLY. The 4-or-16 byte shape below is a fact
                    // about components, and applying it to anything else
                    // destroys data. A UModel keeps its entire BSP geometry in
                    // Extras -- 3610 bytes for a zone volume's box, with
                    // Data.Count=0 because UAssetAPI does not model UModel --
                    // so truncating it to 4 left the export declaring 10 bytes
                    // where the loader read 124, and the world load died on
                    // "Serial size mismatch: Got 124, Expected 10".
                    if (!className.EndsWith("Component", StringComparison.Ordinal))
                        continue;

                    // BoxComponent is NOT in this list: its trailing data is a
                    // count-prefixed list (vanilla 4/60/88 bytes), so sixteen
                    // bytes read as count 0 + 12 stray bytes -- the RaceSection
                    // clones' "Serial size mismatch: Got 89, Expected 101".
                    bool isPrimitive = className.Contains("MeshComponent")
                                       || className == "StaticMeshComponent" || className == "SkeletalMeshComponent"
                                       || className == "InstancedStaticMeshComponent";
                    if (isPrimitive)
                        ncn.Extras = new byte[] { 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0 };
                    else if (exp.Extras != null && exp.Extras.Length != 4)
                        ncn.Extras = new byte[] { 0, 0, 0, 0 };
                }
            }

            // Set location + rotation on the actor's ROOT component ONLY.
            //
            // The root component's RelativeLocation is the actor's world
            // position (the root has no parent, so relative == world). Every
            // OTHER scene component is attached beneath the root and carries a
            // SMALL relative offset; overwriting those with the absolute world
            // coord flings them ~1e6 units away from the actor and the meshes
            // render nowhere near the target — the "no actor at the gas
            // station" symptom. Simple actors (parking) only have a root with a
            // transform so the old set-on-every-child loop happened to work;
            // multi-component actors (FuelPump: 8 components) break.
            //
            // Resolve the root from the actor's RootComponent property (already
            // remapped to the new export index by RemapPropRefs above). Fall
            // back to a child named like a root, then — last resort — the old
            // behavior so we never silently skip positioning.
            int rootExportNum = -1;
            if (newActor is NormalExport rootProbe)
            {
                foreach (var p in rootProbe.Data)
                    if (p.Name.ToString() == "RootComponent"
                        && p is ObjectPropertyData rcop && rcop.Value != null && rcop.Value.IsExport())
                    { rootExportNum = rcop.Value.Index; break; }
            }
            if (rootExportNum < 0)
            {
                foreach (var n in newChildNums)
                {
                    string cn = dst.Exports[n - 1].ObjectName.ToString();
                    if (cn == "DefaultSceneRoot" || cn == "RootComponent" || cn == "Root" || cn == "Scene")
                    { rootExportNum = n; break; }
                }
            }
            void ApplyTransform(NormalExport nc)
            {
                bool setLoc = false, setRot = false, setScale = false;
                foreach (var p in nc.Data)
                {
                    // A zone is a unit box, sized entirely by scale: vanilla
                    // Gangjung is RelativeScale3D (1000, 1000, 500). Without
                    // this the clone inherits the source zone's footprint.
                    if (tsx != null && p.Name.ToString() == "RelativeScale3D"
                        && p is StructPropertyData ssc
                        && ssc.Value.Count > 0 && ssc.Value[0] is VectorPropertyData svp)
                    { svp.Value = new FVector(tsx.Value, tsy ?? tsx.Value, tsz ?? tsx.Value); setScale = true; }
                    if (p.Name.ToString() == "RelativeRotation" && p is StructPropertyData srot
                        && srot.Value.Count > 0 && srot.Value[0] is RotatorPropertyData rp)
                    { rp.Value = new FRotator(tPitch ?? rp.Value.Pitch, tYaw ?? rp.Value.Yaw, tRoll ?? rp.Value.Roll); setRot = true; }
                    if (p.Name.ToString() == "RelativeLocation" && p is StructPropertyData sloc
                        && sloc.Value.Count > 0 && sloc.Value[0] is VectorPropertyData vp)
                    { vp.Value = new FVector(tx, ty, tz); setLoc = true; }
                }
                // CREATE the property when the source didn't serialize one.
                // UE omits properties sitting at their default, so a source
                // actor whose root is at the origin has NO RelativeLocation to
                // overwrite — the clone then silently stays at (0,0,0) while
                // its map marker shows the intended spot. Every delivery point
                // landed at world origin this way.
                if (tsx != null && !setScale)
                {
                    EnsureName(dst, "RelativeScale3D");
                    EnsureName(dst, "Vector");
                    var svd = new VectorPropertyData(FName.FromString(dst, "RelativeScale3D"))
                    { Value = new FVector(tsx.Value, tsy ?? tsx.Value, tsz ?? tsx.Value) };
                    nc.Data.Add(new StructPropertyData(FName.FromString(dst, "RelativeScale3D"),
                                                       FName.FromString(dst, "Vector"))
                    { Value = new List<PropertyData> { svd } });
                    Console.WriteLine($"    (created RelativeScale3D on {nc.ObjectName} — source had none)");
                }
                if (!setLoc)
                {
                    EnsureName(dst, "RelativeLocation");
                    EnsureName(dst, "Vector");
                    var vpd = new VectorPropertyData(FName.FromString(dst, "RelativeLocation"))
                    { Value = new FVector(tx, ty, tz) };
                    var sp = new StructPropertyData(FName.FromString(dst, "RelativeLocation"),
                                                    FName.FromString(dst, "Vector"))
                    { Value = new List<PropertyData> { vpd } };
                    nc.Data.Add(sp);
                    Console.WriteLine($"    (created RelativeLocation on {nc.ObjectName} — source had none)");
                }
                if (!setRot && (tPitch.HasValue || tYaw.HasValue || tRoll.HasValue))
                {
                    EnsureName(dst, "RelativeRotation");
                    EnsureName(dst, "Rotator");
                    var rpd = new RotatorPropertyData(FName.FromString(dst, "RelativeRotation"))
                    { Value = new FRotator(tPitch ?? 0, tYaw ?? 0, tRoll ?? 0) };
                    var sp = new StructPropertyData(FName.FromString(dst, "RelativeRotation"),
                                                    FName.FromString(dst, "Rotator"))
                    { Value = new List<PropertyData> { rpd } };
                    nc.Data.Add(sp);
                }
            }
            if (rootExportNum > 0 && dst.Exports[rootExportNum - 1] is NormalExport rootNc)
            {
                ApplyTransform(rootNc);
                Console.WriteLine($"  Set transform on root component {rootNc.ObjectName} -> ({tx},{ty},{tz})");
            }
            else
            {
                // Couldn't identify a single root — apply to all (old behavior).
                Console.Error.WriteLine("  WARNING: no root component identified; setting transform on all children (may misplace nested components)");
                foreach (var n in newChildNums)
                    if (dst.Exports[n - 1] is NormalExport nc) ApplyTransform(nc);
            }
            // A road drawn in the editor: its own points on the cloned spline, its own settings.
            if (s["spline_points"] is JArray splPts && rootExportNum > 0 && newActor is NormalExport roadActor
                && dst.Exports[rootExportNum - 1] is NormalExport roadSpline)
            {
                var edits = new Dictionary<string, string>();
                foreach (var kind in new[] { "float", "int", "bool" })
                    if ((string?)s["road_" + kind] is string rv && rv.Length > 0) edits[kind] = rv;
                string? rerr = RewriteSpline(dst, roadActor, roadSpline, splPts) ?? ApplyPathEdits(dst, roadActor.Data, edits);
                if (rerr != null) throw new InvalidOperationException($"[{idx}] road: {rerr}");
                Console.WriteLine($"  road: {splPts.Count} spline points" + string.Concat(edits.Select(kv => $", {kv.Value}")));
            }
            // Per-clone property edits on the actor (19 Nov 2026): {"fname": "Configs.0.CargoKey=X", "float": "...", ...},
            // the same path syntax as set-component-props (ApplyPathEdits). The treasure spawners' cargo and cooldowns.
            if (s["actor_edits"] is JObject aeObj && newActor is NormalExport aeActor)
            {
                var ae = aeObj.Properties().ToDictionary(pp => pp.Name, pp => (string)pp.Value!);
                string? aerr = ApplyPathEdits(dst, aeActor.Data, ae);
                if (aerr != null) throw new InvalidOperationException($"[{idx}] actor_edits: {aerr}");
                AddObjectArcs(aeActor, ae);
                Console.WriteLine($"  actor edits: " + string.Join(", ", ae.Select(kv => kv.Value)));
            }
            // Per-clone edits on a COMPONENT of the clone (2 Dec 2026, the race courses): {"<component name>":
            // {"float": ..., "text": "PlaceName=Ns|Key|Source", "object": "StaticMesh=None", ...}}, same path syntax.
            if (s["component_edits"] is JObject ceObj)
            {
                foreach (var cp in ceObj.Properties())
                {
                    var target = newChildNums.Select(n => dst.Exports[n - 1]).OfType<NormalExport>()
                        .FirstOrDefault(x => x.ObjectName.ToString() == cp.Name);
                    if (target == null) throw new InvalidOperationException($"[{idx}] component_edits: no component {cp.Name}");
                    var ce = ((JObject)cp.Value).Properties().ToDictionary(pp => pp.Name, pp => (string)pp.Value!);
                    string? cerr = ApplyPathEdits(dst, target.Data, ce);
                    if (cerr != null) throw new InvalidOperationException($"[{idx}] component_edits {cp.Name}: {cerr}");
                    AddObjectArcs(target, ce);
                    Console.WriteLine($"  component edits {cp.Name}: " + string.Join(", ", ce.Select(kv => kv.Value)));
                }
            }
            // Regenerate FGuid in Extras. "actor_guid" (32 hex, UE's A B C D as ItemSellers_*.json writes it) fixes it
            // instead (23 Dec 2026: the dive shops, so the baked seller list can name them across builds).
            if (newActor.Extras != null && newActor.Extras.Length >= 44)
            {
                int strlen = BitConverter.ToInt32(newActor.Extras, 4);
                if (strlen > 0 && 8 + strlen + 16 <= newActor.Extras.Length)
                {
                    var ag = (string?)s["actor_guid"];
                    if (ag != null && ag.Length == 32)
                        for (int gi = 0; gi < 4; gi++)
                            BitConverter.GetBytes(Convert.ToUInt32(ag.Substring(gi * 8, 8), 16)).CopyTo(newActor.Extras, 8 + strlen + gi * 4);
                    else if (ag != null)
                        throw new InvalidOperationException($"[{idx}] actor_guid must be 32 hex digits: {ag}");
                    else
                        Guid.NewGuid().ToByteArray().CopyTo(newActor.Extras, 8 + strlen);
                }
            }
            // Persistent-level actors carry their identity metadata directly
            // in Extras: count(1) + strlen + actor-label + FGuid(16) + pad(16).
            // Cell actors have empty Extras and use the level body's metadata
            // table instead.
            //
            // IMPORTANT: when the cloned source actor ALREADY has Extras (the
            // normal case for Jeju persistent actors — CornFarm_2, FuelPump2,
            // etc.), preserve it verbatim. DeepClone copied the source's exact
            // Extras (its byte length is precisely what the actor's class
            // deserializes) and the FGuid in it was already regenerated above.
            // Synthesizing a fresh blob of a DIFFERENT length here corrupts the
            // recomputed SerialSize: the engine reads the object's real bytes,
            // then trips on the leftover oversized Extras — "Serial size
            // mismatch: Got <real>, Expected <real+diff>" / ACCESS_VIOLATION on
            // world load (the FuelPump gas-station crash). Only synthesize when
            // the clone genuinely lacks metadata (a source whose identity lived
            // in the level body table, so its own Extras came through empty).
            if (mainInject && newActor != null
                && (newActor.Extras == null || newActor.Extras.Length == 0))
            {
                string label = newActor.ObjectName.ToString();
                var nameBytes = System.Text.Encoding.UTF8.GetBytes(label);
                var ms = new System.IO.MemoryStream();
                var bw = new System.IO.BinaryWriter(ms);
                bw.Write((uint)1);                       // count
                bw.Write((uint)(nameBytes.Length + 1));  // strlen incl. null
                bw.Write(nameBytes);
                bw.Write((byte)0);
                bw.Write(Guid.NewGuid().ToByteArray());  // FGuid (16)
                bw.Write(new byte[16]);                  // pad
                newActor.Extras = ms.ToArray();
                Console.WriteLine($"  Synthesized {newActor.Extras.Length}b actor-metadata Extras for {label} (clone had none)");
            }
            else if (mainInject && newActor != null)
            {
                Console.WriteLine($"  Preserved {newActor.Extras.Length}b vanilla actor-metadata Extras for {newActor.ObjectName}");
            }

            // Regenerate per-actor identity GUIDs so multiple clones don't
            // collide in MT's save-game / marker-registry tables. Vanilla
            // delivery points key save state + map markers by
            // DeliveryPointGuid; sharing one across clones means only one
            // actor "exists" to those subsystems.
            //
            // CRITICAL: GUIDs MUST be deterministic across deploys.
            // Random GUIDs caused the player's save (keyed by GUID-from-
            // first-run) to mismatch the GUID-from-second-run, crashing
            // load. Hash the actor's stable identity (target class name
            // when present, otherwise ObjectName) into the GUID.
            if (mainInject && newActor is NormalExport guidExp)
            {
                string seedKey = !string.IsNullOrEmpty(tgtClass)
                    ? tgtClass
                    : newActor.ObjectName.ToString();
                Guid SeedGuid(string subKey)
                {
                    using var sha = System.Security.Cryptography.SHA1.Create();
                    var bytes = sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(
                        "MTLiveMap-DPGuid|" + seedKey + "|" + subKey));
                    var g = new byte[16];
                    Array.Copy(bytes, g, 16);
                    return new Guid(g);
                }
                guidExp.ObjectGuid = SeedGuid("ObjectGuid");
                int patched = 0;
                foreach (var p in guidExp.Data)
                {
                    string nm = p.Name.ToString();
                    if ((nm == "DeliveryPointGuid" || nm.EndsWith("Guid"))
                        && p is StructPropertyData spg
                        && spg.Value.Count > 0
                        && spg.Value[0] is UAssetAPI.PropertyTypes.Structs.GuidPropertyData gp)
                    {
                        gp.Value = SeedGuid(nm);
                        patched++;
                        Console.WriteLine($"  Regenerated {nm} GUID on {newActor.ObjectName} (deterministic)");
                    }
                }
                if (patched == 0)
                    Console.WriteLine($"  (no Guid struct properties found on actor — skipped GUID regen)");
            }

            // Optional in-game label override. The source actor's PointName
            // bytes inside its RawData carry the displayed name (e.g. vanilla
            // CornFarm_2 reads "NamwonCornFarm"). Byte-replace the matching
            // ASCII run with our custom label, zero-padded to the same length
            // — UE reads the FString to its declared length, displays up to
            // first null. Longer labels need full FString resize (TODO).
            // A zone identifies itself by ZoneKey, and MTZoneState is keyed
            // by it -- residents, NumResidents and BusTransportRate all hang
            // off that name. Cloning Gangjung's volume without renaming it
            // would give Arini a second volume claiming to BE Gangjung.
            string? zoneKey = (string?)s["zone_key"];
            if (!string.IsNullOrEmpty(zoneKey) && newActor is NormalExport zoneExp)
            {
                EnsureName(dst, zoneKey!);
                var zk = zoneExp.Data.FirstOrDefault(q => q.Name.ToString() == "ZoneKey");
                if (zk is NamePropertyData zkn)
                {
                    zkn.Value = FName.FromString(dst, zoneKey!);
                    Console.WriteLine($"  ZoneKey -> '{zoneKey}'");
                }
                else
                {
                    zoneExp.Data.Add(new NamePropertyData(FName.FromString(dst, "ZoneKey"))
                    { Value = FName.FromString(dst, zoneKey!) });
                    Console.WriteLine($"  ZoneKey -> '{zoneKey}' (created)");
                }

                // A box-brush source is a SMALL AREA, not a zone: the vanilla
                // volumes whose brush is a true 200-unit box are dealerships and
                // a landfill, and none of them carries AreaVolumeFlags at all.
                // Without Zone here the clone is a labelled area, not somewhere
                // people live.
                if (!zoneExp.Data.Any(q => q.Name.ToString() == "AreaVolumeFlags"))
                {
                    EnsureName(dst, "AreaVolumeFlags");
                    EnsureName(dst, "EMTAreaVolumeFlags");
                    EnsureName(dst, "EMTAreaVolumeFlags::Zone");
                    EnsureName(dst, "EnumProperty");
                    zoneExp.Data.Add(new ArrayPropertyData(FName.FromString(dst, "AreaVolumeFlags"))
                    {
                        ArrayType = FName.FromString(dst, "EnumProperty"),
                        Value = new PropertyData[] {
                            new EnumPropertyData(FName.FromString(dst, "AreaVolumeFlags")) {
                                EnumType = FName.FromString(dst, "EMTAreaVolumeFlags"),
                                Value    = FName.FromString(dst, "EMTAreaVolumeFlags::Zone") } }
                    });
                    Console.WriteLine("  AreaVolumeFlags -> Zone (created)");
                }

                // Drop AreaNameTexts. A real zone names itself with AreaName --
                // Gangjung has AreaName and no AreaNameTexts, Nobong has
                // AreaNameTexts and no AreaName -- and while both are present
                // the source's own name wins, so the clone reads "Nobong
                // Landfill" however carefully AreaName is patched.
                var ant = zoneExp.Data.FirstOrDefault(q => q.Name.ToString() == "AreaNameTexts");
                if (ant != null)
                {
                    zoneExp.Data.Remove(ant);
                    Console.WriteLine("  removed AreaNameTexts (the source's own name)");
                }

                // Same source has no AreaName, and the label patch below only
                // fills a property that already exists. Create one to write into.
                // Only when this volume is actually named. A zone tiled out of
                // several boxes has one labelled volume and the rest carry the
                // key alone -- an empty AreaName on each would put a blank
                // label on the map per box.
                if (!string.IsNullOrEmpty((string?)s["actor_label"])
                    && !zoneExp.Data.Any(q => q.Name.ToString() == "AreaName"))
                {
                    EnsureName(dst, "AreaName");
                    zoneExp.Data.Add(new TextPropertyData(FName.FromString(dst, "AreaName"))
                    { HistoryType = TextHistoryType.None, Value = new FString("") });
                    Console.WriteLine("  AreaName created for the label patch");
                }
            }

            // The map outline is NOT the brush. TopViewLines is its own
            // world-space polygon, which is why a cloned zone kept drawing
            // Gangjung's shape over Arini however the volume was placed and
            // scaled. Redraw it as a rectangle around the zone's centre.
            double? outX = (double?)s["outline_x"];
            double? outY = (double?)s["outline_y"];
            // An explicit polygon is enough on its own. Gating this on the
            // half-extent meant a marker-authored zone -- which supplies
            // outline_points and no extent -- skipped the block entirely and
            // silently kept the SOURCE volume's outline. Twelve borders drew
            // Nobong Landfill's rectangle.
            var polyEarly = s["outline_points"] as Newtonsoft.Json.Linq.JArray;
            if (((outX != null && outY != null) || (polyEarly != null && polyEarly.Count >= 3))
                && newActor is NormalExport tvExp)
            {
                EnsureName(dst, "TopViewLines");
                EnsureName(dst, "Vector");
                EnsureName(dst, "StructProperty");
                // An explicit polygon wins over the rectangle. Vanilla zones are
                // irregular and tile against each other, so a plain box reads as
                // wrong next to them -- and the map label is drawn from this
                // outline, so shaping it is also how the label moves.
                var poly = s["outline_points"] as Newtonsoft.Json.Linq.JArray;
                var corners = poly != null && poly.Count >= 3
                    ? poly.Select(pt => (dx: (double)pt[0]! - tx, dy: (double)pt[1]! - ty)).ToArray()
                    : new (double dx, double dy)[] {
                        (-(outX ?? 0), -(outY ?? 0)), ( (outX ?? 0), -(outY ?? 0)),
                        ( (outX ?? 0),  (outY ?? 0)), (-(outX ?? 0),  (outY ?? 0)),
                    };
                // TopViewLines is SEGMENTS, stored as point PAIRS -- not a
                // polygon ring. Every vanilla zone has an even count (Jeju 8,
                // Gangjung 16, Gapa 24) and each pair's end is the next pair's
                // start, with the last closing back to the first. Writing four
                // corners as four points drew two opposite edges and left the
                // shape open down the middle.
                var edges = new List<(double dx, double dy)>();
                for (int c = 0; c < corners.Length; c++)
                {
                    edges.Add(corners[c]);
                    edges.Add(corners[(c + 1) % corners.Length]);
                }
                var pts = edges.Select(c => (PropertyData)new StructPropertyData(
                        FName.FromString(dst, "TopViewLines"), FName.FromString(dst, "Vector"))
                {
                    Value = new List<PropertyData> {
                        new VectorPropertyData(FName.FromString(dst, "TopViewLines"))
                        { Value = new FVector(tx + c.dx, ty + c.dy, tz) } }
                }).ToArray();

                var tvl = tvExp.Data.FirstOrDefault(q => q.Name.ToString() == "TopViewLines");
                if (tvl is ArrayPropertyData tva) { tva.Value = pts; }
                else
                {
                    tvExp.Data.Add(new ArrayPropertyData(FName.FromString(dst, "TopViewLines"))
                    { ArrayType = FName.FromString(dst, "StructProperty"), Value = pts });
                }
                // Size from the CORNERS, not from the extent -- a polygon-only
                // zone has no extent, and reading .Value off it threw
                // "Nullable object must have a value" after the guard above
                // stopped requiring one.
                double wKm = (corners.Max(c => c.dx) - corners.Min(c => c.dx)) / 100000.0;
                double hKm = (corners.Max(c => c.dy) - corners.Min(c => c.dy)) / 100000.0;
                Console.WriteLine($"  TopViewLines -> {corners.Length} corners / {pts.Length} points, "
                                + $"{wKm:0.#} x {hKm:0.#} km around ({tx:0}, {ty:0})");
            }

            // Zone colour. Cloned from Gangjung, it drew in Gangjung's colour,
            // which is exactly wrong for telling two zones apart on a map.
            var zc = s["zone_color"] as Newtonsoft.Json.Linq.JArray;
            if (zc != null && zc.Count >= 3 && newActor is NormalExport zcExp)
            {
                EnsureName(dst, "ZoneColor");
                EnsureName(dst, "LinearColor");
                var lc = new LinearColorPropertyData(FName.FromString(dst, "ZoneColor"))
                {
                    Value = new FLinearColor((float)(double)zc[0]!, (float)(double)zc[1]!,
                                             (float)(double)zc[2]!,
                                             zc.Count > 3 ? (float)(double)zc[3]! : 1f)
                };
                var prior = zcExp.Data.FirstOrDefault(q => q.Name.ToString() == "ZoneColor");
                if (prior is StructPropertyData zsp) zsp.Value = new List<PropertyData> { lc };
                else
                    zcExp.Data.Add(new StructPropertyData(FName.FromString(dst, "ZoneColor"),
                                                         FName.FromString(dst, "LinearColor"))
                    { Value = new List<PropertyData> { lc } });
                Console.WriteLine($"  ZoneColor -> ({zc[0]}, {zc[1]}, {zc[2]})");
            }

            string? customLabel = (string?)s["actor_label"];
            if (!string.IsNullOrEmpty(customLabel) && newActor is NormalExport neLbl)
            {
                // NormalExport path: locate PointName (StructPropertyData of
                // type MTTextByTexts) and rewrite its Texts array to contain
                // a single TextProperty with HistoryType=None +
                // CultureInvariantString = our label. MoreTuning's trick —
                // bypasses the StringTable lookup and displays the inline
                // string verbatim.
                EnsureName(dst, "PointName");
                EnsureName(dst, "MTTextByTexts");
                EnsureName(dst, "Texts");
                EnsureName(dst, "TextProperty");
                TextPropertyData NewLabelText() => new TextPropertyData(FName.FromString(dst, "Texts"))
                {
                    HistoryType = TextHistoryType.None,
                    CultureInvariantString = new FString(customLabel),
                    Flags = ETextFlag.CultureInvariant,
                };

                // Unversioned serialization only writes properties whose value
                // differs from the class default, so WHICH name property a
                // vanilla instance carries varies by class: CornFarm_2 has both
                // MissionPointName and PointName, Warehouse_Ranch has only
                // PointName, and LogSupply_2 has only MissionPointName. Patching
                // one of them and warning about the other left every LogSupply
                // clone displaying its vanilla name in game. Patch whatever is
                // there, and synthesize PointName when it is absent, so the
                // label is a property of the framework and not of which
                // template a point happens to use.
                // A bus stop names itself with BusStopDisplayName, not with
                // any of the delivery-point properties. It also must NOT get a
                // synthesized PointName: MTBusStop has no such property, so the
                // fallback below would write a field the class never reads.
                StructPropertyData? pn = null;
                bool patchedAny = false, isBusStop = false;
                foreach (var p in neLbl.Data)
                {
                    string pnm = p.Name.ToString();
                    if (p is StructPropertyData sp && (pnm == "PointName" || pnm == "BusStopName"))
                    {
                        pn = sp;
                        if (pnm == "BusStopName") isBusStop = true;
                    }
                    else if (p is TextPropertyData mpn
                             && (pnm == "MissionPointName" || pnm == "BusStopDisplayName"
                                 || pnm == "AreaName"))
                    {
                        // Inline culture-invariant FText does not render in
                        // this MT build. Cargo rows went blank with it, and a
                        // bus stop shows "<MISSING STRING TABLE ENTRY>" -- so
                        // when a table is supplied, point at it instead. The
                        // delivery points keep the inline form: PointName is
                        // MoreTuning's trick and it does display.
                        string? lblTable = (string?)s["label_table"];
                        string? lblKey   = (string?)s["label_key"];
                        if (!string.IsNullOrEmpty(lblTable) && !string.IsNullOrEmpty(lblKey))
                        {
                            EnsureName(dst, lblTable!);
                            // A StringTable is only LOADED if some package
                            // imports it. TableId is an FName, not an object
                            // reference, so pointing text at a table imports
                            // nothing and the lookup finds an unloaded table:
                            // "<MISSING STRING TABLE ENTRY>", with the entry
                            // sitting right there in the shipped asset.
                            // Vanilla does exactly this -- Jeju_World carries
                            // /Game/DataAsset/StringTables/BusStop as a plain
                            // Package import that nothing references. Its
                            // presence is the load.
                            // Both halves, as vanilla has them: the package
                            // AND the StringTable object inside it. Jeju_World
                            // carries -6679 (package) and -10455 (the object,
                            // outered to it) for the vanilla BusStop table.
                            int dot = lblTable!.LastIndexOf('.');
                            string tblPkg = dot > 0 ? lblTable!.Substring(0, dot) : lblTable!;
                            string tblObj = dot > 0 ? lblTable!.Substring(dot + 1) : lblTable!;
                            int tblPkgIdx = FindOrAddImport(dst, tblPkg, 0,
                                                            "/Script/CoreUObject", "Package");
                            FindOrAddImport(dst, tblObj, tblPkgIdx,
                                            "/Script/Engine", "StringTable");
                            mpn.HistoryType = TextHistoryType.StringTableEntry;
                            mpn.Flags = 0;
                            mpn.Namespace = null;
                            mpn.TableId = FName.FromString(dst, lblTable!);
                            mpn.Value = new FString(lblKey!);
                            mpn.CultureInvariantString = null;
                            mpn.SourceFmt = null; mpn.Arguments = null; mpn.ArgumentsData = null;
                            Console.WriteLine($"  Patched {pnm} -> '{customLabel}' via {lblTable}[{lblKey}]");
                        }
                        else
                        {
                            mpn.HistoryType = TextHistoryType.None;
                            mpn.CultureInvariantString = new FString(customLabel);
                            mpn.Flags = ETextFlag.CultureInvariant;
                            Console.WriteLine($"  Patched {pnm} -> '{customLabel}'");
                        }
                        patchedAny = true;
                        if (pnm != "MissionPointName") isBusStop = true;   // no PointName synthesis
                    }
                }
                if (customLabel.IndexOfAny(new[] { '{', '}' }) >= 0)
                    throw new Exception($"actor_label '{customLabel}' has a brace: the game would show it as a text pattern");
                if (pn?.Value != null)
                {
                    // a template may carry Pattern "{Brand} {Place}" + ArgumentNames: with one text the game showed "{Place}"
                    if (pn.Value.Any(p => p.Name.ToString() == "Texts")) pn.Value.RemoveAll(p => p.Name.ToString() != "Texts");
                    foreach (var inner in pn.Value)
                    {
                        if (inner is ArrayPropertyData ap && inner.Name.ToString() == "Texts")
                        {
                            ap.Value = new PropertyData[] { NewLabelText() };
                            ap.ArrayType = FName.FromString(dst, "TextProperty");
                            Console.WriteLine($"  Patched PointName -> '{customLabel}'");
                            patchedAny = true;
                            break;
                        }
                    }
                }
                // 23 Dec 2026: only on a class that has PointName (the delivery points); a TrafficLightModular_C clone with
                // an actor_label failed the whole write ("No valid property PointName")
                else if (!isBusStop && ClassMayHave(dst, newActor.GetExportClassType()?.Value?.Value, "PointName"))
                {
                    var texts = new ArrayPropertyData(FName.FromString(dst, "Texts"))
                    {
                        ArrayType = FName.FromString(dst, "TextProperty"),
                        Value = new PropertyData[] { NewLabelText() },
                    };
                    neLbl.Data.Add(new StructPropertyData(FName.FromString(dst, "PointName"))
                    {
                        StructType = FName.FromString(dst, "MTTextByTexts"),
                        Value = new List<PropertyData> { texts },
                    });
                    Console.WriteLine($"  Synthesized PointName -> '{customLabel}' (source had none)");
                    patchedAny = true;
                }
                if (!patchedAny)
                    Console.Error.WriteLine($"  actor_label: no name property could be written on {newActor.ObjectName}");
            }
            else if (!string.IsNullOrEmpty(customLabel) && newActor is RawExport rawAct
                && srcActor.Extras != null && srcActor.Extras.Length >= 8)
            {
                int strLen = BitConverter.ToInt32(srcActor.Extras, 4);
                if (strLen > 0 && 8 + strLen <= srcActor.Extras.Length)
                {
                    var srcLabelBytes = new byte[strLen - 1]; // drop null
                    Array.Copy(srcActor.Extras, 8, srcLabelBytes, 0, strLen - 1);
                    var newLabelBytes = System.Text.Encoding.ASCII.GetBytes(customLabel);
                    if (newLabelBytes.Length > srcLabelBytes.Length)
                    {
                        Console.Error.WriteLine(
                            $"  actor_label '{customLabel}' ({newLabelBytes.Length}) longer than source max ({srcLabelBytes.Length}) — skipped");
                    }
                    else
                    {
                        // Pad to match source label length so downstream
                        // bytes stay aligned.
                        var padded = new byte[srcLabelBytes.Length];
                        Array.Copy(newLabelBytes, padded, newLabelBytes.Length);
                        int pos = IndexOfSeq(rawAct.Data!, srcLabelBytes);
                        if (pos >= 0)
                        {
                            Array.Copy(padded, 0, rawAct.Data!, pos, padded.Length);
                            Console.WriteLine($"  Patched actor label '{System.Text.Encoding.ASCII.GetString(srcLabelBytes)}' -> '{customLabel}'");
                        }
                        else
                        {
                            Console.Error.WriteLine($"  actor_label: source label bytes not found in cloned RawData");
                        }
                        // Also rewrite the synthesized Extras so save-game
                        // metadata matches the displayed label.
                        if (newActor.Extras != null && newActor.Extras.Length >= 8)
                        {
                            int extStrLen = BitConverter.ToInt32(newActor.Extras, 4);
                            if (extStrLen > 0 && 8 + extStrLen <= newActor.Extras.Length)
                            {
                                var extPad = new byte[extStrLen - 1];
                                int copyN = Math.Min(newLabelBytes.Length, extPad.Length);
                                Array.Copy(newLabelBytes, extPad, copyN);
                                Array.Copy(extPad, 0, newActor.Extras, 8, extPad.Length);
                            }
                        }
                    }
                }
            }

            // Per-instance ProductionConfigs override. Spec field is a JSON
            // array of {inputs:{Name:Count}, outputs:{Name:Count}, speed:f,
            // time_seconds:f}. Whether MT honors instance overrides for this
            // BP property is an empirical question — first user of this code
            // path tells us.
            var recipes = (JArray?)s["production_recipes"];
            if (recipes != null && recipes.Count > 0 && newActor is NormalExport neAct)
            {
                neAct.Data.Add(BuildProductionConfigs(recipes, dst));
                Console.WriteLine($"  Added {recipes.Count} production_recipe override(s) on {newActor.ObjectName}");

                // MTDeliveryPoint exposes 51 properties and we had only ever
                // set ProductionConfigs, leaving every clone with whatever the
                // source corn farm happened to have. These three decide whether
                // the point can be traded with at all: a point that is neither
                // sender nor receiver, or that is not usable as a destination,
                // shows its map marker and then does nothing when you drive to
                // it -- exactly the "marker but no actor" symptom.
                foreach (var (prop, val) in new[] {
                             ("bIsSender", true), ("bIsReceiver", true),
                             ("bUseAsDestinationInteraction", true) })
                {
                    EnsureName(dst, prop);
                    bool already = false;
                    foreach (var p in neAct.Data)
                        if (p.Name.ToString() == prop && p is BoolPropertyData bp)
                        { bp.Value = val; already = true; break; }
                    if (!already)
                        neAct.Data.Add(new BoolPropertyData(FName.FromString(dst, prop)) { Value = val });
                }
                Console.WriteLine($"    set bIsSender / bIsReceiver / bUseAsDestinationInteraction on {newActor.ObjectName}");
                // Storage cap. A point that produces from thin air needs
                // somewhere to put the output: at MaxStorage 0 it makes nothing
                // and looks broken. Left unset the clone inherits the template
                // CDO's value, which varies wildly -- LogSupply_C says 20,
                // Farm_Corn_C does not set it at all.
                var capTok = s["output_storage_cap"];
                if (capTok != null && capTok.Type is JTokenType.Integer or JTokenType.Float)
                {
                    int cap = (int)capTok;
                    EnsureName(dst, "MaxStorage");
                    var cur = neAct.Data.FirstOrDefault(pp => pp.Name.ToString() == "MaxStorage");
                    if (cur is IntPropertyData ipd) ipd.Value = cap;
                    else neAct.Data.Add(new IntPropertyData(FName.FromString(dst, "MaxStorage")) { Value = cap });
                    Console.WriteLine($"    MaxStorage={cap} on {newActor.ObjectName}");
                }

            }

            // A DELIVERY POINT template is cloned for its map ICON and its
            // behaviour, never for the scenery its vanilla class happens to
            // carry (LiquidSupplier_C brings SM_Bld_Silo_Small_01, which is
            // why tanks appeared at every gas station). Dropping the cloned
            // child export does NOT remove it -- these are BP
            // construction-script components and UE rebuilds them from the
            // class at spawn -- so the only lever is a per-instance override.
            //
            // Opt-in, NOT default: fuel pumps, garages and parking spaces are
            // cloned precisely so their meshes show up. bp_registry sets this
            // for delivery points only.
            if ((bool?)s["hide_template_mesh"] == true)
            {
                int hidden = 0;
                foreach (var n in newChildNums)
                {
                    var child = dst.Exports[n - 1];
                    string ccls = child.ClassIndex.IsImport()
                        ? child.ClassIndex.ToImport(dst).ObjectName.ToString() : "";
                    if (ccls != "StaticMeshComponent" || child is not NormalExport cne) continue;
                    // "It is a StaticMeshComponent" is NOT the same question as
                    // "it is scenery". InteractionCube -- the volume the whole
                    // delivery point is interacted through -- is a
                    // StaticMeshComponent too, sharing the silo's class index
                    // exactly. Hiding it turned all 33 points into solid
                    // invisible blocks that could not be walked up to. Scenery
                    // follows UE's SM_ asset naming and functional components
                    // do not, so match on the name. Anything that fails the
                    // match just stays visible, which is the safe direction.
                    if (!child.ObjectName.ToString().StartsWith("SM_", StringComparison.Ordinal)) continue;

                    // Nulling StaticMesh is the whole fix on its own:
                    // UStaticMeshComponent::GetBodySetup() reads through the
                    // mesh, so no mesh means no geometry AND no collision, with
                    // no dependence on FBodyInstance profile fixup running in a
                    // cooked build. bVisible is belt and braces.
                    EnsureName(dst, "StaticMesh");
                    var sm = cne.Data.FirstOrDefault(p => p.Name.ToString() == "StaticMesh");
                    if (sm is ObjectPropertyData smo) smo.Value = new FPackageIndex(0);
                    else cne.Data.Add(new ObjectPropertyData(FName.FromString(dst, "StaticMesh"))
                    { Value = new FPackageIndex(0) });

                    EnsureName(dst, "bVisible");
                    var vis = cne.Data.FirstOrDefault(p => p.Name.ToString() == "bVisible");
                    if (vis is BoolPropertyData vbp) vbp.Value = false;
                    else cne.Data.Add(new BoolPropertyData(FName.FromString(dst, "bVisible")) { Value = false });
                    hidden++;
                }
                if (hidden > 0)
                    Console.WriteLine($"  Dropped {hidden} template scenery mesh(es) on {newActor.ObjectName}");
            }

            // interaction_box (23 Nov 2026, one harbour point for trucks AND ships): the InteractionCube child is the
            // area a vehicle has to be in (vanilla GarbageDumpSite scales its cube per instance; the VehicleBuyer sell
            // spot is a scaled cube too). {"loc":[x,y,z], "rot":[p,y,r], "scale":[x,y,z]}, all relative to the actor root.
            if (s["interaction_box"] is JObject ibox)
            {
                var cube = newChildNums.Select(n => dst.Exports[n - 1])
                    .FirstOrDefault(c => c.ObjectName.ToString() == "InteractionCube") as NormalExport
                    ?? throw new InvalidOperationException($"[{idx}] interaction_box: no InteractionCube child on {newActor.ObjectName}");
                void SetStruct(string prop, string structType, PropertyData val)
                {
                    EnsureName(dst, prop); EnsureName(dst, structType);
                    cube.Data.RemoveAll(p => p.Name.ToString() == prop);
                    cube.Data.Add(new StructPropertyData(FName.FromString(dst, prop), FName.FromString(dst, structType))
                    { Value = new List<PropertyData> { val } });
                }
                double[] V(string k) => ((JArray)ibox[k]!).Select(t => (double)t).ToArray();
                if (ibox["loc"] != null) { var v = V("loc");
                    SetStruct("RelativeLocation", "Vector", new VectorPropertyData(FName.FromString(dst, "RelativeLocation")) { Value = new FVector(v[0], v[1], v[2]) }); }
                if (ibox["scale"] != null) { var v = V("scale");
                    SetStruct("RelativeScale3D", "Vector", new VectorPropertyData(FName.FromString(dst, "RelativeScale3D")) { Value = new FVector(v[0], v[1], v[2]) }); }
                if (ibox["rot"] != null) { var v = V("rot");
                    SetStruct("RelativeRotation", "Rotator", new RotatorPropertyData(FName.FromString(dst, "RelativeRotation")) { Value = new FRotator(v[0], v[1], v[2]) }); }
                Console.WriteLine($"  interaction_box on {newActor.ObjectName}: {ibox.ToString(Newtonsoft.Json.Formatting.None)}");
            }

            Console.WriteLine($"  [{idx}] cloned '{srcActorName}' -> #{newActorNum} ({srcChildren.Count} children, {dst.Imports.Count} imports total)");

            int? slot = (int?)s["slot"];
            if (slot.HasValue)
            {
                replaceOps.Add((slot.Value, newActorNum));
            }
            else
            {
                // An actor that never lands in the persistent level's Actors
                // array is NEVER SPAWNED, however perfect its export is. It
                // still registers its map marker, which is why the symptom
                // reads as "a marker with nothing underneath".
                //
                // This branch used to be `else if (... is LevelExport)`. The
                // first append converts the level export to a RawExport (see
                // AppendActorSlotInLevel), so from the second actor onward the
                // condition was false and every remaining actor fell through
                // with no slot and NO error: 2 nulls reused, 1 appended, 30
                // silently dropped out of 33 delivery points.
                int openSlot = -1;
                var reserved = new HashSet<int>(replaceOps.Select(o => o.slot));
                // Reusing an existing null is only possible while the level is
                // still typed; once it is raw we append, which works either way.
                if (dst.Exports[dstLevelIdx] is UAssetAPI.ExportTypes.LevelExport lvlForSlot)
                    for (int i = 0; i < lvlForSlot.Actors.Count; i++)
                        if (lvlForSlot.Actors[i].Index == 0 && !reserved.Contains(i))
                        { openSlot = i; break; }

                if (openSlot >= 0)
                {
                    replaceOps.Add((openSlot, newActorNum));
                    Console.WriteLine($"    [auto-slot] chose empty Actors[{openSlot}]");
                }
                else
                {
                    // Grows Actors.Count and the level body by 4 bytes.
                    int appendedSlot = AppendActorSlotInLevel(dst, dstPath, newActorNum);
                    if (appendedSlot >= 0)
                    {
                        if (dst.Exports[dstLevelIdx] is LevelExport typedLvlAdd)
                            typedLvlAdd.Actors.Add(new FPackageIndex(newActorNum));
                        Console.WriteLine($"    [auto-slot] appended new Actors[{appendedSlot}]");
                    }
                    else
                    {
                        Console.Error.WriteLine("    [auto-slot] WARNING: append failed; actor will NOT spawn");
                    }
                }
            }
        }

        // Apply Actors-list slot replacements ONCE at the end (single patch on the level body)
        if (replaceOps.Count > 0)
        {
            foreach (var (slot, idx2) in replaceOps)
                ReplaceActorSlotInLevel(dst, dstPath, slot, idx2);
        }

        // Null any Actor slot we didn't explicitly fill. ONLY for cells we
        // created from an L-1 template (whose unused slots reference unrelated
        // junk like container ships). Vanilla cells have real neighbors in
        // those slots — nulling would wipe legitimate actors.
        bool anyTemplateCell = specArr.Any(se => se["slot"] != null);
        if (anyTemplateCell && dst.Exports[dstLevelIdx] is UAssetAPI.ExportTypes.LevelExport lvl)
        {
            var used = new HashSet<int>(replaceOps.Select(o => o.slot));
            for (int i = 0; i < lvl.Actors.Count; i++)
            {
                if (used.Contains(i)) continue;
                int cur = lvl.Actors[i].Index;
                if (cur == 0) continue;
                ReplaceActorSlotInLevel(dst, dstPath, i, 0);
            }
        }

        // AdditionalDestinations: give a cloned stop somewhere to send people.
        //
        // A passenger's destination is chosen C++-side from the registered stop
        // pool, so stops dropped on an empty bridge hand out fares to the far
        // side of Jeju. This points each of them at the named terminal and at
        // its siblings, which is the only property in the game that says
        // anything about where a stop can send someone -- Ae-WolWarehouse is
        // the single vanilla user of it.
        //
        // ONE DIRECTION ONLY. The reverse (terminal -> our stops) would need a
        // property added to a vanilla actor, and vanilla actors survive the
        // build as byte-copied RawExports with no parsed property list to add
        // to. Ours are freshly built NormalExports, so they can point out but
        // nothing can point back.
        //
        // UNVERIFIED whether this RESTRICTS the destination pool or merely adds
        // to it. No vanilla stop uses it the way we are about to.
        if (busLinks.Count > 0)
        {
            EnsureName(dst, "AdditionalDestinations");
            EnsureName(dst, "ObjectProperty");
            var stopNums = busLinks.Select(b => b.actorNum).ToList();
            foreach (var (actorNum, terminal) in busLinks)
            {
                int termIdx = 0;
                for (int i = 0; i < dst.Exports.Count; i++)
                    if (dst.Exports[i].ObjectName.ToString() == terminal) { termIdx = i + 1; break; }
                if (termIdx == 0)
                {
                    Console.Error.WriteLine($"  bus_link: no actor named '{terminal}' in the map — stop #{actorNum} left unlinked");
                    continue;
                }
                if (dst.Exports[actorNum - 1] is not NormalExport stopExp)
                {
                    Console.Error.WriteLine($"  bus_link: stop #{actorNum} is not a NormalExport — left unlinked");
                    continue;
                }
                var targets = new List<int> { termIdx };
                targets.AddRange(stopNums.Where(n => n != actorNum));

                var arr = new ArrayPropertyData(FName.FromString(dst, "AdditionalDestinations"))
                { ArrayType = FName.FromString(dst, "ObjectProperty") };
                arr.Value = targets.Select(t => (PropertyData)new ObjectPropertyData(
                    FName.FromString(dst, "AdditionalDestinations"))
                { Value = new FPackageIndex(t) }).ToArray();

                var prior = stopExp.Data.FirstOrDefault(q => q.Name.ToString() == "AdditionalDestinations");
                if (prior != null) stopExp.Data.Remove(prior);
                stopExp.Data.Add(arr);
                Console.WriteLine($"  bus_link: stop #{actorNum} -> {terminal} (#{termIdx}) + {targets.Count - 1} sibling stop(s)");
            }
        }

        if (shareLinks.Count > 0)
        {
            EnsureName(dst, "InputInventoryShare");
            EnsureName(dst, "ObjectProperty");
            foreach (var (actorNum, targets) in shareLinks)
            {
                var missing = targets.Where(t => !shareKeys.ContainsKey(t)).ToList();
                if (missing.Count > 0)
                    throw new Exception($"inventory_share: #{actorNum} names {string.Join(", ", missing)}, not cloned in this batch");
                if (dst.Exports[actorNum - 1] is not NormalExport dpExp)
                    throw new Exception($"inventory_share: #{actorNum} is not a NormalExport");
                var arr = new ArrayPropertyData(FName.FromString(dst, "InputInventoryShare"))
                { ArrayType = FName.FromString(dst, "ObjectProperty") };
                arr.Value = targets.Select(t => (PropertyData)new ObjectPropertyData(FName.FromString(dst, "InputInventoryShare"))
                { Value = new FPackageIndex(shareKeys[t]) }).ToArray();
                var prior = dpExp.Data.FirstOrDefault(q => q.Name.ToString() == "InputInventoryShare");
                if (prior != null) dpExp.Data.Remove(prior);
                dpExp.Data.Add(arr);
                Console.WriteLine($"  inventory_share: #{actorNum} draws on {string.Join(", ", targets.Select(t => $"{t} (#{shareKeys[t]})"))}");
            }
        }

        dst.Write(outPath);
        Console.WriteLine($"Wrote {outPath} ({dst.Exports.Count} exports, {dst.Imports.Count} imports)");
        return 0;
    }

    // ----------------------------------------------------------------------
    // CLONE-ACTOR: deep-copy an existing BP actor (+ its subobjects) to a new
    // location. Diagnostic: if a cloned real actor spawns, BP injection via
    // .umap patching works and our hand-crafted parking fields are wrong.
    // ----------------------------------------------------------------------
    private static int CloneActor(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        if (f.TryGetValue("preload-bp", out var preloadCsv))
        {
            foreach (var p in preloadCsv.Split(';'))
            {
                if (string.IsNullOrWhiteSpace(p)) continue;
                try { _ = new UAsset(p, EngineVer, mappings); Console.WriteLine($"  Preloaded BP schema from {p}"); }
                catch (Exception ex) { Console.Error.WriteLine($"  Failed BP load {p}: {ex.Message}"); }
            }
        }
        var asset = new UAsset(f["main"], EngineVer, mappings);
        var source = f["source"]; // name to match
        double tx = double.Parse(f["x"], System.Globalization.CultureInfo.InvariantCulture);
        double ty = double.Parse(f["y"], System.Globalization.CultureInfo.InvariantCulture);
        double tz = double.Parse(f["z"], System.Globalization.CultureInfo.InvariantCulture);
        double tp = f.TryGetValue("pitch", out var sp) ? double.Parse(sp, System.Globalization.CultureInfo.InvariantCulture) : 45;
        double ty_ = f.TryGetValue("yaw",  out var sy) ? double.Parse(sy, System.Globalization.CultureInfo.InvariantCulture) : 0;
        double tr = f.TryGetValue("roll",  out var sr) ? double.Parse(sr, System.Globalization.CultureInfo.InvariantCulture) : 30;

        // Find source actor by name pattern
        int srcIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var n = asset.Exports[i].ObjectName.ToString();
            if (n.Contains(source))
            {
                // Prefer actors whose OuterIndex points to PersistentLevel
                if (asset.Exports[i].OuterIndex.IsExport())
                {
                    var outerName = asset.Exports[i].OuterIndex.ToExport(asset).ObjectName.ToString();
                    if (outerName == "PersistentLevel") { srcIdx = i; break; }
                }
            }
        }
        if (srcIdx < 0) throw new InvalidOperationException($"No actor matching '{source}' with PersistentLevel outer found");

        var srcActor = asset.Exports[srcIdx];
        Console.WriteLine($"Source actor: #{srcIdx + 1} {srcActor.ObjectName} ({srcActor.GetType().Name})");

        // Find children whose OuterIndex points to srcActor (subobjects)
        int srcActorNum = srcIdx + 1;
        var srcChildren = new List<int>();
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (asset.Exports[i].OuterIndex.Index == srcActorNum) srcChildren.Add(i);
        }
        Console.WriteLine($"Children: {srcChildren.Count} (indices: {string.Join(",", srcChildren.Select(c => c + 1))})");

        // Grid multi-clone params
        int gridN    = f.TryGetValue("count",   out var gs) ? int.Parse(gs) : 1;
        int gridSide = f.TryGetValue("grid",    out var gg) ? int.Parse(gg) : (int)Math.Ceiling(Math.Sqrt(gridN));
        double pitch = f.TryGetValue("spacing", out var sp2) ? double.Parse(sp2, System.Globalization.CultureInfo.InvariantCulture) : 1000.0;
        var newActorNums = new List<int>();

        for (int n = 0; n < gridN; n++)
        {
            int gx = n % gridSide;
            int gy = n / gridSide;
            double ox = tx + gx * pitch;
            double oy = ty + gy * pitch;

            int newActorNum = asset.Exports.Count + 1;
            int[] newChildNums = srcChildren.Select((_, ix) => newActorNum + 1 + ix).ToArray();

            var clonedActor = CloneExport(srcActor, asset);
            clonedActor.ObjectName = FName.FromString(asset, $"{srcActor.ObjectName}_CLONE_MOD_{n}");
            EnsureName(asset, clonedActor.ObjectName.ToString());
            asset.Exports.Add(clonedActor);

            for (int i = 0; i < srcChildren.Count; i++)
            {
                var srcChild = asset.Exports[srcChildren[i]];
                var clonedChild = CloneExport(srcChild, asset);
                clonedChild.OuterIndex = new FPackageIndex(newActorNum);
                RemapDeps(clonedChild, srcActorNum, newActorNum, srcChildren, newChildNums);
                asset.Exports.Add(clonedChild);
            }
            RemapDeps(clonedActor, srcActorNum, newActorNum, srcChildren, newChildNums);

            if (clonedActor is NormalExport na)
            {
                foreach (var p in na.Data)
                {
                    if (p is ObjectPropertyData op && op.Value != null)
                    {
                        int idx = op.Value.Index;
                        int repl = RemapIndex(idx, srcActorNum, newActorNum, srcChildren, newChildNums);
                        if (repl != idx) op.Value = new FPackageIndex(repl);
                    }
                    if (p is ArrayPropertyData ap && ap.Value != null)
                    {
                        foreach (var inner in ap.Value)
                        {
                            if (inner is ObjectPropertyData iop && iop.Value != null)
                            {
                                int idx2 = iop.Value.Index;
                                int repl2 = RemapIndex(idx2, srcActorNum, newActorNum, srcChildren, newChildNums);
                                if (repl2 != idx2) iop.Value = new FPackageIndex(repl2);
                            }
                        }
                    }
                }
            }

            for (int i = 0; i < newChildNums.Length; i++)
            {
                var clonedChild = asset.Exports[newChildNums[i] - 1];
                if (clonedChild is NormalExport cne)
                {
                    foreach (var p in cne.Data)
                    {
                        if (p.Name.ToString() == "RelativeLocation" && p is StructPropertyData sloc
                            && sloc.Value.Count > 0 && sloc.Value[0] is VectorPropertyData vp)
                            vp.Value = new FVector(ox, oy, tz);
                        if (p.Name.ToString() == "RelativeRotation" && p is StructPropertyData srot
                            && srot.Value.Count > 0 && srot.Value[0] is RotatorPropertyData rp)
                            rp.Value = new FRotator(tp, ty_, tr);
                    }
                }
            }
            newActorNums.Add(newActorNum);
        }
        Console.WriteLine($"Cloned {gridN} actor(s). First #{newActorNums.First()}, last #{newActorNums.Last()}");

        PatchLevelExportAsRaw(asset, f["main"], newActorNums);

        Console.WriteLine($"Writing {f["output"]}");
        asset.Write(f["output"]);
        return 0;
    }

    private static int RemapIndex(int idx, int srcActor, int newActor, List<int> srcChildren, int[] newChildren)
    {
        if (idx == srcActor) return newActor;
        int pos = srcChildren.IndexOf(idx - 1);
        if (pos >= 0) return newChildren[pos];
        return idx;
    }

    private static void RemapDeps(Export exp, int srcActor, int newActor, List<int> srcChildren, int[] newChildren)
    {
        void Remap(List<FPackageIndex> list)
        {
            for (int i = 0; i < list.Count; i++)
            {
                int idx = list[i].Index;
                int repl = RemapIndex(idx, srcActor, newActor, srcChildren, newChildren);
                if (repl != idx) list[i] = new FPackageIndex(repl);
            }
        }
        Remap(exp.CreateBeforeSerializationDependencies);
        Remap(exp.SerializationBeforeCreateDependencies);
        Remap(exp.CreateBeforeCreateDependencies);
        Remap(exp.SerializationBeforeSerializationDependencies);
    }

    private static Export CloneExport(Export src, UAsset asset)
    {
        // Preserve parsed type (NormalExport) so property modifications (e.g. RelativeLocation)
        // still work on the clone. For RawExport sources, deep-copy the Data bytes.
        Export dst;
        if (src is NormalExport sne)
        {
            var cloneNe = new NormalExport
            {
                Data = sne.Data.Select(p => (PropertyData)p.Clone()).ToList(),
                ObjectGuid = sne.ObjectGuid,
                SerializationControl = sne.SerializationControl,
                Operation = sne.Operation,
                HasLeadingFourNullBytes = sne.HasLeadingFourNullBytes,
            };
            if (src is LevelExport) throw new InvalidOperationException("Cannot clone LevelExport via this path");
            dst = cloneNe;
        }
        else if (src is RawExport sre)
        {
            dst = new RawExport { Data = sre.Data != null ? (byte[])sre.Data.Clone() : Array.Empty<byte>() };
        }
        else
        {
            throw new InvalidOperationException($"Unsupported export type to clone: {src.GetType().Name}");
        }
        dst.Asset = asset;
        dst.ObjectName = src.ObjectName;
        dst.ClassIndex = src.ClassIndex;
        dst.SuperIndex = src.SuperIndex;
        dst.TemplateIndex = src.TemplateIndex;
        dst.OuterIndex = src.OuterIndex;
        dst.ObjectFlags = src.ObjectFlags;
        dst.bForcedExport = src.bForcedExport;
        dst.bNotForClient = src.bNotForClient;
        dst.bNotForServer = src.bNotForServer;
        dst.PackageGuid = src.PackageGuid;
        dst.PackageFlags = src.PackageFlags;
        dst.bNotAlwaysLoadedForEditorGame = src.bNotAlwaysLoadedForEditorGame;
        dst.bIsAsset = src.bIsAsset;
        dst.GeneratePublicHash = src.GeneratePublicHash;
        dst.IsInheritedInstance = src.IsInheritedInstance;
        dst.SerializationBeforeSerializationDependencies = new List<FPackageIndex>(src.SerializationBeforeSerializationDependencies);
        dst.CreateBeforeSerializationDependencies = new List<FPackageIndex>(src.CreateBeforeSerializationDependencies);
        dst.SerializationBeforeCreateDependencies = new List<FPackageIndex>(src.SerializationBeforeCreateDependencies);
        dst.CreateBeforeCreateDependencies = new List<FPackageIndex>(src.CreateBeforeCreateDependencies);
        dst.Extras = src.Extras != null ? (byte[])src.Extras.Clone() : null;
        // Actors' Extras have the layout: count(4) + strlen(4) + name+null + FGuid(16) + pad(16).
        // Clone must have its OWN FGuid, otherwise WP dedupes against the source.
        if (dst.Extras != null && dst.Extras.Length >= 44 && src.OuterIndex.IsExport()
            && src.OuterIndex.ToExport(asset) is LevelExport)
        {
            int count = BitConverter.ToInt32(dst.Extras, 0);
            int strlen = BitConverter.ToInt32(dst.Extras, 4);
            if (count == 1 && strlen > 0 && 8 + strlen + 16 <= dst.Extras.Length)
            {
                int guidOff = 8 + strlen;
                Guid.NewGuid().ToByteArray().CopyTo(dst.Extras, guidOff);
                Console.WriteLine($"  Regenerated FGuid in Extras for {dst.ObjectName}");
            }
        }
        return dst;
    }

    // Read the raw bytes of PersistentLevel's export body from disk, then
    // attempt to parse it step-by-step so we can see what follows NavListEnd.
    private static int DumpLevelExtras(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["main"], EngineVer, LoadMappings(f["mappings"]));
        int lvlIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { lvlIdx = i; break; }
        if (lvlIdx < 0) { Console.Error.WriteLine("No LevelExport"); return 1; }
        var lvl = (LevelExport)asset.Exports[lvlIdx];
        Console.WriteLine($"PersistentLevel #{lvlIdx + 1}  SerialOffset={lvl.SerialOffset} SerialSize={lvl.SerialSize}");
        Console.WriteLine($"  Actors.Count={lvl.Actors.Count}  ModelComps.Count={lvl.ModelComponents.Count}");
        Console.WriteLine($"  Extras.Length={lvl.Extras?.Length ?? 0}");

        // Read combined file bytes
        string mainPath = f["main"];
        string uexpPath = Path.ChangeExtension(mainPath, ".uexp");
        byte[] umapBytes = File.ReadAllBytes(mainPath);
        byte[] uexpBytes = File.Exists(uexpPath) ? File.ReadAllBytes(uexpPath) : Array.Empty<byte>();

        byte[] body = new byte[lvl.SerialSize];
        if (lvl.SerialOffset >= umapBytes.Length)
        {
            long start = lvl.SerialOffset - umapBytes.Length;
            Array.Copy(uexpBytes, start, body, 0, (int)lvl.SerialSize);
        }
        else
        {
            Array.Copy(umapBytes, lvl.SerialOffset, body, 0, (int)lvl.SerialSize);
        }

        // Use URL marker (int32 7 + "unreal\0") to locate the Actors list end.
        byte[] marker = new byte[] { 7, 0, 0, 0, (byte)'u', (byte)'n', (byte)'r', (byte)'e', (byte)'a', (byte)'l', 0 };
        int urlOff = IndexOfSeq(body, marker);
        Console.WriteLine($"  URL marker at offset {urlOff}");
        if (urlOff < 0) return 0;
        int actorsCountOff = urlOff - 4 - lvl.Actors.Count * 4;
        Console.WriteLine($"  Computed Actors.Count offset: {actorsCountOff} (value={BitConverter.ToInt32(body, actorsCountOff)})");
        int afterActors = urlOff;
        Console.WriteLine($"  After Actors list: offset {afterActors} / {body.Length}");

        // Skip URL: Protocol (FString), Host (FString), Map (FString), Portal (FString), Op count+entries, Port int32, Valid int32
        int cur = afterActors;
        cur = SkipFString(body, cur, out var proto); Console.WriteLine($"    URL.Protocol=\"{proto}\"  ->{cur}");
        cur = SkipFString(body, cur, out var host);  Console.WriteLine($"    URL.Host=\"{host}\"       ->{cur}");
        cur = SkipFString(body, cur, out var map);   Console.WriteLine($"    URL.Map=\"{map}\"         ->{cur}");
        cur = SkipFString(body, cur, out var portal);Console.WriteLine($"    URL.Portal=\"{portal}\"   ->{cur}");
        int opCount = BitConverter.ToInt32(body, cur); cur += 4;
        for (int i = 0; i < opCount; i++) { cur = SkipFString(body, cur, out _); }
        cur += 8; // Port + Valid
        Console.WriteLine($"  After URL: offset {cur}");

        // Skip Model (FPackageIndex) + ModelComponents count + entries
        cur += 4;
        int mcCount = BitConverter.ToInt32(body, cur); cur += 4;
        Console.WriteLine($"  ModelComponents.Count={mcCount}");
        cur += mcCount * 4;
        cur += 4; // LevelScriptActor
        cur += 4; // NavListStart
        cur += 4; // NavListEnd
        Console.WriteLine($"  After NavListEnd: offset {cur}");
        Console.WriteLine($"  Remaining bytes (Extras per UAssetAPI): {body.Length - cur}");

        // Dump first 256 bytes after NavListEnd as hex + try to interpret counts
        int len = Math.Min(256, body.Length - cur);
        Console.WriteLine("  First bytes (hex):");
        for (int i = 0; i < len; i += 16)
        {
            Console.Write($"    {cur + i:X8}  ");
            for (int j = 0; j < 16 && i + j < len; j++)
                Console.Write($"{body[cur + i + j]:X2} ");
            Console.WriteLine();
        }
        // Probe: interpret the next 4 bytes as int32 — is it a count matching actors.Count or similar?
        for (int off = 0; off < Math.Min(64, body.Length - cur); off += 4)
        {
            int v = BitConverter.ToInt32(body, cur + off);
            if (v > 0 && v < 100_000)
                Console.WriteLine($"    int32@+{off}: {v}  (matches Actors? {v == lvl.Actors.Count})");
        }
        return 0;
    }

    private static int SkipFString(byte[] data, int pos, out string s)
    {
        int len = BitConverter.ToInt32(data, pos); pos += 4;
        if (len == 0) { s = ""; return pos; }
        if (len > 0) { s = System.Text.Encoding.ASCII.GetString(data, pos, len - 1); pos += len; }
        else { int bytes = (-len) * 2; s = System.Text.Encoding.Unicode.GetString(data, pos, bytes - 2); pos += bytes; }
        return pos;
    }

    // Scan all WorldPartitionRuntimeCellDataSpatialHash exports. For each,
    // read Position + Extent + GridName + HierarchicalLevel, then find the
    // cell that would contain target coords.
    // Load the cell bbox table once. Used by both single find-cell-wp and the
    // batch variant — parsing the big Jeju_World export list takes seconds, so
    // resolving N points should share one pass.
    private static List<(int idx, string name, FVector pos, double extent, string grid, int level, string cellOwner)>
        LoadCellBBoxes(UAsset asset)
    {
        var results = new List<(int idx, string name, FVector pos, double extent, string grid, int level, string cellOwner)>();
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var e = asset.Exports[i];
            if (e is not NormalExport ne) continue;
            string cls = e.ClassIndex.IsImport() ? e.ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            if (cls != "WorldPartitionRuntimeCellDataSpatialHash") continue;
            FVector pos = new(0, 0, 0);
            double extent = 0;
            string grid = "";
            int level = -1;
            foreach (var p in ne.Data)
            {
                if (p.Name.ToString() == "Position" && p is UAssetAPI.PropertyTypes.Structs.StructPropertyData sp &&
                    sp.Value.Count > 0 && sp.Value[0] is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp)
                    pos = vp.Value;
                if (p.Name.ToString() == "Extent" && p is UAssetAPI.PropertyTypes.Objects.FloatPropertyData fp)
                    extent = fp.Value;
                if (p.Name.ToString() == "GridName" && p is UAssetAPI.PropertyTypes.Objects.NamePropertyData np)
                    grid = np.Value.ToString();
                if (p.Name.ToString() == "HierarchicalLevel" && p is UAssetAPI.PropertyTypes.Objects.IntPropertyData ip)
                    level = ip.Value;
            }
            string owner = e.OuterIndex.IsExport() ? e.OuterIndex.ToExport(asset).ObjectName.ToString() : "";
            results.Add((i + 1, e.ObjectName.ToString(), pos, extent, grid, level, owner));
        }
        return results;
    }

    // Resolve many XY points against the WP cell bbox table in one load. Spec
    // is a JSON array of {x, y}; output is a JSON array aligned by index with
    // {containing:[{name, grid, level, owner}, ...]} per entry.
    private static int FindCellsBatch(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["main"], EngineVer, LoadMappings(f["mappings"]));
        var results = LoadCellBBoxes(asset);
        var points = JArray.Parse(File.ReadAllText(f["spec"]));
        var outArr = new JArray();
        foreach (var pt in points)
        {
            double px = (double)pt["x"]!;
            double py = (double)pt["y"]!;
            var cont = new JArray();
            foreach (var r in results)
            {
                if (px < r.pos.X - r.extent || px > r.pos.X + r.extent) continue;
                if (py < r.pos.Y - r.extent || py > r.pos.Y + r.extent) continue;
                cont.Add(new JObject {
                    ["name"] = r.name, ["grid"] = r.grid,
                    ["level"] = r.level, ["owner"] = r.cellOwner,
                });
            }
            outArr.Add(new JObject { ["containing"] = cont });
        }
        File.WriteAllText(f["output"], outArr.ToString());
        Console.WriteLine($"find-cells-batch: resolved {points.Count} point(s) against {results.Count} cells");
        return 0;
    }

    private static int FindCellWP(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["main"], EngineVer, LoadMappings(f["mappings"]));
        double tx = double.Parse(f["x"], System.Globalization.CultureInfo.InvariantCulture);
        double ty = double.Parse(f["y"], System.Globalization.CultureInfo.InvariantCulture);

        var results = LoadCellBBoxes(asset);
        Console.WriteLine($"Total cell-data exports: {results.Count}");

        // Find cells whose bbox contains target (2D, XY)
        var containing = results.Where(r =>
            tx >= r.pos.X - r.extent && tx <= r.pos.X + r.extent &&
            ty >= r.pos.Y - r.extent && ty <= r.pos.Y + r.extent).ToList();
        Console.WriteLine($"Cells containing ({tx}, {ty}): {containing.Count}");
        foreach (var c in containing.OrderBy(c => c.level))
            Console.WriteLine($"  #{c.idx} {c.name} grid={c.grid} L{c.level} pos=({c.pos.X},{c.pos.Y}) ext={c.extent} owner={c.cellOwner}");

        // Also print cells whose center is closest (nearest fallback)
        var nearest = results.Where(r => r.level <= 0)
            .OrderBy(r => Math.Pow(r.pos.X - tx, 2) + Math.Pow(r.pos.Y - ty, 2)).Take(10).ToList();
        Console.WriteLine("\nNearest 10 LEAF cells (L<=0) by center distance:");
        foreach (var c in nearest)
            Console.WriteLine($"  pos=({c.pos.X},{c.pos.Y}) ext={c.extent} L{c.level} grid={c.grid} owner={c.cellOwner}");
        return 0;
    }

    // Replace a cloned SplineComponent's curve with new points, local to the component:
    // each [px,py,pz, arrive xyz, leave xyz]. Every point struct is cloned from the
    // source's first one, so types and interp modes stay the engine's. The reparam
    // table (distance -> key) is baked in the asset, so it is rebuilt the way UE builds
    // it, and the owner's SplineBounds (LOCAL, as vanilla stores it) refit.
    // shortcut: open splines only (a closed loop adds a wrap segment), fine for roads.
    internal static string? RewriteSpline(UAsset asset, NormalExport owner, NormalExport spline, JArray pts)
    {
        if (pts.Count < 2) return "a spline needs 2+ points";
        StructPropertyData? Sub(List<PropertyData> l, string n) =>
            l.OfType<StructPropertyData>().FirstOrDefault(p => p.Name.ToString() == n);
        ArrayPropertyData? Points(StructPropertyData curves, string n) =>
            Sub(curves.Value, n)?.Value.OfType<ArrayPropertyData>().FirstOrDefault(p => p.Name.ToString() == "Points");
        var curves = Sub(spline.Data, "SplineCurves");
        if (curves == null) return "source spline has no SplineCurves";
        var pos = Points(curves, "Position"); var rot = Points(curves, "Rotation");
        var scl = Points(curves, "Scale"); var rep = Points(curves, "ReparamTable");
        if (pos == null || rot == null || scl == null || rep == null || pos.Value.Length == 0 || rep.Value.Length == 0)
            return "source spline curves incomplete";
        var p = pts.Select(t => t.Select(v => (double)v).ToArray()).ToArray();
        if (p.Any(a => a.Length != 9)) return "each spline point is [px,py,pz,ax,ay,az,lx,ly,lz]";

        PropertyData Point(PropertyData tmpl, float inVal, Action<StructPropertyData> set)
        {
            var c = (StructPropertyData)tmpl.Clone();
            foreach (var f in c.Value)
                if (f.Name.ToString() == "InVal" && f is FloatPropertyData iv) iv.Value = inVal;
            set(c);
            return c;
        }
        void Vec(StructPropertyData pt, string field, double x, double y, double z)
        {
            var v = Sub(pt.Value, field)?.Value.OfType<VectorPropertyData>().FirstOrDefault();
            if (v != null) v.Value = new FVector(x, y, z);
        }
        pos.Value = p.Select((a, i) => Point(pos.Value[0], i, pt =>
        { Vec(pt, "OutVal", a[0], a[1], a[2]); Vec(pt, "ArriveTangent", a[3], a[4], a[5]); Vec(pt, "LeaveTangent", a[6], a[7], a[8]); })).ToArray();
        rot.Value = p.Select((_, i) => Point(rot.Value[0], i, pt =>
        {
            var q = Sub(pt.Value, "OutVal")?.Value.OfType<UAssetAPI.PropertyTypes.Structs.QuatPropertyData>().FirstOrDefault();
            if (q != null) q.Value = new FQuat(0, 0, 0, 1);
        })).ToArray();
        scl.Value = p.Select((_, i) => Point(scl.Value[0], i, _ => { })).ToArray();
        var table = SplineReparamTable(p);
        rep.Value = table.Select(e => Point(rep.Value[0], (float)e.dist, pt =>
        {
            foreach (var f in pt.Value)
                if (f.Name.ToString() == "OutVal" && f is FloatPropertyData ov) ov.Value = (float)e.key;
        })).ToArray();

        var box = Sub(owner.Data, "SplineBounds")?.Value.OfType<UAssetAPI.PropertyTypes.Structs.BoxPropertyData>().FirstOrDefault();
        if (box != null)
            box.Value = new UAssetAPI.UnrealTypes.TBox<FVector>(
                new FVector(p.Min(a => a[0]), p.Min(a => a[1]), p.Min(a => a[2])),
                new FVector(p.Max(a => a[0]), p.Max(a => a[1]), p.Max(a => a[2])), 1);
        return null;
    }

    // USplineComponent::UpdateSpline's reparam table: 10 steps per segment, each
    // (arc length so far, key), arc length by 5-point Gauss-Legendre on the Hermite
    // derivative -- GetSegmentLength, at component scale 1.
    internal static List<(double dist, double key)> SplineReparamTable(double[][] p, int steps = 10)
    {
        (double x, double w)[] gl = { (0.0, 0.5688889), (-0.5384693, 0.47862867), (0.5384693, 0.47862867),
                                      (-0.90617985, 0.23692688), (0.90617985, 0.23692688) };
        double SegLen(int s, double param)
        {
            double half = param * 0.5, len = 0;
            foreach (var (x, w) in gl)
            {
                double t = half * (1 + x), t2 = t * t, d2 = 0;
                for (int k = 0; k < 3; k++)
                {
                    double d = (6 * t2 - 6 * t) * p[s][k] + (3 * t2 - 4 * t + 1) * p[s][6 + k]
                             + (3 * t2 - 2 * t) * p[s + 1][3 + k] + (-6 * t2 + 6 * t) * p[s + 1][k];
                    d2 += d * d;
                }
                len += Math.Sqrt(d2) * w;
            }
            return len * half;
        }
        var table = new List<(double, double)>();
        double acc = 0;
        for (int s = 0; s < p.Length - 1; s++)
        {
            for (int j = 0; j < steps; j++)
                table.Add((acc + (j == 0 ? 0 : SegLen(s, (double)j / steps)), s + (double)j / steps));
            acc += SegLen(s, 1);
        }
        table.Add((acc, p.Length - 1));
        return table;
    }

    // check-spline-reparam --cell Jeju_World.umap --mappings M --index <spline export>
    // Rebuilds a vanilla spline's reparam table from its own points and compares it
    // with the baked one: the self-check for SplineReparamTable.
    private static int CheckSplineReparam(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var sp = (NormalExport)asset.Exports[int.Parse(f["index"]) - 1];
        var curves = sp.Data.OfType<StructPropertyData>().First(x => x.Name.ToString() == "SplineCurves");
        PropertyData[] Pts(string n) => curves.Value.OfType<StructPropertyData>().First(x => x.Name.ToString() == n)
            .Value.OfType<ArrayPropertyData>().First().Value;
        FVector V(PropertyData pt, string n) => ((StructPropertyData)pt).Value.OfType<StructPropertyData>()
            .First(x => x.Name.ToString() == n).Value.OfType<VectorPropertyData>().First().Value;
        var p = Pts("Position").Select(pt => new[] { V(pt, "OutVal"), V(pt, "ArriveTangent"), V(pt, "LeaveTangent") }
            .SelectMany(v => new[] { v.X, v.Y, v.Z }).ToArray()).ToArray();
        if (f.ContainsKey("print")) foreach (var q in p) Console.WriteLine($"  point {q[0]:F0} {q[1]:F0} {q[2]:F0}");
        var ours = SplineReparamTable(p);
        var baked = Pts("ReparamTable").Select(pt => ((StructPropertyData)pt).Value.OfType<FloatPropertyData>()
            .Where(x => x.Name.ToString() is "InVal" or "OutVal").Select(x => (double)x.Value).ToArray()).ToArray();
        if (ours.Count != baked.Length) { Console.WriteLine($"FAIL: {ours.Count} entries vs baked {baked.Length}"); return 1; }
        double worst = ours.Select((e, i) => Math.Max(Math.Abs(e.dist - baked[i][0]) / Math.Max(1, baked[i][0]),
                                                      Math.Abs(e.key - baked[i][1]))).Max();
        Console.WriteLine($"{ours.Count} entries, worst relative error {worst:E2}, length {ours[^1].dist:F1}");
        return worst < 1e-3 ? 0 : 1;
    }

    // Trailing export bytes ("Extras") are read by the engine, not by
    // UAssetAPI, so a wrong length round-trips cleanly through UAssetAPI and
    // only fails at load ("Serial size mismatch"). The check therefore judges a
    // clone's Extras against every vanilla export of the same class: the clone
    // must be byte-identical to one of them, or be the empty-list form of a
    // count-prefixed layout (4 zero bytes) when vanilla uses one.
    // --cell <file> [--cell2 ...] (comma list), --mark _MOD (clone name marker), --survey prints per-class shapes.
    // level-has-actors --cell X --mappings M --exports 12,34: is each export in the level's Actors list (spawned at load)?
    private static int LevelHasActors(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var lvl = asset.Exports.OfType<LevelExport>().First();
        var set = new HashSet<int>(lvl.Actors.Select(a => a.Index));
        Console.WriteLine($"Actors: {lvl.Actors.Count}");
        int miss = 0;
        foreach (var s in f["exports"].Split(','))
        {
            int n = int.Parse(s); bool has = set.Contains(n);
            if (!has) miss++;
            Console.WriteLine($"  {n} {asset.Exports[n - 1].ObjectName}: {(has ? "in Actors" : "NOT in Actors")}");
        }
        return miss == 0 ? 0 : 1;
    }

    private static int CheckExtras(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        string mark = f.TryGetValue("mark", out var mk) ? mk : "_MOD";
        bool survey = f.ContainsKey("survey");
        int bad = 0, checkedN = 0;
        // --ref: the vanilla source files of the clones; their component shapes count as vanilla for every --cell.
        var refShapes = new Dictionary<string, HashSet<string>>();
        if (f.TryGetValue("ref", out var refs))
            foreach (var rp in refs.Split(','))
            {
                var ra = new UAsset(rp, EngineVer, mappings);
                foreach (var e in ra.Exports)
                {
                    string c = e.ClassIndex.IsImport() ? e.ClassIndex.ToImport(ra).ObjectName.ToString() : "";
                    if (!c.EndsWith("Component", StringComparison.Ordinal)) continue;
                    if (!refShapes.TryGetValue(c, out var rs)) refShapes[c] = rs = new HashSet<string>();
                    rs.Add(BitConverter.ToString(e.Extras ?? Array.Empty<byte>()));
                }
            }
        foreach (var path in f["cell"].Split(','))
        {
            var asset = new UAsset(path, EngineVer, mappings);
            string Cls(UAssetAPI.ExportTypes.Export e) => e.ClassIndex.IsImport() ? e.ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            bool IsMod(UAssetAPI.ExportTypes.Export e)
            {
                for (var x = e; x != null; x = x.OuterIndex.IsExport() ? x.OuterIndex.ToExport(asset) : null)
                    if (x.ObjectName.ToString().Contains(mark)) return true;
                return false;
            }
            var vanilla = refShapes.ToDictionary(k => k.Key, k => new HashSet<string>(k.Value));
            var counted = new HashSet<string>();
            var mods = new List<(int, UAssetAPI.ExportTypes.Export)>();
            for (int i = 0; i < asset.Exports.Count; i++)
            {
                var e = asset.Exports[i];
                string c = Cls(e);
                if (!c.EndsWith("Component", StringComparison.Ordinal)) continue;
                if (IsMod(e)) { mods.Add((i + 1, e)); continue; }
                var ex = e.Extras ?? Array.Empty<byte>();
                if (!vanilla.TryGetValue(c, out var set)) vanilla[c] = set = new HashSet<string>();
                set.Add(BitConverter.ToString(ex));
                if (ex.Length >= 4) { int n = BitConverter.ToInt32(ex, 0); if (n > 0 && n < 1000 && (ex.Length - 4) % n == 0) counted.Add(c); }
            }
            if (survey)
                foreach (var kv in vanilla.OrderBy(k => k.Key))
                {
                    var lens = kv.Value.Select(h => h.Length == 0 ? 0 : (h.Length + 1) / 3).GroupBy(l => l).Select(g => $"{g.Key}x{g.Count()}");
                    Console.WriteLine($"  {kv.Key}: {string.Join(" ", lens)}{(counted.Contains(kv.Key) ? " (count-prefixed)" : "")}");
                }
            foreach (var (num, e) in mods)
            {
                checkedN++;
                string c = Cls(e);
                var ex = e.Extras ?? Array.Empty<byte>();
                string h = BitConverter.ToString(ex);
                bool ok = vanilla.TryGetValue(c, out var set) && set.Contains(h);
                if (!ok && ex.Length == 4 && ex.All(b => b == 0) && counted.Contains(c)) ok = true;
                if (!ok && set == null) { Console.WriteLine($"  ? {Path.GetFileName(path)} #{num} {e.ObjectName} ({c}): no vanilla {c} here to compare, Extras={ex.Length}"); continue; }
                if (ok) continue;
                bad++;
                Console.WriteLine($"  BAD {Path.GetFileName(path)} #{num} {e.ObjectName} ({c}) outer={e.OuterIndex.Index}: Extras={ex.Length} [{h}]");
            }
        }
        Console.WriteLine($"check-extras: {checkedN} clone components, {bad} with an Extras shape no vanilla {"component"} has");
        return bad == 0 ? 0 : 1;
    }

    private static int InspectByClass(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var needle = f["class"];
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var e = asset.Exports[i];
            string cls = e.ClassIndex.IsImport() ? e.ClassIndex.ToImport(asset).ObjectName.ToString() : "";
            if (!cls.Contains(needle, StringComparison.OrdinalIgnoreCase)) continue;
            string loc = "";
            if (f.ContainsKey("loc"))   // 2 Dec 2026: where it stands, from its child component's RelativeLocation
                for (int k = 0; k < asset.Exports.Count && loc == ""; k++)
                    if (asset.Exports[k].OuterIndex.Index == i + 1 && asset.Exports[k] is NormalExport ne)
                        foreach (var pd in ne.Data)
                            if (pd.Name.ToString() == "RelativeLocation" && pd is StructPropertyData sp && sp.Value.Count > 0
                                && sp.Value[0] is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp)
                            { loc = $" at {vp.Value.X:F0},{vp.Value.Y:F0},{vp.Value.Z:F0}"; break; }
            Console.WriteLine($"  {i + 1}: {e.ObjectName} ({cls}) outer={e.OuterIndex.Index}{loc}");
        }
        return 0;
    }

    private static int InspectImports(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var filter = f.TryGetValue("filter", out var fn) ? fn : null;
        Console.WriteLine($"Total imports: {asset.Imports.Count}");
        for (int i = 0; i < asset.Imports.Count; i++)
        {
            var imp = asset.Imports[i];
            string line = $"  -{i + 1}: {imp.ObjectName} (class={imp.ClassName}, outer={imp.OuterIndex.Index})";
            if (filter != null && !line.ToLower().Contains(filter.ToLower())) continue;
            Console.WriteLine(line);
        }
        return 0;
    }

    // ----------------------------------------------------------------------
    // CLONE-CROSS-CELL: copy an actor from a source cell .umap into a
    // destination cell .umap (both must be under the same Jeju_World package
    // so their imports share the WP runtime hash / BP classes).
    // ----------------------------------------------------------------------
    private static int CloneCrossCell(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);

        string sourceCellPath = f["source-cell"];
        string dstCellPath    = f["dst-cell"];
        string dstOutPath     = f["output"];
        string sourceActorName = f["source-actor"];
        double tx = double.Parse(f["x"], System.Globalization.CultureInfo.InvariantCulture);
        double ty = double.Parse(f["y"], System.Globalization.CultureInfo.InvariantCulture);
        double tz = double.Parse(f["z"], System.Globalization.CultureInfo.InvariantCulture);

        // Pre-load the parking BP so schemas are available in both assets.
        if (f.TryGetValue("preload-bp", out var pl))
        {
            foreach (var p in pl.Split(';'))
                try { _ = new UAsset(p, EngineVer, mappings); } catch { }
        }

        var src = new UAsset(sourceCellPath, EngineVer, mappings);
        var dst = new UAsset(dstCellPath, EngineVer, mappings);

        // Find source actor
        int srcIdx = -1;
        for (int i = 0; i < src.Exports.Count; i++)
        {
            if (src.Exports[i].ObjectName.ToString().Contains(sourceActorName)) { srcIdx = i; break; }
        }
        if (srcIdx < 0) throw new InvalidOperationException($"No actor matching '{sourceActorName}' in source cell");
        var srcActor = src.Exports[srcIdx];
        int srcActorNum = srcIdx + 1;
        Console.WriteLine($"Source #{srcActorNum} {srcActor.ObjectName} ({srcActor.GetType().Name})");

        // Find direct children (OuterIndex == srcActor)
        var srcChildren = new List<int>();
        for (int i = 0; i < src.Exports.Count; i++)
            if (src.Exports[i].OuterIndex.Index == srcActorNum) srcChildren.Add(i);
        Console.WriteLine($"  children: {srcChildren.Count} ({string.Join(",", srcChildren.Select(c => c + 1))})");

        // Build import remap: for every import used by src exports we're cloning,
        // find or add the equivalent in dst.
        var importRemap = new Dictionary<int, int>(); // src -1-based idx → dst (negative FPackageIndex)

        int RemapImport(int srcImportIdx1Based)
        {
            // srcImportIdx1Based is negative in FPackageIndex; convert to 0-based import array idx
            int zeroIdx = -srcImportIdx1Based - 1;
            if (zeroIdx < 0 || zeroIdx >= src.Imports.Count)
                throw new InvalidOperationException($"Bad import idx {srcImportIdx1Based}");
            if (importRemap.TryGetValue(zeroIdx, out var already)) return already;

            var simp = src.Imports[zeroIdx];
            int outer = simp.OuterIndex.Index;
            int mappedOuter = 0;
            if (outer < 0) mappedOuter = RemapImport(outer);
            // find or add equivalent import in dst
            string objName = simp.ObjectName.ToString();
            string className = simp.ClassName.ToString();
            string classPkg = simp.ClassPackage.ToString();
            int dstIdx = -1;
            for (int i = 0; i < dst.Imports.Count; i++)
            {
                var di = dst.Imports[i];
                if (di.ObjectName.ToString() == objName &&
                    di.ClassName.ToString() == className &&
                    di.OuterIndex.Index == mappedOuter)
                { dstIdx = -(i + 1); break; }
            }
            if (dstIdx == -1)
            {
                EnsureName(dst, objName); EnsureName(dst, className); EnsureName(dst, classPkg);
                var newImp = SplitImport(classPkg, className, new FPackageIndex(mappedOuter),
                                                  objName, simp.bImportOptional, dst);
                dst.Imports.Add(newImp);
                dstIdx = -dst.Imports.Count;
            }
            importRemap[zeroIdx] = dstIdx;
            return dstIdx;
        }

        // Find dst LevelExport for outer chain
        int dstLevelIdx = -1;
        for (int i = 0; i < dst.Exports.Count; i++)
            if (dst.Exports[i] is LevelExport) { dstLevelIdx = i; break; }
        if (dstLevelIdx < 0) throw new InvalidOperationException("No LevelExport in dst");
        int dstLevelNum = dstLevelIdx + 1;

        // Pre-plan new export indices in dst
        int newActorNum = dst.Exports.Count + 1;
        int[] newChildNums = srcChildren.Select((_, i) => newActorNum + 1 + i).ToArray();

        // Remap any FPackageIndex in the CLONED scope: src-actor → new-actor, src-children → new-children,
        // src-import (negative) → remapped dst-import, PersistentLevel → dst PersistentLevel.
        int RemapIndex(int srcIdx)
        {
            if (srcIdx == 0) return 0;
            if (srcIdx > 0)
            {
                if (srcIdx == srcActorNum) return newActorNum;
                int pos = srcChildren.IndexOf(srcIdx - 1);
                if (pos >= 0) return newChildNums[pos];
                // Points to some other export in src (unexpected for simple cases).
                // Check if it's PersistentLevel -> remap to dst PersistentLevel
                if (srcIdx - 1 < src.Exports.Count &&
                    src.Exports[srcIdx - 1] is LevelExport) return dstLevelNum;
                return 0; // drop ref — safe default
            }
            // negative: import
            return RemapImport(srcIdx);
        }

        Export DeepClone(Export e)
        {
            Export d;
            if (e is NormalExport ne)
            {
                d = new NormalExport
                {
                    Data = ne.Data.Select(p => (PropertyData)p.Clone()).ToList(),
                    ObjectGuid = ne.ObjectGuid,
                    SerializationControl = ne.SerializationControl,
                    Operation = ne.Operation,
                    HasLeadingFourNullBytes = ne.HasLeadingFourNullBytes,
                };
            }
            else if (e is RawExport re)
            {
                d = new RawExport { Data = re.Data != null ? (byte[])re.Data.Clone() : Array.Empty<byte>() };
            }
            else throw new InvalidOperationException($"Unsupported {e.GetType().Name}");
            d.Asset = dst;
            string objName = e.ObjectName.ToString();
            EnsureName(dst, objName);
            d.ObjectName = FName.FromString(dst, objName);
            d.ClassIndex    = new FPackageIndex(RemapIndex(e.ClassIndex.Index));
            d.SuperIndex    = new FPackageIndex(RemapIndex(e.SuperIndex.Index));
            d.TemplateIndex = new FPackageIndex(RemapIndex(e.TemplateIndex.Index));
            d.OuterIndex    = new FPackageIndex(RemapIndex(e.OuterIndex.Index));
            d.ObjectFlags = e.ObjectFlags;
            d.bForcedExport = e.bForcedExport;
            d.bNotForClient = e.bNotForClient;
            d.bNotForServer = e.bNotForServer;
            d.PackageGuid = e.PackageGuid;
            d.PackageFlags = e.PackageFlags;
            d.bNotAlwaysLoadedForEditorGame = e.bNotAlwaysLoadedForEditorGame;
            d.bIsAsset = e.bIsAsset;
            d.GeneratePublicHash = e.GeneratePublicHash;
            d.IsInheritedInstance = e.IsInheritedInstance;
            d.SerializationBeforeSerializationDependencies = e.SerializationBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.CreateBeforeSerializationDependencies = e.CreateBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.SerializationBeforeCreateDependencies = e.SerializationBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.CreateBeforeCreateDependencies = e.CreateBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.Extras = e.Extras != null ? (byte[])e.Extras.Clone() : null;
            return d;
        }

        // Clone actor then children
        var newActor = DeepClone(srcActor);
        // OuterIndex should be dst PersistentLevel
        newActor.OuterIndex = new FPackageIndex(dstLevelNum);
        string label = f.TryGetValue("label", out var lb) ? lb : $"{srcActor.ObjectName}_MOD";
        // Ensure unique in dst
        int suffix = 0;
        string finalLabel = label;
        while (dst.Exports.Any(e => e.ObjectName.ToString() == finalLabel))
            finalLabel = $"{label}_{++suffix}";
        newActor.ObjectName = FName.FromString(dst, finalLabel);
        EnsureName(dst, newActor.ObjectName.ToString());
        dst.Exports.Add(newActor);

        foreach (var ci in srcChildren)
        {
            var clonedChild = DeepClone(src.Exports[ci]);
            clonedChild.OuterIndex = new FPackageIndex(newActorNum);
            dst.Exports.Add(clonedChild);
        }

        // Remap inside NormalExport.Data: ObjectProperty refs, and every FName.
        //
        // An FName is an INDEX into its own package's name map, so a cloned property keeps the
        // source package's index and reads as a different name -- or a number -- in the
        // destination. A dealer spawner carries the vehicle it sells as an FName row key in
        // VehicleParams, which is how a cloned spawner ends up placed, labelled, and spawning
        // nothing at all: no error, no actor, four debugging sessions.
        void Rename(FName n) { if (n != null) EnsureName(dst, n.ToString()); }
        void RemapPropRefs(PropertyData p)
        {
            Rename(p.Name);
            p.Name = FName.FromString(dst, p.Name.ToString());
            switch (p)
            {
                case ObjectPropertyData op when op.Value != null:
                    op.Value = new FPackageIndex(RemapIndex(op.Value.Index));
                    break;
                case NamePropertyData np when np.Value != null:
                    Rename(np.Value);
                    np.Value = FName.FromString(dst, np.Value.ToString());
                    break;
                case EnumPropertyData ep:
                    if (ep.EnumType != null) { Rename(ep.EnumType); ep.EnumType = FName.FromString(dst, ep.EnumType.ToString()); }
                    if (ep.Value != null) { Rename(ep.Value); ep.Value = FName.FromString(dst, ep.Value.ToString()); }
                    break;
                case BytePropertyData bp when bp.EnumType != null:
                    Rename(bp.EnumType);
                    bp.EnumType = FName.FromString(dst, bp.EnumType.ToString());
                    break;
                case StructPropertyData sp:
                    if (sp.StructType != null) { Rename(sp.StructType); sp.StructType = FName.FromString(dst, sp.StructType.ToString()); }
                    foreach (var inner in sp.Value ?? new List<PropertyData>()) RemapPropRefs(inner);
                    break;
                case MapPropertyData mp when mp.Value != null:
                    foreach (var kv in mp.Value) { RemapPropRefs(kv.Key); RemapPropRefs(kv.Value); }
                    break;
                case ArrayPropertyData ap:      // SetPropertyData derives from this
                    if (ap.ArrayType != null) { Rename(ap.ArrayType); ap.ArrayType = FName.FromString(dst, ap.ArrayType.ToString()); }
                    foreach (var inner in ap.Value ?? Array.Empty<PropertyData>()) RemapPropRefs(inner);
                    break;
            }
        }

        if (newActor is NormalExport nae) foreach (var p in nae.Data) RemapPropRefs(p);
        foreach (var n in newChildNums)
        {
            if (dst.Exports[n - 1] is NormalExport nc) foreach (var p in nc.Data) RemapPropRefs(p);
        }

        // Set location on cloned Root (direct child named "Root" or "Scene")
        foreach (var n in newChildNums)
        {
            if (dst.Exports[n - 1] is NormalExport nc)
            {
                foreach (var p in nc.Data)
                {
                    if (p.Name.ToString() == "RelativeLocation" && p is StructPropertyData sloc
                        && sloc.Value.Count > 0 && sloc.Value[0] is VectorPropertyData vp)
                    {
                        vp.Value = new FVector(tx, ty, tz);
                        Console.WriteLine($"  Set RelativeLocation on {nc.ObjectName} -> ({tx},{ty},{tz})");
                    }
                    // --yaw/--pitch/--roll: the clone otherwise keeps the source's heading,
                    // which parks a cloned dealer vehicle across the bay it was moved into.
                    if (p.Name.ToString() == "RelativeRotation" && p is StructPropertyData srot
                        && srot.Value.Count > 0 && srot.Value[0] is RotatorPropertyData rp
                        && (f.ContainsKey("yaw") || f.ContainsKey("pitch") || f.ContainsKey("roll")))
                    {
                        var inv = System.Globalization.CultureInfo.InvariantCulture;
                        double pitch = f.TryGetValue("pitch", out var pv) ? double.Parse(pv, inv) : rp.Value.Pitch;
                        double yaw = f.TryGetValue("yaw", out var yv) ? double.Parse(yv, inv) : rp.Value.Yaw;
                        double roll = f.TryGetValue("roll", out var rv) ? double.Parse(rv, inv) : rp.Value.Roll;
                        rp.Value = new FRotator(pitch, yaw, roll);
                        Console.WriteLine($"  Set RelativeRotation on {nc.ObjectName} -> (P{pitch},Y{yaw},R{roll})");
                    }
                }
            }
        }

        // Regenerate the FGuid in the actor's Extras, and RELABEL it.
        //
        // The Extras blob is count + label + FGuid + padding, and the label is the name the
        // level registry keys the actor by -- it is not the export name, and cloning it verbatim
        // leaves two actors claiming one name. That is survivable-looking: the pak ships, the
        // cell loads, and the duplicate simply never appears in game. Seen with Atlas 8x8 and
        // the Overlord HX8, which both label their dealer spawner MTDealerVehicleSpawnPoint92.
        if (newActor.Extras != null && newActor.Extras.Length >= 44)
        {
            int strlen = BitConverter.ToInt32(newActor.Extras, 4);
            if (strlen > 0 && 8 + strlen + 16 <= newActor.Extras.Length)
            {
                byte[] tail = newActor.Extras.Skip(8 + strlen).ToArray();   // FGuid + padding
                byte[] name = System.Text.Encoding.UTF8.GetBytes(finalLabel + " ");
                var blob = new List<byte>();
                blob.AddRange(newActor.Extras.Take(4));                     // entry count
                blob.AddRange(BitConverter.GetBytes(name.Length));
                blob.AddRange(name);
                blob.AddRange(tail);
                newActor.Extras = blob.ToArray();
                Guid.NewGuid().ToByteArray().CopyTo(newActor.Extras, 8 + name.Length);
                Console.WriteLine($"  actor label: {finalLabel} (was the source's, now unique)");
            }
        }

        // Two modes:
        //   --replace-slot N : replace Actors list index N with our new actor.
        //                      Body size unchanged. Use when the template cell
        //                      already has the right per-actor metadata for N+1
        //                      actors and we want to reuse one of its slots.
        //   (default)        : append to Actors list. Only safe when UE's
        //                      per-actor metadata doesn't care about count.
        if (f.TryGetValue("replace-slot", out var rs) && int.TryParse(rs, out var slotIdx))
        {
            ReplaceActorSlotInLevel(dst, dstCellPath, slotIdx, newActorNum);
        }
        else
        {
            PatchLevelExportAsRaw(dst, dstCellPath, new List<int> { newActorNum });
        }

        Console.WriteLine($"Writing {dstOutPath}");
        dst.Write(dstOutPath);
        Console.WriteLine($"Cloned actor #{newActorNum}, {srcChildren.Count} children at #{newActorNum + 1}..{newActorNum + srcChildren.Count}");
        return 0;
    }

    // Replace the Nth entry in PersistentLevel.Actors with newActorIdx, keeping
    // the Actors list length (and therefore the body size + per-actor metadata
    // layout) unchanged.
    // Append a new entry to the level's Actors list. Grows the level body by
    // 4 bytes (one FPackageIndex), increments the int32 count. UAssetAPI's
    // main Write recalculates SerialOffsets for subsequent exports based on
    // the new body length so the package layout stays consistent.
    // Returns the new slot index, or -1 on failure.
    private static int AppendActorSlotInLevel(UAsset asset, string originalPath, int newActorIdx)
    {
        int lvlIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { lvlIdx = i; break; }
        if (lvlIdx < 0)
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].ObjectName.ToString() == "PersistentLevel") { lvlIdx = i; break; }
        if (lvlIdx < 0) { Console.Error.WriteLine("  No PersistentLevel"); return -1; }
        var lvl = asset.Exports[lvlIdx];

        byte[] bodyIn;
        if (lvl is RawExport alreadyRaw && alreadyRaw.Data != null && alreadyRaw.Data.Length > 0)
            bodyIn = alreadyRaw.Data;
        else
        {
            byte[] umapBytes = File.ReadAllBytes(originalPath);
            string uexpPath = Path.ChangeExtension(originalPath, ".uexp");
            byte[] uexpBytes = File.Exists(uexpPath) ? File.ReadAllBytes(uexpPath) : Array.Empty<byte>();
            long off = lvl.SerialOffset;
            long sz  = lvl.SerialSize;
            bodyIn = new byte[sz];
            if (off >= umapBytes.Length)
                Array.Copy(uexpBytes, off - umapBytes.Length, bodyIn, 0, sz);
            else
                Array.Copy(umapBytes, off, bodyIn, 0, sz);
        }

        int expected = (lvl is LevelExport tlvl) ? tlvl.Actors.Count : -1;
        byte[] marker = new byte[] { 7, 0, 0, 0, (byte)'u', (byte)'n', (byte)'r', (byte)'e', (byte)'a', (byte)'l', 0 };
        int urlOff = IndexOfSeq(bodyIn, marker);
        if (urlOff < 0) { Console.Error.WriteLine("  URL marker not found"); return -1; }
        int countOff = -1, count = 0;
        if (expected >= 0)
        {
            int probe = urlOff - 4 - expected * 4;
            if (probe >= 4 && BitConverter.ToInt32(bodyIn, probe) == expected)
            { countOff = probe; count = expected; }
        }
        // 23 Dec 2026: once the level is raw (after the first patch of a batch) the scan below can land 8 bytes early
        // on the level's own property tail (0.7.21 island crash) -- reuse the offset found while it was still typed
        if (countOff < 0) { int co = CachedCountOff(asset, bodyIn, urlOff); if (co >= 0) { countOff = co; count = BitConverter.ToInt32(bodyIn, co); } }
        if (countOff < 0 && !asset.HasUnversionedProperties)
        {
            countOff = VersionedActorCountOffset(bodyIn, urlOff, asset);
            if (countOff >= 0) count = BitConverter.ToInt32(bodyIn, countOff);
        }
        else if (countOff < 0)
        {
            for (int probe = urlOff - 4; probe >= 4; probe -= 4)
            {
                int c = BitConverter.ToInt32(bodyIn, probe);
                if (c > 0 && probe + 4 + c * 4 == urlOff && c > count && ActorRefsValid(bodyIn, probe + 4, c, asset.Exports.Count)) { countOff = probe; count = c; }
            }
        }
        RememberCountOff(asset, countOff);
        if (countOff < 0) { Console.Error.WriteLine("  Actors count not located"); return -1; }

        // Insert 4 bytes at urlOff for the new slot, bump count by 1.
        var bodyOut = new byte[bodyIn.Length + 4];
        Array.Copy(bodyIn, 0, bodyOut, 0, urlOff);
        BitConverter.GetBytes(newActorIdx).CopyTo(bodyOut, urlOff);
        Array.Copy(bodyIn, urlOff, bodyOut, urlOff + 4, bodyIn.Length - urlOff);
        BitConverter.GetBytes(count + 1).CopyTo(bodyOut, countOff);
        int newSlot = count;
        Console.WriteLine($"  Appended Actors[{newSlot}]: 0 -> {newActorIdx} (count {count} -> {count + 1})");

        if (lvl is RawExport raw)
        {
            raw.Data = bodyOut;
            raw.SerialSize = bodyOut.Length;
        }
        else
        {
            if (lvl is LevelExport typedLvl)
                typedLvl.Actors.Add(new FPackageIndex(newActorIdx));
            var newRaw = new RawExport { Data = bodyOut, Asset = asset };
            CopyExportHeader(from: lvl, to: newRaw);
            newRaw.Extras = Array.Empty<byte>();
            newRaw.SerialSize = bodyOut.Length;
            newRaw.CreateBeforeSerializationDependencies.Add(new FPackageIndex(newActorIdx));
            asset.Exports[lvlIdx] = newRaw;
        }
        return newSlot;
    }

    private static void ReplaceActorSlotInLevel(UAsset asset, string originalPath, int slotIdx, int newActorIdx)
    {
        int lvlIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { lvlIdx = i; break; }
        if (lvlIdx < 0)
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].ObjectName.ToString() == "PersistentLevel") { lvlIdx = i; break; }
        if (lvlIdx < 0) { Console.Error.WriteLine("  No PersistentLevel"); return; }
        var lvl = asset.Exports[lvlIdx];

        byte[] bodyIn;
        if (lvl is RawExport alreadyRaw && alreadyRaw.Data != null && alreadyRaw.Data.Length > 0)
            bodyIn = alreadyRaw.Data;
        else
        {
            string uexpPath = Path.ChangeExtension(originalPath, ".uexp");
            byte[] umapBytes = File.ReadAllBytes(originalPath);
            byte[] uexpBytes = File.Exists(uexpPath) ? File.ReadAllBytes(uexpPath) : Array.Empty<byte>();
            long off = lvl.SerialOffset;
            long sz  = lvl.SerialSize;
            bodyIn = new byte[sz];
            if (off >= umapBytes.Length)
                Array.Copy(uexpBytes, off - umapBytes.Length, bodyIn, 0, sz);
            else
                Array.Copy(umapBytes, off, bodyIn, 0, sz);
        }

        // Locate URL marker and count. Use the typed LevelExport's Actors.Count
        // as the expected value if available — prevents false positives where
        // other int32 fields in the body happen to satisfy the "count * 4 +
        // 4 == urlOff" equation.
        int expected = (lvl is LevelExport tlvl) ? tlvl.Actors.Count : -1;
        byte[] marker = new byte[] { 7, 0, 0, 0, (byte)'u', (byte)'n', (byte)'r', (byte)'e', (byte)'a', (byte)'l', 0 };
        int urlOff = IndexOfSeq(bodyIn, marker);
        if (urlOff < 0) { Console.Error.WriteLine("  URL marker not found"); return; }
        int countOff = -1, count = 0;
        if (expected >= 0)
        {
            int probe = urlOff - 4 - expected * 4;
            if (probe >= 4 && BitConverter.ToInt32(bodyIn, probe) == expected)
            { countOff = probe; count = expected; }
        }
        // 23 Dec 2026: once the level is raw (after the first patch of a batch) the scan below can land 8 bytes early
        // on the level's own property tail (0.7.21 island crash) -- reuse the offset found while it was still typed
        if (countOff < 0) { int co = CachedCountOff(asset, bodyIn, urlOff); if (co >= 0) { countOff = co; count = BitConverter.ToInt32(bodyIn, co); } }
        if (countOff < 0 && !asset.HasUnversionedProperties)
        {
            countOff = VersionedActorCountOffset(bodyIn, urlOff, asset);
            if (countOff >= 0) count = BitConverter.ToInt32(bodyIn, countOff);
        }
        else if (countOff < 0)
        {
            for (int probe = urlOff - 4; probe >= 4; probe -= 4)
            {
                int c = BitConverter.ToInt32(bodyIn, probe);
                if (c > 0 && probe + 4 + c * 4 == urlOff && c > count && ActorRefsValid(bodyIn, probe + 4, c, asset.Exports.Count)) { countOff = probe; count = c; }
            }
        }
        RememberCountOff(asset, countOff);
        if (countOff < 0 || slotIdx >= count)
        {
            Console.Error.WriteLine($"  Slot {slotIdx} out of range (count={count})");
            return;
        }

        // Actors list starts immediately after count. Slot N is at (countOff + 4 + N*4).
        int slotOff = countOff + 4 + slotIdx * 4;
        int oldVal = BitConverter.ToInt32(bodyIn, slotOff);
        BitConverter.GetBytes(newActorIdx).CopyTo(bodyIn, slotOff);
        Console.WriteLine($"  Replaced Actors[{slotIdx}]: {oldVal} -> {newActorIdx}");

        if (lvl is RawExport raw)
        {
            raw.Data = bodyIn;
        }
        else
        {
            var newRaw = new RawExport { Data = bodyIn, Asset = asset };
            CopyExportHeader(from: lvl, to: newRaw);
            newRaw.Extras = Array.Empty<byte>();
            newRaw.CreateBeforeSerializationDependencies.Add(new FPackageIndex(newActorIdx));
            asset.Exports[lvlIdx] = newRaw;
        }
    }

    private static int ArrayDumpLimit = 3;

    private static int InspectExport(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var asset = new UAsset(f["cell"], EngineVer, mappings);
        var filter = f.TryGetValue("name", out var fn) ? fn : null;
        int limit = f.TryGetValue("limit", out var ls) ? int.Parse(ls) : 3;
        int idxFilter = f.TryGetValue("index", out var idxs) ? int.Parse(idxs) : -1;
        ArrayDumpLimit = f.TryGetValue("array-limit", out var als) ? int.Parse(als) : 3;
        int count = 0;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var e = asset.Exports[i];
            if (idxFilter >= 0 && i + 1 != idxFilter) continue;
            if (filter != null && e.ObjectName.ToString() != filter) continue;
            if (f.TryGetValue("class", out var cf) && e.GetExportClassType()?.ToString() != cf) continue;
            Console.WriteLine($"\n=== Export {i + 1}: {e.ObjectName} ({e.GetType().Name}) ===");
            Console.WriteLine($"  ClassIndex={e.ClassIndex.Index} TemplateIndex={e.TemplateIndex.Index} OuterIndex={e.OuterIndex.Index}");
            Console.WriteLine($"  ObjectFlags={e.ObjectFlags} IsInherited={e.IsInheritedInstance}");
            Console.WriteLine($"  bIsAsset={e.bIsAsset} bForcedExport={e.bForcedExport} GeneratePublicHash={e.GeneratePublicHash}");
            Console.WriteLine($"  bNotForClient={e.bNotForClient} bNotForServer={e.bNotForServer} bNotAlwaysLoadedForEditorGame={e.bNotAlwaysLoadedForEditorGame}");
            Console.WriteLine($"  PackageFlags={e.PackageFlags} PackageGuid={e.PackageGuid}");
            Console.WriteLine($"  SerialSize={e.SerialSize} SerialOffset={e.SerialOffset}");
            Console.WriteLine($"  CBCD={e.CreateBeforeCreateDependencies.Count} CBSD={e.CreateBeforeSerializationDependencies.Count} SBCD={e.SerializationBeforeCreateDependencies.Count} SBSD={e.SerializationBeforeSerializationDependencies.Count}");
            if (f.ContainsKey("deps"))
            {
                string Nm(FPackageIndex x) => x.IsImport() ? $"{x.Index} {x.ToImport(asset).ObjectName} (outer {x.ToImport(asset).OuterIndex.Index})"
                    : x.IsExport() ? $"{x.Index} {x.ToExport(asset).ObjectName}" : "0";
                foreach (var (tag, lst) in new[] { ("CBCD", e.CreateBeforeCreateDependencies), ("CBSD", e.CreateBeforeSerializationDependencies),
                                                    ("SBCD", e.SerializationBeforeCreateDependencies), ("SBSD", e.SerializationBeforeSerializationDependencies) })
                    foreach (var d in lst) Console.WriteLine($"    {tag} {Nm(d)}");
                Console.WriteLine($"    Template {Nm(e.TemplateIndex)} / Class {Nm(e.ClassIndex)}");
            }
            Console.WriteLine($"  ExtrasLen={e.Extras?.Length ?? 0}{(e.Extras != null ? " bytes=" + BitConverter.ToString(e.Extras) : "")}");
            if (e is NormalExport ne)
            {
                Console.WriteLine($"  Data.Count={ne.Data.Count} ObjectGuid={ne.ObjectGuid}");
                bool deep = f.ContainsKey("deep");
                foreach (var p in ne.Data)
                {
                    if (deep)
                    {
                        DumpField(p, "    ");
                        continue;
                    }
                    string valStr = p switch
                    {
                        UAssetAPI.PropertyTypes.Structs.VectorPropertyData vp => $" = ({vp.Value.X},{vp.Value.Y},{vp.Value.Z})",
                        UAssetAPI.PropertyTypes.Structs.RotatorPropertyData rp => $" = (P{rp.Value.Pitch},Y{rp.Value.Yaw},R{rp.Value.Roll})",
                        UAssetAPI.PropertyTypes.Objects.ObjectPropertyData op => $" -> {op.Value?.Index}",
                        UAssetAPI.PropertyTypes.Structs.StructPropertyData sp => DumpStruct(sp),
                        UAssetAPI.PropertyTypes.Objects.FloatPropertyData fp => $" = {fp.Value}",
                        UAssetAPI.PropertyTypes.Objects.IntPropertyData ip => $" = {ip.Value}",
                        UAssetAPI.PropertyTypes.Objects.NamePropertyData np => $" = \"{np.Value}\"",
                        UAssetAPI.PropertyTypes.Objects.ArrayPropertyData ap => DescribeArray(ap),
                        // A Map printed as bare "(MapPropertyData)", which hid
                        // the surface-to-particle table entirely -- the one
                        // thing worth reading in DataAsset/FX.uasset.
                        UAssetAPI.PropertyTypes.Objects.MapPropertyData mp => DescribeMap(mp),
                        // Enum / byte / bool / string printed nothing, so a dump
                        // could show that MaterialDomain EXISTS while hiding
                        // whether it says MD_Volume or MD_Surface -- which is the
                        // only part anyone ever wants to know.
                        UAssetAPI.PropertyTypes.Objects.EnumPropertyData ep => $" = {ep.Value}",
                        UAssetAPI.PropertyTypes.Objects.BytePropertyData byp => $" = {byp.EnumValue?.ToString() ?? byp.Value.ToString()}",
                        UAssetAPI.PropertyTypes.Objects.BoolPropertyData bop => $" = {bop.Value}",
                        UAssetAPI.PropertyTypes.Objects.StrPropertyData stp => $" = \"{stp.Value}\"",
                        UAssetAPI.PropertyTypes.Objects.Int64PropertyData i64p => $" = {i64p.Value}",
                        UAssetAPI.PropertyTypes.Objects.DoublePropertyData dp => $" = {dp.Value}",
                        UAssetAPI.PropertyTypes.Objects.UInt32PropertyData u32 => $" = {u32.Value}",
                        _ => ""
                    };
                    // PropertyTypeName is what a VERSIONED package writes
                    // inline for every property. The client cook is
                    // unversioned and has none; the dedicated-server cook has
                    // one on every property, and anything WE construct must
                    // carry a matching one or the writer throws. Printing the
                    // real shapes is how those get derived correctly rather
                    // than guessed.
                    string tn = "";
                    if (p.PropertyTypeName?.Nodes is { Count: > 0 } tns)
                        tn = "  typename=[" + string.Join(" ",
                            tns.Select(n => $"{n.Name}:{n.InnerCount}")) + "]";
                    Console.WriteLine($"    prop: {p.Name} ({p.GetType().Name}){valStr}{tn}");
                }
            }
            if (e is RawExport re)
                Console.WriteLine($"  RawData.Length={re.Data?.Length ?? 0}");
            if (e is LevelExport lvl)
            {
                Console.WriteLine($"  LevelExport.Actors.Count={lvl.Actors.Count}");
                Console.WriteLine($"  first 10 actors: {string.Join(",", lvl.Actors.Take(10).Select(a => a.Index))}");
                Console.WriteLine($"  last 5 actors: {string.Join(",", lvl.Actors.Skip(Math.Max(0, lvl.Actors.Count-5)).Select(a => a.Index))}");
                int nullCount = lvl.Actors.Count(a => a.Index == 0);
                var nullIdxs = Enumerable.Range(0, lvl.Actors.Count).Where(i => lvl.Actors[i].Index == 0).Take(20).ToList();
                Console.WriteLine($"  null slots: {nullCount} (first 20 indices: {string.Join(",", nullIdxs)})");
                if (f.TryGetValue("contains", out var containsStr) && int.TryParse(containsStr, out var containsIdx))
                {
                    bool has = lvl.Actors.Any(a => a.Index == containsIdx);
                    Console.WriteLine($"  Actors contains #{containsIdx}: {has}");
                }
            }
            count++;
            if (count >= limit) break;
        }
        return 0;
    }

    // ----------------------------------------------------------------------
    // INJECT-MAIN: inject parking actors directly into Jeju_World.umap
    // using the same NormalExport → RawExport pre-serialize trick.
    // ----------------------------------------------------------------------
    private static int InjectMain(string[] args)
    {
        var f = ParseFlags(args);
        var mainPath  = f["main"];
        var outPath   = f["output"];
        var mappings  = LoadMappings(f["mappings"]);
        var noInject = f.ContainsKey("no-inject");
        var configJson = JObject.Parse(File.ReadAllText(f["config"]));
        var contentRoot = f.TryGetValue("content-root", out var cr) ? cr
            : throw new ArgumentException("--content-root required");

        var bpEntries = new List<JObject>();
        var bpSection = configJson["blueprint_actors"] as JObject;
        if (bpSection != null)
            foreach (var group in bpSection.Properties())
                if (group.Value is JArray arr)
                    foreach (var e in arr) bpEntries.Add((JObject)e);

        if (bpEntries.Count == 0) { Console.WriteLine("No blueprint_actors entries."); return 0; }

        // Pre-load referenced BP .uasset files so their real schemas are registered.
        foreach (var bpPath in bpEntries.Select(e => (string)e["blueprint_path"]!).Distinct())
        {
            var bpUasset = ResolveBpUasset(contentRoot, bpPath);
            if (bpUasset == null) { Console.Error.WriteLine($"  Warning: BP not found for {bpPath}"); continue; }
            try { _ = new UAsset(bpUasset, EngineVer, mappings); Console.WriteLine($"  Loaded BP schema from {bpUasset}"); }
            catch (Exception ex) { Console.Error.WriteLine($"  Failed BP load: {ex.Message}"); }
        }

        Console.WriteLine($"Loading main map: {mainPath}");
        var asset = new UAsset(mainPath, EngineVer, mappings);
        Console.WriteLine($"  {asset.Exports.Count} exports, {asset.Imports.Count} imports");

        int idx = 0;
        if (!noInject)
        {
            foreach (var e in bpEntries)
            {
                var x = (double)e["X"]!;
                var y = (double)e["Y"]!;
                var z = (double)e["Z"]!;
                var pitch = e["Pitch"]?.Value<double>() ?? 0;
                var yaw   = e["Yaw"]?.Value<double>()   ?? 0;
                var roll  = e["Roll"]?.Value<double>()  ?? 0;
                var bp    = (string)e["blueprint_path"]!;
                InjectParkingActor(asset, bp, x, y, z, pitch, yaw, roll, $"ParkingLot_MOD_{idx++}");
            }

            Console.WriteLine($"Pre-serializing {idx * 5} NormalExports to RawExport bytes...");
            ConvertTrailingNormalExportsToRaw(asset, countJustAdded: idx * 5);

            // Collect new actor export indices (only the actor itself, not components)
            // Actor is at offset 0 in each group of 5.
            var newActorIndices = new List<int>();
            int startIdx = asset.Exports.Count - idx * 5;
            for (int k = 0; k < idx; k++) newActorIndices.Add(startIdx + k * 5 + 1);
            PatchLevelExportAsRaw(asset, mainPath, newActorIndices);
        }
        else
        {
            Console.WriteLine("--no-inject: round-trip only");
        }

        Console.WriteLine($"Writing {outPath}");
        asset.Write(outPath);

        // Copy .uexp / .ubulk siblings if needed — UAsset.Write handles .uexp automatically
        var srcDir = Path.GetDirectoryName(mainPath)!;
        var dstDir = Path.GetDirectoryName(outPath)!;
        var baseName = Path.GetFileNameWithoutExtension(mainPath);
        var srcUbulk = Path.Combine(srcDir, baseName + ".ubulk");
        if (File.Exists(srcUbulk))
        {
            var dstUbulk = Path.Combine(dstDir, baseName + ".ubulk");
            if (!File.Exists(dstUbulk) || new FileInfo(srcUbulk).Length != new FileInfo(dstUbulk).Length)
                File.Copy(srcUbulk, dstUbulk, true);
        }
        Console.WriteLine("Done.");
        return 0;
    }

    // ----------------------------------------------------------------------
    // INJECT-STATIC: inject dealerships + static meshes straight into
    // Jeju_World.umap as RawExports, bypassing convert2.py + UAssetGUI
    // fromjson entirely. Static meshes are streamed from the JSONL sidecar
    // shards (import_meshes writes the marker into the config), so a 6M-entry
    // export never materializes as one giant JSON the way UAssetGUI choked on
    // (it was eating 55 GB). Mirrors convert2.py's exact RawExport byte layout.
    // ----------------------------------------------------------------------
    // ----------------------------------------------------------------------
    // FOLIAGE instance buffer (FStaticMeshInstanceData) codec.
    //
    // Layout (cooked UE5.5 FoliageInstancedStaticMeshComponent.Extras), all
    // little-endian, no .ubulk for these cells:
    //   [0:4]   int 0
    //   [4:8]   int numBlocks  (per-LOD/lightmap blocks; we emit 0)
    //   numBlocks * 34 bytes   (skipped when numBlocks==0)
    //   4 ints  1,0,1,1        (constant header)
    //   int 128 (transform stride)  +  int N (instance count)
    //   N * 128 bytes : per-instance FMatrix (16 doubles, row-major, row4 =
    //                   translation in instance-local space, last col 0,0,0,1)
    //   int 4  + int 0         (instance reorder array, empty)
    //   int 0                  (mid)
    //   int 64 + int K         (cluster tree: K FClusterNode, 64 bytes each)
    //   K * 64 bytes : FClusterNode (BoundMin 3f, FirstChild i, BoundMax 3f,
    //                   LastChild i, FirstInstance i, LastInstance i,
    //                   MinInstanceScale 3f, MaxInstanceScale 3f)
    //
    // We emit a single root leaf node covering all instances — a valid tree
    // that renders every instance (one cull cluster). Bounds padded so the
    // mesh extent never falls outside the node.
    // ----------------------------------------------------------------------
    private const double FOLIAGE_BOUND_PAD = 12000.0;

    // Read per-instance 4x4 double matrices out of an existing FISMC Extras.
    private static List<double[]> ReadInstanceMatrices(byte[] ex)
    {
        var list = new List<double[]>();
        int pos = -1, n = 0;
        for (int o = 0; o + 8 <= ex.Length; o += 4)
        {
            if (BitConverter.ToInt32(ex, o) == 128)
            {
                int c = BitConverter.ToInt32(ex, o + 4);
                if (c >= 0 && o + 8 + (long)c * 128 <= ex.Length) { pos = o; n = c; break; }
            }
        }
        if (pos < 0) return list;
        int t = pos + 8;
        for (int i = 0; i < n; i++)
        {
            var m = new double[16];
            for (int j = 0; j < 16; j++) m[j] = BitConverter.ToDouble(ex, t + i * 128 + j * 8);
            list.Add(m);
        }
        return list;
    }

    // Build a FISMC Extras buffer (numBlocks=0, single-node cluster tree).
    private static byte[] BuildFoliageExtras(List<double[]> mats)
    {
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        bw.Write(0);                          // [0:4]
        bw.Write(0);                          // numBlocks = 0
        bw.Write(1); bw.Write(0); bw.Write(1); bw.Write(1);  // const header
        bw.Write(128);                        // transform stride
        bw.Write(mats.Count);                 // N
        // bbox of translations + scale range, for the cluster node
        float minX = float.MaxValue, minY = float.MaxValue, minZ = float.MaxValue;
        float maxX = float.MinValue, maxY = float.MinValue, maxZ = float.MinValue;
        float sMin = float.MaxValue, sMax = float.MinValue;
        foreach (var m in mats)
        {
            for (int j = 0; j < 16; j++) bw.Write(m[j]);
            float x = (float)m[12], y = (float)m[13], z = (float)m[14];
            minX = Math.Min(minX, x); minY = Math.Min(minY, y); minZ = Math.Min(minZ, z);
            maxX = Math.Max(maxX, x); maxY = Math.Max(maxY, y); maxZ = Math.Max(maxZ, z);
            double s0 = Math.Sqrt(m[0]*m[0]+m[1]*m[1]+m[2]*m[2]);
            double s1 = Math.Sqrt(m[4]*m[4]+m[5]*m[5]+m[6]*m[6]);
            double s2 = Math.Sqrt(m[8]*m[8]+m[9]*m[9]+m[10]*m[10]);
            float smn = (float)Math.Min(s0, Math.Min(s1, s2));
            float smx = (float)Math.Max(s0, Math.Max(s1, s2));
            sMin = Math.Min(sMin, smn); sMax = Math.Max(sMax, smx);
        }
        if (mats.Count == 0) { minX = minY = minZ = maxX = maxY = maxZ = 0; sMin = sMax = 1; }
        // reorder (empty), mid, cluster tree (1 node)
        bw.Write(4); bw.Write(0);
        bw.Write(0);
        bw.Write(64); bw.Write(1);
        float p = (float)FOLIAGE_BOUND_PAD;
        bw.Write(minX - p); bw.Write(minY - p); bw.Write(minZ - p);  // BoundMin
        bw.Write(-1);                                                // FirstChild
        bw.Write(maxX + p); bw.Write(maxY + p); bw.Write(maxZ + p);  // BoundMax
        bw.Write(-1);                                                // LastChild
        bw.Write(0);                                                 // FirstInstance
        bw.Write(Math.Max(0, mats.Count - 1));                       // LastInstance
        bw.Write(sMin); bw.Write(sMin); bw.Write(sMin);              // MinInstanceScale
        bw.Write(sMax); bw.Write(sMax); bw.Write(sMax);              // MaxInstanceScale
        return ms.ToArray();
    }

    // Row-major 4x4 (translation in m[12..14]) from a UE FRotator + scale,
    // matching FRotationTranslationMatrix. Pitch=Y, Yaw=Z, Roll=X, degrees.
    private static double[] MakeInstanceMatrix(double px, double py, double pz,
                                               double pitch, double yaw, double roll,
                                               double sx, double sy, double sz)
    {
        const double D2R = Math.PI / 180.0;
        double SP = Math.Sin(pitch * D2R), CP = Math.Cos(pitch * D2R);
        double SY = Math.Sin(yaw   * D2R), CY = Math.Cos(yaw   * D2R);
        double SR = Math.Sin(roll  * D2R), CR = Math.Cos(roll  * D2R);
        var m = new double[16];
        m[0] = CP * CY * sx;
        m[1] = CP * SY * sx;
        m[2] = SP * sx;
        m[3] = 0;
        m[4] = (SR * SP * CY - CR * SY) * sy;
        m[5] = (SR * SP * SY + CR * CY) * sy;
        m[6] = (-SR * CP) * sy;
        m[7] = 0;
        m[8]  = (-(CR * SP * CY + SR * SY)) * sz;
        m[9]  = (CY * SR - CR * SP * SY) * sz;
        m[10] = (CR * CP) * sz;
        m[11] = 0;
        m[12] = px; m[13] = py; m[14] = pz; m[15] = 1;
        return m;
    }

    // Turn a copy of a minimal vanilla foliage cell into OUR foliage cell.
    //
    //   --cell <cell .umap>        modified in place unless --output given
    //   --tx/--ty/--tz <int>       actor-partition tile (grid is always 25600)
    //   --instances <jsonl>        one {"X","Y","Z","Pitch","Roll","Yaw","ScaleX",..}
    //                              per line, in WORLD coords
    //   [--mesh /Game/Path/SM_X.SM_X]   retarget the template's StaticMesh
    //   --mappings <usmap>
    //
    // The transform model (AGENTS.md "Foliage Instance Transform Model"):
    //     world = IFA root RelativeLocation + FISMC TISO + instance translation
    // We put the whole world offset on the root (at the tile CENTRE, exactly
    // as vanilla does), zero the TISO, and store instances relative to it.
    // Keeping ONE FISMC matters: the IFA's Extras carry the FoliageType->
    // component map, and we are not re-encoding that here.
    // Build a mod-owned StringTable so custom cargo can have its OWN display
    // name. Shipping a modified vanilla /Game/DataAsset/StringTables/Cargo
    // crashes on world load, so we clone it to a new package path, replace
    // the entries with ours, and point the cargo rows at that table instead.
    //   --src <vanilla Cargo.uasset> --output <ModCargo.uasset>
    //   --namespace <ns> --entries <json {key: display}> --mappings <usmap>
    private static int MakeStringTable(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["src"], EngineVer, LoadMappings(f["mappings"]));
        string ns = f.TryGetValue("namespace", out var n) ? n : "ModCargo";
        var entries = Newtonsoft.Json.Linq.JObject.Parse(File.ReadAllText(f["entries"]));

        UAssetAPI.ExportTypes.StringTableExport? ste = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.StringTableExport t) { ste = t; break; }
        if (ste == null) { Console.Error.WriteLine("  no StringTableExport in source"); return 1; }

        // The export name IS the object name inside the package, and the
        // package path comes from the file location — both must be the new
        // name or the Text lookup ("<pkg>.<obj>") will not resolve.
        //
        // RENAME THE PACKAGE TOO. Cloning the vanilla table leaves the source
        // package path sitting in the name map, so the asset went out still
        // calling itself /Game/DataAsset/StringTables/BusStop while its table
        // had been cleared down to our handful of entries -- a mod-priority
        // copy of the vanilla table with every vanilla key gone. Renaming the
        // export alone was never enough; the package name is what the engine
        // reads the asset's identity from.
        string oldObj = ste.ObjectName.ToString();
        EnsureName(asset, ns);
        {
            var map = asset.GetNameMapIndexList();
            string? newPkg = null;
            for (int i = 0; i < map.Count; i++)
            {
                string v = map[i].Value;
                if (v.StartsWith("/", StringComparison.Ordinal)
                    && (v.EndsWith("/" + oldObj, StringComparison.Ordinal)))
                {
                    newPkg = v.Substring(0, v.Length - oldObj.Length) + ns;
                    asset.SetNameReference(i, new FString(newPkg));
                    Console.WriteLine($"  package {v} -> {newPkg}");
                }
            }
            // The summary carries the package path a SECOND time, in
            // FolderName, and that copy is the one UE reads the asset's
            // identity from. Renaming only the name-map entry left the header
            // still saying BusStop.
            if (newPkg != null) asset.FolderName = new FString(newPkg);
        }
        ste.ObjectName = FName.FromString(asset, ns);
        ste.Table.TableNamespace = new FString(ns);
        ste.Table.Clear();
        foreach (var prop in entries.Properties())
        {
            string key = prop.Name, val = prop.Value.ToString();
            EnsureName(asset, key); EnsureName(asset, val);
            ste.Table.Add(new FString(key), new FString(val));
        }
        asset.Write(f["output"]);
        Console.WriteLine($"  StringTable '{ns}': {entries.Count} entry(ies) -> {Path.GetFileName(f["output"])}");
        foreach (var prop in entries.Properties())
            Console.WriteLine($"      {prop.Name} = \"{prop.Value}\"");
        return 0;
    }

    private static int MakeFoliageCell(string[] args)
    {
        var f0 = ParseFlags(args);
        // --spec <json>: array of per-cell arg maps. Batched because the whole
        // map is ~27k cells and paying process start + mappings load per cell
        // would run for hours; loaded once here it is milliseconds each.
        if (f0.TryGetValue("spec", out var specPath))
        {
            var mappings = LoadMappings(f0["mappings"]);
            var jobs = Newtonsoft.Json.Linq.JArray.Parse(File.ReadAllText(specPath));
            int done = 0, failed = 0; long insts = 0;
            foreach (var j in jobs)
            {
                var o = (Newtonsoft.Json.Linq.JObject)j!;
                var one = new Dictionary<string, string>();
                foreach (var prop in o.Properties()) one[prop.Name] = prop.Value.ToString();
                try
                {
                    insts += MakeFoliageCellOne(one, mappings, quiet: true);
                    done++;
                }
                catch (Exception ex)
                {
                    failed++;
                    if (failed <= 5) Console.Error.WriteLine($"  cell {one.GetValueOrDefault("cell")}: {ex.Message}");
                }
                if (done % 2000 == 0 && done > 0) Console.WriteLine($"  ... {done}/{jobs.Count} cells, {insts:N0} instances");
            }
            Console.WriteLine($"  wrote {done} foliage cell(s), {insts:N0} instances" + (failed > 0 ? $", {failed} FAILED" : ""));
            return failed > 0 ? 1 : 0;
        }
        MakeFoliageCellOne(f0, LoadMappings(f0["mappings"]), quiet: false);
        return 0;
    }

    private static long MakeFoliageCellOne(Dictionary<string, string> f, Usmap mappings, bool quiet)
    {
        var inv = System.Globalization.CultureInfo.InvariantCulture;
        string cellPath = f["cell"];
        string outPath = f.TryGetValue("output", out var op) ? op : cellPath;
        int tx = int.Parse(f["tx"]), ty = int.Parse(f["ty"]), tz = int.Parse(f["tz"]);
        const double G = 25600.0;
        double rx = (tx + 0.5) * G, ry = (ty + 0.5) * G, rz = (tz + 0.5) * G;

        var asset = new UAsset(cellPath, EngineVer, mappings);

        int ifaIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i].ObjectName.ToString().StartsWith("InstancedFoliageActor")) { ifaIdx = i; break; }
        if (ifaIdx < 0) throw new InvalidOperationException("no InstancedFoliageActor in cell");
        int ifaNum = ifaIdx + 1;

        string ifaName = $"InstancedFoliageActor_{(int)G}_{tx}_{ty}_{tz}";
        EnsureName(asset, ifaName);
        asset.Exports[ifaIdx].ObjectName = FName.FromString(asset, ifaName);

        // Root component: the whole world offset lives here.
        int roots = 0;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var e = asset.Exports[i];
            if (e.OuterIndex.Index != ifaNum || e is not NormalExport ne) continue;
            if (!e.ObjectName.ToString().StartsWith("RootComponent")) continue;
            foreach (var p in ne.Data)
                if (p.Name.ToString() == "RelativeLocation" && p is StructPropertyData sp
                    && sp.Value.Count > 0 && sp.Value[0] is VectorPropertyData vp)
                { vp.Value = new FVector(rx, ry, rz); roots++; }
        }
        if (roots == 0) throw new InvalidOperationException("IFA has no RootComponent with RelativeLocation");

        // Instances -> matrices relative to the root.
        var mats = new List<double[]>();
        foreach (var line in File.ReadLines(f["instances"]))
        {
            if (string.IsNullOrWhiteSpace(line)) continue;
            var o = Newtonsoft.Json.Linq.JObject.Parse(line);
            double D(string k, double dflt = 0) => o[k]?.Value<double>() ?? dflt;
            mats.Add(MakeInstanceMatrix(
                D("X") - rx, D("Y") - ry, D("Z") - rz,
                D("Pitch"), D("Yaw"), D("Roll"),
                D("ScaleX", 1), D("ScaleY", 1), D("ScaleZ", 1)));
        }

        int fismc = 0, fismcIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            var e = asset.Exports[i];
            if (e.OuterIndex.Index != ifaNum) continue;
            if (!e.ObjectName.ToString().StartsWith("FoliageInstancedStaticMeshComponent")) continue;
            if (e is NormalExport ne)
                foreach (var p in ne.Data)
                    if (p.Name.ToString() == "TranslatedInstanceSpaceOrigin" && p is StructPropertyData sp
                        && sp.Value.Count > 0 && sp.Value[0] is VectorPropertyData vp)
                        vp.Value = new FVector(0, 0, 0);
            e.Extras = BuildFoliageExtras(mats);
            fismc++; fismcIdx = i;
        }
        if (fismc != 1 && !quiet)
            Console.WriteLine($"  WARNING: {fismc} FISMC(s) written — each got the SAME instances. " +
                              "Use a single-FISMC template until per-mesh grouping ships.");

        // Primary mesh: retarget just THIS component's StaticMesh, never every
        // import in the file — sibling FISMCs added below each carry their own.
        if (fismcIdx >= 0)
        {
            if (f.TryGetValue("mesh", out var meshPath))
            {
                RetargetStaticMeshImport(asset, asset.Exports[fismcIdx], meshPath);
                if (!quiet) Console.WriteLine($"  mesh -> {meshPath}");
            }
            ApplyComponentSettings(asset.Exports[fismcIdx], f, "");
            if (!quiet && f.TryGetValue("collision", out var prof))
                Console.WriteLine($"  collision -> {prof}");
        }

        // --extra <json>: [{"mesh":..., "instances":<jsonl>}, ...] — additional
        // mesh types for the SAME tile.
        //
        // They MUST live in this one cell. WP keys a runtime cell by its grid
        // coords: key = (gridX + 524800) + gridY*1024. Every mesh of a tile has
        // the same coords, so registering one cell per (tile, mesh) collides on
        // that key and the map keeps only the last — measured 2,164 of 27,613
        // cells reachable, ~8% of the foliage rendering.
        //
        // One extra IFA per mesh, not one IFA with N components: an IFA's Extras
        // carry a FoliageType->info map we have not reverse-engineered, so each
        // clone keeps the template's own self-consistent copy. Vanilla ships
        // cells with up to 4 IFAs, so this is a shape the engine already loads.
        long extraInst = 0; int extraIfas = 0;
        if (f.TryGetValue("extra", out var extraSpec) && !string.IsNullOrWhiteSpace(extraSpec))
        {
            int rootIdx = -1;
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].OuterIndex.Index == ifaNum
                    && asset.Exports[i].ObjectName.ToString().StartsWith("RootComponent")) { rootIdx = i; break; }
            int lvlIdx = -1;
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i] is LevelExport) { lvlIdx = i; break; }
            if (rootIdx < 0 || fismcIdx < 0 || lvlIdx < 0)
                throw new InvalidOperationException("template cell missing root/FISMC/level export");

            foreach (var jt in Newtonsoft.Json.Linq.JArray.Parse(extraSpec))
            {
                var eo = (Newtonsoft.Json.Linq.JObject)jt!;
                var emats = new List<double[]>();
                foreach (var line in File.ReadLines((string)eo["instances"]!))
                {
                    if (string.IsNullOrWhiteSpace(line)) continue;
                    var o = Newtonsoft.Json.Linq.JObject.Parse(line);
                    double D(string k, double dflt = 0) => o[k]?.Value<double>() ?? dflt;
                    emats.Add(MakeInstanceMatrix(
                        D("X") - rx, D("Y") - ry, D("Z") - rz,
                        D("Pitch"), D("Yaw"), D("Roll"),
                        D("ScaleX", 1), D("ScaleY", 1), D("ScaleZ", 1)));
                }
                if (emats.Count == 0) continue;

                int nIfa = asset.Exports.Count + 1;
                int nRoot = nIfa + 1;
                int nFis = nIfa + 2;

                Export Dup(Export src, string newName, int outer)
                {
                    var ne2 = (NormalExport)src;
                    var d = new NormalExport
                    {
                        Data = ne2.Data.Select(p => (PropertyData)p.Clone()).ToList(),
                        ObjectGuid = ne2.ObjectGuid,
                        SerializationControl = ne2.SerializationControl,
                        Operation = ne2.Operation,
                        HasLeadingFourNullBytes = ne2.HasLeadingFourNullBytes,
                        Asset = asset,
                    };
                    EnsureName(asset, newName);
                    d.ObjectName = FName.FromString(asset, newName);
                    d.ClassIndex = new FPackageIndex(src.ClassIndex.Index);
                    d.SuperIndex = new FPackageIndex(src.SuperIndex.Index);
                    d.TemplateIndex = new FPackageIndex(src.TemplateIndex.Index);
                    d.OuterIndex = new FPackageIndex(outer);
                    d.ObjectFlags = src.ObjectFlags;
                    d.bNotAlwaysLoadedForEditorGame = src.bNotAlwaysLoadedForEditorGame;
                    d.IsInheritedInstance = src.IsInheritedInstance;
                    d.SerializationBeforeSerializationDependencies = src.SerializationBeforeSerializationDependencies.ToList();
                    d.CreateBeforeSerializationDependencies = src.CreateBeforeSerializationDependencies.ToList();
                    d.SerializationBeforeCreateDependencies = src.SerializationBeforeCreateDependencies.ToList();
                    d.CreateBeforeCreateDependencies = src.CreateBeforeCreateDependencies.ToList();
                    d.Extras = src.Extras != null ? (byte[])src.Extras.Clone() : null;
                    return d;
                }

                var ifaC  = Dup(asset.Exports[ifaIdx],   $"{ifaName}_{extraIfas + 1}", lvlIdx + 1);
                var rootC = Dup(asset.Exports[rootIdx],  "RootComponent0", nIfa);
                var fisC  = Dup(asset.Exports[fismcIdx], "FoliageInstancedStaticMeshComponent_0", nIfa);
                asset.Exports.Add(ifaC); asset.Exports.Add(rootC); asset.Exports.Add(fisC);

                // Rewire the clone's internal object references onto itself.
                foreach (var p in ((NormalExport)ifaC).Data)
                {
                    if (p is ObjectPropertyData rc && p.Name.ToString() == "RootComponent")
                        rc.Value = new FPackageIndex(nRoot);
                    if (p is ArrayPropertyData ap && p.Name.ToString() == "InstanceComponents"
                        && ap.Value != null)
                        foreach (var it in ap.Value)
                            if (it is ObjectPropertyData ic) ic.Value = new FPackageIndex(nFis);
                }
                foreach (var p in ((NormalExport)fisC).Data)
                    if (p is ObjectPropertyData ap2 && p.Name.ToString() == "AttachParent")
                        ap2.Value = new FPackageIndex(nRoot);

                RetargetStaticMeshImport(asset, fisC, (string?)eo["mesh"]);
                var eflags = new Dictionary<string, string>();
                foreach (var prop in eo.Properties()) eflags[prop.Name] = prop.Value.ToString();
                ApplyComponentSettings(fisC, eflags, "");
                fisC.Extras = BuildFoliageExtras(emats);

                if (asset.Exports[lvlIdx] is LevelExport lx)
                {
                    lx.Actors.Add(new FPackageIndex(nIfa));
                    lx.CreateBeforeSerializationDependencies.Add(new FPackageIndex(nIfa));
                }
                extraIfas++; extraInst += emats.Count;
            }
        }

        RepairFoliageRefs(asset);
        var bad = FoliageRefProblems(asset);
        if (bad.Count > 0) throw new InvalidOperationException($"unsafe references: {bad[0]}");
        asset.Write(outPath);
        if (!quiet)
            Console.WriteLine($"  {ifaName}: root=({rx},{ry},{rz}) instances={mats.Count + extraInst} "
                              + $"ifa={1 + extraIfas} -> {Path.GetFileName(outPath)}");
        return mats.Count + extraInst;
    }

    // The event-driven loader (every cooked build without IoStore) serializes an export as soon as what its preload
    // lists name exists, and while it does, a reference resolves to whatever Imp(i).XObject holds AT THAT MOMENT
    // (bForceSimpleIndexToObject): null, with no log line. A retargeted component still named only the template's
    // SM_tree_01, so once that tree was in memory the component could load before its own mesh: no mesh, so nothing
    // drawn and no body, until the cell loaded again (22 Nov 2026, the user fell through a seafloor tile).
    private static bool IsClass(UAsset a, Export e, string cls)
        => e.ClassIndex.IsImport() && e.ClassIndex.ToImport(a).ObjectName.ToString() == cls;

    private static IEnumerable<int> ObjectRefs(IEnumerable<PropertyData>? data)
    {
        if (data == null) yield break;
        foreach (var p in data)
        {
            if (p is ObjectPropertyData o) { if (o.Value != null && o.Value.Index != 0) yield return o.Value.Index; }
            else if (p is ArrayPropertyData a) { foreach (var i in ObjectRefs(a.Value)) yield return i; }
            else if (p is StructPropertyData s) { foreach (var i in ObjectRefs(s.Value)) yield return i; }
        }
    }

    private static IEnumerable<(int Num, NormalExport Ifa, List<int> Children, List<int> Comps)> FoliageActors(UAsset a)
    {
        var children = new Dictionary<int, List<int>>();
        var actors = new List<int>();
        for (int i = 0; i < a.Exports.Count; i++)
        {
            var e = a.Exports[i];
            if (IsClass(a, e, "InstancedFoliageActor")) actors.Add(i + 1);
            if (e.OuterIndex.Index <= 0) continue;
            if (!children.TryGetValue(e.OuterIndex.Index, out var list)) children[e.OuterIndex.Index] = list = new List<int>();
            list.Add(i + 1);
        }
        foreach (var n in actors)
        {
            if (a.Exports[n - 1] is not NormalExport ifa) continue;
            var kids = children.TryGetValue(n, out var k) ? k : new List<int>();
            yield return (n, ifa, kids, kids.Where(c => IsClass(a, a.Exports[c - 1], "FoliageInstancedStaticMeshComponent")).ToList());
        }
    }

    private static List<string> FoliageRefProblems(UAsset a)
    {
        var bad = new List<string>();
        foreach (var (num, ifa, kids, comps) in FoliageActors(a))
        {
            foreach (var c in kids)
                if (!a.Exports[c - 1].CreateBeforeCreateDependencies.Any(d => d.Index == num))
                    bad.Add($"export {c}: created without waiting for its actor {num}");
            foreach (var p in ifa.Data)
                if (p is ArrayPropertyData arr && p.Name.ToString() == "InstanceComponents"
                    && ObjectRefs(arr.Value).Any(x => !kids.Contains(x)))
                    bad.Add($"export {num}: InstanceComponents name another actor's component");
            foreach (var n in kids.Prepend(num))
            {
                if (a.Exports[n - 1] is not NormalExport ne) continue;
                var waits = ne.CreateBeforeSerializationDependencies.Concat(ne.SerializationBeforeSerializationDependencies)
                    .Concat(ne.CreateBeforeCreateDependencies).Concat(ne.SerializationBeforeCreateDependencies)
                    .Select(d => d.Index).ToHashSet();
                foreach (var i in ObjectRefs(ne.Data))
                    if (!waits.Contains(i))
                        bad.Add($"export {n}: no preload for {(i < 0 ? new FPackageIndex(i).ToImport(a).ObjectName.ToString() : "export " + i)}");
            }
        }
        return bad;
    }

    // Adds what is missing and removes nothing (the actors' Extras still name the template's component).
    private static void RepairFoliageRefs(UAsset a)
    {
        foreach (var (num, ifa, kids, comps) in FoliageActors(a))
        {
            foreach (var p in ifa.Data)
                if (p is ArrayPropertyData arr && p.Name.ToString() == "InstanceComponents" && arr.Value is { Length: > 0 })
                {
                    // Fresh elements: ArrayPropertyData.Clone is shallow, so every cloned actor shared the template's
                    // one element and all of them ended up naming the last component.
                    var elem = arr.Value[0];
                    arr.Value = comps.Select(c =>
                    {
                        var o = (ObjectPropertyData)elem.Clone();
                        o.Value = new FPackageIndex(c);
                        return (PropertyData)o;
                    }).ToArray();
                }
            foreach (var c in kids)
            {
                var list = a.Exports[c - 1].CreateBeforeCreateDependencies;
                if (!list.Any(d => d.Index == num)) list.Add(new FPackageIndex(num));
            }
            foreach (var n in kids.Prepend(num))
            {
                if (a.Exports[n - 1] is not NormalExport ne) continue;
                var list = ne.CreateBeforeSerializationDependencies;
                var waits = list.Concat(ne.SerializationBeforeSerializationDependencies)
                    .Concat(ne.CreateBeforeCreateDependencies).Concat(ne.SerializationBeforeCreateDependencies)
                    .Select(d => d.Index).ToHashSet();
                foreach (var i in ObjectRefs(ne.Data))
                    if (waits.Add(i)) list.Add(new FPackageIndex(i));
            }
        }
    }

    // foliage-refs --dir <_Generated_> --mappings M [--prefix MOD] [--out <dir>] [--fix 1]
    // Without --fix: exit 1 if a cell could load a component before what it points at. With it: repair the cells
    // (into --out, else in place). In place, files are replaced, never written through: they are hard links into
    // .foliage_cache.
    private static int FoliageRefs(string[] args)
    {
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        bool fix = f.TryGetValue("fix", out var fx) && fx == "1";
        string prefix = f.TryGetValue("prefix", out var pr) ? pr : "MOD";
        string? outDir = f.TryGetValue("out", out var od) ? od : null;
        if (outDir != null) Directory.CreateDirectory(outDir);
        int cells = 0, badCells = 0, problems = 0, failed = 0, repaired = 0, comps = 0, noMeshWait = 0;
        var floors = new HashSet<string>();
        foreach (var path in Directory.GetFiles(f["dir"], prefix + "*.umap").OrderBy(p => p, StringComparer.Ordinal))
        {
            try
            {
                var asset = new UAsset(path, EngineVer, mappings);
                var actors = FoliageActors(asset).ToList();
                if (actors.Count == 0) continue;
                cells++;
                foreach (var c in actors.SelectMany(x => x.Comps))
                {
                    if (asset.Exports[c - 1] is not NormalExport ne) continue;
                    comps++;
                    var mesh = ne.Data.OfType<ObjectPropertyData>().FirstOrDefault(p => p.Name.ToString() == "StaticMesh")?.Value;
                    if (mesh == null || mesh.Index == 0 || ne.CreateBeforeSerializationDependencies.Any(d => d.Index == mesh.Index)) continue;
                    noMeshWait++;
                    var name = mesh.IsImport() ? mesh.ToImport(asset).ObjectName.ToString() : "";
                    if (name.StartsWith("SM_SB_Floor_")) floors.Add(name);
                }
                var bad = FoliageRefProblems(asset);
                if (bad.Count == 0) continue;
                badCells++; problems += bad.Count;
                if (badCells <= 3) Console.WriteLine($"  {Path.GetFileName(path)}: {bad.Count} unsafe reference(s), e.g. {bad[0]}");
                if (!fix) continue;
                RepairFoliageRefs(asset);
                var left = FoliageRefProblems(asset);
                if (left.Count > 0) throw new InvalidOperationException($"still unsafe: {left[0]}");
                string final = outDir == null ? path : Path.Combine(outDir, Path.GetFileName(path));
                string tmpBase = Path.Combine(Path.GetDirectoryName(final)!, "_fix_" + Path.GetFileNameWithoutExtension(final));
                asset.Write(tmpBase + ".umap");
                foreach (var ext in new[] { ".uexp", ".umap" })
                    File.Move(tmpBase + ext, Path.ChangeExtension(final, ext), true);
                repaired++;
            }
            catch (Exception ex)
            {
                failed++;
                if (failed <= 5) Console.Error.WriteLine($"  {Path.GetFileName(path)}: {ex.Message}");
            }
        }
        Console.WriteLine($"  foliage-refs: {cells} cell(s), {comps} component(s); {noMeshWait} component(s) do not wait for their mesh "
                          + $"({floors.Count} floor tile(s)); {badCells} cell(s) unsafe ({problems} reference(s)); repaired {repaired}; failed {failed}");
        return failed > 0 || (!fix && badCells > 0) ? 1 : 0;
    }

    // Apply the component settings the EDITOR had for this mesh, exported by
    // ue.py into foliage_settings.json. Our cells are clones of a vanilla
    // foliage template, so any property not explicitly carried over keeps that
    // template's value — which is how every mesh ended up with the vanilla
    // tree's cull distances and BlockAll regardless of the user's FoliageType.
    private static void ApplyComponentSettings(Export fismc, Dictionary<string, string> f, string prefix)
    {
        if (f.TryGetValue(prefix + "collision", out var prof)) SetCollisionProfile(fismc, prof);
        SetIntProp(fismc, "InstanceStartCullDistance", f, prefix + "cull_start");
        SetIntProp(fismc, "InstanceEndCullDistance", f, prefix + "cull_end");
        if (f.TryGetValue(prefix + "materials", out var mats)) SetOverrideMaterials(fismc.Asset, fismc, mats);
        {   // cast_shadow "0" = no shadow (flat ground); absent = class default, also on an extra IFA cloned from a primary that had it
            var d = ((NormalExport)fismc).Data;
            d.RemoveAll(x => x.Name.ToString() == "CastShadow");
            if (f.TryGetValue(prefix + "cast_shadow", out var cs) && cs == "0")
            {
                EnsureName(fismc.Asset, "CastShadow");
                d.Add(new BoolPropertyData(FName.FromString(fismc.Asset, "CastShadow")) { Value = false });
            }
        }
        {   // water3 (25 Dec 2026): df_shadow "0" = bAffectDistanceFieldLighting false. A mesh culled before the distance-field
            // shadow range (300 m) kept casting DF shadows from the instances it no longer draws: the DF scene holds every
            // instance whatever its cull distance (UE 5.5 reads InstanceDrawDistance only in Nanite/GPU-scene culling).
            var d = ((NormalExport)fismc).Data;
            d.RemoveAll(x => x.Name.ToString() == "bAffectDistanceFieldLighting");
            if (f.TryGetValue(prefix + "df_shadow", out var ds) && ds == "0")
            {
                EnsureName(fismc.Asset, "bAffectDistanceFieldLighting");
                d.Add(new BoolPropertyData(FName.FromString(fismc.Asset, "bAffectDistanceFieldLighting")) { Value = false });
            }
        }
        // A collision-only copy: blocks, never draws. Its visible twin lives in a
        // longer-range cell with NoCollision, so physics bodies exist only near players.
        if (f.TryGetValue(prefix + "hidden", out var hid) && hid == "1")
        {
            var data = ((NormalExport)fismc).Data;
            foreach (var (pn, pv) in new[] { ("bVisible", false), ("bHiddenInGame", true), ("CastShadow", false) })
            {
                EnsureName(fismc.Asset, pn);
                data.RemoveAll(x => x.Name.ToString() == pn);
                data.Add(new BoolPropertyData(FName.FromString(fismc.Asset, pn)) { Value = pv });
            }
        }
    }

    // Set a FISMC's OverrideMaterials. The winter/season look is applied as a
    // per-component material override in the editor, NOT baked into the mesh
    // (the tree meshes still reference MI_Leaf_01_Summer_01). Our cells clone
    // a vanilla template that has no OverrideMaterials at all, so without
    // this the game falls back to the mesh's own material and the whole map
    // renders in the wrong season.
    private static void SetOverrideMaterials(UAsset asset, Export fismc, string? spec)
    {
        if (string.IsNullOrWhiteSpace(spec)) return;
        var mats = Newtonsoft.Json.Linq.JArray.Parse(spec);
        if (mats.Count == 0) return;

        var items = new List<PropertyData>();
        foreach (var m in mats)
        {
            var o = m as Newtonsoft.Json.Linq.JObject;
            string? path = (string?)o?["path"];
            if (string.IsNullOrWhiteSpace(path))
            {
                // A null slot means "use the mesh's own material" — must be
                // kept so later slots keep their index.
                items.Add(new ObjectPropertyData(FName.FromString(asset, "OverrideMaterials"))
                { Value = new FPackageIndex(0) });
                continue;
            }
            string cls = (string?)o?["class"] ?? "MaterialInstanceConstant";
            int lastSlash = path.LastIndexOf('/');
            int dot = path.IndexOf('.', lastSlash < 0 ? 0 : lastSlash);
            string pkgPath = dot >= 0 ? path.Substring(0, dot) : path;
            string matName = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1);
            int pkg = FindOrAddImport(asset, pkgPath, 0, "/Script/CoreUObject", "Package");
            int mi = FindOrAddImport(asset, matName, pkg, "/Script/Engine", cls);
            items.Add(new ObjectPropertyData(FName.FromString(asset, "OverrideMaterials"))
            { Value = new FPackageIndex(mi) });
        }

        var ne = (NormalExport)fismc;
        EnsureName(asset, "OverrideMaterials");
        EnsureName(asset, "ObjectProperty");
        var arr = new ArrayPropertyData(FName.FromString(asset, "OverrideMaterials"))
        {
            ArrayType = FName.FromString(asset, "ObjectProperty"),
            Value = items.ToArray(),
        };
        for (int i = 0; i < ne.Data.Count; i++)
            if (ne.Data[i].Name.ToString() == "OverrideMaterials") { ne.Data[i] = arr; return; }
        ne.Data.Add(arr);
    }

    private static void SetIntProp(Export e, string propName, Dictionary<string, string> f, string key)
    {
        if (!f.TryGetValue(key, out var raw) || string.IsNullOrWhiteSpace(raw)) return;
        if (!int.TryParse(raw, out var v)) return;
        foreach (var p in ((NormalExport)e).Data)
            if (p is IntPropertyData ip && p.Name.ToString() == propName)
                ip.Value = v;
    }

    // Set one FISMC's collision profile (BodyInstance.CollisionProfileName).
    //
    // The template we clone is vanilla TREE foliage, so every component we
    // generate inherits BlockAll — grass included. Whether that actually
    // blocks depends on the cooked mesh having collision geometry, which is
    // why making grass drive-through used to need a mesh re-cook. Setting
    // NoCollision here decides it at the component instead, per mesh type,
    // with no re-cook: trees stay solid, ground cover doesn't.
    private static void SetCollisionProfile(Export fismc, string? profile)
    {
        if (string.IsNullOrWhiteSpace(profile)) return;
        foreach (var p in ((NormalExport)fismc).Data)
        {
            if (p is not StructPropertyData sp || p.Name.ToString() != "BodyInstance") continue;
            foreach (var inner in sp.Value)
                if (inner is NamePropertyData np && inner.Name.ToString() == "CollisionProfileName")
                    np.Value = FName.FromString(fismc.Asset, profile);
        }
    }

    // Point one FISMC's StaticMesh at `meshPath` by adding (or reusing) the
    // import pair for it. Per-component, so sibling FISMCs keep their own mesh.
    private static void RetargetStaticMeshImport(UAsset asset, Export fismc, string? meshPath)
    {
        if (string.IsNullOrWhiteSpace(meshPath)) return;
        int lastSlash = meshPath.LastIndexOf('/');
        int dot = meshPath.IndexOf('.', lastSlash < 0 ? 0 : lastSlash);
        string pkgPath = dot >= 0 ? meshPath.Substring(0, dot) : meshPath;
        string meshName = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1);
        int pkg = FindOrAddImport(asset, pkgPath, 0, "/Script/CoreUObject", "Package");
        int mesh = FindOrAddImport(asset, meshName, pkg, "/Script/Engine", "StaticMesh");
        foreach (var p in ((NormalExport)fismc).Data)
            if (p is ObjectPropertyData op && p.Name.ToString() == "StaticMesh")
                op.Value = new FPackageIndex(mesh);
    }

    // Rewrite every FISMC in a cell through our codec (validates the codec:
    // same instances, our buffer). --zlift N raises every instance so the
    // effect is visible in-game (proves our buffer is what's rendering).
    private static int ReencodeFoliage(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        double zlift = f.TryGetValue("zlift", out var zl) ? double.Parse(zl) : 0;
        // --gridcount N: REPLACE each FISMC's instances with an ~NxN-ish grid
        // centered on its existing instances' centroid (world coords), spacing
        // --gspacing. Tests variable-N codec generation + render in-game.
        int gridCount = f.TryGetValue("gridcount", out var gc) ? int.Parse(gc) : 0;
        double gspacing = f.TryGetValue("gspacing", out var gs) ? double.Parse(gs) : 200;
        // --noop: load + write the cell UNCHANGED, to test whether
        // UAssetAPI's cell write is game-faithful (isolates write path from
        // the codec). If vanilla foliage in a no-op cell disappears, the cell
        // write itself is the problem (LevelExport.Write WP incompleteness).
        bool noop = f.ContainsKey("noop");
        if (noop)
        {
            asset.Write(f["output"]);
            Console.WriteLine($"no-op round-trip -> {Path.GetFileName(f["output"])}");
            return 0;
        }
        int comps = 0; long total = 0;
        double wcx = 0, wcy = 0, wcz = 0; long wc = 0;
        var fismcIdx = new HashSet<int>();
        for (int ei = 0; ei < asset.Exports.Count; ei++)
        {
            var e = asset.Exports[ei];
            if (!e.ObjectName.ToString().StartsWith("FoliageInstancedStaticMeshComponent")) continue;
            if (e.Extras == null || e.Extras.Length == 0) continue;
            // TranslatedInstanceSpaceOrigin — instances are stored relative to it.
            double ox = 0, oy = 0, oz = 0;
            if (e is NormalExport ne)
                foreach (var p in ne.Data)
                    if (p.Name.ToString() == "TranslatedInstanceSpaceOrigin" && p is StructPropertyData sp
                        && sp.Value.Count > 0 && sp.Value[0] is VectorPropertyData vp)
                    { ox = vp.Value.X; oy = vp.Value.Y; oz = vp.Value.Z; }
            var mats = ReadInstanceMatrices(e.Extras);
            foreach (var m in mats) { wcx += m[12] + ox; wcy += m[13] + oy; wcz += m[14] + oz; wc++; }
            if (gridCount > 0 && mats.Count > 0)
            {
                // grid center: explicit --gx/--gy/--gz, else centroid of existing
                double cx, cy, cz;
                if (f.ContainsKey("gx"))
                {
                    var inv = System.Globalization.CultureInfo.InvariantCulture;
                    cx = double.Parse(f["gx"], inv); cy = double.Parse(f["gy"], inv); cz = double.Parse(f["gz"], inv);
                }
                else
                {
                    cx = 0; cy = 0; cz = 0;
                    foreach (var m in mats) { cx += m[12]; cy += m[13]; cz += m[14]; }
                    cx /= mats.Count; cy /= mats.Count; cz /= mats.Count;
                }
                cz += zlift;
                int gzlayers = f.TryGetValue("zlayers", out var zlv2) ? int.Parse(zlv2) : 1;
                double gzstep = f.TryGetValue("zstep", out var zsv2) ? double.Parse(zsv2, System.Globalization.CultureInfo.InvariantCulture) : 2000;
                int side = (int)Math.Ceiling(Math.Sqrt(gridCount));
                var grid = new List<double[]>();
                for (int gl = 0; gl < gzlayers; gl++)
                    for (int gi = 0; gi < side; gi++)
                        for (int gj = 0; gj < side; gj++)
                        {
                            if (gi * side + gj >= gridCount) break;
                            var m = new double[16] { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
                            m[12] = cx + (gi - side / 2.0) * gspacing;
                            m[13] = cy + (gj - side / 2.0) * gspacing;
                            m[14] = cz + gl * gzstep;
                            grid.Add(m);
                        }
                mats = grid;
            }
            else if (zlift != 0) foreach (var m in mats) m[14] += zlift;
            e.Extras = BuildFoliageExtras(mats);
            fismcIdx.Add(ei);
            comps++; total += mats.Count;
        }
        if (comps == 0) { Console.WriteLine("no foliage components"); return 0; }

        // --rawlevel: raw-preserve EVERY export except the modified FISMCs from
        // the source file's original bytes. UAssetAPI re-serialization of WP
        // cell content (level + complex BP/ChildActor exports) corrupts it and
        // the cell won't stream; verbatim bytes are safe. Only the FISMCs (whose
        // properties+Extras round-trip faithfully) get re-serialized.
        if (f.ContainsKey("rawlevel"))
            ConvertCellExportsToRawExcept(asset, f["cell"], fismcIdx);
        asset.Write(f["output"]);
        if (wc > 0)
            Console.WriteLine($"reencoded {comps} FISMC, {total} inst, worldCenter=({wcx/wc:F0},{wcy/wc:F0},{wcz/wc:F0}) -> {Path.GetFileName(f["output"])}");
        else
            Console.WriteLine($"reencoded {comps} FISMC (0 inst) -> {Path.GetFileName(f["output"])}");
        return 0;
    }

    // ----------------------------------------------------------------------
    // INJECT-FOLIAGE-PROBE: clone a vanilla InstancedFoliageActor + its
    // RootComponent + FISMC from a foliage cell into the persistent level of
    // the main map, swap the mesh, and rewrite the FISMC instance buffer to a
    // grid of `count` instances at (x,y,z). Cloned NormalExports are
    // pre-serialized to RawExport (NormalExport in the RawExport main map
    // crashes). Tests whether a persistent-level HISM renders at all.
    //   --main --output --mappings --source-cell --source-actor
    //   --mesh </Game/.../SM_X.SM_X> --count N --x --y --z [--spacing]
    // ----------------------------------------------------------------------
    private static int InjectFoliageProbe(string[] args)
    {
        var inv = System.Globalization.CultureInfo.InvariantCulture;
        var f = ParseFlags(args);
        var mappings = LoadMappings(f["mappings"]);
        var dst = new UAsset(f["main"], EngineVer, mappings);
        var src = new UAsset(f["source-cell"], EngineVer, mappings);
        string srcActorName = f.TryGetValue("source-actor", out var sa) ? sa : "InstancedFoliageActor";
        string meshPath = f["mesh"];
        int count = f.TryGetValue("count", out var cc) ? int.Parse(cc) : 1000;
        double gx = double.Parse(f["x"], inv), gy = double.Parse(f["y"], inv), gz = double.Parse(f["z"], inv);
        double sp = f.TryGetValue("spacing", out var ss) ? double.Parse(ss, inv) : 200;

        // resolve mesh import (pkg path + export name), like inject-static
        int lastSlash = meshPath.LastIndexOf('/');
        int dot = meshPath.IndexOf('.', lastSlash < 0 ? 0 : lastSlash);
        string pkgPath = dot >= 0 ? meshPath.Substring(0, dot) : meshPath;
        string exportName = pkgPath.Substring(pkgPath.LastIndexOf('/') + 1);

        int srcIdx = -1;
        for (int i = 0; i < src.Exports.Count; i++)
            if (src.Exports[i].ObjectName.ToString().Contains(srcActorName)) { srcIdx = i; break; }
        if (srcIdx < 0) throw new InvalidOperationException($"No actor matching '{srcActorName}' in source cell");
        int srcActorNum = srcIdx + 1;
        var srcActor = src.Exports[srcIdx];
        var srcChildren = new List<int>();
        for (int i = 0; i < src.Exports.Count; i++)
            if (src.Exports[i].OuterIndex.Index == srcActorNum) srcChildren.Add(i);
        Console.WriteLine($"source IFA #{srcActorNum} {srcActor.ObjectName}, children={srcChildren.Count}");

        int dstLevelIdx = -1;
        for (int i = 0; i < dst.Exports.Count; i++)
            if (dst.Exports[i] is LevelExport) { dstLevelIdx = i; break; }
        if (dstLevelIdx < 0)
            for (int i = 0; i < dst.Exports.Count; i++)
                if (dst.Exports[i].ObjectName.ToString() == "PersistentLevel") { dstLevelIdx = i; break; }
        if (dstLevelIdx < 0) throw new InvalidOperationException("No PersistentLevel in main map");
        int dstLevelNum = dstLevelIdx + 1;

        var importRemap = new Dictionary<int, int>();
        int RemapImport(int srcImp)
        {
            int z = -srcImp - 1;
            if (importRemap.TryGetValue(z, out var a)) return a;
            var si = src.Imports[z];
            int outer = si.OuterIndex.Index;
            int mappedOuter = outer < 0 ? RemapImport(outer) : 0;
            string on = si.ObjectName.ToString(), cn = si.ClassName.ToString(), cp = si.ClassPackage.ToString();
            int di = 0; bool found = false;
            for (int i = 0; i < dst.Imports.Count; i++)
            {
                var d = dst.Imports[i];
                if (d.ObjectName.ToString() == on && d.ClassName.ToString() == cn && d.OuterIndex.Index == mappedOuter)
                { di = -(i + 1); found = true; break; }
            }
            if (!found)
            {
                EnsureName(dst, on); EnsureName(dst, cn); EnsureName(dst, cp);
                dst.Imports.Add(SplitImport(cp, cn, new FPackageIndex(mappedOuter), on, si.bImportOptional, dst));
                di = -dst.Imports.Count;
            }
            importRemap[z] = di;
            return di;
        }

        int newActorNum = dst.Exports.Count + 1;
        int[] newChildNums = srcChildren.Select((_, i) => newActorNum + 1 + i).ToArray();
        int RemapIndex(int s)
        {
            if (s == 0) return 0;
            if (s > 0)
            {
                if (s == srcActorNum) return newActorNum;
                int pos = srcChildren.IndexOf(s - 1);
                if (pos >= 0) return newChildNums[pos];
                if (s - 1 < src.Exports.Count && src.Exports[s - 1] is LevelExport) return dstLevelNum;
                return 0;
            }
            return RemapImport(s);
        }
        Export DeepClone(Export e)
        {
            Export d = e is NormalExport ne
                ? new NormalExport { Data = ne.Data.Select(p => (PropertyData)p.Clone()).ToList(), ObjectGuid = ne.ObjectGuid, SerializationControl = ne.SerializationControl, Operation = ne.Operation, HasLeadingFourNullBytes = ne.HasLeadingFourNullBytes }
                : new RawExport { Data = ((RawExport)e).Data != null ? (byte[])((RawExport)e).Data.Clone() : Array.Empty<byte>() };
            d.Asset = dst;
            EnsureName(dst, e.ObjectName.ToString());
            d.ObjectName = FName.FromString(dst, e.ObjectName.ToString());
            d.ClassIndex = new FPackageIndex(RemapIndex(e.ClassIndex.Index));
            d.SuperIndex = new FPackageIndex(RemapIndex(e.SuperIndex.Index));
            d.TemplateIndex = new FPackageIndex(RemapIndex(e.TemplateIndex.Index));
            d.OuterIndex = new FPackageIndex(RemapIndex(e.OuterIndex.Index));
            d.ObjectFlags = e.ObjectFlags;
            d.bNotAlwaysLoadedForEditorGame = e.bNotAlwaysLoadedForEditorGame;
            d.IsInheritedInstance = e.IsInheritedInstance;
            d.SerializationBeforeSerializationDependencies = e.SerializationBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.CreateBeforeSerializationDependencies = e.CreateBeforeSerializationDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.SerializationBeforeCreateDependencies = e.SerializationBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.CreateBeforeCreateDependencies = e.CreateBeforeCreateDependencies.Select(x => new FPackageIndex(RemapIndex(x.Index))).ToList();
            d.Extras = e.Extras != null ? (byte[])e.Extras.Clone() : null;
            return d;
        }

        var newActor = DeepClone(srcActor);
        newActor.OuterIndex = new FPackageIndex(dstLevelNum);
        string label = $"{srcActor.ObjectName}_FOL";
        int suf = 0; string fl = label;
        while (dst.Exports.Any(e => e.ObjectName.ToString() == fl)) fl = $"{label}_{++suf}";
        EnsureName(dst, fl); newActor.ObjectName = FName.FromString(dst, fl);
        dst.Exports.Add(newActor);
        foreach (var ci in srcChildren)
        {
            var ccx = DeepClone(src.Exports[ci]);
            ccx.OuterIndex = new FPackageIndex(newActorNum);
            dst.Exports.Add(ccx);
        }

        void RemapPropRefs(PropertyData p)
        {
            if (p is ObjectPropertyData op && op.Value != null) op.Value = new FPackageIndex(RemapIndex(op.Value.Index));
            else if (p is ArrayPropertyData ap && ap.Value != null) foreach (var x in ap.Value) RemapPropRefs(x);
            else if (p is StructPropertyData sp2 && sp2.Value != null) foreach (var x in sp2.Value) RemapPropRefs(x);
        }
        if (newActor is NormalExport na) foreach (var p in na.Data) RemapPropRefs(p);
        foreach (var n in newChildNums)
            if (dst.Exports[n - 1] is NormalExport nc) foreach (var p in nc.Data) RemapPropRefs(p);

        // mesh import + grid
        int meshPkg = FindOrAddImport(dst, pkgPath, 0, "/Script/CoreUObject", "Package");
        int meshImp = FindOrAddImport(dst, exportName, meshPkg, "/Script/Engine", "StaticMesh");
        // Optional Z-layering: repeat the X-Y grid at `zlayers` heights (step
        // `zstep`) starting at gz. Lets a probe span unknown terrain height so
        // it's visible regardless of where the ground is.
        int zlayers = f.TryGetValue("zlayers", out var zlv) ? int.Parse(zlv) : 1;
        double zstep = f.TryGetValue("zstep", out var zsv) ? double.Parse(zsv, inv) : 2000;
        var mats = new List<double[]>();
        int side = (int)Math.Ceiling(Math.Sqrt(count));
        for (int L = 0; L < zlayers; L++)
            for (int gi = 0; gi < side; gi++)
                for (int gj = 0; gj < side; gj++)
                {
                    if (gi * side + gj >= count) break;
                    var m = new double[16] { 1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1 };
                    m[12] = gx + (gi - side / 2.0) * sp;
                    m[13] = gy + (gj - side / 2.0) * sp;
                    m[14] = gz + L * zstep;
                    mats.Add(m);
                }

        int fismc = 0;
        foreach (var n in newChildNums)
        {
            var e = dst.Exports[n - 1];
            if (!e.ObjectName.ToString().StartsWith("FoliageInstancedStaticMeshComponent")) continue;
            if (e is NormalExport fc)
            {
                foreach (var p in fc.Data)
                {
                    if (p.Name.ToString() == "StaticMesh" && p is ObjectPropertyData op) op.Value = new FPackageIndex(meshImp);
                    if (p.Name.ToString() == "TranslatedInstanceSpaceOrigin" && p is StructPropertyData spd && spd.Value.Count > 0 && spd.Value[0] is VectorPropertyData vp) vp.Value = new FVector(gx, gy, gz);
                }
                fc.Extras = BuildFoliageExtras(mats);
                fismc++;
            }
        }
        if (fismc == 0) { Console.Error.WriteLine("no FISMC child found in source"); return 1; }

        // regenerate IFA GUID in Extras (count + strlen + name + GUID + pad)
        if (newActor.Extras != null && newActor.Extras.Length >= 44)
        {
            int cnt = BitConverter.ToInt32(newActor.Extras, 0);
            int strlen = BitConverter.ToInt32(newActor.Extras, 4);
            if (cnt == 1 && strlen > 0 && 8 + strlen + 16 <= newActor.Extras.Length)
                Guid.NewGuid().ToByteArray().CopyTo(newActor.Extras, 8 + strlen);
        }

        ConvertTrailingNormalExportsToRaw(dst, 1 + srcChildren.Count);

        if (dst.Exports[dstLevelIdx] is LevelExport lvl)
        {
            lvl.Actors.Add(new FPackageIndex(newActorNum));
            lvl.CreateBeforeSerializationDependencies.Add(new FPackageIndex(newActorNum));
        }

        var outDir = Path.GetDirectoryName(f["output"]);
        if (!string.IsNullOrEmpty(outDir)) Directory.CreateDirectory(outDir);
        dst.Write(f["output"]);
        Console.WriteLine($"foliage probe: IFA #{newActorNum} ({fl}), {mats.Count} instances of {exportName} at ({gx},{gy},{gz}) -> {Path.GetFileName(f["output"])}");
        return 0;
    }

    // Replace EVERY export except those in keepIdx with a RawExport holding its
    // ORIGINAL serialized bytes (read from the source file). asset.Write then
    // only re-serializes the kept exports (the modified FISMCs), leaving the
    // level, IFA, ChildActors, materials, etc. byte-perfect — UAssetAPI's
    // re-serialization of UE5.5 WP cell content (level + complex BP actors)
    // corrupts them, which breaks cell streaming. Verbatim is safe.
    private static void ConvertCellExportsToRawExcept(UAsset asset, string cellPath, HashSet<int> keepIdx)
    {
        string uexp = Path.ChangeExtension(cellPath, ".uexp");
        byte[] umapB = File.ReadAllBytes(cellPath);
        byte[] uexpB = File.Exists(uexp) ? File.ReadAllBytes(uexp) : Array.Empty<byte>();
        int converted = 0;
        for (int i = 0; i < asset.Exports.Count; i++)
        {
            if (keepIdx.Contains(i)) continue;
            var e = asset.Exports[i];
            if (e is RawExport) continue;
            long off = e.SerialOffset, sz = e.SerialSize;
            if (sz <= 0) continue;
            var body = new byte[sz];
            if (off >= umapB.Length) Array.Copy(uexpB, off - umapB.Length, body, 0, (int)sz);
            else Array.Copy(umapB, off, body, 0, (int)sz);
            var raw = new RawExport { Data = body, Asset = asset };
            CopyExportHeader(from: e, to: raw);
            raw.Extras = Array.Empty<byte>();
            asset.Exports[i] = raw;
            converted++;
        }
        Console.WriteLine($"  raw-preserved {converted} export(s); re-serialized only {keepIdx.Count} FISMC(s)");
    }

    // Dump a named export's raw Extras (and key props) for instance-buffer
    // reverse-engineering. --cell <umap> --name <export> --out <file> --mappings <usmap>
    private static int DumpExtras(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["cell"], EngineVer, LoadMappings(f["mappings"]));
        var name = f["name"];
        foreach (var e in asset.Exports)
        {
            if (e.ObjectName.ToString() != name) continue;
            var ex = e.Extras ?? Array.Empty<byte>();
            File.WriteAllBytes(f["out"], ex);
            int meshRef = 0;
            if (e is NormalExport ne)
                foreach (var p in ne.Data)
                    if (p.Name.ToString() == "StaticMesh" && p is ObjectPropertyData op)
                        meshRef = op.Value?.Index ?? 0;
            Console.WriteLine($"{name}: Extras={ex.Length} bytes, StaticMesh={meshRef} -> {f["out"]}");
            return 0;
        }
        Console.Error.WriteLine($"export '{name}' not found");
        return 1;
    }

    // The LocalFogVolume actor + component pairs, shared by inject-static and add-fog-volumes (20 Dec 2026).
    private static int InjectFogVolumes(UAsset asset, int levelNum, JArray fogArr, List<int> newActorNums)
    {
        int nFog = 0;
        int fogPkg   = FindOrAddImport(asset, "/Script/Engine", 0, "/Script/CoreUObject", "Package");
        int fogCls   = FindOrAddImport(asset, "LocalFogVolume", fogPkg, "/Script/CoreUObject", "Class");
        int fogCompC = FindOrAddImport(asset, "LocalFogVolumeComponent", fogPkg, "/Script/CoreUObject", "Class");
        // ARCHETYPES. Every real actor in Jeju points TemplateIndex at its
        // CDO and its component at the CDO's subobject -- ExponentialHeightFog_1
        // is TemplateIndex=-1729 (Default__ExponentialHeightFog) with
        // HeightFogComponent0 at -1730. The first cut of this left both at 0,
        // so UE had no archetype to construct from and the actor did nothing.
        // That, not r.SupportLocalFogVolumes, is why the 12 Aug attempt was
        // invisible and got deleted.
        int fogDflt  = FindOrAddImport(asset, "Default__LocalFogVolume", fogPkg, "/Script/Engine", "LocalFogVolume");
        int fogCompT = FindOrAddImport(asset, "LocalFogVolumeComponent", fogDflt, "/Script/Engine", "LocalFogVolumeComponent");
        foreach (var tok in fogArr)
        {
            if (tok is not JObject e) continue;
            double x = (double?)e["X"] ?? 0, y = (double?)e["Y"] ?? 0, z = (double?)e["Z"] ?? 0;
            double pitch = (double?)e["Pitch"] ?? 0, yaw = (double?)e["Yaw"] ?? 0, roll = (double?)e["Roll"] ?? 0;
            double sx = (double?)e["ScaleX"] ?? 1, sy = (double?)e["ScaleY"] ?? 1, sz = (double?)e["ScaleZ"] ?? 1;
            string label = (string?)e["name"] ?? $"LocalFogVolume_{nFog}";

            int actorNum = asset.Exports.Count + 1;
            int compNum  = asset.Exports.Count + 2;

            EnsureName(asset, "LocalFogVolumeVolume");
            EnsureName(asset, "RootComponent");
            var actorEx = new NormalExport(asset, Array.Empty<byte>())
            {
                ObjectName = FName.FromString(asset, label),
                OuterIndex = new FPackageIndex(levelNum),
                ClassIndex = new FPackageIndex(fogCls),
                TemplateIndex = new FPackageIndex(fogDflt),
                SuperIndex = new FPackageIndex(0),
                ObjectFlags = EObjectFlags.RF_Transactional,
                Data = new List<PropertyData>(),
                // Every actor export in a cooked level carries trailing
                // metadata -- count, label, FGuid, padding. A real cooked
                // LocalFogVolume_0 has 55 bytes of it; ours had none, so the
                // loader read the following export's bytes as this one's
                // metadata. MakeActorExtras emits exactly that layout.
                Extras = MakeActorExtras(label),
                bNotAlwaysLoadedForEditorGame = true,
            };
            actorEx.Data.Add(new ObjectPropertyData(FName.FromString(asset, "LocalFogVolumeVolume"))
                { Value = new FPackageIndex(compNum) });
            actorEx.Data.Add(new ObjectPropertyData(FName.FromString(asset, "RootComponent"))
                { Value = new FPackageIndex(compNum) });
            actorEx.CreateBeforeSerializationDependencies.Add(new FPackageIndex(compNum));
            actorEx.CreateBeforeCreateDependencies.Add(new FPackageIndex(levelNum));
            // Reference actor reports SBCD=3: its class, its CDO, and the
            // component class it instantiates.
            actorEx.SerializationBeforeCreateDependencies.Add(new FPackageIndex(fogCls));
            actorEx.SerializationBeforeCreateDependencies.Add(new FPackageIndex(fogDflt));
            actorEx.SerializationBeforeCreateDependencies.Add(new FPackageIndex(fogCompC));
            asset.Exports.Add(actorEx);

            var compEx = new NormalExport(asset, Array.Empty<byte>())
            {
                ObjectName = FName.FromString(asset, "LocalFogVolumeComponent"),
                OuterIndex = new FPackageIndex(actorNum),
                ClassIndex = new FPackageIndex(fogCompC),
                TemplateIndex = new FPackageIndex(fogCompT),
                SuperIndex = new FPackageIndex(0),
                ObjectFlags = EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject,
                // The real HeightFogComponent0 reports IsInherited=True: it is
                // the class's own subobject, not a fresh object of ours.
                IsInheritedInstance = true,
                Data = new List<PropertyData>(),
                // Reference component carries 4 zero bytes here, not zero
                // bytes. Same reason as the actor's blob.
                Extras = new byte[4],
                bNotAlwaysLoadedForEditorGame = true,
            };
            void F(string n, double? v, double dflt)
            {
                EnsureName(asset, n);
                compEx.Data.Add(new FloatPropertyData(FName.FromString(asset, n))
                    { Value = (float)(v ?? dflt) });
            }
            F("RadialFogExtinction", (double?)e["RadialFogExtinction"], 1.0);
            F("HeightFogExtinction", (double?)e["HeightFogExtinction"], 1.0);
            F("HeightFogFalloff",    (double?)e["HeightFogFalloff"], 1.0);
            F("HeightFogOffset",     (double?)e["HeightFogOffset"], 0.0);
            F("FogPhaseG",           (double?)e["FogPhaseG"], 0.0);
            // Colours. ue.py exports FogAlbedo and FogEmissive as [r,g,b,a]
            // and the injector used to drop them, so a fog tinted in the
            // editor arrived white. The reference component writes
            // FogEmissive as a LinearColor struct, same shape as the Vector
            // properties above.
            void C(string n, JToken? tok)
            {
                if (tok is not JArray arr || arr.Count < 3) return;
                EnsureName(asset, n);
                EnsureName(asset, "LinearColor");
                compEx.Data.Add(new StructPropertyData(FName.FromString(asset, n),
                                                       FName.FromString(asset, "LinearColor"))
                {
                    Value = new List<PropertyData> {
                        new LinearColorPropertyData(FName.FromString(asset, n))
                        {
                            Value = new FLinearColor(
                                (float)arr[0], (float)arr[1], (float)arr[2],
                                arr.Count > 3 ? (float)arr[3] : 1.0f)
                        } }
                });
            }
            C("FogAlbedo",   e["FogAlbedo"]);
            C("FogEmissive", e["FogEmissive"]);

            int prio = (int?)e["FogSortPriority"] ?? 0;
            if (prio != 0)
            {
                EnsureName(asset, "FogSortPriority");
                compEx.Data.Add(new IntPropertyData(FName.FromString(asset, "FogSortPriority")) { Value = prio });
            }
            AddTransform(asset, compEx, x, y, z, pitch, yaw, roll, sx, sy, sz);
            compEx.CreateBeforeCreateDependencies.Add(new FPackageIndex(actorNum));
            compEx.SerializationBeforeCreateDependencies.Add(new FPackageIndex(fogCompC));
            compEx.SerializationBeforeCreateDependencies.Add(new FPackageIndex(fogCompT));
            asset.Exports.Add(compEx);

            newActorNums.Add(actorNum);
            nFog++;
            Console.WriteLine($"  fog '{label}' at ({x:F0},{y:F0},{z:F0}) scale {sx:F1} "
                              + $"radial={(double?)e["RadialFogExtinction"] ?? 1.0}");
        }
        return nFog;
    }

    // ADD-FOG-VOLUMES (20 Dec 2026): ship a fog change without a full build. Loads a BUILT map, adds the
    // LocalFogVolumes of --json (comma list, editor coords + --offset x:y:z, as import_meshes does) that it does not
    // carry yet, sets FogAlbedo on the ones it does, patches the PersistentLevel actor list like inject-static.
    private static int AddFogVolumes(string[] args)
    {
        var f = ParseFlags(args);
        if (f.Keys.FirstOrDefault(k => k.Contains('=')) is string bad)
            throw new ArgumentException($"--{bad}: write '--flag value', not '--flag=value'");   // an =-form --offset was silently 0
        var mainPath = f["cell"];
        var asset = new UAsset(mainPath, EngineVer, LoadMappings(f["mappings"]));
        var off = f.GetValueOrDefault("offset", "0:0:0").Split(':').Select(v => double.Parse(v, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
        var want = new JArray();
        foreach (var path in f["json"].Split(',', StringSplitOptions.RemoveEmptyEntries))
            foreach (var t in JArray.Parse(File.ReadAllText(path)))
            {
                var e = (JObject)t;
                e["X"] = (double)e["X"]! + off[0]; e["Y"] = (double)e["Y"]! + off[1]; e["Z"] = (double)e["Z"]! + off[2];
                want.Add(e);
            }
        int levelNum = 1 + asset.Exports.FindIndex(x => x is LevelExport || x.ObjectName.ToString() == "PersistentLevel");
        if (levelNum == 0) throw new InvalidOperationException("No PersistentLevel found");
        var have = new Dictionary<string, NormalExport>();       // actor name -> its component
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is NormalExport c && c.GetExportClassType()?.Value?.Value == "LocalFogVolumeComponent" && c.OuterIndex.IsExport())
                have[c.OuterIndex.ToExport(asset).ObjectName.ToString()] = c;
        var add = new JArray(want.Where(e => !have.ContainsKey((string)e["name"]!)));
        foreach (var e in want)
            if (have.TryGetValue((string)e["name"]!, out var comp) && e["FogAlbedo"] is JArray col
                && comp.Data.OfType<StructPropertyData>().FirstOrDefault(d => d.Name.ToString() == "FogAlbedo")?.Value?.FirstOrDefault() is LinearColorPropertyData lc)
            {
                lc.Value = new FLinearColor((float)col[0], (float)col[1], (float)col[2], col.Count > 3 ? (float)col[3] : 1f);
                Console.WriteLine($"  {e["name"]}: FogAlbedo set");
            }
        var newActorNums = new List<int>();
        int n = add.Count > 0 ? InjectFogVolumes(asset, levelNum, add, newActorNums) : 0;
        PatchLevelExportAsRaw(asset, mainPath, newActorNums);
        Console.WriteLine($"Added {n} fog volume(s), {have.Count} already present; writing {f["output"]}");
        asset.Write(f["output"]);
        return 0;
    }

    private static int InjectStatic(string[] args)
    {
        var f = ParseFlags(args);
        var mainPath = f["main"];
        var outPath  = f["output"];
        var mappings = LoadMappings(f["mappings"]);
        // --roundtrip: load + write the vanilla map with ZERO injection, to
        // test whether UAssetAPI's read/write of this UE5.5 WP map is itself
        // game-faithful (isolates the write path from the injected actors).
        bool roundtrip = f.ContainsKey("roundtrip");
        if (f.TryGetValue("stable-guids", out var sg))
            StableGuidSeed = string.IsNullOrEmpty(sg) || sg == "true" ? Path.GetFileNameWithoutExtension(outPath) : sg;
        var config = roundtrip && !f.ContainsKey("config")
            ? new JObject()
            : JObject.Parse(File.ReadAllText(f["config"]));

        Console.WriteLine($"Loading main map: {mainPath}");
        var asset = new UAsset(mainPath, EngineVer, mappings);
        Console.WriteLine($"  {asset.Exports.Count} exports, {asset.Imports.Count} imports");
        if (roundtrip) Console.WriteLine("  --roundtrip: writing back with NO injection");

        int levelIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { levelIdx = i; break; }
        if (levelIdx < 0)
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].ObjectName.ToString() == "PersistentLevel") { levelIdx = i; break; }
        if (levelIdx < 0) throw new InvalidOperationException("No PersistentLevel found");
        int levelNum = levelIdx + 1;

        var newActorNums = new List<int>();
        // Takes any Export: a versioned target gets typed NormalExports here
        // rather than the unversioned byte blobs.
        void AddRaw(Export e)
        {
            asset.Exports.Add(e);
            asset.DependsMap?.Add(Array.Empty<int>());   // shared singleton — cheap
        }

        int enginePkg = FindOrAddImport(asset, "/Script/Engine", 0, "/Script/CoreUObject", "Package");

        // -------------------- DEALERSHIPS --------------------
        int nDealers = 0;
        // MTMI_SKIP_DEALERS=1: leave the 24 MTDealerVehicleSpawnPoint actors
        // out. They are the one piece of the island a DEDICATED SERVER will
        // not load -- it hangs during startup, before its first log line, with
        // flat memory and no crash dump. Everything else (15,042 props, the
        // cells, foliage, delivery points, the economy) loads and the server
        // lists normally without them. Their actor body is still a
        // reverse-engineered UNVERSIONED blob (BuildDealerActorData), which is
        // meaningless in the versioned server cook; the static meshes had the
        // same problem and were fixed by building them as typed properties.
        // Doing the same for dealers needs a real MTDealerVehicleSpawnPoint to
        // model, and there is none in any cell -- they live in the persistent
        // map, which is a 25-minute parse.
        bool skipDealers = Environment.GetEnvironmentVariable("MTMI_SKIP_DEALERS") == "1";
        if (skipDealers) Console.WriteLine("  dealerships skipped (MTMI_SKIP_DEALERS=1)");
        if (!skipDealers && config["dealerships"] is JObject dealerSection)
        {
            int mtPkg        = FindOrAddImport(asset, "/Script/MotorTown", 0, "/Script/CoreUObject", "Package");
            int dealerClass  = FindOrAddImport(asset, "MTDealerVehicleSpawnPoint", mtPkg, "/Script/CoreUObject", "Class");
            int defaultDealer= FindOrAddImport(asset, "Default__MTDealerVehicleSpawnPoint", mtPkg, "/Script/MotorTown", "MTDealerVehicleSpawnPoint");
            int sceneClass   = FindOrAddImport(asset, "SceneComponent", enginePkg, "/Script/CoreUObject", "Class");
            int rootsceneTpl = FindOrAddImport(asset, "RootScene", defaultDealer, "/Script/Engine", "SceneComponent");
            EnsureName(asset, "MTDealerVehicleSpawnPoint_MOD");
            EnsureName(asset, "RootScene");

            var vehCache = new Dictionary<string, int>();
            foreach (var grp in dealerSection.Properties())
            {
                if (grp.Value is not JArray arr) continue;
                foreach (var tok in arr)
                {
                    if (tok is not JObject e) continue;
                    string? vehPath = (string?)e["vehicle_path"];
                    if (string.IsNullOrEmpty(vehPath)) continue;
                    // The class name comes from the PACKAGE, never from
                    // vehicle_key. A key is a DataTable row name, and most
                    // rows are not named after their asset: row
                    // Trailer_Cotra_20_3L is asset Cotra_20_3L, row Bus is
                    // AirCity, row Police_01 is Police. Keying the class off
                    // the row imports a class that exists in no package, so
                    // the spawner references nothing and spawns nothing --
                    // silently, with a clean build log. vehicle_key stays as
                    // the actor label only.
                    string assetName = vehPath[(vehPath.LastIndexOf('/') + 1)..];
                    string? vehKey = (string?)e["vehicle_key"];
                    if (string.IsNullOrEmpty(vehKey)) vehKey = assetName;
                    if (!vehCache.TryGetValue(vehPath, out int vehImp))
                    {
                        int vp = FindOrAddImport(asset, vehPath, 0, "/Script/CoreUObject", "Package");
                        vehImp = FindOrAddImport(asset, assetName + "_C", vp, "/Script/Engine", "BlueprintGeneratedClass");
                        vehCache[vehPath] = vehImp;
                    }
                    double x = (double?)e["X"] ?? 0, y = (double?)e["Y"] ?? 0, z = (double?)e["Z"] ?? 0;
                    double pitch = (double?)e["Pitch"] ?? 0, yaw = (double?)e["Yaw"] ?? 0, roll = (double?)e["Roll"] ?? 0;
                    int actorNum = asset.Exports.Count + 1;
                    int compNum  = asset.Exports.Count + 2;
                    // Same split as the static meshes: the unversioned blob for
                    // the client cook, real properties for the versioned server
                    // cook. Shipping the blob to a server gave the island no
                    // vehicle dealerships at all.
                    if (asset.HasUnversionedProperties)
                    {
                        AddRaw(NewRaw(asset, BuildDealerActorData(asset.Mappings, vehImp, compNum, vehKey),
                            $"MTDealerVehicleSpawnPoint_MOD_{nDealers}", levelNum, dealerClass, defaultDealer,
                            EObjectFlags.RF_Transactional, false,
                            cbsd: new[] { vehImp, compNum }, sbcd: new[] { dealerClass, defaultDealer, rootsceneTpl }, cbcd: new[] { levelNum }));
                        AddRaw(NewRaw(asset, BuildDealerRootScene(x, y, z, pitch, yaw, roll),
                            "RootScene", actorNum, sceneClass, rootsceneTpl,
                            EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject, true,
                            cbsd: null, sbcd: new[] { sceneClass, rootsceneTpl }, cbcd: new[] { actorNum }));
                    }
                    else
                    {
                        AddRaw(NewTyped(asset, BuildDealerActorProps(asset, vehImp, compNum), MakeActorExtras(vehKey),
                            $"MTDealerVehicleSpawnPoint_MOD_{nDealers}", levelNum, dealerClass, defaultDealer,
                            EObjectFlags.RF_Transactional, false,
                            cbsd: new[] { vehImp, compNum }, sbcd: new[] { dealerClass, defaultDealer, rootsceneTpl }, cbcd: new[] { levelNum }));
                        AddRaw(NewTyped(asset, BuildDealerRootSceneProps(asset, x, y, z, pitch, yaw, roll), ROOTSCENE_EXTRAS,
                            "RootScene", actorNum, sceneClass, rootsceneTpl,
                            EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject, true,
                            cbsd: null, sbcd: new[] { sceneClass, rootsceneTpl }, cbcd: new[] { actorNum }));
                    }
                    newActorNums.Add(actorNum);
                    nDealers++;
                }
            }
            Console.WriteLine($"Injected {nDealers} dealer spawn points");
        }

        // -------------------- LOCAL FOG VOLUMES --------------------
        // ALocalFogVolume is an engine class present in MT's build (it is in
        // the .usmap) that the game never places. Authored in the editor and
        // exported by ue.py, rebuilt here as a real actor + component pair.
        // Built as NormalExports so UAssetAPI writes the unversioned property
        // headers from the mappings -- hand-rolling those bytes for a class
        // we have never shipped is how you get a silently broken actor.
        var fogArr = config["fog_volumes"] as JArray;
        int nFog = 0;
        if (fogArr != null && fogArr.Count > 0)
        {
            nFog = InjectFogVolumes(asset, levelNum, fogArr, newActorNums);
            Console.WriteLine($"Injected {nFog} local fog volume(s)");
        }

        // -------------------- STATIC MESHES (streamed) --------------------
        long nMeshes = 0;
        var marker = (config["static_meshes"] as JObject)?["_imported_shards"] as JObject;
        if (marker != null)
        {
            string dir     = (string)marker["dir"]!;
            string? prefix = (string?)marker["prefix"];
            int smaClass   = FindOrAddImport(asset, "StaticMeshActor", enginePkg, "/Script/CoreUObject", "Class");
            int defaultSma = FindOrAddImport(asset, "Default__StaticMeshActor", enginePkg, "/Script/Engine", "StaticMeshActor");
            int smcClass   = FindOrAddImport(asset, "StaticMeshComponent", enginePkg, "/Script/CoreUObject", "Class");
            int smc0Tpl    = FindOrAddImport(asset, "StaticMeshComponent0", defaultSma, "/Script/Engine", "StaticMeshComponent");
            EnsureName(asset, "StaticMeshActor_MOD");
            EnsureName(asset, "StaticMeshComponent0");

            // Diagnostic: substitute a KNOWN-VISIBLE mesh for entries whose
            // asset path contains --debug-mesh-for. A Volume-domain material
            // draws nothing as a surface, so an invisible fog blob and an actor
            // that never spawned look identical in game; a solid shape at the
            // right coordinates tells them apart.
            //
            // This swaps the MESH rather than overriding the material, because
            // the swap happens before the import is created and the entry then
            // flows through the same path all 14,280 meshes already use. The
            // material-override version wrote four extra bytes into a
            // reverse-engineered raw component blob and crashed the game at
            // startup.
            string? debugMeshFor = f.GetValueOrDefault("debug-mesh-for");
            string? debugMeshPath = f.GetValueOrDefault("debug-mesh");
            bool debugMesh = !string.IsNullOrEmpty(debugMeshFor) && !string.IsNullOrWhiteSpace(debugMeshPath);
            // The replacement mesh is almost never the same size as the one it
            // replaces -- SM_Particle_Smoke_01a has a 12.8 uu bounding sphere
            // against SM_Fog_01's 373 -- so the substitution is useless without
            // a scale multiplier on top of whatever the entry already carries.
            double debugMeshScale = 1.0;
            if (f.TryGetValue("debug-mesh-scale", out var dms) && double.TryParse(dms, out double dmsv) && dmsv > 0)
                debugMeshScale = dmsv;
            if (debugMesh)
                Console.WriteLine($"  substituting mesh '{debugMeshPath}' x{debugMeshScale:G} for entries matching '{debugMeshFor}'");

            var meshCache = new Dictionary<string, int>();
            foreach (var entry in IterShardEntries(dir, prefix))
            {
                string assetPath = (string)entry["asset_path"]!;
                bool substituted = debugMesh && assetPath.Contains(debugMeshFor!, StringComparison.OrdinalIgnoreCase);
                if (substituted)
                {
                    Console.WriteLine($"    mesh: {assetPath} -> {debugMeshPath}");
                    assetPath = debugMeshPath!;
                }
                // resolve_mesh_path: strip "<pkg>.<obj>" suffix
                int lastSlash = assetPath.LastIndexOf('/');
                int dot = assetPath.IndexOf('.', lastSlash < 0 ? 0 : lastSlash);
                string pkgPath = dot >= 0 ? assetPath.Substring(0, dot) : assetPath;
                string? exportName = (string?)entry["asset_key"];
                // A substituted mesh must carry the SUBSTITUTE's object name.
                // asset_key still holds the original's, so keeping it built an
                // import for object "SM_Prop_Sign_Number_5" inside package
                // ".../SM_96_192_Hills_01_Dirt" -- a name that does not exist
                // there, so the debug mesh silently failed to load and the
                // probe looked exactly like the bug it was meant to diagnose.
                if (substituted || string.IsNullOrEmpty(exportName))
                    exportName = pkgPath[(pkgPath.LastIndexOf('/') + 1)..];
                if (!meshCache.TryGetValue(pkgPath, out int meshImp))
                {
                    int mp = FindOrAddImport(asset, pkgPath, 0, "/Script/CoreUObject", "Package");
                    meshImp = FindOrAddImport(asset, exportName, mp, "/Script/Engine", "StaticMesh");
                    meshCache[pkgPath] = meshImp;
                }
                double x = (double?)entry["X"] ?? 0, y = (double?)entry["Y"] ?? 0, z = (double?)entry["Z"] ?? 0;
                double pitch = (double?)entry["Pitch"] ?? 0, yaw = (double?)entry["Yaw"] ?? 0, roll = (double?)entry["Roll"] ?? 0;
                double sx = (double?)entry["ScaleX"] ?? 1.0, sy = (double?)entry["ScaleY"] ?? 1.0, sz = (double?)entry["ScaleZ"] ?? 1.0;
                if (substituted) { sx *= debugMeshScale; sy *= debugMeshScale; sz *= debugMeshScale; }
                int actorNum = asset.Exports.Count + 1;
                int compNum  = asset.Exports.Count + 2;
                // Unversioned target (the client cook): the proven byte blobs.
                // Versioned target (the dedicated server): real properties, or
                // the blob's bare values are read as garbage and the server
                // hangs on load. See the typed builders above.
                if (asset.HasUnversionedProperties)
                {
                    AddRaw(NewRaw(asset, BuildSmaActorData(compNum, exportName),
                        $"StaticMeshActor_MOD_{nMeshes}", levelNum, smaClass, defaultSma,
                        EObjectFlags.RF_Transactional, false,
                        cbsd: new[] { compNum }, sbcd: new[] { smaClass, defaultSma, smc0Tpl }, cbcd: new[] { levelNum }));
                    // draw_distance (cm, 0 = no limit) per entry; the blob's long-standing 1 km otherwise
                    float drawDist = (float?)entry["draw_distance"] ?? 100000f;
                    // detail_mode (EDetailMode 0-3, 18 Dec 2026: the far forest): the component renders only when
                    // r.DetailMode (EffectsQuality: Low 0, Medium/High 1, Epic/Cine 3) is at least this
                    int detailMode = (int?)entry["detail_mode"] ?? -1;
                    // ld_draw_distance (cm, 22 Dec 2026, Mangalia): LDMaxDrawDistance. The blob's CachedMaxDrawDistance alone is
                    // dead in game: UWorld::InitializeActorsForPlay -> UpdateCullDistanceVolumes resets every Static
                    // component's cached value to its LD value (0 = no limit) or the volume's, so outside Jeju's
                    // CullDistanceVolume_0 an injected mesh drew at ANY distance. Scaled by r.ViewDistanceScale in game.
                    float ldDist = (float?)entry["ld_draw_distance"] ?? 0f;
                    AddRaw(NewRaw(asset, BuildSmcData(meshImp, x, y, z, pitch, yaw, roll, sx, sy, sz, drawDist, detailMode, ldDist),
                        "StaticMeshComponent0", actorNum, smcClass, smc0Tpl,
                        EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject, true,
                        cbsd: new[] { meshImp }, sbcd: new[] { smcClass, smc0Tpl }, cbcd: new[] { actorNum }));
                }
                else
                {
                    AddRaw(NewTyped(asset, BuildSmaActorProps(asset, compNum), MakeActorExtras(exportName),
                        $"StaticMeshActor_MOD_{nMeshes}", levelNum, smaClass, defaultSma,
                        EObjectFlags.RF_Transactional, false,
                        cbsd: new[] { compNum }, sbcd: new[] { smaClass, defaultSma, smc0Tpl }, cbcd: new[] { levelNum }));
                    AddRaw(NewTyped(asset, BuildSmcProps(asset, meshImp, x, y, z, pitch, yaw, roll, sx, sy, sz),
                        SMC_EXTRAS,
                        "StaticMeshComponent0", actorNum, smcClass, smc0Tpl,
                        EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject, true,
                        cbsd: new[] { meshImp }, sbcd: new[] { smcClass, smc0Tpl }, cbcd: new[] { actorNum }));
                }
                newActorNums.Add(actorNum);
                nMeshes++;
                if (nMeshes % 500000 == 0) Console.WriteLine($"  ... {nMeshes} meshes built");
            }
            Console.WriteLine($"Injected {nMeshes} static mesh actors (streamed from {dir})");
        }

        if (newActorNums.Count == 0 && !roundtrip) { Console.WriteLine("Nothing to inject."); return 0; }

        if (newActorNums.Count > 0)
        {
            // ALWAYS the raw byte patch.
            //
            // The typed path (lvl.Actors.Add, then let UAssetAPI serialize the
            // LevelExport) only ever ran on the dedicated server, because on
            // the CLIENT the PersistentLevel does not parse as a LevelExport
            // at all -- UAssetAPI's LevelExport support is incomplete for UE5.5
            // world partition, so it stays raw and the byte patch below is what
            // has always shipped.
            //
            // On the server map it DOES parse, took the typed path, and the
            // write was not faithful: all 34 delivery-point actors that step 3
            // had just placed were gone from the output. The island had no
            // delivery points on a dedicated server, and a client teleporting
            // in waited forever for actors the server would never send.
            //
            // So the two targets now go through the same proven path.
            Console.WriteLine($"Patching PersistentLevel actor list (+{newActorNums.Count}) ...");
            PatchLevelExportAsRaw(asset, mainPath, newActorNums);
        }

        // Volumetric fog reach. The froxel grid the fog is integrated in only
        // extends VolumetricFogDistance from the camera, and Jeju ships 15000
        // uu = 150 m. That is the ONE hard numeric limit on whether a
        // Volume-domain fog mesh can be seen: our blobs have a 37 m radius and
        // sit 160-270 m from Galati Port, so from most of the approach they are
        // outside the grid entirely and cannot be voxelized at any quality
        // setting. Widening it costs nothing per frame -- GridSizeZ stays at
        // 128 slices, they just each cover more depth -- so the fog gets a
        // window you can actually drive into. Done here because this step
        // already has the 100k-export map open; a standalone pass would mean
        // another parse and write of the largest asset in the game.
        // Arbitrary float properties on the height fog, "Name=Value,Name=Value".
        // This is the ONE fog system in this game known to render: it is the
        // game's own, it is already on, and Jeju's fog is drawn by it every
        // frame. Three separate attempts at mesh-based fog were invisible while
        // an ordinary mesh at the identical coordinates was not, so rather than
        // keep hunting for a mesh that draws, drive the fog that already does.
        // Trade-off: an ExponentialHeightFog is GLOBAL. There is exactly one
        // per scene -- ShouldRenderVolumetricFog only ever reads
        // ExponentialFogs[0] -- so tuning it changes Jeju's weather too.
        var fogPropsFile = f.GetValueOrDefault("fog-props-file");
        bool haveFogFile = !string.IsNullOrWhiteSpace(fogPropsFile) && File.Exists(fogPropsFile);
        if ((f.TryGetValue("fog-props", out var fogProps) && !string.IsNullOrWhiteSpace(fogProps))
            || haveFogFile)
        {
            var wanted = new List<(string name, float val)>();
            foreach (var kv in (fogProps ?? "").Split(',', StringSplitOptions.RemoveEmptyEntries))
            {
                var bits = kv.Split('=', 2);
                if (bits.Length == 2 && float.TryParse(bits[1].Trim(),
                        System.Globalization.NumberStyles.Float,
                        System.Globalization.CultureInfo.InvariantCulture, out float v))
                    wanted.Add((bits[0].Trim(), v));
                else
                    Console.Error.WriteLine($"  WARNING: bad --fog-props entry '{kv}' — skipped");
            }
            // height_fog.json, written by ue.py from the fog you tuned in the
            // viewport, wins over the flag: the editor is the place you can
            // actually see what you are doing, so it is the source of truth.
            if (haveFogFile)
            {
                try
                {
                    var jo = JObject.Parse(File.ReadAllText(fogPropsFile!));
                    int n = 0;
                    foreach (var prop in jo.Properties())
                    {
                        if (prop.Value.Type is JTokenType.Float or JTokenType.Integer)
                        {
                            wanted.RemoveAll(w => w.name == prop.Name);
                            wanted.Add((prop.Name, (float)prop.Value));
                            n++;
                        }
                    }
                    Console.WriteLine($"  fog: {n} value(s) from {Path.GetFileName(fogPropsFile)} (editor wins over --fog-props)");
                }
                catch (Exception ex)
                {
                    Console.Error.WriteLine($"  WARNING: could not read {fogPropsFile}: {ex.Message}");
                }
            }
            foreach (var ex in asset.Exports)
            {
                if (ex.GetExportClassType()?.Value?.Value != "ExponentialHeightFogComponent") continue;
                if (ex is not NormalExport hfcp) continue;
                foreach (var (name, val) in wanted)
                {
                    EnsureName(asset, name);
                    var cur = hfcp.Data.FirstOrDefault(p => p.Name.ToString() == name);
                    float was = cur is FloatPropertyData cfp ? cfp.Value : float.NaN;
                    if (cur is FloatPropertyData fpx) fpx.Value = val;
                    else hfcp.Data.Add(new FloatPropertyData(FName.FromString(asset, name)) { Value = val });
                    Console.WriteLine($"  {ex.ObjectName}.{name} {(float.IsNaN(was) ? "(default)" : was.ToString())} -> {val}");
                }
            }
        }

        if (f.TryGetValue("fog-distance", out var fogDistStr)
            && float.TryParse(fogDistStr, out float fogDist) && fogDist > 0)
        {
            int patched = 0;
            foreach (var ex in asset.Exports)
            {
                if (ex.GetExportClassType()?.Value?.Value != "ExponentialHeightFogComponent") continue;
                if (ex is not NormalExport hfc) continue;
                EnsureName(asset, "VolumetricFogDistance");
                var existing = hfc.Data.FirstOrDefault(p => p.Name.ToString() == "VolumetricFogDistance");
                float was = existing is FloatPropertyData efp ? efp.Value : float.NaN;
                if (existing is FloatPropertyData fp2) fp2.Value = fogDist;
                else hfc.Data.Add(new FloatPropertyData(FName.FromString(asset, "VolumetricFogDistance")) { Value = fogDist });
                // Volumetric fog off means no voxelization at all, whatever the
                // distance, so pin it while we are here.
                EnsureName(asset, "bEnableVolumetricFog");
                var vf = hfc.Data.FirstOrDefault(p => p.Name.ToString() == "bEnableVolumetricFog");
                if (vf is BoolPropertyData vbp) vbp.Value = true;
                else hfc.Data.Add(new BoolPropertyData(FName.FromString(asset, "bEnableVolumetricFog")) { Value = true });
                Console.WriteLine($"  {ex.ObjectName}.VolumetricFogDistance {was} -> {fogDist} "
                                  + $"({fogDist / 100:F0} m), bEnableVolumetricFog=true");
                patched++;
            }
            if (patched == 0)
                Console.Error.WriteLine("  WARNING: --fog-distance given but no ExponentialHeightFogComponent found");
        }

        var outDir = Path.GetDirectoryName(outPath);
        if (!string.IsNullOrEmpty(outDir)) Directory.CreateDirectory(outDir);
        Console.WriteLine($"Writing {outPath} ({asset.Exports.Count} exports, {asset.Imports.Count} imports) ...");
        asset.Write(outPath);

        // NO .ubulk copy. We ship the map under its vanilla path, so the
        // engine resolves Jeju_World.ubulk out of the base game pak — an
        // identical copy in our pak just cost 4.8 GB of pak (95% of it).
        // Cell clones are different: they get a NEW name, so their .ubulk
        // must be copied (see the cell paths above).
        var staleUbulk = Path.Combine(outDir!, Path.GetFileNameWithoutExtension(mainPath) + ".ubulk");
        if (File.Exists(staleUbulk))
        {
            File.Delete(staleUbulk);
            Console.WriteLine("  dropped vanilla .ubulk copy from the mod tree (base pak provides it)");
        }
        Console.WriteLine($"Done. dealers={nDealers} meshes={nMeshes} totalExports={asset.Exports.Count}");
        return 0;
    }

    // Build a RawExport with the standard header fields + dependency arcs.
    private static RawExport NewRaw(UAsset asset, byte[] data, string name, int outer,
        int classIdx, int templateIdx, EObjectFlags flags, bool inherited,
        int[]? cbsd, int[]? sbcd, int[]? cbcd)
    {
        List<FPackageIndex> Mk(int[]? a) => a == null
            ? new List<FPackageIndex>()
            : a.Select(n => new FPackageIndex(n)).ToList();
        return new RawExport
        {
            Data = data,
            Asset = asset,
            ObjectName = FName.FromString(asset, name),
            ClassIndex = new FPackageIndex(classIdx),
            SuperIndex = new FPackageIndex(0),
            TemplateIndex = new FPackageIndex(templateIdx),
            OuterIndex = new FPackageIndex(outer),
            ObjectFlags = flags,
            IsInheritedInstance = inherited,
            bNotAlwaysLoadedForEditorGame = true,
            Extras = Array.Empty<byte>(),
            SerializationBeforeSerializationDependencies = new List<FPackageIndex>(),
            CreateBeforeSerializationDependencies = Mk(cbsd),
            SerializationBeforeCreateDependencies = Mk(sbcd),
            CreateBeforeCreateDependencies = Mk(cbcd),
        };
    }

    // Stream JSONL shard entries (mesh_*.jsonl) one at a time, bounded memory.
    private static IEnumerable<JObject> IterShardEntries(string dir, string? prefix)
    {
        var pat = prefix != null ? prefix + "_*.jsonl" : "*.jsonl";
        foreach (var path in Directory.GetFiles(dir, pat).OrderBy(p => p, StringComparer.Ordinal))
        {
            using var sr = new StreamReader(path);
            string? line;
            while ((line = sr.ReadLine()) != null)
            {
                if (line.Length == 0) continue;
                yield return JObject.Parse(line);
            }
        }
    }

    // ---- Typed builders, for a VERSIONED target ---------------------------
    //
    // BuildSmcData/BuildSmaActorData below write an UNVERSIONED property blob:
    // a leading schema bitmask, then bare values, no names and no types. That
    // is exactly what the client cook wants and it is byte-exact there.
    //
    // The DEDICATED SERVER cook is versioned -- every property carries its name
    // and type inline -- so those same bytes are read as garbage. The server
    // does not crash cleanly on it either: it hangs during startup, before it
    // writes a single log line, with flat memory and no crash dump. That cost
    // most of a night to bisect down to these 15,042 actors.
    //
    // So when the target package is versioned, build real properties and let
    // the serializer emit whatever format the package uses. The unversioned
    // path is left exactly as it was, because it is proven.

    // The 16 bytes a StaticMeshComponent carries AFTER its properties, copied
    // from a real one in the server cook:
    //     ExtrasLen=16  00-00-00-00-00-00-00-00-01-00-00-00-00-00-00-00
    // The unversioned blob wrote this tail inline; the typed path has to pass
    // it as Extras. Omitting it truncates every component, and the server
    // hangs on load with no crash and no log.
    private static readonly byte[] SMC_EXTRAS =
        { 0,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0 };

    private static StructPropertyData MathStruct(UAsset a, string name, string structName,
                                                 double v0, double v1, double v2)
    {
        EnsureName(a, name); EnsureName(a, structName);
        PropertyData inner = structName == "Rotator"
            ? new RotatorPropertyData(FName.FromString(a, name)) { Value = new FRotator(v0, v1, v2) }
            : new VectorPropertyData(FName.FromString(a, name)) { Value = new FVector(v0, v1, v2) };
        return new StructPropertyData(FName.FromString(a, name), FName.FromString(a, structName))
        {
            Value = new List<PropertyData> { inner },
        };
    }

    // A dealer spawn point and its root scene, as REAL properties. Shapes read
    // back off our own injected ones in the client map, which is the only place
    // a MTDealerVehicleSpawnPoint exists outside the persistent level:
    //
    //   MTDealerVehicleSpawnPoint_MOD_0   Data.Count=4  Extras=label+GUID
    //       VehicleClass             -> vehicle class
    //       EditorVisualVehicleClass -> vehicle class
    //       SceneComponent           -> the component
    //       RootComponent            -> the component
    //   RootScene                         Data.Count=2  ExtrasLen=4 (zeros)
    //       RelativeLocation, RelativeRotation
    //
    // Without these the island has no vehicle dealerships on a dedicated
    // server -- there is nowhere to buy a car.
    private static readonly byte[] ROOTSCENE_EXTRAS = { 0, 0, 0, 0 };

    private static List<PropertyData> BuildDealerActorProps(UAsset a, int vehicleClassRef, int sceneCompRef)
    {
        EnsureName(a, "VehicleClass"); EnsureName(a, "EditorVisualVehicleClass");
        EnsureName(a, "SceneComponent"); EnsureName(a, "RootComponent");
        return new List<PropertyData>
        {
            new ObjectPropertyData(FName.FromString(a, "VehicleClass"))             { Value = new FPackageIndex(vehicleClassRef) },
            new ObjectPropertyData(FName.FromString(a, "EditorVisualVehicleClass")) { Value = new FPackageIndex(vehicleClassRef) },
            new ObjectPropertyData(FName.FromString(a, "SceneComponent"))           { Value = new FPackageIndex(sceneCompRef) },
            new ObjectPropertyData(FName.FromString(a, "RootComponent"))            { Value = new FPackageIndex(sceneCompRef) },
        };
    }

    private static List<PropertyData> BuildDealerRootSceneProps(UAsset a,
        double x, double y, double z, double pitch, double yaw, double roll)
        => new List<PropertyData>
        {
            MathStruct(a, "RelativeLocation", "Vector", x, y, z),
            MathStruct(a, "RelativeRotation", "Rotator", pitch, yaw, roll),
        };

    private static List<PropertyData> BuildSmaActorProps(UAsset a, int compRef)
    {
        EnsureName(a, "StaticMeshComponent"); EnsureName(a, "RootComponent");
        return new List<PropertyData>
        {
            new ObjectPropertyData(FName.FromString(a, "StaticMeshComponent")) { Value = new FPackageIndex(compRef) },
            new ObjectPropertyData(FName.FromString(a, "RootComponent"))       { Value = new FPackageIndex(compRef) },
        };
    }

    private static List<PropertyData> BuildSmcProps(UAsset a, int meshImpRef,
        double x, double y, double z, double pitch, double yaw, double roll,
        double sx, double sy, double sz)
    {
        EnsureName(a, "StaticMesh"); EnsureName(a, "Mobility");
        EnsureName(a, "EComponentMobility"); EnsureName(a, "EComponentMobility::Movable");
        EnsureName(a, "CachedMaxDrawDistance");
        // EXACTLY the properties a real StaticMeshActor's component carries in
        // the shipped cook -- StaticMesh and the transform, nothing else.
        //
        // The unversioned blob also wrote Mobility=Movable and
        // CachedMaxDrawDistance. AStaticMeshActor builds its root component
        // Static in its constructor, so forcing it Movable through
        // serialization leaves the component disagreeing with its own class.
        // The client tolerates that; the server does not, and hangs during
        // load with no crash and no log line.
        var props = new List<PropertyData>
        {
            new ObjectPropertyData(FName.FromString(a, "StaticMesh")) { Value = new FPackageIndex(meshImpRef) },
            MathStruct(a, "RelativeLocation", "Vector", x, y, z),
            MathStruct(a, "RelativeRotation", "Rotator", pitch, yaw, roll),
        };
        if (!(sx == 1.0 && sy == 1.0 && sz == 1.0))
            props.Add(MathStruct(a, "RelativeScale3D", "Vector", sx, sy, sz));
        return props;
    }

    private static NormalExport NewTyped(UAsset asset, List<PropertyData> props, byte[] extras,
        string name, int outer, int classIdx, int templateIdx, EObjectFlags flags, bool inherited,
        int[]? cbsd, int[]? sbcd, int[]? cbcd)
    {
        List<FPackageIndex> Mk(int[]? arr) => arr == null
            ? new List<FPackageIndex>()
            : arr.Select(n => new FPackageIndex(n)).ToList();
        // Built through the CONSTRUCTOR, not an object initializer: that is
        // what the fog-volume injection does and it is the one typed-export
        // path already proven to load. An initializer-only export skips
        // whatever the constructor sets up.
        var e = new NormalExport(asset, extras ?? Array.Empty<byte>());
        e.Data = props;
        return Fill(e);

        NormalExport Fill(NormalExport x)
        {
            x.ObjectName = FName.FromString(asset, name);
            x.ClassIndex = new FPackageIndex(classIdx);
            x.SuperIndex = new FPackageIndex(0);
            x.TemplateIndex = new FPackageIndex(templateIdx);
            x.OuterIndex = new FPackageIndex(outer);
            x.ObjectFlags = flags;
            x.IsInheritedInstance = inherited;
            x.bNotAlwaysLoadedForEditorGame = true;
            x.SerializationBeforeSerializationDependencies = new List<FPackageIndex>();
            x.CreateBeforeSerializationDependencies = Mk(cbsd);
            x.SerializationBeforeCreateDependencies = Mk(sbcd);
            x.CreateBeforeCreateDependencies = Mk(cbcd);
            return x;
        }
    }

    // ---- RawExport binary builders (byte-for-byte from convert2.py) -------

    private static byte[] BuildSmaActorData(int compRef, string label)
    {
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        bw.Write(new byte[] { 0x00, 0x02, 0x3c, 0x03 }); // SMA_ACTOR_HEADER
        bw.Write(compRef);                               // SMC ref
        bw.Write(compRef);                               // RootComponent
        bw.Write(0);                                     // zero padding
        bw.Write(MakeActorExtras(label));                // label + GUID + pad
        return ms.ToArray();
    }

    private static byte[] BuildSmcData(int meshImpRef, double x, double y, double z,
        double pitch, double yaw, double roll, double sx, double sy, double sz, float drawDist = 100000f,
        int detailMode = -1, float ldDist = 0f)
    {
        bool hasScale = !(sx == 1.0 && sy == 1.0 && sz == 1.0);
        bool hasDetail = detailMode >= 0;
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        // header fragments (skip | last 0x100 | values << 9), slots in StaticMeshComponent's unversioned order (0.7.20
        // mappings): StaticMesh 4, OverrideMaterials 41, CachedMaxDrawDistance 47, RelativeLocation/Rotation/Scale3D
        // 158-160, DetailMode 180
        bw.Write((ushort)0x0204);
        bw.Write((ushort)0x0224);
        // slot 47 alone, or LDMaxDrawDistance 46 + CachedMaxDrawDistance 47 (skip 4, two values)
        bw.Write((ushort)(ldDist > 0 ? 0x0404 : 0x0205));
        ushort tail = (ushort)(hasScale ? 0x066E : 0x046E);
        bw.Write((ushort)(hasDetail ? tail : tail | 0x100));
        if (hasDetail) bw.Write((ushort)((hasScale ? 19 : 20) | 0x0200 | 0x100));
        bw.Write(meshImpRef);          // StaticMesh ref
        bw.Write(2);                   // Mobility = Movable
        // OverrideMaterials, ALWAYS empty. Writing a populated array here --
        // count 1 plus an object ref -- crashed the game on startup. This is a
        // reverse-engineered unversioned layout whose trailing fields were
        // never fully identified, so inserting four bytes is not safe, and the
        // import's class has to match the material asset's real class too. If
        // a material override is ever genuinely needed, build the component as
        // a typed NormalExport instead of extending this blob.
        bw.Write(0);                   // OverrideMaterials (empty)
        bw.Write(0);                   // padding
        if (ldDist > 0) bw.Write(ldDist);   // LDMaxDrawDistance
        bw.Write(drawDist);            // CachedMaxDrawDistance (0 = no limit)
        bw.Write(x); bw.Write(y); bw.Write(z);
        bw.Write(pitch); bw.Write(yaw); bw.Write(roll);
        if (hasScale) { bw.Write(sx); bw.Write(sy); bw.Write(sz); }
        if (hasDetail) bw.Write((byte)detailMode);   // EDetailMode, an enum over a byte
        bw.Write(new byte[12]);        // tail zeros
        bw.Write(1); bw.Write(0);      // footer
        return ms.ToArray();
    }

    // Unversioned property header naming exactly `names`, in the slot order UE
    // uses: the class's own properties first, then each super's. One fragment
    // per run of consecutive slots: skip in bits 0-6, last in bit 8, count in 9-15.
    internal static byte[] UnversionedHeader(Usmap m, string cls, params string[] names)
    {
        var all = m.GetAllProperties(cls);
        var slots = names.Select(n =>
        {
            int i = all.ToList().FindIndex(p => p.Name == n && p.ArrayIndex == 0);
            if (i < 0) throw new Exception($"{cls} has no property {n} in these mappings");
            return i;
        }).OrderBy(i => i).ToList();
        var frags = new List<ushort>();
        int cursor = 0;
        for (int k = 0; k < slots.Count;)
        {
            int run = 1;
            while (k + run < slots.Count && slots[k + run] == slots[k] + run) run++;
            int skip = slots[k] - cursor;
            for (; skip > 127; skip -= 127) frags.Add(127);
            frags.Add((ushort)(skip | (run << 9)));
            cursor = slots[k] + run;
            k += run;
        }
        frags[^1] |= 1 << 8;
        return frags.SelectMany(BitConverter.GetBytes).ToArray();
    }

    private static byte[] BuildDealerActorData(Usmap m, int vehicleClassRef, int sceneCompRef, string label)
    {
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        // Was the fixed 00 02 02 02 03 02 39 03 (slots 0,3,7,65). 0.7.20 put
        // bRequiresDiscovery + MotorpediaDiscoveryGuid at the head of the class,
        // so those bytes named the wrong slots -- the startup "invalid size" crash.
        bw.Write(UnversionedHeader(m, "MTDealerVehicleSpawnPoint",
            "VehicleClass", "EditorVisualVehicleClass", "SceneComponent", "RootComponent"));
        bw.Write(vehicleClassRef);
        bw.Write(vehicleClassRef);
        bw.Write(sceneCompRef);
        bw.Write(sceneCompRef);
        bw.Write(0);
        bw.Write(MakeActorExtras(label));
        return ms.ToArray();
    }

    private static byte[] BuildDealerRootScene(double x, double y, double z,
        double pitch, double yaw, double roll)
    {
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        bw.Write(new byte[] { 0x05, 0x05 });  // DEALER_ROOTSCENE_HEADER
        bw.Write(x); bw.Write(y); bw.Write(z);
        bw.Write(pitch); bw.Write(yaw); bw.Write(roll);
        bw.Write(new byte[8]);
        return ms.ToArray();
    }

    // ----------------------------------------------------------------------
    // Core injection: add parking actor + 4 components to a UAsset (sub-level)
    // ----------------------------------------------------------------------
    private static void InjectParkingActor(UAsset asset, string bpPath,
                                          double x, double y, double z,
                                          double pitch, double yaw, double roll,
                                          string label)
    {
        // Derive class name from path: /Game/.../Foo -> Foo_C
        var bpClass = bpPath.Substring(bpPath.LastIndexOf('/') + 1) + "_C";

        // Fallback stub if the BP's real schema wasn't pre-loaded.
        if (asset.Mappings != null && asset.Mappings.Schemas != null
            && !asset.Mappings.Schemas.ContainsKey(bpClass))
        {
            RegisterStubSchema(asset, bpClass, bpPath, "Actor",
                "BoxComponent", "MTInteractable", "InteractionCube");
        }

        // Create / find imports
        var pkgImp = FindOrAddImport(asset, bpPath, 0, "/Script/CoreUObject", "Package");
        var clsImp = FindOrAddImport(asset, bpClass, pkgImp, "/Script/Engine", "BlueprintGeneratedClass");
        var defaultImp = FindOrAddImport(asset, $"Default__{bpClass}", pkgImp, bpPath, bpClass);
        var rootImp = FindOrAddImport(asset, "Root", defaultImp, "/Script/Engine", "SceneComponent");
        var boxImp = FindOrAddImport(asset, "Box", defaultImp, "/Script/Engine", "BoxComponent");
        var mtImp  = FindOrAddImport(asset, "MTInteractable_GEN_VARIABLE", defaultImp,
                                     "/Script/MotorTown", "MTInteractableComponent");
        var cubeImp = FindOrAddImport(asset, "InteractionCube_GEN_VARIABLE", defaultImp,
                                      "/Script/Engine", "StaticMeshComponent");

        var enginePkgImp = FindOrAddImport(asset, "/Script/Engine", 0,
                                           "/Script/CoreUObject", "Package");
        var sceneClsImp = FindOrAddImport(asset, "SceneComponent", enginePkgImp,
                                          "/Script/CoreUObject", "Class");
        var boxClsImp = FindOrAddImport(asset, "BoxComponent", enginePkgImp,
                                        "/Script/CoreUObject", "Class");
        var mtPkgImp = FindOrAddImport(asset, "/Script/MotorTown", 0,
                                       "/Script/CoreUObject", "Package");
        var mtClsImp = FindOrAddImport(asset, "MTInteractableComponent", mtPkgImp,
                                       "/Script/CoreUObject", "Class");
        var smcClsImp = FindOrAddImport(asset, "StaticMeshComponent", enginePkgImp,
                                        "/Script/CoreUObject", "Class");

        // Find PersistentLevel
        int levelIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { levelIdx = i; break; }
        if (levelIdx < 0)
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].ObjectName.ToString() == "PersistentLevel") { levelIdx = i; break; }
        if (levelIdx < 0) throw new InvalidOperationException("No PersistentLevel found");
        var level = asset.Exports[levelIdx];
        int levelNum = levelIdx + 1;

        // Pre-compute new export numbers
        int actorNum = asset.Exports.Count + 1;
        int rootNum = actorNum + 1;
        int boxNum  = actorNum + 2;
        int mtNum   = actorNum + 3;
        int cubeNum = actorNum + 4;

        EnsureName(asset, label);
        EnsureName(asset, "Root");
        EnsureName(asset, "Box");
        EnsureName(asset, "MTInteractable");
        EnsureName(asset, "InteractionCube");

        // Actor export
        var actor = new NormalExport()
        {
            ObjectName = FName.FromString(asset, label),
            ClassIndex = new FPackageIndex(clsImp),
            TemplateIndex = new FPackageIndex(defaultImp),
            OuterIndex = new FPackageIndex(levelNum),
            ObjectFlags = EObjectFlags.RF_Transactional,
            CreateBeforeSerializationDependencies = new List<FPackageIndex> {
                new(rootNum), new(boxNum), new(mtNum), new(cubeNum) },
            SerializationBeforeCreateDependencies = new List<FPackageIndex> {
                new(clsImp), new(defaultImp), new(rootImp), new(boxImp), new(mtImp), new(cubeImp) },
            CreateBeforeCreateDependencies = new List<FPackageIndex> { new(levelNum) },
            bNotAlwaysLoadedForEditorGame = true,
            Data = new List<PropertyData>
            {
                ObjProp(asset, "BoxComponent", boxNum),
                ObjProp(asset, "MTInteractable", mtNum),
                ObjProp(asset, "InteractionCube", cubeNum),
                ObjProp(asset, "RootComponent", rootNum),
                BpCreatedComponents(asset, new[] { rootNum, boxNum, mtNum, cubeNum }),
            },
            Extras = MakeActorExtras(label),
        };
        asset.Exports.Add(actor);

        // Root component
        var root = new NormalExport()
        {
            ObjectName = FName.FromString(asset, "Root"),
            ClassIndex = new FPackageIndex(sceneClsImp),
            TemplateIndex = new FPackageIndex(rootImp),
            OuterIndex = new FPackageIndex(actorNum),
            ObjectFlags = EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject,
            IsInheritedInstance = true,
            bNotAlwaysLoadedForEditorGame = true,
            SerializationBeforeCreateDependencies = new List<FPackageIndex> {
                new(sceneClsImp), new(rootImp) },
            CreateBeforeCreateDependencies = new List<FPackageIndex> { new(actorNum) },
            Data = new List<PropertyData>
            {
                VecProp(asset, "RelativeLocation", x, y, z),
                RotProp(asset, "RelativeRotation", pitch, yaw, roll),
            },
            Extras = MakeComponentExtras(),
        };
        asset.Exports.Add(root);

        // Child components — byte-layout differs by component.
        // Patterns observed on real Interaction_ParkingSpace_Large_C instances in cells:
        //   Box           : Inherited DefaultSubObject, 1 prop (AttachParent),   extras 4
        //   MTInteractable: SCS 4 props (+UCS/bNet/Creation),                    extras 4
        //   InteractionCube: SCS 4 props,                                        extras 16
        NormalExport MakeInheritedChild(string name, int classImp, int tmplImp)
        {
            EnsureName(asset, name);
            return new NormalExport()
            {
                ObjectName = FName.FromString(asset, name),
                ClassIndex = new FPackageIndex(classImp),
                TemplateIndex = new FPackageIndex(tmplImp),
                OuterIndex = new FPackageIndex(actorNum),
                ObjectFlags = EObjectFlags.RF_Transactional | EObjectFlags.RF_DefaultSubObject,
                IsInheritedInstance = true,
                bNotAlwaysLoadedForEditorGame = true,
                CreateBeforeSerializationDependencies = new List<FPackageIndex> { new(rootNum) },
                SerializationBeforeCreateDependencies = new List<FPackageIndex> {
                    new(classImp), new(tmplImp) },
                CreateBeforeCreateDependencies = new List<FPackageIndex> { new(actorNum) },
                Data = new List<PropertyData> { ObjProp(asset, "AttachParent", rootNum) },
                Extras = MakeComponentExtras(),   // 4-byte zeros
            };
        }

        NormalExport MakeScsChild(string name, int classImp, int tmplImp, bool sixteenByteExtras)
        {
            EnsureName(asset, name);
            return new NormalExport()
            {
                ObjectName = FName.FromString(asset, name),
                ClassIndex = new FPackageIndex(classImp),
                TemplateIndex = new FPackageIndex(tmplImp),
                OuterIndex = new FPackageIndex(actorNum),
                ObjectFlags = EObjectFlags.RF_NoFlags,
                IsInheritedInstance = false,
                bNotAlwaysLoadedForEditorGame = true,
                CreateBeforeSerializationDependencies = new List<FPackageIndex> { new(rootNum) },
                SerializationBeforeCreateDependencies = new List<FPackageIndex> {
                    new(classImp), new(tmplImp) },
                CreateBeforeCreateDependencies = new List<FPackageIndex> { new(actorNum) },
                Data = MakeScsComponentProps(asset, rootNum, isPrimitive: false),
                Extras = sixteenByteExtras ? MakeScsComponentExtras() : MakeComponentExtras(),
            };
        }

        asset.Exports.Add(MakeInheritedChild("Box",            boxClsImp,  boxImp));
        asset.Exports.Add(MakeScsChild      ("MTInteractable", mtClsImp,   mtImp,  sixteenByteExtras: false));
        asset.Exports.Add(MakeScsChild      ("InteractionCube",smcClsImp,  cubeImp, sixteenByteExtras: true));

        // Add to LevelExport actor list
        if (level is LevelExport lvl)
        {
            lvl.Actors.Add(new FPackageIndex(actorNum));
            lvl.CreateBeforeSerializationDependencies.Add(new FPackageIndex(actorNum));
        }
        else
        {
            // RawExport / unknown level type — attempt to add to dependency list
            level.CreateBeforeSerializationDependencies ??= new List<FPackageIndex>();
            level.CreateBeforeSerializationDependencies.Add(new FPackageIndex(actorNum));
        }

        // DependsMap (one empty entry per new export)
        for (int i = 0; i < 5; i++)
            asset.DependsMap?.Add(Array.Empty<int>());
    }

    // ----------------------------------------------------------------------
    // Helpers
    // ----------------------------------------------------------------------

    // Replace the PersistentLevel LevelExport with a RawExport containing the
    // original bytes, then patch the binary Actors count+list to include new
    // actor indices. Mirrors convert2.py's approach — preserves WP metadata
    // bytes UAssetAPI doesn't fully parse.
    private static void PatchLevelExportAsRaw(UAsset asset, string originalPath, List<int> newActorIndices)
    {
        if (newActorIndices.Count == 0) return;
        int lvlIdx = -1;
        for (int i = 0; i < asset.Exports.Count; i++)
            if (asset.Exports[i] is LevelExport) { lvlIdx = i; break; }
        if (lvlIdx < 0)
        {
            for (int i = 0; i < asset.Exports.Count; i++)
                if (asset.Exports[i].ObjectName.ToString() == "PersistentLevel") { lvlIdx = i; break; }
        }
        if (lvlIdx < 0) { Console.Error.WriteLine("  No PersistentLevel found to patch"); return; }
        var lvl = asset.Exports[lvlIdx];

        // Always go through raw-byte patching: UAssetAPI's LevelExport.Write
        // is incomplete for UE5.5 WP cells (the upstream TODO). Read the
        // current body from disk, patch Actors count+list, replace with a
        // RawExport preserving the original SerialSize + Extras layout.
        // If PersistentLevel is already RawExport (chained patch), read from
        // its in-memory Data rather than disk so the accumulated patches stay.
        byte[] bodyIn;
        if (lvl is RawExport alreadyRaw && alreadyRaw.Data != null && alreadyRaw.Data.Length > 0)
        {
            bodyIn = alreadyRaw.Data;
        }
        else
        {
            string uexpPath = Path.ChangeExtension(originalPath, ".uexp");
            byte[] umapBytes = File.ReadAllBytes(originalPath);
            byte[] uexpBytes = File.Exists(uexpPath) ? File.ReadAllBytes(uexpPath) : Array.Empty<byte>();
            long off = lvl.SerialOffset;
            long sz  = lvl.SerialSize;
            if (sz <= 0) { Console.Error.WriteLine("  SerialSize unknown"); return; }
            bodyIn = new byte[sz];
            if (off >= umapBytes.Length)
                Array.Copy(uexpBytes, off - umapBytes.Length, bodyIn, 0, sz);
            else
                Array.Copy(umapBytes, off, bodyIn, 0, sz);
        }

        // Debug probe: show current count before patching
        int dbgCountPre = -1;
        byte[] markerDbg = new byte[] { 7, 0, 0, 0, (byte)'u', (byte)'n', (byte)'r', (byte)'e', (byte)'a', (byte)'l', 0 };
        int urlDbg = IndexOfSeq(bodyIn, markerDbg);
        if (urlDbg > 0)
        {
            for (int pr = urlDbg - 4; pr >= 4; pr -= 4)
            {
                int cc = BitConverter.ToInt32(bodyIn, pr);
                if (cc > 0 && pr + 4 + cc * 4 == urlDbg) { dbgCountPre = cc; break; }
            }
        }
        Console.WriteLine($"  [dbg] PersistentLevel source={(lvl is RawExport ? "RawExport" : "LevelExport")} pre-patch count={dbgCountPre} bodyLen={bodyIn.Length}");

        int expectedCt = (lvl is LevelExport tLvl) ? tLvl.Actors.Count : -1;
        var patched = PatchActorsInBytes(bodyIn, newActorIndices, expectedCt, asset.Exports.Count, asset);
        if (patched == null) { Console.Error.WriteLine("  URL marker not found in PersistentLevel body"); return; }

        if (lvl is RawExport raw)
        {
            raw.Data = patched;
            foreach (var n in newActorIndices)
                raw.CreateBeforeSerializationDependencies.Add(new FPackageIndex(n));
            Console.WriteLine($"  Patched PersistentLevel (raw in-place): +{newActorIndices.Count}");
        }
        else
        {
            var newRaw = new RawExport { Data = patched, Asset = asset };
            CopyExportHeader(from: lvl, to: newRaw);
            newRaw.Extras = Array.Empty<byte>();
            foreach (var n in newActorIndices)
                newRaw.CreateBeforeSerializationDependencies.Add(new FPackageIndex(n));
            asset.Exports[lvlIdx] = newRaw;
            Console.WriteLine($"  Patched PersistentLevel (typed -> raw): +{newActorIndices.Count}");
        }
    }

    // Patch Actors count + list in an opaque LevelExport body. Returns new bytes
    // or null if the layout couldn't be located. If expectedCount >= 0, only
    // accept a match whose int32 equals that exact value (avoids false
    // positives from both small actor indices AND large int32s that land
    // earlier in the body by coincidence).
    private static byte[] PatchActorsInBytes(byte[] body, List<int> newActorIndices, int expectedCount = -1, int maxExport = int.MaxValue, UAsset? asset = null)
    {
        byte[] marker = new byte[] { 7, 0, 0, 0, (byte)'u', (byte)'n', (byte)'r', (byte)'e', (byte)'a', (byte)'l', 0 };
        int urlOff = IndexOfSeq(body, marker);
        if (urlOff < 0) return null;
        int countOff = -1;
        int oldCount = 0;
        if (asset != null && !asset.HasUnversionedProperties)
        {
            countOff = VersionedActorCountOffset(body, urlOff, asset);
            if (countOff < 0) { Console.Error.WriteLine("  versioned level: actor count not found by walking its properties"); return null; }
            oldCount = BitConverter.ToInt32(body, countOff);
            expectedCount = oldCount;   // skip the scan below
        }
        if (expectedCount >= 0)
        {
            int probe = urlOff - 4 - expectedCount * 4;
            if (probe >= 4 && BitConverter.ToInt32(body, probe) == expectedCount)
            { countOff = probe; oldCount = expectedCount; }
        }
        if (countOff < 0 && asset != null) { int co = CachedCountOff(asset, body, urlOff); if (co >= 0) { countOff = co; oldCount = BitConverter.ToInt32(body, co); expectedCount = oldCount; } }
        if (countOff < 0)
        {
            // Fall back to "largest-c" heuristic.
            for (int probe = urlOff - 4; probe >= 4; probe -= 4)
            {
                int c = BitConverter.ToInt32(body, probe);
                // a versioned level's tagged-property header can hold an int32 that fits too (server map, 10 Dec 2026:
                // the count landed on the first property's type FName): every entry must be an actor ref (0 or an export)
                if (c > 0 && probe + 4 + c * 4 == urlOff && c > oldCount && ActorRefsValid(body, probe + 4, c, maxExport))
                {
                    countOff = probe;
                    oldCount = c;
                }
            }
        }
        if (expectedCount < 0)
        {
            // self-check: the unvalidated rule (largest fitting c) must agree on an intact level; it differs only
            // where a header int32 fits by chance -- which is the corruption ActorRefsValid prevents
            int naive = -1, naiveC = 0;
            for (int probe = urlOff - 4; probe >= 4; probe -= 4)
            {
                int c = BitConverter.ToInt32(body, probe);
                if (c > 0 && probe + 4 + c * 4 == urlOff && c > naiveC) { naive = probe; naiveC = c; }
            }
            if (naive != countOff)
                Console.WriteLine($"  WARN actor list: unvalidated rule would pick offset {naive} (count {naiveC}), validated picks {countOff} (count {oldCount})");
        }
        if (countOff < 0) return null;
        RememberCountOff(asset, countOff);
        int newCount = oldCount + newActorIndices.Count;
        int insertBytes = newActorIndices.Count * 4;
        byte[] patched = new byte[body.Length + insertBytes];
        Array.Copy(body, patched, countOff + 4);
        BitConverter.GetBytes(newCount).CopyTo(patched, countOff);
        Array.Copy(body, countOff + 4, patched, countOff + 4, urlOff - (countOff + 4));
        for (int i = 0; i < newActorIndices.Count; i++)
            BitConverter.GetBytes(newActorIndices[i]).CopyTo(patched, urlOff + i * 4);
        Array.Copy(body, urlOff, patched, urlOff + insertBytes, body.Length - urlOff);
        return patched;
    }

    /// <summary>The actor-count offset of a VERSIONED level body (dedicated-server cook): byte 0, the tagged properties up to
    /// "None", an int32 (0), then the count. -1 if it does not walk or the count does not reach the URL marker. Every int32 of
    /// that header fits the "count reaches the URL" test for some list length, so a versioned level must never be scanned
    /// (10 Dec 2026: the count landed on the first property's type FName, then on "None" -- server load spin / crash).</summary>
    private static int VersionedActorCountOffset(byte[] b, int urlOff, UAsset asset)
    {
        var names = asset.GetNameMapIndexList(); int p = 1;
        string? Nm() { if (p + 8 > b.Length) return null; int i = BitConverter.ToInt32(b, p); if (i < 0 || i >= names.Count) return null; p += 8; return names[i].Value; }
        bool Ty(int d) { if (d > 8 || Nm() == null || p + 4 > b.Length) return false; int n = BitConverter.ToInt32(b, p); p += 4; if (n < 0 || n > 8) return false; for (int k = 0; k < n; k++) if (!Ty(d + 1)) return false; return true; }
        for (int g = 0; g < 256; g++)
        {
            string? pn = Nm(); if (pn == null) return -1;
            if (pn == "None")
            {
                int off = p + 4;
                if (off + 4 > b.Length) return -1;
                int c = BitConverter.ToInt32(b, off);
                return c >= 0 && off + 4 + c * 4 == urlOff ? off : -1;
            }
            if (!Ty(0) || p + 5 > b.Length) return -1;
            int size = BitConverter.ToInt32(b, p); p += 4;
            byte fl = b[p]; p += 1;
            if ((fl & 0x04) != 0) return -1;
            if ((fl & 0x01) != 0) p += 4;
            if ((fl & 0x02) != 0) p += 16;
            if (size < 0 || p + size > b.Length) return -1;
            p += size;
        }
        return -1;
    }

    // The actor count's offset inside a PersistentLevel body never moves when actors are added (they go after it), so the
    // offset found while the level was still a typed LevelExport stays valid for every later patch of the same asset.
    private static readonly System.Runtime.CompilerServices.ConditionalWeakTable<UAsset, System.Runtime.CompilerServices.StrongBox<int>> gCountOff = new();
    private static void RememberCountOff(UAsset? a, int off) { if (a != null && off >= 0) gCountOff.AddOrUpdate(a, new System.Runtime.CompilerServices.StrongBox<int>(off)); }
    private static int CachedCountOff(UAsset? a, byte[] b, int urlOff)
    {
        if (a == null || !gCountOff.TryGetValue(a, out var box)) return -1;
        int o = box.Value;
        if (o < 4 || o + 4 > b.Length) return -1;
        int c = BitConverter.ToInt32(b, o);
        return c >= 0 && o + 4 + c * 4 == urlOff ? o : -1;
    }

    private static bool ActorRefsValid(byte[] body, int start, int count, int maxExport)
    {
        for (int i = 0; i < count; i++)
        {
            int v = BitConverter.ToInt32(body, start + i * 4);
            if (v < 0 || v > maxExport) return false;
        }
        return true;
    }

    private static int IndexOfSeq(byte[] haystack, byte[] needle)
    {
        for (int i = 0; i <= haystack.Length - needle.Length; i++)
        {
            bool match = true;
            for (int j = 0; j < needle.Length; j++)
                if (haystack[i + j] != needle[j]) { match = false; break; }
            if (match) return i;
        }
        return -1;
    }

    private static void ConvertTrailingNormalExportsToRaw(UAsset asset, int countJustAdded)
    {
        if (countJustAdded <= 0) return;
        int start = asset.Exports.Count - countJustAdded;
        if (start < 0) return;

        // Normally WriteData() does this; we're pre-serializing, so do it up front.
        asset.ResolveAncestries();

        for (int i = start; i < asset.Exports.Count; i++)
        {
            var exp = asset.Exports[i];
            if (exp is RawExport) continue;

            byte[] bytes;
            using (var ms = new MemoryStream())
            using (var w = new AssetBinaryWriter(ms, asset))
            {
                exp.Write(w);
                w.Flush();
                bytes = ms.ToArray();
            }

            var raw = new RawExport
            {
                Data = bytes,
                Asset = asset,
            };
            // Copy header fields from the original Export (ClassIndex, TemplateIndex, OuterIndex, etc.)
            // Export base has shared properties we need to preserve in the export map.
            CopyExportHeader(from: exp, to: raw);
            asset.Exports[i] = raw;
        }
    }

    private static void CopyExportHeader(Export from, Export to)
    {
        to.ObjectName = from.ObjectName;
        to.ClassIndex = from.ClassIndex;
        to.SuperIndex = from.SuperIndex;
        to.TemplateIndex = from.TemplateIndex;
        to.OuterIndex = from.OuterIndex;
        to.ObjectFlags = from.ObjectFlags;
        to.SerialSize = from.SerialSize;
        to.SerialOffset = from.SerialOffset;
        to.bForcedExport = from.bForcedExport;
        to.bNotForClient = from.bNotForClient;
        to.bNotForServer = from.bNotForServer;
        to.PackageGuid = from.PackageGuid;
        to.PackageFlags = from.PackageFlags;
        to.bNotAlwaysLoadedForEditorGame = from.bNotAlwaysLoadedForEditorGame;
        to.bIsAsset = from.bIsAsset;
        to.GeneratePublicHash = from.GeneratePublicHash;
        to.SerializationBeforeSerializationDependencies = from.SerializationBeforeSerializationDependencies;
        to.CreateBeforeSerializationDependencies = from.CreateBeforeSerializationDependencies;
        to.SerializationBeforeCreateDependencies = from.SerializationBeforeCreateDependencies;
        to.CreateBeforeCreateDependencies = from.CreateBeforeCreateDependencies;
        to.IsInheritedInstance = from.IsInheritedInstance;
        to.Extras = from.Extras;
    }

    private static string DeriveContentRoot(string gameContentCellsDir)
    {
        // .../Content/Maps/Jeju/Jeju_World/_Generated_  ->  .../Content
        var d = new DirectoryInfo(gameContentCellsDir);
        while (d != null && !string.Equals(d.Name, "Content", StringComparison.OrdinalIgnoreCase))
            d = d.Parent;
        return d?.FullName ?? gameContentCellsDir;
    }

    private static string? ResolveBpUasset(string contentRoot, string bpPath)
    {
        // /Game/Objects/ParkingSpace/Interaction_ParkingSpace_Large
        // ->  <contentRoot>/Objects/ParkingSpace/Interaction_ParkingSpace_Large.uasset
        if (!bpPath.StartsWith("/Game/")) return null;
        var rel = bpPath.Substring("/Game/".Length).Replace('/', Path.DirectorySeparatorChar);
        var full = Path.Combine(contentRoot, rel) + ".uasset";
        return File.Exists(full) ? full : null;
    }

    private static ArrayPropertyData BpCreatedComponents(UAsset asset, int[] exportNums)
    {
        EnsureName(asset, "BlueprintCreatedComponents");
        EnsureName(asset, "ObjectProperty");
        var arr = new ArrayPropertyData(FName.FromString(asset, "BlueprintCreatedComponents"))
        {
            ArrayType = FName.FromString(asset, "ObjectProperty"),
            Value = exportNums.Select(n => (PropertyData)new ObjectPropertyData
            {
                Name = FName.FromString(asset, "BlueprintCreatedComponents"),
                Value = new FPackageIndex(n),
            }).ToArray(),
        };
        return arr;
    }

    private static void EnsureName(UAsset asset, string name) => asset.AddNameReference(new FString(name));

    // The .usmap is what UAssetAPI reads EnumPropertyData values against on
    // Write. Anything it doesn't recognise (Utility10, Utility11, ...) makes
    // the serializer throw "Could not serialize EnumProperty value ... usmap
    // offers [...]". The game's C++ enum doesn't have those members, but the
    // pipeline only needs ANY integer written under that name; the game will
    // then either resolve it (it can't, here, but a probe costs nothing) or
    // quietly drop it on roundtrip. Pick the next unused integer so we don't
    // shadow a real member.
    private static void EnsureEnumMember(UAsset asset, string enumFullName)
    {
        if (asset?.Mappings?.EnumMap == null) return;
        int sep = enumFullName.IndexOf("::");
        if (sep < 0) return;
        string enumName = enumFullName[..sep];
        string memberName = enumFullName[(sep + 2)..];
        if (!asset.Mappings.EnumMap.TryGetValue(enumName, out var enumData)) return;
        // UsmapEnum.Values maps numeric -> name (the way an enum is stored).
        if (enumData.Values.Values.Any(v => string.Equals(v, memberName, StringComparison.Ordinal))) return;
        long next = enumData.Values.Keys.Count == 0 ? 0L : enumData.Values.Keys.Max() + 1L;
        enumData.Values[next] = memberName;
        Console.WriteLine($"  registered new enum member {enumFullName} = {next} in usmap");
    }

    private static void RegisterStubSchema(UAsset asset, string className, string modulePath, string superType, params string[] objectProps)
    {
        if (asset.Mappings == null) return;
        if (asset.Mappings.Schemas == null) return;
        var props = new System.Collections.Concurrent.ConcurrentDictionary<int, UAssetAPI.Unversioned.UsmapProperty>();
        for (ushort i = 0; i < objectProps.Length; i++)
        {
            var pdata = new UAssetAPI.Unversioned.UsmapPropertyData(UAssetAPI.Unversioned.UsmapPropertyType.ObjectProperty);
            props[i] = new UAssetAPI.Unversioned.UsmapProperty(objectProps[i], i, 0, 1, pdata);
        }
        var schema = new UAssetAPI.Unversioned.UsmapSchema(
            className, superType, (ushort)objectProps.Length, props, false, null, asset.Mappings, fromAsset: true);
        schema.ModulePath = modulePath;
        asset.Mappings.Schemas[className] = schema;
        asset.Mappings.Schemas[modulePath + "." + className] = schema;
    }

    // Clone a Cascade particle system under a new name and recolour it.
    //
    //     make-particle-variant --template P_WheelGroundEffect_Dirt.uasset
    //                           --output   P_Arini_SnowSpray.uasset
    //                           --name P_Arini_SnowSpray --package /Game/DC/Particles
    //                           --color 1,1,1
    //
    // WHY NOT JUST COOK ONE. You should not have to: a particle's colour is
    // DATA. Every ParticleModuleColor carries a StartColor RawDistributionVector
    // holding MinValue/MaxValue floats and MinValueVec/MaxValueVec vectors, and
    // those are what make the dirt spray brown. Setting them to white turns the
    // same system into snow spray with no editor round trip.
    //
    // (UAssetGUI's JSON round trip cannot rewrite this asset -- it throws in
    // EnumPropertyData.Write even with no edits -- so this goes through
    // UAssetAPI directly.)
    private static int MakeParticleVariant(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["template"], EngineVer, LoadMappings(f["mappings"]));
        string newName = f["name"];
        string newPkg = f["package"].TrimEnd('/') + "/" + newName;
        string oldName = Path.GetFileNameWithoutExtension(f["template"]);

        // rename: the package in the name map, the summary's FolderName, and
        // the export that shares the asset's name.
        EnsureName(asset, newName);
        var map = asset.GetNameMapIndexList();
        for (int i = 0; i < map.Count; i++)
        {
            string v = map[i].Value;
            if (v.EndsWith("/" + oldName, StringComparison.Ordinal))
                asset.SetNameReference(i, new FString(newPkg));
            else if (v == oldName)
                asset.SetNameReference(i, new FString(newName));
        }
        asset.FolderName = new FString(newPkg);

        float r = 1f, g = 1f, b = 1f;
        if (f.TryGetValue("color", out var cs))
        {
            var parts = cs.Split(',');
            if (parts.Length == 3)
            {
                var ic = System.Globalization.CultureInfo.InvariantCulture;
                float.TryParse(parts[0], System.Globalization.NumberStyles.Float, ic, out r);
                float.TryParse(parts[1], System.Globalization.NumberStyles.Float, ic, out g);
                float.TryParse(parts[2], System.Globalization.NumberStyles.Float, ic, out b);
            }
        }

        // Swap the emitter materials. Tinting a DIRT sprite white still reads as
        // dirt, because the texture under the tint is a clod. Snow spray is
        // powder, so the emitters are repointed at a soft smoke material and the
        // white tint then does what it should.
        int mats = 0;
        if (f.TryGetValue("material", out var matPath) && !string.IsNullOrWhiteSpace(matPath))
        {
            string mObj = matPath[(matPath.LastIndexOf('/') + 1)..];
            int mPkg = FindOrAddImport(asset, matPath, 0, "/Script/CoreUObject", "Package");
            int mIdx = FindOrAddImport(asset, mObj, mPkg, "/Script/Engine", "Material");
            foreach (var e in asset.Exports)
            {
                if (e is not NormalExport ne2) continue;
                if (!ne2.ObjectName.ToString().StartsWith("ParticleModuleRequired", StringComparison.Ordinal)) continue;
                if (ne2.Data.FirstOrDefault(q => q.Name.ToString() == "Material") is ObjectPropertyData mp2)
                { mp2.Value = new FPackageIndex(mIdx); mats++; }
            }
        }

        // Density. Rate and RateScale carry inline Min/Max floats on every
        // ParticleModuleSpawn, so the fog-behind-the-truck look is a multiplier
        // rather than a re-author.
        int rates = 0;
        double spawnScale = 1.0;
        if (f.TryGetValue("spawn-scale", out var ss))
            double.TryParse(ss, System.Globalization.NumberStyles.Float,
                            System.Globalization.CultureInfo.InvariantCulture, out spawnScale);
        if (spawnScale != 1.0)
        {
            foreach (var e in asset.Exports)
            {
                if (e is not NormalExport ne3) continue;
                if (!ne3.ObjectName.ToString().StartsWith("ParticleModuleSpawn", StringComparison.Ordinal)) continue;
                foreach (var p in ne3.Data)
                {
                    if (p is not StructPropertyData rsp) continue;
                    if (p.Name.ToString() is not ("Rate" or "RateScale")) continue;
                    foreach (var inner in rsp.Value)
                        if (inner is FloatPropertyData rf
                            && inner.Name.ToString() is "MinValue" or "MaxValue")
                        { rf.Value = (float)(rf.Value * spawnScale); rates++; }
                }
            }
        }

        int mods = 0;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            foreach (var p in ne.Data)
            {
                if (p is not StructPropertyData sp) continue;
                if (p.Name.ToString() != "StartColor") continue;
                foreach (var inner in sp.Value)
                {
                    if (inner is FloatPropertyData fpd
                        && inner.Name.ToString() is "MinValue" or "MaxValue")
                        fpd.Value = 1f;
                    else if (inner is StructPropertyData vsp
                             && inner.Name.ToString() is "MinValueVec" or "MaxValueVec")
                        foreach (var vv in vsp.Value)
                            if (vv is UAssetAPI.PropertyTypes.Structs.VectorPropertyData vpd)
                                vpd.Value = new FVector(r, g, b);
                }
                mods++;
            }
        }
        asset.Write(f["output"]);
        Console.WriteLine($"  {oldName} -> {newName}: {mods} colour module(s) set to ({r:0.##},{g:0.##},{b:0.##})"
                        + (mats > 0 ? $", {mats} emitter material(s) swapped" : "")
                        + (rates > 0 ? $", {rates} spawn value(s) x{spawnScale:0.##}" : ""));
        return 0;
    }

    // Add one entry to a Map property whose keys are an enum and whose values
    // are object references.
    //
    //     add-map-entry --uasset FX.uasset --prop WheelSurfaceLoopNSs
    //                   --key EMotorTownSurface::Snow
    //                   --object /Game/Cars/Particles/NS_WheelGroundEffect_Rain
    //                   --object-class NiagaraSystem
    //
    // WHY THIS EXISTS. Motor Town picks a wheel effect from a surface->effect
    // map in DataAsset/FX.uasset. Dirt, Grass, Sand and Mud have entries; SNOW
    // HAS NONE, which is the entire reason snow throws nothing while dirt
    // sprays. The game does define EMotorTownSurface::Snow and our physical
    // materials already report it -- the table just never mapped it.
    //
    // An existing key is REPLACED, so re-running a build does not stack
    // duplicates.
    private static int AddMapEntry(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string propName = f["prop"], keyName = f["key"], objPath = f["object"];
        string objClass = f.GetValueOrDefault("object-class", "NiagaraSystem");

        NormalExport? host = null;
        UAssetAPI.PropertyTypes.Objects.MapPropertyData? map = null;
        foreach (var e in asset.Exports)
        {
            if (e is not NormalExport ne) continue;
            var p = ne.Data.FirstOrDefault(q => q.Name.ToString() == propName);
            if (p is UAssetAPI.PropertyTypes.Objects.MapPropertyData m) { host = ne; map = m; break; }
        }
        if (map == null) { Console.Error.WriteLine($"  no Map property named {propName}"); return 1; }

        string obj = objPath[(objPath.LastIndexOf('/') + 1)..];
        int pkgIdx = FindOrAddImport(asset, objPath, 0, "/Script/CoreUObject", "Package");
        int objIdx = FindOrAddImport(asset, obj, pkgIdx, "/Script/Engine", objClass);

        EnsureName(asset, keyName);
        // Keys in these tables serialize as the enum member's NAME.
        var key = new BytePropertyData(FName.FromString(asset, propName))
        { ByteType = BytePropertyType.FName, EnumValue = FName.FromString(asset, keyName) };
        var val = new ObjectPropertyData(FName.FromString(asset, propName))
        { Value = new FPackageIndex(objIdx) };

        var existing = map.Value.Keys.FirstOrDefault(k => Brief(k).Contains(keyName, StringComparison.Ordinal));
        if (existing != null) { map.Value[existing] = val; Console.WriteLine($"  {propName}: {keyName} replaced -> {objPath}"); }
        else { map.Value.Add(key, val); Console.WriteLine($"  {propName}: {keyName} -> {objPath}"); }

        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        return 0;
    }

    // Put a physical material on a material we already own.
    //
    //     set-material-physmat --uasset Mat_Road_Snow.uasset
    //                          --physmat /Game/DC/Physics/PM_Arini_SnowRoad
    //
    // For materials authored in the editor rather than derived here. A material
    // INSTANCE with no PhysMaterial of its own inherits its parent's -- so a
    // snow instance parented to a curb material gets CURB physics, which is
    // silent and wrong. This writes the property, creating it when absent.
    //
    // Safe on our own assets only. Doing this to a vanilla path would ship an
    // override of it, which is what deriving a material exists to avoid.
    private static int SetMaterialPhysMat(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string pm = f["physmat"];

        NormalExport? mat = null;
        foreach (var e in asset.Exports)
            if (e is NormalExport ne && ne.Data.Any(p => p.Name.ToString() is "Parent" or "PhysMaterial"))
            { mat = ne; break; }
        if (mat == null) { Console.Error.WriteLine("  no material export found"); return 1; }

        int idx = LinkPhysMat(asset, mat, pm);
        if (mat.Data.FirstOrDefault(q => q.Name.ToString() == "PhysMaterial") is ObjectPropertyData phys)
            phys.Value = new FPackageIndex(idx);
        else
        {
            EnsureName(asset, "PhysMaterial");
            mat.Data.Add(new ObjectPropertyData(FName.FromString(asset, "PhysMaterial"))
            { Value = new FPackageIndex(idx) });
        }

        // Optionally repoint the PARENT too. An instance with no overrides of
        // its own looks exactly like whatever it inherits from, so parenting a
        // snow instance to a kerb material makes snow render as grey kerb. This
        // is how an editor-authored instance gets the right surface without
        // re-authoring it.
        if (f.TryGetValue("parent", out var par) && !string.IsNullOrWhiteSpace(par))
        {
            string pobj = par[(par.LastIndexOf('/') + 1)..];
            int ppkg = FindOrAddImport(asset, par, 0, "/Script/CoreUObject", "Package");
            int pidx = FindOrAddImport(asset, pobj, ppkg, "/Script/Engine",
                                       f.GetValueOrDefault("parent-class", "Material"));
            if (mat.Data.FirstOrDefault(q => q.Name.ToString() == "Parent") is ObjectPropertyData pp)
                pp.Value = new FPackageIndex(pidx);
            else
            {
                EnsureName(asset, "Parent");
                mat.Data.Add(new ObjectPropertyData(FName.FromString(asset, "Parent"))
                { Value = new FPackageIndex(pidx) });
            }
            CreateFirst(mat, pidx);
            Console.WriteLine($"  {mat.ObjectName}: Parent -> {par}");
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {mat.ObjectName}: PhysMaterial -> {pm}");
        return 0;
    }

    // 28 Dec 2026: the class is the GAME's. With /Script/Engine the loader (AsyncLoading FindExistingImport) looked for a class that does not
    // exist and left the reference null whenever the PM had finished loading first: no PhysMaterial, i.e. the parent's or the engine
    // default, and Arini's grass and dirt drove like asphalt. Vanilla also lists it among the things to create before serialization.
    private static int LinkPhysMat(UAsset asset, Export mat, string pm)
    {
        int pkg = FindOrAddImport(asset, pm, 0, "/Script/CoreUObject", "Package");
        int idx = FindOrAddImport(asset, pm[(pm.LastIndexOf('/') + 1)..], pkg, "/Script/MotorTown", "MotorTownPhysicalMaterial");
        EnsureName(asset, "/Script/MotorTown");
        new FPackageIndex(idx).ToImport(asset).ClassPackage = FName.FromString(asset, "/Script/MotorTown");   // an import written before the fix
        CreateFirst(mat, idx);
        return idx;
    }

    private static void CreateFirst(Export e, int idx)
    {
        if (!e.CreateBeforeSerializationDependencies.Any(d => d.Index == idx)) e.CreateBeforeSerializationDependencies.Add(new FPackageIndex(idx));
    }

    // Give a cloned asset its own identity.
    //
    //     rename-package --uasset PM_Arini_SnowRoad.uasset
    //                    --name PM_Arini_SnowRoad --package /Game/DC/Physics
    //
    // A copied .uasset still calls itself by its SOURCE's package path, so it
    // ships as a mod-priority override of the very asset it was copied from --
    // which is the opposite of deriving a new one. The path is written twice:
    // in the name map, and again in the summary's FolderName, and UE reads the
    // second. Renaming only one is how a cloned StringTable went out still
    // claiming to be the vanilla table.
    private static int RenamePackageCmd(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string newName = f["name"];
        string newPkg = f["package"].TrimEnd('/') + "/" + newName;

        // The ASSET export, not merely the first NormalExport. On a
        // StaticMesh the first one is BodySetup_0 -- renaming that leaves the
        // mesh object named after its source while the package claims the
        // new name, and the next lookup by path finds nothing.
        NormalExport? main = null;
        string folderLeaf = (asset.FolderName?.Value ?? "").Split('/').LastOrDefault() ?? "";
        foreach (var e in asset.Exports) if (e is NormalExport ne && ne.bIsAsset) { main = ne; break; }
        if (main == null)
            foreach (var e in asset.Exports)
                if (e is NormalExport ne && ne.ObjectName.ToString() == folderLeaf) { main = ne; break; }
        if (main == null) foreach (var e in asset.Exports) if (e is NormalExport ne) { main = ne; break; }
        if (main == null) { Console.Error.WriteLine("  no NormalExport to rename"); return 1; }

        string oldObj = main.ObjectName.ToString();
        EnsureName(asset, newName);
        var map = asset.GetNameMapIndexList();
        bool renamed = false;
        for (int i = 0; i < map.Count; i++)
        {
            string v = map[i].Value;
            if (v.StartsWith("/", StringComparison.Ordinal) && v.EndsWith("/" + oldObj, StringComparison.Ordinal))
            {
                asset.SetNameReference(i, new FString(newPkg));
                Console.WriteLine($"  package {v} -> {newPkg}");
                renamed = true;
            }
        }
        asset.FolderName = new FString(newPkg);
        main.ObjectName = FName.FromString(asset, newName);
        if (!renamed) Console.WriteLine($"  (no package entry in the name map; FolderName set to {newPkg})");
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {oldObj} -> {newName}");
        return 0;
    }

    // Build a MaterialInstanceConstant that looks exactly like its parent but
    // carries OUR physical material.
    //
    //     make-material-instance --template MI_DirtRoad_02.uasset
    //                            --output  MI_Arini_SnowRoad.uasset
    //                            --name    MI_Arini_SnowRoad
    //                            --package /Game/DC/Materials
    //                            --parent  /Game/PolygonTown/Materials/Misc/Mat_Road_Snow
    //                            --physmat /Game/DC/Physics/PM_Arini_SnowRoad
    //
    // WHY AN INSTANCE. A Material carries compiled shaders and nothing in a pak
    // pipeline can compile one -- that is exactly why a hand-made standalone
    // Material rendered nothing. An INSTANCE is pure data: it inherits the
    // parent's shaders and overrides only the fields it names. PhysMaterial is
    // one of those fields, which is the whole trick.
    //
    // WHY A TEMPLATE. Rather than build an export from nothing, clone a vanilla
    // instance that already has the shape -- MI_DirtRoad_02 carries both Parent
    // and PhysMaterial -- then rename it and repoint those two.
    //
    // EVERY OTHER OVERRIDE IS DROPPED. The template is a DIRT road, so its
    // scalar/vector/texture parameters are dirt's; keeping them would paint
    // dirt settings onto snow. Cleared, the instance renders identically to its
    // parent and differs only in physics.
    private static int MakeMaterialInstance(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["template"], EngineVer, LoadMappings(f["mappings"]));
        string newName = f["name"];
        string newPkg = f["package"].TrimEnd('/') + "/" + newName;
        string parentPath = f["parent"];
        string outPath = f["output"];

        NormalExport? mi = null;
        foreach (var e in asset.Exports)
            if (e is NormalExport ne && ne.Data.Any(p => p.Name.ToString() == "Parent")) { mi = ne; break; }
        if (mi == null) { Console.Error.WriteLine("  template has no export with a Parent property"); return 1; }

        // Rename the package in BOTH places it is written: the name map, and
        // the summary's FolderName. That second copy is the one UE reads the
        // asset's identity from -- renaming only the first shipped a
        // StringTable that still called itself by its vanilla name.
        string oldObj = mi.ObjectName.ToString();
        EnsureName(asset, newName);
        var map = asset.GetNameMapIndexList();
        for (int i = 0; i < map.Count; i++)
        {
            string v = map[i].Value;
            if (v.StartsWith("/", StringComparison.Ordinal) && v.EndsWith("/" + oldObj, StringComparison.Ordinal))
            {
                asset.SetNameReference(i, new FString(newPkg));
                Console.WriteLine($"  package {v} -> {newPkg}");
            }
        }
        asset.FolderName = new FString(newPkg);
        mi.ObjectName = FName.FromString(asset, newName);

        // --keep-params: the template's parameter values are only foreign when
        // the new parent is a DIFFERENT material. Derive an instance that keeps
        // the template's own parent and they are exactly what makes it look
        // like the template -- dropping them yields a bare master material
        // (the "grey kerb" failure materials.json warns about). The static
        // permutation properties below are dropped either way; they describe a
        // compiled shader that no longer belongs to this asset.
        bool keepParams = f.ContainsKey("keep-params");
        string[] tunables = {
            "ScalarParameterValues", "VectorParameterValues", "TextureParameterValues",
            "FontParameterValues", "RuntimeVirtualTextureParameterValues",
            "DoubleVectorParameterValues", "BasePropertyOverrides",
        };
        string[] overrideProps = {
            "ScalarParameterValues", "VectorParameterValues", "TextureParameterValues",
            "FontParameterValues", "RuntimeVirtualTextureParameterValues",
            "DoubleVectorParameterValues", "StaticParameters", "StaticParametersRuntime",
            "CachedReferencedTextures", "BasePropertyOverrides",
            // Both describe the TEMPLATE's own cooked shader permutation and
            // its dirt textures. bHasStaticPermutationResource is the dangerous
            // one: left True it claims a compiled permutation belonging to the
            // static parameters we just dropped. Absent, it defaults to false
            // and the instance simply uses its parent's shaders, which is the
            // entire point of deriving one.
            "bHasStaticPermutationResource", "TextureStreamingData",
        };
        foreach (var nm in overrideProps)
        {
            if (keepParams && Array.IndexOf(tunables, nm) >= 0) continue;
            var p = mi.Data.FirstOrDefault(q => q.Name.ToString() == nm);
            if (p != null) { mi.Data.Remove(p); Console.WriteLine($"  dropped {nm} (the template's own)"); }
        }
        if (keepParams)
            Console.WriteLine("  kept the template's parameter values (--keep-params)");

        int Link(string fullPath, string className)
        {
            string obj = fullPath[(fullPath.LastIndexOf('/') + 1)..];
            int pkgIdx = FindOrAddImport(asset, fullPath, 0, "/Script/CoreUObject", "Package");
            return FindOrAddImport(asset, obj, pkgIdx, "/Script/Engine", className);
        }

        if (mi.Data.FirstOrDefault(q => q.Name.ToString() == "Parent") is not ObjectPropertyData parentProp)
        { Console.Error.WriteLine("  no Parent property"); return 1; }
        parentProp.Value = new FPackageIndex(Link(parentPath, f.GetValueOrDefault("parent-class", "Material")));
        CreateFirst(mi, parentProp.Value.Index);
        Console.WriteLine($"  Parent -> {parentPath}");

        if (f.TryGetValue("physmat", out var pm) && !string.IsNullOrWhiteSpace(pm))
        {
            int idx = LinkPhysMat(asset, mi, pm);
            if (mi.Data.FirstOrDefault(q => q.Name.ToString() == "PhysMaterial") is ObjectPropertyData phys)
                phys.Value = new FPackageIndex(idx);
            else
            {
                EnsureName(asset, "PhysMaterial");
                mi.Data.Add(new ObjectPropertyData(FName.FromString(asset, "PhysMaterial"))
                { Value = new FPackageIndex(idx) });
            }
            Console.WriteLine($"  PhysMaterial -> {pm}");
        }

        asset.Write(outPath);
        Console.WriteLine($"  wrote {outPath}");
        return 0;
    }

    // Re-point a mesh's material reference without touching the mesh itself.
    //
    //     remap-mesh-material --uasset SM_Env_SnowRoad_Corner_01.uasset
    //                         --from /Game/PolygonTown/Materials/Misc/Mat_Road_Snow
    //                         --to   /Game/DC/Materials/MI_Arini_SnowRoad
    //
    // A cooked mesh names its material through a package import plus an object
    // import outered to it. Rewriting those two names swaps the material for
    // every slot that used it -- no re-cook, and no editor pass over 38 meshes.
    private static int RemapMeshMaterial(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        string from = f["from"], to = f["to"];
        string fromObj = from[(from.LastIndexOf('/') + 1)..];
        string toObj = to[(to.LastIndexOf('/') + 1)..];
        string toClass = f.GetValueOrDefault("to-class", "MaterialInstanceConstant");

        int hits = 0;
        foreach (var imp in asset.Imports)
        {
            string on = imp.ObjectName.ToString();
            if (on == from)
            {
                EnsureName(asset, to);
                imp.ObjectName = FName.FromString(asset, to);
                hits++;
            }
            else if (on == fromObj)
            {
                string cn = imp.ClassName.ToString();
                if (cn != "Material" && cn != "MaterialInstanceConstant") continue;
                EnsureName(asset, toObj);
                EnsureName(asset, toClass);
                imp.ObjectName = FName.FromString(asset, toObj);
                imp.ClassName = FName.FromString(asset, toClass);
                hits++;
            }
        }
        string shortName = Path.GetFileName(f["uasset"]);
        if (hits == 0)
        {
            // Already pointing at the target is SUCCESS, not failure. A build
            // re-runs this over meshes a previous run already converted -- and
            // treating that as an error failed the whole build on the three
            // meshes that happened not to be re-copied that time.
            bool done = asset.Imports.Any(i => i.ObjectName.ToString() == to
                                            || i.ObjectName.ToString() == toObj);
            if (done) { Console.WriteLine($"  {shortName}: already {toObj}"); return 0; }
            Console.Error.WriteLine($"  {shortName}: no import for {from}");
            return 1;
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  {shortName}: {fromObj} -> {toObj} ({hits} import(s))");
        return 0;
    }

    // Every new import goes through here. It splits "Foo_10" into ("Foo", 11) the way UE does: a whole-string FName with number 0 is a
    // DIFFERENT name, so the import never resolves (2 Dec 2026: House_Preset_10/_11 drew nothing; 28 Dec: the police doors' CurveFloat_0
    // was null, so every cloned door took the press and stayed shut).
    private static Import SplitImport(string classPackage, string className, FPackageIndex outer, string objectName, bool optional, UAsset asset)
    {
        FName Split(string s) { var n = FName.FromString(asset, s); EnsureName(asset, n.Value.Value); return n; }
        return new Import(Split(classPackage), Split(className), outer, Split(objectName), optional);
    }

    private static int FindOrAddImport(UAsset asset, string objectName, int outerIndex,
                                       string classPackage, string className)
    {
        for (int i = 0; i < asset.Imports.Count; i++)
        {
            var imp = asset.Imports[i];
            if (imp.ObjectName.ToString() == objectName &&
                imp.OuterIndex.Index == outerIndex)
                return -(i + 1);
        }
        var newImp = SplitImport(classPackage, className, new FPackageIndex(outerIndex), objectName, false, asset);
        asset.Imports.Add(newImp);
        return -asset.Imports.Count;
    }

    private static ObjectPropertyData ObjProp(UAsset asset, string name, int value)
    {
        EnsureName(asset, name);
        return new ObjectPropertyData(FName.FromString(asset, name)) { Value = new FPackageIndex(value) };
    }

    private static StructPropertyData VecProp(UAsset asset, string name, double x, double y, double z)
    {
        EnsureName(asset, name);
        return new StructPropertyData(FName.FromString(asset, name), FName.FromString(asset, "Vector"))
        {
            SerializeNone = true,
            Value = new List<PropertyData> { new VectorPropertyData(FName.FromString(asset, name)) {
                Value = new FVector(x, y, z) } },
        };
    }

    private static StructPropertyData RotProp(UAsset asset, string name, double p, double y, double r)
    {
        EnsureName(asset, name);
        return new StructPropertyData(FName.FromString(asset, name), FName.FromString(asset, "Rotator"))
        {
            SerializeNone = true,
            Value = new List<PropertyData> { new RotatorPropertyData(FName.FromString(asset, name)) {
                Value = new FRotator(p, y, r) } },
        };
    }

    private static byte[] MakeActorExtras(string label)
    {
        var lb = System.Text.Encoding.UTF8.GetBytes(label);
        var withNull = new byte[lb.Length + 1];
        Array.Copy(lb, withNull, lb.Length);
        using var ms = new MemoryStream();
        using var bw = new BinaryWriter(ms);
        bw.Write((uint)1);                  // count
        bw.Write((uint)withNull.Length);    // strlen
        bw.Write(withNull);                 // label
        bw.Write(ActorGuid(label));         // GUID 16 bytes
        bw.Write(new byte[16]);             // padding
        return ms.ToArray();
    }

    // inject-static --stable-guids [seed]: actor FGuids from SHA1(seed|label), so a rebuilt
    // cell keeps the same identities (seed defaults to the output file's name, i.e. the cell id).
    // Off = a fresh random GUID per run, as before. Labels must be unique per seed.
    internal static string? StableGuidSeed;
    private static byte[] ActorGuid(string label)
    {
        if (StableGuidSeed == null) return Guid.NewGuid().ToByteArray();
        var h = System.Security.Cryptography.SHA1.HashData(
            System.Text.Encoding.UTF8.GetBytes("MTLiveMap-ActorGuid|" + StableGuidSeed + "|" + label));
        return h[..16];
    }

    private static byte[] MakeComponentExtras()
    {
        // Real root-style components (Root/Scene) use 4 zero bytes.
        return new byte[4];
    }

    private static byte[] MakeScsComponentExtras()
    {
        // Real SCS-created components have 16 bytes: 8 zeros, count=1, 4 zeros.
        return new byte[] { 0,0,0,0, 0,0,0,0, 1,0,0,0, 0,0,0,0 };
    }

    // Real SCS components carry these 5 props (order matches what we observed on
    // live exports like InteractionCube / PassengerSpawnBoxComponent).
    private static List<PropertyData> MakeScsComponentProps(UAsset asset, int rootNum, bool isPrimitive)
    {
        EnsureName(asset, "BodyInstance");
        EnsureName(asset, "AttachParent");
        EnsureName(asset, "UCSSerializationIndex");
        EnsureName(asset, "bNetAddressable");
        EnsureName(asset, "CreationMethod");
        EnsureName(asset, "EComponentCreationMethod");

        var list = new List<PropertyData>();
        if (isPrimitive)
        {
            list.Add(new UAssetAPI.PropertyTypes.Structs.StructPropertyData(FName.FromString(asset, "BodyInstance"))
            {
                StructType = FName.FromString(asset, "BodyInstance"),
                Value = new List<PropertyData>(),
            });
        }
        list.Add(ObjProp(asset, "AttachParent", rootNum));
        list.Add(new UAssetAPI.PropertyTypes.Objects.IntPropertyData(FName.FromString(asset, "UCSSerializationIndex")) { Value = 0 });
        list.Add(new UAssetAPI.PropertyTypes.Objects.BoolPropertyData(FName.FromString(asset, "bNetAddressable")) { Value = false });
        // Unversioned schema encodes CreationMethod as ByteProperty. SCS = 1.
        list.Add(new UAssetAPI.PropertyTypes.Objects.BytePropertyData(FName.FromString(asset, "CreationMethod"))
        {
            ByteType = UAssetAPI.PropertyTypes.Objects.BytePropertyType.Byte,
            EnumType = FName.FromString(asset, "EComponentCreationMethod"),
            Value    = 1,
        });
        return list;
    }

    // Find the WP cell whose actor-position bounding box contains (or is nearest to)
    // the target coords. Scans each cell's .uexp for triples of doubles that look
    // like actor world positions, builds a bbox, picks the best cell.
    private static string? FindCellForCoords(string genDir, double tx, double ty)
    {
        const double MAP_MIN = -2_000_000, MAP_MAX = 2_000_000;   // sanity bounds
        const double Z_MIN   = -200_000,   Z_MAX   = 200_000;     // plausible Z
        string? containingBest = null;
        double containingArea = double.MaxValue;
        string? nearestBest = null;
        double nearestDist = double.MaxValue;

        foreach (var path in Directory.EnumerateFiles(genDir, "*.uexp"))
        {
            byte[] data;
            try { data = File.ReadAllBytes(path); } catch { continue; }

            double minX = double.PositiveInfinity, maxX = double.NegativeInfinity;
            double minY = double.PositiveInfinity, maxY = double.NegativeInfinity;
            int count = 0;

            // Step by 4 to catch misaligned positions. Each hit = 3 plausible doubles (x,y,z).
            for (int o = 0; o + 24 <= data.Length; o += 4)
            {
                double dx = BitConverter.ToDouble(data, o);
                double dy = BitConverter.ToDouble(data, o + 8);
                double dz = BitConverter.ToDouble(data, o + 16);
                if (!(dx >= MAP_MIN && dx <= MAP_MAX)) continue;
                if (!(dy >= MAP_MIN && dy <= MAP_MAX)) continue;
                if (!(dz >= Z_MIN   && dz <= Z_MAX  )) continue;
                // Cell grid is ~12800, so large clustering expected
                if (Math.Abs(dx) < 1e-6 && Math.Abs(dy) < 1e-6) continue; // skip origin noise
                if (dx < minX) minX = dx;
                if (dx > maxX) maxX = dx;
                if (dy < minY) minY = dy;
                if (dy > maxY) maxY = dy;
                count++;
            }

            if (count < 3) continue;

            // Cell bounds are ~12800 wide; reject wildly wide bboxes (likely spurious)
            if (maxX - minX > 100_000 || maxY - minY > 100_000) continue;

            string name = Path.GetFileNameWithoutExtension(path);

            // Containing box: pick smallest one that contains target
            if (tx >= minX && tx <= maxX && ty >= minY && ty <= maxY)
            {
                double area = (maxX - minX) * (maxY - minY);
                if (area < containingArea)
                {
                    containingArea = area;
                    containingBest = name;
                    Console.WriteLine($"    [candidate] {name} bbox=[{minX:F0},{minY:F0}..{maxX:F0},{maxY:F0}] area={area:F0} count={count}");
                }
            }

            // Nearest box (fallback): distance from target to box center
            double cx = (minX + maxX) * 0.5, cy = (minY + maxY) * 0.5;
            double d = (cx - tx) * (cx - tx) + (cy - ty) * (cy - ty);
            if (d < nearestDist)
            {
                nearestDist = d;
                nearestBest = name;
                Console.WriteLine($"    [nearest-so-far] {name} center=({cx:F0},{cy:F0}) dist={Math.Sqrt(d):F0} count={count}");
            }
        }

        return containingBest ?? nearestBest;
    }
    // vehicle-bulk-economy --uasset <vehicle table> [--output ...]
    //     [--ai-usage 0.25] [--ai-usage-offroad 0.4]
    //
    // Capitalist Economy's VehicleBulk rule, applied to every non-police row of a vehicle
    // table: taxi/limo/bus allowed, AI condition usage lowered, hidden and disabled vehicles
    // unlocked (and marked race cars, which is how that mod tags what was hidden), and the
    // two part-type restriction sets cleared.
    //
    // Absorbed rather than compat'd because it is CONSTANTS, not tuning data -- the source,
    // D:/MT/DoubleEconomy/VehicleBulk/run.py, is eight assignments. Applying the same rule
    // makes our copy of a shared table equal to theirs in these fields, so whichever pak wins
    // the file the player gets the same numbers: a collision that cannot hurt.
    private static int VehicleBulkEconomy(string[] args)
    {
        var f = ParseFlags(args);
        var asset = new UAsset(f["uasset"], EngineVer, LoadMappings(f["mappings"]));
        float aiUse = float.Parse(f.GetValueOrDefault("ai-usage", "0.25"),
                                  System.Globalization.CultureInfo.InvariantCulture);
        float aiOff = float.Parse(f.GetValueOrDefault("ai-usage-offroad", "0.4"),
                                  System.Globalization.CultureInfo.InvariantCulture);
        UAssetAPI.ExportTypes.DataTableExport? table = null;
        foreach (var e in asset.Exports)
            if (e is UAssetAPI.ExportTypes.DataTableExport dte) { table = dte; break; }
        if (table == null) { Console.Error.WriteLine("  no DataTableExport"); return 1; }

        // "Is this police?" asked the way the source script asks it: look for the tag anywhere
        // in the row rather than guessing which property holds it.
        bool Mentions(PropertyData pd, string needle)
        {
            if (pd.Name.ToString().Contains(needle, StringComparison.OrdinalIgnoreCase)) return true;
            switch (pd)
            {
                case UAssetAPI.PropertyTypes.Structs.GameplayTagContainerPropertyData gtc:
                    // The tags are FNames inside the container, not child properties, so the
                    // generic walk below never sees them -- and missing this made every police
                    // vehicle look ordinary.
                    return (gtc.Value ?? Array.Empty<FName>())
                        .Any(t => t.ToString().Contains(needle, StringComparison.OrdinalIgnoreCase));
                case NamePropertyData np:
                    return np.Value.ToString().Contains(needle, StringComparison.OrdinalIgnoreCase);
                case StrPropertyData sp:
                    return (sp.Value?.Value ?? "").Contains(needle, StringComparison.OrdinalIgnoreCase);
                case ArrayPropertyData ap:
                    return (ap.Value ?? Array.Empty<PropertyData>()).Any(x => Mentions(x, needle));
                case StructPropertyData st:
                    return st.Value.Any(x => Mentions(x, needle));
                default:
                    return false;
            }
        }
        bool GetBool(StructPropertyData row, string name) =>
            row.Value.OfType<BoolPropertyData>().FirstOrDefault(x => x.Name.ToString() == name)?.Value ?? false;
        void SetBool(StructPropertyData row, string name, bool v)
        {
            var p = row.Value.OfType<BoolPropertyData>().FirstOrDefault(x => x.Name.ToString() == name);
            if (p != null) p.Value = v;
        }
        void SetFloat(StructPropertyData row, string name, float v)
        {
            var p = row.Value.OfType<FloatPropertyData>().FirstOrDefault(x => x.Name.ToString() == name);
            if (p != null) p.Value = v;
        }
        void ClearSet(StructPropertyData row, string name)
        {
            var p = row.Value.OfType<SetPropertyData>().FirstOrDefault(x => x.Name.ToString() == name);
            if (p != null && p.Value != null && p.Value.Length > 0) p.Value = Array.Empty<PropertyData>();
        }

        int touched = 0, police = 0;
        foreach (var row in table.Table.Data)
        {
            if (row.Value.Any(pd => Mentions(pd, "Vehicle.Delivery.Police"))) { police++; continue; }
            SetFloat(row, "CompanyAIConditionUsageMultiplier", aiUse);
            SetFloat(row, "CompanyAIConditionUsageMultiplierOffroad", aiOff);
            if (GetBool(row, "bHidden") || GetBool(row, "bDisabled")) SetBool(row, "bIsRaceCar", true);
            SetBool(row, "bHidden", false);
            SetBool(row, "bDisabled", false);
            SetBool(row, "bIsTaxiable", true);
            SetBool(row, "bIsLimoable", true);
            SetBool(row, "bIsBusable", true);
            ClearSet(row, "NotSupportedPartTypes");
            ClearSet(row, "NotOptionalPartTypes");
            touched++;
        }
        asset.Write(f.GetValueOrDefault("output", f["uasset"]));
        Console.WriteLine($"  bulk economy: {touched} row(s) updated, {police} police row(s) left alone");
        return 0;
    }

}
