# arc-film skill for creative agents

Use this workflow for a 20–30 second film about **anything**: a city, school, company, product, coffee, camera, organization, person, craft, or idea. The arc is a visual editing device; it does not constrain the subject to travel or places.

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
