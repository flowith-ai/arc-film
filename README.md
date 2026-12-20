# arc-film

English · [中文](README.zh-CN.md)

<p align="center"><img src="docs/harbin.gif" width="800" alt="Harbin, made with arc-film"></p>

**Type one word, get a 20–30 second promo film.** It works for a city, a school, a company, a product, or anything you love. The agent finds 30+ real details and puts each one on the same arc, mixing real photos with generated stills. It writes new music and cuts faster and faster, every cut on the beat.

- **One click on Flowith**: https://flowith.io/community/arc-film-one-word-one-promo-film
- Made on [Flowith](https://flowith.io) with Codex (GPT-6.3 Astra), Nano Banana 3, Magi-2 and Seed Audio 1.5.

What is inside:

- **An agent skill**, [`SKILL.md`](SKILL.md): research, the motif, the shot list, image and motion generation, and delivery checks.
- **A style spec**, [`docs/STYLE.md`](docs/STYLE.md): the timing curve, motif size per subject, real and generated pictures, colour, type, motion, sound and quality gates.
- **A one-command renderer**, `scripts/render.py`. It fits the score's tempo, puts every cut on the beat grid and the final card on the hit, lines every picture up on the motif, runs one slow camera over the whole film, levels neighbouring shots so fast cuts do not flash, keeps titles readable and exports H.264 in 16:9 or 9:16.
- **Arc placement you can check**, `scripts/arc_guide.py`. It draws a layout guide at the film's motif size for the image model to compose on, a contact sheet with the target arc drawn on every still, and `fit`, which finds the round thing in a real photo so the renderer can line it up.
- **A code-only demo**, `scripts/make_demo.py`. It draws 32 arc frames and composes an original score in code, so you can try everything without any outside media.

## Quick start

You need Python 3.10+, FFmpeg with `libx264`, NumPy, Pillow and OpenCV, plus a CJK serif font and a Latin sans font. On Debian or Ubuntu:

```bash
sudo apt-get install ffmpeg fonts-noto-cjk fonts-inter
python3 -m pip install -r requirements.txt
```

Render the demo. It takes under a minute and downloads nothing:

```bash
python3 scripts/make_demo.py
python3 scripts/render.py --language both                    # 16:9, Chinese + English line
python3 scripts/render.py --aspect 9:16 --language en        # vertical, English
```

The films go to `examples/demo/outputs/`.

**Fonts.** The renderer looks in this order:
1. `ARC_FILM_CJK_FONT` / `ARC_FILM_LATIN_FONT`
2. font files you drop into `fonts/`
3. fontconfig
4. common system paths (Noto Serif CJK, Songti, Inter, Helvetica, DejaVu)

Variable fonts are pinned to a readable weight.

## Make your own film

1. Create `examples/<your-project>/` with an `assets/` folder.
2. Research 30+ true details and pick the subject's own recurring shape. [`SKILL.md`](SKILL.md) walks an agent through it; [`docs/STYLE.md`](docs/STYLE.md) is the bar.
3. Choose one motif size for the film (`full`, `large`, `medium`, `small`, or numbers). Use licensed real photos where the thing exists, lined up with `arc_guide.py fit`, and generate one still per shot at the final ratio for the rest. Add 4–5 short action clips and an original 20–30 s score.
4. Write `shots.json` (format below), then render:

```bash
python3 scripts/render.py --shots examples/<your-project>/shots.json --aspect 16:9 --language both,en --out film.mp4 --poster poster.jpg
```

**Options:**
- `--language`: `zh` (Chinese only), `en` (English only) or `both` (Chinese title with an English line). A list such as `both,en` writes one film per language in one pass.
- `--poster`: also saves a still of the final card.
- `--dry-run`: checks every file and prints the beat grid and cut plan without rendering.
- `--crf`: sets H.264 quality. The default is 18.

### `shots.json`

```json
{
  "project": "your-project",
  "durationSeconds": 22,
  "fps": 30,
  "music": "assets/score.wav",
  "motif": {"size": "medium"},
  "shots": [
    {
      "id": "01",
      "title": {"zh": "初雪", "en": "FIRST SNOW"},
      "source": {"type": "image", "src": "assets/01.jpg", "sourceVertical": "assets/01-vertical.jpg"},
      "prompt": "Macro frost crystals crest one clean arc, centred low in frame, on a cobalt field.",
      "title_area": [0.22, 0.12, 0.56, 0.17]
    },
    {
      "id": "02",
      "title": {"zh": "倒茶", "en": "POURING TEA"},
      "source": {"type": "video", "src": "assets/pour.mp4", "from": 1.4},
      "still": "assets/02.jpg"
    },
    {
      "id": "03",
      "title": {"zh": "老桥", "en": "OLD BRIDGE"},
      "source": {"type": "image", "src": "assets/found/bridge.jpg", "arc": {"x": 0.48, "y": 0.71, "r": 0.18}}
    }
  ]
}
```

- `motif` is the film's one motif size: `full`, `large`, `medium` (default), `small`, or `{"radius": …, "baseline": …}`.
- `sourceVertical` is used for 9:16 renders.
- `from` is the offset into a video clip, in seconds. `still` is the image the clip was made from: the clip is lined up on it.
- `arc` tells where a found picture's own circle is (fractions of its width, height, width); `arc_guide.py fit` proposes it.
- The last three shots are the climax, the bridge and the final card: put the biggest image third from last. `rhythm` changes their holds (seconds). `beats` fixes one shot's length in beats; `hit` (seconds, or `false`) pins the final card; `cutFrames` is your own cut list, snapped to the beat grid.
- `camera` (`push`, `overscan`) and `grade` (`level`, `unify`) tune the one camera and the levelling. See [`SKILL.md`](SKILL.md) § 5.
- Mark the last shot with `"outro": true` to get the larger final card.
- An optional `crop` (`[x, y, w, h]`, normalised) is applied before any resampling. `--superres` can call an installed `realesrgan-ncnn-vulkan`. Generating native frames is always sharper than enlarging crops.
- `examples/demo/shots.json` is a complete working manifest.

## How it works

- **Beat:** spectral-flux onsets and an autocorrelation tempo estimate (120 BPM prior, half-time correction), then a least-squares fit of period and phase to the onset peaks, so the grid stays within a few milliseconds over 30 seconds.
- **Hit:** the first strong step up in loudness after the score's breath, near the end, starts the final card.
- **Cuts:** seven parts in order: opener, build (2 beats a shot), body (1 beat), rush (half a beat), a held climax (about 2.4 s, the biggest image) that sinks to black, the bridge rising out of it in the score's breath, and the final card on the hit. Every other change is a hard cut; two pictures are never on screen at once, and a clip reframed by the video model gives way to its still instead of being pasted into it. Dynamic programming over the beat grid places every cut on a beat, or a half-beat in the rush, preferring strong accents.
- **Picture:** every source is mapped onto the motif by one affine warp per frame: stills as composed, found photos by their own circle, clips onto their still (feature matching), with the clip's camera wobble removed. One very slow push, anchored on the motif, is shared by every shot, so the arc never moves at a cut. Large stills are pre-shrunk once, so fine textures do not shimmer.
- **Grade:** per-shot tone curves pull each shot's brightness and colour toward its neighbours, so fast cuts do not flash. Black and white stay put. A light vignette is applied throughout.
- **Titles:** each title zone is measured and darkened with a smoothstep gradient. Pillow draws the titles and FFmpeg encodes picture and score together.
- **Checks:** sources that are too small for the frame raise a warning before rendering.

Run the tests with `python3 -m unittest discover -s tests -v`. They cover beat-grid cuts, hit detection, levelling, photo alignment, the camera, motif sizes, title contrast, tempo detection and an end-to-end plan of the demo.

## Example

[`examples/harbin/outputs/`](examples/harbin/outputs) holds the finished Harbin film in Chinese and English: 39 shots, 20 seconds, made on Flowith with this skill. Only the finished films are published.

## Run it on Flowith

The same skill runs as a Flowith Community template. Type one word in "What to film" and press Remix. The agent researches, generates the stills, motion and music, and renders the film on a cloud machine: https://flowith.io/community/arc-film-one-word-one-promo-film

## License

- **Code and documentation:** MIT, see [`LICENSE`](LICENSE).
- **Harbin example films:** generated with Flowith models (Nano Banana 3, Magi-2, Seed Audio). They are not covered by the MIT license; use them as allowed by those services' terms.
- **Demo frames and score:** produced by `scripts/make_demo.py` on your machine, so they are yours.
- **Fonts:** not bundled. Noto Serif CJK and Inter are under the SIL Open Font License 1.1; see [`fonts/README.md`](fonts/README.md). Runtime dependency notices are in [`THIRD-PARTY-LICENSES.md`](THIRD-PARTY-LICENSES.md).

## Contributors

<a href="https://github.com/MBreakduGA"><img src="https://github.com/MBreakduGA.png" width="60" alt="MBreakduGA"></a>

- [@MBreakduGA](https://github.com/MBreakduGA)
