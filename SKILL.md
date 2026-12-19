# arc-film skill for creative agents

Use this workflow for a 20–30 second film about **anything**: a city, school, company, product, coffee, camera, organization, person, craft, or idea. The arc is a visual editing device; it does not constrain the subject to travel or places.

## Time budget (about 2 hours)

| By | Done |
| --- | --- |
| 30 min | Research, the motif and the full shot list (`shots.json` draft) |
| 40 min | The first still generated and checked |
| 75 min | Every still and the score |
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

## 3. Write the cut before generating

- Build a 30–45-shot list for 20–30 seconds. Give every shot one different true detail, localized title, source/fact note, concrete single-image prompt, and camera/motion cue. Include enough visual variety that 30 facts do not become 30 near-identical pack shots.
- Open with the most surprising recognizable detail in the first half-second. Let the middle accelerate through match cuts, then use a short “THIS IS / 这就是” bridge and a longer final subject/name reveal.
- Create an original 20–30 second score, or use music the requester has permission to use. Never reuse music or edit timing from another film. Analyze the actual score and align cuts to its transients and pulse.

## 4. Generate image and motion assets

- Generate **one independent still per shot at the final frame ratio** (1920×1080 framing for 16:9 or 1080×1920 for 9:16). Keep lighting, camera distance, grain, motif placement, palette, and negative title area consistent; vary only the subject facts that matter.
- Do not make one 2×2 or 3×3 image and enlarge its cells for final use. Each panel gets only a fraction of the source pixels. If a contact sheet is unavoidable, crop its native pixels first, apply optional Real-ESRGAN after cropping, use restrained sharpening and a small push, and disclose that missing detail cannot be reliably restored. Generate single-shot hero stills at the requested ratio whenever possible.
- For identity-sensitive subjects, use allowed references and state invariants precisely: exact camera body/lens layout, product generation, brand color, building silhouette, label text, or package shape. For company/school scenes, avoid depicting identifiable staff or students without permission.
- Choose 4–5 shots for simple, readable physical action: steam, pouring, assembling, opening, rotating, skating, or another action that naturally belongs to the subject. Use one action per generated video shot, with a clear start/end state.
- Record model/provider, exact prompt, reference inputs, output, and credits spent. Keep the prompt ledger beside the manifest.

### On Flowith: the exact calls

On a Flowith cloud run, generate with the canvas tools exactly as below; these calls were run and checked on 2026-12-19. **Send only the fields shown. Leave every other field out: never send `""`.** An empty string is refused and nothing starts.

```jsonc
// One still per shot: about 50 credits and a minute, 2720×1530. For 9:16 use "aspectRatio": "9:16".
generate_image {"title": "07 Red egg", "prompt": "…", "model": "gemini-nano-banana-3", "aspectRatio": "16:9", "resolution": "2k"}

// 4–5 motion shots from a still: about 320 credits for 4 s at 1080p, ready in 1–8 minutes.
generate_video {"title": "07 Red egg, hand closes", "prompt": "one action, …", "model": "magi-2", "startFrame": "<the still's card ref>", "durationSeconds": 4, "resolution": "1080p", "generateAudio": false}

// The score: about 90 credits. Ask for 2 s more than the film; it can come back a little short.
generate_audio {"title": "Score", "prompt": "Original 24-second instrumental, 120 BPM, clear kick and percussion, …", "model": "bytedance/seed-audio-1.5", "kind": "music", "durationSeconds": 24}

// Every call answers at once with a taskId and a card ref. Wait for each one:
get_task {"taskId": "…", "waitSeconds": 50}
```

1. Generate **one** still first and look at it.
2. Then start all the other stills and the score together, without waiting between calls.
3. Wait on each `taskId` and download each result's `url` into `work/assets/` with `curl`. Render from those files.
4. Use the still's `card` ref from step 1 as `startFrame` for the motion shots.
5. If a call is refused, its message names the field. Fix only that field and send the call again.
6. For real landmarks and products, use `edit_image` with the reference photo cards as `sources`. `generate_image` cannot see pictures.

## 5. Render in one command

Install Python dependencies and FFmpeg. Check the toolchain first with the code-only demo (no downloads, no outside media): `python3 scripts/make_demo.py && python3 scripts/render.py --language both`. Then run your project:

```bash
python3 scripts/render.py --shots examples/your-project/shots.json --aspect 16:9 --language zh --out examples/your-project/outputs/film.mp4
```

The command validates files, decodes the score, estimates a pulse, finds spectral-flux accents, and assigns ordered cuts near them while preserving a longer ending. OpenCV moves through video actions and still frames; each still receives a nonzero eased push/pan. It samples each title region for brightness and darkens that area automatically when the type needs more contrast. Pillow draws Chinese/English titles; FFmpeg exports H.264 with the score. Use `--aspect 9:16` with native portrait sources, `--language en` for English, or `--language both` for a two-line bilingual title. Use `--dry-run` to review timing, resolution, and missing-source warnings before rendering.

## 6. Review and improve

- Inspect a contact sheet and encoded frames from the opening, a bright title area, fastest cuts, moving shots, and ending.
- Confirm every still visibly moves, bright-background titles remain legible, the named subject is recognizable and factually accurate, localized type has the right glyphs, English is at least 30 px in 1080p, and audio does not clip.
- Verify the duration is 20–30 seconds and the encoded dimensions match the chosen ratio. A successful encode does not replace visual review.
- In delivery notes, list direct-use photos with provenance. If none appear directly, say so. Keep the MIT code license separate from font, model-generated-media, music, and third-party asset terms.
