# Slingshot Orbits

A gravity game that runs in the browser: real units, real planets, an N-body integrator with relativity and tides, aging
stars, rule-based collisions, space probes, and 16 missions with three stars each. Everything is in one file,
`src/slingshot-orbits.html` (about 2,550 lines of HTML, CSS and plain JavaScript, no build step, no dependencies).

It is published as a claude.ai artifact (private to its owner):
https://claude.ai/artifact/1sr37BD4HfHyL1Fwo1RZVv (slug `07196880-2110-4a92-b36d-924f93c6b40d`).
A second private copy of the same version is at https://claude.ai/artifact/8frEtowJVqYY3HgBdkGPLs
(slug `3e1c942d-cf76-4dc9-ba84-31a2f12d5a20`, runtime contract 0.2.109, published from `dist/index.html`).

## Commands

```bash
npm test                  # quick checks, about 15 s: orbits, energy, moons, tides, neutron stars, saving, 4 missions
npm run test:full         # all 32 checks, about a minute: adds relativity, Halley, star aging, impacts, every mission
node tests/check.js mars  # only checks whose name contains "mars"
npm run preview           # writes dist/index.html, the game as a standalone page you can open from disk
npm run screenshots       # needs Playwright: plays the game in Chromium at desktop and phone sizes → screenshots/
```

Run `npm run test:full` after any change to physics, missions, or the start dates of probe missions. A change that
looks harmless (a time step, a mass, a tide constant) can move a planet enough to close a launch window.

## How the file is laid out

`src/slingshot-orbits.html` is an artifact page, not a full HTML document: it has no `<!doctype>`, `<html>`, `<head>`
or `<body>`, because the artifact host wraps it. `scripts/build-preview.js` adds that wrapper for local use.

Top to bottom: `<title>`, font link, `<style>` (colour tokens on `:root`; the design is deliberately dark-only), the
markup (header stats, the sky canvas, floating panels, the mission and result cards, the footer controls), then one
`<script>` holding the whole game in an IIFE. Its sections are marked with `/* ---------- name ---------- */`:

| Section | What is there |
|---|---|
| constants (top of script) | Units and physical constants, `RATES` (sim speed menu), `MASSES` (launch menu), `WS` (integrator weights); view state (`camGoal`, `zoomGoal`, `shake`, `cheers`) and `vrand` |
| formatting | `prec`, `fmtDist`, `fmtTime`, `fmtMass`, `esc` (always escape names before `innerHTML`) |
| stars | `track(m0, tau)`: a star's brightness, radius and mass through its life; tuned so 1 M☉ matches the Sun |
| what a body is | `physical(b)` derives kind, radius, brightness, temperature, tidal constants from mass; `addBody` is the only constructor |
| gravity | `tide`, `relPair`, `forces` (also flags stars inside a black hole's or neutron star's tidal radius), `leap`, `step`, `stepDust`, `advance`, `energy` |
| orbits | `hier`/`parentOf` (which body a point orbits, by Hill sphere), `refOf` (the same, but a close binary counts as one), `elements` (osculating orbit), `precession` (relativity's turn per lap), `toPeri` (time to the closest point), `lightAt` |
| collisions | `impact` (outcome by speed, angle and mass ratio), `shred` (Roche limit; stars torn apart by `tearR`), `absorb`, `scatter` |
| stars that age | `ageStars`, `evolve`, `widen` (orbits widen as a star loses mass), `nova` |
| space probes | `departFrom` (launch cost from a parking orbit), `burn`, `userBurn`, `burnCap` and `flybyCap` (slow time while firing or passing), `trackProbes`, `ephemeris`/`ephAt`/`predict` |
| systems | `SOL` (J2000 orbital elements), `solarSystem(dy, lite, extra)`, `SETUPS` (the "Load a system" menu), `load`, `enter` |
| save and share | `serialize`/`restore` (share codes `SO2:` + base64 JSON), shared saves in the artifact database |
| rewind | snapshots every 0.25 s of real time, 80 kept (20 s) |
| camera and readouts | `follow` (glides when `smooth`), `updateInfo` (the body info panel), `updateMission` (the probe panel and fuel gauge) |
| sound | `ping` and one oscillator per planet, pitched by orbital period; noise effects `boom`, `rumble`, `hiss`, `thwip`, `chime` on the `fx` bus |
| drawing | `paintSky` (nebulae and two star tiles), `drawSky` (parallax and twinkles), `drawStar`, `surface`, `drawBody`, `drawPath`, `draw`, `bannerY` |
| input | pointer, pinch, wheel, keyboard (see below); `frame` is the main loop and eases the camera and zoom |
| missions | `MISSIONS`, `flight()` factory, `missionTick`, progress saving, result cards, keyboard shortcuts |
| end | `window.__sim` test hook, hot-reload hook, start-up |

## Physics, in brief

- **Units**: AU, years, solar masses, so `G = 4π²`. Speeds shown in km/s are `v * KMS`. Days are `DAY = 1/365.25`.
- **Integrator**: a sixth-order Yoshida composition (`WS`, 7 sub-steps) of drift-kick-drift leapfrog. The step is
  `ETA * sqrt(min over pairs of d³ / G(m₁+m₂))`, so it shrinks for tight orbits. `advance` caps the steps per frame;
  when the cap bites, simulated time runs slower (the "slowed to …" note) rather than less accurately.
  `tools/integrator-compare.js` shows why sixth order: it keeps false orbit rotation far below Mercury's real 43″ a century.
- **Relativity** (`relPair`): first post-Newtonian correction for every pair where it matters, plus gravitational-wave
  energy loss for very close heavy pairs. Pairs that are close and heavy (`rs > 1e-7`) go into `strong`, and `leap`
  solves their speed-dependent kick against the mid-step speed (3 iterations); a plain kick slowly pumps energy in.
- **Tides** (`tide`): constant time-lag model with per-body `k2` and `lag` set in `physical`. Spin (`b.w`) is tracked
  and exchanges angular momentum with the orbit. `opt.tide` is a time-lapse factor, capped so a sped-up tide can
  never exceed 2×10⁻⁴ of the pair's gravity.
- **Particles** (`dust`): massless, each on its own time step; body positions are rebuilt for the particle's moment
  by a short Taylor step back. Capped at `MAX_DUST`.
- **Tidal disruption**: a star or brown dwarf that comes within `R·∛(M/m)` of a black hole or neutron star more than ten
  times its mass is torn into a stream of particles (`shred`).
- **Collisions** (`impact`): swallowed whole, hit-and-run, merger with a debris disk (fragments placed just outside
  the Roche limit, a ring inside it), or both destroyed, using Leinhardt and Stewart's energy scaling.
- **Star aging** runs on its own clock (`opt.aging` years per real second), separate from the orbits. Mass loss is
  applied to orbits directly by `widen`, since the star's clock runs far ahead of the orbital one.
- **Slowing time near a probe**: while the player fires the engine (`burnCap`), simulated time is capped at an eighth of
  the probe's local timescale (distance / relative speed to what it orbits), and `flybyCap` does the same near a
  flyby (for an orbiter, until the probe is captured). The cap shows as "engine firing" or "slow motion" on screen.
- **Probe prediction** (`predict`) freezes every body on its current two-body orbit (`ephemeris`) and flies the probe
  through those, which is cheap enough to redraw the predicted path while aiming.

## Missions

Each entry in `MISSIONS` has `id`, `group`, `title`, `brief`, `goals` (array, or a function returning one), `hint`,
`setup()` returning `{ extent, rate, tool, mass, follow }`, and `tick(dt)` returning `{ got, over, text }` (stars
earned so far, whether to show the result card, the status line). An optional `keep(b)` is called for every body
the player launched; while it returns true, `b.stay` counts up the years. `flight({...})` builds a probe-flyby
mission from a target, a start date `dy`, and the `near`, `close` and `fuel` thresholds. `hold: true` (the default
for `flight` and set on `escape` and `marsorbit`) starts the mission paused: time is held while the player aims and
starts when the probe leaves, so a launch window cannot close while aiming. `orbiter: true` keeps the flyby slow-motion
going until the probe is captured.

The groups are Flight school, Deep space, World builder and Extreme gravity. The three newest missions:

- **Mars orbiter** (`marsorbit`): fly to Mars and brake into orbit at the closest point. Stars for staying in orbit for 10
  days, for a far point inside Deimos's orbit (23,460 km), and for one inside Phobos's (9,376 km).
  `tools/fly-orbiter.js` flies it.
- **Two suns** (`binary`): Kepler-16 without its planet. Stars for a planet circling both stars for 5 years, for two
  at once, and for two at once with one never farther than 0.7 AU from the pair (measured by actual distance, since the
  osculating far point is noisy around a binary). Inside about 0.55 AU nothing lasts; the band near 0.6 AU is stable.
- **Rosette** (`rosette`): a Sun-like star around Sagittarius A*. The orbit's turn per lap is measured from ω at
  successive far points and compared with `precession`. Stars for a lap, 1° a lap and 10° a lap; launching at about
  half circular speed from 10 AU gives about 18°, while too slow a launch is torn apart.

**Probe missions start on a fixed date (`dy`, years after 1 January 2000) chosen to sit inside a launch window.**
Current dates: Venus 0.95, Mars 1.08, Mars orbiter 1.08, Jupiter 0.6, Saturn −2.7, Leaving home 0.6, Halley −14.5. If a flight check
fails after a change, find a new date with `tools/launch-windows.js` (its header explains the arguments), set it,
and fly it end to end with `tools/fly-mission.js` or `tools/escape.js`.

Stars are saved per player: in the artifact database at `data/users/<id>/progress` when the page runs on claude.ai,
otherwise in `localStorage` under `orbits-progress`.

## Tests

- `tests/harness.js` evaluates the page's script in Node with a fake DOM and canvas, and seeds `Math.random`
  (`SEED=…` to change it). It relies on `window.__sim`; **keep that hook and its members** when refactoring.
  Members include `rateNow`, `rate`, `paused`, `refOf` and `userBurn` (a burn as if the player pressed the button).
- **Visual-only randomness uses `vrand()`, never `Math.random`.** The checks depend on the seeded sequence, so a new
  twinkle or spark drawn with `Math.random` shifts every random launch after it.
- The Saturn check launches at 9.25 and 9.3 km/s: with the clock held until launch the flyer leaves at t = 0, which
  moves the slingshot a little from where it was when the clock ran during aiming.
- `tests/play.js` adds helpers to start a mission, drag-launch at a position and speed, and play frames.
- `tests/check.js` is the suite. Each check measures something and states the expected range.
- `tests/exploratory/` holds the scripts used while building the game. They print results instead of asserting.
- `tools/` holds the launch-window solver, the mission flyers (`fly-mission.js`, `escape.js`, `fly-orbiter.js`), the
  integrator comparison, and the browser screenshot tool (which also shoots Two suns and Rosette).

## Keyboard

Space pauses; `,` and `.` change speed; 1–4 pick Launch, Probe, Particles, Move view; hold R to rewind; + and − zoom; F fits the view;
Delete removes the followed body; arrow keys fire the probe's engine (Shift for bigger burns); S sound, O options,
M missions, ? the shortcut card, Esc closes cards. Shift while dragging a launch (or the Options toggle) snaps it to a
circular orbit in free play.

## Rules for the page itself (claude.ai artifact contract)

If you republish it as an artifact, the page must keep following the host's rules:

- External scripts only from cdnjs.cloudflare.com, cdn.jsdelivr.net/npm, unpkg.com, pinned to exact versions;
  stylesheets and fonts only from Google Fonts. Everything else inline. The game currently loads no libraries.
- No `alert`, `confirm`, `prompt` or `window.print`; no downloads through plain links. Confirmations are built into the
  page (see the two-step Delete in saved systems).
- Every `localStorage` read and write stays inside try/catch.
- Side gutter `max(16px, env(safe-area-inset-left/right, 0px))`, no sideways scrolling at 390 px wide.
- Runtime capabilities declared on publish: `db` (shared saved systems in collection `systems`, private progress
  under `data/users/`) and `user` (for the player id). Runtime contract 0.2.96. Without the claude.ai runtime
  (`window.claude` missing), saving falls back to `localStorage`, so `dist/index.html` works anywhere.
- `window.claude.hot` keeps the running simulation across a republish; leave that start-up code in place.

To republish from a session that has the claude.ai artifact tools: publish `src/slingshot-orbits.html` to the slug
above, keeping the `db` and `user` capabilities. Tools that need a complete document take `dist/index.html` instead
(the build moves the `<title>`, `claude:search` meta and font link into `<head>`). Keep the `claude:search` meta true
to the page when missions or features change.

The original slug stores the host's own one-line wrapper (`<!doctype html>…<body>`) followed by the source file, then
`</body></html>`. Publishing `dist/index.html` there nests a second document inside that wrapper. In December 2026 that
was fixed afterwards with `edit_version`: delete the inner `<!doctype html><html><head><meta charset=utf8><meta
name=viewport …>`, the preview's reset `<style>…</style></head><body>`, and the second `</body></html>`. Check the
line count afterwards: it should be the source's line count plus 3.

## Known limits

- Two-dimensional: orbital tilts are ignored, so Pluto, Halley and the Voyagers are flattened into one plane.
- The Jupiter, Saturn and escape missions have short launch windows. Time is held while aiming, so the window stays
  open until launch, but a player who resumes the clock without launching has about a minute at the starting speed.
- Moon maker's third star depends on how the debris clumps, so `check.js` asks that mission for two.
- The full Solar System runs at about 3 simulated years per second at most, whatever speed is selected.
- Star aging is a simplified life story, and collision debris is placed by rule rather than simulated.
