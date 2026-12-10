// Helpers for playing missions by script, on top of the harness. The view is 900 × 600 px.
const H = require('./harness'); const { sim, run, els } = H;
const W = 900, Hh = 600;
H.S = () => 276 / H.extent;                                      // pixels per AU for a mission whose view spans `extent`
H.start = (id, extent) => { sim.startMission(id); H.extent = extent; };
// Drag from a point (AU from the view centre) in direction (ux, uy), at k times the local circular speed.
H.launch = (rx, ry, ux, uy, k) => {
  const S = H.S(), sx = W / 2 + rx * S, sy = Hh / 2 - ry * S, len = 90 * k, n = Math.hypot(ux, uy), c = els.c;
  c.fire('pointerdown', { clientX: sx, clientY: sy, pointerId: 1 });
  c.fire('pointermove', { clientX: sx - ux / n * len, clientY: sy + uy / n * len, pointerId: 1 });
  c.fire('pointerup', { pointerId: 1 });
};
H.rate = v => els.rate.fire('change', { target: { value: v } });
H.keep = () => { if (!els.veil.hidden) els['r-keep'].fire('click'); };   // close a result card and keep playing
H.status = () => `${sim.ms.got} stars | ${sim.ms.text}`;
H.play = (frames, every) => { for (let i = 0; i < frames; i++) { run(1); H.keep(); if (every && i % every === 0) console.log('   ', H.status()); } };
module.exports = H;
