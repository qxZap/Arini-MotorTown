// Vehicle workbench. Every value in the document is Unreal: cm, X forward, Y right, Z up, rotations [pitch, yaw, roll] deg.
// The 3D view is right-handed Z-up with Y flipped (Blender's frame): ue2w / w2ue are the only conversions.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { TransformControls } from 'three/addons/controls/TransformControls.js';
import { FBXLoader } from 'three/addons/loaders/FBXLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { buildDash, DASH_PRESETS, newDash } from './dash.js';
import { mirrorShape, MIRROR_SHAPES, FACE_NEG_X, offsetOutline } from './shapes.js';
import { createDesigner, removePod, TABLET_DEFAULT } from './designer.js';

const D2R = Math.PI / 180, R2D = 180 / Math.PI;
const r1 = v => Math.round(v * 10) / 10, r2 = v => Math.round(v * 100) / 100;
export const ue2w = a => new THREE.Vector3(a[0], -a[1], a[2]);
export const w2ue = v => [r2(v.x), r2(-v.y), r2(v.z)];
// UE FRotator (pitch, yaw, roll) = Yaw * Pitch * Roll; in the flipped frame yaw and pitch change sign, roll does not
const rotToQuat = r => new THREE.Quaternion().setFromEuler(new THREE.Euler((r[2] || 0) * D2R, -(r[0] || 0) * D2R, -(r[1] || 0) * D2R, 'ZYX'));
const quatToRot = q => { const e = new THREE.Euler().setFromQuaternion(q, 'ZYX'); return [r2(-e.y * R2D), r2(-e.z * R2D), r2(e.x * R2D)]; };
const $ = s => document.querySelector(s);
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// ---------------------------------------------------------------- scene
const view = $('#view');
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(devicePixelRatio);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
view.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x202329);
const camera = new THREE.PerspectiveCamera(45, 1, 1, 100000);
camera.up.set(0, 0, 1); camera.position.set(-450, -350, 250);
const orbit = new OrbitControls(camera, renderer.domElement);
orbit.target.set(0, 0, 80); orbit.zoomToCursor = true; orbit.update();      // zoom where the mouse points (big hulls)
const hemi = new THREE.HemisphereLight(0xdde6ff, 0x30302a, 1.6); hemi.position.set(0, 0, 1); scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 1.8); sun.position.set(-300, -500, 800); scene.add(sun);
const grid = new THREE.GridHelper(1000, 20, 0x555a66, 0x30343c); grid.rotation.x = Math.PI / 2; scene.add(grid);
const axes = new THREE.AxesHelper(60); scene.add(axes);    // red = +X forward, green = display +Y = UE LEFT, blue = up
const tc = new TransformControls(camera, renderer.domElement);
tc.setSize(0.7); scene.add(tc);
tc.addEventListener('dragging-changed', e => { orbit.enabled = !e.value; if (!e.value) markDirty(); });
tc.addEventListener('objectChange', () => { const it = items.get(selected); if (it && it.fromHandle) { it.fromHandle(); refreshFields(); } });

const dzEl = $('#designer');      // the dashboard designer overlays the left of the view; the 3D view keeps the rest
function resize() {
  const dw = dzEl.style.display === 'flex' ? dzEl.offsetWidth : 0, w = Math.max(50, view.clientWidth - dw), h = view.clientHeight;
  renderer.domElement.style.marginLeft = dw + 'px'; renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();
const clock = new THREE.Clock();
renderer.setAnimationLoop(() => { fly(clock.getDelta()); renderer.render(scene, camera); });

// free-fly: W/A/S/D move, Q/C down, E/Space up, Shift x4; only while the mouse is over the 3D view and no field has focus
const flyKeys = new Set(); let overView = false;
renderer.domElement.addEventListener('pointerenter', () => { overView = true; });
renderer.domElement.addEventListener('pointerleave', () => { overView = false; flyKeys.clear(); });
addEventListener('blur', () => flyKeys.clear());
addEventListener('keyup', e => { flyKeys.delete(e.code); if (e.key === 'Shift') flyKeys.delete('Shift'); });
function fly(dt) {
  if (!flyKeys.size || !overView) return;
  const L = cur?.body_max && cur?.body_min ? cur.body_max[0] - cur.body_min[0] : 400;
  // speed follows the orbit distance: fine work inside a 70 m hull, fast crossing when zoomed out
  const v = Math.max(100, Math.min(Math.max(150, L * 0.5), camera.position.distanceTo(orbit.target) * 1.2)) * (flyKeys.has('Shift') ? 4 : 1) * Math.min(dt, 0.1);
  const f = camera.getWorldDirection(new THREE.Vector3()), r = new THREE.Vector3().crossVectors(f, camera.up).normalize(), d = new THREE.Vector3();
  if (flyKeys.has('KeyW')) d.add(f); if (flyKeys.has('KeyS')) d.sub(f); if (flyKeys.has('KeyD')) d.add(r); if (flyKeys.has('KeyA')) d.sub(r);
  if (flyKeys.has('KeyE') || flyKeys.has('Space')) d.z += 1; if (flyKeys.has('KeyQ') || flyKeys.has('KeyC')) d.z -= 1;
  if (!d.lengthSq()) return;
  d.normalize().multiplyScalar(v); camera.position.add(d); orbit.target.add(d); orbit.update();
}

const carRoot = new THREE.Group(); scene.add(carRoot);      // body + parts
const itemsRoot = new THREE.Group(); scene.add(itemsRoot);  // everything editable
// FBX files name their source textures (pack paths, .tga); the view replaces every material, so never fetch them
const texless = new THREE.LoadingManager(); texless.setURLModifier(u => /\.(png|jpe?g|tga|bmp|tiff?|dds|psd)$/i.test(u) ? 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7' : u);
const fbx = new FBXLoader(texless);

// ---------------------------------------------------------------- state
let VEH = [], cur = null, doc = null, dirty = false, selected = null, tab = 'scene';
const items = new Map();       // id -> {id, group, label, handle, fromHandle, fields, remove}
const slotMats = new Map();    // material slot name -> material (one per name, toggled by visibility)
let bodyObj = null, wheelObj = null, partObjs = {}, bodyMeshes = [];
let HS = 1, xray = false;      // handle scale (vehicle length / 6 m, at least 1); see-through hull

function status(t, cls = '') { const s = $('#status'); s.textContent = t; s.className = cls; }
function markDirty() {
  if (doc?.readonly) return status(`${cur?.key}: a reference vehicle, read-only -- nothing here is saved`, 'ok');
  dirty = true; status(`${cur?.key}: unsaved changes`, 'dirty');
}

// ---------------------------------------------------------------- vehicle list
async function loadList() {
  VEH = await (await fetch('/api/vehicles')).json();
  renderList();
}
function renderList() {
  const f = $('#filter').value.toLowerCase();
  $('#svlist').innerHTML = VEH.filter(v => !f || (v.key + v.display + v.kit).toLowerCase().includes(f)).map(v =>
    `<li data-k="${esc(v.key)}" class="${cur?.key === v.key ? 'sel' : ''}" title="${esc(v.kit)}"><span class="dot ${v.saved ? 'saved' : ''}"></span>${esc(v.display)}<span class="k">${v.ref ? 'ref' : v.body ? (v.boat ? 'boat' : '') : 'no fbx'}</span></li>`).join('');
}
$('#filter').oninput = renderList;
$('#svlist').onclick = e => { const li = e.target.closest('li'); if (li) openVehicle(li.dataset.k); };

async function openVehicle(key, reseed = false) {
  fitCache.clear();
  if (dirty && !confirm('Discard unsaved changes?')) return;
  status(`loading ${key}...`);
  const resp = await (await fetch('/api/vehicle/' + encodeURIComponent(key))).json();
  if (resp.error) return status(resp.error, 'err');
  cur = { key, ...resp };
  doc = structuredClone(reseed ? resp.seed : resp.doc);
  doc.view ??= {};
  doc.view.groups ??= {}; doc.view.slots ??= {}; doc.view.parts ??= {};
  dirty = false; selected = null; tc.detach();
  renderList();
  await loadMeshes();
  grid.scale.setScalar(Math.max(1, Math.ceil(((cur.body_max?.[0] ?? 200) - (cur.body_min?.[0] ?? -200)) / 1000)));
  HS = Math.sqrt(Math.max(1, ((cur.body_max?.[0] ?? 200) - (cur.body_min?.[0] ?? -200)) / 600)); openSeats.clear();   // visible across a 70 m hull, not huge up close
  rebuild(); renderTabs(); setCam('side');
  status(`${key} (${resp.saved && !reseed ? 'saved file' : 'from pipeline'}) - ${doc.kit}`, 'ok');
}
$('#bReseed').onclick = () => cur && confirm('Start again from the pipeline values? (unsaved; Save to keep)') && (dirty = false, openVehicle(cur.key, true).then(markDirty));

// ---------------------------------------------------------------- meshes
const SLOT_COLOURS = { Body_0: 0x8fa3bf, Body_1: 0x5c6b80, Windows: 0x88bbdd, Trim: 0x3a3d44, Seat_01: 0x6b4e3d, Seat_02: 0x6b4e3d,
  Dashboard_01: 0x2c2e33, SoftTop: 0x222222, RollCage_01: 0x444444, WindowTrim_01: 0x222222 };
function slotMat(name) {
  if (slotMats.has(name)) return slotMats.get(name);
  const lamp = /Light|Lamp|Emergency/.test(name);
  let col = SLOT_COLOURS[name] ?? (lamp ? (/Tail|Brake|Red/.test(name) ? 0xff3322 : /Signal|Blinker|Side/.test(name) ? 0xffaa00 : /Blue/.test(name) ? 0x3355ff : 0xfff2cc) : hashCol(name));
  const m = new THREE.MeshStandardMaterial({ color: col, roughness: 0.6, metalness: 0.1, side: THREE.DoubleSide,
    transparent: name === 'Windows', opacity: name === 'Windows' ? 0.25 : 1, depthWrite: name !== 'Windows',
    emissive: lamp ? col : 0, emissiveIntensity: lamp ? 0.6 : 0 });
  m.name = name; m.visible = doc.view.slots[name] !== false; m.userData.base = [m.transparent, m.opacity, m.depthWrite]; slotMats.set(name, m); applyXray(m); return m;
}
function applyXray(m) { const [t, o, d] = m.userData.base; m.transparent = xray || t; m.opacity = xray ? Math.min(o, 0.18) : o; m.depthWrite = !xray && d; m.needsUpdate = true; }
function hashCol(s) { let h = 0; for (const c of s) h = (h * 31 + c.charCodeAt(0)) >>> 0; return new THREE.Color().setHSL((h % 360) / 360, 0.35, 0.5).getHex(); }

function loadFbx(rel) {
  return new Promise((ok, bad) => fbx.load(`/api/file/${encodeURIComponent(cur.key)}/${rel}`, ok, undefined, bad));
}
// the loader's output -> the view frame: Blender's FBX exporter writes Y-up, so turn it Z-up; scale file units to cm
function wrap(obj) {
  const g = new THREE.Group(); g.add(obj);
  g.rotation.x = doc.mesh.up === 'z' ? 0 : Math.PI / 2;
  const s = doc.mesh.scale || 1; g.scale.set(s, doc.mesh.mirror_y ? -s : s, s);
  obj.traverse(o => { if (o.isMesh) {
    o.userData.ucx = /^U(CX|BX|SP|CP)_/.test(o.name);
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    const nm = mats.map(m => o.userData.ucx ? ucxMat : slotMat(m.name || 'mat'));
    o.material = Array.isArray(o.material) ? nm : nm[0];
    o.visible = !o.userData.ucx || doc.view.ucx === true;
  } });
  return g;
}
const ucxMat = new THREE.MeshBasicMaterial({ color: 0x33ff88, wireframe: true, transparent: true, opacity: 0.35 });

function autoScale(obj) {
  // compare the raw file's length with the kit's measured body length (info.json body_min/max, cm)
  const g = new THREE.Group(); const c = obj.clone(); g.add(c); g.rotation.x = doc.mesh.up === 'z' ? 0 : Math.PI / 2; g.updateMatrixWorld(true);
  const b = new THREE.Box3().setFromObject(c); const L = b.max.x - b.min.x;
  const ref = cur.body_min && cur.body_max ? cur.body_max[0] - cur.body_min[0] : null;
  let s = ref ? ref / L : (L < 30 ? 100 : 1);
  const snapTo = [1, 100, 0.01, 10, 0.1, 2.54].find(k => Math.abs(s / k - 1) < 0.05);
  return { scale: snapTo ?? r2(s), raw: L };
}

async function loadMeshes() {
  carRoot.clear(); bodyObj = wheelObj = null; partObjs = {}; bodyMeshes = []; slotMats.clear(); pick.sel.clear(); pick.islands = new Map();
  if (cur.ref_geo) return loadRefMeshes();
  if (!doc.mesh.fbx) { status('no body FBX for this vehicle', 'err'); return; }
  try {
    const raw = await loadFbx(doc.mesh.fbx);
    const a = autoScale(raw); cur.detected = a;
    if (!doc.mesh.scale) doc.mesh.scale = a.scale;
    bodyObj = wrap(raw); carRoot.add(bodyObj);
    raw.traverse(o => { if (o.isMesh && !o.userData.ucx) bodyMeshes.push(o); });
    bodyObj.visible = doc.view.groups.body !== false;
    const sw = cur.files.find(f => f.endsWith('_SteeringWheel.fbx') && !f.includes('/'));
    if (sw) wheelObj = wrap(await loadFbx(sw));
    for (const p of Object.keys(doc.view.parts)) if (doc.view.parts[p]) await togglePart(p, true);
  } catch (e) { console.error(e); status('FBX load failed: ' + e.message, 'err'); }
}
// a reference vehicle: the blueprint's own meshes (refdump: LOD0 triangles in UE cm), each at its hull-space transform
function loadRefMeshes() {
  const geos = new Map(), mat = slotMat('Body_0'), b64 = (t, T) => { const s = atob(t), u = new Uint8Array(s.length);
    for (let i = 0; i < s.length; i++) u[i] = s.charCodeAt(i); return new T(u.buffer); };
  bodyObj = new THREE.Group(); carRoot.add(bodyObj);
  for (const m of doc.ref_meshes || []) {
    const g = cur.ref_geo[m.mesh]; if (!g) continue;
    if (!geos.has(m.mesh)) {
      const p = b64(g.positions, Float32Array); for (let i = 1; i < p.length; i += 3) p[i] = -p[i];      // UE y right -> view y left
      const bg = new THREE.BufferGeometry(); bg.setAttribute('position', new THREE.BufferAttribute(p, 3));
      bg.setIndex(new THREE.BufferAttribute(b64(g.indices, Uint32Array), 1)); bg.computeVertexNormals(); geos.set(m.mesh, bg);
    }
    const o = new THREE.Mesh(geos.get(m.mesh), mat); o.name = m.component;
    o.position.copy(ue2w(m.loc)); o.quaternion.copy(rotToQuat(m.rot)); o.scale.set(...m.scale);
    bodyObj.add(o); bodyMeshes.push(o);
  }
  bodyObj.visible = doc.view.groups.body !== false;
}
async function togglePart(rel, on) {
  doc.view.parts[rel] = on;
  if (on && !partObjs[rel]) { partObjs[rel] = wrap(await loadFbx(rel)); carRoot.add(partObjs[rel]); }
  if (partObjs[rel]) partObjs[rel].visible = on;
}
async function reloadMeshes() { await loadMeshes(); rebuild(); }

// remove an item: the pipeline's own components (added by an op) can go; the ones that are part of the vehicle's
// blueprint cannot -- say so instead of doing nothing
const NOT_REMOVABLE = {
  seat: "the seats are the vehicle's seat array: they cannot be removed here (the pipeline places them)",
  light: "this one cannot be removed",
  fitting: "this fitting is part of the vehicle's blueprint: it cannot be removed -- switch it off instead",
};
function removeItem(it) {
  if (!it) return;
  if (!it.remove) { status(NOT_REMOVABLE[it.group === 'spotlights' ? 'light' : it.group === 'seats' ? 'seat' : 'fitting'] || 'this one cannot be removed', 'err'); return; }
  if (!confirm(`Remove ${it.label}?`)) return;
  it.remove(); selected = null; rebuild(); markDirty(); status(`${it.label} removed -- save (Ctrl+S) to write it into the boat's file`, 'ok');
}

// ---------------------------------------------------------------- editable items
const GROUPS = [
  ['steering_wheel', 'Steering wheel'], ['dashboard', 'Dashboard'], ['room_mirror', 'Room mirror'], ['side_mirrors', 'Side mirrors'],
  ['exhausts', 'Exhausts'], ['seats', 'Seats / passengers'], ['interior_lights', 'Interior lights'], ['spotlights', 'Lamps & spotlights'],
  ['extra_mirrors', 'Extra mirrors'], ['custom_sockets', 'Custom sockets'], ['cargo_spaces', 'Cargo spaces'],
  ['components', 'Fittings (radar, panels, doors, winches, ...)'], ['parts', 'Parts (what the game fits on it)'],
  ['wheels', 'Wheels'], ['com', 'Centre of gravity'],
];
const FIT_COL = { radar: 0x33ffee, panel: 0xff66cc, door: 0xc08040, winch: 0xaaaaff, interaction: 0x66ff66, mesh: 0xdddd55, component: 0x88ff88 };
const PART_COL = { lights: 0xfff0a0, radar: 0x33ffee, seats: 0xffcc99, winches: 0xaaaaff, panels: 0xff66cc, props: 0x9fb4c8, other: 0x88ff88 };
const openSeats = new Set();   // seat folders expanded in the tree
const openLamps = new Set();   // lamp folders expanded in the tree
const ADDABLE = { exhausts: addExhaust, seats: addPassenger, interior_lights: addInteriorLight, spotlights: addSpot, custom_sockets: addCustom, cargo_spaces: addCargo, extra_mirrors: () => addExtraMirror() };
const gvis = g => doc.view.groups[g] !== false;

function handle(loc, rot, size = 3, col = 0xffd24a) {
  const h = new THREE.Mesh(new THREE.SphereGeometry(size * HS, 12, 8), new THREE.MeshBasicMaterial({ color: col, depthTest: false, transparent: true, opacity: 0.85 }));
  h.renderOrder = 10; h.position.copy(ue2w(loc)); if (rot) h.quaternion.copy(rotToQuat(rot));
  return h;
}
// a plain socket object (loc + rot): the handle writes straight back into it
function addItem(id, group, label, obj, opts = {}) {
  const h = opts.handle || handle(obj.loc, opts.rot === false ? null : (obj.rot || [0, 0, 0]), opts.size, opts.col);
  h.userData.itemId = id;
  const it = { id, group, label, handle: h, rot: opts.rot !== false,
    fromHandle: opts.fromHandle || (() => { obj.loc = w2ue(h.position); if (it.rot) obj.rot = quatToRot(h.quaternion); opts.after?.(); }),
    fields: opts.fields, remove: opts.remove, obj, issueTarget: opts.issueTarget || obj };
  if (opts.visual) { const v = opts.visual(); if (v) { v.traverse(o => o.userData.itemId = id); h.add(v); } }
  h.visible = gvis(group); itemsRoot.add(h); items.set(id, it); return it;
}

function rebuild() {
  itemsRoot.clear(); items.clear(); mannequins.clear();
  if (!doc) return;
  const sw = doc.steering_wheel;
  // The tree item is labelled "SteeringWheel socket": dragging it must move the SOCKET, and the wheel follows it
  // (25 Nov: it dragged the wheel's own position instead, so the socket never changed in the game).
  const swSocket = { get loc() { return sw.centre; }, set loc(v) { const off = (sw.loc || sw.centre).map((c, i) => c - (sw.centre || sw.loc)[i]); sw.centre = v; sw.loc = v.map((c, i) => c + off[i]); },
                      get rot() { return sw.rot; }, set rot(v) { sw.rot = v; }, centre: sw.centre, radius: sw.radius, own_mesh: sw.own_mesh, show: sw.show, flag: sw.flag, source: sw.source, tilt_deg: sw.tilt_deg };
  addItem('steering', 'steering_wheel', 'SteeringWheel socket', swSocket, { size: 2.5, col: 0xff7744,
    visual: () => {
      const g = new THREE.Group();
      if (wheelObj && sw.own_mesh !== false && sw.show !== false) g.add(wheelObj);
      else if (sw.show !== false) { const t = new THREE.Mesh(new THREE.TorusGeometry(sw.radius || 18, 1.4, 8, 40), new THREE.MeshStandardMaterial({ color: 0x222222 }));
        t.rotation.y = Math.PI / 2; g.add(t); }
      return g;
    },
    after: () => { sw.tilt_deg = sw.rot[0]; positionDash(); rebuildSeat(0); } });

  const dsh = doc.dashboard;
  // 27 Nov 2026 round 11 (user: the yacht's dash could not be found): a boat's dash is an item even without a designed
  // car_dash -- its cooked mesh (e.g. the speedboat binnacle) is shown as a stand-in box and moves like any dash (loc / tilt
  // on its socket, built by apply_boats.py as the Dashboard ops)
  if (dsh?.car_dash || (doc.kind === 'boat' && dsh?.anchor)) {
    const meshName = (dsh.mesh || '').split('/').pop();
    const it = addItem('dashboard', 'dashboard', dsh.car_dash ? 'Dashboard (car_dash)' : `Dashboard (${meshName || 'mesh'})`, dsh, { size: 2.5, col: 0x44ddff,
      handle: (() => { const f = dashFrame(), hh = handle([0, 0, 0], null, 2.5, 0x44ddff); hh.position.copy(f.pos); hh.quaternion.copy(f.quat); return hh; })(),
      visual: () => dsh.car_dash ? buildDash(dsh.car_dash, ue2w) : dashStandIn(),
      fromHandle: () => { const f = dashFrame(), iq = f.sq.clone().invert();
        dsh.loc = w2ue(it.handle.position.clone().sub(f.base).applyQuaternion(iq)); dsh.tilt = r2(-quatToRot(iq.multiply(it.handle.quaternion))[0]); positionDash(); } });
  }
  if (doc.room_mirror) addItem('room_mirror', 'room_mirror', 'Room mirror' + (doc.room_mirror.enabled ? '' : ' (off)'), doc.room_mirror,
    { col: 0xc0c0ff, visual: () => mirrorMesh(doc.room_mirror, true) });
  for (const s of ['L', 'R']) { const m = doc.side_mirrors?.[s]; if (m) addItem('mirror_' + s, 'side_mirrors', `Side mirror ${s}` + (m.enabled ? '' : ' (off)'), m,
    { col: 0xc0c0ff, visual: () => mirrorMesh(m, false) }); }
  (doc.extra_mirrors || []).forEach((m, i) => addItem('xmirror:' + i, 'extra_mirrors', m.name + (m.enabled === false ? ' (off)' : ''), m,
    { col: 0xc0c0ff, visual: () => mirrorMesh(m, false), remove: () => doc.extra_mirrors.splice(i, 1) }));
  (doc.exhausts || []).forEach((e, i) => addItem('exhaust:' + i, 'exhausts', e.name, e, { col: 0x999999,
    visual: () => { const c = new THREE.Mesh(new THREE.CylinderGeometry(e.r || 4, e.r || 4, 14, 16, 1, true), new THREE.MeshStandardMaterial({ color: e.add_mesh ? 0xd0d0d0 : 0x777777, metalness: 0.8, roughness: 0.3, side: THREE.DoubleSide }));
      c.rotation.z = Math.PI / 2; c.position.x = -5; return c; },   // the pipe runs back from the socket along local -X (yaw 180 points it out the rear)
    remove: () => doc.exhausts.splice(i, 1) }));
  doc.seats.forEach((s, i) => addSeatItems(s, i));
  (doc.interior_lights || []).forEach((l, i) => addItem('ilight:' + i, 'interior_lights', lightName(l.name) + (l.enabled === false ? ' (off)' : ''), l,
    { rot: false, col: 0xffee88, visual: () => bulb(l), remove: () => doc.interior_lights.splice(i, 1) }));
  (doc.spotlights || []).forEach((l, i) => {
    const id = 'spot:' + i;
    let prev = { loc: [...(l.loc || [0, 0, 0])], rot: [...(l.rot || [0, 0, 0])] };   // the pose before this move (a field edit writes l.loc first)
    // a lamp is a FOLDER (17 Dec): the light carries its fixture meshes (members) rigidly -- G / R on the lamp moves the
    // projector barrel, the housing, the lens with it, offsets and turns kept; ▸ in the tree opens it to move one alone
    const it = addItem(id, 'spotlights', lampLabel(l), l,
      { col: 0xffffff, size: 2, visual: () => spot(l, id), remove: l.removable === false ? null : () => doc.spotlights.splice(i, 1),
        fromHandle: () => {
          const h = it.handle, loc0 = prev.loc, rot0 = prev.rot, p0 = ue2w(loc0), q0 = rotToQuat(rot0);
          const dq = h.quaternion.clone().multiply(q0.clone().invert());
          l.loc = w2ue(h.position); l.rot = quatToRot(h.quaternion); prev = { loc: [...l.loc], rot: [...l.rot] };
          (l.members || []).forEach((m, j) => {
            if (sameVec(m.loc, loc0) && sameVec(m.rot || [0, 0, 0], rot0)) { m.loc = [...l.loc]; m.rot = [...l.rot]; }   // the body AT the light stays exactly on it
            else { m.loc = w2ue(ue2w(m.loc).sub(p0).applyQuaternion(dq).add(h.position)); m.rot = quatToRot(dq.clone().multiply(rotToQuat(m.rot || [0, 0, 0]))); }
            const mh = items.get(`lampm:${i}:${j}`)?.handle; if (mh) { mh.position.copy(ue2w(m.loc)); mh.quaternion.copy(rotToQuat(m.rot)); }
          });
        } });
    (l.members || []).forEach((m, j) => {
      const mi = addItem(`lampm:${i}:${j}`, 'spotlights', `  ${l.name}.${m.name}`, m,
        { col: 0xffffff, size: 1.5, visual: () => fitVisual(m, id), remove: null, issueTarget: l });   // its mesh selects the folder
      mi.lampOf = i;
      mi.handle.material.visible = false; mi.handle.raycast = () => {};     // picked from the tree only (folder open)
      mi.handle.traverse(o => { if (o !== mi.handle) o.userData.itemId = id; });   // anything of it in the view = the whole lamp
    });
  });
  (doc.custom_sockets || []).forEach((c, i) => addItem('custom:' + i, 'custom_sockets', c.name, c,
    { col: 0x88ff88, size: 2, visual: () => new THREE.AxesHelper(15), remove: () => doc.custom_sockets.splice(i, 1) }));
  (doc.components || []).forEach((c, i) => { if (c.socket) return addWinch(c, i);
    const s0 = c.component === 'DriverSeatInteractionSphere' && doc.seats?.length;   // listed in the driver's seat folder
    addItem('fit:' + i, s0 ? 'seats' : 'components', s0 ? `  ${doc.seats[0].name}.interaction` : fitLabel(c), c,
      { col: FIT_COL[c.kind] ?? 0x88ff88, size: 2.5, visual: () => fitVisual(c, 'fit:' + i),
        remove: c.removable === false ? null : () => doc.components.splice(i, 1) }).fitSeat = s0 ? 0 : null; });
  // the parts the game fits on the vehicle: an overview (read-only) -- the meshes are drawn by the fittings / lights
  // groups, so here every part gets a marker and its name
  const drawn = new Set([...(doc.components || []), ...(doc.spotlights || []), ...(doc.seats || [])]
    .map(x => x.component || x.socket).filter(Boolean));
  (doc.parts || []).forEach((p, i) => addItem('part:' + i, 'parts', `${p.name} (${p.role || 'part'})`, p,
    { col: PART_COL[p.role] ?? 0x8fa8bd, size: 2, rot: false, visual: () => partVisual(p, 'part:' + i, !drawn.has(p.component)),
      fromHandle: () => {} }));
  (doc.cargo_spaces || []).forEach((c, i) => addItem('cargo:' + i, 'cargo_spaces', c.name, c,
    { rot: false, size: 4, col: CARGO_COL[c.type] ?? 0x66dd88, visual: () => cargoBox(c), remove: doc.readonly ? null : () => doc.cargo_spaces.splice(i, 1) }));
  for (const [k, w] of Object.entries(doc.suspension?.wheels || {})) {
    const o = { loc: [w.x, w.y, w.z] };
    addItem('wheel:' + k, 'wheels', k, o, { rot: false, col: 0x66aaff,
      visual: () => { const c = new THREE.Mesh(new THREE.CylinderGeometry(w.d / 2, w.d / 2, w.w, 28), new THREE.MeshStandardMaterial({ color: 0x1a1a1a, transparent: true, opacity: 0.55 })); return c; },
      after: () => { [w.x, w.y, w.z] = o.loc; }, issueTarget: w });
  }
  if (doc.suspension?.com) addItem('com', 'com', 'Centre of gravity (' + doc.suspension.com.mode + ')', doc.suspension.com, { rot: false, size: 5, col: 0xff44ff,
    visual: () => new THREE.AxesHelper(25), after: () => { doc.suspension.com.mode = 'override'; } });
  applyLightMode();
  updateBeams();
  if (selected && !items.has(selected)) { selected = null; refreshFields(); }
  attachSelected(); renderTree();      // never re-renders the panel: that (via select) was what threw every tab back to Scene
}
// Where the game puts the dash: the mesh hangs on its socket (boats: dashboard.anchor = the COOKED hull's DashboardAttachSocketName
// socket, its rotation included), DashboardMeshLocation in that socket's frame, turned by DashboardMeshRotation (= -tilt).
// Cars keep the old frame: the SteeringWheel socket, unrotated (no cooked data to check against).
function dashFrame() {
  // 2 Dec 2026: a dash on the SteeringWheel socket moves WITH the wheel -- the build moves that socket to the wheel's centre
  // (boat_sockets_workbench.py), so drawing the dash on the old socket hid the superyacht's dash inside its console
  const a = doc.dashboard.anchor, onWheel = a?.socket === 'SteeringWheel' && doc.steering_wheel?.centre;
  const sq = rotToQuat((onWheel ? doc.steering_wheel.rot : a?.rot) || [0, 0, 0]), base = ue2w((onWheel ? doc.steering_wheel.centre : a?.loc) || doc.steering_wheel.loc);
  return { base, sq, pos: base.clone().add(ue2w(doc.dashboard.loc).applyQuaternion(sq)), quat: sq.clone().multiply(rotToQuat([-(doc.dashboard.tilt ?? 15), 0, 0])) };
}
function positionDash() {
  const it = items.get('dashboard'); if (!it) return;
  const f = dashFrame(); it.handle.position.copy(f.pos); it.handle.quaternion.copy(f.quat);
}
// a boat dash with no car_dash design: a binnacle-sized box (UE cm, dials facing -X) standing in for its cooked mesh
function dashStandIn() {
  const m = new THREE.Mesh(new THREE.BoxGeometry(8, 36, 22), new THREE.MeshStandardMaterial({ color: 0x2c2e33, emissive: 0x0a3344 }));
  m.position.copy(ue2w([0, 0, 11])); return m;
}
function rebuildDashVisual() {
  const it = items.get('dashboard'); if (!it) return rebuild();
  it.handle.clear(); const v = doc.dashboard.car_dash ? buildDash(doc.dashboard.car_dash, ue2w) : dashStandIn(); v.traverse(o => o.userData.itemId = 'dashboard'); it.handle.add(v);
}
const add3 = (a, b) => a.map((x, i) => x + (b?.[i] || 0)), sub3 = (a, b) => a.map((x, i) => x - b[i]);

// ---------------------------------------------------------------- mirrors, bulbs, spots
const mirrorGlassMat = new THREE.MeshStandardMaterial({ color: 0xdfe8f0, metalness: 1, roughness: 0.05, side: THREE.DoubleSide });
function mirrorMesh(m, room) {
  const g = new THREE.Group();
  const pts = mirrorShape(m.glass, room ? 0 : Math.sign(m.loc[1]));                       // [[y, z], ...] cm in the glass plane, UE local
  m.glass.points_out = pts.map(p => p.map(r2));           // saved so a builder can cut this exact outline
  const shape = new THREE.Shape(pts.map(([y, z]) => new THREE.Vector2(y, z)));
  const glass = new THREE.Mesh(new THREE.ShapeGeometry(shape), m.enabled === false ? new THREE.MeshBasicMaterial({ color: 0x555555, wireframe: true }) : mirrorGlassMat);
  glass.quaternion.copy(FACE_NEG_X);                       // reflecting side faces local -X (the game's mirror quad)
  const fr = m.frame ??= { thickness: 0.8, depth: 0.6, colour: '#1e1e1e' }, fmat = new THREE.MeshStandardMaterial({ color: new THREE.Color(fr.colour || '#1e1e1e'), roughness: 0.6 });
  const back = new THREE.Mesh(new THREE.ExtrudeGeometry(shape, { depth: room ? 2 : 4, bevelEnabled: false }), fmat);
  back.quaternion.copy(FACE_NEG_X); back.position.x = 0.15; back.scale.z = -1;
  g.add(glass, back);
  if (fr.thickness > 0) {     // the bezel: the outline grown by thickness, glass cut out, standing depth cm toward the viewer
    const ring = new THREE.Shape(offsetOutline(pts, fr.thickness).map(([y, z]) => new THREE.Vector2(y, z))); ring.holes.push(new THREE.Path(pts.map(([y, z]) => new THREE.Vector2(y, z))));
    const f = new THREE.Mesh(new THREE.ExtrudeGeometry(ring, { depth: Math.max(0.05, fr.depth || 0), bevelEnabled: false }), fmat);
    f.quaternion.copy(FACE_NEG_X); f.position.x = 0.15; g.add(f);
  }
  return g;
}

function bulb(l) {
  const g = new THREE.Group();
  const s = l.bulb?.size || 6, mat = l.material || {};
  const geo = l.bulb?.shape === 'sphere' ? new THREE.SphereGeometry(s / 2, 16, 12) : l.bulb?.shape === 'tube' ? new THREE.CylinderGeometry(s / 6, s / 6, s, 12) : new THREE.CylinderGeometry(s / 2, s / 2, 0.8, 24);
  const on = l.enabled !== false && lightsOn;
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: new THREE.Color(mat.colour || l.colour || '#fff1d6'), emissiveIntensity: on ? (mat.emissive ?? 4) : 0.05 }));
  if (l.bulb?.shape === 'tube') m.rotation.z = Math.PI / 2;
  g.add(m);
  if (/DomeLightSlot$/.test(l.name || '')) { const b = domeBeams(l.colour); b.quaternion.copy(rotToQuat([-90, 0, 0])); g.add(b); }
  if (on) { const p = new THREE.PointLight(new THREE.Color(l.colour || '#ffe8c0'), (l.intensity ?? 1) * 4000, l.radius || 120, 2); p.userData.preview = true; g.add(p); }
  return g;
}
// The interior dome part fitted in a DomeLightSlot (Cars/Parts/InteriorLight/FrontDomeLight*, read 23 Nov 2026) holds two
// SpotLights at local yaw +20 / -20 (pitch 0), OuterConeAngle 70 (a 140 deg cone), AttenuationRadius 100 (2 m version: 200).
// The slot's own +X is therefore the beam axis; vanilla slots pitch it -90 = straight down. Drawn as those two real cones.
// A winch: the WinchMountN holder (its component location) carries the cooked CraneN socket the rope leaves from, at
// `socket` in the holder's frame. The handle IS the winch point: moving it moves the holder so the socket lands there,
// rotating turns the holder about that point (vehicle_mod/build.py: holder = point - rot(socket)). Saved as the holder's
// location / rotation, so the override layer writes exactly what the mounts mod would.
const winchPoint = c => w2ue(ue2w(c.loc).add(ue2w(c.socket).applyQuaternion(rotToQuat(c.rot || [0, 0, 0]))));
function holderFor(c, point, rot) { return w2ue(ue2w(point).sub(ue2w(c.socket).applyQuaternion(rotToQuat(rot)))); }
function textSprite(t, col = '#ffb347') {
  const cv = document.createElement('canvas'); cv.width = 256; cv.height = 64; const g = cv.getContext('2d');
  g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect(0, 8, 256, 48); g.fillStyle = col; g.font = 'bold 34px sans-serif';
  const tw = g.measureText(t).width; if (tw > 248) g.font = `bold ${Math.floor(34 * 248 / tw)}px sans-serif`;     // long names shrink, never clip
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(t, 128, 33);
  const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(cv), depthTest: false, transparent: true }));
  sp.renderOrder = 11; sp.scale.set(40 * HS, 10 * HS, 1); return sp;
}
function addWinch(c, i) {
  const o = { get loc() { return winchPoint(c); }, set loc(p) { c.loc = holderFor(c, p, c.rot || [0, 0, 0]); },
              get rot() { return c.rot || [0, 0, 0]; }, set rot(r) { const p = winchPoint(c); c.rot = r; c.loc = holderFor(c, p, r); },
              get component() { return c.component; }, get kind() { return 'winch'; }, get mesh() { return c.holder; } };
  const it = addItem('fit:' + i, 'components', `${c.slot} winch — ${c.name}`, o, { col: 0xff8c1a, size: 2,
    visual: () => {
      // ONE thing per slot: the winch as it sits in game (its drum centre on the socket, turned with the holder), an arrow for
      // where it points (the winch's +X, the way the mounts mod aims one), the slot label; the holder only with "winch holders"
      const id = 'fit:' + i, g = new THREE.Group(); g.add(winchMesh(c, id));
      const arrow = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(c.winch === 'tug' ? 70 : 22, 0, 0), 80 * Math.max(1, HS / 2), 0xff8c1a, 22, 12);
      arrow.traverse(x => { if (x.material) { x.material.depthTest = false; x.renderOrder = 10; } }); g.add(arrow);
      const lab = textSprite(c.slot); lab.position.z = (c.winch === 'tug' ? 90 : 40) + 8 * HS; g.add(lab);
      if (doc.view.groups.holders) {
        const off = ue2w(c.socket).negate();
        const box = new THREE.Mesh(new THREE.BoxGeometry(...c.holder_size), new THREE.MeshBasicMaterial({ color: 0x8a8f99, wireframe: true, transparent: true, opacity: 0.6 }));
        box.position.copy(off); g.add(box);
        g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), off]), new THREE.LineDashedMaterial({ color: 0xffb347, dashSize: 6, gapSize: 4 })).computeLineDistances());
      }
      return g;
    },
    issueTarget: c });
  return it;
}

// The winch part at a slot. Tug tow winch: the real factory meshes (dc_work/factory/winch, tug_winch.py: pivot = drum centre,
// drum along Y, vanilla Winch_Tow convention at 2.5x). Light boat winch (vanilla Winch_01, a cooked asset): a stand-in at its
// real size from the part's bounds -- frame 37 x 61 x 34 cm, drum 20 cm x 48 cm along Y, the hook 17 cm ahead, 21 cm left.
const winchMat = new THREE.MeshStandardMaterial({ color: 0x3b3f46, roughness: 0.6, metalness: 0.3 }), drumMat = new THREE.MeshStandardMaterial({ color: 0xd9a400, roughness: 0.5 });
function winchMesh(c, id) {
  const g = new THREE.Group();
  if (c.winch === 'tug' && c.fbx?.every(f => cur.files.includes(f))) {
    for (const f of c.fbx) (fitCache.get(f) || fitCache.set(f, loadFbx(f)).get(f)).then(raw => {
      const w = new THREE.Group(), o = raw.clone(); w.add(o); w.rotation.x = Math.PI / 2;
      o.traverse(m => { if (m.isMesh) { m.material = /Drum/.test(f) ? drumMat : winchMat; m.userData.itemId = id; } }); g.add(w);
    }).catch(e => console.warn('winch mesh', f, e));
    return g;
  }
  const part = (geo, mat, p, rx = 0) => { const m = new THREE.Mesh(geo, mat); m.position.copy(ue2w(p)); m.rotation.x = rx; m.userData.itemId = id; g.add(m); };
  part(new THREE.BoxGeometry(37, 61, 4), winchMat, [2, 0, -13]);                     // base plate
  for (const y of [-28, 28]) part(new THREE.BoxGeometry(30, 4, 30), winchMat, [2, y, 2]);    // side frames
  part(new THREE.CylinderGeometry(10, 10, 48, 24), drumMat, [0, 0, 0]);               // drum along Y (a cylinder's axis is its Y)
  part(new THREE.BoxGeometry(6, 20, 6), winchMat, [17, 0, 0]);                        // fairlead
  part(new THREE.TorusGeometry(4.5, 1.4, 8, 16, Math.PI * 1.4), drumMat, [17, -21, -8], Math.PI / 2);   // the hook
  return g;
}

// a fitting with its own factory FBX (radar pods, the sub's instruments): the real mesh at the component's transform, its
// screen face (slot RadarFace / DepthFace) dark green as in game; selectable and moved with the fitting. Meshes are raw cm,
// imported at 1.0, pivot = the component's origin.
const fitCache = new Map();
// the parts a vehicle carries: a marker with the part's name at its place (the mesh is drawn by the fittings / lights
// groups). A part nothing else draws gets its own mesh when we have the FBX.
function partVisual(p, id, own) {
  const g = new THREE.Group();
  const lab = textSprite(p.name); lab.scale.set(20 * HS, 5 * HS, 1); lab.position.z = 22 * HS; g.add(lab);
  const box = (s) => { const m = new THREE.Mesh(new THREE.BoxGeometry(...s),
      new THREE.MeshBasicMaterial({ color: 0x9fb4c8, wireframe: true, transparent: true, opacity: 0.5 }));
    m.userData.itemId = id; g.add(m); };
  if (p.fbx && cur.files.includes(p.fbx)) {
    (fitCache.get(p.fbx) || fitCache.set(p.fbx, loadFbx(p.fbx)).get(p.fbx)).then(raw => {
      const w = new THREE.Group(), o = raw.clone(); w.add(o); w.rotation.x = Math.PI / 2;
      o.traverse(m => { if (m.isMesh) { m.userData.itemId = id; } });
      if (own) g.add(w);                       // nothing else draws this part: show the mesh itself
      box(fbxSize(o) || [26, 26, 26]);          // and always a box of its real size, so the part reads as a thing
    }).catch(() => box(p.size || [26, 26, 26]));
    return g;
  }
  box(p.size || [26, 26, 26]);
  return g;
}
// the real size of a loaded mesh (cm): the union of its meshes' bounding boxes (the FBX pivot = the component's origin)
function fbxSize(raw) {
  let mn = null, mx = null;
  raw.traverse(o => { if (!o.isMesh || !o.geometry) return; o.geometry.computeBoundingBox();
    const b = o.geometry.boundingBox; if (!mn) { mn = b.min.clone(); mx = b.max.clone(); } else { mn.min(b.min); mx.max(b.max); } });
  return mn ? mx.clone().sub(mn).toArray().map(x => Math.abs(x) || 1) : null;
}
// a control panel (the boats' ramp / gangway / hatch / door panels): the Kira control box at its real size, in the panel's
// own frame, with the label of what it controls. The mesh is a cooked game asset (Kira_Truck_Rollback_ControlBox), so the
// box is its bounding box (ExtendedBounds, serve.PANEL_BOX).
function fitLabel(c) {
  if (c.kind !== 'panel') return `${c.name} (${c.kind})`;
  return `${c.name} — ${c.label || 'panel'}`;
}
function fitVisual(c, id) {
  const g = new THREE.Group(); g.add(new THREE.AxesHelper(12 * HS));
  if (c.enabled === false) { g.add(new THREE.Mesh(new THREE.BoxGeometry(14, 14, 14), new THREE.MeshBasicMaterial({ color: 0x555555 }))); return g; }
  if (c.kind === 'panel') {
    const [sx, sy, sz] = c.box || [26.8, 23.2, 28.4];
    const m = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), new THREE.MeshStandardMaterial({ color: 0x9aa7b8, emissive: 0x1d242c, roughness: 0.45, metalness: 0.25 }));
    m.position.copy(ue2w(c.box_off || [0, 0, 0])); m.userData.itemId = id; g.add(m);
    const lab = textSprite(c.label || 'panel'); lab.scale.set(26 * HS, 6.5 * HS, 1); lab.position.z = 34 * HS; g.add(lab);
    return g;
  }
  if (!c.fbx || !cur.files.includes(c.fbx)) return g;
  (fitCache.get(c.fbx) || fitCache.set(c.fbx, loadFbx(c.fbx)).get(c.fbx)).then(raw => {
    const w = new THREE.Group(), o = raw.clone(); w.add(o); w.rotation.x = Math.PI / 2;      // the FBX is Y-up, as the hulls
    o.traverse(m => { if (m.isMesh) { const mats = Array.isArray(m.material) ? m.material : [m.material];
      const nm = mats.map(x => fitMat(x.name || 'mat')); m.material = Array.isArray(m.material) ? nm : nm[0]; m.userData.itemId = id; } });
    g.add(w);
  }).catch(e => console.warn('fitting mesh', c.fbx, e));
  return g;
}
function fitMat(name) {
  if (/Face$/.test(name)) return new THREE.MeshStandardMaterial({ color: 0x0c3d1c, emissive: 0x0f6a2a, emissiveIntensity: 0.6, roughness: 0.3, side: THREE.DoubleSide });
  return new THREE.MeshStandardMaterial({ color: /Chrome/.test(name) ? 0xb8bcc4 : 0x26282c, metalness: /Chrome/.test(name) ? 0.8 : 0.1, roughness: 0.5, side: THREE.DoubleSide });
}
function domeBeams(colour, len = 60) {
  const g = new THREE.Group(), ang = 70 * D2R;
  // the lamp itself: SM_FrontDomeLight is a 2.4 x 10.2 x 5.1 cm housing (its ExtendedBounds; the triangles cannot be read
  // from a cooked UE 5.5 mesh here), lens on its +X face -- the face the beams leave from
  const body = new THREE.Mesh(new THREE.BoxGeometry(2.4, 10.2, 5.1), new THREE.MeshStandardMaterial({ color: 0xd8d8d0, roughness: 0.6 }));
  const lens = new THREE.Mesh(new THREE.PlaneGeometry(8.6, 3.6), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff1d6, emissiveIntensity: lightsOn ? 2 : 0.1, side: THREE.DoubleSide }));
  lens.rotation.y = Math.PI / 2; lens.position.x = 1.22; g.add(body, lens);
  for (const yaw of [20, -20]) {     // the part's two SpotLights at local (2.27, +-3, 0), yaw +-20
    const c = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(ang) * len * 0.5, len * 0.5, 24, 1, true),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(colour || '#ffe8c0'), wireframe: true, transparent: true, opacity: 0.3 }));
    c.rotation.z = Math.PI / 2; c.position.x = len / 4;                    // opens along +X
    const ray = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(200, 0, 0)]),
      new THREE.LineBasicMaterial({ color: new THREE.Color(colour || '#ffe8c0') }));   // the 2 m reach along the beam axis
    const p = new THREE.Group(); p.add(c, ray); p.position.copy(ue2w([2.27, yaw > 0 ? 3 : -3, 0])); p.quaternion.copy(rotToQuat([0, yaw, 0])); g.add(p);
  }
  return g;
}
const sameVec = (a, b) => a && b && a.length === b.length && a.every((x, k) => Math.abs(x - b[k]) < 0.005);
function spot(l, id) {
  if (/DomeLightSlot$/.test(l.name)) {     // a part slot, not a lamp: show what the fitted dome part really lights
    const g = domeBeams(l.colour);
    if (lightsOn && l.enabled !== false) for (const yaw of [20, -20]) {
      const s = new THREE.SpotLight(new THREE.Color('#ffe8c0'), 4000, 200, 70 * D2R, 0.5, 2), d = new THREE.Vector3(100, 0, 0).applyQuaternion(rotToQuat([0, yaw, 0]));
      s.target.position.copy(d); g.add(s, s.target);
    }
    return g;
  }
  // the beam: the cone the game draws -- the light's own cone (OuterConeAngle) and its reach (AttenuationRadius).
  // The drawn length is capped so a 200 m beam does not swamp a 70 m boat; the real reach is in the fields.
  const reach = l.range || 1500, len = Math.min(reach, 3000), ang = (l.angle_deg || 35) * D2R;
  const off = l.enabled === false || l.intensity_ue === 0;      // off: a grey cone, so it is obvious it is out
  const g = new THREE.Group();
  if (!l.members?.length && l.fbx && cur.files.includes(l.fbx)) {       // the body it wears (a stand-in / own mesh); a folder's fixtures draw themselves
    (fitCache.get(l.fbx) || fitCache.set(l.fbx, loadFbx(l.fbx)).get(l.fbx)).then(raw => {
      const w = new THREE.Group(), o = raw.clone(); w.add(o); w.rotation.x = Math.PI / 2;
      // loaded after addItem tagged the visual: tag it here, or a click on the body falls through to whatever is behind it
      o.traverse(m => { if (m.isMesh) { m.material = fitMat(m.material?.name || 'mat'); if (id) m.userData.itemId = id; } });
      g.add(w);
    }).catch(() => {});
  }
  const beam = new THREE.Group();
  const cone = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(ang / 2) * len, len, 24, 1, true),
    new THREE.MeshBasicMaterial({ color: off ? 0x5a5a5a : new THREE.Color(l.colour || '#fff'), wireframe: true, transparent: true,
      opacity: off ? 0.06 : 0.10, depthTest: false }));      // through the hull: the beam must be visible where it points
  cone.renderOrder = 9; cone.userData.op0 = off ? 0.06 : 0.10;
  cone.rotation.z = Math.PI / 2; cone.position.x = len / 2;     // opens along local +X: the light's forward
  beam.add(cone);
  if (l.inner_deg) {          // the hot core of the beam
    const inAng = l.inner_deg * D2R, ic = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(inAng / 2) * len, len, 20, 1, true),
      new THREE.MeshBasicMaterial({ color: off ? 0x6a6a6a : 0xfff3c0, wireframe: true, transparent: true, opacity: off ? 0.05 : 0.07, depthTest: false }));
    ic.renderOrder = 9; ic.userData.op0 = off ? 0.05 : 0.07;
    ic.rotation.z = Math.PI / 2; ic.position.x = len / 2; beam.add(ic);
  }
  // the aim: an arrow along the light's forward axis (+X), so a lamp pointing the wrong way is obvious
  const arrow = new THREE.ArrowHelper(new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 0, 0), Math.min(len * 0.22, 300), off ? 0x777777 : 0xffcc44, 40, 20);
  arrow.traverse(x => { if (x.material) { x.material.depthTest = false; x.renderOrder = 10; } });
  beam.add(arrow);
  g.add(beam);
  g.userData.beam = beam;
  if (l.high_beam) {     // its own high-beam lamp: same place and aim, its own cone
    const hl = 45, ha = (l.high_beam.angle_deg || l.angle_deg || 35) * D2R;
    const hc = new THREE.Mesh(new THREE.ConeGeometry(Math.tan(ha / 2) * hl, hl, 20, 1, true), new THREE.MeshBasicMaterial({ color: 0x88bbff, wireframe: true, transparent: true, opacity: 0.35 }));
    hc.rotation.z = Math.PI / 2; hc.position.x = hl / 2; g.add(hc);
  }
  if (lightsOn && l.enabled !== false) {
    const s = new THREE.SpotLight(new THREE.Color(l.colour || '#fff'), (l.intensity ?? 2) * 20000, l.range || 1500, ang / 2, 0.35, 2);
    s.position.set(0, 0, 0); s.target.position.set(100, 0, 0); g.add(s, s.target);
  }
  return g;
}

// cargo space: MTVehicleCargoSpace is a 1 m cube centred on its location, RelativeScale3D = size in metres
const CARGO_COL = { Container: 0x4fa3ff, Tanker: 0xffa040, DryBulk: 0xc8a050, Dump: 0xa07040, CarCarrier: 0xff4fd8, Box: 0x66dd88 };
const CARGO_TYPES = ['Default', 'Box', 'CarCarrier', 'Container', 'Tanker', 'DryBulk', 'Dump'];
function cargoBox(c) {
  const col = CARGO_COL[c.type] ?? 0x66dd88, geo = new THREE.BoxGeometry(...c.size_m.map(m => Math.max(1, m * 100)));
  const g = new THREE.Group();
  g.add(new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0.18, depthWrite: false, side: THREE.DoubleSide })),
    new THREE.LineSegments(new THREE.EdgesGeometry(geo), new THREE.LineBasicMaterial({ color: col, transparent: true, opacity: 0.8, depthTest: false })));
  g.children[1].renderOrder = 9;     // the outline shows through the hull: most holds sit inside it
  const lab = textSprite(`${c.type || 'Default'} ${c.size_m.map(r1).join(' x ')} m`);   // which box this is, at its top
  const lw = Math.max(40 * HS, c.size_m[1] * 40); lab.scale.set(lw, lw / 4, 1); lab.position.z = c.size_m[2] * 50 + 12 * HS; g.add(lab);
  return g;
}
function addCargo() {
  const l = doc.cargo_spaces.at(-1), n = doc.cargo_spaces.length;
  doc.cargo_spaces.push(l ? { ...structuredClone(l), name: `CargoSpace_WB${n}`, component: null, loc: [l.loc[0], r2(l.loc[1] + l.size_m[1] * 100), l.loc[2]] }
    : { name: `CargoSpace_WB${n}`, component: null, loc: [0, 0, (cur.body_max?.[2] ?? 150) + 50], size_m: [2, 2, 1], type: 'Default' });
}

// ---------------------------------------------------------------- seats + mannequin (1.80 m, built from the seat joints)
const JOINTS = ['bum', 'neck', 'knee_l', 'knee_r', 'foot_l', 'foot_r', 'pov'];
const mannequins = new Map();
const skin = new THREE.MeshStandardMaterial({ color: 0xc8a27a, roughness: 0.8 }), cloth = new THREE.MeshStandardMaterial({ color: 0x3d5a80, roughness: 0.9 });
function limb(a, b, r, mat) {
  const d = new THREE.Vector3().subVectors(b, a), L = d.length();
  const m = new THREE.Mesh(new THREE.CapsuleGeometry(r, Math.max(0.1, L), 4, 10), mat);
  m.position.copy(a).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); return m;
}
function mannequin(s, isDriver) {
  const g = new THREE.Group(), k = s.scale || 1, W = p => ue2w(p), up = new THREE.Vector3(0, 0, 1);
  const bum = W(s.bum), neck = W(s.neck), hip = bum.clone().addScaledVector(up, 9 * k);
  const yq = rotToQuat([0, s.rot?.[1] || 0, 0]), side = new THREE.Vector3(0, -1, 0).applyQuaternion(yq);   // view -Y = UE +Y (right), turned with the seat
  const hipL = hip.clone().addScaledVector(side, -9 * k), hipR = hip.clone().addScaledVector(side, 9 * k);
  const torso = limb(hip, neck.clone().addScaledVector(up, -4 * k), 14 * k, cloth); torso.visible = !(isDriver && povMode); g.add(torso);
  const head = new THREE.Mesh(new THREE.SphereGeometry(10.5 * k, 20, 14), skin); head.position.copy(neck).addScaledVector(up, 15 * k); g.add(head);
  head.visible = !(isDriver && povMode);     // the driver camera sits inside the head
  const nk = limb(neck, head.position, 5 * k, skin); nk.visible = head.visible; g.add(nk);
  for (const [h, kn, ft] of [[hipL, W(s.knee_l), W(s.foot_l)], [hipR, W(s.knee_r), W(s.foot_r)]]) {
    g.add(limb(h, kn, 7.5 * k, cloth), limb(kn, ft, 5.5 * k, cloth));
    const shoe = new THREE.Mesh(new THREE.BoxGeometry(26 * k, 10 * k, 8 * k), new THREE.MeshStandardMaterial({ color: 0x222222 }));
    shoe.position.copy(ft).add(new THREE.Vector3(9 * k, 0, -2 * k).applyQuaternion(yq)); shoe.quaternion.copy(yq); g.add(shoe);
  }
  // arms: to the wheel rim at 10 and 2 o'clock for the driver, to the lap for passengers
  const sw = doc.steering_wheel, sq = rotToQuat(sw.rot || [0, 0, 0]), sc = ue2w(sw.loc), rr = sw.radius || 18;
  for (const sg of [-1, 1]) {
    const sh = neck.clone().addScaledVector(up, -6 * k).addScaledVector(side, sg * 19 * k);
    const hand = isDriver ? sc.clone().add(new THREE.Vector3(0, -sg * rr * 0.87, rr * 0.5).applyQuaternion(sq))
      : W(sg < 0 ? s.knee_l : s.knee_r).lerp(hip, 0.4).addScaledVector(up, 8 * k);
    const elbow = sh.clone().lerp(hand, 0.5).addScaledVector(up, -10 * k);
    g.add(limb(sh, elbow, 4.5 * k, cloth), limb(elbow, hand, 4 * k, skin));
  }
  if (isDriver && s.pov) { const eye = new THREE.Mesh(new THREE.ConeGeometry(4, 10, 4), new THREE.MeshBasicMaterial({ color: 0xff3366, wireframe: true }));
    eye.position.copy(W(s.pov)); eye.rotation.z = -Math.PI / 2; g.add(eye); }
  g.visible = s.show !== false && gvis('seats');
  return g;
}
function rebuildSeat(i) {
  const s = doc.seats[i]; if (!s) return;
  const old = mannequins.get(i); if (old) itemsRoot.remove(old);
  const m = mannequin(s, i === 0); m.traverse(o => o.userData.itemId = `seat:${i}:bum`); mannequins.set(i, m); itemsRoot.add(m);
}
function addSeatItems(s, i) {
  for (const j of JOINTS) {
    if (!s[j]) continue;
    const id = `seat:${i}:${j}`;
    const o = j === 'bum' ? { loc: s[j], rot: s.rot || [0, 0, 0] } : { loc: s[j] };
    addItem(id, 'seats', j === 'bum' ? `${s.name} (${s.socket || 'new'})` : `  ${s.name}.${j}`, o, { rot: j === 'bum', size: j === 'bum' ? 3.5 : 2, col: j === 'bum' ? 0xff9944 : 0xffcc99,
      after: () => {
        if (j === 'bum') {     // the seat folder: the cushion carries the whole seat (joints, eye, interaction point) and turns it
          const q = rotToQuat(o.rot).multiply(rotToQuat(s.rot || [0, 0, 0]).invert()), b0 = ue2w(s.bum), b1 = ue2w(o.loc);
          const carry = p => w2ue(ue2w(p).sub(b0).applyQuaternion(q).add(b1));
          for (const jj of JOINTS) if (jj !== 'bum' && s[jj]) { s[jj] = carry(s[jj]); items.get(`seat:${i}:${jj}`)?.handle.position.copy(ue2w(s[jj])); }
          for (const f of items.values()) if (f.fitSeat === i) { f.obj.loc = carry(f.obj.loc); f.handle.position.copy(ue2w(f.obj.loc)); }
          if (s.rot || o.rot.some(Boolean)) s.rot = [...o.rot];
        }
        s[j] = o.loc; rebuildSeat(i);
      },
      remove: null, issueTarget: s });      // the seats are the vehicle's seat array: they cannot be removed here
    items.get(id).seat = i;
  }
  rebuildSeat(i);
}
function scaleSeat(i, k) {
  const s = doc.seats[i], f = k / (s.scale || 1);
  for (const j of JOINTS) if (j !== 'bum' && s[j]) s[j] = s[j].map((x, n) => r2(s.bum[n] + (x - s.bum[n]) * f));
  s.scale = k; rebuild();
}

// ---------------------------------------------------------------- adders
function addExhaust() { const l = doc.exhausts.at(-1); doc.exhausts.push({ name: `Exhaust_${doc.exhausts.length}`, loc: l ? [l.loc[0], -l.loc[1], l.loc[2]] : [-200, 30, 30], rot: [0, 180, 0], r: 4, add_mesh: true }); }
function addPassenger() {
  if (doc.kind === 'boat') {     // a copy of the last seat, 60 cm to its right; the build clones a passenger seat for it
    const l = doc.seats.at(-1), n = doc.seats.length, off = w2ue(new THREE.Vector3(0, -60, 0).applyQuaternion(rotToQuat(l.rot || [0, 0, 0])));
    const s = { ...structuredClone(l), name: `WBSeat${n}`, socket: null }; delete s.pov; delete s.issues;
    for (const j of JOINTS) if (s[j]) s[j] = add3(s[j], off).map(r2);
    doc.seats.push(s); return;
  }
  // 2nd seat: beside the driver; then the rear row behind them (left, right, middle)
  const d = doc.seats[0], n = doc.seats.length;
  const [dx, y] = [[0, -d.bum[1]], [-75, d.bum[1]], [-75, -d.bum[1]]][n - 1] || [-75, 0];
  const off = [dx, y - d.bum[1], 0], s = { name: `passenger_${n}`, socket: `DC_Passenger_${n}_Bum`, scale: d.scale || 1, show: true };
  for (const j of JOINTS) if (j !== 'pov' && d[j]) s[j] = add3(d[j], off).map(r2);
  doc.seats.push(s);
}
function addInteriorLight() { const c = doc.room_mirror?.loc || [20, 0, 140]; doc.interior_lights.push({ name: `DomeLight_${doc.interior_lights.length}`, loc: [c[0] - 40, 0, c[2] - 5], enabled: true, colour: '#ffe8c0', intensity: 1, radius: 120, bulb: { shape: 'disc', size: 6 }, material: { colour: '#fff1d6', emissive: 4 } }); }
// duplicate a seat: the WHOLE folder (bum, joints, eye, the name) 60 cm to its side, so it can be dragged where it belongs.
// The copy has no socket: the build clones a passenger seat for it (the same as "+ add"), and it is saved like any seat.
function duplicateSeat(i) {
  const s = doc.seats[i]; if (!s) return;
  const off = w2ue(new THREE.Vector3(0, -60, 0).applyQuaternion(rotToQuat(s.rot || [0, 0, 0])));
  let name = `${s.name || 'Seat'}_copy`, k = 2;
  while (doc.seats.some(x => x.name === name)) name = `${s.name || 'Seat'}_copy${k++}`;
  const n = { ...structuredClone(s), name, socket: null }; delete n.pov; delete n.issues;
  for (const j of JOINTS) if (n[j]) n[j] = add3(n[j], off).map(r2);
  doc.seats.push(n); rebuild(); markDirty();
  select(`seat:${doc.seats.length - 1}:bum`); renderTabs();
}
// light roles come from the server (serve.py LIGHT_ROLES): what the light IS decides its slot / name / switch in the build
const ROLE_COL = { tail: '#ff3020', brake: '#ff1010', nav_red: '#ff2020', beacon_red: '#ff2020', nav_green: '#20ff40', beacon_green: '#20ff40',
  indicator_l: '#ffb000', indicator_r: '#ffb000', side_marker: '#ffb000', cabin: '#ffe8c0' };
let addRole = null;
const rolesOf = l => l.roles?.length ? l.roles : l.role ? [l.role] : [];
const groupOf = r => (cur?.role_groups || []).find(g => g.includes(r)) || [r];
function setRoles(l, rs) { l.roles = rs; l.role = rs[0] ?? null; l.colour = ROLE_COL[l.role] || l.colour; }
// "+ add" on lights: a small menu right at the button -- pick WHAT the light is, it is added as that and selected
function roleMenu(anchor, pick) { roleMenuAt(anchor.getBoundingClientRect(), pick); }
function roleMenuAt(r, pick) {
  document.querySelector('.rolemenu')?.remove();
  const m = h('div', { class: 'rolemenu' });
  m.append(h('div', { class: 'small' }, 'What is the new light?'));
  for (const k of Object.keys(cur.roles)) m.append(h('button', { onclick: ev => { ev.stopPropagation(); m.remove(); pick(k); } },
    `${cur.roles[k].label} - ${cur.role_builds?.[k] || 'a light only (no mesh)'}`));
  m.style.left = Math.max(4, Math.min(innerWidth - 260, r.left - 120)) + 'px'; m.style.top = Math.min(innerHeight - 40, r.bottom + 2) + 'px';
  document.body.append(m);
  setTimeout(() => addEventListener('pointerdown', function off(e) { if (!m.contains(e.target)) { m.remove(); removeEventListener('pointerdown', off, true); } }, true));
}
// add a fitting the user chooses: one of the real fixture meshes (the searchlight barrel, the flood housing, a nav
// lens, the beacon) or any mesh path he types
function fixtureMenu(anchor) {
  document.querySelector('.rolemenu')?.remove();
  const m = h('div', { class: 'rolemenu' }), r = anchor.getBoundingClientRect();
  m.append(h('div', { class: 'small' }, 'What do you want to add?'));
  for (const [label, path, role] of (cur?.fixtures || [])) m.append(h('button', { onclick: ev => { ev.stopPropagation(); m.remove(); addFitting(path, label, role); } }, label));
  m.append(h('button', { onclick: ev => { ev.stopPropagation(); m.remove();
    const p = prompt('Mesh path (/Game/DC/...):', '/Game/DC/');
    if (!p || !p.trim()) return;
    const nm = p.trim().split('/').pop().split('.')[0];
    if (!confirm('Is it a light fixture?  OK = a full lamp (the mesh AND a real light on it), Cancel = a plain mesh')) { addFitting(p.trim(), nm, null); return; }
    roleMenuAt(r, role => addFitting(p.trim(), nm, role));          // which kind of light?
  } }, '+ mesh (a path you type)'));
  m.style.left = Math.max(4, Math.min(innerWidth - 260, r.left - 120)) + 'px'; m.style.top = Math.min(innerHeight - 40, r.bottom + 2) + 'px';
  document.body.append(m);
  setTimeout(() => addEventListener('pointerdown', function off(e) { if (!m.contains(e.target)) { m.remove(); removeEventListener('pointerdown', off, true); } }, true));
}
function addFitting(mesh, label, role) {
  const c = doc.room_mirror?.loc || doc.seats?.[0]?.pov || [0, 0, 150];
  const w = (label || 'Mesh').split(/[^A-Za-z0-9]/).filter(Boolean)[0] || 'Mesh';
  const n = 'WB' + w.charAt(0).toUpperCase() + w.slice(1) + ((doc.components?.length || 0) + (doc.spotlights?.length || 0) + 1);
  if (role) {             // a full lamp: the fixture mesh AND a real light of that kind on it (the build makes both)
    const fx = (cur?.role_fixtures || {})[role];
    doc.spotlights.push({ name: n, component: null, kind: 'spot', role, own_mesh: true, mesh, mesh_component: n + '_GEN_VARIABLE',
      loc: [c[0], 0, c[2] + 20], rot: [0, 0, 0], enabled: true, removable: true, colour: '#ffffff', intensity: 2,
      angle_deg: fx?.angle_deg ?? 35, inner_deg: fx?.inner_deg, range: fx?.range ?? 3000 });
    rebuild(); markDirty(); select('spot:' + (doc.spotlights.length - 1)); renderTabs(); return;
  }
  doc.components.push({ name: n, component: null, kind: 'mesh', mesh, loc: [c[0], 0, c[2] + 20], rot: [0, 0, 0], size: [1, 1, 1], enabled: true, removable: true });
  rebuild(); markDirty(); select('fit:' + (doc.components.length - 1)); renderTabs();
}
// one item per lamp: the fixture's name and the role ("YachtProjector2 - deck flood / spotlight")
function lampLabel(l) {
  const base = (l.mesh_component || l.name || '').replace(/_GEN_VARIABLE$/, '');
  const r = l.role ? roleLabel(l.role) : '';
  return r ? `${base} - ${r}` : base;
}
function addLightAs(role) { addRole = role; addSpot(); setRoles(doc.spotlights.at(-1), [role]); rebuild(); markDirty(); select('spot:' + (doc.spotlights.length - 1)); renderTabs(); }
const roleLabel = r => cur?.roles?.[r]?.label || r;
const FITTING = { FrontDomeLightSlot: 'Interior dome light (roof)', CabinDomeLightSlot: 'Interior dome light (cabin)' };
const lightName = n => FITTING[n] ? `${FITTING[n]} — ${n}` : n;
function roleSel(v, set) {
  const sl = h('select'), rs = Object.keys(cur.roles);
  if (!v) sl.append(h('option', { value: '' }, '(unknown: pick one)')); else if (!rs.includes(v)) sl.append(h('option', { value: v }, v));
  for (const r of rs) sl.append(h('option', { value: r }, cur.roles[r].label)); sl.value = v || ''; sl.onchange = () => set(sl.value); return sl;
}
function addSpot() {
  const role = addRole || Object.keys(cur?.roles || {})[0] || 'deck_flood', c = doc.room_mirror?.loc || doc.seats?.[0]?.pov || [0, 0, 150];
  const like = doc.spotlights.find(l => l.role === role);      // start where a light of that role already is, beside it
  const fx = (cur?.role_fixtures || {})[role];                 // the fixture this role brings (the barrel / the housing)
  const name = `${role}_${doc.spotlights.length + 1}`;
  const item = { name, kind: 'spot', role, loc: like ? add3(like.loc, [0, 0, 20]) : [c[0], 0, c[2] + 20],
    rot: like ? [...like.rot] : [-10, 0, 0], colour: ROLE_COL[role] || '#ffffff', intensity: 2, angle_deg: like?.angle_deg ?? 30, range: like?.range ?? 3000 };
  const body = fx?.mesh || (cur?.lamp_bodies || {})[role];       // the lamp body it wears (the barrel, the lens, the housing)
  if (body) { item.own_mesh = true; item.mesh = body; item.mesh_component = name + '_GEN_VARIABLE'; }
  if (fx) { item.angle_deg = fx.angle_deg; item.inner_deg = fx.inner_deg; item.range = fx.range; }
  doc.spotlights.push(item);
}
function mirrorDefault(loc) { return { enabled: true, loc, rot: [0, 0, 0], glass: { shape: 'rounded', w: 16, h: 11, segments: 24, corner: 2, sides: 6, apex: 'top', points: [] }, frame: { thickness: 0.8, depth: 0.6, colour: '#1e1e1e' } }; }
function sideMirrorLoc(s) { const sw = doc.steering_wheel.loc, y = (cur.body_max?.[1] ?? 90) + 8; return [r1(sw[0] + 25), s === 'L' ? -y : y, r1(sw[2] + 15)]; }
// room mirror and side mirrors L/R where missing (a disabled one stays as it is); returns what was added
function createMirrors() {
  const added = [];
  if (!doc.room_mirror) { const sw = doc.steering_wheel.loc;
    doc.room_mirror = { ...mirrorDefault([r1(sw[0] + 35), 0, r1((doc.seats?.[0]?.pov?.[2] ?? sw[2] + 20) + 15)]), source: 'workbench' };
    doc.room_mirror.glass.w = 24; doc.room_mirror.glass.h = 7; added.push('room'); }
  doc.side_mirrors ??= {};
  for (const s of ['L', 'R']) if (!doc.side_mirrors[s]) { const o = doc.side_mirrors[s === 'L' ? 'R' : 'L'];
    doc.side_mirrors[s] = o ? { ...structuredClone(o), loc: [o.loc[0], -o.loc[1], o.loc[2]], rot: [o.rot[0], -o.rot[1], -o.rot[2]], source: 'workbench' } : { ...mirrorDefault(sideMirrorLoc(s)), source: 'workbench' };
    added.push(s); }
  return added;
}
// an extra (named) mirror, e.g. a truck's wide-angle or kerb mirror: below the side mirror of its name's side
function addExtraMirror(name) {
  const xs = doc.extra_mirrors ??= [];
  name = (name || '').trim() || `ExtraMirror_${xs.length}`;
  const isR = n => /(_R|Right)$/i.test(n), right = isR(name), base = doc.side_mirrors?.[right ? 'R' : 'L'];
  const m = base ? { ...structuredClone(base), loc: [base.loc[0], base.loc[1], r1(base.loc[2] - 22 * (1 + xs.filter(x => isR(x.name) === right).length))] } : mirrorDefault(sideMirrorLoc(right ? 'R' : 'L'));
  delete m.source; delete m.issues; m.frame ??= mirrorDefault([0, 0, 0]).frame;
  xs.push({ name, ...m });
}
function addCustom() { doc.custom_sockets.push({ name: `DC_Custom_${doc.custom_sockets.length}`, loc: [0, 0, 100], rot: [0, 0, 0] }); }

// ---------------------------------------------------------------- selection
function attachSelected() {
  const it = items.get(selected);
  if (it && it.handle.visible && !doc?.readonly) { tc.attach(it.handle); tc.showX = tc.showY = tc.showZ = true; } else tc.detach();
  if (it) tc.setMode(it.rot || tc.mode === 'translate' ? tc.mode : 'translate');
}
// selecting never changes the tab. Buttons meant to take the user to the item's Scene fields call goScene (and carry data-nav)
function select(id) { selected = id; attachSelected(); renderTree(); refreshFields(); updateBeams();
  if (doc?.readonly) $('#fields')?.querySelectorAll('input, select, textarea').forEach(e => e.disabled = true); }   // a reference: look, never edit

// the beams: only the lamp you are working on (selected, or under the mouse) draws its cone -- 30 lamps at once is
// unreadable. "show all beams" (the View tab) turns the rest on too.
let hoveredItem = null;
function updateBeams() {
  const all = doc?.view?.beams === true;
  for (const it of items.values()) {
    if (it.group !== 'spotlights') continue;
    const b = it.handle.children[0]?.userData?.beam;
    if (!b) continue;
    const focused = it.id === selected || it.id === hoveredItem;
    b.visible = all || focused;
    b.traverse(o => { if (o.userData.op0 != null) o.material.opacity = focused ? Math.min(0.35, o.userData.op0 * 3) : o.userData.op0; });
  }
}
function goScene(id) { if (pick.on) setPick(false); tab = 'scene'; selected = id; attachSelected(); renderTabs(); }
const ray = new THREE.Raycaster(); ray.params.Line.threshold = 2;
let downAt = null;
renderer.domElement.addEventListener('pointerdown', e => { downAt = [e.clientX, e.clientY]; });
let hoverAt = 0;
renderer.domElement.addEventListener('pointermove', e => {      // the lamp under the mouse shows its beam
  const now = performance.now(); if (now - hoverAt < 120) return; hoverAt = now;
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  const hits = ray.intersectObjects(itemsRoot.children, true).filter(h => h.object.userData.itemId && visibleChain(h.object) && !h.object.isLight);
  const id = pickId(hits);
  if (id !== hoveredItem) { hoveredItem = id; updateBeams(); }
});
renderer.domElement.addEventListener('pointerup', e => {
  if (!downAt || Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 4 || tc.dragging || e.button !== 0) return;
  const r = renderer.domElement.getBoundingClientRect();
  ray.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  if (pick.on) return pickAt(e);
  const hits = ray.intersectObjects(itemsRoot.children, true).filter(h => h.object.userData.itemId && visibleChain(h.object) && !h.object.isLight);
  if (hits.length) select(pickId(hits));
});
// the read-only Parts overview draws a box round every part: an editable item inside it (a lamp's barrel) wins the click
const pickId = hits => (hits.find(x => !x.object.userData.itemId.startsWith('part:')) || hits[0])?.object.userData.itemId ?? null;
const visibleChain = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };

addEventListener('keydown', e => {
  if (e.target.closest('input,textarea,select,#designer') || e.ctrlKey || e.metaKey || e.altKey) return;
  if (overView && ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'KeyQ', 'KeyE', 'KeyC', 'Space'].includes(e.code)) { if (e.target.closest?.('button')) e.target.blur(); flyKeys.add(e.code); if (e.shiftKey) flyKeys.add('Shift'); e.preventDefault(); return; }
  if (e.key === 'Shift') { if (flyKeys.size) flyKeys.add('Shift'); return; }
  if (e.key === 'g' || e.key === 'G') setMode('translate');
  else if (e.key === 'r' || e.key === 'R') setMode('rotate');
  else if (e.key === 'f' || e.key === 'F') { const it = items.get(selected); if (it) { const t = it.handle.getWorldPosition(new THREE.Vector3()), d = camera.position.clone().sub(orbit.target);
    if (d.length() > 600) d.setLength(400); orbit.target.copy(t); camera.position.copy(t).add(d); orbit.update(); } }
  else if (e.key === 'Delete') { const it = items.get(selected); if (it) removeItem(it); }
  else if (e.key === 'Escape') { selected = null; tc.detach(); renderTree(); refreshFields(); }
});
addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key === 's') { e.preventDefault(); save(); } });
// Ctrl+D: duplicate the selected seat (the whole folder, 60 cm to the side)
addEventListener('keydown', e => {
  if (!(e.ctrlKey || e.metaKey) || e.key !== 'd') return;
  const m = (selected || '').match(/^seat:(\d+):/), i = m ? +m[1] : null;
  if (i == null || !doc?.seats?.[i]) return;
  e.preventDefault(); duplicateSeat(i);
});
function setMode(m) { tc.setMode(m); $('#bMove').classList.toggle('on', m === 'translate'); $('#bRot').classList.toggle('on', m === 'rotate'); }
$('#bMove').onclick = () => setMode('translate'); $('#bRot').onclick = () => setMode('rotate');
$('#snap').onchange = e => { const v = +e.target.value; tc.setTranslationSnap(v || null); tc.setRotationSnap(v ? ({ 0.5: 1, 1: 5, 5: 15 })[v] * D2R : null); };
document.querySelectorAll('[data-cam]').forEach(b => b.onclick = () => setCam(b.dataset.cam));
function setCam(k) {
  povMode = k === 'pov'; if (doc) rebuildSeat(0);
  const bmin = cur?.body_min || [-200, -90, 0], bmax = cur?.body_max || [200, 90, 150];
  const c = ue2w([(bmin[0] + bmax[0]) / 2, 0, (bmin[2] + bmax[2]) / 2]), L = bmax[0] - bmin[0];
  if (k === 'pov') { const p = doc?.seats?.[0]?.pov || doc?.seats?.[0]?.neck; if (!p) return; camera.position.copy(ue2w(p)); orbit.target.copy(ue2w(add3(p, [120, 0, -15]))); camera.fov = 70; }
  else {
    camera.fov = 45; orbit.target.copy(c);
    const d = { side: [0, -1.6 * L, 0.2 * L], top: [0.01, 0, 2.2 * L], front: [1.7 * L, 0, 0.3 * L], rear: [-1.7 * L, 0, 0.3 * L] }[k];
    camera.position.copy(c).add(ue2w(d));   // "side" = from the driver's side (UE -Y, left)
  }
  camera.updateProjectionMatrix(); orbit.update();
}

// ---------------------------------------------------------------- lights preview
let lightsOn = true, dark = false, povMode = false;
function applyLightMode() {
  hemi.intensity = dark ? 0.08 : 1.6; sun.intensity = dark ? 0.0 : 1.8; scene.background.set(dark ? 0x050507 : 0x202329);
}

// ---------------------------------------------------------------- steering-wheel face picker
const pick = { on: false, mode: 'island', radius: 8, sel: new Map(), islands: new Map(), overlay: null };
function islandsOf(mesh) {
  if (pick.islands.has(mesh)) return pick.islands.get(mesh);
  const p = mesh.geometry.attributes.position, idx = mesh.geometry.index, nt = (idx ? idx.count : p.count) / 3;
  const key = new Map(), vid = i => { const k = `${Math.round(p.getX(i) * 1e4)},${Math.round(p.getY(i) * 1e4)},${Math.round(p.getZ(i) * 1e4)}`; let v = key.get(k); if (v === undefined) key.set(k, v = key.size); return v; };
  const par = new Int32Array(nt).map((_, i) => i), find = a => { while (par[a] !== a) a = par[a] = par[par[a]]; return a; };
  const owner = new Map();
  for (let t = 0; t < nt; t++) for (let c = 0; c < 3; c++) {
    const v = vid(idx ? idx.getX(t * 3 + c) : t * 3 + c), o = owner.get(v);
    if (o === undefined) owner.set(v, t); else { const a = find(o), b = find(t); if (a !== b) par[a] = b; }
  }
  const isl = new Map(); for (let t = 0; t < nt; t++) { const r = find(t); if (!isl.has(r)) isl.set(r, []); isl.get(r).push(t); }
  const res = { of: Int32Array.from({ length: nt }, (_, t) => find(t)), isl }; pick.islands.set(mesh, res); return res;
}
function triVerts(mesh, t) {
  const p = mesh.geometry.attributes.position, idx = mesh.geometry.index;
  return [0, 1, 2].map(c => new THREE.Vector3().fromBufferAttribute(p, idx ? idx.getX(t * 3 + c) : t * 3 + c).applyMatrix4(mesh.matrixWorld));
}
function pickAt(e) {
  const hits = ray.intersectObjects(bodyMeshes.filter(visibleChain), false).filter(h => {
    const m = Array.isArray(h.object.material) ? h.object.material[h.face.materialIndex] : h.object.material; return m?.visible !== false; });
  if (!hits.length) return;
  const h = hits[0], mesh = h.object, t = h.faceIndex, set = pick.sel.get(mesh.name) || new Set();
  let tris = [t];
  if (pick.mode === 'island') { const I = islandsOf(mesh); tris = I.isl.get(I.of[t]); }
  else if (pick.mode === 'sphere') { tris = []; const nt = (mesh.geometry.index ? mesh.geometry.index.count : mesh.geometry.attributes.position.count) / 3;
    for (let k = 0; k < nt; k++) { const v = triVerts(mesh, k); if (v.every(x => x.distanceTo(h.point) <= pick.radius)) tris.push(k); } }
  for (const k of tris) e.altKey ? set.delete(k) : set.add(k);
  pick.sel.set(mesh.name, set); drawOverlay(); renderTabs();
}
function selectSlot(name) {
  for (const mesh of bodyMeshes) {
    const set = pick.sel.get(mesh.name) || new Set(), mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const g of mesh.geometry.groups) if (mats[g.materialIndex]?.name === name) for (let i = g.start / 3; i < (g.start + g.count) / 3; i++) set.add(i);
    pick.sel.set(mesh.name, set);
  }
  drawOverlay(); renderTabs();
}
function drawOverlay() {
  if (pick.overlay) scene.remove(pick.overlay);
  const pos = [];
  for (const mesh of bodyMeshes) for (const t of pick.sel.get(mesh.name) || []) for (const v of triVerts(mesh, t)) pos.push(v.x, v.y, v.z);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  pick.overlay = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: 0xff2244, transparent: true, opacity: 0.6, side: THREE.DoubleSide, depthTest: false }));
  pick.overlay.renderOrder = 5; scene.add(pick.overlay);
}
// w2ue flips Y, so a view box's min/max swap on that axis
const ueBox = b => { const a = w2ue(b.min), c = w2ue(b.max); return { min: a.map((x, i) => r1(Math.min(x, c[i]))), max: a.map((x, i) => r1(Math.max(x, c[i]))) }; };
function ranges(set) { const a = [...set].sort((x, y) => x - y), out = []; for (const v of a) { const l = out.at(-1); if (l && v === l[1] + 1) l[1] = v; else out.push([v, v]); } return out; }
function storeFlag() {
  const f = doc.steering_wheel.flag, box = new THREE.Box3(), slots = new Set(), faces = {};
  const pts = [], nrm = new THREE.Vector3();
  for (const mesh of bodyMeshes) {
    const set = pick.sel.get(mesh.name); if (!set?.size) continue;
    faces[mesh.name] = ranges(set);
    const mats = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    for (const g of mesh.geometry.groups) for (const t of set) if (t * 3 >= g.start && t * 3 < g.start + g.count) slots.add(mats[g.materialIndex]?.name);
    for (const t of set) { const v = triVerts(mesh, t); v.forEach(x => { box.expandByPoint(x); pts.push(x); });
      nrm.add(new THREE.Vector3().subVectors(v[1], v[0]).cross(new THREE.Vector3().subVectors(v[2], v[0]))); }
  }
  if (!pts.length) { Object.assign(f, { mesh: null, material_slots: [], faces: {}, bbox: null }); return; }
  // ring for kit.py's refs steer_ring: centre, radius in the wheel plane, axis toward the driver (-X)
  const c = box.getCenter(new THREE.Vector3()); let ax = w2ue(nrm.normalize()); if (ax[0] > 0) ax = ax.map(x => -x);
  const A = ue2w(ax).normalize(); let r = 0;
  for (const p of pts) { const d = p.clone().sub(c); r = Math.max(r, d.addScaledVector(A, -d.dot(A)).length()); }
  Object.assign(f, { mesh: Object.keys(faces).join(','), material_slots: [...slots].filter(Boolean).sort(), faces,
    triangulation: 'three FBXLoader r160 triangle order', fbx: doc.mesh.fbx, fbx_stamp: cur.stamps?.[doc.mesh.fbx] ?? null,
    bbox: ueBox(box), triangles: [...pick.sel.values()].reduce((n, s) => n + s.size, 0),
    ring: { centre: w2ue(c).map(r1), r: r1(r), axis: ax.map(x => r2(x)) } });
  markDirty();
}
function loadFlagIntoPick() {
  pick.sel.clear(); const f = doc.steering_wheel.flag;
  if (f?.faces && f.fbx === doc.mesh.fbx) for (const [m, rs] of Object.entries(f.faces)) { const s = new Set(); for (const [a, b] of rs) for (let i = a; i <= b; i++) s.add(i); pick.sel.set(m, s); }
  drawOverlay();
}
function setPick(on) {
  pick.on = on; const bar = $('#pickbar');
  bar.style.display = on ? 'block' : 'none';
  bar.textContent = 'FACE PICKER: click = add, Alt+click = remove (' + pick.mode + ')';
  if (on) { tc.detach(); loadFlagIntoPick(); } else if (pick.overlay) { scene.remove(pick.overlay); pick.overlay = null; }
}

// ---------------------------------------------------------------- right panel
const TABS = [['scene', 'Scene'], ['mirrors', 'Mirrors'], ['dash', 'Dashboard'], ['steer', 'Steering'], ['lights', 'Lights'], ['susp', 'Suspension'], ['notes', 'Notes'], ['view', 'View'], ['json', 'JSON']];
const REF_TABS = ['scene', 'view', 'json'];     // a reference vehicle: look only (no mirrors, dash, suspension to edit)
function renderTabs() {
  const tabs = doc?.readonly ? TABS.filter(([k]) => REF_TABS.includes(k)) : TABS;
  if (!tabs.some(([k]) => k === tab)) tab = 'scene';
  $('#tabs').innerHTML = tabs.map(([k, n]) => `<button data-t="${k}" class="${tab === k ? 'on' : ''}">${n}</button>`).join('');
  $('#tabs').onclick = e => { const b = e.target.closest('button'); if (!b) return; if (pick.on && b.dataset.t !== 'steer') setPick(false); tab = b.dataset.t; renderTabs(); };
  const pane = $('#pane'); pane.innerHTML = '';
  if (!doc) { pane.textContent = 'Pick a vehicle on the left.'; return syncDesigner(); }
  ({ scene: paneScene, mirrors: paneMirrors, dash: paneDash, steer: paneSteer, lights: paneLights, susp: paneSusp, notes: paneNotes, view: paneView, json: paneJson })[tab](pane);
  syncDesigner();
}
// tiny DOM helpers
function h(tag, props = {}, ...kids) { const e = document.createElement(tag); for (const [k, v] of Object.entries(props)) { if (k.startsWith('on')) e[k] = v; else if (k === 'html') e.innerHTML = v; else e.setAttribute(k, v); } for (const c of kids) e.append(c); return e; }
function num(v, set, step = 0.1, w) { const i = h('input', { type: 'number', step }); i.value = v ?? ''; if (w) i.style.width = w; i.oninput = () => { if (i.value === '') return; set(+i.value); markDirty(); }; return i; }
function txt(v, set, w) { const i = h('input', { type: 'text' }); i.value = v ?? ''; if (w) i.style.width = w; i.onchange = () => { set(i.value); markDirty(); }; return i; }
function chk(v, set, label) { const i = h('input', { type: 'checkbox' }); i.checked = !!v; i.onchange = () => { set(i.checked); markDirty(); }; return label ? h('label', {}, i, ' ' + label) : i; }
function sel(v, opts, set) { const s = h('select'); for (const o of opts) s.append(h('option', { value: o }, o)); s.value = v ?? opts[0]; s.onchange = () => { set(s.value); markDirty(); }; return s; }
function row(label, ...kids) { return h('div', { class: 'row' }, h('label', {}, label), ...kids); }
function vec(label, arr, set, step = 0.5, names = ['x', 'y', 'z']) { const a = arr ? [...arr] : names.map(() => 0); return row(label, ...a.map((v, i) => num(v, x => { a[i] = x; set([...a]); }, step))); }
function colour(v, set) { const i = h('input', { type: 'color' }); i.value = v || '#ffffff'; i.oninput = () => { set(i.value); markDirty(); }; return i; }

function renderTree() { const t = $('#tree'); if (t) fillTree(t); }     // only the tree: the fields below keep their focus
function paneScene(p) {
  const tree = h('div', { class: 'tree', id: 'tree' }); fillTree(tree);
  p.append(h('div', { class: 'row' }, chk(doc.view.groups.body !== false, v => { doc.view.groups.body = v; if (bodyObj) bodyObj.visible = v; }, 'car body'),
    chk(xray, v => { xray = v; slotMats.forEach(applyXray); }, 'x-ray'), chk(!!doc.view.groups.holders, v => { doc.view.groups.holders = v; rebuild(); }, 'winch holders'), chk(lightsOn, v => { lightsOn = v; rebuild(); }, 'lights on'), chk(dark, v => { dark = v; applyLightMode(); }, 'night')), tree, h('div', { id: 'fields' }));
  refreshFields();
}
function fillTree(tree) {
  tree.innerHTML = '';
  for (const [g, name] of GROUPS) {
    const its = [...items.values()].filter(i => i.group === g);
    const gh = h('div', { class: 'gh' }, chk(gvis(g), v => { doc.view.groups[g] = v; rebuild(); }), name, h('span', { class: 'sp' }));
    if (g === 'spotlights' && cur?.roles) gh.append(h('button', { title: 'add a light: choose what it is', onclick: ev => roleMenu(ev.currentTarget, addLightAs) }, '+ add'));
    else if (g === 'components') gh.append(h('button', { title: 'add a fixture: a real mesh you can place', onclick: ev => fixtureMenu(ev.currentTarget) }, '+ add'));
    else if (ADDABLE[g] && !doc.readonly) gh.append(h('button', { onclick: () => { doc[g] ??= []; ADDABLE[g](); rebuild(); markDirty(); const last = [...items.values()].filter(i => i.group === g).at(-1); if (last) select(last.id); } }, '+ add'));
    if (g === 'dashboard' && !doc.dashboard?.car_dash) gh.append(h('button', { 'data-nav': 'dash', onclick: () => { tab = 'dash'; renderTabs(); } }, 'create...'));
    const box = h('div', { class: 'g' }, gh);
    for (const it of its) {
      const sj = it.id.match(/^seat:(\d+):(\w+)$/), si = sj ? +sj[1] : it.fitSeat, folder = sj && sj[2] === 'bum';
      if (si != null && !folder && !openSeats.has(si)) continue;       // a seat's parts show while its folder is open
      if (it.lampOf != null && !openLamps.has(it.lampOf)) continue;     // a lamp's fixtures show while its folder is open
      const lm = it.id.match(/^spot:(\d+)$/), li = lm && doc.spotlights[+lm[1]]?.members?.length ? +lm[1] : null;
      const d = h('div', { class: 'it' + (it.id === selected ? ' sel' : ''), 'data-id': it.id, onclick: () => select(it.id) });
      if (folder) d.append(h('span', { class: 'fold', title: "show / hide this seat's parts", onclick: ev => { ev.stopPropagation();
        openSeats.has(si) ? openSeats.delete(si) : openSeats.add(si); renderTree(); } }, openSeats.has(si) ? '▾' : '▸'));
      if (li != null) d.append(h('span', { class: 'fold', title: "show / hide this lamp's fixture meshes", onclick: ev => { ev.stopPropagation();
        openLamps.has(li) ? openLamps.delete(li) : openLamps.add(li); renderTree(); } }, openLamps.has(li) ? '▾' : '▸'));
      d.append(it.label);
      if (it.remove) d.append(h('span', { class: 'x', title: 'remove', onclick: ev => { ev.stopPropagation(); removeItem(it); } }, '✕'));
      box.append(d);
    }
    tree.append(box);
  }
}
function refreshFields() {
  const f = $('#fields'); if (!f) return; f.innerHTML = '';
  const it = items.get(selected); if (!it) { f.append(h('p', { class: 'small' }, 'Select an item in the tree or the view.')); return; }
  f.append(h('h3', {}, it.label));
  const live = () => items.get(it.id) || it;      // a rebuild replaces the items while these fields stay
  const o = it.obj, rehandle = () => { const L = live(); L.handle.position.copy(ue2w(o.loc)); if (L.rot && o.rot) L.handle.quaternion.copy(rotToQuat(o.rot)); L.fromHandle(); };
  if (it.id === 'dashboard') {
    const ds = doc.dashboard.sockets || {};
    if (Object.keys(ds).length) f.append(row('attach to', sel(doc.dashboard.anchor?.socket, Object.keys(ds), v => { doc.dashboard.anchor = { socket: v, ...ds[v] }; positionDash(); }),
      h('span', { class: 'small' }, 'the hull socket the dash hangs on')));
    f.append(vec(doc.dashboard.anchor ? `loc (from ${doc.dashboard.anchor.socket})` : 'loc (from wheel)', doc.dashboard.loc, v => { doc.dashboard.loc = v; positionDash(); }), row('tilt °', num(doc.dashboard.tilt ?? 15, v => { doc.dashboard.tilt = v; positionDash(); }, 0.5)),
      h('p', { class: 'small' }, 'car_dash "loc" / "tilt": DashboardMeshLocation is relative to the SteeringWheel socket; DashboardMeshRotation pitch = -tilt.'));
  } else {
    f.append(vec('loc (UE cm)', o.loc, v => { o.loc = v; rehandle(); }));
    if (it.rot && o.rot) f.append(vec('rot P/Y/R °', o.rot, v => { o.rot = v; rehandle(); }, 1, ['p', 'y', 'r']));
  }
  const g = it.lampOf != null ? 'lamp_member' : it.group;
  if (g === 'lamp_member') f.append(h('p', { class: 'small' }, `${o.component} (${o.mesh || ''}): one fixture of the lamp ${doc.spotlights[it.lampOf]?.name}, moved ALONE here. ` +
    'Select the lamp row (or click its mesh in the view) to move the whole lamp. Saved as its own override; the build writes it.'));
  if ('name' in (o || {}) && g !== 'seats' && g !== 'lamp_member') f.append(row('name', txt(o.name, v => { o.name = v; live().label = v; renderTree(); })));
  if (g === 'exhausts') f.append(row('radius cm', num(o.r, v => { o.r = v; rebuild(); })), row('', chk(o.add_mesh, v => { o.add_mesh = v; rebuild(); }, 'add a pipe mesh (refs add_exhaust)')));
  if (g === 'room_mirror' || g === 'side_mirrors' || g === 'extra_mirrors') f.append(row('', chk(o.enabled !== false, v => { o.enabled = v; rebuild(); markDirty(); }, 'enabled')), h('p', { class: 'small' }, 'Glass shape: Mirrors tab.'));
  if (g === 'interior_lights') f.append(row('', chk(o.enabled !== false, v => { o.enabled = v; rebuild(); markDirty(); }, 'enabled')), h('p', { class: 'small' }, 'Bulb and lamp material: Lights tab.'));
  if (g === 'spotlights') {
    const dome = /DomeLightSlot$/.test(o.name || ''), isBoat = doc.kind === 'boat', box = h('div', { class: 'box' });
    if (cur?.roles) {
      const comp = o.component || o.was || (o.kind === 'lamp' ? o.name : null), orig = (cur.seed?.spotlights || []).find(x => x.component && x.component === comp)?.role ?? (o.component ? o.role : null);
      const rs = rolesOf(o), grp = groupOf(o.role).filter(r => cur.roles[r]);
      const FLAG = { headlight: 'Low beam', highbeam: 'Used for high beam', tail: 'Tail light', brake: 'Used as brake light' };
      box.append(row('Lamp type', roleSel(o.role, v => { setRoles(o, [v, ...rs.filter(r => r !== v && groupOf(v).includes(r))]); markDirty(); rebuild(); refreshFields(); })));
      // usage flags: every use this kind of lamp can have, ticked = it lights for that; a combination the game cannot build stays
      // visible, greyed, with the reason
      const why = !isBoat ? 'Recorded for the agent: a car lamp works by its mesh slot name; the car pipeline does not rewire lamps yet.'
        : rs.length === 1 && rs[0] === 'headlight' ? "Can't be built: the game lights every headlight on high beam too, so it is built as low + high."
        : rs.includes('brake') ? "Can't be built on boats: brake is recorded only." : '';
      const flags = h('div', { class: 'row' + (why ? ' dim' : '') }, h('label', {}, 'used for'),
        ...grp.map(r => { const c = chk(rs.includes(r), on => {
          const n = grp.filter(x => x === r ? on : rs.includes(x));
          if (!n.length) { status('a lamp needs at least one use', 'err'); refreshFields(); return; }
          setRoles(o, n); rebuild(); refreshFields(); }, FLAG[r] || cur.roles[r].label);
          if (grp.length === 1) c.querySelector('input').disabled = true; return c; }));
      if (!['headlight', 'highbeam'].includes(o.role)) { box.append(flags); if (why) box.append(h('p', { class: 'small dim' }, why)); }
      box.append(h('p', { class: 'small' }, (o.role && cur.roles[o.role] ? `Switches: ${cur.roles[o.role].switch}. ` : '') +
        (!isBoat ? '' : comp && (o.role === orig || [o.role, orig].every(r => r === 'headlight' || r === 'highbeam')) ? `Pipeline light ${comp}.`
        : comp ? `Re-wired at the next build: ${comp} is replaced by a new ${roleLabel(o.role)} at this spot, named so the game switches it right.`
        : "New: the build copies a light of this type on this boat (or the type's donor) and names it so the game switches it right.")));
    }
    // the lamp's own settings; blank = the component's default (the build leaves it)
    const cone = !cur?.roles || ['headlight', 'highbeam', 'deck_flood'].includes(o.role), set = k => v => { o[k] = v; rebuild(); };
    const coneIn = (k, step) => { const i = num(o[k], set(k), step); i.placeholder = 'base'; if (!cone) i.disabled = true; return i; };
    const rng = num(o.range, set('range'), 10); rng.placeholder = 'base';
    const inten = num(o.intensity_ue, v => { o.intensity_ue = v; }, 0.5); inten.placeholder = 'base';
    if (dome) box.append(h('h3', {}, 'light'), h('p', { class: 'small dim' }, 'Reach, cone and brightness belong to the fitted dome part, not this slot.'), row('', chk(o.enabled !== false, v => { o.enabled = v; rebuild(); markDirty(); }, 'enabled')));
    else box.append(h('h3', {}, 'light'), row('reach cm', rng, h('span', { class: 'small' }, 'AttenuationRadius')),
      row('cone °', coneIn('angle_deg', 1), h('span', { class: 'small' }, 'inner'), coneIn('inner_deg', 1)),
      cone ? h('span') : h('p', { class: 'small dim' }, 'No cone: this kind is a point light (shines all round).'),
      row('intensity', inten, h('span', { class: 'small' }, 'game units')),
      row('colour', colour(o.colour, v => { o.colour = v; rebuild(); }), h('span', { class: 'small dim' }, 'preview only: the build sets no light colour yet')),
      row('', chk(o.enabled !== false, v => { o.enabled = v; rebuild(); markDirty(); }, 'enabled')));
    if (o.role === 'headlight' && !dome) {     // a low-beam headlight: optionally its own high-beam lamp, with its own settings
      box.append(row('', chk(!!o.high_beam, on => { o.high_beam = on ? { range: o.range ?? null, angle_deg: o.angle_deg ?? null, inner_deg: null, intensity_ue: o.intensity_ue ?? null } : null; rebuild(); refreshFields(); }, 'Use for high beam as well')));
      if (o.high_beam) {
        const hb = o.high_beam, hn = (k, step) => { const i = num(hb[k], v => { hb[k] = v; rebuild(); }, step); i.placeholder = 'as headlight'; return i; };
        box.append(h('h3', {}, 'high beam'), row('reach cm', hn('range', 10)), row('cone °', hn('angle_deg', 1), h('span', { class: 'small' }, 'inner'), hn('inner_deg', 1)),
          row('intensity', hn('intensity_ue', 0.5), h('span', { class: 'small' }, 'game units')),
          h('p', { class: 'small' }, isBoat ? 'The build adds a separate high-beam lamp here (same place and aim, lit on high beam only). The settings above stay the low beam. Untick to remove it.'
            : 'Recorded for the agent: the car pipeline does not build extra lamps yet.'));
      }
    }
    if (dome) {
      const spin = num(o.rot?.[2] ?? 0, v => { o.rot = [o.rot?.[0] ?? -90, o.rot?.[1] ?? 0, v]; const L = items.get(it.id); if (L) { L.handle.quaternion.copy(rotToQuat(o.rot)); } rebuild(); }, 5);
      box.append(h('h3', {}, 'dome lamp'), row('beam spin °', spin, h('span', { class: 'small' }, 'turns the fan of beams, the lamp stays on the ceiling')),
        h('p', { class: 'small dim' }, 'Beam tilt = lamp tilt: the two spotlights belong to the fitted part (FrontDomeLight_2m: +-20 deg fan, 140 deg cones, 2 m), which a vehicle cannot re-aim. Mount the lamp with Move / Rotate; it shines out of its lens (down when the slot is pitched -90).'));
    }
    f.append(box);
  }
  if (g === 'seats') {
    const s = doc.seats[it.seat];
    if (it.id.endsWith(':bum')) f.append(h('p', { class: 'small' }, 'The whole seat: move / rotate (G / R) carries the mannequin, the eye and its interaction point. ▸ in the tree opens its parts to move one alone.'));
    f.append(row('name', txt(s.name, v => { s.name = v; rebuild(); })), row('socket', txt(s.socket, v => { s.socket = v; })),
      row('scale', num(s.scale ?? 1, v => scaleSeat(it.seat, v), 0.05), h('span', { class: 'small' }, '1 = 1.80 m')),
      row('', chk(s.show !== false, v => { s.show = v; rebuildSeat(it.seat); }, 'show mannequin'),
        h('button', { onclick: () => duplicateSeat(it.seat) }, 'duplicate seat (Ctrl+D)')),
      h('p', { class: 'small' }, 'Moving the bum (cushion point) carries the whole body; the other joints move alone. "duplicate seat" copies the whole seat (its joints, eye and name) 60 cm to the side; the copy is built like a new seat.'));
  }
  if (g === 'components') f.append(o.size ? vec('size x y z', o.size, v => { o.size = v; rebuild(); markDirty(); }, 0.05) : h('span'),
    row('', chk(o.enabled !== false, v => { o.enabled = v; rebuild(); markDirty(); }, 'on (built)'),
    h('button', { onclick: () => removeItem(it) }, 'remove'),
    h('span', { class: 'small dim' }, it.remove ? '' : NOT_REMOVABLE.fitting)));
  if (g === 'spotlights') {
    const bodies = [...new Set(Object.values(cur?.lamp_bodies || {}))];
    f.append(row('mesh', sel(o.mesh || '', ['', ...bodies], v => { o.mesh = v || undefined; rebuild(); markDirty(); }),
      h('span', { class: 'small' }, o.mesh ? o.mesh.split('/').pop() : 'no mesh')));
    f.append(row('', txt(o.mesh || '', v => { o.mesh = v || undefined; rebuild(); markDirty(); }, '/Game/DC/...'), h('span', { class: 'small' }, 'or type a path')));
  }
  if (g === 'spotlights') f.append(h('p', { class: 'small' }, o.members?.length
    ? `One lamp (a folder): the light ${o.component || ''} and its fixture${o.members.length > 1 ? 's' : ''} ${o.members.map(m => m.name).join(', ')}. G / R moves and turns them all together; ▸ in the tree opens it to move one alone.`
    : o.mesh_component
    ? `One lamp: the light ${o.component || ''} and its fixture ${o.mesh_component.replace(/_GEN_VARIABLE$/, '')} (${o.mesh || ''}). Moving it moves both.`
    : `A bare light${o.mesh ? ' with a fixture mesh of its own' : ''} (no fixture mesh).`));
  if (g === 'spotlights' && it.obj?.component) f.append(row('', h('button', { onclick: () => removeItem(it) }, 'remove'),
    h('span', { class: 'small dim' }, it.remove ? '' : NOT_REMOVABLE.light)));
  if (g === 'parts') f.append(h('p', { class: 'small' }, `part ${o.component || ''}${o.mesh ? ', mesh ' + o.mesh : ''}. An overview of what the game fits on this vehicle: the pipeline places it, so it is read-only here (the loc is where it sits).`));
  if (g === 'cargo_spaces' && doc.readonly) {
    const lo = o.loc, z0 = r2(lo[2] - o.size_m[2] * 50);
    f.append(h('p', { class: 'small' }, `loc ${lo.join(', ')} (centre, hull space) -- size ${o.size_m.join(' x ')} m -- floor at Z ${z0}, top at Z ${r2(lo[2] + o.size_m[2] * 50)}`),
      h('p', { class: 'small' }, `component ${o.component}, read from the blueprint the game loads. Its properties:`),
      h('pre', { class: 'small' }, Object.entries(o.props || {}).map(([k, v]) => `${k} = ${v}`).join('\n')));
  } else if (g === 'cargo_spaces') {
    const redraw = () => { const L = live(); L.handle.clear(); const v = cargoBox(o); v.traverse(x => x.userData.itemId = it.id); L.handle.add(v); };
    f.append(vec('size m (x y z)', o.size_m, v => { o.size_m = v; redraw(); }, 0.05),
      row('type', sel(o.type, [...new Set([o.type || 'Default', ...CARGO_TYPES])], v => { o.type = v; rebuild(); })),
      h('p', { class: 'small' }, `component ${o.component || '(new: clone of MTVehicleCargoSpace)'}. A 1 m cube scaled by size; loc = its centre, hull space. Container: one box holds one row, a stack is one 2.8 m box per level.`));
  }
  if (o?.component && (g === 'components' || it.fitSeat != null)) f.append(h('p', { class: 'small' }, `component ${o.component} (${o.kind})${o.mesh ? ', mesh ' + o.mesh : ''}. ` +
    (o.kind === 'panel' ? `Control panel: ${o.controls?.length ? o.controls.join(', ') : 'no controls'}. The box is the Kira control box at its real size; the use point is its child component and rides along. ` : o.kind === 'door' ? "The hinge is the door component's origin: they move together. " : '') +
    'Saved moves reach the game at the next Boater Town build (workbench/apply_boats.py).'));
  if (g === 'wheels') { const w = doc.suspension.wheels[it.label]; f.append(row('diameter', num(w.d, v => { w.d = v; rebuild(); })), row('width', num(w.w, v => { w.w = v; rebuild(); }))); }
  if (g === 'com') f.append(row('mode', sel(doc.suspension.com.mode, ['auto', 'override'], v => { doc.suspension.com.mode = v; rebuild(); })),
    h('p', { class: 'small' }, 'auto = the game centres the mass in the collision hulls (seeded from hull.json). override = a new field, see SCHEMA.md.'));
  if (it.issueTarget) f.append(issueForm(it.issueTarget));
}

// per-item issue notes for the agent: <item>.issues = [{type, severity, text, at}] on the item's own object; Notes tab lists them
const ISSUE_TYPES = ['not_centred', 'wrong_size', 'wrong_position', 'wrong_rotation', 'clipping', 'missing', 'other'], SEVERITY = ['low', 'medium', 'high', 'blocker'];
function issueForm(t) {
  const box = h('div', { class: 'box' });
  const draw = () => {
    box.replaceChildren(h('h3', {}, `issues (${(t.issues || []).length})`));
    (t.issues || []).forEach((x, i) => box.append(h('div', { class: 'row' }, sel(x.type, ISSUE_TYPES, v => { x.type = v; }), sel(x.severity, SEVERITY, v => { x.severity = v; }),
      h('button', { class: 'danger', title: 'remove this issue', onclick: () => { t.issues.splice(i, 1); if (!t.issues.length) delete t.issues; markDirty(); draw(); } }, '✕'),
      txt(x.text, v => { x.text = v; }, '100%'))));
    box.append(h('button', { onclick: () => { (t.issues ??= []).push({ type: 'wrong_position', severity: 'medium', text: '', at: new Date().toISOString().slice(0, 16) }); markDirty(); draw(); } }, '+ issue'));
  };
  draw(); return box;
}

function paneMirrors(p) {
  const one = (title, m, room, extra) => {
    if (!m) return;
    const g = m.glass; const box = h('div', { class: 'box' }, h('h3', {}, title));
    const upd = () => { rebuild(); draw(); markDirty(); };
    const fr = m.frame ??= { thickness: 0.8, depth: 0.6, colour: '#1e1e1e' };
    if (extra !== undefined) box.append(row('name', txt(m.name, v => { m.name = v; upd(); })), row('', h('button', { class: 'danger', onclick: () => { doc.extra_mirrors.splice(extra, 1); rebuild(); renderTabs(); markDirty(); } }, 'remove'),
      h('button', { 'data-nav': 'scene', onclick: () => goScene('xmirror:' + extra) }, 'select')));
    box.append(row('', chk(m.enabled !== false, v => { m.enabled = v; upd(); }, 'enabled')),
      row('frame', h('span', { class: 'small' }, 'thick'), num(fr.thickness, v => { fr.thickness = Math.max(0, v); upd(); }, 0.1, '50px'),
        h('span', { class: 'small' }, 'depth'), num(fr.depth, v => { fr.depth = Math.max(0, v); upd(); }, 0.1, '50px'), colour(fr.colour, v => { fr.colour = v; upd(); })),
      row('shape', sel(g.shape, MIRROR_SHAPES, v => { g.shape = v; upd(); })),
      row('width cm', num(g.w, v => { g.w = v; upd(); })), row('height cm', num(g.h, v => { g.h = v; upd(); })),
      row('corner r', num(g.corner, v => { g.corner = v; upd(); })), row('segments', num(g.segments, v => { g.segments = Math.max(3, Math.round(v)); upd(); }, 1)),
      row('sides', num(g.sides, v => { g.sides = Math.max(3, Math.round(v)); upd(); }, 1), h('span', { class: 'small' }, 'polygon')),
      row('apex', sel(g.apex, ['top', 'bottom', 'inboard', 'outboard'], v => { g.apex = v; upd(); }), h('span', { class: 'small' }, 'triangle/teardrop')),
      row('taper', num(g.taper ?? 0, v => { g.taper = v; upd(); }, 0.05), h('span', { class: 'small' }, '0..0.9, trapezoid top narrower')),
      row('custom pts', txt(JSON.stringify(g.points || []), v => { try { g.points = JSON.parse(v); upd(); } catch { } }, '210px')));
    const svg = h('div'); box.append(svg);
    const draw = () => { const pts = mirrorShape(g, room ? 0 : Math.sign(m.loc[1])), b = Math.max(g.w, g.h) * 0.65 + (fr.thickness || 0);
      const outer = fr.thickness > 0 ? `<polygon points="${offsetOutline(pts, fr.thickness).map(([y, z]) => `${y},${-z}`).join(' ')}" fill="${fr.colour}" stroke="#888" stroke-width="${b / 160}"/>` : '';
      // seen from the driver: the left mirror's outboard side is screen-left
      svg.innerHTML = `<svg class="front" viewBox="${-b} ${-b} ${2 * b} ${2 * b}" height="140">${outer}<polygon points="${pts.map(([y, z]) => `${y},${-z}`).join(' ')}" fill="#9fb4c8" stroke="#fff" stroke-width="${b / 80}"/><text x="${-b + 1}" y="${-b + b / 8}" font-size="${b / 9}" fill="#888">${pts.length} pts, ${g.w}x${g.h} cm</text></svg>`; };
    draw(); p.append(box);
  };
  p.append(h('p', { class: 'small' }, 'Outlines are in the glass plane (y = driver\'s right, z = up, cm), mirror faces local -X. Saved as glass.points_out for the builder; today kit_cars scales Stinger\'s 17.79 x 11.61 quad to w x h.'));
  doc.side_mirrors ??= {};
  const xn = h('input', { type: 'text', placeholder: 'name, e.g. WideAngle_R', 'data-k': 'extra-name' }); xn.style.width = '150px';
  p.prepend(h('div', { class: 'box' }, h('h3', {}, 'create'),
    h('div', { class: 'row' }, h('button', { class: 'primary', onclick: () => { const a = createMirrors(); rebuild(); renderTabs(); if (a.length) markDirty();
      status(a.length ? `added mirror(s): ${a.join(', ')}` : 'room, left and right mirrors all exist (a disabled one stays disabled: tick "enabled")', 'ok'); } }, 'create mirrors'),
      h('span', { class: 'small' }, 'room + side L/R where missing')),
    h('div', { class: 'row' }, xn, h('button', { onclick: () => { addExtraMirror(xn.value); rebuild(); renderTabs(); markDirty(); } }, '+ extra mirror'), h('span', { class: 'small' }, 'name ending _R / Right = right side'))));
  one('Left side mirror', doc.side_mirrors.L, false); one('Right side mirror', doc.side_mirrors.R, false); one('Room mirror', doc.room_mirror, true);
  (doc.extra_mirrors || []).forEach((m, i) => one(`Extra: ${m.name}`, m, false, i));
  p.append(h('button', { onclick: () => { const L = doc.side_mirrors.L, R = doc.side_mirrors.R; if (!L || !R) return;
    doc.side_mirrors.R = { ...structuredClone(L), loc: [L.loc[0], -L.loc[1], L.loc[2]], rot: [L.rot[0], -L.rot[1], -L.rot[2]] }; rebuild(); renderTabs(); markDirty(); } }, 'mirror L -> R'));
}

function paneDash(p) {
  const d = doc.dashboard;
  p.append(h('p', { class: 'small' }, 'Writes the dc_work/car_dash.json entry for this car (dashboard.car_dash, same schema, a few extra keys car_dash.py ignores). Frame: the Dashboard\'s own, cm; the driver looks +X, Y right, Z up; dials face -X.'));
  const pr = h('div', { class: 'row' }, h('label', {}, d.car_dash ? 'replace with' : 'create'));
  for (const k of Object.keys(DASH_PRESETS)) pr.append(h('button', { onclick: () => { if (d.car_dash && !confirm('Replace this dashboard with the preset? (unknown keys are kept)')) return;
    d.car_dash = { ...(d.car_dash || {}), ...newDash(k, doc.display) }; rebuild(); renderTabs(); markDirty(); } }, k));
  p.append(pr);
  const s = d.car_dash; if (!s) return;
  p.append(h('div', { class: 'row' }, chk(designerOn, v => { designerOn = v; syncDesigner(); }, 'designer (2D editor over the view)'), h('span', { class: 'small' }, 'in-game look: lit, from the driver, tilt not applied')));
  const lookBox = h('div', { class: 'look' }); p.append(lookBox);
  const upd = () => { rebuildDashVisual(); renderLook(lookBox); designer?.draw(); markDirty(); };
  renderLook(lookBox);
  p.append(row('ref', txt(s.ref, v => s.ref = v, '230px')),
    row('kind', sel(s.kind, ['car', 'truck', 'race'], v => s.kind = v), sel(s.style, ['analog', 'analog_tft', 'central', 'wide', 'pods', 'race', 'ev'], v => s.style = v)),
    row('backlight', sel(s.backlight, ['white', 'amber', 'orange', 'red', 'green', 'blue'], v => { s.backlight = v; upd(); }), chk(s.digital, v => { s.digital = v; upd(); }, 'digital RPM'),
      sel(s.mfd_widget, ['car', 'truck', 'ev'], v => s.mfd_widget = v)),
    row('plane_x', num(s.plane_x, v => { s.plane_x = v; upd(); }), h('span', { class: 'small' }, 'dial face x')),
    row('depth (back)', num(s.back ?? 2.5, v => { s.back = v; upd(); }), h('span', { class: 'small' }, 'box behind the dials, cm')),
    row('tilt °', num(d.tilt ?? 15, v => { d.tilt = v; s.tilt = v; positionDash(); markDirty(); }, 0.5)),
    row('', chk(s.pin, v => s.pin = v, 'pin to body DC_Dash'), chk(s.panel != null, v => { s.panel = v ? [-18, 18, 0, 15] : null; upd(); renderTabs(); }, 'panel')));
  if (s.panel) p.append(row('panel shape', sel(s.panel_shape || 'rect', ['rect', 'rounded', 'half_circle', 'circle'], v => { s.panel_shape = v; upd(); }), num(s.panel_corner ?? 3, v => { s.panel_corner = v; upd(); }, 0.5)),
    vec('panel y0 y1 z0 z1', s.panel, v => { s.panel = v; upd(); }, 0.5, [0, 1, 2, 3]));
  // pods
  const pods = h('div', { class: 'box' }, h('h3', {}, 'pods (recesses)'));
  s.pods.forEach((pd, i) => {
    const rect = !Array.isArray(pd), a = rect ? pd.rect : pd;
    pods.append(h('div', { class: 'row' }, h('span', { class: 'small' }, rect ? 'rect y z w h' : 'round y z r'),
      ...a.map((v, k) => num(v, x => { a[k] = x; upd(); }, 0.1, '52px')), h('button', { class: 'danger', onclick: () => { removePod(s, i); upd(); renderTabs(); } }, '✕')));
  });
  pods.append(h('div', { class: 'row' }, h('button', { onclick: () => { s.pods.push([0, 8, 4]); upd(); renderTabs(); } }, '+ round pod'), h('button', { onclick: () => { s.pods.push({ rect: [0, 8, 8, 6] }); upd(); renderTabs(); } }, '+ rect pod')));
  p.append(pods);
  // gauges: the game has exactly these four widget slots (TachoMeter, SpeedoMeter, FuelGauge, TempGauge)
  const gb = h('div', { class: 'box' }, h('h3', {}, 'gauges (y z r)'));
  for (const k of ['RPM', 'Speed', 'Fuel', 'Temp']) {
    const g = s.gauges[k];
    const r = h('div', { class: 'row' }, chk(!!g, v => { if (v) s.gauges[k] = [0, 8, 3]; else delete s.gauges[k]; upd(); renderTabs(); }, k));
    if (g) { if (!Array.isArray(g)) r.append(h('span', { class: 'small' }, 'measured-plane gauge (c/right/up), edit in JSON'));
      else r.append(...g.slice(0, 3).map((v, n) => num(v, x => { g[n] = x; upd(); }, 0.1, '52px')), h('span', { class: 'small' }, 'needle'), num(s.needle_scale?.[k] ?? '', x => { (s.needle_scale ??= {})[k] = x; }, 0.01, '48px')); }
    gb.append(r);
  }
  gb.append(row('RPM max x1000', num(s.cfg?.['RPM.MaxValue'], v => { (s.cfg ??= {})['RPM.MaxValue'] = v; upd(); }, 0.5)), row('Speed max km/h', num(s.cfg?.['Speed.MaxValue'], v => { (s.cfg ??= {})['Speed.MaxValue'] = v; upd(); }, 10)));
  p.append(gb);
  const sc = h('div', { class: 'box' }, h('h3', {}, 'screens (y z w h)'));
  for (const k of ['upper', 'mfd']) {
    s.screens ??= {}; const a = s.screens[k];
    const r = h('div', { class: 'row' }, chk(!!a, v => { if (v) s.screens[k] = k === 'upper' ? [0, 1.5, 6.4, 1.6] : [0, 8, 4.6, 8.8]; else delete s.screens[k]; upd(); renderTabs(); }, k === 'upper' ? 'telltale strip' : 'MFD'));
    if (a) r.append(...a.map((v, n) => num(v, x => { a[n] = x; upd(); }, 0.1, '52px')));
    sc.append(r);
  }
  p.append(sc);
  const tb = h('div', { class: 'box' }, h('h3', {}, 'nav tablet'), chk(!!s.tablet, v => { if (v) s.tablet = TABLET_DEFAULT(); else delete s.tablet; upd(); renderTabs(); }, 'tablet (pins the dash to DC_Dash)'));
  if (s.tablet) tb.append(vec('centre x y z', s.tablet.centre, v => { s.tablet.centre = v; upd(); }), row('w h lean', num(s.tablet.w, v => { s.tablet.w = v; upd(); }), num(s.tablet.h, v => { s.tablet.h = v; upd(); }), num(s.tablet.lean, v => { s.tablet.lean = v; upd(); }, 0.5)),
    row('', chk(s.tablet.housing, v => { s.tablet.housing = v; upd(); }, 'housing')));
  p.append(tb);
  const ta = h('textarea', { rows: 8, readonly: '' }); ta.value = JSON.stringify({ [doc.vehicle]: s }, null, 1);   // _designer: workbench-only, car_dash.py ignores it
  p.append(h('h3', {}, 'car_dash.json entry'), ta, h('button', { onclick: () => navigator.clipboard.writeText(ta.value) }, 'copy'));
}

// ---- dashboard designer (designer.js) and the in-game look
let designer = null, designerOn = true, look = null;
function syncDesigner() {
  const show = !!(doc && tab === 'dash' && doc.dashboard?.car_dash && designerOn), was = dzEl.style.display === 'flex';
  dzEl.style.display = show ? 'flex' : 'none';
  if (show !== was) resize();
  if (!show) return;
  designer ??= createDesigner(dzEl, { spec: () => doc?.dashboard?.car_dash, bg: () => doc.view.dash_bg, status,
    setBg: b => { if (b) doc.view.dash_bg = b; else delete doc.view.dash_bg; markDirty(); },
    changed: final => { rebuildDashVisual(); const lb = document.querySelector('#pane .look'); if (lb) renderLook(lb); markDirty(); if (final && tab === 'dash') renderTabs(); },
    view3d: () => {      // from the driver's eye (head hidden), aimed at the dash; no eye: from just behind the wheel
      const it = items.get('dashboard'); if (!it) return; const c = it.handle.getWorldPosition(new THREE.Vector3()), eye = doc.seats?.[0]?.pov;
      if (eye) setCam('pov'); else camera.position.copy(c).add(new THREE.Vector3(-45, 0, 12));
      orbit.target.copy(c); camera.fov = 45; camera.updateProjectionMatrix(); orbit.update(); } });
  designer.sync();
}
function renderLook(box) {
  const s = doc?.dashboard?.car_dash; if (!s) return;
  if (!look) {
    const r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.setSize(356, 190); r.toneMapping = THREE.ACESFilmicToneMapping;
    const sc = new THREE.Scene(); sc.background = new THREE.Color(0x0a0a0c); sc.add(new THREE.AmbientLight(0xffffff, 0.35));
    const dl = new THREE.DirectionalLight(0xffffff, 0.7); dl.position.set(-100, 0, 80); sc.add(dl);
    const cam = new THREE.PerspectiveCamera(28, 356 / 190, 1, 5000); cam.up.set(0, 0, 1); look = { r, sc, cam, g: null };
  }
  if (look.g) { look.sc.remove(look.g); look.g.traverse(o => o.geometry?.dispose()); }
  look.g = buildDash(s, ue2w); look.sc.add(look.g);
  const b = new THREE.Box3().setFromObject(look.g);
  if (!b.isEmpty()) {     // the driver's view: from -X looking +X, framed on the whole cluster
    const c = b.getCenter(new THREE.Vector3()), sz = b.getSize(new THREE.Vector3()), span = Math.max(sz.y / look.cam.aspect, sz.z, 4) * 1.15;
    const dist = span / 2 / Math.tan(14 * D2R); look.cam.position.set(c.x - dist, c.y, c.z + dist * 0.1); look.cam.lookAt(c);
  }
  look.r.render(look.sc, look.cam); box.replaceChildren(look.r.domElement);
}

function paneSteer(p) {
  const sw = doc.steering_wheel, f = sw.flag ??= {};
  p.append(h('div', { class: 'box' }, h('h3', {}, 'wheel placement'),
    vec('socket loc', sw.loc, v => { sw.loc = v; rebuild(); }), row('tilt (pitch) °', num(sw.rot?.[0] ?? sw.tilt_deg, v => { sw.rot = [v, 0, 0]; sw.tilt_deg = v; rebuild(); }, 0.5)),
    row('radius cm', num(sw.radius, v => { sw.radius = v; rebuild(); })),
    row('', chk(sw.show !== false, v => { sw.show = v; rebuild(); }, 'show wheel'), chk(sw.own_mesh !== false && !!wheelObj, v => { sw.own_mesh = v; rebuild(); }, wheelObj ? 'car\'s own wheel mesh' : '(no wheel FBX)')),
    h('p', { class: 'small' }, `pipeline centre ${JSON.stringify(sw.centre)}; the socket = centre${sw.own_mesh ? '' : ' + Biceps offset (3.55, -9.15)'} when the car has no own wheel mesh.`)));
  const pb = h('div', { class: 'box' }, h('h3', {}, 'flag the steering wheel in the body mesh'),
    h('p', { class: 'small' }, 'For bodies with the wheel modelled in (refs steer_ring). Click faces to flag them; the ring (centre, r, axis) is what kit.py cuts by, the face ranges and slots are extra.'),
    h('div', { class: 'row' }, h('button', { class: pick.on ? 'on' : '', onclick: () => { setPick(!pick.on); renderTabs(); } }, pick.on ? 'stop picking' : 'start picking'),
      sel(pick.mode, ['island', 'triangle', 'sphere'], v => { pick.mode = v; setPick(pick.on); }), h('span', { class: 'small' }, 'r'), num(pick.radius, v => pick.radius = v, 1, '48px')),
    h('div', { class: 'row' }, h('button', { onclick: () => { pick.sel.clear(); drawOverlay(); renderTabs(); } }, 'clear'), h('button', { class: 'primary', onclick: () => { storeFlag(); renderTabs(); } }, 'store selection'),
      h('span', { class: 'small' }, `${[...pick.sel.values()].reduce((n, s) => n + s.size, 0)} triangles selected`)));
  const slots = [...slotMats.keys()].filter(n => !/^__/.test(n)).sort();
  pb.append(h('div', { class: 'row' }, h('label', {}, 'add a whole slot'), sel('', ['', ...slots], v => v && selectSlot(v))));
  if (f.ring) pb.append(h('p', { class: 'small' }, `stored: ring ${JSON.stringify(f.ring)}; slots ${JSON.stringify(f.material_slots || [])}; ${f.triangles || 0} tris${f.fbx_stamp && cur.stamps?.[doc.mesh.fbx] !== f.fbx_stamp ? ' -- FBX CHANGED since, re-pick' : ''}`),
    h('button', { onclick: () => { if (f.ring?.centre) { sw.loc = [...f.ring.centre]; sw.radius = f.ring.r; rebuild(); renderTabs(); markDirty(); } } }, 'put the wheel socket on the ring'));
  p.append(pb);
  const tg = h('div', { class: 'box' }, h('h3', {}, 'show / hide parts'), h('p', { class: 'small' }, 'Material slots of the body, e.g. hide Body_0 + Windows to see the cabin; hide Dashboard_01 to see the wheel.'));
  for (const n of slots) tg.append(chk(slotMats.get(n).visible, v => { slotMats.get(n).visible = v; doc.view.slots[n] = v; }, n), ' ');
  p.append(tg);
}

function paneLights(p) {
  p.append(h('div', { class: 'row' }, chk(lightsOn, v => { lightsOn = v; rebuild(); renderTabs(); }, 'lights on'), chk(dark, v => { dark = v; applyLightMode(); }, 'night preview'),
    h('button', { onclick: () => { addInteriorLight(); rebuild(); renderTabs(); markDirty(); } }, '+ interior light'), h('button', { onclick: ev => cur?.roles ? roleMenu(ev.currentTarget, addLightAs) : (addSpot(), rebuild(), renderTabs(), markDirty()) }, '+ light')));
  doc.interior_lights.forEach((l, i) => {
    l.bulb ??= { shape: 'disc', size: 6 }; l.material ??= { colour: '#fff1d6', emissive: 4 };
    const u = () => { rebuild(); markDirty(); };
    p.append(h('div', { class: 'box' }, h('h3', {}, l.name),
      row('', chk(l.enabled !== false, v => { l.enabled = v; u(); }, 'enabled'), h('button', { 'data-nav': 'scene', onclick: () => goScene('ilight:' + i) }, 'select'), h('button', { class: 'danger', onclick: () => { doc.interior_lights.splice(i, 1); rebuild(); renderTabs(); markDirty(); } }, 'remove')),
      row('name', txt(l.name, v => { l.name = v; u(); })), vec('loc', l.loc, v => { l.loc = v; u(); }),
      row('light', colour(l.colour, v => { l.colour = v; u(); }), num(l.intensity, v => { l.intensity = v; u(); }, 0.1, '50px'), h('span', { class: 'small' }, 'radius'), num(l.radius, v => { l.radius = v; u(); }, 5, '56px')),
      row('bulb', sel(l.bulb.shape, ['disc', 'sphere', 'tube'], v => { l.bulb.shape = v; u(); }), num(l.bulb.size, v => { l.bulb.size = v; u(); }, 0.5, '50px'), h('span', { class: 'small' }, 'cm')),
      row('lamp material', colour(l.material.colour, v => { l.material.colour = v; u(); }), h('span', { class: 'small' }, 'emissive'), num(l.material.emissive, v => { l.material.emissive = v; u(); }, 0.5, '50px'))));
  });
  p.append(h('h3', {}, 'lamps & spotlights'), h('p', { class: 'small' }, 'Seeded from the pipeline (cars: the kit\'s measured lamps; boats: the light components). Click one to edit it here, Role included; the gizmo moves / aims it.'));
  doc.spotlights.forEach((l, i) => p.append(h('div', { class: 'row' }, h('button', { class: selected === 'spot:' + i ? 'on' : '', onclick: () => { select('spot:' + i); renderTabs(); } }, lightName(l.name)),
    h('span', { class: 'small' }, `${rolesOf(l).length ? rolesOf(l).map(roleLabel).join(' + ') : l.kind || 'spot'} ${JSON.stringify(l.loc)}`))));
  p.append(h('div', { id: 'fields' })); refreshFields();
}

function paneSusp(p) {
  const s = doc.suspension; s.axles ??= { front: {}, rear: {} };
  const u = () => markDirty();
  p.append(h('div', { class: 'box' }, h('h3', {}, 'mass'),
    row('curb kg', num(s.curb_kg, v => { s.curb_kg = v; renderTabs(); }, 10)), row('front share', num(s.front_share, v => { s.front_share = v; renderTabs(); }, 0.01)),
    row('drive', sel(s.drive || 'rwd', ['rwd', 'fwd', 'awd', '4x4'], v => s.drive = v), sel(s.engine_pos || 'front', ['front', 'mid', 'rear'], v => s.engine_pos = v)),
    row('engine', txt(s.engine, v => s.engine = v, '160px')),
    row('stiffness x', num(s.stiffness, v => { s.stiffness = v; renderTabs(); }, 0.05), h('span', { class: 'small' }, 'street 1, sports 1.25, race 1.5')),
    vec('ride adj f/r cm', s.ride_adj_cm, v => { s.ride_adj_cm = v; }, 0.5, ['f', 'r'])));
  const ax = h('div', { class: 'box' }, h('h3', {}, 'springs (per axle, as written to Wheel0 / Wheel2)'));
  const t = h('table', { class: 't' }); t.append(h('tr', {}, h('td'), h('td', { class: 'small' }, 'front'), h('td', { class: 'small' }, 'rear'), h('td', { class: 'small' }, 'suggest f / r')));
  const g = 9.81, corner = a => (s.curb_kg || 0) * (a === 0 ? (s.front_share ?? 0.5) : 1 - (s.front_share ?? 0.5)) / 2;
  const ref = [1700 * 0.55 / 2, 1700 * 0.45 / 2], base = [{ SpringK: 35000, SpringBoundDamping: 500, SpringReboundDamping: 4000 }, { SpringK: 20000, SpringBoundDamping: 400, SpringReboundDamping: 3000 }];
  for (const k of ['SpringK', 'SpringBoundDamping', 'SpringReboundDamping', 'SpringLength']) {
    const sug = k === 'SpringLength' ? ['', ''] : [0, 1].map(a => Math.round(base[a][k] * corner(a) / ref[a] * (s.stiffness || 1)));
    t.append(h('tr', {}, h('td', { class: 'small' }, k), h('td', {}, num(s.axles.front[k], v => { s.axles.front[k] = v; u(); }, 1, '70px')), h('td', {}, num(s.axles.rear[k], v => { s.axles.rear[k] = v; u(); }, 1, '70px')), h('td', { class: 'small' }, sug.join(' / '))));
  }
  ax.append(t);
  const sag = [0, 1].map(a => { const K = a ? s.axles.rear.SpringK : s.axles.front.SpringK; return K ? r1(corner(a) * g / K * 100) : '-'; });
  ax.append(h('p', { class: 'small' }, `corner load f/r ${r1(corner(0))} / ${r1(corner(1))} kg; static sag f/r ${sag.join(' / ')} cm (load x g / SpringK). Suggest = kit_cars.wheel_ops (Stinger rates x corner load x stiffness).`));
  p.append(ax);
  const wb = h('div', { class: 'box' }, h('h3', {}, 'wheels (x y z diameter width, cm)'));
  for (const [k, w] of Object.entries(s.wheels || {})) wb.append(h('div', { class: 'row' }, h('label', {}, k), ...['x', 'y', 'z', 'd', 'w'].map(c => num(w[c], v => { w[c] = v; rebuild(); }, 0.5, '54px'))));
  const fl = s.wheels?.wheel_fl, rl = s.wheels?.wheel_rl;
  if (fl && rl) wb.append(h('p', { class: 'small' }, `wheelbase ${r1(fl.x - rl.x)} cm, track f ${r1(Math.abs(fl.y) * 2)} cm; arch: ${JSON.stringify(s.arch || {})}`));
  p.append(wb);
  const cg = h('div', { class: 'box' }, h('h3', {}, 'centre of gravity'), row('mode', sel(s.com?.mode, ['auto', 'override'], v => { s.com.mode = v; rebuild(); renderTabs(); })),
    vec('loc', s.com?.loc, v => { s.com.loc = v; rebuild(); }));
  if (fl && rl) cg.append(h('p', { class: 'small' }, `x from front share: ${r1(rl.x + (s.front_share ?? 0.5) * (fl.x - rl.x))} cm (rear axle + share x wheelbase). Engine component: ${JSON.stringify(s.engine_loc)}`));
  p.append(cg);
}

function paneNotes(p) {
  const t = h('textarea', { rows: 22, placeholder: 'Notes for the agent: what is wrong, what to change, what you checked in game...' });
  t.value = doc.notes || ''; t.oninput = () => { doc.notes = t.value; markDirty(); };
  p.append(h('h3', {}, 'notes for the agent'), t);
  const seen = new Set(), list = h('div', { class: 'box' }, h('h3', {}, 'item issues'));
  for (const it of items.values()) {
    const tg = it.issueTarget; if (!tg?.issues?.length || seen.has(tg)) continue; seen.add(tg);
    for (const x of tg.issues) list.append(h('div', { class: 'row' }, h('button', { 'data-nav': 'scene', title: 'select it (Scene tab)', onclick: () => goScene(it.id) }, it.label.trim()),
      h('span', { class: 'sev sev-' + x.severity }, x.severity), h('span', {}, x.type.replace(/_/g, ' ')), h('span', { class: 'small' }, x.text || '')));
  }
  if (seen.size === 0) list.append(h('p', { class: 'small' }, 'none yet: select an item in the Scene tab and use its "+ issue".'));
  p.append(list);
}

function paneView(p) {
  const m = doc.mesh;
  p.append(h('div', { class: 'box' }, h('h3', {}, 'body mesh'), h('p', { class: 'small' }, `${m.fbx}; raw length ${r2(cur.detected?.raw || 0)} file units, auto scale x${cur.detected?.scale}`),
    row('scale to cm', num(m.scale, v => { m.scale = v; }, 0.01), h('button', { onclick: reloadMeshes }, 'apply')),
    row('up axis', sel(m.up, ['y', 'z'], v => { m.up = v; reloadMeshes(); })), row('', chk(m.mirror_y, v => { m.mirror_y = v; reloadMeshes(); }, 'mirror Y (file exported from Unreal)')),
    row('', chk(doc.view.ucx === true, v => { doc.view.ucx = v; bodyObj?.traverse(o => { if (o.userData.ucx) o.visible = v; }); }, 'collision hulls (UCX)'),
      chk(doc.view.beams === true, v => { doc.view.beams = v; updateBeams(); markDirty(); }, 'show all beams'))));
  const parts = cur.files.filter(f => f.startsWith('parts/'));
  const pb = h('div', { class: 'box' }, h('h3', {}, 'part presets (kit parts/*.fbx)'));
  if (!parts.length) pb.append(h('p', { class: 'small' }, 'none'));
  for (const f of parts) pb.append(h('div', {}, chk(doc.view.parts[f], v => togglePart(f, v), f.slice(6))));
  p.append(pb);
  const fi = h('input', { type: 'file', accept: '.glb,.gltf,.fbx' });
  fi.onchange = async () => { const file = fi.files[0]; if (!file) return; const buf = await file.arrayBuffer();
    const done = o => { const g = new THREE.Group(); g.add(o); g.rotation.x = Math.PI / 2; g.scale.setScalar(100); refRoot.clear(); refRoot.add(g); status(`reference mesh ${file.name} loaded (metres, Y-up assumed); "select" to move it`, 'ok'); };
    if (/\.fbx$/i.test(file.name)) done(new FBXLoader().parse(buf, '')); else new GLTFLoader().parse(buf, '', g => done(g.scene), e => status('GLB failed: ' + e, 'err')); };
  p.append(h('div', { class: 'box' }, h('h3', {}, 'reference mesh (view only, not saved)'), h('p', { class: 'small' }, 'e.g. a posed character GLB/FBX to judge a seat. Drag with the gizmo after "select".'), fi,
    h('button', { onclick: () => { tc.attach(refRoot); } }, 'select'), h('button', { onclick: () => { refRoot.clear(); tc.detach(); } }, 'clear')));
}
const refRoot = new THREE.Group(); scene.add(refRoot);

function paneJson(p) {
  const IMG = '(image data, kept)', bgSrc = doc.view?.dash_bg?.src;
  const t = h('textarea', { rows: 30, spellcheck: 'false' }); t.value = JSON.stringify(doc, (k, v) => k === 'src' && v === bgSrc && bgSrc ? IMG : v, 1);
  p.append(h('p', { class: 'small' }, 'The whole document as it will be saved. Edit and apply to change anything, including fields the panels do not show.'), t,
    h('button', { onclick: () => { try { const d = JSON.parse(t.value); if (d.schema !== 1 || d.vehicle !== doc.vehicle) throw new Error('schema must be 1 and vehicle unchanged'); if (d.view?.dash_bg?.src === IMG) d.view.dash_bg.src = bgSrc; doc = d; doc.view ??= { groups: {}, slots: {}, parts: {} }; rebuild(); markDirty(); status('JSON applied', 'ok'); } catch (e) { status(e.message, 'err'); } } }, 'apply JSON'));
}

// ---------------------------------------------------------------- save
async function save() {
  if (!doc) return;
  if (doc.readonly) return status('a reference vehicle is read-only: it is never saved', 'err');
  const r = await fetch('/api/vehicle/' + encodeURIComponent(cur.key), { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(doc) });
  const j = await r.json();
  if (!r.ok) return status('save failed: ' + j.error, 'err');
  dirty = false; status(`saved ${j.path} (${j.saved_at})`, 'ok');
  const v = VEH.find(v => v.key === cur.key); if (v) { v.saved = true; renderList(); }
}
$('#bSave').onclick = save;
addEventListener('beforeunload', e => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });

loadList(); renderTabs();

// console handle for debugging: wb.hit() names what is under the view centre
window.wb = { scene, camera, doc: () => doc, items: () => [...items.values()], selected: () => selected, get designer() { return designer; }, hit() { const r = new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2(0, 0), camera);
  return r.intersectObjects(scene.children, true).filter(h => visibleChain(h.object)).slice(0, 4).map(h => `${h.object.geometry?.type} ${h.object.name || h.object.material?.name || ''} d=${r1(h.distance)} item=${h.object.userData.itemId || ''}`); } };
