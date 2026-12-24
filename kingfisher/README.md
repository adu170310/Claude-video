# Kingfisher (16 s, 1080x1920, 24 fps)

A kingfisher waits on a mossy branch, launches, crosses an oak wood and lands on another branch, with motion graphics built into the shot.

**The footage is AI-generated** (one 12 s multi-shot take, Gemini Omni 1.2 Flash). Everything on top is made here in Python: titles, tracking, grade, score.

```
./render.sh                  # full rebuild; the fine mattes take about 15 min on 4 cores
SKIP_MATTES=1 ./render.sh    # re-render with the mattes already in work/
```

| Time | Picture | Graphics |
|---|---|---|
| 0:00 | Perched, then crouching | "WAIT" rises behind the bird |
| 0:03.7 | Time stops with the wings open | Traced outline, wingspan and weight |
| 0:07 | Tracking shot through the wood | "FLY" passes behind the wings; an orange line traces the wingtip; top speed |
| 0:12.2 | Touchdown | "LAND" drops in, ripples from the feet |
| 0:13.6 | Settled | "KINGFISHER, Alcedo atthis" |

- `src/timeline.py`: every cue, shared by picture and sound.
- `src/matte.py`: cuts the bird out of each frame (BiRefNet where wings cross type, ISNet elsewhere).
- `src/film.py`: wingtip tracking, compositing, grade. `still 60,110` writes single frames for review.
- `src/score.py`: original score and effects over the take's own forest sound, retimed with the picture.

Figures are typical values for a common kingfisher: wingspan about 25 cm, weight about 40 g, top speed about 40 km/h.
Fonts: League Gothic and Barlow (SIL OFL, licences in `assets/fonts`).
