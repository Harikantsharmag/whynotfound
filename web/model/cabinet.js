// The cabinet: a screen on top, eight folders with doors below it, one pink cable and one pink box (the program).
// The part with the folders can turn over. On its back is a board with a lamp for each of the 26 reasons.
import * as T from 'three';
import { plate, box, rod, merge, rrect } from './geo.js';
import { sheet, name, label, carton, screen, board, lampAt, glow, shade } from './paint.js';
import { createCable, drape } from './cable.js';
import { ALL } from './reasons.js';

export const WIDE = 12.4, MID = 3.3, FACE = 0.72;
const BAY = { w: 2.92, h: 2.62 }, WINDOW = { w: 2.36, h: 1.3, y: 0.42 }, THICK = FACE * 2;
/** The middle of a folder, measured from the middle of the turning part. 0 to 3 on top, 4 to 7 below. */
export const bay = (i) => [((i % 4) - 1.5) * BAY.w, i < 4 ? 1.33 : -1.33];
const PROGRAMS = ['git', 'curl', 'node', 'zip', 'python', 'ffmpeg', 'ssh', 'docker'];

const std = (o) => new T.MeshStandardMaterial(o), phys = (o) => new T.MeshPhysicalMaterial(o);
const mats = {
  enamel: phys({ color: '#eceff1', roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.35 }),
  door: phys({ color: '#c9ced4', roughness: 0.45, clearcoat: 0.3, clearcoatRoughness: 0.4 }),
  frame: phys({ color: '#23272c', roughness: 0.42, metalness: 0.6, clearcoat: 0.3, clearcoatRoughness: 0.4 }),
  dark: std({ color: '#08090d', roughness: 0.7 }),
  inside: std({ color: '#1a2132', roughness: 0.8, emissive: '#2a4cc8', emissiveIntensity: 0.16 }),
  steel: std({ color: '#b9bdc1', roughness: 0.3, metalness: 1 }),
  carton: phys({ color: '#4a5568', roughness: 0.55, clearcoat: 0.2 }),
  pink: phys({ color: '#ff5fa2', roughness: 0.35, clearcoat: 0.5, emissive: '#ff2f86', emissiveIntensity: 0.9 }),
  plug: phys({ color: '#ff4f98', roughness: 0.38, clearcoat: 0.5 }),
};
const add = (parent, geometry, material, shadow = true) => {
  const mesh = new T.Mesh(geometry, material); mesh.castShadow = mesh.receiveShadow = shadow; parent.add(mesh); return mesh;
};
const print = (parent, s, w, h, lit = false) => {
  const m = lit ? new T.MeshBasicMaterial({ map: s.texture }) : std({ map: s.texture, transparent: true, roughness: 0.6, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const mesh = new T.Mesh(new T.PlaneGeometry(w, h), m); mesh.receiveShadow = !lit; parent.add(mesh); return mesh;
};
const hole = (r, x, y) => new T.Path().absarc(x, y, r, 0, Math.PI * 2);
const socketRing = (x, y, z) => merge([new T.TorusGeometry(0.235, 0.05, 10, 28).translate(x, y, z), rod(0.05, 0.16, x, y, z - 0.2)]);
const halo = (() => { let s; return () => (s ??= sheet(1, 1, 64, glow).texture); })();

/** A small lamp with a light around it. */
function lamp(parent, x, y, z, r = 0.085) {
  const m = std({ color: '#3a3f46', roughness: 0.35, emissive: '#000' }), g = new T.Group(); g.position.set(x, y, z); parent.add(g);
  const bulb = add(g, new T.SphereGeometry(r, 16, 12).scale(1, 1, 0.6), m, false);
  const shine = new T.Mesh(new T.PlaneGeometry(r * 9, r * 9), new T.MeshBasicMaterial({ map: halo(), blending: T.AdditiveBlending, transparent: true, depthWrite: false, color: '#000' }));
  shine.position.z = 0.03; shine.visible = false; g.add(shine);
  return { bulb, set(colour, k = 1) {
    m.color.set(colour && k ? colour : '#3a3f46'); m.emissive.set(colour || '#000'); m.emissiveIntensity = 1.5 * k;
    shine.visible = Boolean(colour && k); shine.material.color.set(colour || '#000').multiplyScalar(0.55 * k);
  } };
}

export function createCabinet() {
  const root = new T.Group();
  const screwsAt = (list, z) => merge(list.map(([x, y]) => rod(0.12, 0.06, x, y, z, 20)));

  // ---- The frame ----
  add(root, merge([-1, 1].map((s) => plate(3.5, 9.1, 0.2, { r: 0.18, bevel: 0.05 }).rotateY((s * Math.PI) / 2).translate(s * (WIDE / 2 + 0.16), 4.86, -0.45))), mats.frame);
  add(root, merge([box(WIDE, 0.16, 3.3, 0, 9.42, -0.45), box(WIDE, 0.12, 3.3, 0, 6.18, -0.45), box(WIDE, 0.3, 3.3, 0, 0.42, -0.45), box(WIDE, 8.9, 0.12, 0, 4.86, -2.1)]), mats.frame);
  add(root, merge([-1, 1].flatMap((x) => [-1, 1].map((z) => new T.CylinderGeometry(0.34, 0.28, 0.34, 20).translate(x * 5.6, 0.16, -0.45 + z * 1.3)))), mats.dark);

  // ---- The top: name, screen, and the socket where the cable starts ----
  const top = new T.Group(); top.position.set(0, 7.8, FACE); root.add(top);
  const start = [-4.95, -0.72], rest = [-3.3, -0.72];
  add(top, plate(WIDE - 0.06, 3.08, 0.26, { r: 0.12, bevel: 0.035, holes: [hole(0.24, ...start), hole(0.24, ...rest)] }), mats.enamel);
  add(top, merge([start, rest].map(([x, y]) => rod(0.3, 0.1, x, y, -0.3))), mats.dark);
  add(top, merge([start, rest].map(([x, y]) => socketRing(x, y, 0))), mats.steel);
  add(top, screwsAt([[-5.92, 1.28], [-5.92, -1.28], [5.92, 1.28], [5.92, -1.28]], 0.01), mats.steel);
  print(top, sheet(4.1, 0.84, 140, name), 4.1, 0.84).position.set(-3.72, 0.78, 0.004);
  add(top, plate(7.2, 2.66, 0.14, { r: 0.14, bevel: 0.04 }).translate(2.1, 0, 0.07), mats.frame);
  const show = sheet(6.86, 2.34, 130, screen); print(top, show, 6.86, 2.34, true).position.set(2.1, 0, 0.076);

  // ---- The folders ----
  const turn = new T.Group(); turn.position.set(0, MID, 0); root.add(turn);
  const bays = [...Array(8).keys()].map(bay), sockets = bays.map(([x, y]) => [x + 0.96, y - 0.76]);
  const face = add(turn, plate(WIDE - 0.3, 5.4, 0.16, {
    r: 0.12, bevel: 0.035, holes: bays.flatMap(([x, y], i) => [rrect(new T.Path(), WINDOW.w, WINDOW.h, 0.1, x, y + WINDOW.y), hole(0.24, ...sockets[i])]),
  }), mats.enamel);
  face.position.z = FACE;
  add(turn, merge([box(WIDE - 0.4, 0.12, THICK - 0.3, 0, 2.6, 0), box(WIDE - 0.4, 0.12, THICK - 0.3, 0, -2.6, 0), box(0.12, 5.3, THICK - 0.3, -5.98, 0, 0), box(0.12, 5.3, THICK - 0.3, 5.98, 0, 0),
    ...bays.flatMap(([x, y]) => [box(WINDOW.w + 0.3, 0.08, 1, x, y + WINDOW.y - WINDOW.h / 2 - 0.05, 0.02), box(0.08, WINDOW.h + 0.1, 1, x - WINDOW.w / 2 - 0.1, y + WINDOW.y, 0.02), box(0.08, WINDOW.h + 0.1, 1, x + WINDOW.w / 2 + 0.1, y + WINDOW.y, 0.02)])]), mats.dark);
  add(turn, merge(bays.map(([x, y]) => box(WINDOW.w + 0.2, WINDOW.h + 0.1, 0.06, x, y + WINDOW.y, -0.42))), mats.inside);
  add(turn, merge(sockets.map(([x, y]) => rod(0.3, 0.1, x, y, FACE - 0.3))), mats.dark);
  add(turn, merge(sockets.map(([x, y]) => socketRing(x, y, FACE))), mats.steel);
  const doors = bays.map(([x, y], i) => {
    const g = new T.Group(); g.position.set(x, y + WINDOW.y, FACE - 0.19); turn.add(g);
    add(g, merge([plate(WINDOW.w + 0.12, WINDOW.h + 0.1, 0.07, { r: 0.05, bevel: 0.02 }), ...[-0.42, -0.21, 0, 0.21, 0.42].map((d) => box(WINDOW.w - 0.2, 0.035, 0.03, 0, d * 1.05, 0.004))]), mats.door);
    print(turn, sheet(1.5, 0.5, 130, label(`Folder ${i + 1}`, 0.33)), 1.5, 0.5).position.set(x - 0.41, y - 0.76, FACE + 0.004);
    return g;
  });
  const leds = sockets.map(([x, y]) => lamp(turn, x - 0.45, y, FACE + 0.01, 0.07));
  const carry = (text, pink) => {
    const g = new T.Group(), w = pink ? 1.04 : 0.94, h = pink ? 0.84 : 0.66;
    add(g, plate(w, h, 0.6, { r: 0.08, bevel: 0.03 }).translate(0, h / 2, 0), pink ? mats.pink : mats.carton);
    print(g, sheet(w, 0.5, 170, carton(text, pink)), w, 0.5).position.set(0, h / 2, 0.005);
    turn.add(g); return g;
  };
  PROGRAMS.forEach((text, i) => { const [x, y] = bays[i]; carry(text, false).position.set(x - 0.55, y + WINDOW.y - WINDOW.h / 2, 0.44); });
  const program = carry('pytest', true);
  const shine = new T.PointLight('#ff3f8f', 0, 3.4, 1.6); turn.add(shine);

  // ---- The back: 26 reasons ----
  const back = new T.Group(); back.rotation.x = Math.PI; turn.add(back);
  add(back, plate(WIDE - 0.3, 5.4, 0.16, { r: 0.12, bevel: 0.035 }), mats.enamel).position.z = FACE;
  add(back, screwsAt([[-5.85, 2.46], [-5.85, -2.46], [5.85, 2.46], [5.85, -2.46]], FACE + 0.01), mats.steel);
  const W = WIDE - 0.3, H = 5.4, list = sheet(W, H, 120, board);
  print(back, list, W, H).position.z = FACE + 0.004;
  const lamps = ALL.map((_, i) => { const [x, y] = lampAt(i); return lamp(back, x - W / 2, H / 2 - y, FACE + 0.02, 0.1); });

  // ---- The pink cable ----
  const cable = createCable({ color: '#ff4f98', radius: 0.115, glow: new T.Color('#ff2377'), segments: 90 }); root.add(cable.mesh);
  const plugShape = () => merge([new T.CylinderGeometry(0.2, 0.2, 0.5, 22).rotateX(Math.PI / 2).translate(0, 0, 0.25), new T.CylinderGeometry(0.13, 0.19, 0.24, 20).rotateX(Math.PI / 2).translate(0, 0, 0.6)]);
  const fixedPlug = add(root, plugShape(), mats.plug), plug = add(root, plugShape(), mats.plug);
  const from = new T.Vector3(start[0], 7.8 + start[1], FACE), to = new T.Vector3(), a = new T.Vector3(), b = new T.Vector3();
  fixedPlug.position.copy(from);
  const socket = (i) => (i < 0 ? new T.Vector3(rest[0], 7.8 + rest[1], FACE) : new T.Vector3(sockets[i][0], MID + sockets[i][1], FACE));
  /** The plug is at `p`, `out` away from the cabinet. */
  function hang(p, out = 0) {
    to.copy(p); to.z += out; plug.position.copy(to);
    a.copy(from).setZ(from.z + 0.6); b.copy(to).setZ(to.z + 0.6);
    const far = a.distanceTo(b); // parked beside its start, the loop stays above the board
    drape(cable.points, a, b, { out: 1.15, sag: far < 2 ? 0.02 : Math.max(0.55, 2.5 - far * 0.32), lean: -0.25 });
  }

  const under = new T.Mesh(new T.PlaneGeometry(19, 9).rotateX(-Math.PI / 2), new T.MeshBasicMaterial({ map: sheet(4, 4, 32, shade).texture, transparent: true, depthWrite: false, opacity: 0.6 }));
  under.position.set(0, 0.01, -0.4); under.renderOrder = -40; root.add(under);

  // Flat, unseen areas for the mouse
  const touch = bays.map(([x, y], i) => { const t = new T.Mesh(new T.PlaneGeometry(BAY.w, BAY.h), new T.MeshBasicMaterial({ visible: false })); t.position.set(x, y, FACE + 0.05); t.userData.bay = i; turn.add(t); return t; });

  return {
    root, turn, under, touch, socket, hang, leds, lamps, cable, say: show.redraw, list: list.redraw,
    door(i, k) { const d = doors[i]; d.position.y = bays[i][1] + WINDOW.y + k * (WINDOW.h + 0.06); d.visible = k < 0.999; },
    put(i, lift = 0) { const [x, y] = bays[i]; program.position.set(x + 0.5, y + WINDOW.y - WINDOW.h / 2 + lift, 0.46); shine.position.set(x + 0.5, y + WINDOW.y, 0.62); },
    shine(k) { shine.intensity = 5 * k; mats.pink.emissiveIntensity = 0.35 + 0.6 * k; },
  };
}
