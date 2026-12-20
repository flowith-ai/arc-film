# arc-film skill for creative agents

Use this workflow for a 20–30 second film about **anything**: a city, school, company, product, coffee, camera, organization, person, craft, or idea. The arc is a visual editing device; it does not constrain the subject to travel or places.

## Time budget (about 2 hours)

| By | Done |
| --- | --- |
| 30 min | Research, the motif and its size, the full shot list (`shots.json` draft), which shots are found and which generated |
| 40 min | The first still generated and checked |
| 60 min | Found pictures downloaded, licensed and fitted (`arc_guide.py fit`) |
| 75 min | Every generated still and the score |
| 95 min | The 4–5 motion clips |
| 120 min | Rendered, checked against `docs/STYLE.md` § 8, handed over |

`docs/STYLE.md` is the style reference: do not study other films frame by frame. Look at each picture once, and check sets of pictures on one contact sheet, not file by file. If a step runs 15 minutes past its mark, cut scope (fewer shots, fewer motion clips) instead of polishing.

## 1. Understand the subject and gather real details

- Clarify the exact subject/version, audience, language, frame, length, and tone from the request. A “camera” needs its exact model/generation; a coffee needs its variety, origin, roast, or preparation; a company needs its brand, work, people, products, and claims; a school needs the named campus, traditions, spaces, and programs. Never swap in a generic or newer model when the prompt names a specific one.
- Find **at least 30 distinct, verifiable details** that actually belong to the subject. Search current primary sources first: official product specifications/manuals and packaging, company/school sites and user-provided internal materials, origin/producer records, standards or research papers, archives and local cultural sources. Verify memorable claims and specs against a second reliable source where practical. Keep a source ledger with exact wording, source, date/version, and what it supports.
- If public information cannot supply 30 honest details, use the user's optional description, supplied photos, manual, packaging, or approved internal documents. Ask for the missing source material only when needed. Do not invent product features, company history, school traditions, coffee provenance, people, or places.
- Keep evidence and visual invention distinct. A generated image can interpret a real detail; it should not imply that a fictional feature is factual. Use user photos as visual references unless direct use is permitted. Do not remove watermarks.

## 2. Find the subject's recurring arc

The full look (timing curve, motif position and size, colour fields, type, motion, sound, quality gates) is specified in [`docs/STYLE.md`](docs/STYLE.md). Read it before writing prompts; it is the bar for every film.

Look across the real details for a shape that can recur naturally, then keep the camera and placement consistent so hard cuts feel like the same curve transforming. Examples:

- coffee: cup rim, crema ring, bean cross-section, grinder dial, pour-over cone;
- a camera: lens barrel, aperture blades, focus ring, filter, viewfinder, shutter dial;
- a company: product silhouette, package opening, wheel/handle, workspace lamps, a distinctive user-approved mark;
- a school: archways, clock face, track curve, auditorium proscenium, book or instrument forms;
- a city or landscape: domes, bridges, food surfaces, ice, rooflines, river bends.

The motif can be an arc, circle, arch, bowl, wheel, roofline, loop, or another repeated silhouette. Do not force a dome onto a subject whose real objects suggest a better shape. Do not use protected logos or proprietary designs beyond the rights and source images supplied or authorized by the user.

Then choose **one motif size for the film** from the subject, as in STYLE § 2: `full` when the round thing is the whole world of the shot (horizons, domes, stadiums), `large` for wheels and tables, `medium` for things held in hands, `small` for coins and eggs in a wider place, or exact numbers. Write it into `shots.json` as `"motif": {"size": "…"}` and use the same value for the guide and the sheet. It does not change within a film.

## 3. Write the cut before generating

- Build a 30–45-shot list for 20–30 seconds. Give every shot one different true detail, localized title, source/fact note, concrete single-image prompt, and camera/motion cue. Include enough visual variety that 30 facts do not become 30 near-identical pack shots.
- Follow the seven-part rhythm in STYLE § 1: opener, build, body, rush, **climax**, bridge, final. Open with the most surprising recognizable detail in the first half-second. Let the middle accelerate through match cuts into the climax, the biggest image of the film, placed **third from last** and made as a motion clip (fireworks, a skyline lighting up, a product reveal, a crowd). Then the short “THIS IS / 这就是” bridge and the longer final name reveal; the renderer lets the climax sink to black and the bridge rise out of it, then cuts to the name on the hit.
- Create an original 20–30 second score, or use music the requester has permission to use. Never reuse music or edit timing from another film. Analyze the actual score and align cuts to its transients and pulse.

## 4. Find and generate the pictures

Decide per shot: **found** or **generated** (STYLE § 3). Found pictures carry things that exist and read better real (landmarks, vehicles, the sky, period objects); generated stills carry the intimate and the specific. A typical film uses found pictures for a quarter to a third of its shots.

**Found pictures.** The requester's own photos come first. Otherwise search sources whose licence allows reuse, with no sign-in: the Wikimedia Commons API (`commons.wikimedia.org/w/api.php`, read `extmetadata.LicenseShortName`), Openverse (`api.openverse.org/v1/images/?q=…&license=cc0,pdm,by,by-sa`) and NASA images (`images-api.nasa.gov`, public domain). Keep only public domain, CC0, CC BY and CC BY-SA, plus anything the requester licensed. Record title, author, licence and link for each in a private `sources.json` beside the project; it does not go into the film or any public repository.

1. Download the original, at least 1600 px wide, into `work/assets/found/`.
2. Run `python3 scripts/arc_guide.py fit work/assets/found/*.jpg --size <film size> --out work/fit`. It proposes the round thing as an `arc` and draws a preview: the cyan half-circle is where it thinks the curve is, the yellow box is what the film will show.
3. Look at each preview once. If the circle is wrong, write the numbers yourself and check again with `--arc x,y,r`. Keep the photo only if `fit` says it **fills the frame** and is not enlarged much more than 1.5×, and none of these is true:
   - a brand name or logo can be read anywhere in the frame;
   - it is black-and-white or heavily tinted in a colour film;
   - the round thing is seen at a slant, so its outline is an oval and the cyan arc cuts across it;
   - it is flat, hazy or low in contrast next to the generated stills;
   - something in it belongs to another era or another country than the shot's story.
   
   When none passes, keep the generated still. Otherwise take a wider photo. A must-have photo that is too tight can be widened with `edit_image` (keep the photo exactly, extend its surroundings), then fitted again: say so in the notes.
4. In `shots.json` the shot's source becomes `{"type": "image", "src": "assets/found/….jpg", "arc": {"x": …, "y": …, "r": …}}`. Found video works the same way with `"type": "video"`.

**Generated stills.**

- Generate **one independent still per shot at the final frame ratio** (1920×1080 framing for 16:9 or 1080×1920 for 9:16). Keep lighting, camera distance, grain, motif placement, palette, and negative title area consistent; vary only the subject facts that matter.
- Do not make one 2×2 or 3×3 image and enlarge its cells for final use. Each panel gets only a fraction of the source pixels. If a contact sheet is unavoidable, crop its native pixels first, apply optional Real-ESRGAN after cropping, use restrained sharpening and a small push, and disclose that missing detail cannot be reliably restored. Generate single-shot hero stills at the requested ratio whenever possible.
- For identity-sensitive subjects, use allowed references and state invariants precisely: exact camera body/lens layout, product generation, brand color, building silhouette, label text, or package shape. For company/school scenes, avoid depicting identifiable staff or students without permission.
- Choose 4–5 shots for simple, readable physical action: steam, pouring, assembling, opening, rotating, skating, or another action that naturally belongs to the subject. Use one action per generated video shot, with a clear start/end state.
- Record model/provider, exact prompt, reference inputs, output, and credits spent. Keep the prompt ledger beside the manifest.

### On Flowith: the exact calls

On a Flowith cloud run, generate with the canvas tools exactly as below; these calls were run and checked on 2026-12-19 (the guide on three test stills: placement exact where the object can show the curve, quoted text correct, no faces). **Send only the fields shown. Leave every other field out: never send `""`.** An empty string is refused and nothing starts.

```jsonc
// Once: put the arc guide on the canvas (python3 scripts/arc_guide.py guide --size <film size> --out work, then upload arc-guide-16x9.png).
// One still per shot, composed on the guide: about 50 credits and a minute, 2720×1530.
edit_image {"title": "07 Red egg", "prompt": "<the shot> … Composition: the object's curved top edge sits exactly where the white half-disc is in image 1, same position and same size, centred low in the frame. Image 1 is only a layout guide: none of its grey or white may appear.", "sources": ["arc-guide-16x9.png"], "model": "gemini-nano-banana-3", "aspectRatio": "16:9", "resolution": "2k"}

// 4–5 motion shots from a still: about 320 credits for 4 s at 1080p, ready in 1–8 minutes.
generate_video {"title": "07 Red egg, hand closes", "prompt": "one action, … Static locked-off camera: keep exactly the framing of the start frame, no zoom, no pan, no reframing.", "model": "magi-2", "startFrame": "<the still's card ref>", "durationSeconds": 4, "resolution": "1080p", "generateAudio": false}

// The score: about 90–120 credits. Ask for 2 s more than the film; it can come back a little short.
// Describe the shape in seconds of the film: for 30 s, fullest at 24–26 s, drums stop at 26 s, one wide hit at 27.5 s.
generate_audio {"title": "Score", "prompt": "Original 32-second instrumental, 120 BPM, clear kick and percussion; builds steadily, fullest from 24 to 26 s, then the drums stop for a breath, one wide hit at 27.5 s with a long tail, …", "model": "bytedance/seed-audio-1.5", "kind": "music", "durationSeconds": 32}

// Every call answers at once with a taskId and a card ref. Wait for each one:
get_task {"taskId": "…", "waitSeconds": 50}
```

1. Generate **one** still first and look at it.
2. Then start all the other stills and the score together, without waiting between calls.
3. Wait on each `taskId` and download each result's `url` into `work/assets/` with `curl`. Render from those files.
4. Run `python3 scripts/arc_guide.py sheet work/assets/stills/* --size <film size>`. It draws the target arc in cyan on every still. Regenerate a still **once** only if its curve misses the arc, its printed text is wrong, a face shows, or it belongs to the wrong era. Do not polish anything else.
5. Use the still's `card` ref from step 1 as `startFrame` for the motion shots.
6. If a call is refused, its message names the field. Fix only that field and send the call again.
7. Pick a camera angle from which the object really shows the curve. A round table seen at table height is a flat line, so shoot it from above, or use the rim of the plate on it. Frame close enough that the curve fills the guide while the scene keeps true proportions: an egg in a baby's hand is a macro shot, not a giant egg.
8. Short printed words come out right when quoted exactly (`the cover reads exactly "结婚证"`). Keep paragraphs of text off the frame.
9. For real landmarks and products, add the reference photo cards to `sources` after the guide.
10. To show a found picture on the canvas, bring it in from its link: `write {"path": "found/15 train wheel.jpg", "url": "https://…"}`.
11. In the motion prompt, lock the camera (`static locked-off camera, keep exactly the framing of the start frame, no zoom, no pan`): the film has one camera of its own. The renderer lines each clip up on its still, steadies small drift and may enlarge it by up to 8 %. A clip the model zoomed or reframed beyond that is dropped and the shot shows its still; the render prints `Clips dropped for their stills: …`. If the climax or the opener is in that list, regenerate that clip **once** with the same prompt and render again; any other dropped clip simply stays a still.

## 5. Render in one command

Always render with `scripts/render.py`. **Do not write your own renderer or patch a copy for one film**: what a film needs is a field in `shots.json`, and a private renderer brings back exactly the shake, flicker and off-beat cuts this one removes. If something is truly missing, change `render.py` itself and say so.

Install Python dependencies and FFmpeg. Check the toolchain first with the code-only demo (no downloads, no outside media): `python3 scripts/make_demo.py && python3 scripts/render.py --language both`. Then run your project:

```bash
python3 scripts/render.py --shots work/shots.json --aspect 16:9 --language both,en --out work/outputs/film.mp4 --poster work/outputs/poster.jpg
```

`--language both,en` writes `film-both.mp4` and `film-en.mp4` in one pass. What the renderer does, in order:

1. Fits the score's tempo, finds its hit, lays out the seven parts and puts every cut on the beat grid (STYLE § 1).
2. Lays every picture on the motif: generated stills as composed, found pictures by their `arc`, clips onto their `still`. One picture per frame: a reframed clip gives way to its still, it is never pasted into it.
3. Steadies clips, runs one slow camera over the whole film, and levels brightness and colour between neighbours.
4. Adds the titles and the vignette, and encodes H.264 with the score.

It prints the beat, the number of cuts off the grid (should be 0), the hit frame, the clips it dropped for their stills and the brightness step at cuts, and writes them to `timing.json` (`sources` says per shot whether the clip or the still was used). Use `--dry-run` to see the timing and warnings before rendering.

The fields it reads, besides `title`, `source` and `outro`:

| Field | Where | Meaning |
| --- | --- | --- |
| `motif` | top | `{"size": "full" / "large" / "medium" / "small"}` or `{"radius": …, "baseline": …}` |
| `arc` | a shot's `source` | where a found picture's own circle is: `{"x", "y", "r"}` as fractions of its width/height/width |
| `still` | a video shot | the still the clip was made from; the clip is lined up on it, and the still is shown instead when the clip was reframed |
| `from` | a video shot's `source` | start time in the clip, seconds |
| `stabilize` | a video shot's `source` | `false` to leave a clip's camera alone |
| `beats` | a shot | fix this shot's length in beats (0.5, 1, 2, 3 …) |
| `rhythm` | top | holds in seconds: `{"climax": 2.4, "bridge": 1.4, "final": 2.6, "opener": 1.75, "dip": 0.5}`; `"climax": 0` turns the climax off, `"dip": 0` makes the ending hard cuts |
| `hit` | top | seconds where the final card starts, or `false` |
| `cutFrames` | top | your own cut list; snapped to the grid |
| `camera` | top | `{"push": 0.04, "overscan": 0.02}` |
| `grade` | top | `{"level": 0.6, "unify": 0.3}`; 0 turns either off |

## 6. Review and improve

- Inspect a contact sheet and encoded frames from the opening, a bright title area, fastest cuts, moving shots, and ending.
- Confirm the motif holds still across cuts, the render reports 0 cuts off the grid, bright-background titles remain legible, the named subject is recognizable and factually accurate, localized type has the right glyphs, English is at least 30 px in 1080p, and audio does not clip.
- Verify the duration is 20–30 seconds and the encoded dimensions match the chosen ratio. A successful encode does not replace visual review.
- In delivery notes, say which shots are found pictures and that their licences are recorded in the private `sources.json`. If none appear directly, say so. Keep the MIT code license separate from font, model-generated-media, music, and third-party asset terms.
