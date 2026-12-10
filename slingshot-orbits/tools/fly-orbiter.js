// The "Mars orbiter" mission, flown the way a careful player would: aim for a pass a few thousand km above Mars, trim the
// course with small burns, then hold Slow down through the closest point until the orbit is low enough, and wait.
//   node tools/fly-orbiter.js 1.08 6000      (arguments: start dy, aimed closest pass in km from Mars's centre)
const { setup, missFn, bestAt } = require('./launch-windows'); const H = require('../tests/play'); const { sim, run, els, B, f } = H;
const KMS = 4.74047, AU = 1.495978707e8;
function flyOrbiter(dy, aimKm = 6000, log = console.log) {
  const m = setup('marsorbit', +dy), aim = aimKm / AU; run(30);
  const miss = missFn('Mars'); let pick = null;
  for (const v of [3.2, 3.4, 3.7]) { const r = bestAt(miss, v, -70, 70, 4); if (r.d < 0.002 && (!pick || r.cost < pick.cost)) pick = r; }
  if (!pick) { log('  no launch reaches Mars'); return { stars: 0, text: 'no launch reaches Mars' }; }
  // step the aim off the exact hit until the pass is at the wanted height
  let lo = pick.th, hi = pick.th + 1e-5; while (miss(hi, pick.v).d < aim && hi - pick.th < 0.2) hi = pick.th + (hi - pick.th) * 1.6;
  for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; if (miss(mid, pick.v).d < aim) lo = mid; else hi = mid; }
  const th = (lo + hi) / 2, E = B('Earth'), S = B('Sun'), phi = Math.atan2(E.vy - S.vy, E.vx - S.vx), ux = Math.cos(phi + th), uy = Math.sin(phi + th), len = pick.v * 14, c = els.c;
  log(`orbiter from ${els['s-time'].textContent}: launch ${pick.v} km/s, cost ${pick.cost.toFixed(2)}, aimed pass ${Math.round(miss(th, pick.v).d * AU).toLocaleString()} km`);
  c.fire('pointerdown', { clientX: 450, clientY: 300, pointerId: 1 }); c.fire('pointermove', { clientX: 450 - ux * len, clientY: 300 + uy * len, pointerId: 1 }); c.fire('pointerup', { pointerId: 1 });
  const p = sim.bodies.find(b => b.id === sim.probeId), g = B('Mars'), mu = sim.G * g.m;
  const predMiss = (dvx, dvy) => { const pr = sim.predict(p.x, p.y, p.vx + dvx, p.vy + dvy, p.target, 0); return pr && pr.best && !pr.hit ? pr.best.d : 9; };
  let used = 0;
  const trim = () => {                                           // small burns that bring the predicted pass back to the aimed height
    for (let k = 0; k < 30; k++) {
      const err = d => Math.abs(d - aim), base = err(predMiss(0, 0)); if (base < aim * 0.25) return;
      const par = sim.parentOf(p.x, p.y, p), rvx = p.vx - par.vx, rvy = p.vy - par.vy, s = Math.hypot(rvx, rvy), ux = rvx / s, uy = rvy / s;
      let best = null;
      for (const [kind, ax, ay] of [['pro', ux, uy], ['retro', -ux, -uy], ['left', -uy, ux], ['right', uy, -ux]])
        for (const a of [0.001, 0.002, 0.005, 0.01, 0.02, 0.05]) { const e = err(predMiss(ax * a / KMS, ay * a / KMS)); if (e < base * 0.95 && (!best || e < best.e)) best = { kind, a, e }; }
      if (!best) return; sim.burn(best.kind, best.a); used += best.a;
    }
  };
  let frames = 0, braking = false, peri = 0;
  while (frames < 60 * 60 * 4 && sim.ms.got < 3 && sim.bodies.includes(p)) {
    const rx = p.x - g.x, ry = p.y - g.y, vx = p.vx - g.vx, vy = p.vy - g.vy, r = Math.hypot(rx, ry), el = sim.elements(rx, ry, vx, vy, mu);
    const apo = el.e < 1 ? el.a * (1 + el.e) : Infinity;
    if (r > g.hill) { if (frames % 120 === 0) trim(); }
    else if (!braking && !peri && rx * vx + ry * vy >= 0) { braking = true; peri = el.peri; }      // brake at the closest point, where it costs least
    if (braking && apo > 8500 / AU && p.dv > 0) { sim.userBurn('retro', 0.05); used += 0.05; }     // hold Slow down
    else if (braking && apo <= 8500 / AU) braking = false;
    if (process.env.TRACE && r < g.hill) console.log(`    r ${Math.round(r*AU)} km · v ${(Math.hypot(vx,vy)*KMS).toFixed(2)} · e ${el.e.toFixed(3)} · peri ${Math.round(el.peri*AU)} · apo ${isFinite(apo)?Math.round(apo*AU):'inf'} · dv ${p.dv.toFixed(2)} · brake ${braking} · rate ${(sim.rateNow*365.25*86400).toFixed(0)} s/s`);
    run(1); frames++; H.keep();
  }
  run(60); H.keep();
  log(`  result: ${sim.ms.got} stars | ${sim.ms.text} | closest ${Math.round(peri * AU).toLocaleString()} km, ${used.toFixed(2)} km/s of burns, ${p.dv.toFixed(2)} km/s left, ${Math.round(frames / 60)} s of play`);
  return { stars: sim.ms.got, text: sim.ms.text };
}
module.exports = { flyOrbiter };
if (require.main === module) flyOrbiter(process.argv[2] || 1.08, +(process.argv[3] || 6000));
