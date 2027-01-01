// WhyNotFound's website: connects the page to the cabinet with the pink cable.
import { createScene } from './scene.js';
import { END } from './story.js';

const root = document.documentElement, $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
if (root.classList.contains('live')) start().catch((error) => { console.error(error); still(); });

/** Fall back to the pictures. */
function still() { root.classList.remove('live', 'loading', 'day', 'past', 'pointing'); }

async function start() {
  const canvas = $('.stage canvas'), holder = $('.stage'), parts = $$('.part'), copies = parts.map((p) => $('.copy', p)), menu = $$('.steps a');
  const phone = matchMedia('(max-width: 820px), (pointer: coarse)').matches, pin = new URLSearchParams(location.search).has('pin');
  const level = { shadow: phone ? 1024 : 2048, sharp: phone ? 0.7 : 1 };
  let ratio = Math.min(devicePixelRatio || 1, 1.5), paused = false, last = 0, map = [], recent = [], day = false, visible = true, seenT = -1, seenGoal = -1;

  const scene = await createScene(canvas, { level, onFrame: frame });
  let sized = '';
  const size = () => {
    const w = holder.clientWidth, h = holder.clientHeight;
    const tops = copies.map((c, i) => ($('.hold', parts[i]).offsetHeight - c.offsetHeight) / h), now = [w, h, ratio, ...tops].join();
    if (now !== sized) { sized = now; scene.resize(w, h, ratio, tops); }
    measure(); scene.wake();
  };

  // ---- Where the page is, turned into where the story is ----
  function measure() {
    const vh = innerHeight;
    map = [];
    parts.forEach((p, i) => {
      const top = p.offsetTop, end = top + p.offsetHeight - $('.hold', p).offsetHeight;
      map.push([i ? top : 0, i ? i - 0.14 : 0], [i === END ? top + vh * 0.3 : end, i === 0 ? 0.1 : i === END ? END : i + 0.16]);
    });
    follow();
  }
  function follow(now = false) {
    const y = scrollY;
    let t = map[map.length - 1][1];
    for (let i = 1; i < map.length; i++) if (y < map[i][0]) { const [a, p] = map[i - 1], [b, q] = map[i]; t = p + ((q - p) * (y - a)) / Math.max(1, b - a); break; }
    scene.go(Math.max(0, t), now);
    root.classList.toggle('past', y > $('.deep').offsetTop - innerHeight * 0.55);
    visible = root.classList.contains('live') && y < $('.deep').offsetTop;
  }

  function frame({ t }) {
    if (Math.abs(t - seenT) < 0.0005 && scene.goal === seenGoal) return;
    seenT = t; seenGoal = scene.goal;
    copies.forEach((c, i) => {
      const far = Math.max(Math.abs(t - i), Math.abs(seenGoal - i)) - (i === 0 ? 0.1 : 0.17), show = Math.max(0, Math.min(1, 1 - far / 0.25));
      c.style.setProperty('--show', i === END && t > END - 0.2 ? 1 : show.toFixed(3));
      c.classList.toggle('away', show < 0.35);
    });
    const here = Math.round(t);
    menu.forEach((a) => (Number(a.dataset.at) === here ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current')));
    if (day !== t > END - 0.07) { day = !day; root.classList.toggle('day', day); }
  }

  // ---- The visitor's turn ----
  const say = $('#say'), show = $('#show'), again = $('#again'), folders = $$('.folders button');
  function told() {
    const { tries, over, place } = scene.game, n = tries.length;
    say.textContent = over ? (n === 1 ? 'Found on the first try. That was luck.' : `Found, after ${n} tries. A real computer has far more places to look.`)
      : n ? `Not in folder ${tries[n - 1] + 1}. Nothing is broken, it’s just not there. Try another one.` : 'The pink box is the program you installed. It’s behind one of these doors. Tap a folder to plug the cable in there.';
    folders.forEach((b, i) => { b.disabled = over; b.classList.toggle('no', tries.includes(i) && i !== place); b.classList.toggle('yes', over && i === place); });
    show.hidden = over; again.hidden = !over;
  }
  function plugIn(i) { if (scene.game.over || i < 0) return; scene.look(i); scene.wake(); told(); }
  folders.forEach((b, i) => b.addEventListener('click', () => { plugIn(i); if (scene.game.over) again.focus({ preventScroll: true }); }));
  show.addEventListener('click', () => { plugIn(scene.game.place); again.focus({ preventScroll: true }); });
  again.addEventListener('click', () => { scene.again(); scene.wake(); told(); folders[0].focus({ preventScroll: true }); });

  // ---- One of the 26 reasons: page.js says which example was picked ----
  document.addEventListener('reason', (e) => { scene.light(e.detail); scene.wake(); });
  if (window.reason) scene.light(window.reason);

  // ---- The mouse ----
  const free = (e) => !e.target.closest?.('a, button, .copy *') && scene.chapter === 1 && Math.abs(scene.t - 1) < 0.3 && !scene.game.over;
  addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch') return;
    if (!paused) { scene.lean((e.clientX / innerWidth) * 2 - 1, (e.clientY / innerHeight) * 2 - 1); scene.wake(); }
    root.classList.toggle('pointing', free(e) && scene.folder(e.clientX, e.clientY) >= 0);
  }, { passive: true });
  addEventListener('click', (e) => { if (free(e)) plugIn(scene.folder(e.clientX, e.clientY)); });

  // ---- The loop: it only draws when something moves ----
  let lastWake = 0;
  function loop(now) {
    requestAnimationFrame(loop);
    if (!visible || document.hidden) { last = now; return; }
    const dt = Math.min(0.1, (now - last) / 1000);
    if (!scene.busy && scene.t === scene.goal && now - lastWake < 120) return;
    const busy = scene.busy; last = now; lastWake = now;
    if (paused && !busy) return;
    scene.draw(dt);
    if (busy && dt < 0.09 && recent.push(dt) === 41) { recent.sort((a, b) => a - b); pace(recent[20]); recent.length = 0; }
  }
  // ---- Speed: a slower graphics card gets fewer dots, so movement stays smooth ----
  const pixel = new Uint8Array(4), gl = scene.stage.renderer.getContext();
  function timed(n) {
    const wait = () => gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    scene.draw(0); wait();
    const from = performance.now();
    for (let i = 0; i < n; i++) { scene.draw(0); wait(); }
    return (performance.now() - from) / n;
  }
  function choose() { for (const next of [1.25, 1, 0.8]) { if (timed(4) < 40 || ratio <= next) return; ratio = next; size(); } }
  let before = 1, done = false;
  function pace(usual) {
    if (usual < 0.02 || done) return;
    if (usual > before * 0.93 && usual < 0.05) { done = true; return; } // some screens only show 30 pictures a second
    if (ratio <= 0.62) { done = true; return; }
    before = usual; ratio = Math.max(0.62, ratio * 0.8); size();
  }

  const motion = $('#motion');
  motion.addEventListener('click', () => { paused = !paused; motion.setAttribute('aria-pressed', paused); motion.textContent = paused ? 'Resume motion' : 'Pause motion'; if (paused) scene.lean(0, 0); });

  told();
  size();
  addEventListener('resize', size);
  addEventListener('scroll', () => { follow(); scene.wake(); }, { passive: true });
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); still(); });
  follow(true);
  await scene.stage.renderer.compileAsync(scene.stage.scene, scene.stage.camera).catch(() => {});
  let step = 0;
  await scene.warm(() => (++step % 3 ? null : new Promise((next) => setTimeout(next))));
  if (!pin) choose();
  follow(true); scene.draw(0);
  root.classList.remove('loading');
  if (pin) { window.scene = scene; return; } // for checking the page picture by picture
  last = performance.now();
  requestAnimationFrame(loop);
}
