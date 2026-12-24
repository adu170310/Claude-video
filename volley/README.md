# Athlo volley reel (17.4 s, 1080x1920, 24 fps)

A football volley cut into a vertical reel, built on the kingfisher film's compositor (PR #4): same freeze, outline, titles, tracking and sound design.

```
./render.sh                              # full rebuild, about 10 min on 4 cores
SKIP_PREP=1 ./render.sh                  # reuse mattes and cleaned frames in work/
SKIP_PREP=1 SKIP_RENDER=1 ./render.sh    # sound and master only
```

Two inputs are not in this public repository. Add them first:
- `assets/volley_source.mp4`: the 10 s, 720x1280 source clip (AI-generated in Gemini).
- `assets/app/000.png` to `020.png`: run `node src/capture_app.js assets/app` (needs Playwright).

| Time | Picture | Graphics |
|---|---|---|
| 0:00 | Ball drops | "WHO'S IN?" behind player and ball |
| 0:03.5 | Freeze on the strike | Orange to pink outline, "GAME ON" |
| 0:05.8 | Back into motion, flight to goal | Tracer behind the ball |
| 0:09.1 | Net | Two rings, orange and pink |
| 0:09.8 | Phone | The real home screen, whole; sport picker to Football |
| 0:13.7 | End card | Logo, "Find your game on Athlo.", app.athlo.site |

- `src/timeline.py`: every cue, shared by picture and sound.
- `src/prep.py`: removes the banner logos and the lit rooftop sign, tracks the ball.
- `src/film.py`: compositing and grade. `still 60,110` writes single frames.
- `src/score.py`: sound design over the clip's own audio. No loop, no beat.

The app is not fully launched: the capture leaves out the home page's "Book courts..." sentence, and the drawn browser bar covers the venue list. Status bar, browser bar, touch dot and Football highlight are drawn; the page between them is live.
Font: Space Grotesk (SIL OFL, licence in `assets/fonts`).
