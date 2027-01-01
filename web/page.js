// The parts of the page that also work without 3D: copy buttons, example errors, and the demo for your own error.
// WhyNotFound, by Harikant Sharma: https://github.com/Harikantsharmag/whynotfound
import { firstGuess } from './finder.js?v=1';

const root = document.documentElement, $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];

for (const button of $$('[data-copy]')) {
  button.addEventListener('click', async () => {
    let word = 'Copied';
    try { await navigator.clipboard.writeText(button.dataset.copy); } catch { word = 'Select it'; }
    button.textContent = word;
    setTimeout(() => { button.textContent = 'Copy'; }, 1600);
  });
}

const os = $$('[data-os]');
function computer(name) { root.dataset.os = name; os.forEach((b) => b.setAttribute('aria-pressed', b.dataset.os === name)); }
computer(/Windows/.test(navigator.userAgent) ? 'win' : 'unix');
os.forEach((b) => b.addEventListener('click', () => computer(b.dataset.os)));

if ($('#demos')) {
  const demos = JSON.parse($('#demos').textContent), screen = $('#answer'), input = $('#error'), chips = $$('.chips button');
  const piece = (text, look) => { const node = document.createElement('span'); node.className = look; node.textContent = text; return node; };

  // ---- One of the 26 reasons ----
  const examples = $$('.examples button'), answer = $('.answer');
  examples.forEach((button) => button.addEventListener('click', () => {
    const { error, reason, answer: a } = demos[button.dataset.demo];
    examples.forEach((b) => b.setAttribute('aria-pressed', b === button));
    const title = document.createElement('b'); title.textContent = a.headline;
    answer.replaceChildren(title, a.why.match(/^.+?[.](?: [A-Z"].+?[.](?= |$))?/)[0]); // two sentences are enough here
    window.reason = { index: reason, error: error.replace(/^(zsh|Error|ModuleNotFoundError|Module not found: Error): /, '') };
    document.dispatchEvent(new CustomEvent('reason', { detail: window.reason }));
  }));

  // ---- Your own error. The same layout as whynotfound/report.py ----
  function lines(a) {
    const [sign, look] = { works: ['✓', 'c'], lost: ['✗', 'p'] }[a.status] || ['?', 'y'];
    const out = [[piece(sign, look), ' ', piece(a.name, 'w'), '  ', piece(a.kind, 'g')], [], [piece(a.headline, look)], [a.why]];
    if (a.places.length) out.push([], ...a.places.map((p) => [piece(p.label, 'g'), `  ${p.path}`]));
    if (a.step_note) out.push([], [piece('Do this:', 'c'), ` ${a.step_note}${a.steps.length ? ':' : '.'}`], ...a.steps.map((step) => ['  ', piece(step, 'w')]));
    if (a.prevent) out.push([], [`Next time: ${a.prevent}`.replace(/^Next time: On your/, 'On your')]);
    return out;
  }
  function find(text) {
    const wanted = text.trim(), known = demos.find((d) => d.error === wanted || d.error.endsWith(`: ${wanted}`));
    chips.forEach((chip) => chip.setAttribute('aria-pressed', known === demos[chip.dataset.demo]));
    screen.replaceChildren(...lines(known ? known.answer : firstGuess(wanted)).flatMap((line, i) => (i ? ['\n', ...line] : line)));
  }
  $('.ask').addEventListener('submit', (e) => { e.preventDefault(); if (input.value.trim()) find(input.value); else input.focus(); });
  input.addEventListener('focus', () => input.select());
  chips.forEach((chip) => chip.addEventListener('click', () => { input.value = demos[chip.dataset.demo].error; find(input.value); }));
}
