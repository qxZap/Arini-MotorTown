// 2D outlines shared by the 3D view and the SVG previews. Coordinates: [y, z] cm, y = driver's right, z = up.
import * as THREE from 'three';

// a flat thing facing -X in the view frame: its 2D x = UE +Y (view -Y), 2D y = up, normal = -X (toward the driver)
export const FACE_NEG_X = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(
  new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(-1, 0, 0)));

export const MIRROR_SHAPES = ['rect', 'rounded', 'ellipse', 'd_shape', 'triangle', 'trapezoid', 'polygon', 'custom'];

const arc = (cy, cz, ry, rz, a0, a1, n) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [cy + ry * Math.cos(a), cz + rz * Math.sin(a)]; });

export function roundedRect(y0, y1, z0, z1, r, seg = 6) {
  r = Math.max(0, Math.min(r, (y1 - y0) / 2, (z1 - z0) / 2));
  if (!r) return [[y0, z0], [y1, z0], [y1, z1], [y0, z1]];
  const P = Math.PI;
  return [...arc(y1 - r, z0 + r, r, r, -P / 2, 0, seg), ...arc(y1 - r, z1 - r, r, r, 0, P / 2, seg),
          ...arc(y0 + r, z1 - r, r, r, P / 2, P, seg), ...arc(y0 + r, z0 + r, r, r, P, 1.5 * P, seg)];
}

// side: sign of the mirror's UE y (-1 left, +1 right, 0 room mirror): "outboard" is away from the car's centre
export function mirrorShape(g, side = -1) {
  const w = g.w || 14, h = g.h || 10, hw = w / 2, hh = h / 2, n = Math.max(3, g.segments || 24), out = side >= 0 ? 1 : -1;
  switch (g.shape) {
    case 'rounded': return roundedRect(-hw, hw, -hh, hh, g.corner ?? 2, Math.max(2, Math.round(n / 4)));
    case 'ellipse': return arc(0, 0, hw, hh, 0, 2 * Math.PI, n).slice(0, -1);
    case 'd_shape': {    // flat inboard edge, round outboard (the classic door mirror)
      const pts = arc(0, 0, hw, hh, -Math.PI / 2, Math.PI / 2, n).map(([y, z]) => [y * out, z]);
      return out > 0 ? pts : pts.reverse();
    }
    case 'triangle': {
      const a = g.apex || 'top';
      if (a === 'top') return [[-hw, -hh], [hw, -hh], [0, hh]];
      if (a === 'bottom') return [[0, -hh], [hw, hh], [-hw, hh]];
      const s = a === 'outboard' ? out : -out;      // apex toward that side
      return s > 0 ? [[-hw, -hh], [hw, 0], [-hw, hh]] : [[hw, -hh], [hw, hh], [-hw, 0]];
    }
    case 'trapezoid': { const t = Math.min(0.9, Math.max(0, g.taper ?? 0.3)); return [[-hw, -hh], [hw, -hh], [hw * (1 - t), hh], [-hw * (1 - t), hh]]; }
    case 'polygon': {
      const k = Math.max(3, g.sides || 6), off = -Math.PI / 2 + Math.PI / k;   // a flat bottom edge
      return Array.from({ length: k }, (_, i) => { const a = off + 2 * Math.PI * i / k; return [hw * Math.cos(a), hh * Math.sin(a)]; });
    }
    case 'custom': if ((g.points || []).length >= 3) return g.points.map(p => [+p[0], +p[1]]);   // falls through to rect
    default: return [[-hw, -hh], [hw, -hh], [hw, hh], [-hw, hh]];
  }
}

// the dashboard panel's outline over its [y0, y1, z0, z1] box
export function panelOutline(s) {
  const [y0, y1, z0, z1] = s.panel, cy = (y0 + y1) / 2, cz = (z0 + z1) / 2, ry = (y1 - y0) / 2;
  switch (s.panel_shape) {
    case 'rounded': return roundedRect(y0, y1, z0, z1, s.panel_corner ?? 3);
    case 'half_circle': return arc(cy, z0, ry, z1 - z0, 0, Math.PI, 40);          // flat bottom at z0, crown at z1
    case 'circle': return arc(cy, cz, ry, (z1 - z0) / 2, 0, 2 * Math.PI, 48).slice(0, -1);
    case 'polygon': if ((s.panel_poly || []).length >= 3) return s.panel_poly.map(p => [+p[0], +p[1]]);   // else the box
    default: return [[y0, z0], [y1, z0], [y1, z1], [y0, z1]];
  }
}

// the outline grown outward by d (a mirror frame): each corner moves along its bisector, miter capped at 3 d
export function offsetOutline(pts, d) {
  const P = pts.filter((p, i) => { const q = pts[(i + 1) % pts.length]; return Math.hypot(q[0] - p[0], q[1] - p[1]) > 1e-6; });
  const area = P.reduce((a, p, i) => { const q = P[(i + 1) % P.length]; return a + p[0] * q[1] - q[0] * p[1]; }, 0), sg = area >= 0 ? 1 : -1;
  const nrm = (a, b) => { const dy = b[0] - a[0], dz = b[1] - a[1], l = Math.hypot(dy, dz); return [sg * dz / l, -sg * dy / l]; };   // outward
  return P.map((p, i) => {
    const n1 = nrm(P[(i - 1 + P.length) % P.length], p), n2 = nrm(p, P[(i + 1) % P.length]);
    let m = [n1[0] + n2[0], n1[1] + n2[1]]; const l = Math.hypot(...m) || 1; m = [m[0] / l, m[1] / l];
    const k = Math.min(3, 1 / Math.max(1 / 3, m[0] * n1[0] + m[1] * n1[1]));
    return [p[0] + m[0] * d * k, p[1] + m[1] * d * k];
  });
}

// self-check, run once on load: every shape closes on >= 3 points inside its box
for (const shape of MIRROR_SHAPES) for (const side of [-1, 1]) {
  const p = mirrorShape({ shape, w: 10, h: 6, segments: 12, corner: 1, sides: 5, apex: 'outboard', points: [] }, side);
  console.assert(p.length >= 3 && p.every(([y, z]) => Math.abs(y) <= 5.001 && Math.abs(z) <= 3.001), 'mirror shape', shape, p);
}
{ const o = offsetOutline([[-5, -3], [5, -3], [5, 3], [-5, 3]], 1);
  console.assert(o.every(([y, z]) => Math.abs(Math.abs(y) - 6) < 1e-9 && Math.abs(Math.abs(z) - 4) < 1e-9), 'offsetOutline', o); }
