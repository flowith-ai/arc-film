# Arc Film style spec

The look is a system, not a filter. Half of it is enforced by `scripts/render.py`; the other half lives in the shot list. Follow every rule below unless the request says otherwise.

## 1. Structure

A film is 20–30 seconds at 30 fps with **30–45 shots**. Shot length follows one curve: hold, build, rush, breathe, reveal.

| Part | Shots | Length per shot |
| --- | --- | --- |
| Opener: name card | 1 | 1.2–1.6 s |
| Build | first ~4 s | ~1 s |
| Body | middle | ~0.5 s, one per beat |
| Rush | to ~85 % of the film | 0.17–0.35 s (5–10 frames), extra cuts between beats |
| Bridge: 「这就是 / THIS IS」 | 1 | 1–1.8 s |
| Final: name card | 1 | 2–2.8 s, same image as the opener (bookend) |

`render.py` builds this curve on its own. It spreads cut targets from 1.25 down to 0.40 relative length, holds the opener (1.62) and the last two cards (1.48, 2.8). Then it snaps every cut to the strongest accent of the score within ±0.18 s and never cuts shorter than 5 frames. You choose the shot count and order; the renderer does the timing.

## 2. The motif

- **One recurring shape per film**: arc, dome, ring, bowl, wheel, rim, arch, lens or loop. It comes from the subject's real objects (a cup rim, a lens barrel, a dome, a round table, a full moon). Never bend a real object into a fake curve.
- **Same place, same size, every shot.** Centre it horizontally, with its base on a line about **86 %** down the frame (80 % in 9:16). Make it about **47 %** of the frame width (72 % in 9:16). In image prompts, say "one [object] centred low in frame, its curve filling the lower middle".
- **Match the silhouette shot to shot**, so a hard cut reads as one object turning into the next.
- Pick landmarks, products and scenes because they already have the shape.

`scripts/arc_guide.py guide` draws this geometry as a layout guide to give the image model as its first reference; `scripts/make_demo.py` draws the same geometry.

## 3. Colour

- Put one flat or softly graded **colour field** behind the motif in each shot.
- **Alternate cool and warm** from shot to shot.
- Take accent colours from the subject's own materials.
- Keep lighting direction, grain, contrast and camera distance the same across the film. Only the subject changes.

## 4. Type

- The title stays at **one fixed spot**: top centre, its first line about **20 %** down the frame (15.5 % in 9:16). Titles never move; the pictures change under them.
- Set Chinese in a serif (Noto Serif CJK, Songti) with the English line below in a clean sans. English is **at least 30 px** at 1080p. Write two-part titles as `A · B`.
- A short rule and dot sit above the title. The opener and the final card are set larger.
- `render.py` reads the brightness of the title zone and darkens it with a smooth gradient, so bright skies or white products stay readable without a visible band.

## 5. Motion

- **Every still moves.** `render.py` adds a 2–9 % eased push and a slight lateral drift.
- Give **4–5 shots real physical action**: pour, steam, rotate, open, fly, skate. Use one action per generated clip, with a clear start and end.
- Use hard cuts only. No transitions, no zoom on the title, no shaky-cam.

## 6. Sound

- Use an **original score** at 110–130 BPM with clear transients (kick and percussion), so cuts land within a frame of an accent.
- Add a riser into the bridge and one wide hit under the final card, with a tail long enough to hold it.
- Never reuse another film's music or edit timing.

## 7. Opening and ending

- The **first half-second** is the most striking recognisable detail, not a logo.
- The rush builds to the biggest image just before the bridge. The final card is a held, quiet reveal of the name.

## 8. Quality gates

Check all of these before handing over:

- [ ] 30+ different true details, each named correctly, with no invented text on signs or labels.
- [ ] Every still is a native frame at the final ratio. No enlarged grid cells, and no warnings from `render.py` about small sources.
- [ ] The motif is in the same spot and at the same size: `python3 scripts/arc_guide.py sheet` shows every curve on the cyan arc.
- [ ] Cool and warm fields alternate, and grain and light are consistent.
- [ ] Titles are readable on the three brightest shots, at phone size.
- [ ] Every still moves, and the 4–5 action shots show one clear action each.
- [ ] Cuts land on the score. The opener and final card hold. Length is 20–30 s and the frame size matches the ratio.
- [ ] Faces appear only with permission. Prefer hands, backs and objects.
