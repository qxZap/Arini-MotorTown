import re
def ed(p,reps):
    s=open(p,encoding='utf8',newline='').read(); crlf='\r\n' in s; s=s.replace('\r\n','\n')
    for a,b in reps:
        assert s.count(a)==1,(p,s.count(a),a[:90]); s=s.replace(a,b)
    open(p,'w',encoding='utf8',newline='').write(s.replace('\n','\r\n') if crlf else s)
D='D:/MTLiveMap/mt_loader/plugins/'
ed(D+'climb_winch.hpp',[
("// within arm's reach, 2 m of the chest ([Winch] Reach),","// within 4 m of the chest ([Winch] Reach),"),
('static double kReach = 200;   // cm from the chest: how far off a hook can be set by hand (user, 28 Dec 2026: "like 2 m top, like player height")','static double kReach = 400;   // cm from the chest: how far off a hook can be set (user, 28 Dec 2026 after the two-player test: "double the range", it was 2 m)'),
# the drawing of a rope, for ours and for the other players'
('''static void release(int i, const char* why) {
    Rope& r = ropes[i];
    if (!r.on) return;
    if (aliveObj(r.cable''','''static void drop(Rope& r) {   // the rope and its hook go
    if (aliveObj(r.cable'''),
('''api->process_event(r.hook, fDestroyActor, q); }
    r = Rope{};
    if (active == i)''','''api->process_event(r.hook, fDestroyActor, q); }
    r = Rope{};
}
static void release(int i, const char* why) {
    if (!ropes[i].on) return;
    drop(ropes[i]);
    if (active == i)'''),
('''// what the camera looks at, within Range
''','''static bool trace(uintptr_t pawn, V from, V to, V* hit, uintptr_t* what) {   // the first thing on the way, seen (Visibility)
    alignas(16) unsigned char t[0x400] = {0};
    memcpy(t + off(fTrace, "WorldContextObject"), &pawn, 8);
    memcpy(t + off(fTrace, "Start"), &from, 24); memcpy(t + off(fTrace, "End"), &to, 24);
    t[off(fTrace, "TraceChannel")] = 0;   // Visibility
    if (off(fTrace, "bTraceComplex") >= 0) t[off(fTrace, "bTraceComplex")] = 1;
    if (off(fTrace, "bIgnoreSelf") >= 0) t[off(fTrace, "bIgnoreSelf")] = 1;
    api->process_event(sysCDO, fTrace, t);
    if (!t[off(fTrace, "ReturnValue")]) return false;
    memcpy(hit, t + off(fTrace, "OutHit") + hImp, 24);
    *what = 0; if (hComp >= 0) { const int i = get<int>((uintptr_t)t + off(fTrace, "OutHit") + hComp, -1); if (i > 0) *what = api->object(i); }   // a weak pointer: the object's number first
    return true;
}
// what the camera looks at, within Range
'''),
('''    alignas(16) unsigned char t[0x400] = {0};
    V to = from + dir * t1; from = from + dir * t0;
    memcpy(t + off(fTrace, "WorldContextObject"), &pawn, 8);
    memcpy(t + off(fTrace, "Start"), &from, 24); memcpy(t + off(fTrace, "End"), &to, 24);
    t[off(fTrace, "TraceChannel")] = 0;   // Visibility
    if (off(fTrace, "bTraceComplex") >= 0) t[off(fTrace, "bTraceComplex")] = 1;
    if (off(fTrace, "bIgnoreSelf") >= 0) t[off(fTrace, "bIgnoreSelf")] = 1;
    api->process_event(sysCDO, fTrace, t);
    if (!t[off(fTrace, "ReturnValue")]) return false;
    memcpy(hit, t + off(fTrace, "OutHit") + hImp, 24);
    *what = 0; if (hComp >= 0) { const int i = get<int>((uintptr_t)t + off(fTrace, "OutHit") + hComp, -1); if (i > 0) *what = api->object(i); }   // a weak pointer: the object's number first
    return true;
}

static void fire(''','''    return trace(pawn, from + dir * t0, from + dir * t1, hit, what);
}

// Rope i of this body, drawn, its hook's point in `hit`, on the thing `what` (0 = the world). Any player's body.
static void hang(Rope& r, uintptr_t pawn, int i, V hit, uintptr_t what) {
    r = Rope{};
    r.cable = addCable(pawn, i); r.cableIdx = r.cable ? get<int>(r.cable + L().obj_index) : -1;
    V hip;
    if (harness(pawn, i, &hip)) moveCable(r.cable, hip);
    else hip = r.cable ? compLoc(r.cable) : actorLoc(pawn);
    r.hook = spawnHook(pawn, hit, hit - hip); r.hookIdx = r.hook ? get<int>(r.hook + L().obj_index) : -1;
    double q4[4]; const V tip = hit; { V ax[3]; rotOf(hit - hip, q4, ax); hit = hit - rotate(ax, kHookTip - kHookEye); }   // the rope ends at the eye
    r.anchor = hit; r.length = len(hit - hip); r.on = true;
    { double cq[4], iq[4]; V cp; if (what && compXf(what, cq, &cp)) { r.on_ = what; r.onIdx = get<int>(what + L().obj_index); qconj(cq, iq); V ax[3]; double z[4]; rotOf(tip - hip, z, ax); r.local = qrot(iq, hit - cp); r.org = qrot(iq, tip - rotate(ax, kHookTip) - cp); qmul(iq, q4, r.turn); } }
    // The cable's END: UCableComponent::GetEndPositions puts it at AttachEndTo's component x EndLocation, and an empty
    // AttachEndTo means the OWNER's ROOT (the capsule) -- so EndLocation = (hook - hip) was read in the capsule's frame and the
    // rope's top swung round with the character's yaw and sat off by the hip offset (user, 24 Dec: "top not where I aimed, keeps
    // changing"). Pin it to the hook mesh's own component with EndLocation 0: the end IS the hit point, fixed in the world.
    if (r.cable && r.hook && fAttachEnd && oSMC >= 0) if (uintptr_t hc = get<uintptr_t>(r.hook + oSMC)) {
        alignas(16) unsigned char q[0x40] = {0};
        memcpy(q + off(fAttachEnd, "Component"), &hc, 8);
        api->process_event(r.cable, fAttachEnd, q);
        if (oCEnd >= 0) wr(r.cable + oCEnd, &kHookEye, 24);   // in the hook's frame: the eye end
        r.endPinned = true;
    }
}
static void fire('''),
('''    r.cable = addCable(pawn, i); r.cableIdx = r.cable ? get<int>(r.cable + L().obj_index) : -1;
    V hip;
    if (harness(pawn, i, &hip)) moveCable(r.cable, hip);
    else hip = r.cable ? compLoc(r.cable) : actorLoc(pawn);
    r.hook = spawnHook(pawn, hit, hit - hip); r.hookIdx = r.hook ? get<int>(r.hook + L().obj_index) : -1;
    double q4[4]; const V tip = hit; { V ax[3]; rotOf(hit - hip, q4, ax); hit = hit - rotate(ax, kHookTip - kHookEye); }   // the rope ends at the eye
    r.anchor = hit; r.length = len(hit - hip); r.on = true; active = i;
    { double cq[4], iq[4]; V cp; if (what && compXf(what, cq, &cp)) { r.on_ = what; r.onIdx = get<int>(what + L().obj_index); qconj(cq, iq); V ax[3]; double z[4]; rotOf(tip - hip, z, ax); r.local = qrot(iq, hit - cp); r.org = qrot(iq, tip - rotate(ax, kHookTip) - cp); qmul(iq, q4, r.turn); } }
    // The cable's END: UCableComponent::GetEndPositions puts it at AttachEndTo's component x EndLocation, and an empty
    // AttachEndTo means the OWNER's ROOT (the capsule) -- so EndLocation = (hook - hip) was read in the capsule's frame and the
    // rope's top swung round with the character's yaw and sat off by the hip offset (user, 24 Dec: "top not where I aimed, keeps
    // changing"). Pin it to the hook mesh's own component with EndLocation 0: the end IS the hit point, fixed in the world.
    r.endPinned = false;
    if (r.cable && r.hook && fAttachEnd && oSMC >= 0) if (uintptr_t hc = get<uintptr_t>(r.hook + oSMC)) {
        alignas(16) unsigned char q[0x40] = {0};
        memcpy(q + off(fAttachEnd, "Component"), &hc, 8);
        api->process_event(r.cable, fAttachEnd, q);
        if (oCEnd >= 0) wr(r.cable + oCEnd, &kHookEye, 24);   // in the hook's frame: the eye end
        r.endPinned = true;
    }
''','''    hang(r, pawn, i, hit, what); active = i; hit = r.anchor;
'''),
])
ed(D+'explore_chute.hpp',[
("others see you sink slowly, not the canopy (local actor).","explore_sync.hpp tells the others, whose plugins put the same rig, canopy and pose on your body there."),
('''// the packed rig on the back''','''static const wchar_t* const kRig[2] = {L"/Game/DC/Explore/SM_EX_ChuteRig.SM_EX_ChuteRig", L"/Game/DC/Explore/SM_EX_ChuteRigSuit.SM_EX_ChuteRigSuit"};   // 1 = strapped to the Explorer suit's rucksack
static bool rigSuit = false;   // which one we wear now
// The rig on a body, any player's. spine_03's inverse rest transform, printed by chute_pose.py: the rig is modelled in the character mesh's own space.
static Obj putRig(uintptr_t pawn, bool suit) {
    static uint32_t bone[2] = {0, 0}; if (!bone[0]) bone[0] = (uint32_t)api->name_index("spine_03"); if (!bone[0] || oMesh < 0) return {};
    static const double xf[12] = {0.02688, 0.7066, -0.02688, 0.7066, -133.11, 13.42, 0, 0, 1, 1, 1, 0}; return wear(pawn, get<uintptr_t>(pawn + oMesh), bone, loadAsset(kRig[suit]), xf);
}
// The canopy over a body, folded. Its origin is between the shoulders: (-3, 0, 40) in the character's frame (chute_pose.py: UpperArm (.., -3, 139.1) x 0.9, the mesh 85 down).
static Obj putCanopy(uintptr_t pawn) {
    if (!mesh) mesh = loadAsset(L"/Game/DC/Explore/SM_EX_Parachute.SM_EX_Parachute");
    if (!montage) montage = loadAsset(L"/Game/DC/Explore/Anim/AM_EX_ChuteHang.AM_EX_ChuteHang");
    const double xf[12] = {0, 0, 0, 1, -3, 0, 40, 0, 0.1, 0.1, 0.1, 0}; const uint32_t none[2] = {0, 0};
    return wear(pawn, oRootC >= 0 ? get<uintptr_t>(pawn + oRootC) : 0, none, mesh, xf);
}
// Its lean, and how far it has filled (0.7 s from the opening).
static void trim(const Obj& c, double pitch, double yaw, double bank, double secs, double& set) {
    if (!alive(c) || !fRelLR) return;
    alignas(16) unsigned char a[0x200] = {0}; const V3 at{-3, 0, 40}; const double rot[3] = {pitch, yaw, bank};
    memcpy(a + off(fRelLR, "NewLocation"), &at, 24); memcpy(a + off(fRelLR, "NewRotation"), rot, 24); api->process_event(c.o, fRelLR, a);
    const double k = (std::min)(1.0, secs / 0.7), g = 0.1 + 0.9 * k * k * (3 - 2 * k);
    if (fRelScale && (k < 1 || set != g)) { set = g; const V3 sc{g, g, 0.3 + 0.7 * g}; alignas(16) unsigned char q[0x40] = {0}; memcpy(q + off(fRelScale, "NewScale3D"), &sc, 24); api->process_event(c.o, fRelScale, q); }
}
// the packed rig on the back'''),
('''    static uint32_t bone[2] = {0, 0}; static Obj on;
''','''    static Obj on;
'''),
('''.rfind("Costume_EX_Explorer", 0) == 0; if (!bone[0]) bone[0] = (uint32_t)api->name_index("spine_03"); }''','''.rfind("Costume_EX_Explorer", 0) == 0; }'''),
('''    if (worn < 0 && bone[0] && oMesh >= 0) {
        static uintptr_t meshes[2]; static bool tried[2];
        if (!tried[suit]) { tried[suit] = true; meshes[suit] = loadAsset(suit ? L"/Game/DC/Explore/SM_EX_ChuteRigSuit.SM_EX_ChuteRigSuit" : L"/Game/DC/Explore/SM_EX_ChuteRig.SM_EX_ChuteRig");
                            MT_LOG("explore chute: worn rig%s %s", suit ? " for the Explorer suit" : "", meshes[suit] ? "loaded" : "MISSING (an older ExploreLab_P?)"); }
        // spine_03's inverse rest transform, printed by chute_pose.py: the rig is modelled in the character mesh's own space
        const double xf[12] = {0.02688, 0.7066, -0.02688, 0.7066, -133.11, 13.42, 0, 0, 1, 1, 1, 0};
        rig = wear(pawn, get<uintptr_t>(pawn + oMesh), bone, meshes[suit], xf);
        if (alive(rig)) { worn = suit; shown = true; on = refOf(pawn); }
    }''','''    if (worn < 0) {
        static bool said[2]; rig = putRig(pawn, suit); if (!said[suit]) { said[suit] = true; MT_LOG("explore chute: worn rig%s %s", suit ? " for the Explorer suit" : "", alive(rig) ? "on" : "MISSING (an older ExploreLab_P?)"); }
        if (alive(rig)) { worn = suit; rigSuit = suit; shown = true; on = refOf(pawn); }
    }'''),
('''    if (!mesh) mesh = loadAsset(L"/Game/DC/Explore/SM_EX_Parachute.SM_EX_Parachute");
    if (!montage) montage = loadAsset(L"/Game/DC/Explore/Anim/AM_EX_ChuteHang.AM_EX_ChuteHang");
    // its origin is between the shoulders: (-3, 0, 40) in the character's frame (chute_pose.py: UpperArm (.., -3, 139.1) x 0.9, the mesh 85 down)
    const double xf[12] = {0, 0, 0, 1, -3, 0, 40, 0, 0.1, 0.1, 0.1, 0}; const uint32_t none[2] = {0, 0};
    canopy = wear(pawn, oRootC >= 0 ? get<uintptr_t>(pawn + oRootC) : 0, none, mesh, xf);
''','''    canopy = putCanopy(pawn);
'''),
('''    if (alive(canopy) && fRelLR) {
        alignas(16) unsigned char a[0x200] = {0}; const V3 at{-3, 0, 40}; const double rot[3] = {chutemath::pitch(wing), remainder(wing.yaw - bodyYaw(pawn), 360), chutemath::bank(wing)};
        memcpy(a + off(fRelLR, "NewLocation"), &at, 24); memcpy(a + off(fRelLR, "NewRotation"), rot, 24); api->process_event(canopy.o, fRelLR, a);
        const double k = (std::min)(1.0, (now - openedAt) / 0.7), g = 0.1 + 0.9 * k * k * (3 - 2 * k);   // it fills over 0.7 s
        static double set = 0; if (fRelScale && (k < 1 || set != g)) { set = g; const V3 sc{g, g, 0.3 + 0.7 * g}; alignas(16) unsigned char q[0x40] = {0}; memcpy(q + off(fRelScale, "NewScale3D"), &sc, 24); api->process_event(canopy.o, fRelScale, q); }
    }
''','''    static double filled = 0; trim(canopy, chutemath::pitch(wing), remainder(wing.yaw - bodyYaw(pawn), 360), chutemath::bank(wing), now - openedAt, filled);
'''),
])
