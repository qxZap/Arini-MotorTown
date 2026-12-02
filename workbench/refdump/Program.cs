// refdump: read a vehicle blueprint the way the game loads it (every pak in the Paks folder, mods included, patch order)
// and write what the workbench needs to show it read-only: each component's hull-space transform, its static mesh's
// triangles (LOD0, or the first LOD under the triangle cap) and the cargo spaces.
//   RefDump <paksDir> <aesKey> <usmap> <oodleDll> <out.json> <bpGamePath> [<bpGamePath> ...]
// bpGamePath = /Game/Cars/Models/Trailer_Lomax/Lomax. One JSON: {bp: {pak, components: [...], meshes: {path: geo}}}.
using System.Numerics;
using Serilog;
using System.Text.Json;
using CUE4Parse.Compression;
using CUE4Parse.Encryption.Aes;
using CUE4Parse.FileProvider;
using CUE4Parse.MappingsProvider;
using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.StaticMesh;
using CUE4Parse.UE4.Objects.Core.Math;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Versions;
using CUE4Parse_Conversion.Meshes;

var (paks, aes, usmap, oodle, outPath) = (args[0], args[1], args[2], args[3], args[4]);
OodleHelper.Initialize(oodle);
var p = new DefaultFileProvider(paks, SearchOption.AllDirectories, new VersionContainer(Enum.Parse<EGame>(Environment.GetEnvironmentVariable("REFDUMP_GAME") ?? "GAME_UE5_5")));
p.MappingsContainer = new FileUsmapTypeMappingsProvider(UsmapV3(usmap));
p.Initialize();
p.SubmitKey(new FGuid(), new FAesKey(aes));
p.PostMount();
// 1.2.2 trips over the tail of a 5.5 mesh (after the LODs): read the LODs only
CUE4Parse.UE4.Assets.ObjectTypeRegistry.RegisterClass("StaticMesh", typeof(LodOnlyStaticMesh));

const int TriCap = 60000;
if (Environment.GetEnvironmentVariable("REFDUMP_MESH") is { } dbg)        // debug: why a mesh has no render data
{
    Serilog.Log.Logger = new Serilog.LoggerConfiguration().MinimumLevel.Debug().WriteTo.Console().CreateLogger();
    var pk = p.LoadPackage(dbg);
    foreach (var e in pk.GetExports()) Console.WriteLine($"{e.Name} {e.ExportType} {(e as LodOnlyStaticMesh)?.LODs?.Length} {(e is LodOnlyStaticMesh lm ? JsonSerializer.Serialize(Geo(lm)).Length : 0)}");
    return;
}
var result = new Dictionary<string, object>();
foreach (var bp in args.Skip(5))
{
    var file = bp.TrimStart('/').Replace("Game/", "MotorTown/Content/") + ".uasset";
    var pkg = p.LoadPackage(file);
    var exports = pkg.GetExports().ToList();
    var byName = exports.GroupBy(e => e.Name).ToDictionary(g => g.Key, g => g.First());
    // SCS: node template -> parent component name (root nodes hang on their ParentComponentOrVariableName, default Mesh)
    var parent = new Dictionary<string, string>();
    var socket = new Dictionary<string, string>();
    foreach (var n in exports.Where(e => e.ExportType == "SCS_Node"))
    {
        var tmpl = n.GetOrDefault<UObject>("ComponentTemplate");
        if (tmpl == null) continue;
        var par = n.GetOrDefault<FName>("ParentComponentOrVariableName").Text;
        if (!string.IsNullOrEmpty(par) && par != "None") parent.TryAdd(tmpl.Name, par);
        var att = n.GetOrDefault<FName>("AttachToName").Text;
        if (!string.IsNullOrEmpty(att) && att != "None") socket[tmpl.Name] = att;
        foreach (var c in n.GetOrDefault<UObject[]>("ChildNodes") ?? [])
        {
            var ct = c?.GetOrDefault<UObject>("ComponentTemplate");
            if (ct != null) parent[ct.Name] = tmpl.Name;
        }
    }
    string Comp(string varName) => byName.ContainsKey(varName + "_GEN_VARIABLE") ? varName + "_GEN_VARIABLE" : varName;
    var comps = new List<Dictionary<string, object?>>();
    var meshes = new Dictionary<string, object>();
    var world = new Dictionary<string, Matrix4x4>();
    Matrix4x4 Local(UObject o)
    {
        var l = o.GetOrDefault("RelativeLocation", new FVector(0, 0, 0));
        var r = o.GetOrDefault("RelativeRotation", new FRotator(0, 0, 0));
        var s = o.GetOrDefault("RelativeScale3D", new FVector(1, 1, 1));
        return Matrix4x4.CreateScale((float)s.X, (float)s.Y, (float)s.Z) * Rot(r.Pitch, r.Yaw, r.Roll) * Matrix4x4.CreateTranslation((float)l.X, (float)l.Y, (float)l.Z);
    }
    Matrix4x4 World(UObject o, int depth = 0)
    {
        if (world.TryGetValue(o.Name, out var w)) return w;
        // the body (Mesh) is hull space: the frame every other placement in the workbench uses
        if (o.Name is "Mesh" or "Body" && !parent.ContainsKey(o.Name) || depth > 20) return world[o.Name] = Matrix4x4.Identity;
        var pn = parent.TryGetValue(o.Name, out var pp) ? Comp(pp) : "Mesh";
        var pm = byName.TryGetValue(pn, out var po) && po != o ? World(po, depth + 1) : Matrix4x4.Identity;
        return world[o.Name] = Local(o) * pm;
    }
    foreach (var o in exports)
    {
        if (o.Name.StartsWith("Default__") || o.Outer is not { } ou) continue;
        var isComp = o.Properties.Any(t => t.Name.Text is "RelativeLocation" or "StaticMesh" or "BoxExtent") || o.ExportType.Contains("CargoSpace");
        if (!isComp || o.ExportType is "SCS_Node" or "BodySetup") continue;
        var m = World(o);
        var (loc, rot, scl) = Decompose(m);
        var c = new Dictionary<string, object?>
        {
            ["name"] = o.Name, ["class"] = o.ExportType, ["outer"] = ou.Name,
            ["parent"] = parent.TryGetValue(o.Name, out var pa) ? pa : null, ["socket"] = socket.GetValueOrDefault(o.Name),
            ["loc"] = loc, ["rot"] = rot, ["scale"] = scl,
            ["visible"] = o.GetOrDefault("bVisible", true) && !o.GetOrDefault("bHiddenInGame", false),
        };
        if (o.Properties.Any(t => t.Name.Text == "BoxExtent")) { var b = o.GetOrDefault<FVector>("BoxExtent"); c["box_extent"] = new[] { b.X, b.Y, b.Z }; }
        if (o.ExportType.Contains("CargoSpace"))     // every property a cargo space sets, as text (bFixCargo, CargoSpaceType, ...)
            c["props"] = o.Properties.ToDictionary(t => t.Name.Text, t => t.Tag?.GenericValue?.ToString());
        var sm = o.GetOrDefault<FPackageIndex>("StaticMesh");
        if (sm != null && !sm.IsNull && sm.TryLoad<LodOnlyStaticMesh>(out var mesh))
        {
            var path = mesh.GetPathName();
            c["mesh"] = path;
            if (!meshes.ContainsKey(path)) meshes[path] = Geo(mesh);
        }
        comps.Add(c);
    }
    var gf = p.Files.TryGetValue(file, out var g) ? g : null;
    result[bp] = new { pak = (gf as CUE4Parse.UE4.VirtualFileSystem.VfsEntry)?.Vfs?.Name, components = comps, meshes };
    Console.Error.WriteLine($"{bp}: {comps.Count} components, {meshes.Count} meshes, from {(gf as CUE4Parse.UE4.VirtualFileSystem.VfsEntry)?.Vfs?.Name}");
}
File.WriteAllText(outPath, JsonSerializer.Serialize(result));

// CUE4Parse 1.2.2 (the last for .NET 8) reads usmap up to v3; the game's dumps are v4 (explicit enum values). v4 differs
// only in the enum block, so rewrite that: entry i = the name of value i (gaps get a placeholder name).
static string UsmapV3(string path)
{
    var b = File.ReadAllBytes(path);
    if (b[2] < 4) return path;
    if (b[3] != 0 || b[7] != 0) throw new Exception("usmap: only uncompressed, unversioned v4 is converted");
    var r = new BinaryReader(new MemoryStream(b, 16, b.Length - 16));
    var names = new List<byte[]>(); var n = r.ReadInt32();
    for (var i = 0; i < n; i++) { var len = r.ReadUInt16(); names.Add(r.ReadBytes(len)); }
    var gap = names.Count; names.Add("_"u8.ToArray());
    var enums = new MemoryStream(); var w = new BinaryWriter(enums); var ne = r.ReadInt32(); w.Write(ne);
    for (var i = 0; i < ne; i++)
    {
        w.Write(r.ReadInt32()); int cnt = r.ReadUInt16();
        var vals = new SortedDictionary<long, int>(); for (var j = 0; j < cnt; j++) { var v = r.ReadInt64(); vals[v] = r.ReadInt32(); }
        var dense = vals.Count > 0 && vals.Keys.First() >= 0 && vals.Keys.Last() < 4096;
        var list = dense ? Enumerable.Range(0, (int)vals.Keys.Last() + 1).Select(k => vals.TryGetValue(k, out var nm) ? nm : gap).ToList() : vals.Values.ToList();
        w.Write((ushort)list.Count); foreach (var x in list) w.Write(x);
    }
    var rest = r.ReadBytes((int)(r.BaseStream.Length - r.BaseStream.Position));
    var body = new MemoryStream(); var bw = new BinaryWriter(body);
    bw.Write(names.Count); foreach (var nm in names) { bw.Write((ushort)nm.Length); bw.Write(nm); }
    bw.Write(enums.ToArray()); bw.Write(rest);
    var o = new MemoryStream(); var ow = new BinaryWriter(o);
    ow.Write((ushort)0x30C4); ow.Write((byte)3); ow.Write(0); ow.Write((byte)0); ow.Write((uint)body.Length); ow.Write((uint)body.Length); ow.Write(body.ToArray());
    var outp = Path.Combine(Path.GetTempPath(), "refdump_v3_" + Path.GetFileName(path));
    File.WriteAllBytes(outp, o.ToArray()); return outp;
}

object Geo(LodOnlyStaticMesh mesh)
{
    if (mesh.LODs is not { Length: > 0 }) return new { error = "no LODs" };
    var lod = mesh.LODs.FirstOrDefault(l => l.PositionVertexBuffer != null && l.IndexBuffer != null && l.IndexBuffer.Length / 3 <= TriCap)
              ?? mesh.LODs.LastOrDefault(l => l.PositionVertexBuffer != null && l.IndexBuffer != null);
    if (lod == null) return new { error = "LODs carry no geometry" };
    var verts = lod.PositionVertexBuffer!.Verts;
    var pos = new float[verts.Length * 3];
    for (var i = 0; i < verts.Length; i++) { pos[i * 3] = verts[i].X; pos[i * 3 + 1] = verts[i].Y; pos[i * 3 + 2] = verts[i].Z; }
    var ib = new uint[lod.IndexBuffer!.Length]; for (var i = 0; i < ib.Length; i++) ib[i] = (uint)lod.IndexBuffer[i];
    var pb = new byte[pos.Length * 4]; Buffer.BlockCopy(pos, 0, pb, 0, pb.Length);
    var bb = new byte[ib.Length * 4]; Buffer.BlockCopy(ib, 0, bb, 0, bb.Length);
    return new { tris = ib.Length / 3, positions = Convert.ToBase64String(pb), indices = Convert.ToBase64String(bb) };
}

// UE FRotationMatrix (row vectors: v' = v * M), rows = the rotated X, Y, Z axes
static Matrix4x4 Rot(double pitch, double yaw, double roll)
{
    double P = pitch * Math.PI / 180, Y = yaw * Math.PI / 180, R = roll * Math.PI / 180;
    double SP = Math.Sin(P), CP = Math.Cos(P), SY = Math.Sin(Y), CY = Math.Cos(Y), SR = Math.Sin(R), CR = Math.Cos(R);
    return new Matrix4x4(
        (float)(CP * CY), (float)(CP * SY), (float)SP, 0,
        (float)(SR * SP * CY - CR * SY), (float)(SR * SP * SY + CR * CY), (float)(-SR * CP), 0,
        (float)(-(CR * SP * CY + SR * SY)), (float)(CY * SR - CR * SP * SY), (float)(CR * CP), 0,
        0, 0, 0, 1);
}

// FMatrix::Rotator + scale = row lengths
static (double[] loc, double[] rot, double[] scale) Decompose(Matrix4x4 m)
{
    var X = new Vector3(m.M11, m.M12, m.M13); var Yv = new Vector3(m.M21, m.M22, m.M23); var Z = new Vector3(m.M31, m.M32, m.M33);
    var s = new[] { X.Length(), Yv.Length(), Z.Length() };
    X = Vector3.Normalize(X); Yv = Vector3.Normalize(Yv); Z = Vector3.Normalize(Z);
    double pitch = Math.Atan2(X.Z, Math.Sqrt(X.X * X.X + X.Y * X.Y)) * 180 / Math.PI, yaw = Math.Atan2(X.Y, X.X) * 180 / Math.PI;
    var r0 = Rot(pitch, yaw, 0); var sy = new Vector3(r0.M21, r0.M22, r0.M23);
    double roll = Math.Atan2(Vector3.Dot(Z, sy), Vector3.Dot(Yv, sy)) * 180 / Math.PI;
    double R(double v) => Math.Round(v, 2);
    return (new[] { R(m.M41), R(m.M42), R(m.M43) }, new[] { R(pitch), R(yaw), R(roll) }, new[] { Math.Round(s[0], 4), Math.Round(s[1], 4), Math.Round(s[2], 4) });
}

// UStaticMesh.Deserialize (CUE4Parse master, UE5 cooked path) up to the LOD array; the rest is skipped
public class LodOnlyStaticMesh : UObject
{
    public FStaticMeshLODResources[]? LODs;
    public override void Deserialize(CUE4Parse.UE4.Assets.Readers.FAssetArchive Ar, long validPos)
    {
        base.Deserialize(Ar, validPos);
        _ = new CUE4Parse.UE4.Objects.Engine.FStripDataFlags(Ar);
        var cooked = Ar.ReadBoolean();
        _ = new FPackageIndex(Ar);                                       // BodySetup
        if (Ar.Versions["StaticMesh.HasNavCollision"]) _ = new FPackageIndex(Ar);
        _ = Ar.Read<FGuid>();                                            // LightingGuid
        _ = Ar.ReadArray(() => new FPackageIndex(Ar));                   // Sockets
        if (cooked)
        {
            if (Ar.Versions["StaticMesh.KeepMobileMinLODSettingOnDesktop"]) _ = Ar.Read<int>();
            try { LODs = Ar.ReadArray(() => new FStaticMeshLODResources(Ar)); } catch (Exception e) { Console.Error.WriteLine($"{Name}: {e.Message}"); }
        }
        Ar.Position = validPos;
    }
}
