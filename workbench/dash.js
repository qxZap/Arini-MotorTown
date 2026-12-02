// Dashboard designer: builds a preview of a dc_work/car_dash.json entry (the schema factory/car_dash.py reads).
// Frame: the Dashboard's own, Unreal cm; the driver looks +X, Y right, Z up; dials face -X at x = plane_x.
import * as THREE from 'three';
import { FACE_NEG_X, panelOutline, roundedRect } from './shapes.js';

const DEPTH = 1.6, WALL = 0.25;       // car_dash.py: pod recess depth (cm), the panel face is DEPTH toward the driver; pod floor WALL behind the dials
export const BACKLIGHT = { white: '#e8eef5', amber: '#ffb000', orange: '#ff7a1a', red: '#ff3030', green: '#5cff8a', blue: '#55aaff' };
const trim = new THREE.MeshStandardMaterial({ color: 0x1b1c1f, roughness: 0.7, side: THREE.DoubleSide });
const chrome = new THREE.MeshStandardMaterial({ color: 0xcfd3d8, metalness: 1, roughness: 0.25, side: THREE.DoubleSide });
const texCache = new Map();

function dialTexture(kind, s) {
  const max = kind === 'RPM' ? (s.cfg?.['RPM.MaxValue'] ?? 8) : kind === 'Speed' ? (s.cfg?.['Speed.MaxValue'] ?? 240) : 1;
  const col = BACKLIGHT[s.backlight] || BACKLIGHT.white, key = `${kind}|${max}|${col}|${s.digital}`;
  if (texCache.has(key)) return texCache.get(key);
  const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
  g.fillStyle = '#08090b'; g.beginPath(); g.arc(128, 128, 127, 0, 7); g.fill();
  g.strokeStyle = col; g.fillStyle = col; g.lineWidth = 3; g.textAlign = 'center'; g.textBaseline = 'middle';
  const a0 = 0.75 * Math.PI, span = 1.5 * Math.PI, ticks = kind === 'RPM' ? Math.round(max) : kind === 'Speed' ? Math.round(max / 20) : 4;
  for (let i = 0; i <= ticks; i++) {
    const a = a0 + span * i / ticks, x = Math.cos(a), y = Math.sin(a);
    g.beginPath(); g.moveTo(128 + 112 * x, 128 + 112 * y); g.lineTo(128 + 96 * x, 128 + 96 * y); g.stroke();
    const lab = kind === 'RPM' ? i : kind === 'Speed' ? (i % 2 ? '' : i * 20) : ['E', '', '½', '', 'F'][i];
    if (kind === 'Temp') { if (i === 0 || i === ticks) g.font = '28px sans-serif', g.fillText(i ? 'H' : 'C', 128 + 74 * x, 128 + 74 * y); }
    else { g.font = (kind === 'Speed' ? 20 : 26) + 'px sans-serif'; g.fillText(lab, 128 + 76 * x, 128 + 76 * y); }
  }
  g.font = '18px sans-serif'; g.fillText(kind === 'RPM' ? 'x1000 rpm' : kind === 'Speed' ? 'km/h' : kind, 128, 180);
  if (kind === 'RPM' && s.digital) { g.font = 'bold 34px monospace'; g.fillText('88', 128, 128); }
  const a = a0 + span * 0.3; g.strokeStyle = '#ff3b2f'; g.lineWidth = 5; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + 100 * Math.cos(a), 128 + 100 * Math.sin(a)); g.stroke();
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; texCache.set(key, t); return t;
}
function screenTexture(label) {
  if (texCache.has(label)) return texCache.get(label);
  const c = document.createElement('canvas'); c.width = 256; c.height = 128; const g = c.getContext('2d');
  g.fillStyle = '#0b2030'; g.fillRect(0, 0, 256, 128); g.fillStyle = '#7fd6ff'; g.font = '28px sans-serif'; g.textAlign = 'center'; g.fillText(label, 128, 72);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; texCache.set(label, t); return t;
}
const leanQ = deg => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), deg * Math.PI / 180).multiply(FACE_NEG_X);  // top tips away (+X)

// how much deeper the pod centred at (y, z) must go for the element in it: a dial / screen tilted by `lean` reaches
// half-height * sin(lean) behind its centre, plus however far it was sunk behind the dial plane. Same rule as car_dash.py.
export function podExtra(s, X0) {
  const els = [...Object.values(s.gauges || {}).filter(Array.isArray).map(g => [g[0], g[1], g[2], g[3], g[4]]),
               ...Object.values(s.screens || {}).map(a => [a[0], a[1], a[3] / 2, a[4], a[5]])];
  return (y, z) => {
    const e = els.find(g => Math.abs(g[0] - y) < 0.05 && Math.abs(g[1] - z) < 0.05); if (!e) return 0;
    return Math.max(0, Math.abs(Math.sin((e[4] || 0) * Math.PI / 180)) * e[2] + ((e[3] ?? X0) - X0));
  };
}

export function buildDash(s, ue2w) {
  const G = new THREE.Group(); if (!s) return G;
  const X0 = s.plane_x ?? -0.6, front = X0 - DEPTH, back = X0 + (s.back ?? 2.5);
  // half: workbench-only _designer flags (an upper half dial / pod); car_dash.py builds them round
  const dm = s._designer || {}, podHalf = (s.pods || []).map((p, i) => !!dm.pods?.[i]?.half);
  const round = (s.pods || []).map((p, i) => [p, podHalf[i]]).filter(([p]) => Array.isArray(p)).map(([p, h]) => [...p.slice(0, 3), h]), rects = (s.pods || []).filter(p => !Array.isArray(p)).map(p => p.rect);
  const extra = podExtra(s, X0);
  if (s.panel) {
    // shape u = -y (= view +Y), v = z; extruded along +X from the panel face to its back
    const shape = new THREE.Shape(panelOutline(s).map(([y, z]) => new THREE.Vector2(-y, z)));
    for (const [y, z, r, half] of round) { const hp = new THREE.Path(); hp.absarc(-y, z, r, 0, half ? Math.PI : 2 * Math.PI, !half); if (half) hp.closePath(); shape.holes.push(hp); }
    for (const [y, z, w, h] of rects) shape.holes.push(new THREE.Path([[-y - w / 2, z - h / 2], [-y + w / 2, z - h / 2], [-y + w / 2, z + h / 2], [-y - w / 2, z + h / 2]].map(p => new THREE.Vector2(...p))));
    // pods are BLIND recesses as car_dash.py bores them (front - 1 .. X0 + WALL): bored front part + a solid floor behind it.
    // (Bored the whole depth, the pods were see-through holes in this view while the game and the 2D designer show them closed.)
    const floor = Math.min(back, X0 + WALL), basis = new THREE.Matrix4().makeBasis(new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(1, 0, 0));
    const solid = new THREE.Shape(panelOutline(s).map(([y, z]) => new THREE.Vector2(-y, z)));
    // a pod holding a tilted element goes deeper (its own floor further back), so the element fits
    const deep = [...round.map(([y, z, r]) => ({ y, z, c: true, r })), ...rects.map(([y, z, w, h]) => ({ y, z, w, h }))].map(p => ({ ...p, e: extra(p.y, p.z) })).filter(p => p.e > 0);
    for (const p of deep) solid.holes.push(p.c ? (() => { const hp = new THREE.Path(); hp.absarc(-p.y, p.z, p.r, 0, 2 * Math.PI, true); return hp; })()
      : new THREE.Path([[-p.y - p.w / 2, p.z - p.h / 2], [-p.y + p.w / 2, p.z - p.h / 2], [-p.y + p.w / 2, p.z + p.h / 2], [-p.y - p.w / 2, p.z + p.h / 2]].map(q => new THREE.Vector2(...q))));
    for (const p of deep) {
      const x = Math.min(back - 0.05, floor + p.e), cap = new THREE.Mesh(p.c ? new THREE.CircleGeometry(p.r, 48) : new THREE.PlaneGeometry(p.w, p.h), trim);
      cap.quaternion.copy(FACE_NEG_X); cap.position.copy(ue2w([x, p.y, p.z])); G.add(cap);
      // (the extrusion builds the hole walls itself)
    }
    for (const [sh, x0, x1] of [[shape, front, floor], [solid, floor, back]]) {
      if (x1 - x0 <= 0.001) continue;
      const m = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: x1 - x0, bevelEnabled: false, curveSegments: 24 }), trim);
      m.quaternion.setFromRotationMatrix(basis); m.position.x = x0; G.add(m);
    }
    for (const [y, z, r, half] of round) { const b = new THREE.Mesh(new THREE.RingGeometry(r, r + 0.7, 48, 1, 0, half ? Math.PI : 2 * Math.PI), chrome); b.quaternion.copy(FACE_NEG_X); b.position.copy(ue2w([front - 0.05, y, z])); G.add(b); }
    for (const [y, z, w, h] of rects) {
      const sh = new THREE.Shape(roundedRect(-w / 2 - 0.7, w / 2 + 0.7, -h / 2 - 0.7, h / 2 + 0.7, 0).map(p => new THREE.Vector2(...p)));
      sh.holes.push(new THREE.Path(roundedRect(-w / 2, w / 2, -h / 2, h / 2, 0).map(p => new THREE.Vector2(...p))));
      const b = new THREE.Mesh(new THREE.ShapeGeometry(sh), chrome); b.quaternion.copy(FACE_NEG_X); b.position.copy(ue2w([front - 0.05, y, z])); G.add(b);
    }
  }
  for (const [kind, g] of Object.entries(s.gauges || {})) {
    const mat = new THREE.MeshStandardMaterial({ map: dialTexture(kind, s), emissive: 0xffffff, emissiveMap: dialTexture(kind, s), emissiveIntensity: 0.9 });
    if (Array.isArray(g)) {
      const d = new THREE.Mesh(dm.meta?.['gauge:' + kind]?.half ? new THREE.CircleGeometry(g[2], 48, 0, Math.PI) : new THREE.CircleGeometry(g[2], 48), mat);
      d.quaternion.copy(leanQ(g[4] || 0)); d.position.copy(ue2w([(g[3] ?? X0) - 0.01, g[0], g[1]])); G.add(d);
    } else if (g?.c) {        // a dial on a measured plane: centre + in-plane right/up (mesh cm)
      const R = ue2w(g.right).normalize(), U = ue2w(g.up).normalize(), N = new THREE.Vector3().crossVectors(R, U);
      const d = new THREE.Mesh(new THREE.CircleGeometry(g.r, 48), mat);
      d.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(R, U, N)); d.position.copy(ue2w(g.c)); G.add(d);
    }
  }
  for (const [k, a] of Object.entries(s.screens || {})) {
    const [y, z, w, h, sx, lean] = a, q = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: screenTexture(k === 'mfd' ? 'MFD' : 'telltales'), emissive: 0xffffff, emissiveMap: screenTexture(k === 'mfd' ? 'MFD' : 'telltales'), emissiveIntensity: 0.8 }));
    q.quaternion.copy(leanQ(lean || 0)); q.position.copy(ue2w([(sx ?? X0) - 0.03, y, z])); G.add(q);
  }
  if (s.tablet) {
    const t = s.tablet, grp = new THREE.Group(); grp.position.copy(ue2w(t.centre)); grp.quaternion.copy(leanQ(t.lean || 0));
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(t.w, t.h), new THREE.MeshStandardMaterial({ map: screenTexture('MAP'), emissive: 0xffffff, emissiveMap: screenTexture('MAP'), emissiveIntensity: 0.8 }));
    grp.add(scr);
    if (t.housing) { const hb = new THREE.Mesh(new THREE.BoxGeometry(t.w + 1.6, t.h + 1.6, 1.4), trim); hb.position.z = -0.75; grp.add(hb); }
    G.add(grp);
  }
  return G;
}

// starting points for a new dashboard; every field is car_dash.json's except panel_shape / panel_corner (preview + future builder)
export const DASH_PRESETS = {
  'twin round': () => ({ style: 'analog', panel: [-15, 15, 1, 14.5], panel_shape: 'rounded', pods: [[-7, 8, 5.4], [7, 8, 5.4]],
    gauges: { RPM: [-7, 8, 5.2], Speed: [7, 8, 5.2] }, screens: { upper: [0, 2.2, 6.4, 1.6] } }),
  'three pods': () => ({ style: 'analog', panel: [-18.5, 18.5, 1.6, 14.4], panel_shape: 'rect', pods: [[-11.6, 8, 5.2], [0, 8, 5.2], [11.6, 8, 5.2]],
    gauges: { RPM: [-11.6, 8, 5], Speed: [0, 8, 5], Fuel: [11.6, 10.5, 2.3], Temp: [11.6, 5.5, 2.3] }, screens: {} }),
  'central speedo': () => ({ style: 'central', panel: [-20, 20, -0.6, 13.8], panel_shape: 'rounded', pods: [[-13.7, 8, 4.66], [0, 8, 6], [13.7, 8, 4.66]],
    gauges: { RPM: [-13.7, 8, 4.46], Speed: [0, 8, 5.8], Fuel: [13.7, 9.8, 1.66], Temp: [13.7, 6.2, 1.66] }, screens: { upper: [0, 1.3, 6.4, 1.6] } }),
  'wide TFT': () => ({ style: 'wide', panel: [-20, 20, -0.6, 13.8], panel_shape: 'rounded', panel_corner: 2,
    pods: [[-13.7, 8, 4.66], { rect: [-4.75, 8, 4.66, 8.85] }, [4.2, 8, 4.66], [14.6, 8, 3.76]],
    gauges: { RPM: [-13.7, 8, 4.46], Speed: [4.2, 8, 4.46], Fuel: [14.6, 9.8, 1.66], Temp: [14.6, 6.2, 1.66] }, screens: { mfd: [-4.75, 8, 4.66, 8.85], upper: [0, 1.34, 6.4, 1.6] } }),
  'half circle': () => ({ style: 'analog', panel: [-17, 17, 0, 15], panel_shape: 'half_circle', pods: [[-8, 6, 4.6], [8, 6, 4.6], [0, 10.5, 2.6]],
    gauges: { RPM: [-8, 6, 4.4], Speed: [8, 6, 4.4], Fuel: [0, 10.5, 2.4] }, screens: {} }),
  'round binnacle': () => ({ style: 'pods', panel: [-9, 9, -1, 17], panel_shape: 'circle', pods: [[0, 8, 6.5]], gauges: { Speed: [0, 8, 6.3] }, screens: {} }),
  'race': () => ({ kind: 'race', style: 'race', digital: true, panel: [-12, 12, 2, 12], panel_shape: 'rect', pods: [{ rect: [0, 7, 14, 7] }],
    gauges: { RPM: [0, 7, 3.4] }, screens: { mfd: [0, 7, 14, 7] } }),
};
export function newDash(name, display) {
  return { _gen: false, _workbench: true, ref: `${display} (workbench: ${name})`, kind: 'car', digital: false, mfd_widget: 'car', backlight: 'white',
    plane_x: -0.6, back: 2.5, cfg: { 'RPM.MaxValue': 8, 'Speed.MaxValue': 260 }, needle_scale: { RPM: 0.9, Speed: 0.9, Fuel: 0.75, Temp: 0.75 }, ...DASH_PRESETS[name]() };
}
