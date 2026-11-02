// Capitalist Economy -- version.dll proxy for Motor Town.
//
// Stage 1 (this file): READ-ONLY probe. Finds UE's object table and name pool
// by their shape (no byte signatures, so a game update does not break it),
// resolves MTCargo's fields by reflection name, and logs every live cargo:
// key, weight, straight-line km, and both halves of Net_Payment. Nothing in the
// game is written. The log decides the shadow-value rule before stage 2 writes.

#include <windows.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <cmath>
#include <string>
#include <unordered_map>
#include <vector>

// ---- version.dll forwarding: every export goes to the real system DLL ----
#define FWD(n) __pragma(comment(linker, "/export:" #n "=C:\\Windows\\System32\\version." #n))
FWD(GetFileVersionInfoA) FWD(GetFileVersionInfoByHandle) FWD(GetFileVersionInfoExA)
FWD(GetFileVersionInfoExW) FWD(GetFileVersionInfoSizeA) FWD(GetFileVersionInfoSizeExA)
FWD(GetFileVersionInfoSizeExW) FWD(GetFileVersionInfoSizeW) FWD(GetFileVersionInfoW)
FWD(VerFindFileA) FWD(VerFindFileW) FWD(VerInstallFileA) FWD(VerInstallFileW)
FWD(VerLanguageNameA) FWD(VerLanguageNameW) FWD(VerQueryValueA) FWD(VerQueryValueW)

static FILE* g_log;
static HMODULE g_self;
static void logf(const char* fmt, ...) {
    if (!g_log) return;
    SYSTEMTIME t; GetLocalTime(&t);
    fprintf(g_log, "%02d:%02d:%02d ", t.wHour, t.wMinute, t.wSecond);
    va_list a; va_start(a, fmt); vfprintf(g_log, fmt, a); va_end(a);
    fputc('\n', g_log); fflush(g_log);
}

// Every read of game memory goes through here: a stale pointer is a skipped
// value, never a crash.
static bool rd(uintptr_t p, void* out, size_t n) {
    if (p < 0x10000) return false;
    __try { memcpy(out, (const void*)p, n); return true; }
    __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}
static bool wr(uintptr_t p, const void* in, size_t n) {
    if (p < 0x10000) return false;
    __try { memcpy((void*)p, in, n); return true; }
    __except (EXCEPTION_EXECUTE_HANDLER) { return false; }
}
template <class T> static T get(uintptr_t p, T def = T{}) { T v; return rd(p, &v, sizeof v) ? v : def; }

// ---- sections of the game exe ----
struct Range { uintptr_t lo, hi; };
static Range section(const char* want) {
    auto base = (uintptr_t)GetModuleHandleW(nullptr);
    auto nt = (IMAGE_NT_HEADERS*)(base + ((IMAGE_DOS_HEADER*)base)->e_lfanew);
    auto s = IMAGE_FIRST_SECTION(nt);
    for (int i = 0; i < nt->FileHeader.NumberOfSections; i++, s++)
        if (!strncmp((const char*)s->Name, want, 8))
            return { base + s->VirtualAddress, base + s->VirtualAddress + s->Misc.VirtualSize };
    return { 0, 0 };
}

// ---- FName pool: Blocks[0] begins with the entries "None", "ByteProperty" ----
static uintptr_t g_blocks;  // address of FNameEntryAllocator::Blocks[]

static bool isNoneBlock(uintptr_t b) {
    char e[24];
    if (!rd(b, e, sizeof e)) return false;
    uint16_t h0 = *(uint16_t*)e, h1 = *(uint16_t*)(e + 6);
    return (h0 >> 6) == 4 && !(h0 & 1) && !memcmp(e + 2, "None", 4)
        && (h1 >> 6) == 12 && !memcmp(e + 8, "ByteProperty", 12);
}
static bool findNamePool() {
    Range d = section(".data");
    for (uintptr_t a = d.lo; a + 8 <= d.hi; a += 8)
        if (isNoneBlock(get<uintptr_t>(a))) { g_blocks = a; return true; }
    return false;
}
static std::string name(uint32_t idx) {
    uintptr_t blk = get<uintptr_t>(g_blocks + 8ull * (idx >> 16));
    uintptr_t e = blk + 2ull * (idx & 0xFFFF);
    uint16_t h = get<uint16_t>(e);
    int len = h >> 6;
    if (!blk || len <= 0 || len > 1024) return {};
    std::string s(len, '\0');
    if (h & 1) {  // wide entry: narrow it for the log
        for (int i = 0; i < len; i++) s[i] = (char)get<uint16_t>(e + 2 + 2ull * i);
    } else if (!rd(e + 2, s.data(), len)) return {};
    return s;
}

// ---- GUObjectArray: found by its own invariants ----
// FChunkedFixedUObjectArray { Item** Objects; Item* Prealloc; int Max, Num, MaxChunks, NumChunks; }
static uintptr_t g_chunks; static int g_stride;
static uintptr_t g_numAddr;
constexpr int kChunk = 64 * 1024;

// UObjectBase: vtable, Flags, InternalIndex, Class, Name, Outer
constexpr int oFlags = 0x08, oIndex = 0x0C, oClass = 0x10, oName = 0x18, oOuter = 0x20;

static bool findObjectArray() {
    Range d = section(".data");
    for (uintptr_t a = d.lo; a + 0x20 <= d.hi; a += 8) {
        int mx = get<int>(a + 0x10), num = get<int>(a + 0x14), mc = get<int>(a + 0x18), nc = get<int>(a + 0x1C);
        if (mx < 100000 || num < 1000 || num > mx || mc != (mx + kChunk - 1) / kChunk || nc < 1 || nc > mc) continue;
        uintptr_t chunks = get<uintptr_t>(a), c0 = get<uintptr_t>(chunks);
        if (!c0) continue;
        for (int stride : { 24, 16, 32 }) {  // FUObjectItem size varies by engine version
            int ok = 0;
            for (int i = 1; i < 64; i++) {
                uintptr_t o = get<uintptr_t>(c0 + (uintptr_t)i * stride);
                if (o && get<int>(o + oIndex, -1) == i) ok++;
            }
            if (ok > 50) { g_chunks = chunks; g_stride = stride; g_numAddr = a + 0x14; return true; }
        }
    }
    return false;
}
static int numObjects() { return get<int>(g_numAddr); }
static uintptr_t object(int i) {
    uintptr_t c = get<uintptr_t>(g_chunks + 8ull * (i / kChunk));
    return c ? get<uintptr_t>(c + (uintptr_t)(i % kChunk) * g_stride) : 0;
}
static std::string objName(uintptr_t o) { return name(get<uint32_t>(o + oName)); }
static uintptr_t findObject(const char* cls, const char* nm, const char* outer) {
    for (int i = 0, n = numObjects(); i < n; i++) {
        uintptr_t o = object(i);
        if (o && objName(o) == nm && objName(get<uintptr_t>(o + oClass)) == cls
            && objName(get<uintptr_t>(o + oOuter)) == outer) return o;
    }
    return 0;
}

// ---- reflection: UStruct / FField offsets detected, not assumed ----
static int oSuper = -1, oChildProps = -1, fNext = -1, fName = -1, fOffset = -1;

// Any of these names proves a pointer is one of MTCargo's FFields. A set, not
// "the first property", because declaration order is not guaranteed.
static bool cargoField(const std::string& s) {
    static const char* k[] = { "bCanPickup", "bCanAutoload", "Mesh", "Net_CargoKey", "Net_Weight", "Net_Damage",
        "Net_Payment", "Net_SingleCargoPayment", "Net_DeliveryId", "Net_DestinationLocation",
        "Net_SenderAbsoluteLocation", "EmptyContainerMass", "Marker", "DroppedMarker" };
    for (auto n : k) if (s == n) return true;
    return false;
}

static void hexdump(const char* what, uintptr_t p, int n) {
    for (int i = 0; i < n; i += 8) {
        uintptr_t v = get<uintptr_t>(p + i);
        logf("  %s+%02x = %016llx  %s", what, i, v, name(get<uint32_t>(p + i)).c_str());
    }
}

static bool learnLayout(uintptr_t cargoCls, uintptr_t actorCls, bool verbose) {
    for (int s = 0x28; s <= 0x80 && oSuper < 0; s += 8)
        if (actorCls && get<uintptr_t>(cargoCls + s) == actorCls) oSuper = s;
    for (int c = 0x28; c <= 0xC0 && oChildProps < 0; c += 8) {
        uintptr_t f = get<uintptr_t>(cargoCls + c);
        for (int n = 0x08; n <= 0x48 && f; n += 4)
            if (cargoField(name(get<uint32_t>(f + n)))) { oChildProps = c; fName = n; break; }
    }
    if (oSuper < 0 || oChildProps < 0) {
        if (verbose) hexdump("MTCargo", cargoCls, 0xC8);
        return false;
    }
    // Next: the offset whose chain visits the most MTCargo field names
    uintptr_t first = get<uintptr_t>(cargoCls + oChildProps);
    int best = 0;
    for (int x = 0x08; x <= 0x40; x += 8) {
        int hits = 0;
        for (uintptr_t f = first; f && hits < 64; f = get<uintptr_t>(f + x)) {
            if (!cargoField(name(get<uint32_t>(f + fName))) && hits == 0 && f != first) break;
            hits++;
        }
        if (hits > best) { best = hits; fNext = x; }
    }
    logf("layout: super+%x childprops+%x name+%x next+%x walks %d fields", oSuper, oChildProps, fName, fNext, best);
    if (best < 10 && verbose) hexdump("FField", first, 0x60);
    return best >= 10;
}
static std::unordered_map<std::string, uintptr_t> fields(uintptr_t cls) {
    std::unordered_map<std::string, uintptr_t> m;
    for (uintptr_t f = get<uintptr_t>(cls + oChildProps); f && m.size() < 512; f = get<uintptr_t>(f + fNext))
        m[name(get<uint32_t>(f + fName))] = f;
    return m;
}
// Offset_Internal: the int32 at which Net_Payment sits exactly 16 bytes past
// Net_SingleCargoPayment (two adjacent MTShadowedInt64) -- unique in practice.
static bool learnOffset(std::unordered_map<std::string, uintptr_t>& m) {
    uintptr_t a = m["Net_SingleCargoPayment"], b = m["Net_Payment"], w = m["Net_Weight"], d = m["Net_Damage"];
    if (!a || !b || !w || !d) return false;
    for (int x = 0x20; x <= 0x80; x += 4) {
        int pa = get<int>(a + x), pb = get<int>(b + x), pw = get<int>(w + x), pd = get<int>(d + x);
        if (pa > 0x200 && pb == pa + 16 && pd == pw + 4) { fOffset = x; return true; }
    }
    hexdump("Net_Payment", b, 0x80);
    return false;
}

static bool isA(uintptr_t cls, uintptr_t target) {
    for (int i = 0; cls && i < 32; i++, cls = get<uintptr_t>(cls + oSuper))
        if (cls == target) return true;
    return false;
}


// ---- full FName (base + _N suffix) ----
static std::string fname(uintptr_t at) {
    std::string s = name(get<uint32_t>(at));
    int num = get<int>(at + 4);
    if (num > 0) s += "_" + std::to_string(num - 1);
    return s;
}

// ---- .usmap export (version 4, uncompressed: what UAssetAPI and our tools read) ----
// Walks every loaded UStruct/UClass/UEnum, like UE4SS's generator, so a game update
// no longer waits on anyone else's dump.
struct Usmap {
    std::vector<std::string> names; std::unordered_map<std::string, int> idx;
    std::string body;
    int D = -1, enumNames = -1;            // FProperty subclass data start, UEnum::Names
    uintptr_t enumCls = 0, structCls = 0, funcCls = 0;
    std::unordered_map<std::string, int> unknownTypes;
    int n(const std::string& s) {
        auto it = idx.find(s); if (it != idx.end()) return it->second;
        idx[s] = (int)names.size(); names.push_back(s); return (int)names.size() - 1;
    }
    template <class T> void put(T v) { body.append((const char*)&v, sizeof v); }
    static std::string fieldClass(uintptr_t f) { return name(get<uint32_t>(get<uintptr_t>(f + 8))); }
    void type(uintptr_t f, int depth = 0) {
        static const std::unordered_map<std::string, uint8_t> ids = {
            {"ByteProperty",0},{"BoolProperty",1},{"IntProperty",2},{"FloatProperty",3},{"ObjectProperty",4},
            {"ObjectPtrProperty",4},{"ClassProperty",4},{"ClassPtrProperty",4},{"NameProperty",5},{"DelegateProperty",6},
            {"DoubleProperty",7},{"ArrayProperty",8},{"StructProperty",9},{"StrProperty",10},{"TextProperty",11},
            {"InterfaceProperty",12},{"MulticastDelegateProperty",13},{"MulticastInlineDelegateProperty",13},
            {"MulticastSparseDelegateProperty",13},{"WeakObjectProperty",14},{"LazyObjectProperty",15},
            {"AssetObjectProperty",16},{"SoftObjectProperty",17},{"SoftClassProperty",17},{"UInt64Property",18},
            {"UInt32Property",19},{"UInt16Property",20},{"Int64Property",21},{"Int16Property",22},{"Int8Property",23},
            {"MapProperty",24},{"SetProperty",25},{"EnumProperty",26},{"FieldPathProperty",27},{"OptionalProperty",28},
            {"Utf8StrProperty",29},{"AnsiStrProperty",30} };
        std::string c = f && depth < 8 ? fieldClass(f) : "";
        auto it = ids.find(c);
        if (it == ids.end()) { unknownTypes[c]++; put<uint8_t>(0xFF); return; }
        uint8_t id = it->second;
        if (id == 0) {  // an enum-typed byte is written as EnumProperty(ByteProperty, Enum)
            uintptr_t e = get<uintptr_t>(f + D);
            if (e && isA(get<uintptr_t>(e + oClass), enumCls)) { put<uint8_t>(26); put<uint8_t>(0); put<int>(n(fname(e + oName))); }
            else put<uint8_t>(0);
            return;
        }
        put<uint8_t>(id);
        switch (id) {
        case 9: put<int>(n(fname(get<uintptr_t>(f + D) + oName))); break;
        case 8: type(get<uintptr_t>(f + D + 8), depth + 1); break;  // FArrayProperty: ArrayFlags, then Inner
        case 25: case 28: type(get<uintptr_t>(f + D), depth + 1); break;
        case 24: type(get<uintptr_t>(f + D), depth + 1); type(get<uintptr_t>(f + D + 8), depth + 1); break;
        case 26: type(get<uintptr_t>(f + D), depth + 1); put<int>(n(fname(get<uintptr_t>(f + D + 8) + oName))); break;
        }
    }
    bool write(const wchar_t* path, int& nEnums, int& nStructs) {
        std::vector<uintptr_t> enums, structs;
        for (int i = 0, c = numObjects(); i < c; i++) {
            uintptr_t o = object(i);
            if (!o || (get<uint32_t>(o + oFlags) & 0x10)) continue;
            uintptr_t k = get<uintptr_t>(o + oClass);
            if (isA(k, enumCls)) enums.push_back(o);
            else if (isA(k, structCls) && !isA(k, funcCls)) structs.push_back(o);
        }
        put<int>((int)enums.size());
        for (uintptr_t e : enums) {
            put<int>(n(fname(e + oName)));
            uintptr_t data = get<uintptr_t>(e + enumNames); int cnt = get<int>(e + enumNames + 8);
            if (cnt < 0 || cnt > 32767) cnt = 0;
            put<int16_t>((int16_t)cnt);
            for (int j = 0; j < cnt; j++) {
                std::string v = fname(data + 16ull * j);
                auto sep = v.rfind("::"); if (sep != std::string::npos) v = v.substr(sep + 2);
                put<int64_t>(get<int64_t>(data + 16ull * j + 8)); put<int>(n(v));
            }
        }
        put<int>((int)structs.size());
        for (uintptr_t st : structs) {
            put<int>(n(fname(st + oName)));
            uintptr_t sup = get<uintptr_t>(st + oSuper);
            put<int>(sup ? n(fname(sup + oName)) : -1);
            std::vector<uintptr_t> props;
            for (uintptr_t f = get<uintptr_t>(st + oChildProps); f && props.size() < 4096; f = get<uintptr_t>(f + fNext)) props.push_back(f);
            int total = 0;
            for (uintptr_t f : props) { int d = get<int>(f + 0x30); total += d > 0 && d < 256 ? d : 1; }
            put<uint16_t>((uint16_t)total); put<uint16_t>((uint16_t)props.size());
            int at = 0;
            for (uintptr_t f : props) {
                int d = get<int>(f + 0x30); if (d <= 0 || d >= 256) d = 1;
                put<uint16_t>((uint16_t)at); put<uint8_t>((uint8_t)d); put<int>(n(fname(f + fName)));
                type(f); at += d;
            }
        }
        nEnums = (int)enums.size(); nStructs = (int)structs.size();
        std::string out, nm;
        uint32_t count = (uint32_t)names.size(); nm.append((const char*)&count, 4);
        for (auto& s2 : names) { int16_t l = (int16_t)s2.size(); nm.append((const char*)&l, 2); nm += s2; }
        std::string payload = nm + body;
        uint32_t sz = (uint32_t)payload.size();
        out += "\xC4\x30"; out += (char)4;                // magic, version ExplicitEnumValues
        int32_t noVer = 0; out.append((const char*)&noVer, 4);
        out += (char)0;                                   // no compression
        out.append((const char*)&sz, 4); out.append((const char*)&sz, 4);
        out += payload;
        FILE* fp = _wfopen(path, L"wb");
        if (!fp) return false;
        fwrite(out.data(), 1, out.size(), fp); fclose(fp);
        return true;
    }
};

static void dumpMappings(std::unordered_map<std::string, uintptr_t>& cargoFields) {
    Usmap u;
    u.enumCls = findObject("Class", "Enum", "/Script/CoreUObject");
    u.structCls = findObject("Class", "Struct", "/Script/CoreUObject");
    u.funcCls = findObject("Class", "Function", "/Script/CoreUObject");
    // FProperty subclass data: where Net_Payment's struct pointer sits
    uintptr_t np = cargoFields["Net_Payment"];
    for (int x = 0x48; x <= 0xA0 && u.D < 0; x += 8)
        if (fname(get<uintptr_t>(np + x) + oName) == "MTShadowedInt64") u.D = x;
    // UEnum::Names: a TArray<TPair<FName,int64>> whose entries include "Flatbed"
    uintptr_t eSpace = findObject("Enum", "EMTCargoSpaceType", "/Script/MotorTown");
    for (int x = 0x30; x <= 0x80 && u.enumNames < 0 && eSpace; x += 8) {
        uintptr_t data = get<uintptr_t>(eSpace + x); int cnt = get<int>(eSpace + x + 8);
        for (int j = 0; j < cnt && j < 64; j++)
            if (fname(data + 16ull * j).find("Flatbed") != std::string::npos) { u.enumNames = x; break; }
    }
    logf("mappings: enum %p struct %p function %p | property data+%x, enum names+%x, Net_Payment is %s ArrayDim %d ElementSize %d",
         (void*)u.enumCls, (void*)u.structCls, (void*)u.funcCls, u.D, u.enumNames,
         Usmap::fieldClass(np).c_str(), get<int>(np + 0x30), get<int>(np + 0x34));
    if (!u.enumCls || !u.structCls || !u.funcCls || u.D < 0 || u.enumNames < 0) { logf("mappings: FAILED, layout not recognised"); return; }
    wchar_t path[MAX_PATH]; GetModuleFileNameW(g_self, path, MAX_PATH);
    wcscpy(wcsrchr(path, L'\\') + 1, L"Mappings.usmap");
    int ne = 0, ns = 0;
    bool ok = u.write(path, ne, ns);
    logf("mappings: %s Mappings.usmap: %d enums, %d structs, %zu names", ok ? "wrote" : "FAILED to write", ne, ns, u.names.size());
    for (auto& kv : u.unknownTypes) logf("mappings: unknown property type '%s' x%d", kv.first.c_str(), kv.second);
}

// Read-only probe for the despawn plugin: every UFunction whose name mentions
// Despawn (with its owner class and parameters), and every vehicle with its
// class, vehicle id and owner.
static void probeVehicles() {
    uintptr_t funcCls = findObject("Class", "Function", "/Script/CoreUObject");
    uintptr_t vehCls = findObject("Class", "MTVehicle", "/Script/MotorTown");
    auto vf = fields(vehCls);
    auto offOf = [&](const char* n) { return vf[n] ? get<int>(vf[n] + fOffset) : -1; };
    int oVid = offOf("Net_VehicleId"), oNick = offOf("Net_AccountNickname"), oOwnerPS = offOf("Net_OwnerPlayerState");
    for (int i = 0, n = numObjects(); i < n; i++) {
        uintptr_t o = object(i);
        if (!o || get<uintptr_t>(o + oClass) != funcCls) continue;
        std::string fn = fname(o + oName);
        if (fn.find("espawn") == std::string::npos && fn.find("Despawn") == std::string::npos) continue;
        std::string params;
        for (uintptr_t f = get<uintptr_t>(o + oChildProps); f && params.size() < 400; f = get<uintptr_t>(f + fNext))
            params += fname(f + fName) + ":" + name(get<uint32_t>(get<uintptr_t>(f + 8))) + " ";
        logf("despawn fn: %s::%s ( %s)", fname(get<uintptr_t>(o + oOuter) + oName).c_str(), fn.c_str(), params.c_str());
    }
    for (int i = 0, n = numObjects(); i < n; i++) {
        uintptr_t o = object(i);
        if (!o || (get<uint32_t>(o + oFlags) & 0x10) || !isA(get<uintptr_t>(o + oClass), vehCls)) continue;
        std::wstring nick;
        uintptr_t s = oNick >= 0 ? get<uintptr_t>(o + oNick) : 0; int len = oNick >= 0 ? get<int>(o + oNick + 8) : 0;
        for (int k = 0; s && k < len - 1 && k < 64; k++) nick += (wchar_t)get<uint16_t>(s + 2ull * k);
        logf("vehicle: class %-28s id %10lld owner '%ls' ownerPS %p  (%s)", fname(get<uintptr_t>(o + oClass) + oName).c_str(),
             oVid >= 0 ? get<int64_t>(o + oVid) : -1, nick.c_str(), (void*)(oOwnerPS >= 0 ? get<uintptr_t>(o + oOwnerPS) : 0),
             fname(o + oName).c_str());
    }
}


// ================================================================ despawn plugin
// Ctrl+F10: despawn every vehicle you own that is not a camper (class Campy_C or
// a subclass of it). Uses the game's own ServerDespawnVehicle -- the vehicle list's
// Despawn button -- so vehicles go back to your list, nothing is deleted.
// Runs on the game thread: ProcessEvent is hooked by swapping its vtable slot.

typedef void(__fastcall* ProcessEventFn)(uintptr_t self, uintptr_t func, void* parms, uintptr_t r9);
static ProcessEventFn g_pe;
static DWORD g_gameThread;
static volatile LONG g_despawnPending;
static int g_peIndex = -1;

static bool inText(uintptr_t a) { Range t = section(".text"); return a >= t.lo && a < t.hi; }

// ProcessEvent is the vtable entry whose code tests UFunction::FunctionFlags for both
// FUNC_Native (0x400) and FUNC_HasOutParms (0x400000) at the same offset.
static int findProcessEvent(uintptr_t anyObject) {
    uintptr_t vt = get<uintptr_t>(anyObject);
    for (int i = 0; i < 0x180; i++) {
        uintptr_t fn = get<uintptr_t>(vt + 8ull * i);
        if (!inText(fn)) break;
        for (int j = 0; j < 2 && get<uint8_t>(fn) == 0xE9; j++) fn = fn + 5 + get<int32_t>(fn + 1);
        uint8_t code[0x400];
        if (!rd(fn, code, sizeof code)) continue;
        int dNative = -1, dOut = -2;
        for (int k = 0; k + 10 <= (int)sizeof code; k++) {
            if (code[k] != 0xF7) continue;
            uint8_t m = code[k + 1];
            if ((m >> 6) != 2 || ((m >> 3) & 7) != 0 || (m & 7) == 4) continue;  // test [reg+disp32], imm32
            int32_t disp = *(int32_t*)(code + k + 2); uint32_t imm = *(uint32_t*)(code + k + 6);
            if (imm == 0x400) dNative = disp;
            if (imm == 0x400000) dOut = disp;
        }
        if (dNative == dOut && dNative > 0x40 && dNative < 0x200) return i;
    }
    return -1;
}

static void doDespawn();

static void __fastcall hookPE(uintptr_t self, uintptr_t func, void* parms, uintptr_t r9) {
    if (g_despawnPending && GetCurrentThreadId() == g_gameThread && InterlockedExchange(&g_despawnPending, 0))
        doDespawn();
    g_pe(self, func, parms, r9);
}

// Swap every vtable slot in .rdata that points at ProcessEvent: classes that do not
// override it all share the one function, so the game thread hits the hook each frame.
static int installHook(uintptr_t anyObject) {
    g_peIndex = findProcessEvent(anyObject);
    if (g_peIndex < 0) return 0;
    g_pe = (ProcessEventFn)get<uintptr_t>(get<uintptr_t>(anyObject) + 8ull * g_peIndex);
    Range r = section(".rdata");
    int n = 0;
    for (uintptr_t a = r.lo; a + 8 <= r.hi; a += 8) {
        if (get<uintptr_t>(a) != (uintptr_t)g_pe) continue;
        DWORD old;
        if (!VirtualProtect((void*)a, 8, PAGE_READWRITE, &old)) continue;
        *(uintptr_t*)a = (uintptr_t)&hookPE;
        VirtualProtect((void*)a, 8, old, &old);
        n++;
    }
    return n;
}

static int iniInt(const wchar_t* sec, const wchar_t* key, int def) {
    wchar_t ini[MAX_PATH], b[64];
    GetModuleFileNameW(g_self, ini, MAX_PATH); wcscpy(wcsrchr(ini, L'\\') + 1, L"capitalist_economy.ini");
    if (!GetPrivateProfileStringW(sec, key, L"", b, 64, ini)) {
        swprintf(b, 64, L"%d", def); WritePrivateProfileStringW(sec, key, b, ini); return def;
    }
    return _wtoi(b);
}

static int fieldOffset(uintptr_t cls, const char* n) {
    for (; cls; cls = get<uintptr_t>(cls + oSuper)) {  // walk up: inherited properties live on the super
        auto fm = fields(cls);
        if (fm[n]) return get<int>(fm[n] + fOffset);
    }
    return -1;
}

static bool classIs(uintptr_t cls, const char* prefix) {
    for (int i = 0; cls && i < 32; i++, cls = get<uintptr_t>(cls + oSuper))
        if (fname(cls + oName).rfind(prefix, 0) == 0) return true;
    return false;
}

static void doDespawn() {
    uintptr_t pcCls = findObject("Class", "PlayerController", "/Script/Engine");
    uintptr_t vehCls = findObject("Class", "MTVehicle", "/Script/MotorTown");
    uintptr_t funcCls = findObject("Class", "Function", "/Script/CoreUObject");
    uintptr_t pc = 0;
    for (int i = 0, n = numObjects(); i < n && !pc; i++) {
        uintptr_t o = object(i);
        if (o && !(get<uint32_t>(o + oFlags) & 0x10) && isA(get<uintptr_t>(o + oClass), pcCls)) pc = o;
    }
    if (!pc) { logf("despawn: no player controller"); return; }
    uintptr_t fn = 0;
    for (int i = 0, n = numObjects(); i < n && !fn; i++) {
        uintptr_t o = object(i);
        if (o && get<uintptr_t>(o + oClass) == funcCls && fname(o + oName) == "ServerDespawnVehicle"
            && isA(get<uintptr_t>(pc + oClass), get<uintptr_t>(o + oOuter))) fn = o;
    }
    if (!fn) { logf("despawn: ServerDespawnVehicle not found on %s", fname(get<uintptr_t>(pc + oClass) + oName).c_str()); return; }

    // the parameter list, read from the function itself
    struct Param { std::string name, type; int off; };
    std::vector<Param> params;
    for (uintptr_t f = get<uintptr_t>(fn + oChildProps); f; f = get<uintptr_t>(f + fNext))
        params.push_back({ fname(f + fName), name(get<uint32_t>(get<uintptr_t>(f + 8))), get<int>(f + fOffset) });
    int psize = get<int>(fn + oChildProps + 8);
    std::string sig; for (auto& q : params) sig += q.name + ":" + q.type + " ";
    logf("despawn: %s::ServerDespawnVehicle( %s) size %d", fname(get<uintptr_t>(pc + oClass) + oName).c_str(), sig.c_str(), psize);
    for (auto& q : params)
        if (q.type != "ObjectProperty" && q.type != "Int64Property" && q.type != "BoolProperty") {
            logf("despawn: ABORT, parameter %s is %s -- not something I know how to fill", q.name.c_str(), q.type.c_str());
            return;
        }

    int oPS = fieldOffset(get<uintptr_t>(pc + oClass), "PlayerState");
    uintptr_t myPS = oPS >= 0 ? get<uintptr_t>(pc + oPS) : 0;
    int oOwnerPS = fieldOffset(vehCls, "Net_OwnerPlayerState"), oVid = fieldOffset(vehCls, "Net_VehicleId");
    if (!myPS || oOwnerPS < 0 || oVid < 0) { logf("despawn: ABORT, player state %p owner+%x id+%x", (void*)myPS, oOwnerPS, oVid); return; }

    std::vector<uintptr_t> mine;
    int campers = 0, others = 0;
    for (int i = 0, n = numObjects(); i < n; i++) {
        uintptr_t o = object(i);
        if (!o || (get<uint32_t>(o + oFlags) & 0x10) || !isA(get<uintptr_t>(o + oClass), vehCls)) continue;
        if (get<uintptr_t>(o + oOwnerPS) != myPS) { others++; continue; }
        if (classIs(get<uintptr_t>(o + oClass), "Campy")) {
            campers++;
            logf("despawn: keep  %-28s id %lld (camper)", fname(get<uintptr_t>(o + oClass) + oName).c_str(), get<int64_t>(o + oVid));
            continue;
        }
        mine.push_back(o);
    }
    logf("despawn: %zu of yours to despawn, %d campers kept, %d vehicles not yours untouched", mine.size(), campers, others);
    std::vector<uint8_t> buf(psize > 0 ? psize : 0);
    for (uintptr_t v : mine) {
        std::fill(buf.begin(), buf.end(), 0);
        int64_t vid = get<int64_t>(v + oVid);
        for (auto& q : params) {
            if (q.off < 0 || q.off + 8 > psize) continue;
            if (q.type == "ObjectProperty") memcpy(buf.data() + q.off, &v, 8);
            else if (q.type == "Int64Property" && q.name.find("Id") != std::string::npos) memcpy(buf.data() + q.off, &vid, 8);
            // anything else (Cost) stays 0: despawning through the plugin is free
        }
        logf("despawn: -> %-28s id %lld", fname(get<uintptr_t>(v + oClass) + oName).c_str(), vid);
        g_pe(pc, fn, buf.data(), 0);
    }
    logf("despawn: done");
}

static DWORD WINAPI hotkeys(LPVOID) {
    bool down = false;
    for (;;) {
        Sleep(50);
        bool now = (GetAsyncKeyState(VK_CONTROL) & 0x8000) && (GetAsyncKeyState(VK_F10) & 0x8000);
        if (now && !down && g_pe) { InterlockedExchange(&g_despawnPending, 1); logf("despawn: Ctrl+F10 pressed"); }
        down = now;
    }
}

static DWORD WINAPI probe(LPVOID) {
    logf("Capitalist Economy loaded: pay by straight line, weight, size and fragility; mappings export");
    while (!findNamePool()) Sleep(1000);
    logf("name pool at +0x%llx", g_blocks - (uintptr_t)GetModuleHandleW(nullptr));
    while (!findObjectArray()) Sleep(1000);
    logf("object array found, stride %d, %d objects", g_stride, numObjects());

    uintptr_t cargo = 0, actor = 0;
    while (!(cargo = findObject("Class", "MTCargo", "/Script/MotorTown"))) Sleep(2000);
    actor = findObject("Class", "Actor", "/Script/Engine");
    // The class exists before its fields are linked; wait for them (up to ~5 min).
    for (int tries = 0; !learnLayout(cargo, actor, tries == 150); tries++) {
        if (tries == 150) { logf("FAILED: UStruct/FField layout not recognised"); return 0; }
        oSuper = oChildProps = fNext = fName = -1;
        Sleep(2000);
    }
    auto m = fields(cargo);
    if (!learnOffset(m)) { logf("FAILED: property Offset_Internal not found (%zu fields)", m.size()); return 0; }
    auto off = [&](const char* n) { return get<int>(m[n] + fOffset); };
    int oKey = off("Net_CargoKey"), oW = off("Net_Weight"), oDmg = off("Net_Damage"), oId = off("Net_DeliveryId");
    int oDst = off("Net_DestinationLocation"), oSrc = off("Net_SenderAbsoluteLocation");
    int oOne = off("Net_SingleCargoPayment"), oPay = off("Net_Payment");
    logf("layout: super+%x props+%x next+%x name+%x offset+%x | %zu MTCargo fields", oSuper, oChildProps, fNext, fName, fOffset, m.size());
    logf("offsets: key %x weight %x dmg %x id %x dst %x src %x single %x pay %x", oKey, oW, oDmg, oId, oDst, oSrc, oOne, oPay);

    auto offOf = [](std::unordered_map<std::string, uintptr_t>& fm, const char* n) { return fm[n] ? get<int>(fm[n] + fOffset) : -1; };

    // ---- the job list: MTDeliverySystem.Deliveries is a TArray<MTDelivery> ----
    uintptr_t sysCls = findObject("Class", "MTDeliverySystem", "/Script/MotorTown");
    uintptr_t delStruct = findObject("ScriptStruct", "MTDelivery", "/Script/MotorTown");
    auto sm = fields(sysCls); auto dm = fields(delStruct);
    int oDeliveries = offOf(sm, "Deliveries"), dId = offOf(dm, "ID"), dPath = offOf(dm, "PathDistance");
    int dSize = get<int>(delStruct + oChildProps + 8);  // UStruct::PropertiesSize follows ChildProperties
    logf("jobs: deliveries+%x | MTDelivery size %x id+%x path+%x", oDeliveries, dSize, dId, dPath);
    bool jobsOk = oDeliveries >= 0 && dSize > 0 && dId >= 0 && dPath >= 0;
    if (!jobsOk) logf("FAILED: job list layout -- pay stays vanilla");

    // ---- mass and size of the cargo mesh, by reflection ----
    auto pc = fields(findObject("Class", "PrimitiveComponent", "/Script/Engine"));
    auto smc = fields(findObject("Class", "StaticMeshComponent", "/Script/Engine"));
    auto smesh = fields(findObject("Class", "StaticMesh", "/Script/Engine"));
    auto body = fields(findObject("ScriptStruct", "BodyInstance", "/Script/Engine"));
    auto bounds = fields(findObject("ScriptStruct", "BoxSphereBounds", "/Script/CoreUObject"));
    int oMesh = offOf(m, "Mesh"), oBody = offOf(pc, "BodyInstance"), oMass = offOf(body, "MassInKgOverride");
    int oStatic = offOf(smc, "StaticMesh"), oExt = offOf(smesh, "ExtendedBounds"), oBox = offOf(bounds, "BoxExtent");
    logf("mesh: mesh+%x body+%x mass+%x static+%x extbounds+%x boxextent+%x", oMesh, oBody, oMass, oStatic, oExt, oBox);

    // ---- cargo rows, read from the loaded tables (any mod's edits included) ----
    struct Row { float perKm = 0, fragile = 0; int flags = 0; };
    std::unordered_map<uint32_t, Row> rows;  // FName index -> row
    auto loadRows = [&]() {
        for (int i = 0, n = numObjects(); i < n; i++) {
            uintptr_t t = object(i);
            if (!t || (get<uint32_t>(t + oFlags) & 0x10) || objName(get<uintptr_t>(t + oClass)) != "DataTable") continue;
            if (objName(t).rfind("Cargos", 0) != 0) continue;
            // RowStruct: first pointer to a ScriptStruct; RowMap (TMap<FName, uint8*>) right after it
            int rs = -1; uintptr_t st = 0;
            for (int x = 0x28; x <= 0x48 && rs < 0; x += 8) {
                uintptr_t q = get<uintptr_t>(t + x);
                if (q && objName(get<uintptr_t>(q + oClass)) == "ScriptStruct") { rs = x; st = q; }
            }
            if (rs < 0) continue;
            auto rf = fields(st);
            int rPer = offOf(rf, "PaymentPer1Km"), rFrag = offOf(rf, "Fragile"), rFlags = offOf(rf, "CargoFlags");
            uintptr_t el = get<uintptr_t>(t + rs + 8); int num = get<int>(t + rs + 16);
            int got = 0;
            for (int j = 0; j < num && j < 4096; j++) {  // TSetElement: FName, uint8*, hash links = 24 bytes
                uint32_t key = get<uint32_t>(el + 24ull * j); uintptr_t row = get<uintptr_t>(el + 24ull * j + 8);
                if (!row || name(key).empty()) continue;  // free slot
                Row r; r.perKm = rPer >= 0 ? get<float>(row + rPer) : 0; r.fragile = rFrag >= 0 ? get<float>(row + rFrag) : 0;
                r.flags = rFlags >= 0 ? get<int>(row + rFlags) : 0;
                if (r.perKm < 0 || r.perKm > 1e6) continue;
                rows[key] = r; got++;
            }
            logf("table %s: %d rows (struct %s, perKm+%x fragile+%x flags+%x)", objName(t).c_str(), got, objName(st).c_str(), rPer, rFrag, rFlags);
        }
    };

    // ---- settings: capitalist_economy.ini beside the DLL, written with defaults if absent ----
    struct { const wchar_t* key; double v; } cfg[] = {
        { L"DistanceRate", 1.4 }, { L"DistanceMin", 0.5 }, { L"DistanceMax", 1.3 },
        { L"CurveAt1t", 435 }, { L"CurveExponent", 0.6 }, { L"DimKgPerM3", 250 },
        { L"OversizeBonus", 1.5 }, { L"NudgeMin", 0.85 }, { L"NudgeMax", 1.3 }, { L"Enabled", 1 } };
    {
        wchar_t ini[MAX_PATH]; GetModuleFileNameW(g_self, ini, MAX_PATH); wcscpy(wcsrchr(ini, L'\\') + 1, L"capitalist_economy.ini");
        bool fresh = GetFileAttributesW(ini) == INVALID_FILE_ATTRIBUTES;
        for (auto& c : cfg) {
            wchar_t b[64];
            if (fresh) { swprintf(b, 64, L"%g", c.v); WritePrivateProfileStringW(L"Pay", c.key, b, ini); }
            else if (GetPrivateProfileStringW(L"Pay", c.key, L"", b, 64, ini)) c.v = _wtof(b);
            logf("setting %ls = %g", c.key, c.v);
        }
    }
    double kRate = cfg[0].v, kDMin = cfg[1].v, kDMax = cfg[2].v, kA = cfg[3].v, kE = cfg[4].v, kDim = cfg[5].v,
           kOver = cfg[6].v, kNMin = cfg[7].v, kNMax = cfg[8].v;
    bool enabled = cfg[9].v != 0 && jobsOk;
    auto clampd = [](double v, double lo, double hi) { return v < lo ? lo : v > hi ? hi : v; };

    bool dumped = false;
    std::unordered_map<uintptr_t, int64_t> wrote;  // cargo -> base we wrote
    for (;;) {
        Sleep(1000);
        uintptr_t sys = 0;
        for (int i = 0, n = numObjects(); i < n && !sys; i++) {
            uintptr_t o = object(i);
            if (o && !(get<uint32_t>(o + oFlags) & 0x10) && get<uintptr_t>(o + oClass) == sysCls) sys = o;
        }
        if (!sys) continue;
        if (!dumped) {  // the world is up: classes it uses are loaded
            Sleep(10000);
            if (iniInt(L"Mappings", L"Export", 0)) dumpMappings(m);
            if (iniInt(L"Despawn", L"Enabled", 1)) {
                int slots = installHook(cargo);
                logf("despawn: ProcessEvent vtable index %d, %d slots hooked -- Ctrl+F10 %s", g_peIndex, slots, slots ? "ready" : "DISABLED");
            }
            dumped = true;
        }
        if (!enabled) continue;
        if (rows.empty()) loadRows();
        std::unordered_map<int, float> road;  // job id -> PathDistance
        uintptr_t data = get<uintptr_t>(sys + oDeliveries); int num = get<int>(sys + oDeliveries + 8);
        for (int j = 0; j < num && j < 100000; j++)
            road[get<int>(data + (uintptr_t)j * dSize + dId)] = get<float>(data + (uintptr_t)j * dSize + dPath);

        for (int i = 0, n = numObjects(); i < n; i++) {
            uintptr_t o = object(i);
            if (!o || (get<uint32_t>(o + oFlags) & 0x10)) continue;  // RF_ClassDefaultObject
            if (!isA(get<uintptr_t>(o + oClass), cargo)) continue;
            int64_t pay[2], one[2]; double src[3], dst[3];
            if (!rd(o + oPay, pay, 16) || !rd(o + oOne, one, 16) || !rd(o + oSrc, src, 24) || !rd(o + oDst, dst, 24)) continue;
            auto it = wrote.find(o);
            if (it != wrote.end() && it->second == pay[0]) continue;  // still ours
            bool again = it != wrote.end();
            auto job = road.find(get<int>(o + oId));
            if (pay[0] <= 0 || job == road.end() || job->second <= 0) continue;  // not on a job: leave it

            // distance: straight line against the road the game priced
            double lineCm = sqrt((dst[0]-src[0])*(dst[0]-src[0]) + (dst[1]-src[1])*(dst[1]-src[1]) + (dst[2]-src[2])*(dst[2]-src[2]));
            double r = lineCm / job->second;
            if (r > 20) r /= 100;  // PathDistance in metres rather than cm
            double fd = clampd(r * kRate, kDMin, kDMax);

            // weight, size, fragility: nudge vanilla's rate toward a freight curve
            uint32_t key = get<uint32_t>(o + oKey);
            double kg = get<float>(o + oW);
            uintptr_t mesh = oMesh >= 0 ? get<uintptr_t>(o + oMesh) : 0;
            if (kg <= 0 && mesh && oBody >= 0 && oMass >= 0) kg = get<float>(mesh + oBody + oMass);
            double m3 = 0;
            uintptr_t sm2 = mesh && oStatic >= 0 ? get<uintptr_t>(mesh + oStatic) : 0;
            if (sm2 && oExt >= 0 && oBox >= 0) {
                double e[3];
                if (rd(sm2 + oExt + oBox, e, 24)) m3 = 8 * e[0] * e[1] * e[2] / 1e6;
            }
            double fn = 1;
            auto row = rows.find(key);
            if (row != rows.end() && row->second.perKm > 0 && (kg > 0 || m3 > 0)) {
                double t = kg / 1000; if (m3 * kDim / 1000 > t) t = m3 * kDim / 1000;
                double fair = kA * pow(t, kE) * (1 + row->second.fragile) * ((row->second.flags & 64) ? kOver : 1);
                fn = clampd(sqrt(fair / row->second.perKm), kNMin, kNMax);
            }

            double f = fd * fn;
            int64_t np = (int64_t)llround(pay[0] * f), no = (int64_t)llround(one[0] * f);
            int64_t outPay[2] = { np, pay[0] + pay[1] - np }, outOne[2] = { no, one[0] + one[1] - no };
            if (!wr(o + oPay, outPay, 16) || !wr(o + oOne, outOne, 16)) continue;
            wrote[o] = np;
            logf("%s %-22s job %6d  line %6.2f km  road %7.0f  ratio %.2f  dist x%.2f | %7.1f kg %6.2f m3 row %s  size x%.2f | pay %lld -> %lld",
                 again ? "REPRICED" : "priced", name(key).c_str(), job->first, lineCm / 100000.0, job->second, r, fd,
                 kg, m3, row != rows.end() ? "yes" : "NO", fn, pay[0], np);
        }
    }
}

BOOL APIENTRY DllMain(HMODULE h, DWORD why, LPVOID) {
    if (why == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(h);
        g_self = h;
        wchar_t p[MAX_PATH]; GetModuleFileNameW(h, p, MAX_PATH);
        wcscpy(wcsrchr(p, L'\\') + 1, L"capitalist_economy.log");
        g_log = _wfopen(p, L"w");
        g_gameThread = GetCurrentThreadId();
        CloseHandle(CreateThread(nullptr, 0, probe, nullptr, 0, nullptr));
        CloseHandle(CreateThread(nullptr, 0, hotkeys, nullptr, 0, nullptr));
    }
    return TRUE;
}
