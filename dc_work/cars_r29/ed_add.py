def steel():
    s = op("SteelWedge"); I = s.islands(); box = lambda lo, hi: (lo[0] * 100, -hi[1] * 100, lo[2] * 100, hi[0] * 100, -lo[1] * 100, hi[2] * 100)
    def gone(what, n, *b):
        G = []; k = 0
        for fs, lo, hi in I:
            q = box(lo, hi); q = q if q[1] + q[4] > -1 else (q[0], -q[4], q[2], q[3], -q[1], q[5])
            if any(q[0] >= a[0] and q[1] >= a[1] and q[2] >= a[2] and q[3] <= a[3] and q[4] <= a[4] and q[5] <= a[5] for a in b): G += fs; k += 1
        assert k == n, (what, k); bmesh.ops.delete(s.bm, geom=G, context="FACES"); s.log.append(f"{what}: {k} pieces")
    gone("old mirrors", 6, (101, 89, 127, 124, 126, 146)); gone("moulded room mirror", 2, (54, -13, 156, 112, 13, 176)); gone("bar end piece through the skin", 2, (-283, 92, 120.5, -267.5, 93.6, 131.5))
    S = lambda x, z: float(np.interp(z, [66.4, 70, 100, 119, 128], [88.2, 88.7, 91.8, 93.3, 93.9])) + (x + 270) * .045          # the steel side at the tail
    for sg in (1, -1):
        J = lambda z: 87.8 + (z - 67.6) * .0738; xr = lambda z: -272.6 - (z - 67.6) * 8 / 54.2 + .5
        body(s, [[(x, sg * y, z) for x, y in ((xr(z), J(z) - .8), (-262, J(z) - .8), (-262, S(-262, z) - .7), (xr(z), S(xr(z), z) - .7))] for z in (67.0, 80, 100, 110, 121.4)], "Trim", "dark")          # jamb to steel: that slit showed the road
        body(s, [[(x, sg * y, z) for x, y in ((-282.2, S(-282.2, z) - 1.9), (-268, S(-268, z) - 1.9), (-268, S(-268, z) - 1.0), (-282.2, S(-282.2, z) - 1.0))] for z in (121, 126, 129.3)], "Trim", "dark")
        # mirrors cut like the car: flat faces, sharp edges, the roof line's fall over the top, a blade in front
        m = Fr((106.4, 111.5, 136.5), (-.9445, -.328, .014)); m.sg = sg; O = [(-12.4, -6.9), (10.4, -7.5), (13.6, -3.0), (11.4, 7.3), (-9.9, 7.5), (-12.6, 3.0)]
        q = lambda k, dx, b0, b1, h, e=0: [m((a * k + dx), b0 + (b + 7.5) / 15 * (b1 - b0), h) for a, b in O]
        body(s, [q(.42, -3.5, -6.6, -3.2, -20), q(1, 0, -7.5, 7.5, -4), q(1, 0, -7.5, 7.5, 0), q(.94, 0, -7.0, 7.0, .1), q(.93, 0, -6.95, 6.95, -1.4)], "Trim", "black"); ext(s, m, [(a * .92, b * .92) for a, b in O], -1.8, -.9, "DashGlass", "black")
        body(s, [[(x, sg * y, z) for x, z in P] for y, P in ((88.5, ((97, 128.6), (124, 128.6), (124, 131.0), (97, 131.0))), (104, ((103.5, 129.9), (112.5, 129.9), (112.5, 131.9), (103.5, 131.9))))], "Trim", "black")          # a flat arm, wide at the door
    bx(s, (64.2, 0, 172.2), (3, 3, 4.6), "Trim", "black"); out(s)          # the live mirror's foot on the glass
    X = lambda z: -274.2 - (z - 67) * 8.6 / 54.9; W = lambda z: float(np.interp(z, [66.8, 80.5, 94.2, 108, 121.7], [87.4, 89.4, 90.7, 91.8, 92.8])) - .7
    g = op("SteelWedge", "Tailgate"); K = [f for fs, lo, hi in g.islands() if any("Light" in g.sl(f) for f in fs) and len(fs) < 40 and lo[0] < -2 or hi[2] > 1.2885 and len(fs) < 14 and lo[2] > 1.21 for f in fs]; K = set(K)
    bmesh.ops.delete(g.bm, geom=[f for f in g.bm.faces if f not in K], context="FACES"); bmesh.ops.delete(g.bm, geom=[v for v in g.bm.verts if not v.link_faces], context="VERTS"); g.log.append(f"kept {len(K)} faces of the light bar")
    zs = (67.0, 80.5, 94.2, 108, 121.9); body(g, [[(X(z), -W(z), z), (X(z), W(z), z), (X(z) + 1.2, W(z), z), (X(z) + 1.2, -W(z), z)] for z in zs], "BodySteel", "alu" if False else "dark")
    body(g, [[(X(z) + .6, -w, z), (X(z) + .6, w, z), (X(z) + 4.2, w, z), (X(z) + 4.2, -w, z)] for z, w in ((68.4, 77.0), (121.0, 77.0))], "Trim", "dark"); [body(g, [[(X(z) + 3.8, y - 2, z), (X(z) + 3.8, y + 2, z), (X(z) + 5.0, y + 1.6, z), (X(z) + 5.0, y - 1.6, z)] for z in (72, 117)], "Trim", "black") for y in range(-60, 61, 20)]
    if g.uv2:
        for f in g.bm.faces:
            if g.sl(f) == "BodySteel":
                for l in f.loops: c = l.vert.co; l[g.uv2[0]].uv = ((c.y + 1) / 2, (c.z - .6) / 2 + (.4 if f.normal.x > 0 else 0))
    out(g)
