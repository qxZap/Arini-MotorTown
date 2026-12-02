// Dashboard designer: a 2D editor of one car_dash.json entry's face, in the Dashboard's own frame (cm, y = driver's right,
// z = up, as the driver sees it). It edits the entry in place. Designer-only state (pod/element names, lock, hide, half
// dials, z-order) lives in entry._designer, which car_dash.py and kit_cars ignore; the reference image is doc.view.dash_bg.
import { panelOutline } from './shapes.js';
import { BACKLIGHT } from './dash.js';

export const GAUGES = ['RPM', 'Speed', 'Fuel', 'Temp'];          // the game's four widget slots
export const TABLET_DEFAULT = () => ({ centre: [25, 40, 0], w: 20, h: 12.5, lean: 11, widget: '/Game/DC/UI/W_DC_NavTablet.W_DC_NavTablet_C', size: [1024, 640], housing: true });
const r2 = v => Math.round(v * 100) / 100;

export function ensureMeta(s) {
  s.pods ??= []; s.gauges ??= {}; s.screens ??= {};
  const d = s._designer ??= {}; d.pods ??= []; d.meta ??= {}; d.order ??= [];
  d.pods.length = Math.min(d.pods.length, s.pods.length);       // pods[i] <-> _designer.pods[i] (uid keeps the id stable)
  while (d.pods.length < s.pods.length) { const used = new Set(d.pods.map(p => p.uid)); let u = 1; while (used.has(u)) u++; d.pods.push({ uid: u }); }
  return d;
}
export function removePod(s, i) { s.pods.splice(i, 1); s._designer?.pods?.splice(i, 1); }

// one editable thing: y, z = centre; w, h = size (a circle's w = h = 2r); g/s read and write slot 0..3 = y, z, r|w, h
class El {
  constructor(o) { Object.assign(this, o); }
  get y() { return this.g(0); } set y(v) { this.s(0, v); }
  get z() { return this.g(1); } set z(v) { this.s(1, v); }
  get r() { return this.g(2); } set r(v) { this.s(2, v); }
  get w() { return this.circle ? 2 * this.g(2) : this.g(2); } set w(v) { this.s(2, this.circle ? v / 2 : v); }
  get h() { return this.circle ? 2 * this.g(2) : this.g(3); } set h(v) { this.s(this.circle ? 2 : 3, this.circle ? v / 2 : v); }
  get box() { return [this.y - this.w / 2, this.y + this.w / 2, this.z - this.h / 2, this.z + this.h / 2]; }
}
const arrEl = (o, a) => new El({ ...o, g: i => a[i], s: (i, v) => { a[i] = r2(v); } });

export function elements(s) {
  const d = ensureMeta(s), out = [];
  s.pods.forEach((p, i) => { const m = d.pods[i], id = 'pod:' + m.uid;
    out.push(Array.isArray(p) ? arrEl({ id, kind: 'pod', circle: true, label: m.name || `round pod ${m.uid}`, meta: m }, p)
      : arrEl({ id, kind: 'rpod', circle: false, label: m.name || `rect pod ${m.uid}`, meta: m }, p.rect)); });
  for (const k of GAUGES) if (Array.isArray(s.gauges[k])) out.push(arrEl({ id: 'gauge:' + k, kind: 'gauge', slot: k, circle: true, label: k + ' dial', meta: d.meta['gauge:' + k] || {} }, s.gauges[k]));
  for (const k of ['upper', 'mfd']) if (s.screens[k]) out.push(arrEl({ id: 'screen:' + k, kind: 'screen', slot: k, circle: false, label: k === 'mfd' ? 'MFD screen' : 'telltale strip', meta: d.meta['screen:' + k] || {} }, s.screens[k]));
  if (s.tablet) { const t = s.tablet;
    out.push(new El({ id: 'tablet', kind: 'tablet', circle: false, label: 'nav tablet', meta: d.meta.tablet || {}, g: i => [t.centre[1], t.centre[2], t.w, t.h][i],
      s: (i, v) => { v = r2(v); if (i < 2) t.centre[i + 1] = v; else if (i === 2) t.w = v; else t.h = v; } })); }
  const ids = new Set(out.map(e => e.id));
  d.order = d.order.filter(id => ids.has(id)); for (const id of ids) if (!d.order.includes(id)) d.order.push(id);
  return out.sort((a, b) => d.order.indexOf(a.id) - d.order.indexOf(b.id));
}
// the panel's box [y0, y1, z0, z1]; a polygon outline is mapped along with it
function setPanelBox(s, nb) {
  const ob = s.panel;
  if (s.panel_poly) s.panel_poly = s.panel_poly.map(([y, z]) => [r2(nb[0] + (ob[1] - ob[0] ? (y - ob[0]) / (ob[1] - ob[0]) : 0.5) * (nb[1] - nb[0])),
    r2(nb[2] + (ob[3] - ob[2] ? (z - ob[2]) / (ob[3] - ob[2]) : 0.5) * (nb[3] - nb[2]))]);
  s.panel = nb.map(r2);
}
function panelEl(s) {
  const d = ensureMeta(s);
  return new El({ id: 'panel', kind: 'panel', circle: false, label: 'panel', meta: d.meta.panel || {},
    g: i => { const [y0, y1, z0, z1] = s.panel; return [(y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0][i]; },
    s: (i, v) => { const [y0, y1, z0, z1] = s.panel; let c = [(y0 + y1) / 2, (z0 + z1) / 2, Math.max(0.2, y1 - y0), Math.max(0.2, z1 - z0)]; c[i] = i > 1 ? Math.max(0.2, v) : v;
      setPanelBox(s, [c[0] - c[2] / 2, c[0] + c[2] / 2, c[1] - c[3] / 2, c[1] + c[3] / 2]); } });
}
const locked = e => e.kind === 'panel' ? e.meta.locked !== false : !!e.meta.locked;      // the panel starts locked: drags inside it marquee-select
const union = list => list.reduce((b, e) => { const x = e.box; return b ? [Math.min(b[0], x[0]), Math.max(b[1], x[1]), Math.min(b[2], x[2]), Math.max(b[3], x[3])] : x; }, null);
function inPoly(pts, y, z) { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [yi, zi] = pts[i], [yj, zj] = pts[j]; if ((zi > z) !== (zj > z) && y < (yj - yi) * (z - zi) / (zj - zi) + yi) c = !c; } return c; }

const TEMPLATE = `
<div class="dz-bar"><b>Designer</b>
 <button data-act="add:dial">+ dial</button><button data-act="add:half">+ half dial</button><button data-act="add:pod">+ round pod</button><button data-act="add:rpod">+ rect pod</button>
 <button data-act="add:mfd">+ MFD screen</button><button data-act="add:upper">+ telltale strip</button><button data-act="add:tablet">+ tablet</button>
 <button data-act="del" title="Delete selected (Del)">delete</button><button data-act="undo" title="undo (Ctrl+Z)">&#8630;</button><button data-act="redo" title="redo (Ctrl+Y)">&#8631;</button></div>
<div class="dz-bar">align <button data-act="al:l" title="align left edges">&#8676;</button><button data-act="al:c" title="align centres horizontally">&#8597;</button><button data-act="al:r" title="align right edges">&#8677;</button>
 <button data-act="al:t" title="align tops">&#8868;</button><button data-act="al:m" title="align middles vertically">&#8596;</button><button data-act="al:b" title="align bottoms">&#8869;</button>
 <button data-act="al:dh" title="distribute horizontally (3+)">&#8660;</button><button data-act="al:dv" title="distribute vertically (3+)">&#8661;</button>
 <label><input type="checkbox" data-k="grid" checked> grid</label><input type="number" data-k="step" value="0.5" step="0.1" min="0.05"> cm
 <label><input type="checkbox" data-k="snap" checked> snap to elements</label><button data-act="fit">fit</button><button data-act="view3d">3D: look at dash</button></div>
<div class="dz-bar">background <input type="file" accept="image/*" data-k="bgfile"> opacity <input type="number" data-k="bgop" step="0.05" min="0" max="1">
 width cm <input type="number" data-k="bgw" step="0.5"> y <input type="number" data-k="bgy" step="0.1"> z <input type="number" data-k="bgz" step="0.1"> <button data-act="bg:clear">clear</button></div>
<div class="dz-main"><canvas tabindex="0"></canvas><div class="dz-side"></div></div>
<div class="dz-hint small">drag: move | corner/edge dot: resize | Shift+click: add to selection | drag empty: box select | arrows: nudge 0.1 (Shift 1) cm | wheel: zoom | right-drag: pan | Del | Ctrl+Z / Ctrl+Y | Ctrl+A | Alt+click a panel vertex: remove it</div>`;

// api: { spec() -> car_dash entry, bg() -> doc.view.dash_bg | undefined, setBg(o), changed(final), view3d(), status(msg, cls) }
export function createDesigner(root, api) {
  root.innerHTML = TEMPLATE;
  const st = { sel: new Set(), k: 12, cy: 0, cz: 8, undo: [], redo: [], drag: null, guides: [], pending: null, fitted: null, img: null, imgSrc: null };
  const cv = root.querySelector('canvas'), ctx = cv.getContext('2d'), side = root.querySelector('.dz-side');
  const q = k => root.querySelector(`[data-k="${k}"]`);
  const S = () => api.spec();
  const els = () => S() ? elements(S()) : [];
  const pEl = () => S()?.panel ? panelEl(S()) : null;
  const all = () => [pEl(), ...els()].filter(Boolean);
  const byId = id => all().find(e => e.id === id);
  const W = () => cv.clientWidth, H = () => cv.clientHeight;
  const toPx = (y, z) => [W() / 2 + (y - st.cy) * st.k, H() / 2 - (z - st.cz) * st.k];
  const toCm = (px, py) => [st.cy + (px - W() / 2) / st.k, st.cz - (py - H() / 2) / st.k];
  const grid = () => q('grid').checked ? Math.max(0.05, +q('step').value || 0.5) : 0;
  const gs = v => { const g = grid(); return g ? Math.round(v / g) * g : v; };
  const meta = id => { const d = ensureMeta(S()); if (id.startsWith('pod:')) return d.pods.find(p => 'pod:' + p.uid === id) || {}; return d.meta[id] ??= {}; };

  // ---- undo: whole-entry snapshots, restored in place (the entry object stays doc.dashboard.car_dash)
  const snap = () => JSON.stringify(S());
  const begin = () => { st.pending = snap(); };
  const commit = () => { if (st.pending !== null && snap() !== st.pending) { st.undo.push(st.pending); if (st.undo.length > 200) st.undo.shift(); st.redo = []; api.changed(true); } st.pending = null; refresh(); };
  const op = fn => { begin(); fn(); commit(); };
  const restore = j => { const s = S(); for (const k of Object.keys(s)) delete s[k]; Object.assign(s, JSON.parse(j)); };
  const undo = () => { if (!st.undo.length) return; st.redo.push(snap()); restore(st.undo.pop()); api.changed(true); refresh(); };
  const redo = () => { if (!st.redo.length) return; st.undo.push(snap()); restore(st.redo.pop()); api.changed(true); refresh(); };

  // a dial and the pod it sits in (same centre) move and resize together, like the presets build them
  function withCompanions(list) {
    const ids = new Set(list.map(e => e.id)), out = [...list];
    for (const e of list) if (e.kind !== 'panel') for (const o of els()) if (!ids.has(o.id) && !locked(o) && Math.abs(o.y - e.y) < 0.05 && Math.abs(o.z - e.z) < 0.05) { ids.add(o.id); out.push(o); }
    return out;
  }
  function groups(list) {      // [{members, box}] with every companion in exactly one group
    const seen = new Set(), out = [];
    for (const e of list) { if (seen.has(e.id)) continue; const m = withCompanions([e]).filter(x => !seen.has(x.id)); m.forEach(x => seen.add(x.id)); out.push({ members: m, box: union(m) }); }
    return out;
  }
  const shift = (members, dy, dz) => { for (const x of members) { const e = byId(x.id); e.y = e.y + dy; e.z = e.z + dz; } };
  const selEls = () => [...st.sel].map(byId).filter(e => e && !locked(e));

  // ---- element operations
  function centreForNew() {      // the panel's centre, stepped right off any element there (a shared centre would glue them together)
    const p = pEl(); let [y, z] = p ? [r2(p.y), r2(p.z)] : [r2(st.cy), r2(st.cz)];
    while (els().some(e => Math.abs(e.y - y) < 0.05 && Math.abs(e.z - z) < 0.05)) y = r2(y + 2);
    return [y, z];
  }
  function add(kind) {
    const s = S(); let pick = null;
    op(() => {
      const [y, z] = centreForNew(); const d = ensureMeta(s);
      if (kind === 'dial' || kind === 'half') {
        const slot = GAUGES.find(k => !s.gauges[k]); if (!slot) return api.status('all four gauge slots are used (the game has RPM, Speed, Fuel, Temp)', 'err');
        const r = slot === 'RPM' || slot === 'Speed' ? 4.5 : 2.2;
        s.gauges[slot] = [y, z, r]; s.pods.push([y, z, r2(r + 0.2)]); ensureMeta(s);
        if (kind === 'half') { d.meta['gauge:' + slot] = { half: true }; d.pods.at(-1).half = true; }
        pick = 'gauge:' + slot;
      } else if (kind === 'pod' || kind === 'rpod') { s.pods.push(kind === 'pod' ? [y, z, 4] : { rect: [y, z, 8, 6] }); ensureMeta(s); pick = 'pod:' + d.pods.at(-1).uid; }
      else if (kind === 'mfd' || kind === 'upper') { if (s.screens[kind]) return; s.screens[kind] = kind === 'mfd' ? [y, z, 4.6, 8.8] : [y, z, 6.4, 1.6]; pick = 'screen:' + kind; }
      else if (kind === 'tablet') { if (s.tablet) return; s.tablet = TABLET_DEFAULT(); s.tablet.centre = [25, y, z]; pick = 'tablet'; }
    });
    if (pick) { st.sel = new Set([pick]); refresh(); }
  }
  function removeEl(id) {
    const s = S(), d = ensureMeta(s);
    if (id.startsWith('pod:')) { const i = d.pods.findIndex(p => 'pod:' + p.uid === id); if (i >= 0) removePod(s, i); }
    else if (id.startsWith('gauge:')) delete s.gauges[id.slice(6)];
    else if (id.startsWith('screen:')) delete s.screens[id.slice(7)];
    else if (id === 'tablet') delete s.tablet;
    else return;
    delete d.meta[id];
  }
  const del = () => { const ids = selEls().filter(e => e.kind !== 'panel').map(e => e.id); if (!ids.length) return; op(() => ids.forEach(removeEl)); st.sel.clear(); refresh(); };
  function align(mode) {
    const list = selEls().filter(e => e.kind !== 'panel'); if (!list.length) return;
    const G = groups(list), ref = G.length === 1 ? pEl()?.box : union(list); if (!ref) return;    // one element: align to the panel
    op(() => {
      if (mode === 'dh' || mode === 'dv') {
        if (G.length < 3) return api.status('distribute needs 3 or more elements', 'err');
        const a = mode === 'dh' ? 0 : 2, c = g => (g.box[a] + g.box[a + 1]) / 2; G.sort((x, y) => c(x) - c(y));
        const c0 = c(G[0]), step = (c(G.at(-1)) - c0) / (G.length - 1);
        G.forEach((g, i) => { const dv = c0 + step * i - c(g); shift(g.members, a ? 0 : dv, a ? dv : 0); });
      } else for (const g of G) { const b = g.box;
        const dy = { l: ref[0] - b[0], c: (ref[0] + ref[1]) / 2 - (b[0] + b[1]) / 2, r: ref[1] - b[1] }[mode] || 0;
        const dz = { t: ref[3] - b[3], m: (ref[2] + ref[3]) / 2 - (b[2] + b[3]) / 2, b: ref[2] - b[2] }[mode] || 0;
        shift(g.members, dy, dz); }
    });
  }
  function zmove(id, dir) { op(() => { const o = ensureMeta(S()).order, i = o.indexOf(id), j = i + dir; if (i < 0 || j < 0 || j >= o.length) return; [o[i], o[j]] = [o[j], o[i]]; }); }
  function setSlot(id, slot) {       // move a dial to another (free) gauge slot
    op(() => { const s = S(), d = ensureMeta(s), old = id.slice(6); if (old === slot || s.gauges[slot]) return;
      s.gauges[slot] = s.gauges[old]; delete s.gauges[old]; if (d.meta[id]) { d.meta['gauge:' + slot] = d.meta[id]; delete d.meta[id]; }
      d.order = d.order.map(x => x === id ? 'gauge:' + slot : x); st.sel = new Set(['gauge:' + slot]); });
  }
  function setShape(v) {
    op(() => { const s = S();
      if (v === 'polygon' && !s.panel_poly) { const o = panelOutline({ ...s, panel_poly: null }), k = Math.ceil(o.length / 16); s.panel_poly = o.filter((_, i) => i % k === 0).map(p => p.map(r2)); }
      s.panel_shape = v; });
  }
  function addVertex() {
    op(() => { const P = S().panel_poly; if (!P) return; let best = 0, L = -1;
      P.forEach((p, i) => { const q2 = P[(i + 1) % P.length], l = Math.hypot(q2[0] - p[0], q2[1] - p[1]); if (l > L) { L = l; best = i; } });
      const a = P[best], b = P[(best + 1) % P.length]; P.splice(best + 1, 0, [r2((a[0] + b[0]) / 2), r2((a[1] + b[1]) / 2)]); });
  }
  const polyBox = P => [Math.min(...P.map(p => p[0])), Math.max(...P.map(p => p[0])), Math.min(...P.map(p => p[1])), Math.max(...P.map(p => p[1]))].map(r2);

  // ---- handles
  function handles(e) {
    if (e.kind === 'panel' && S().panel_shape === 'polygon' && S().panel_poly) return S().panel_poly.map(([y, z], i) => ({ k: 'v', i, y, z }));
    if (e.circle) return [{ k: 'r', y: e.y + e.r, z: e.z }];
    const [y0, y1, z0, z1] = e.box; return [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sy, sz]) => ({ k: 'c', sy, sz, y: sy < 0 ? y0 : y1, z: sz < 0 ? z0 : z1 }));
  }
  function handleAt(e, px, py) { for (const hd of handles(e)) { const [x, y] = toPx(hd.y, hd.z); if (Math.abs(x - px) <= 6 && Math.abs(y - py) <= 6) return hd; } return null; }
  function hit(px, py) {
    const [y, z] = toCm(px, py), t = 4 / st.k;
    for (const e of els().filter(e => !e.meta.hidden && !locked(e)).reverse()) {
      if (e.circle ? Math.hypot(y - e.y, z - e.z) <= e.r + t : (y >= e.box[0] - t && y <= e.box[1] + t && z >= e.box[2] - t && z <= e.box[3] + t)) return e;
    }
    const p = pEl(); if (p && !locked(p) && inPoly(panelOutline(S()), y, z)) return p;
    return null;
  }
  // snapping a move: grid on the clicked element's centre, then (closer wins) the selection box's edges/centre onto any other element's
  function snapMove(dr) {
    let [dy, dz] = dr; st.guides = [];
    const pr = st.drag.items.find(i => i.id === st.drag.primary) || st.drag.items[0];
    if (grid()) { dy = gs(pr.y + dy) - pr.y; dz = gs(pr.z + dz) - pr.z; }
    if (q('snap').checked) {
      const moving = new Set(st.drag.items.map(i => i.id)), others = all().filter(e => !moving.has(e.id) && !e.meta.hidden).map(e => e.box), b = st.drag.box, tol = 6 / st.k;
      for (const [ax, lo] of [[0, 0], [1, 2]]) {
        const d = ax ? dz : dy, mine = [b[lo] + d, (b[lo] + b[lo + 1]) / 2 + d, b[lo + 1] + d]; let best = null;
        for (const ob of others) for (const t of [ob[lo], (ob[lo] + ob[lo + 1]) / 2, ob[lo + 1]]) for (const m of mine) if (Math.abs(t - m) < tol && (!best || Math.abs(t - m) < Math.abs(best[0]))) best = [t - m, t];
        if (best) { if (ax) dz += best[0]; else dy += best[0]; st.guides.push([ax, best[1]]); }
      }
    }
    return [dy, dz];
  }

  // ---- pointer
  const local = ev => { const r = cv.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
  cv.oncontextmenu = ev => ev.preventDefault();
  cv.onpointerdown = ev => {
    cv.focus(); cv.setPointerCapture(ev.pointerId); const [px, py] = local(ev);
    if (ev.button === 1 || ev.button === 2) { st.drag = { mode: 'pan', px, py, cy: st.cy, cz: st.cz }; return; }
    const one = st.sel.size === 1 ? byId([...st.sel][0]) : null;
    if (one && !locked(one)) { const hd = handleAt(one, px, py);
      if (hd) {
        if (hd.k === 'v' && ev.altKey) { if (S().panel_poly.length > 3) op(() => { S().panel_poly.splice(hd.i, 1); S().panel = polyBox(S().panel_poly); }); return; }
        begin(); st.drag = { mode: hd.k === 'v' ? 'vertex' : 'resize', hd, id: one.id, box: one.box, r: one.circle ? one.r : 0, comps: withCompanions([one]).filter(x => x.id !== one.id).map(x => ({ id: x.id, w: x.w, h: x.h })) };
        return; } }
    const e = hit(px, py);
    if (e) {
      if (ev.shiftKey || ev.ctrlKey) { if (st.sel.has(e.id)) { st.sel.delete(e.id); refresh(); return; } st.sel.add(e.id); }
      else if (!st.sel.has(e.id)) st.sel = new Set([e.id]);
      const moving = withCompanions(selEls());
      begin(); st.drag = { mode: 'move', p0: toCm(px, py), primary: e.id, items: moving.map(x => ({ id: x.id, y: x.y, z: x.z })), box: union(moving) };
      refresh(); return;
    }
    if (!ev.shiftKey) st.sel.clear();
    st.drag = { mode: 'marquee', a: [px, py], b: [px, py], base: new Set(st.sel) }; refresh();
  };
  cv.onpointermove = ev => {
    const D = st.drag; if (!D) return; const [px, py] = local(ev), [y, z] = toCm(px, py);
    if (D.mode === 'pan') { st.cy = D.cy - (px - D.px) / st.k; st.cz = D.cz + (py - D.py) / st.k; return draw(); }
    if (D.mode === 'marquee') {
      D.b = [px, py]; const [ya, za] = toCm(...D.a), y0 = Math.min(ya, y), y1 = Math.max(ya, y), z0 = Math.min(za, z), z1 = Math.max(za, z);
      st.sel = new Set(D.base); for (const e of els()) if (!e.meta.hidden && !locked(e)) { const b = e.box; if (b[0] <= y1 && b[1] >= y0 && b[2] <= z1 && b[3] >= z0) st.sel.add(e.id); }
      return draw();
    }
    if (D.mode === 'move') { const [dy, dz] = snapMove([y - D.p0[0], z - D.p0[1]]); for (const i of D.items) { const e = byId(i.id); e.y = i.y + dy; e.z = i.z + dz; } }
    else if (D.mode === 'vertex') { const P = S().panel_poly; P[D.hd.i] = [r2(gs(y)), r2(gs(z))]; S().panel = polyBox(P); }
    else if (D.mode === 'resize') {
      const e = byId(D.id); let dw, dh;
      if (e.circle) { const r = Math.max(0.2, gs(Math.hypot(y - e.y, z - e.z))); dw = dh = 2 * (r - D.r); e.r = r; }
      else { const b = D.box, fy = D.hd.sy < 0 ? b[1] : b[0], fz = D.hd.sz < 0 ? b[3] : b[2], cy = gs(y), cz = gs(z);     // the opposite corner stays put
        const w = Math.max(0.2, Math.abs(cy - fy)), h = Math.max(0.2, Math.abs(cz - fz));
        dw = w - (b[1] - b[0]); dh = h - (b[3] - b[2]); e.w = w; e.h = h; e.y = fy + Math.sign(cy - fy || 1) * w / 2; e.z = fz + Math.sign(cz - fz || 1) * h / 2; }
      for (const c of D.comps) { const o = byId(c.id); if (o.circle) o.w = Math.max(0.4, c.w + dw); else { o.w = Math.max(0.2, c.w + dw); o.h = Math.max(0.2, c.h + dh); } o.y = e.y; o.z = e.z; }
    }
    api.changed(false); draw();
  };
  cv.onpointerup = () => { const D = st.drag; st.drag = null; st.guides = []; if (D && D.mode !== 'pan' && D.mode !== 'marquee') commit(); else refresh(); };
  cv.onwheel = ev => { ev.preventDefault(); const [px, py] = local(ev), [y, z] = toCm(px, py);
    st.k = Math.min(400, Math.max(1, st.k * (ev.deltaY < 0 ? 1.15 : 1 / 1.15))); st.cy = y - (px - W() / 2) / st.k; st.cz = z + (py - H() / 2) / st.k; draw(); };
  cv.onkeydown = ev => {
    const k = ev.key, c = ev.ctrlKey || ev.metaKey, lk = k.toLowerCase();
    if (c && lk === 'z') ev.shiftKey ? redo() : undo();
    else if (c && lk === 'y') redo();
    else if (c && lk === 'a') { st.sel = new Set(els().filter(e => !e.meta.hidden && !locked(e)).map(e => e.id)); refresh(); }
    else if (k === 'Delete' || k === 'Backspace') del();
    else if (k === 'Escape') { st.sel.clear(); refresh(); }
    else if (k.startsWith('Arrow')) { const d = ev.shiftKey ? 1 : 0.1, [dy, dz] = { ArrowLeft: [-d, 0], ArrowRight: [d, 0], ArrowUp: [0, d], ArrowDown: [0, -d] }[k];
      const m = withCompanions(selEls()).map(e => ({ id: e.id })); if (m.length) op(() => shift(m, dy, dz)); }
    else return;
    ev.preventDefault();
  };

  // ---- toolbar
  root.onclick = ev => {
    const b = ev.target.closest('[data-act]'); if (!b || !root.contains(b)) return; const [a, arg] = b.dataset.act.split(':');
    if (a === 'add') add(arg); else if (a === 'del') del(); else if (a === 'undo') undo(); else if (a === 'redo') redo();
    else if (a === 'al') align(arg); else if (a === 'fit') { fit(); draw(); } else if (a === 'view3d') api.view3d();
    else if (a === 'bg') { api.setBg(undefined); st.img = null; st.imgSrc = null; refresh(); }
  };
  q('grid').onchange = q('snap').onchange = q('step').oninput = () => draw();
  q('bgfile').onchange = () => {
    const f = q('bgfile').files[0]; if (!f) return; const rd = new FileReader();
    rd.onload = () => { const im = new Image(); im.onload = () => {
      // kept in the vehicle JSON as a data URL: downscaled to 1600 px so a phone photo does not make the file tens of MB
      const sc = Math.min(1, 1600 / Math.max(im.width, im.height)), c = document.createElement('canvas'); c.width = Math.round(im.width * sc); c.height = Math.round(im.height * sc);
      c.getContext('2d').drawImage(im, 0, 0, c.width, c.height);
      const p = pEl(), old = api.bg() || {};
      api.setBg({ src: c.toDataURL('image/jpeg', 0.85), name: f.name, opacity: old.opacity ?? 0.5, w: old.w ?? r2(p ? p.w : 40), y: old.y ?? r2(p ? p.y : 0), z: old.z ?? r2(p ? p.z : 8) });
      refresh(); }; im.src = rd.result; };
    rd.readAsDataURL(f);
  };
  for (const [k, f] of [['bgop', 'opacity'], ['bgw', 'w'], ['bgy', 'y'], ['bgz', 'z']]) q(k).oninput = () => { const b = api.bg(); if (!b || q(k).value === '') return; b[f] = +q(k).value; api.setBg(b); draw(); };

  // ---- drawing
  const resizeCanvas = () => { const dpr = devicePixelRatio || 1; cv.width = Math.max(1, W() * dpr); cv.height = Math.max(1, H() * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0); draw(); };
  new ResizeObserver(resizeCanvas).observe(cv);
  function fit() {
    const b = all().length ? union(all()) : [-20, 20, -2, 16], bg = api.bg();
    if (bg && st.img) { const hh = bg.w * st.img.height / st.img.width / 2; b[0] = Math.min(b[0], bg.y - bg.w / 2); b[1] = Math.max(b[1], bg.y + bg.w / 2); b[2] = Math.min(b[2], bg.z - hh); b[3] = Math.max(b[3], bg.z + hh); }
    st.cy = (b[0] + b[1]) / 2; st.cz = (b[2] + b[3]) / 2;
    st.k = Math.max(1, Math.min(W() / ((b[1] - b[0]) * 1.25 || 40), H() / ((b[3] - b[2]) * 1.25 || 20)));
  }
  function path(pts) { ctx.beginPath(); pts.forEach(([y, z], i) => { const [x, yy] = toPx(y, z); i ? ctx.lineTo(x, yy) : ctx.moveTo(x, yy); }); ctx.closePath(); }
  function shapePath(e) {
    const [x, y] = toPx(e.y, e.z); ctx.beginPath();
    if (e.circle) { if (e.meta.half) { ctx.arc(x, y, e.r * st.k, Math.PI, 0); ctx.closePath(); } else ctx.arc(x, y, e.r * st.k, 0, 2 * Math.PI); }
    else ctx.rect(x - e.w / 2 * st.k, y - e.h / 2 * st.k, e.w * st.k, e.h * st.k);
  }
  function draw() {
    const s = S(); ctx.clearRect(0, 0, W(), H()); ctx.fillStyle = '#0d0e11'; ctx.fillRect(0, 0, W(), H()); if (!s) return;
    const g = grid() || 1, [ya, za] = toCm(0, H()), [yb, zb] = toCm(W(), 0);
    let step = g; while (step * st.k < 8) step *= 2;
    ctx.lineWidth = 1;
    for (let v = Math.floor(ya / step) * step; v <= yb; v += step) { const [x] = toPx(v, 0); ctx.strokeStyle = Math.abs(v) < 1e-6 ? '#3a4a66' : '#1a1d23'; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H()); ctx.stroke(); }
    for (let v = Math.floor(za / step) * step; v <= zb; v += step) { const [, y] = toPx(0, v); ctx.strokeStyle = Math.abs(v) < 1e-6 ? '#3a4a66' : '#1a1d23'; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W(), y); ctx.stroke(); }
    const bg = api.bg();
    if (bg?.src) {
      if (st.imgSrc !== bg.src) { st.imgSrc = bg.src; st.img = null; const im = new Image(); im.onload = () => { st.img = im; draw(); }; im.src = bg.src; }
      if (st.img) { const w = bg.w * st.k, h = w * st.img.height / st.img.width, [x, y] = toPx(bg.y, bg.z); ctx.globalAlpha = bg.opacity ?? 0.5; ctx.drawImage(st.img, x - w / 2, y - h / 2, w, h); ctx.globalAlpha = 1; }
    }
    const col = BACKLIGHT[s.backlight] || BACKLIGHT.white, sw = st.sel;
    if (s.panel) { path(panelOutline(s)); ctx.fillStyle = bg?.src ? 'rgba(38,40,45,0.45)' : '#26282d'; ctx.fill(); ctx.strokeStyle = sw.has('panel') ? '#4fa3ff' : '#666'; ctx.lineWidth = 1.5; ctx.stroke(); }
    for (const e of els()) {
      if (e.meta.hidden) continue;
      shapePath(e); ctx.lineWidth = 1.5;
      if (e.kind === 'pod' || e.kind === 'rpod') { ctx.fillStyle = bg?.src ? 'rgba(0,0,0,0.35)' : '#000'; ctx.fill(); ctx.strokeStyle = '#cfd3d8'; ctx.stroke(); }
      else if (e.kind === 'gauge') { ctx.fillStyle = bg?.src ? 'rgba(10,11,13,0.4)' : '#0a0b0d'; ctx.fill(); ctx.strokeStyle = col; ctx.stroke(); }
      else { ctx.fillStyle = bg?.src ? 'rgba(11,32,48,0.45)' : '#0b2030'; ctx.fill(); ctx.strokeStyle = e.kind === 'tablet' ? '#999' : '#7fd6ff'; ctx.setLineDash([4, 3]); ctx.stroke(); ctx.setLineDash([]); }
      if (e.kind !== 'pod' && e.kind !== 'rpod') { const [x, y] = toPx(e.y, e.z); ctx.fillStyle = e.kind === 'gauge' ? col : '#7fd6ff'; ctx.font = `${Math.max(9, Math.min(14, e.h * st.k / 4))}px sans-serif`;
        ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(e.kind === 'gauge' ? e.slot : e.label, x, e.meta.half ? y - e.r * st.k / 3 : y); }
      if (e.meta.locked) { const [x, y] = toPx(e.box[1], e.box[3]); ctx.fillStyle = '#ffb347'; ctx.fillRect(x - 3, y - 1, 6, 5); }
    }
    for (const id of sw) { const e = byId(id); if (!e) continue;
      const [x0, y0] = toPx(e.box[0], e.box[3]), [x1, y1] = toPx(e.box[1], e.box[2]);
      ctx.strokeStyle = '#4fa3ff'; ctx.setLineDash([5, 3]); ctx.lineWidth = 1; ctx.strokeRect(x0 - 2, y0 - 2, x1 - x0 + 4, y1 - y0 + 4); ctx.setLineDash([]);
      if (sw.size === 1 && !locked(e)) for (const hd of handles(e)) { const [x, y] = toPx(hd.y, hd.z); ctx.fillStyle = hd.k === 'v' ? '#ffb347' : '#fff'; ctx.fillRect(x - 4, y - 4, 8, 8); ctx.strokeStyle = '#000'; ctx.strokeRect(x - 4, y - 4, 8, 8); }
    }
    ctx.strokeStyle = '#00e5ff'; ctx.lineWidth = 1;
    for (const [ax, v] of st.guides) { ctx.beginPath(); if (ax) { const [, y] = toPx(0, v); ctx.moveTo(0, y); ctx.lineTo(W(), y); } else { const [x] = toPx(v, 0); ctx.moveTo(x, 0); ctx.lineTo(x, H()); } ctx.stroke(); }
    if (st.drag?.mode === 'marquee') { const [a, b] = [st.drag.a, st.drag.b]; ctx.strokeStyle = '#4fa3ff'; ctx.setLineDash([3, 3]); ctx.strokeRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); ctx.setLineDash([]); }
    ctx.fillStyle = '#8a909b'; ctx.font = '11px sans-serif'; ctx.textAlign = 'left'; ctx.textBaseline = 'bottom';
    ctx.fillText(`seen from the driver: y right, z up, cm | grid ${grid() || 'off'} | ${st.k.toFixed(1)} px/cm`, 6, H() - 4);
  }

  // ---- side panel: selection, panel outline, layers
  function el(tag, props = {}, ...kids) { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) { if (k.startsWith('on')) e[k] = v; else e.setAttribute(k, v); } e.append(...kids); return e; }
  function numIn(v, set, step = 0.1) { const i = el('input', { type: 'number', step }); i.value = v ?? ''; i.onfocus = begin; i.oninput = () => { if (i.value === '') return; set(+i.value); api.changed(false); draw(); }; i.onchange = commit; return i; }
  function chkIn(v, set, label) { const i = el('input', { type: 'checkbox' }); i.checked = !!v; i.onchange = () => op(() => set(i.checked)); return el('label', {}, i, ' ' + label); }
  function selIn(v, opts, set) { const s = el('select'); for (const o of opts) s.append(el('option', { value: o }, o)); s.value = v; s.onchange = () => set(s.value); return s; }
  const rowE = (label, ...kids) => el('div', { class: 'row' }, el('label', {}, label), ...kids);
  function renderSide() {
    if (side.contains(document.activeElement) && /INPUT|SELECT/.test(document.activeElement.tagName) && document.activeElement.type !== 'checkbox') return;   // typing: keep the field
    side.innerHTML = ''; const s = S(); if (!s) return;
    const list = [...st.sel].map(byId).filter(Boolean);
    const sb = el('div', { class: 'box' }, el('h3', {}, list.length === 1 ? list[0].label : `${list.length} selected`));
    if (list.length === 1 && list[0].kind !== 'panel') { const e = list[0], set = f => v => { byId(e.id)[f] = v; };
      sb.append(rowE('centre y z', numIn(r2(e.y), set('y')), numIn(r2(e.z), set('z'))));
      sb.append(e.circle ? rowE('radius', numIn(r2(e.r), set('r'))) : rowE('w h', numIn(r2(e.w), set('w')), numIn(r2(e.h), set('h'))));
      if (e.kind === 'gauge') sb.append(rowE('gauge slot', selIn(e.slot, GAUGES.filter(k => k === e.slot || !s.gauges[k]), v => setSlot(e.id, v))));
      if (e.circle) sb.append(el('div', { class: 'row' }, chkIn(e.meta.half, v => { meta(e.id).half = v; }, 'half circle (preview; the game builds a full dial)')));
      if (e.kind === 'tablet') sb.append(rowE('tilt °', numIn(s.tablet.lean, v => { s.tablet.lean = v; }, 0.5)),
        rowE('toward driver cm', numIn(r2(-(s.tablet.centre[0] ?? 0)), v => { s.tablet.centre[0] = r2(-v); }, 0.1)), el('div', { class: 'row' }, chkIn(s.tablet.housing, v => { s.tablet.housing = v; }, 'housing')));
      // own tilt / depth per dial or screen: car_dash.json gauges [y, z, r, x, lean], screens [y, z, w, h, x, lean] (x = dial-plane x)
      if (e.kind === 'gauge' || e.kind === 'screen') {
        const a = e.kind === 'gauge' ? s.gauges[e.slot] : s.screens[e.slot], ix = e.kind === 'gauge' ? 3 : 4, X0 = s.plane_x ?? -0.6;
        const fill = () => { while (a.length < ix) a.push(0); a[ix] ??= X0; a[ix + 1] ??= 0; };
        sb.append(rowE('tilt °', numIn(a[ix + 1] ?? 0, v => { fill(); a[ix + 1] = r2(v); }, 0.5)),
          rowE('toward driver cm', numIn(r2(X0 - (a[ix] ?? X0)), v => { fill(); a[ix] = r2(X0 - v); }, 0.1)),
          el('p', { class: 'small' }, 'Own angle (+ = top away from the driver) about its centre, and how far it stands out of the panel. Its pod is bored deeper so it fits.'));
      }
    } else if (!list.length) sb.append(el('p', { class: 'small' }, 'Click an element, or drag a box around several.'));
    side.append(sb);
    const pb = el('div', { class: 'box' }, el('h3', {}, 'panel outline'));
    if (!s.panel) pb.append(el('button', { 'data-act': 'none', onclick: () => op(() => { s.panel = [-18, 18, 0, 15]; }) }, 'add panel'));
    else { const pm = meta('panel');
      pb.append(rowE('shape', selIn(s.panel_shape || 'rect', ['rect', 'rounded', 'half_circle', 'circle', 'polygon'], setShape)),
        rowE('corner r', numIn(s.panel_corner ?? 3, v => { s.panel_corner = v; }, 0.5)), rowE('depth (back)', numIn(s.back ?? 2.5, v => { s.back = v; }, 0.1)),
        el('div', { class: 'row' }, chkIn(pm.locked !== false, v => { pm.locked = v; }, 'locked'), el('button', { onclick: () => { st.sel = new Set(['panel']); refresh(); } }, 'select')));
      if (s.panel_shape === 'polygon') pb.append(el('div', { class: 'row' }, el('button', { onclick: addVertex }, '+ vertex'), el('span', { class: 'small' }, 'unlock + select the panel, drag the orange vertices')));
    }
    side.append(pb);
    const lb = el('div', { class: 'box' }, el('h3', {}, 'layers (top first)'));
    for (const e of els().reverse()) {
      const vis = el('input', { type: 'checkbox', title: 'show' }); vis.checked = !e.meta.hidden; vis.onchange = () => op(() => { meta(e.id).hidden = !vis.checked; });
      const lk = el('input', { type: 'checkbox', title: 'lock' }); lk.checked = !!e.meta.locked; lk.onchange = () => op(() => { meta(e.id).locked = lk.checked; });
      const name = el('span', { class: 'lname' + (st.sel.has(e.id) ? ' sel' : '') }, e.label); name.onclick = ev => { if (ev.shiftKey) st.sel.add(e.id); else st.sel = new Set([e.id]); refresh(); };
      lb.append(el('div', { class: 'row layer' }, vis, lk, name, el('button', { title: 'bring forward', onclick: () => zmove(e.id, 1) }, '▲'), el('button', { title: 'send backward', onclick: () => zmove(e.id, -1) }, '▼')));
    }
    lb.append(el('p', { class: 'small' }, 'box 1 = shown, box 2 = locked. A hidden element is still written to car_dash; hiding is for tracing.'));
    side.append(lb);
  }
  function refresh() {
    const s = S(); if (!s) return;
    root.querySelector('[data-act="add:dial"]').disabled = root.querySelector('[data-act="add:half"]').disabled = GAUGES.every(k => s.gauges?.[k]);
    for (const k of ['mfd', 'upper']) root.querySelector(`[data-act="add:${k}"]`).disabled = !!s.screens?.[k];
    root.querySelector('[data-act="add:tablet"]').disabled = !!s.tablet;
    root.querySelector('[data-act="undo"]').disabled = !st.undo.length; root.querySelector('[data-act="redo"]').disabled = !st.redo.length;
    const bg = api.bg();
    for (const [k, f] of [['bgop', 'opacity'], ['bgw', 'w'], ['bgy', 'y'], ['bgz', 'z']]) if (document.activeElement !== q(k)) { q(k).value = bg ? bg[f] : ''; q(k).disabled = !bg; }
    root.querySelector('[data-act="bg:clear"]').disabled = !bg;
    for (const id of [...st.sel]) if (!byId(id)) st.sel.delete(id);
    renderSide(); draw();
  }
  return {
    sync() { if (st.fitted !== S()) { st.fitted = S(); st.sel.clear(); st.undo = []; st.redo = []; requestAnimationFrame(() => { fit(); draw(); }); fit(); } refresh(); },
    draw: refresh, elements: () => els(), selection: () => [...st.sel], toPx, pxPerCm: () => st.k,
  };
}
