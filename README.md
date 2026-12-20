# arc-film

English · [中文](README.zh-CN.md)

<p align="center"><img src="docs/harbin.gif" width="800" alt="Harbin, made with arc-film"></p>

**Type one word, get a 20–30 second promo film.** It works for a city, a school, a company, a product, or anything you love. The agent finds 30+ real details and shoots each one as the same arc. It writes new music and cuts faster and faster on the beat.

- **One click on Flowith**: https://flowith.io/community/arc-film-one-word-one-promo-film
- Made on [Flowith](https://flowith.io) with Codex (GPT-6.3 Astra), Nano Banana 3, Magi-2 and Seed Audio 1.5.

What is inside:

- **An agent skill**, [`SKILL.md`](SKILL.md): research, the motif, the shot list, image and motion generation, and delivery checks.
- **A style spec**, [`docs/STYLE.md`](docs/STYLE.md): the timing curve, motif placement, colour, type, motion, sound and quality gates.
- **A one-command renderer**, `scripts/render.py`. It reads the beat of the score, places 30–45 cuts on it, moves every still, keeps titles readable and exports H.264 in 16:9 or 9:16.
- **Arc placement you can check**, `scripts/arc_guide.py`. It draws a layout guide the image model composes on, so the motif lands in the same spot in every shot, and a contact sheet with the target arc drawn on every still.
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
3. Generate one still per shot at the final ratio. Add 4–5 short action clips and an original 20–30 s score.
4. Write `shots.json` (format below), then render:

```bash
python3 scripts/render.py --shots examples/<your-project>/shots.json --aspect 16:9 --language both --out film.mp4
```

**Options:**
- `--language`: `zh` (Chinese only), `en` (English only) or `both` (Chinese title with an English line).
- `--dry-run`: checks every file and prints the beat grid and cut plan without rendering.
- `--crf`: sets H.264 quality. The default is 18.

### `shots.json`

```json
{
  "project": "your-project",
  "durationSeconds": 22,
  "fps": 30,
  "music": "assets/score.wav",
  "shots": [
    {
      "id": "01",
      "title": {"zh": "初雪", "en": "FIRST SNOW"},
      "source": {"type": "image", "src": "assets/01.jpg", "sourceVertical": "assets/01-vertical.jpg"},
      "prompt": "Macro frost crystals crest one clean arc, centred low in frame, on a cobalt field.",
      "motion": "push-in",
      "title_area": [0.22, 0.12, 0.56, 0.17]
    },
    {
      "id": "02",
      "title": {"zh": "倒茶", "en": "POURING TEA"},
      "source": {"type": "video", "src": "assets/pour.mp4", "from": 1.4}
    }
  ]
}
```

- `sourceVertical` is used for 9:16 renders.
- `from` is the offset into a video clip, in seconds.
- `motion` is `push-in`, `drift-left` or `drift-right`.
- Mark the last shot with `"outro": true` to get the larger final card.
- An optional `crop` (`[x, y, w, h]`, normalised) is applied before any resampling. `--superres` can call an installed `realesrgan-ncnn-vulkan`. Generating native frames is always sharper than enlarging crops.
- `examples/demo/shots.json` is a complete working manifest.

## How it works

- **Beat:** spectral-flux onsets plus an autocorrelation tempo estimate, with a 120 BPM prior and half-time correction, give the score's beat grid.
- **Cuts:** constrained dynamic programming places every cut near a strong accent. It follows the hold–build–rush–reveal curve from the style spec and never cuts shorter than 5 frames.
- **Picture:** stills get an eased push and drift on every frame; clips play from their offset. A light vignette is applied throughout.
- **Titles:** each title zone is measured and darkened with a smoothstep gradient. Pillow draws the titles and FFmpeg encodes picture and score together.
- **Checks:** sources that are too small for the frame raise a warning before rendering.

Run the tests with `python3 -m unittest discover -s tests -v`. They cover cut planning, title contrast, tempo detection and an end-to-end plan of the demo.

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
