// The test suite. Each check drives the real game script (through tests/harness.js), measures something, and compares it
// with a known value or with what a mission needs. Exits with code 1 if any check fails.
//
//   node tests/check.js            quick checks, about a minute
//   node tests/check.js --full     everything, including relativity, star aging and every mission (several minutes)
//   node tests/check.js mars       only the checks whose name contains "mars"
const H = require('./play'); const { sim, run, B, el2, load, set, f, els, AU, RE, ME } = H;
const { flyMission } = require('../tools/fly-mission'); const { flyEscape } = require('../tools/escape'); const { flyOrbiter } = require('../tools/fly-orbiter');
const args = process.argv.slice(2), full = args.includes('--full'), only = args.filter(a => !a.startsWith('--')).join(' ').toLowerCase();
const quiet = () => {};
const checks = [];
// within(name, value, lo, hi, unit): one measured quantity and the range it must fall in
const within = (name, v, lo, hi, unit = '') => ({ ok: v >= lo && v <= hi, detail: `${name} ${f(v, 5)}${unit} (expected ${lo}–${hi}${unit})` });
const add = (name, slow, fn) => checks.push({ name, slow, fn });
const stars = (need, got, text) => ({ ok: got >= need, detail: `${got} of 3 stars (need ${need}) · ${text}` });

/* ---------- physics ---------- */
add('Earth year and the Moon', false, () => {
  load('inner'); run(900);
  const e = el2(B('Earth'), B('Sun')), m = el2(B('Moon'), B('Earth'));
  return [within('Earth period', e.period * 365.25, 364, 367.5, ' d'), within('Moon period', m.period * 365.25, 26.8, 27.6, ' d'), within('Moon distance', m.a * AU, 377000, 390000, ' km')];
});
add('Energy kept over 10 years of the inner Solar System', false, () => {
  load('inner', 'y1'); const E0 = sim.energy(); run(600);
  return [within('relative energy change', Math.abs(sim.energy() / E0 - 1), 0, 1e-6), within('years simulated', sim.t, 9.5, 10.5)];
});
add('Outer planet periods', false, () => {
  load('outer', 'y10'); run(600);
  return [within('Jupiter period', el2(B('Jupiter'), B('Sun')).period, 11.8, 11.92, ' yr'), within('Neptune period', el2(B('Neptune'), B('Sun')).period, 162, 167, ' yr')];
});
add('Jupiter\'s moons', false, () => {
  load('galilean', 'd1'); run(1800); const J = B('Jupiter'), P = n => el2(B(n), J).period * 365.25;
  return [within('Io', P('Io'), 1.76, 1.78, ' d'), within('Europa', P('Europa'), 3.54, 3.57, ' d'), within('Ganymede', P('Ganymede'), 7.13, 7.18, ' d'), within('Callisto', P('Callisto'), 16.6, 16.8, ' d')];
});
add('Tides push the Moon away', false, () => {
  const moonA = tide => { load('moon', 'y1'); set('o-tide', tide); let acc = 0, n = 0; for (let i = 0; i < 1200; i++) { run(1); if (i >= 1080) { acc += el2(B('Moon'), B('Earth')).a; n++; } } return { a: acc / n * AU, t: sim.t }; };
  const off = moonA('0'), on = moonA('1e6'); set('o-tide', '1');
  return [within('Moon recession at real strength', (on.a - off.a) / on.t / 1e6 * 1e5, 3, 5, ' cm/yr')];
});
add('Two neutron stars spiral in and merge', false, () => {
  load('neutron'); let fr = 0; while (sim.bodies.length > 1 && fr < 20000) { run(10); fr += 10; }
  return [within('time to merge', sim.t * 365.25 * 1440, 13, 18, ' min'), { ok: sim.bodies[0].kind === 'bh', detail: `remnant is a ${sim.bodies[0].kind}` }];
});
add('Mercury\'s orbit turns by 43″ a century from relativity', true, () => {
  const rate = rel => {
    load('inner', 'y1'); set('o-rel', rel); const xs = [], ys = []; let prev = null, off = 0;
    for (let i = 0; i < 6000; i++) {
      run(1); let w = el2(B('Mercury'), B('Sun')).w;
      if (prev !== null) { while (w + off - prev > Math.PI) off -= 2 * Math.PI; while (w + off - prev < -Math.PI) off += 2 * Math.PI; }
      prev = w + off; xs.push(sim.t); ys.push(prev);
    }
    const n = xs.length, mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n; let sxy = 0, sxx = 0;
    for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; }
    return sxy / sxx * 100 * 206265;
  };
  const d = rate(true) - rate(false); set('o-rel', true);
  return [within('relativistic part', d, 41.5, 44.5, '″/century')];
});
add('Halley\'s Comet returns in 2061', true, () => {
  load('inner', 'y1'); let best = 9, when = '';
  for (let i = 0; i < 64 * 60; i++) { run(1); const h = B("Halley's Comet"), s = B('Sun'); if (!h) break; const d = Math.hypot(h.x - s.x, h.y - s.y); if (sim.t > 30 && d < best) { best = d; when = els['s-time'].textContent; } }
  return [within('closest approach', best, 0.57, 0.61, ' AU'), { ok: /^206[01]/.test(when), detail: `closest approach on ${when} (real: July 2061)` }];
});
add('The Sun becomes a red giant, then a white dwarf', true, () => {
  load('inner', 'd30'); set('o-aging', '1e9'); let n = 0; while (B('Sun').kind !== 'wd' && n < 3000) { run(10); n += 10; } run(600); set('o-aging', '0');
  const s = B('Sun'), e = B('Earth');
  return [{ ok: s.kind === 'wd', detail: `the Sun is now a ${s.kind}` }, { ok: !B('Mercury') && !B('Venus'), detail: `Mercury ${B('Mercury') ? 'survived' : 'swallowed'}, Venus ${B('Venus') ? 'survived' : 'swallowed'}` },
    e ? within('Earth\'s new orbit', el2(e, s).a, 1.7, 2.0, ' AU') : { ok: false, detail: 'Earth is gone' }, within('white dwarf mass', s.m, 0.5, 0.6, ' M☉')];
});
add('A massive star ends in a supernova', true, () => {
  load('massive'); set('o-aging', '1e6'); let n = 0; while (sim.bodies.some(b => b.kind === 'star') && n < 6000) { run(10); n += 10; } set('o-aging', '0');
  return [{ ok: sim.bodies[0].kind === 'ns', detail: `what is left: ${sim.bodies[0].name}` }];
});
add('A giant impact leaves debris in orbit', true, () => {
  load('impact'); let n = 0; while (!/escape speed/.test(els.hint.textContent) && n < 3000) { run(5); n += 5; }
  const m = els.hint.textContent.match(/([\d.]+) Moon masses of debris/);
  return [within('debris in orbit', m ? +m[1] : 0, 0.3, 1.5, ' Moon masses')];
});

add('A star that strays too close to a black hole is torn apart', false, () => {
  H.start('rosette', 30); H.launch(10, 0, 0, 1, 0.38); const n0 = sim.dust.length; H.play(400);
  return [{ ok: !sim.bodies.some(b => b.kind === 'star'), detail: 'the star is gone' }, { ok: /torn apart by its tides/.test(els.hint.textContent), detail: els.hint.textContent.slice(0, 90) + '…' },
    within('gas thrown out', sim.dust.length - n0, 40, 200, ' particles')];
});
add('Launches far from a pair of stars measure against both', false, () => {
  load('kepler16'); const r = sim.refOf(1, 0, null), A = B('Kepler-16 A');
  return [within('mass the point orbits', r.m, 0.89, 0.895, ' M☉'), { ok: sim.refOf(A.x + 0.01, A.y, null) === A, detail: 'close to star A, it orbits A alone' }];
});

/* ---------- controls ---------- */
add('Probe missions hold the clock until launch', false, () => {
  H.start('mars', 2.1); const t0 = sim.t; run(60); const held = sim.t === t0 && sim.paused;
  const E = B('Earth'), S = B('Sun'), a = Math.atan2(E.vy - S.vy, E.vx - S.vx) + 0.6, c = els.c;
  c.fire('pointerdown', { clientX: 450, clientY: 300, pointerId: 1 }); c.fire('pointermove', { clientX: 450 - Math.cos(a) * 50, clientY: 300 + Math.sin(a) * 50, pointerId: 1 }); c.fire('pointerup', { pointerId: 1 });
  run(60);
  return [{ ok: held, detail: `before launch: ${held ? 'time stood still' : 'time ran'}` }, { ok: !sim.paused && sim.t > t0, detail: `after launch the clock runs: ${f(sim.t - t0, 3)} yr` }];
});
add('Firing the engine slows time', false, () => {
  H.start('mars', 2.1); els['b-pause'].fire('click'); run(30);
  const E = B('Earth'), S = B('Sun'), a = Math.atan2(E.vy - S.vy, E.vx - S.vx), c = els.c;
  c.fire('pointerdown', { clientX: 450, clientY: 300, pointerId: 1 }); c.fire('pointermove', { clientX: 450 - Math.cos(a) * 50, clientY: 300 + Math.sin(a) * 50, pointerId: 1 }); c.fire('pointerup', { pointerId: 1 });
  // while firing, a second of play covers an eighth of the time the probe takes to cross its own distance from what it orbits
  const p = sim.bodies.find(b => b.id === sim.probeId); run(1); let t = sim.t, want = 0;
  for (let i = 0; i < 20; i++) { const q = sim.parentOf(p.x, p.y, p); want += Math.hypot(p.x - q.x, p.y - q.y) / Math.hypot(p.vx - q.vx, p.vy - q.vy) / 8 * 0.0167; sim.userBurn('pro', 0.001); run(1); }
  const firing = (sim.t - t) / want; run(20); t = sim.t; run(20); const coast = (sim.t - t) / 20 / (want / 20);
  return [within('time while firing, against the rule', firing, 0.9, 1.1), within('time while coasting, against the same rule', coast, 1.2, 99)];
});

/* ---------- saving ---------- */
add('Save, load and rewind', false, () => {
  load('trojans', 'y1'); run(120);
  const code = sim.serialize(), before = { n: sim.bodies.length, d: sim.dust.length, x: B('Jupiter').x, t: sim.t };
  load('empty'); const ok = sim.restore(code);
  const out = [{ ok, detail: `share code of ${code.length} characters loads` }, { ok: sim.bodies.length === before.n && sim.dust.length === before.d, detail: `${sim.bodies.length} bodies and ${sim.dust.length} particles back` },
    { ok: B('Jupiter').x === before.x && sim.t === before.t, detail: 'positions and time identical' }, { ok: sim.restore('SO2:garbage') === false, detail: 'a broken code is refused' }];
  sim.restore(code); run(120); const t1 = sim.t;
  els['b-rewind'].fire('pointerdown'); run(60); els['b-rewind'].fire('pointerup');
  out.push({ ok: sim.t < t1, detail: `rewind from ${f(t1, 4)} to ${f(sim.t, 4)} yr` });
  return out;
});

/* ---------- missions: each is played by script, and must be winnable ---------- */
add('Mission: First orbit', false, () => { H.start('orbit', 2.4); H.launch(1, 0, 0, 1, 1); H.play(800); return stars(3, sim.ms.got, sim.ms.text); });
add('Mission: Goldilocks', false, () => { H.start('zone', 2.4); H.launch(1.0, 0, 0, 1, 1); H.launch(0, 1.14, -1, 0, 1); H.launch(-1.28, 0, 0, -1, 1); H.play(1700); return stars(3, sim.ms.got, sim.ms.text); });
add('Mission: A moon of your own', false, () => { H.start('moon', 0.005); for (const r of [0.0012, 0.0021, 0.0033]) H.launch(r, 0, 0, 1, 1); H.rate('d10'); H.play(900); return stars(3, sim.ms.got, sim.ms.text); });
add('Mission: Crowded house', true, () => {
  H.start('crowd', 2.4); els.mass.fire('change', { target: { value: '2' } });
  for (let i = 0; i < 10; i++) { const r = 0.97 + i * 0.042, a = i * 2.4; H.launch(r * Math.cos(a), r * Math.sin(a), -Math.sin(a), Math.cos(a), 1); }
  H.play(1400); return stars(3, sim.ms.got, sim.ms.text);
});
add('Mission: Trojan camp', true, () => {
  H.start('trojans', 6.6); const J = B('Jupiter'), S = B('Sun'), jx = J.x - S.x, jy = J.y - S.y;
  for (const deg of [60, -60, 52, 68, -66]) { const a = deg * Math.PI / 180, x = jx * Math.cos(a) - jy * Math.sin(a) + S.x, y = jx * Math.sin(a) + jy * Math.cos(a) + S.y; H.launch(x, y, -(y - S.y), x - S.x, 1); }
  H.play(3200); return stars(3, sim.ms.got, sim.ms.text);
});
add('Mission: Ring maker', true, () => { H.start('ring', 0.0009); H.launch(3e-4, 0, 0, 1, 0.7); H.play(1200); H.launch(-3e-4, 0, 0, -1, 0.7); H.play(5000); return stars(3, sim.ms.got, sim.ms.text); });
add('Mission: Moon maker', true, () => {
  // the third star depends on how the debris happens to clump, so the check asks for two
  H.start('moonmaker', 0.0016); els.mass.fire('change', { target: { value: '2' } }); H.launch(20 * RE, 0, 0, 1, 0.29);
  for (let i = 0; i < 1500 && !/escape speed|sideswiped|merged/.test(els.hint.textContent); i++) run(2);
  H.rate('d1'); H.play(2000); return stars(2, sim.ms.got, sim.ms.text);
});
const flight = (id, ...a) => () => { const r = flyMission(id, ...a, quiet); return stars(3, r.stars, r.text); };
add('Mission: Venus flyby', true, flight('venus', 0.95, 100, 260, 4, [3.3, 3.7, 4.0]));
add('Mission: Mars flyby', true, flight('mars', 1.08, -70, 70, 4, [3.2, 3.7, 4.3]));
add('Mission: Jupiter direct', true, flight('jupiter', 0.6, -40, 40, 2, [9.1, 9.25, 9.4]));
// the clock is held until launch, so the flyer aims on the start date itself; at 9.3 km/s its corrections then use up the margin
add('Mission: Slingshot to Saturn', true, flight('saturn', -2.7, -40, 40, 2, [9.25, 9.3]));
add('Mission: Meet the comet', true, flight('halley', -14.5, -180, 176, 6, [3, 5, 7]));
add('Mission: Leaving home', true, () => { const r = flyEscape(0.6, quiet); return stars(3, r.stars, r.text); });
add('Mission: Mars orbiter', true, () => { const r = flyOrbiter(1.08, 5000, quiet); return stars(3, r.stars, r.text); });
add('Mission: Two suns', true, () => { H.start('binary', 1.1); H.launch(0.62, 0, 0, 1, 1); H.launch(-0.95, 0, 0, -1, 1); H.play(1500); return stars(3, sim.ms.got, sim.ms.text); });
add('Mission: Rosette', false, () => {
  H.start('rosette', 30); H.launch(10, 0, 0, 1, 0.51); H.play(900);
  const m = sim.ms.text.match(/turned ([\d.]+)° last lap \(relativity predicts ([\d.]+)°\)/);
  return [stars(3, sim.ms.got, sim.ms.text), m ? within('measured turn against the prediction', +m[1] / +m[2], 0.93, 1.1) : { ok: false, detail: 'no measurement' }];
});

/* ---------- run ---------- */
let failed = 0, ran = 0; const T0 = Date.now();
const all = (r => Array.isArray(r) ? r : [r]);
for (const c of checks) {
  if (only ? !c.name.toLowerCase().includes(only) : (c.slow && !full)) continue;
  const t = Date.now(); let res;
  try { res = all(c.fn()); } catch (e) { res = [{ ok: false, detail: 'threw ' + (e && e.stack || e) }]; }
  const ok = res.every(r => r.ok); ran++; if (!ok) failed++;
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${c.name}  (${((Date.now() - t) / 1000).toFixed(1)} s)`);
  for (const r of res) console.log(`      ${r.ok ? '·' : '✗'} ${r.detail}`);
}
console.log(`\n${ran - failed} of ${ran} checks passed in ${((Date.now() - T0) / 1000).toFixed(0)} s${!full && !only ? '. Run with --full for the slow ones.' : ''}`);
process.exit(failed ? 1 : 0);
