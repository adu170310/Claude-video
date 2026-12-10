# Slingshot Orbits

A gravity game in real units. Fly probes between real planets, slingshot past Jupiter to Saturn, make a moon with a
giant impact, park asteroids at Jupiter's Lagrange points, brake a probe into orbit around Mars, give a pair of suns
some planets, or watch relativity turn a star's orbit into a rosette around the black hole at the centre of the galaxy.
Sixteen missions with three stars each, and a free-play sandbox with sixteen real systems. Press ? in the game for
keyboard shortcuts.

- **Play it:** `npm run preview`, then open `dist/index.html` in a browser. No install needed.
- **Test it:** `npm test` (quick) or `npm run test:full` (everything, under a minute). Needs Node 18 or later.
- **Work on it:** read `CLAUDE.md`. It maps the code, the physics, the missions and the tests.

```
src/slingshot-orbits.html   the whole game: markup, styles and script in one file
scripts/build-preview.js    wraps it into dist/index.html for opening from disk
tests/check.js              the test suite (32 checks)
tests/harness.js, play.js   run the game's script in Node and play it by script
tests/exploratory/          scripts used during development; they print results
tools/                      launch-window solver, mission flyers, integrator comparison, browser screenshots
archive/                    the version before missions were added
```
