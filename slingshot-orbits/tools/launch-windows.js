// Launch-window search for probe missions.
// For each start date, finds the aim (angle from Earth's direction of travel) that gives the closest predicted pass of the target,
// at each of the given departure speeds, and marks it OK when the pass is under CLOSE (in AU).
//
//   CLOSE=0.000453 node tools/launch-windows.js mars Mars 1.0 1.4 0.1 -70 70 4 3.2 3.7 4.3
//   arguments: mission-id target-name first-dy last-dy dy-step min-angle max-angle angle-step speed... (km/s)
//   dy is years after 1 January 2000; a mission's own start date is its `dy` in the MISSIONS list.
const H = require('../tests/play'); const { sim, B, f } = H; const KMS = 4.74047, AU = 1.495978707e8;
function setup(id, dy) { const m = sim.MISSIONS.find(x => x.id === id); m.dy = dy; sim.startMission(id); return m; }
function missFn(targetName) {
  const E = B('Earth'), S = B('Sun'), tg = B(targetName), phi = Math.atan2(E.vy - S.vy, E.vx - S.vx);
  return (th, v) => {
    const st = sim.departFrom(E, Math.cos(phi + th), Math.sin(phi + th), v / KMS), pr = sim.predict(st.x, st.y, st.vx, st.vy, tg.id, 0);
    return { d: pr.best ? pr.best.d : 9, tau: pr.best ? pr.best.tau : 0, cost: st.cost, v: st.vinf, th };
  };
}
function bestAt(miss, v, lo, hi, step) {
  let b = { d: 9 };
  for (let th = lo; th <= hi; th += step) { const r = miss(th * Math.PI / 180, v); if (r.d < b.d) b = r; }
  for (let s = step / 2 * Math.PI / 180; s > 1e-7; s /= 2) for (const a of [s, -s]) { const r = miss(b.th + a, v); if (r.d < b.d) b = r; }
  return b;
}
module.exports = { setup, missFn, bestAt };
if (require.main === module) {
  const [id, target, a, b, st, lo, hi, step, ...vs] = process.argv.slice(2), close = +process.env.CLOSE || 0;
  if (!vs.length) { console.log('usage: CLOSE=<AU> node tools/launch-windows.js mission target dy0 dy1 dyStep angleMin angleMax angleStep speed...'); process.exit(1); }
  for (let dy = +a; dy <= +b + 1e-9; dy += +st) {
    setup(id, dy); const miss = missFn(target), rows = [];
    for (const v of vs.map(Number)) { const r = bestAt(miss, v, +lo, +hi, +step); rows.push(`${v}:${r.d < close ? 'OK' : '--'} ${Math.round(r.d * AU).toLocaleString()}km @${f(r.th * 180 / Math.PI, 3)}° cost ${r.cost.toFixed(2)} ${Math.round(r.tau * 365.25)}d`); }
    console.log('dy %s %s | %s', dy.toFixed(3), new Date(Date.UTC(2000, 0, 1) + dy * 365.25 * 864e5).toISOString().slice(0, 10), rows.join(' | '));
  }
}
