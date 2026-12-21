// Runs the game's own script in Node, with a stand-in for the browser (DOM, canvas, timers), so its physics and
// missions can be driven and measured without a browser. Each Node process gets one copy of the game.
//
//   const H = require('./harness');
//   H.load('inner', 'y1');   // load a system and set the speed
//   H.run(600);              // advance 600 frames of 1/60 s each
//   H.B('Earth')             // find a body by name
//   H.sim                    // window.__sim, the test hook the page exposes
const fs = require('fs'), path = require('path');
const SRC = process.env.SLINGSHOT_SRC || path.join(__dirname, '..', 'src', 'slingshot-orbits.html');
const html = fs.readFileSync(SRC, 'utf8');
const js = html.match(/<script>([\s\S]*)<\/script>/)[1];

// Seeded random numbers, so a run is repeatable. Change SEED to try other asteroid belts, impacts and so on.
let seed = (+process.env.SEED || 1) >>> 0;
Math.random = () => { seed = (seed + 0x6D2B79F5) >>> 0; let t = seed; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

const noop = () => {};
const ctx = new Proxy({ measureText: s => ({ width: String(s).length * 7 }) }, {
  get: (t, k) => k in t ? t[k] : (k.startsWith('create') ? () => ({ addColorStop: noop }) : noop),
  set: (t, k, v) => { t[k] = v; return true; }
});
const els = {};
function mk(id) {
  const L = {};
  const e = { id, L, hidden: false, textContent: '', innerHTML: '', value: '', checked: false, disabled: false, className: '', dataset: {}, children: [], attrs: {}, style: {}, offsetWidth: 0,
    addEventListener: (n, f) => { (L[n] = L[n] || []).push(f); }, setAttribute(k, v) { this.attrs[k] = v; }, getContext: () => ctx, appendChild(c) { this.children.push(c); }, select: noop,
    getBoundingClientRect: () => ({ left: 0, top: 0, width: 900, height: 600 }), setPointerCapture: noop, closest() { return this; },
    // fire(name, eventFields): call this element's listeners, the way a click or change would
    fire(n, ev) { (L[n] || []).forEach(f => f(Object.assign({ currentTarget: e, target: e, preventDefault: noop, detail: 1, pointerId: 1 }, ev || {}))); } };
  return e;
}
const el = id => els[id] || (els[id] = mk(id));
global.document = { getElementById: el, createElement: () => mk('x') };
global.window = { devicePixelRatio: 1, addEventListener: noop };
global.ResizeObserver = class { observe() {} };
global.localStorage = { getItem: () => null, setItem: noop };
let raf = null; global.requestAnimationFrame = f => { raf = f; };
let now = 0; global.performance = { now: () => now };

eval(js);

const sim = window.__sim;
if (els['ms-close']) els['ms-close'].fire('click');          // dismiss the first-visit mission list

const run = n => { for (let i = 0; i < n; i++) { now += 16.7; raf(now); } };
const B = n => sim.bodies.find(b => b.name === n);
const el2 = (b, p) => sim.elements(b.x - p.x, b.y - p.y, b.vx - p.vx, b.vy - p.vy, sim.G * (b.m + p.m));   // orbit of b around p
const load = (k, rate) => { els.setup.fire('change', { target: { value: k } }); if (rate) els.rate.fire('change', { target: { value: rate } }); };
const set = (id, v) => els[id].fire('change', { target: { value: v, checked: v } });   // an Options control
const f = (v, d = 5) => +v.toPrecision(d);
const strip = s => s.replace(/<\/?b>/g, '');
module.exports = { sim, run, B, el2, load, set, f, strip, els, AU: 1.495978707e8, KMS: 4.74047, RE: 4.2635e-5, ME: 3.00349e-6 };
