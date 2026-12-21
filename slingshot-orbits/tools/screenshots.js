// Opens the game in a real browser (Playwright's Chromium), plays a little of it at desktop and phone sizes, and saves
// screenshots to screenshots/. Reports page errors and any sideways scrolling.
//   npm install --no-save playwright && npx playwright install chromium   (once)
//   node scripts/build-preview.js && node tools/screenshots.js
const path = require('path'), fs = require('fs');
const { chromium } = require('playwright');
const root = path.join(__dirname, '..'), page = 'file://' + path.join(root, 'dist', 'index.html'), out = path.join(root, 'screenshots');
fs.mkdirSync(out, { recursive: true });
(async () => {
  const br = await chromium.launch(), errs = [];
  const watch = (pg, tag) => { pg.on('console', m => { if (m.type() === 'error' && !/ERR_|fonts/.test(m.text())) errs.push(tag + ' ' + m.text()); }); pg.on('pageerror', e => errs.push(tag + ' ' + e.message)); };
  const shot = (pg, name) => pg.screenshot({ path: path.join(out, name + '.png') });
  const aimProbe = async (pg, angleOffDeg, kms) => {             // drag from the view centre to launch a probe
    const box = await pg.locator('#c').boundingBox(), a = await pg.evaluate(() => { const s = window.__sim, E = s.named('Earth'), S = s.named('Sun'); return Math.atan2(E.vy - S.vy, E.vx - S.vx); });
    const th = a + angleOffDeg * Math.PI / 180, len = kms * 14, cx = box.x + box.width / 2, cy = box.y + box.height / 2;
    await pg.mouse.move(cx, cy); await pg.mouse.down(); await pg.mouse.move(cx - Math.cos(th) * len, cy + Math.sin(th) * len, { steps: 6 }); await pg.waitForTimeout(300);
  };
  const launch = async (pg, extent, rx, ry, ux, uy, k) => {      // same drag as tests/play.js: from (rx, ry) AU off centre, k × circular speed
    const box = await pg.locator('#c').boundingBox(), S = 0.46 * Math.min(box.width, box.height) / extent, n = Math.hypot(ux, uy), len = 90 * k;
    const sx = box.x + box.width / 2 + rx * S, sy = box.y + box.height / 2 - ry * S;
    await pg.mouse.move(sx, sy); await pg.mouse.down(); await pg.mouse.move(sx - ux / n * len, sy + uy / n * len, { steps: 6 }); await pg.mouse.up();
  };

  const pg = await br.newPage({ viewport: { width: 1280, height: 800 } }); watch(pg, 'desktop');
  await pg.goto(page); await pg.waitForTimeout(1200); await shot(pg, 'desktop-1-missions');
  await pg.click('.mrow[data-id=orbit]'); await pg.waitForTimeout(400);
  const box = await pg.locator('#c').boundingBox(), S = await pg.evaluate(() => 0.46 * Math.min(document.getElementById('c').clientWidth, document.getElementById('c').clientHeight) / 2.4);
  const sx = box.x + box.width / 2 + S, sy = box.y + box.height / 2;
  await pg.mouse.move(sx, sy); await pg.mouse.down(); await pg.mouse.move(sx, sy + 90, { steps: 6 }); await pg.waitForTimeout(250); await shot(pg, 'desktop-2-aim');
  await pg.mouse.up(); await pg.waitForTimeout(14500); await shot(pg, 'desktop-3-result');
  await pg.evaluate(() => window.__sim.startMission('mars')); await pg.waitForTimeout(500);
  await aimProbe(pg, 45, 3.7); await shot(pg, 'desktop-4-probe-aim');
  await pg.mouse.up(); await pg.waitForTimeout(6000); await shot(pg, 'desktop-5-probe-flight');
  await pg.click('#g-quit'); await pg.selectOption('#setup', 'saturn'); await pg.waitForTimeout(2500); await shot(pg, 'desktop-6-saturn');
  await pg.selectOption('#setup', 'galilean'); await pg.waitForTimeout(300); for (let i = 0; i < 6; i++) await pg.click('#b-in');
  await pg.waitForTimeout(800); await shot(pg, 'desktop-7-jupiter');
  await pg.selectOption('#setup', 'sgra'); await pg.waitForTimeout(3000); await shot(pg, 'desktop-8-galactic-centre');
  await pg.evaluate(() => window.__sim.startMission('binary')); await pg.waitForTimeout(400);
  await launch(pg, 1.1, 0.62, 0, 0, 1, 1); await launch(pg, 1.1, -0.95, 0, 0, -1, 1); await pg.waitForTimeout(5000); await shot(pg, 'desktop-9-two-suns');
  await pg.evaluate(() => window.__sim.startMission('rosette')); await pg.waitForTimeout(400);
  await launch(pg, 30, 10, 0, 0, 1, 0.51); await pg.waitForTimeout(6000);
  if (await pg.isVisible('#r-keep')) await pg.click('#r-keep');
  await pg.waitForTimeout(2500); await shot(pg, 'desktop-10-rosette');
  const deskOverflow = await pg.evaluate(() => document.documentElement.scrollWidth > innerWidth);

  const ph = await br.newPage({ viewport: { width: 390, height: 780 }, hasTouch: true }); watch(ph, 'phone');
  await ph.goto(page); await ph.waitForTimeout(1200); await shot(ph, 'phone-1-missions');
  await ph.click('.mrow[data-id=jupiter]'); await ph.waitForTimeout(400);
  await aimProbe(ph, 0, 9.2); await shot(ph, 'phone-2-aim');
  await ph.mouse.up(); await ph.waitForTimeout(1500); await shot(ph, 'phone-3-flight');
  await ph.click('#b-options'); await ph.waitForTimeout(300); await shot(ph, 'phone-4-options');
  const phoneOverflow = await ph.evaluate(() => document.documentElement.scrollWidth > innerWidth);

  console.log(`screenshots saved to screenshots/ · sideways scroll: desktop ${deskOverflow}, phone ${phoneOverflow} · page errors: ${errs.length ? '\n  ' + errs.join('\n  ') : 'none'}`);
  await br.close();
  process.exit(errs.length || deskOverflow || phoneOverflow ? 1 : 0);
})();
