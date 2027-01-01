// Puts the cabinet in the studio and tells the story with it. The page only calls the functions at the bottom.
import * as T from 'three';
import { createStage } from './stage.js';
import { createCabinet } from './cabinet.js';
import { setSharpness } from './paint.js';
import { ALL } from './reasons.js';
import { views, between, at, END } from './story.js';

const FOV = 19, { clamp, lerp, smoothstep: ss, degToRad } = T.MathUtils;
const DAY = new T.Color('#ffffff'), GEL = ['#2b42dc', '#2547d8', '#2b42dc', '#4038dc', '#a9ded5'].map((c) => new T.Color(c));
const RED = '#ff6a62', GREEN = '#58f0a8', WRONG = 1, HOME = 6, PARK = -1;

export async function createScene(canvas, { level, onFrame = () => {} }) {
  await Promise.all(['760 40px "Mona Sans Variable"', '560 40px "Mona Sans Variable"'].map((f) => document.fonts.load(f, 'WhyNotFound'))).catch(() => {});
  setSharpness(level.sharp);
  const stage = createStage(canvas, level), { camera, lights: lamps } = stage, box = createCabinet();
  stage.scene.add(box.root);

  let width = 1, height = 1, list = [], T_ = 0, goal = 0, time = 0, chapter = -1, tasks = [], shape = '', reason = { index: 0, error: 'command not found: pytest' };
  const lean = { x: 0, y: 0, tx: 0, ty: 0 }, after = (wait, act) => tasks.push([time + wait, act]);

  // ---- Doors, box and cable: each one knows where it should be and goes there ----
  const doors = [...Array(8)].map(() => ({ k: 1, to: 1 }));
  const shut = (open) => doors.forEach((d, i) => { d.to = open === true || open === i ? 1 : 0; });
  let place = HOME, hop = -9, shine = 1, shineTo = 1;
  const plug = { at: WRONG, from: box.socket(WRONG), to: box.socket(WRONG), t0: -9, long: 1 };
  function connect(i, long = 0.95) {
    if (plug.at === i) return;
    plug.from = plugNow.clone(); plug.to = box.socket(i); plug.t0 = time; plug.long = long; plug.at = i;
  }
  const plugNow = box.socket(WRONG);
  const led = (i, colour, k) => box.leds[i].set(colour, k), dark = () => box.leds.forEach((l) => l.set(null, 0));

  // ---- The visitor's turn ----
  const game = { place: 5, tries: [], over: false };
  function round(first) {
    let next = 5; if (!first) do next = Math.floor(Math.random() * 8); while (next === game.place || next === WRONG);
    Object.assign(game, { place: next, tries: [], over: false });
  }
  function showGame() {
    shineTo = game.over ? 1 : 0; dark();
    if (game.tries.length) place = game.place; else after(0.45, () => { place = game.place; }); // it moves when nobody can see it
    doors.forEach((d, i) => { d.to = game.tries.includes(i) ? 1 : 0; });
    game.tries.forEach((i) => led(i, i === game.place ? GREEN : RED, 1));
    connect(game.tries.length ? game.tries[game.tries.length - 1] : PARK);
    if (game.over) box.say('pytest', 'It works', GREEN, `Folder ${game.place + 1}`);
    else box.say('pytest', 'Not found', RED, game.tries.length ? `Looked in ${game.tries.length} of 8 folders` : 'Where should it look?');
  }

  function enter(c, quick) {
    chapter = c; tasks = [];
    if (c === 0) { dark(); shut(true); place = HOME; shineTo = 1; connect(WRONG); led(WRONG, RED, 1); box.say('pytest', 'Not found', RED, 'Looked in folder 2'); }
    if (c === 1) showGame();
    if (c === 2) {
      dark(); place = HOME; connect(WRONG);
      if (quick) { shut(true); found(); return; }
      shut(-1); shineTo = 0; box.say('whynotfound pytest', 'Looking', '#fff', 'In every folder');
      const order = [0, 1, 2, 3, 7, 6, 5, 4];
      order.forEach((i, n) => after(0.9 + n * 0.17, () => { doors[i].to = 1; led(i, i === HOME ? GREEN : RED, 1); if (i === HOME) { shineTo = 1; hop = time; } }));
      after(2.75, () => box.say('whynotfound pytest', 'Found it', '#ff9dc4', 'It is in folder 7. The computer never looks there.'));
      after(4.1, found);
    }
    if (c === 3) { dark(); connect(PARK, 0.6); light(reason, quick); }
    if (c === 4) { dark(); shut(true); place = HOME; shineTo = 1; box.list(-1); after(quick ? 0 : 0.15, found); }
  }
  function found() {
    connect(HOME); shineTo = 1; dark();
    after(0.95, () => { led(HOME, GREEN, 1); hop = time; box.say('pytest', 'It works', GREEN, 'From now on'); });
  }
  /** Runs along the lamps and stops at the reason that fits. */
  function light(next, quick) {
    reason = next; if (chapter !== 3) return;
    tasks = []; box.lamps.forEach((l) => l.set(null, 0)); box.list(-1);
    const end = () => { box.lamps.forEach((l, i) => l.set(i === reason.index ? '#fff' : null, i === reason.index ? 1 : 0)); box.list(reason.index); box.say(reason.error, 'Found why', '#ff9dc4', ALL[reason.index]); };
    if (quick) { after(0, end); return; }
    box.say(reason.error, 'Checking', '#fff', '26 possible reasons');
    const from = T_ < 2.8 ? 0.9 : 0.15;
    ALL.forEach((_, i) => { after(from + i * 0.042, () => box.lamps[i].set('#ff5fa2', 0.8)); after(from + i * 0.042 + 0.13, () => box.lamps[i].set(null, 0)); });
    after(from + 26 * 0.042 + 0.25, end);
  }

  function resize(w, h, ratio, tops) { width = w; height = h; list = views(w, h, FOV, tops); stage.size(w, h, ratio); shape = ''; }

  // ---- Camera ----
  const eye = new T.Vector3(), aim = new T.Vector3();
  function look(t) {
    const [i, j, k] = between(t), a = list[i], b = list[j], v = {};
    for (const key of Object.keys(a)) v[key] = lerp(a[key], b[key], k);
    v.d += Math.sin(k * Math.PI) * 2.6;
    const rest = t - Math.round(t), az = degToRad(v.az + lean.x * 3 - rest * 8), el = degToRad(clamp(v.el - lean.y * 1.6 + rest * 2, 1, 80));
    aim.set(v.x, v.y, v.z);
    eye.set(Math.sin(az) * Math.cos(el), Math.sin(el), Math.cos(az) * Math.cos(el)).multiplyScalar(v.d).add(aim);
    camera.position.copy(eye); camera.lookAt(aim);
    camera.setViewOffset(width, height, -v.sx * width, -v.sy * height, width, height);
  }

  const gel = new T.Color(), tone = new T.Color();
  let quiet = false, busyNow = true, nudge = 0;
  function draw(dt, blind = false) {
    time += dt;
    T_ += (goal - T_) * (1 - Math.exp(-dt * 9)); if (Math.abs(goal - T_) < 0.0004) T_ = goal;
    const follow = 1 - Math.exp(-dt * 3.5); lean.x += (lean.tx - lean.x) * follow; lean.y += (lean.ty - lean.y) * follow;
    const here = clamp(Math.round(T_), 0, END);
    if (here !== chapter) enter(here, Math.abs(goal - T_) > 1.2);
    for (const task of tasks.filter(([when]) => when <= time)) { const n = tasks.indexOf(task); if (n < 0) continue; tasks.splice(n, 1); task[1](); }

    const flip = at('flip', T_), day = at('day', T_);
    let moving = false;
    box.turn.rotation.x = flip * Math.PI;
    doors.forEach((d, i) => { if (d.k !== d.to) { d.k += clamp(d.to - d.k, -dt / 0.34, dt / 0.34); moving = true; } box.door(i, ss(d.k, 0, 1)); });
    const j = (time - hop) / 0.55; if (j < 1) moving = true;
    box.put(place, j < 1 ? Math.sin(j * Math.PI) * 0.26 : 0);
    if (shine !== shineTo) { shine += clamp(shineTo - shine, -dt / 0.4, dt / 0.4); moving = true; } box.shine(shine);
    // The plug comes out, flies to the next socket and goes in.
    const k = clamp((time - plug.t0) / plug.long, 0, 1), out = Math.sin(Math.min(1, k) * Math.PI) ** 0.7 * 1.5;
    plugNow.lerpVectors(plug.from, plug.to, ss(k, 0.16, 0.84)); if (k < 1) moving = true;
    const nod = chapter === 1 && !game.over && !game.tries.length ? Math.max(0, Math.sin(time * 2.2)) ** 6 * 0.28 : 0; // "move me"
    if (chapter === 1 && !game.over && !game.tries.length) nudge = 1; else nudge = 0;
    box.hang(plugNow, (k < 1 ? out : 0) + nod);
    const u = box.cable.uniforms, joined = chapter !== 3 && plug.at === place && k === 1 && shine > 0.9;
    const base = joined ? 0.5 : 0.22; if (Math.abs(u.uBase.value - base) > 0.002) { u.uBase.value += (base - u.uBase.value) * (1 - Math.exp(-dt * 8)); moving = true; }

    const [a, b, m] = between(T_), dip = 1 - 0.55 * Math.sin(m * Math.PI) ** 2 * (b === END ? 0.4 : 1);
    gel.copy(GEL[a]).lerp(GEL[b], ss(m, 0.3, 0.7)).multiplyScalar(dip);
    stage.roomU.uGel.value.copy(gel); stage.daylight(day); stage.roomU.uGlow.value = 1;
    lamps.rim.color.copy(tone.copy(gel).lerp(DAY, 0.18)).lerp(DAY, day); lamps.back.color.copy(lamps.rim.color);
    lamps.key.intensity = lerp(2300, 3200, day); lamps.rim.intensity = lerp(3900, 900, day); lamps.back.intensity = lerp(1500, 500, day);
    lamps.sky.intensity = day * 1.5; stage.scene.environmentIntensity = lerp(0.42, 0.9, day);
    stage.floor.material.opacity = lerp(0.36, 0.16, day); box.under.material.opacity = lerp(0.6, 0.2, day);
    look(T_);
    const now = flip.toFixed(3); if (now !== shape || moving || nod > 0.001) { shape = now; stage.renderer.shadowMap.needsUpdate = true; }
    busyNow = Boolean(moving || nudge || tasks.length || T_ !== goal || Math.abs(lean.tx - lean.x) > 0.002 || Math.abs(lean.ty - lean.y) > 0.002);
    if (blind) return;
    stage.render();
    if (!quiet) onFrame({ t: T_, day });
  }

  /** Draws every part once, unseen, so that nothing has to be prepared while the page moves. */
  async function warm(pause) {
    const back = [T_, goal]; quiet = true;
    for (const t of [0, 1, 2, 2.6, 3, 3.4, 4]) { T_ = goal = t; draw(0); await pause(); }
    [T_, goal] = back; quiet = false; chapter = -1; round(true);
    plug.t0 = -9; plug.at = WRONG; plug.from = box.socket(WRONG); plug.to = box.socket(WRONG); doors.forEach((d) => { d.k = d.to = 1; });
  }

  const ray = new T.Raycaster(), spot = new T.Vector2();
  function folder(px, py) {
    spot.set((px / width) * 2 - 1, 1 - (py / height) * 2); ray.setFromCamera(spot, camera);
    return ray.intersectObjects(box.touch)[0]?.object.userData.bay ?? -1;
  }

  return {
    resize, draw, warm, stage, folder, step: (dt) => draw(dt, true),
    go(t, now = false) { goal = t; if (now) T_ = t; },
    lean(x, y) { lean.tx = x; lean.ty = y; },
    /** Plug the cable into a folder. Says whether the program was there. */
    look(i) {
      if (game.over) return true;
      if (!game.tries.includes(i)) game.tries.push(i);
      connect(i, 0.8); tasks = []; place = game.place;
      after(0.8, () => { doors[i].to = 1; led(i, i === game.place ? GREEN : RED, 1); if (i === game.place) { shineTo = 1; hop = time + 0.2; } box.say('pytest', i === game.place ? 'It works' : 'Not found', i === game.place ? GREEN : RED, i === game.place ? `Found in folder ${i + 1}` : `Looked in ${game.tries.length} of 8 folders`); });
      if (i === game.place) game.over = true;
      return game.over;
    },
    again() { round(); tasks = []; showGame(); },
    light, get game() { return game; },
    get t() { return T_; }, get goal() { return goal; }, get busy() { return busyNow; }, wake() { busyNow = true; }, get chapter() { return chapter; },
  };
}
