// The "Leaving home" mission: searches for the launch whose Jupiter flyby throws the probe out fastest, then flies it.
//   node tools/escape.js 0.6        (argument: start dy, years after 1 January 2000)
const { setup } = require('./launch-windows'); const H = require('../tests/play'); const { sim, run, els, B, f } = H;
const KMS = 4.74047, AU = 1.495978707e8;
function flyEscape(dy, log = console.log) {
  setup('escape', +dy); run(30);
  const E = B('Earth'), S = B('Sun'), J = B('Jupiter'), phi = Math.atan2(E.vy - S.vy, E.vx - S.vx);
  const fate = (th, v) => {                                      // speed left over far from the Sun, from the end of the predicted path
    const st = sim.departFrom(E, Math.cos(phi + th), Math.sin(phi + th), v / KMS), pr = sim.predict(st.x, st.y, st.vx, st.vy, J.id, 0), n = pr.tt.length - 1;
    if (n < 4 || pr.hit) return { vi: -1, d: pr.best ? pr.best.d : 9 };
    const x = pr.pts[2 * n], y = pr.pts[2 * n + 1], x0 = pr.pts[2 * n - 4], y0 = pr.pts[2 * n - 3], dt = pr.tt[n] - pr.tt[n - 2];
    const vx = (x - x0) / dt, vy = (y - y0) / dt, r = Math.hypot(x, y), e2 = vx * vx + vy * vy - 2 * sim.G / r;
    return { vi: e2 > 0 ? Math.sqrt(e2) * KMS : -Math.sqrt(-e2) * KMS, d: pr.best ? pr.best.d : 9, th, v, cost: st.cost };
  };
  let best = { vi: -99 };
  for (const v of [9.0, 9.3, 9.6, 9.85]) for (let th = -40; th <= 40; th += 0.5) { const r = fate(th * Math.PI / 180, v); if (r.vi > best.vi) best = r; }
  for (let s = 0.25 * Math.PI / 180; s > 1e-7; s /= 2) for (const a of [s, -s]) { const r = fate(best.th + a, best.v); if (r.vi > best.vi) best = r; }
  log(`escape from ${els['s-time'].textContent}: predicted leaving speed ${f(best.vi, 3)} km/s, Jupiter pass ${Math.round(best.d * AU).toLocaleString()} km, launch ${best.v} km/s at ${f(best.th * 180 / Math.PI, 4)}°`);
  const ux = Math.cos(phi + best.th), uy = Math.sin(phi + best.th), len = best.v * 14, c = els.c;
  c.fire('pointerdown', { clientX: 450, clientY: 300, pointerId: 1 }); c.fire('pointermove', { clientX: 450 - ux * len, clientY: 300 + uy * len, pointerId: 1 }); c.fire('pointerup', { pointerId: 1 });
  let fr = 0; while (fr < 60 * 240 && sim.ms.got < 3 && els.veil.hidden) { run(30); fr += 30; }
  log(`  result: ${sim.ms.got} stars | ${sim.ms.text}`);
  return { stars: sim.ms.got, text: sim.ms.text };
}
module.exports = { flyEscape };
if (require.main === module) flyEscape(process.argv[2] || 0.6);
