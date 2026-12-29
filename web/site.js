// The moving parts of the WhyNotFound website. No libraries.
// WhyNotFound, by Harikant Sharma: https://github.com/Harikantsharmag/whynotfound
import { firstGuess } from './finder.js?v=1';

const $ = (selector, from = document) => from.querySelector(selector);
const $$ = (selector, from = document) => [...from.querySelectorAll(selector)];
const still = matchMedia('(prefers-reduced-motion: reduce)');
const wait = (ms) => new Promise((done) => setTimeout(done, still.matches ? 0 : ms));
document.documentElement.classList.add('play');

// ---- Commands: copy them, and switch between computers ----

for (const button of $$('[data-copy]')) {
  button.addEventListener('click', async () => {
    let word = 'Copied';
    try { await navigator.clipboard.writeText(button.dataset.copy); } catch { word = 'Select it'; }
    $('span', button).textContent = word;
    setTimeout(() => { $('span', button).textContent = 'Copy'; }, 1600);
  });
}

function showComputer(os) {
  document.documentElement.dataset.os = os;
  for (const button of $$('[data-os]', $('.os'))) button.setAttribute('aria-pressed', button.dataset.os === os);
}
if ($('.os')) {
  showComputer(/Windows/.test(navigator.userAgent) ? 'win' : 'unix');
  $('.os').addEventListener('click', (event) => event.target.dataset.os && showComputer(event.target.dataset.os));
}

if ($('.hero')) { hall(); board(); numbers(); story(); doors(); demo(); }

// ---- The baggage hall: suitcases go round on the belts ----

function hall() {
  const hero = $('.hero'), button = $('.stopbtn'), size = Number($('.hall').dataset.u);
  const W = 6.6, D = 2.7, straight = W - D, r = (D - 0.86) / 2, turn = Math.PI * r, lap = 2 * (straight + turn);

  // The middle of a bag after travelling u along the belt. The same sum as on_belt() in art.py.
  function place(u) {
    u %= lap;
    if (u < straight) return [D / 2 + u, D / 2 - r];
    if (u < straight + turn) {
      const a = -Math.PI / 2 + (u - straight) / r;
      return [W - D / 2 + r * Math.cos(a), D / 2 + r * Math.sin(a)];
    }
    if (u < 2 * straight + turn) return [W - D / 2 - (u - straight - turn), D / 2 + r];
    const a = Math.PI / 2 + (u - 2 * straight - turn) / r;
    return [D / 2 + r * Math.cos(a), D / 2 + r * Math.sin(a)];
  }

  const belts = $$('.belt').map((belt) => ({
    far: $('.far', belt), near: $('.near', belt),
    bags: $$('.bag', belt).map((node) => ({ node, u: Number(node.dataset.u) })),
  })).filter((belt) => belt.bags.length);
  let visible = true, stopped = still.matches, last = 0, frame = 0;

  function move(now) {
    const step = Math.min(now - last, 60) / 1000 * 0.62; last = now;
    for (const { far, near, bags } of belts) {
      for (const bag of bags) {
        bag.u = (bag.u + step) % lap;
        const [x, y] = place(bag.u); bag.y = y;
        bag.node.setAttribute('transform', `translate(${((x - y) * size * 0.866).toFixed(2)} ${((x + y) * size * 0.5).toFixed(2)})`);
      }
      // Bags on the far side are drawn before the signpost, and bags on the near side after it.
      const order = [...bags].sort((a, b) => a.y - b.y);
      const want = order.map((bag) => (bag.y < D / 2 ? 'f' : 'n') + bags.indexOf(bag)).join();
      if (far.dataset.order !== want) {
        far.dataset.order = want;
        for (const bag of order) (bag.y < D / 2 ? far : near).append(bag.node);
      }
    }
    frame = requestAnimationFrame(move);
  }
  function update() {
    cancelAnimationFrame(frame);
    hero.classList.toggle('stopped', stopped);
    button.textContent = stopped ? 'Start the belts' : 'Stop the belts';
    button.setAttribute('aria-pressed', stopped);
    if (!stopped && visible) { last = performance.now(); frame = requestAnimationFrame(move); }
  }
  button.addEventListener('click', () => { stopped = !stopped; update(); });
  still.addEventListener('change', () => { stopped = still.matches; update(); });
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update(); }).observe(hero);
}

// ---- Boards with letters that flip ----

const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';

function flip(tiles, text, gap = 28) {
  tiles.forEach((tile, i) => {
    const letter = text[i] && text[i] !== ' ' ? text[i] : '';
    if (tile.textContent === letter) return;
    if (still.matches) { tile.textContent = letter; return; }
    const turns = 2 + (i % 3);
    for (let n = 0; n <= turns; n++) {
      setTimeout(() => {
        tile.textContent = n === turns ? letter : LETTERS[Math.floor(Math.random() * LETTERS.length)];
        tile.animate([{ transform: 'rotateX(-80deg)' }, { transform: 'none' }], { duration: 85, easing: 'ease-out' });
      }, i * gap + n * 90);
    }
  });
}

function board() {
  const rows = $$('.board tr').slice(1).map((row) => $$('td', row).map((cell) => $$('.flap', cell)));
  const flights = [
    [['git', 1, 1], ['pytest', 2, 4], ['npm', 3, 3]],
    [['node', 3, 3], ['git', 1, 1], ['black', 2, 4]],
    [['jupyter', 1, 4], ['curl', 1, 1], ['ffmpeg', 3, 3]],
    [['docker', 2, 2], ['pipenv', 3, 4], ['ssh', 1, 1]],
  ];
  let turn = 0;
  setInterval(() => {
    if (still.matches || document.hidden || $('.hero').classList.contains('stopped') || scrollY > innerHeight) return;
    turn = (turn + 1) % flights.length;
    flights[turn].forEach(([name, at, on], i) => {
      setTimeout(() => {
        rows[i][0][0].closest('tr').classList.toggle('hot', at !== on);
        flip(rows[i][0], name.toUpperCase()); flip(rows[i][1], `BELT ${at}`); flip(rows[i][2], `BELT ${on}`);
      }, i * 260);
    });
  }, 6500);
}

function numbers() {
  const sets = $$('.num .flaps').map((box) => ({ box, tiles: $$('.flap', box) }));
  for (const set of sets) set.text = set.tiles.map((tile) => tile.textContent || ' ').join('');
  if (still.matches) return;
  const watch = new IntersectionObserver((entries) => entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    const { tiles, text } = sets.find((set) => set.box === entry.target);
    watch.unobserve(entry.target);
    tiles.forEach((tile) => { tile.textContent = ''; });
    flip(tiles, text, 55);
  }), { threshold: 0.6 });
  sets.forEach((set) => watch.observe(set.box));
}

// ---- The story: the suitcase rides down the page with you ----

function story() {
  const section = $('.story'), art = $('.storyart'), rider = $('.rider'), dog = $('.dog', art);
  const START = 1.2, STOPS = [1.2, 8.9, 13.7, 17.9], END = STOPS[3], size = 74;
  let at = 0, frame = 0;

  function goal() {
    const box = art.getBoundingClientRect(), scale = box.width / 1440;
    const top = 300 + (START + 0.85) * size / 2 - 60; // where the suitcase starts, inside the drawing
    const along = ((innerHeight * 0.42 - box.top) / scale - top) / (size / 2);
    return Math.max(0, Math.min(END - START, along));
  }
  function move() {
    const to = goal();
    at += (to - at) * (still.matches ? 1 : 0.14);
    if (Math.abs(to - at) < 0.003) at = to;
    rider.setAttribute('transform', `translate(${(at * size * 0.866).toFixed(2)} ${(at * size * 0.5).toFixed(2)})`);
    const x = START + at;
    STOPS.forEach((stop, i) => section.classList.toggle(`at${i + 1}`, x > stop - 1.3));
    const arrived = x > END - 0.3;
    if (arrived && !dog.classList.contains('happy') && !still.matches) {
      dog.classList.add('happy');
      $('.hop', dog).animate([{ transform: 'none' }, { transform: 'translateY(-22px)' }, { transform: 'none' },
        { transform: 'translateY(-10px)' }, { transform: 'none' }], { duration: 620, easing: 'ease-in-out' });
    }
    if (!arrived) dog.classList.remove('happy');
    frame = at === to ? 0 : requestAnimationFrame(move);
  }
  const wake = () => { if (!frame && getComputedStyle(art).display !== 'none') frame = requestAnimationFrame(move); };
  addEventListener('scroll', wake, { passive: true });
  addEventListener('resize', wake);
  at = goal(); wake();

  // On phones each step has its own small picture. Its suitcase slides in once.
  const watch = new IntersectionObserver((entries) => entries.forEach((entry) => {
    if (entry.isIntersecting) { entry.target.classList.add('seen'); watch.unobserve(entry.target); }
  }), { threshold: 0.35 });
  $$('.mini').forEach((picture) => watch.observe(picture));
}

// ---- The two doors: a curtain of rubber strips, like the one on a baggage scanner ----

function doors() {
  const curtain = $('.curtain'), strips = $$('i', curtain);
  let busy = false;
  for (const door of $$('.door')) {
    door.addEventListener('click', async (event) => {
      if (still.matches || event.metaKey || event.ctrlKey || event.shiftKey) return;
      event.preventDefault();
      if (busy) return;
      busy = true;
      const target = document.getElementById(door.hash.slice(1));
      curtain.className = `curtain on ${door.classList.contains('dev') ? 'dark' : ''}`;
      const drop = (from, to, easing) => Promise.all(strips.map((strip, i) => strip.animate(
        [{ transform: `translateY(${from}%)` }, { transform: `translateY(${to}%)` }],
        { duration: 340, delay: Math.abs(i - 5.5) * 26, easing, fill: 'both' }).finished));
      try {
        await drop(-102, 0, 'cubic-bezier(.3,.9,.3,1)');
        history.pushState(null, '', door.hash);
        target.scrollIntoView({ behavior: 'instant' });
        $('h2', target).focus({ preventScroll: true });
        await wait(90);
        await drop(0, 102, 'cubic-bezier(.6,0,.8,.4)');
      } finally { curtain.className = 'curtain'; busy = false; }
    });
  }
}

// ---- The live demo ----

function demo() {
  const demos = JSON.parse($('#demos').textContent), form = $('form.ask'), input = $('#error'), screen = $('#answer');
  const bags = $$('.xb'), beam = $('.beam'), list = $('#checks'), chips = $$('.chips button');
  let run = 0;

  const span = (text, look) => { const node = document.createElement('span'); node.className = look; node.textContent = text; return node; };

  /** The answer as lines, each a list of pieces. The same layout as whynotfound/report.py. */
  function lines(answer) {
    const [sign, look] = { works: ['✓', 'c'], lost: ['✗', 'p'] }[answer.status] || ['?', 'y'];
    const out = [[span(sign, look), ' ', span(answer.name, 'w'), '  ', span(answer.kind, 'g')], [],
      [span(answer.headline, look)], [answer.why]];
    if (answer.places.length) out.push([], ...answer.places.map((p) => [span(p.label, 'g'), `  ${p.path}`]));
    if (answer.step_note) {
      out.push([], [span('Do this:', 'c'), ` ${answer.step_note}${answer.steps.length ? ':' : '.'}`],
        ...answer.steps.map((step) => ['  ', span(step, 'w')]));
    }
    if (answer.prevent) out.push([], [`Next time: ${answer.prevent}`.replace(/^Next time: On your/, 'On your')]);
    return out;
  }

  function showCheck([text, result, state], ready) {
    const item = document.createElement('li');
    item.className = ready ? state : 'wait';
    item.append(document.createElement('i'), span(text, ''));
    const note = document.createElement('em'); note.textContent = ready ? result : ''; item.append(note);
    return item;
  }

  async function find(text) {
    const mine = ++run, wanted = text.trim();
    const known = demos.find((d) => d.error === wanted || d.error.endsWith(`: ${wanted}`));
    chips.forEach((chip) => chip.setAttribute('aria-pressed', known === demos[chip.dataset.demo]));
    const answer = known ? known.answer : firstGuess(wanted);
    const places = known ? known.bags : [['your PATH', 'no'], ['your Pythons', 'no'], ['your project', 'no'], ['your settings', 'no']];
    const checks = known ? known.checks : [['A message I understand', answer.name === 'this message' ? 'no' : 'yes', answer.name === 'this message' ? 'no' : 'yes'],
      ['Your computer', 'only the tool can look', 'no']];

    screen.setAttribute('aria-busy', 'true');
    screen.textContent = '';
    list.replaceChildren(...checks.map((check) => showCheck(check, false)));
    bags.forEach((bag, i) => { $('.xp', bag).textContent = places[i][0]; bag.classList.remove('hit'); bag.classList.add('shut'); });

    if (!still.matches) {
      beam.animate([{ transform: 'none', opacity: 1 }, { transform: 'translateX(766px)', opacity: 1 }], { duration: 1250, easing: 'linear' });
    }
    for (let i = 0; i < 4; i++) {
      await wait(290);
      if (mine !== run) return;
      bags[i].classList.remove('shut');
      if (places[i][1] === 'hit') bags[i].classList.add('hit');
      const ready = Math.ceil((i + 1) / 4 * checks.length);
      checks.forEach((check, n) => { if (n < ready && list.children[n].className === 'wait') list.children[n].replaceWith(showCheck(check, true)); });
    }
    for (const line of lines(answer)) {
      await wait(45);
      if (mine !== run) return;
      if (screen.childNodes.length) screen.append('\n');
      screen.append(...line);
    }
    screen.removeAttribute('aria-busy');
  }

  form.addEventListener('submit', (event) => { event.preventDefault(); if (input.value.trim()) find(input.value); else input.focus(); });
  input.addEventListener('focus', () => input.select());
  chips.forEach((chip) => chip.addEventListener('click', () => {
    input.value = demos[chip.dataset.demo].error;
    find(input.value);
  }));
  // Play the first example once, when somebody reaches it.
  if (!still.matches) {
    const watch = new IntersectionObserver(([entry]) => {
      if (entry.isIntersecting) { watch.disconnect(); if (!run) find(input.value); }
    }, { threshold: 0.5 });
    watch.observe($('.scan'));
  }
}
