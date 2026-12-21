// Flies a probe mission the way a careful player would: picks the cheapest launch that reaches the target, aims a little
// off the exact hit, then taps the burn buttons to correct the course as the prediction updates.
//
//   node tools/fly-mission.js mars 1.08 -70 70 4 3.2 3.7 4.3
//   arguments: mission-id start-dy min-angle max-angle angle-step speed... (km/s)
const { setup, missFn, bestAt } = require('./launch-windows'); const H = require('../tests/play'); const { sim, run, els, B, f } = H;
const KMS = 4.74047, AU = 1.495978707e8;
function flyMission(id, dy, lo, hi, step, vs, log = console.log) {
  const m = setup(id, +dy), target = m.target, tg = B(target), close = m.close ? m.close(tg) : 20 * tg.R;
  run(30);
  log(`${id}: start ${els['s-time'].textContent}, fuel ${m.budget || 6.5} km/s, need a pass under ${Math.round(close * AU).toLocaleString()} km`);
  const miss = missFn(target); let pick = null;
  for (const v of vs.map(Number)) {
    const r = bestAt(miss, v, +lo, +hi, +step);
    log(`  aim ${v} km/s: ${Math.round(r.d * AU).toLocaleString()} km at ${f(r.th * 180 / Math.PI, 4)}°, cost ${r.cost.toFixed(2)}`);
    if (r.d < close && (!pick || r.cost < pick.cost)) pick = r;
  }
  if (!pick) { log('  no launch reaches the target'); return { stars: 0, text: 'no launch reaches the target' }; }
  let th = pick.th, dth = 1e-5;                                  // a player lands near the target, not dead on it
  for (let i = 0; i < 60; i++) { const r = miss(th + dth, pick.v); if (r.d > close / 3) break; th += dth; dth *= 1.4; }
  const E = B('Earth'), S = B('Sun'), phi = Math.atan2(E.vy - S.vy, E.vx - S.vx), ux = Math.cos(phi + th), uy = Math.sin(phi + th), len = pick.v * 14, c = els.c;
  c.fire('pointerdown', { clientX: 450, clientY: 300, pointerId: 1 }); c.fire('pointermove', { clientX: 450 - ux * len, clientY: 300 + uy * len, pointerId: 1 }); c.fire('pointerup', { pointerId: 1 });
  const p = sim.bodies.find(b => b.id === sim.probeId);
  log(`  launched: ${els.hint.textContent}`);
  const predMiss = (dvx, dvy) => { const pr = sim.predict(p.x, p.y, p.vx + dvx, p.vy + dvy, p.target, 0); return pr && pr.best ? pr.best.d : 9; };
  let burns = 0, used = 0;
  const correct = () => {
    for (let k = 0; k < 40; k++) {
      const base = predMiss(0, 0); if (base < close / 2) return;
      const par = sim.parentOf(p.x, p.y, p), rvx = p.vx - par.vx, rvy = p.vy - par.vy, s = Math.hypot(rvx, rvy), ux = rvx / s, uy = rvy / s;
      let best = null;
      for (const [kind, ax, ay] of [['pro', ux, uy], ['retro', -ux, -uy], ['left', -uy, ux], ['right', uy, -ux]])
        for (const a of [0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2]) { if (a > p.dv) continue; const d = predMiss(ax * a / KMS, ay * a / KMS); if (d < base * 0.97 && (!best || d < best.d)) best = { kind, a, d }; }
      if (!best) return; sim.burn(best.kind, best.a); burns++; used += best.a;
    }
  };
  let frames = 0;
  while (frames < 60 * 60 * 6 && sim.ms.got !== 3) {
    run(20); frames += 20; H.keep();
    if (!sim.bodies.includes(p) || p.done) break;
    if (frames % 300 === 0) correct();
  }
  run(60); H.keep();
  log(`  result: ${sim.ms.got} stars | ${sim.ms.text} | ${burns} correction burns using ${used.toFixed(3)} km/s, ${Math.round(frames / 60)} s of play`);
  return { stars: sim.ms.got, text: sim.ms.text };
}
module.exports = { flyMission };
if (require.main === module) {
  const [id, dy, lo, hi, step, ...vs] = process.argv.slice(2);
  if (!vs.length) { console.log('usage: node tools/fly-mission.js mission dy angleMin angleMax angleStep speed...'); process.exit(1); }
  flyMission(id, dy, lo, hi, step, vs);
}
