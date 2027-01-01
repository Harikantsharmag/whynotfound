// Everything that is printed on the cabinet: the name, the labels, the screen and the board with the 26 reasons.
import * as T from 'three';
import { COMMANDS, PYTHON, NODE } from './reasons.js';

const FONT = '"Mona Sans Variable", "Mona Sans", system-ui, sans-serif', INK = '#15181c';
let sharpness = 1;
export const setSharpness = (k) => { sharpness = k; };

export function sheet(w, h, ppu, draw) {
  const k = ppu * sharpness, c = document.createElement('canvas');
  c.width = Math.round(w * k); c.height = Math.round(h * k);
  const g = c.getContext('2d'), t = new T.CanvasTexture(c);
  g.scale(k, k);
  t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8;
  const redraw = (...args) => { g.save(); g.clearRect(0, 0, w, h); draw(g, w, h, ...args); g.restore(); t.needsUpdate = true; };
  redraw();
  return { texture: t, redraw };
}

export function write(g, text, x, y, size, { weight = 600, stretch = 'normal', align = 'left', fill = INK, gap = 0, fit = 0 } = {}) {
  g.save(); g.translate(x, y); g.scale(size / 100, size / 100); // sizes on the model are tiny, so text is set at 100 times
  g.font = `${weight} 100px ${FONT}`;
  if ('fontStretch' in g) g.fontStretch = stretch;
  if ('letterSpacing' in g) g.letterSpacing = `${gap}px`;
  g.textAlign = align; g.textBaseline = 'alphabetic'; g.fillStyle = fill;
  if (fit) { const k = Math.min(1, (fit * 100) / size / g.measureText(text).width); g.scale(k, k); }
  g.fillText(text, 0, 0);
  g.restore();
}
const BOLD = { weight: 760, stretch: 'semi-expanded', gap: -1 };

export const name = (g, w, h) => {
  g.fillStyle = '#ff4f98'; g.beginPath(); g.roundRect(0.08, 0.12, 0.13, h - 0.24, 0.05); g.fill();
  write(g, 'WhyNotFound', 0.42, h / 2 + 0.2, 0.58, { weight: 800, stretch: 'semi-expanded', gap: -2, fit: w - 0.5 });
};
export const label = (text, size = 0.36, align = 'left') => (g, w, h) => write(g, text, align === 'left' ? 0.02 : w / 2, h / 2 + size * 0.35, size, { ...BOLD, align, fit: w });
export const carton = (text, pink) => (g, w, h) => write(g, text, w / 2, h / 2 + 0.09, 0.27, { ...BOLD, align: 'center', fill: pink ? '#3a0019' : '#e9edf2', fit: w - 0.1 });

/** The computer: what you typed, what it answered, and a small line under it. */
export function screen(g, w, h, typed = '', answer = '', tone = '#fff', note = '') {
  g.fillStyle = '#05070f'; g.fillRect(0, 0, w, h);
  write(g, '>', 0.36, 0.66, 0.42, { weight: 700, fill: '#ff6aa9' });
  write(g, typed, 0.76, 0.66, 0.42, { weight: 560, fill: '#fff', fit: w - 1.1 });
  write(g, answer, 0.34, 1.6, 0.92, { weight: 760, stretch: 'semi-expanded', gap: -2, fill: tone, fit: w - 0.66 });
  write(g, note, 0.38, 2.14, 0.32, { weight: 560, fill: 'rgba(255,255,255,.84)', fit: w - 0.7 });
}

/** The board on the back. Every reason has a lamp; `on` is the one that is yours. */
export const ROW = 0.568, FIRST = 1.13, COLUMNS = [0.47, 3.36, 6.27, 9.16];
export const lampAt = (i) => {
  const [c, r] = i < 7 ? [0, i] : i < 13 ? [1, i - 7] : i < 21 ? [2, i - 13] : [3, i - 21];
  return [COLUMNS[c], FIRST + r * ROW];
};
export function board(g, w, h, on = -1) {
  const head = (text, c) => write(g, text, COLUMNS[c] - 0.14, 0.66, 0.38, BOLD);
  head('Commands', 0); head('Python', 2); head('Node.js', 3);
  [...COMMANDS, ...PYTHON, ...NODE].forEach((text, i) => {
    const [x, y] = lampAt(i);
    if (i === on) { g.fillStyle = '#ff4f98'; g.beginPath(); g.roundRect(x - 0.27, y - 0.25, 2.86, 0.5, 0.1); g.fill(); }
    write(g, text, x + 0.26, y + 0.095, 0.28, { weight: i === on ? 740 : 600, fill: i === on ? '#2b0013' : INK, fit: 2.45 });
  });
}

export function glow(g, w, h) {
  const r = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
  for (let i = 0; i <= 10; i++) { const k = i / 10; r.addColorStop(k, `rgba(255,255,255,${(Math.exp(-k * k * 5) * (1 - k)).toFixed(4)})`); }
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h); g.fillStyle = r; g.fillRect(0, 0, w, h);
}
export function shade(g, w, h) {
  const r = g.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
  r.addColorStop(0, 'rgba(0,0,0,.9)'); r.addColorStop(0.55, 'rgba(0,0,0,.6)'); r.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = r; g.fillRect(0, 0, w, h);
}
