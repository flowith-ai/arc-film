# Arc Film style spec

The look is a system, not a filter. Half of it is enforced by `scripts/render.py`; the other half lives in the shot list. Follow every rule below unless the request says otherwise.

## 1. Rhythm

A film is 20–30 seconds at 30 fps with **30–45 shots**. It has seven parts, always in this order. The pulse is the score's beat; at 120 BPM one beat is 0.5 s (15 frames).

| # | Part | Shots | Each shot | Where in a 30 s film |
| --- | --- | --- | --- | --- |
| 1 | **Opener**: the name over the most striking detail | 1 | 3–4 beats (1.5–2 s) | 0–2 s |
| 2 | **Build** | about 40 % of the shots | 2 beats (1 s) | 2–17 s |
| 3 | **Body** | about 35 % | 1 beat (0.5 s) | 17–22.5 s |
| 4 | **Rush** | 4, 6 or 8 | half a beat (7–8 frames) | 22.5–23.5 s |
| 5 | **Climax**: the biggest image of the film, held | 1 | about 2.4 s (5 beats), never under 1.9 s; its last half second sinks to black | 23.5–26 s |
| 6 | **Bridge**: 「这就是 / THIS IS」 | 1 | 1–1.8 s, in the score's breath | 26–27.5 s |
| 7 | **Final**: the name card, bookend of the opener | 1 | 2–2.8 s, from the score's hit | 27.5–30 s |

What each part is for:

- **Opener**: the most recognisable detail, with the title. It holds long enough to read.
- **Build, body, rush**: one life, one place, one product moving faster and faster. Each step halves the shot length. Order the shots so the story runs forward (childhood to old age, morning to night, raw material to finished product).
- **Climax**: the rush does not run into the end; it runs into **one big image that stays**: fireworks in a life story, the full skyline at night for a city, the product's reveal, the stadium crowd for a school. Give it real motion (a clip that keeps its still's framing, § 6, not a still) and the strongest colour of the film. It sits on the score's fullest bars, just before the breath.
- **Bridge**: the music drops away; 「这就是」 says the turn.
- **Final**: the name lands on the hit and holds.
- **The ending breathes out.** Everything up to the climax is a hard cut on the beat. The climax is not cut off: over its last half second it sinks to black, title and all, like fireworks burning out, and the bridge rises out of the dark in about 0.3 s. Then the name lands on the hit with a hard cut. Two pictures are never on screen at once: a cross-dissolve of two arcs of different sizes reads as a double exposure (fireworks ghosting over the moon).

`render.py` builds this curve on its own:

- The **last three shots** of the list are the climax, the bridge and the final card. Put your biggest image third from last.
- **Every cut sits on the beat grid**: on the beat, or on the half-beat in the rush. The rush has an even number of flashes so it starts on a beat. Among nearby grid points it prefers the score's strongest accents, so cuts land on the downbeats you hear.
- **The final card starts on the score's hit**: the first strong step up in loudness after the breath, 1.4–3.6 s before the end. The bridge sits in the breath before it, the climax before that. Without a hit, the final card simply holds the last 2.6 s.
- How many build, body and rush shots there are follows from the time left and the shot count, so every film keeps the same shape.
- The tempo is fitted to the onsets across the whole score, so the grid does not drift.

You choose the shot count and order. To change the holds, set `"rhythm": {"climax": 2.8, "bridge": 1.2, "dip": 0.5}` (seconds; `"climax": 0` turns the climax off, `"dip": 0` makes the ending hard cuts too). To fix one shot's length, give it `"beats": 2`. To pin the hit, set `"hit": 27.6` (seconds), or `"hit": false`. Hand-written `cutFrames` are snapped to the nearest grid point.

## 2. The motif

- **One recurring shape per film**: arc, dome, ring, bowl, wheel, rim, arch, lens or loop. It comes from the subject's real objects (a cup rim, a lens barrel, a dome, a round table, a full moon). Never bend a real object into a fake curve.
- **One size per film, chosen from the subject.** Once chosen, it is the same place and the same size in every shot.

| Size | 16:9: radius / baseline | Use it when the round thing is |
| --- | --- | --- |
| `full` | 50 % of width / bottom edge | the whole world of the shot: a horizon, a dome, a stadium, a sunrise, a planet |
| `large` | 36 % / 94 % | big and near: a wheel, a round table, a drum, a well, an arch |
| `medium` (default) | 23.5 % / 86 % | held in two hands or on a table: a cup, a bowl, a clock, a ball |
| `small` | 15 % / 80 % | small in a wide frame: a coin, an egg, a button, a ring, with the place around it |

In 9:16 the same names are `full` 50 % / 78 %, `large` 42 % / 80 %, `medium` 36 % / 80 % and `small` 24 % / 74 %. For something between them, give exact numbers, for example `"motif": {"radius": 0.30, "baseline": 0.88}`.

Write the size into `shots.json` as `"motif": {"size": "large"}`. Make the guide and the check sheet with the same value: `arc_guide.py guide --size large`.

- **Match the silhouette shot to shot**, so a hard cut reads as one object turning into the next.
- Pick landmarks, products and scenes because they already have the shape.

## 3. Real and generated pictures

A film is stronger when real things look real. Mix the two:

- **Found pictures** for things that exist and can be photographed: landmarks, trains, bicycles, the moon, fireworks, period objects, archive scenes. Use the requester's own photos first, then sources whose licence allows reuse (public domain, CC0, CC BY, CC BY-SA, NASA and other government works, stock licences). Record each source, author and licence in the project's private notes, not in the film.
- **Generated stills** for the intimate, the impossible and the specific: a baby's hand on a red egg, a family's own story, a product that does not exist yet.
- A found picture is lined up by its own circle. `arc_guide.py fit photo.jpg` proposes where the round thing is, as `"arc": {"x": …, "y": …, "r": …}` in the shot's source. The renderer then scales and moves the photo so that circle lands exactly on the film's motif. `fit` also says whether the photo fills the frame once aligned: pick photos where it does. A close crop of a big round thing will not fill a wide frame.
- Real and generated shots must share the look. The renderer levels brightness and colour between neighbours, but choose found photos with soft, even light and the same camera height as the generated ones. Leave out photos with a readable brand or logo, black-and-white ones in a colour film, round things seen at a slant (an oval does not sit on the arc), hazy ones, and anything from the wrong era or place.

## 4. Colour

- Put one flat or softly graded **colour field** behind the motif in each shot.
- **Let colour walk, not flip.** Run warm for a few shots, then turn cool, then come back. A red/blue flip on every cut strobes once the cuts are half a second long.
- Keep neighbouring shots close in brightness. A white page next to a night sky flashes. `render.py` levels each shot toward its neighbours (`"grade": {"level": 0.6, "unify": 0.3}` by default; 0 turns it off). It cannot save a black frame between two white ones, so plan the order.
- Take accent colours from the subject's own materials.
- Keep lighting direction, grain, contrast and camera distance the same across the film. Only the subject changes.

## 5. Type

- The title stays at **one fixed spot**: top centre, its first line about **20 %** down the frame (15.5 % in 9:16). Titles never move; the pictures change under them.
- In `both`, the Chinese title leads in a serif (Noto Serif CJK, Songti) and the English sits below it, smaller, in a clean sans. English is **at least 30 px** at 1080p. Write two-part titles as `A · B`.
- A short rule and dot sit above the title. The opener and the final card are set larger. Letters are slightly spaced and carry a soft shadow, not an outline.
- `render.py` reads the brightness of the title zone and darkens it with a smooth gradient, so bright skies or white products stay readable without a visible band.
- A shot with an empty title has no title and no darkening.

## 6. Motion

- **One camera for the whole film.** Every shot sits under the same very slow push (4 % over the film), anchored on the motif, so the arc never jumps, pumps or slides at a cut. Shots do not get their own zooms or pans: a fresh zoom on every half-second shot is what makes a fast cut feel shaky.
- The life comes from **4–5 shots with real physical action**: pour, steam, rotate, open, fly. Use one action per generated clip, with a clear start and end, and a camera that stays put.
- **A clip keeps its still's framing.** The renderer puts each clip back on the still it was made from and steadies its camera while leaving the action alone. It may enlarge a clip by up to 8 % to fill the frame. A clip the video model zoomed or reframed beyond that is **dropped, and the shot shows its still**: a clip pasted into its still is never shown, because half the picture moves while the rest is frozen and the seam shows (a hand that is half alive).
- Hard cuts everywhere except the climax's dip into the bridge (§ 1). No dissolves, no wipes, no zoom on the title, no shaky-cam.

## 7. Sound

- Use an **original score** at 110–130 BPM with clear transients (kick and percussion).
- Shape it like the cut: it grows through the build and the body, is **fullest under the climax**, then breathes (the drums stop for 1–1.5 s under a riser or a held note), then **one wide hit** under the final card, with a tail long enough to hold it. For a 30 s film: fullest at 24–26 s, breath at 26 s, hit near 27.5 s. The renderer finds that hit.
- Never reuse another film's music or edit timing.

## 8. Opening and ending

- The **first half-second** is the most striking recognisable detail, not a logo.
- The rush builds into the climax, the biggest image, held for about 2.4 s, then burning out to black. The final card is a held, quiet reveal of the name.

## 9. Quality gates

Check all of these before handing over:

- [ ] 30+ different true details, each named correctly, with no invented text on signs or labels.
- [ ] Every still is a native frame at the final ratio. No enlarged grid cells, and no warnings from `render.py` about small or soft sources or found pictures that do not fill the frame.
- [ ] One motif size for the whole film, chosen from the subject. `arc_guide.py sheet --size …` shows every curve on the cyan arc.
- [ ] Found pictures are licensed for reuse and recorded privately, and they match the generated ones in light.
- [ ] Colour walks in runs; no strobing pairs. The render reports its brightness step at cuts: keep the worst one under about 60 (0–255).
- [ ] Titles are readable on the three brightest shots, at phone size.
- [ ] The motif stays still across cuts; the 4–5 action shots show one clear action each.
- [ ] The render reports **0 cuts off the beat grid** and a hit frame (or you pinned it). Length is 20–30 s and the frame size matches the ratio.
- [ ] The climax, third from last, is the biggest moving image of the film and holds about 2.4 s; the rush runs straight into it, it sinks to black, the bridge rises out of the dark and the name lands on the hit. No frame shows two pictures at once.
- [ ] Every clip is one whole picture: `render.py` lists the clips it dropped for their stills, and neither the climax nor the opener is among them.
- [ ] Faces appear only with permission. Prefer hands, backs and objects.
