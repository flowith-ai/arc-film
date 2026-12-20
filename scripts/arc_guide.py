#!/usr/bin/env python3
"""Arc placement, made checkable.

    python3 scripts/arc_guide.py guide [--size medium] [--out work]    # arc-guide-16x9.png and arc-guide-9x16.png
    python3 scripts/arc_guide.py sheet work/assets/*.jpg [--size medium] # contact sheet, target arc on every still
    python3 scripts/arc_guide.py fit photo.jpg [--out fit.jpg] [--arc x,y,r]  # find (or check) the round thing in a photo

One film, one motif size, chosen from the subject (docs/STYLE.md section 2): `full` when the subject is a horizon,
a dome, a stadium, a sunrise; `large` for a wheel, a table, a drum; `medium` for things held in two hands; `small`
for a coin, an egg, a button. Or exact numbers: `--size 0.30,0.84` is a radius of 30 % of the frame width with the
baseline at 84 % of the frame height. Write the same value into shots.json as "motif": {"size": …}.

Give the guide to the image model as its first reference (edit_image `sources`) and ask for the object's curve to sit
on the white half-disc: the model then puts the motif in the same spot, at the same size, in every shot. The sheet
shows at a glance which stills missed it. `fit` proposes where the round thing sits in a found photo, as the `arc`
the renderer uses to line that photo up with the film's motif.
"""
from __future__ import annotations
import argparse, json, math
from pathlib import Path
from typing import Any
from PIL import Image, ImageDraw

# (radius as a fraction of the frame width, baseline as a fraction of the frame height)
SIZES: dict[str, dict[str, tuple[float, float]]] = {
    'landscape': {'full': (.50, 1.00), 'large': (.36, .94), 'medium': (.235, .86), 'small': (.15, .80)},
    'portrait': {'full': (.50, .78), 'large': (.42, .80), 'medium': (.36, .80), 'small': (.24, .74)},
}

def motif_fractions(size: Any = 'medium', portrait: bool = False) -> tuple[float, float]:
    """(radius / width, baseline / height) from a preset name, an 'r,b' string, an [r, b] pair, or a dict with
    'size' and/or 'radius' and 'baseline'."""
    if size is None or size == '':
        size = 'medium'
    if isinstance(size, dict):
        base = motif_fractions(size.get('size', 'medium'), portrait)
        r, b = float(size.get('radius', base[0])), float(size.get('baseline', base[1]))
    elif isinstance(size, (list, tuple)):
        r, b = float(size[0]), float(size[1])
    elif isinstance(size, str) and ',' in size:
        r, b = (float(v) for v in size.split(','))
    elif isinstance(size, str):
        table = SIZES['portrait' if portrait else 'landscape']
        if size not in table:
            raise ValueError(f'Unknown motif size {size!r}: use one of {", ".join(table)} or "radius,baseline".')
        return table[size]
    else:
        raise ValueError(f'Unknown motif size {size!r}.')
    if not (.03 <= r <= .9 and .2 <= b <= 1.2):
        raise ValueError(f'Motif radius {r} or baseline {b} lies outside the frame.')
    return r, b

def geometry(w: int, h: int, size: Any = 'medium') -> tuple[float, float, float]:
    """Centre x, baseline y and radius of the motif for a frame."""
    r, b = motif_fractions(size, h > w)
    return w / 2, h * b, w * r

def guide(w: int, h: int, size: Any = 'medium') -> Image.Image:
    img = Image.new('RGB', (w, h), (128, 128, 128))
    d = ImageDraw.Draw(img)
    cx, by, r = geometry(w, h, size)
    d.pieslice((cx - r, by - r, cx + r, by + r), 180, 360, fill=(236, 236, 236))
    d.line((0, by, w, by), fill=(90, 90, 90), width=3)
    return img

def sheet(paths: list[Path], out: Path, size: Any = 'medium', cell_w: int = 480) -> None:
    ims = [Image.open(p).convert('RGB') for p in paths]
    if not ims:
        raise SystemExit('no stills given')
    w0, h0 = ims[0].size
    cell_h = round(cell_w * h0 / w0)
    cols = 4 if w0 >= h0 else 6
    rows = math.ceil(len(ims) / cols)
    board = Image.new('RGB', (cols * cell_w, rows * (cell_h + 28)), (16, 16, 16))
    d = ImageDraw.Draw(board)
    for i, (p, im) in enumerate(zip(paths, ims)):
        im = im.resize((cell_w, cell_h))
        g = ImageDraw.Draw(im)
        cx, by, r = geometry(cell_w, cell_h, size)
        g.arc((cx - r, by - r, cx + r, by + r), 180, 360, fill=(0, 255, 255), width=2)
        x, y = (i % cols) * cell_w, (i // cols) * (cell_h + 28)
        board.paste(im, (x, y))
        d.text((x + 6, y + cell_h + 6), p.stem[:40], fill=(220, 220, 220))
    board.save(out, quality=90)
    print(f'{out}: {len(ims)} stills, target arc in cyan')

def fit(path: Path, out: Path | None = None, arc: dict[str, float] | None = None, size: Any = 'medium',
        frame: tuple[int, int] = (1920, 1080)) -> dict[str, float] | None:
    """Propose the round thing in a photo as a renderer `arc`: x and y are its centre (the baseline of the half-disc)
    as fractions of the photo's width and height, r its radius as a fraction of the width. Candidates are scored by
    how much of their upper half actually runs along an edge in the photo. Always look at the preview: when it
    picked the wrong circle, give the numbers yourself with --arc x,y,r and look again."""
    import cv2, numpy as np
    im = Image.open(path).convert('RGB')
    w, h = im.size
    if arc is None:
        k = 1000 / max(w, h)
        small = np.asarray(im.resize((max(1, round(w * k)), max(1, round(h * k)))))
        gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
        sh, sw = gray.shape
        edges = cv2.dilate(cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 1.4), 50, 140), np.ones((5, 5), np.uint8)) > 0
        cands = []
        for param2 in (70, 55, 42, 32):
            c = cv2.HoughCircles(cv2.medianBlur(gray, 5), cv2.HOUGH_GRADIENT, dp=1.0, minDist=8, param1=140,
                                 param2=param2, minRadius=round(min(sw, sh) * .10), maxRadius=round(max(sw, sh) * .75))
            if c is not None:
                cands.extend(c[0][:40].tolist())
        best, found = 0.0, None
        ang = np.linspace(np.pi, 2 * np.pi, 240)  # the upper half: the part the film shows
        for x, y, r in cands:
            px, py = np.round(x + r * np.cos(ang)).astype(int), np.round(y + r * np.sin(ang)).astype(int)
            ok = (px >= 0) & (px < sw) & (py >= 0) & (py < sh)
            if ok.mean() < .6:
                continue
            support = float(edges[py[ok], px[ok]].mean()) * ok.mean()
            score = support * (.6 + r / max(sw, sh))
            if score > best:
                best, found = score, (x / k, y / k, r / k, support)
        if found is None or found[3] < .45:
            print(f'{path}: no clear circle; write the arc by hand with --arc x,y,r and check the preview')
            return None
        x, y, r, support = found
        arc = {'x': round(x / w, 4), 'y': round(y / h, 4), 'r': round(r / w, 4)}
        note = f'edge support {support:.0%}'
    else:
        x, y, r = arc['x'] * w, arc['y'] * h, arc['r'] * w
        note = 'as given'
    # What the film will show of this photo once its circle sits on the motif (yellow box in the preview).
    W, H = frame
    mx, my, mr = geometry(W, H, size)
    s = mr / r
    box = (x - mx / s, y - my / s, x + (W - mx) / s, y + (H - my) / s)
    short = {'left': -box[0] / w, 'top': -box[1] / h, 'right': (box[2] - w) / w, 'bottom': (box[3] - h) / h}
    short = {k: v for k, v in short.items() if v > .005}
    fills = 'fills the frame' if not short else 'falls short ' + ', '.join(f'{k} {v:.0%}' for k, v in short.items()) + \
        ' of its own size: pick a wider photo or extend it (canvas expand) and fit again'
    note += f'; at {W}x{H} {size if isinstance(size, str) else "custom"} it is enlarged x{s:.2f} and {fills}'
    if s > 1.6:
        note += '; enlarged a lot, will look soft'
    if out:
        prev = im.copy(); d = ImageDraw.Draw(prev)
        lw = max(3, round(w / 400))
        d.rectangle(box, outline=(255, 214, 0), width=lw)
        d.arc((x - r, y - r, x + r, y + r), 180, 360, fill=(0, 255, 255), width=lw)
        d.arc((x - r, y - r, x + r, y + r), 0, 180, fill=(0, 120, 120), width=max(1, lw // 2))
        d.line((x - r * 1.15, y, x + r * 1.15, y), fill=(0, 255, 255), width=lw)
        prev.thumbnail((1600, 1600)); prev.save(out, quality=88)
    print(json.dumps({'arc': arc}), f'# {path.name}: radius {r:.0f}px of {w}px, {note}' + (f'; preview {out}' if out else ''))
    return arc

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('guide'); g.add_argument('--out', default='.'); g.add_argument('--size', default='medium')
    s = sub.add_parser('sheet'); s.add_argument('stills', nargs='+'); s.add_argument('--out', default='arc-check.jpg')
    s.add_argument('--size', default='medium')
    f = sub.add_parser('fit'); f.add_argument('photos', nargs='+')
    f.add_argument('--out', help='preview file (one photo) or directory')
    f.add_argument('--arc', help='check a hand-written arc "x,y,r" instead of searching')
    f.add_argument('--size', default='medium', help="the film's motif size")
    f.add_argument('--aspect', choices=['16:9', '9:16'], default='16:9')
    a = p.parse_args()
    if a.cmd == 'guide':
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for (w, h), name in (((1920, 1080), 'arc-guide-16x9.png'), ((1080, 1920), 'arc-guide-9x16.png')):
            guide(w, h, a.size).save(out / name); print(out / name)
    elif a.cmd == 'sheet':
        sheet([Path(x) for x in a.stills], Path(a.out), a.size)
    else:
        for photo in map(Path, a.photos):
            out = None
            if a.out:
                out = Path(a.out)
                if len(a.photos) > 1 or out.is_dir() or not out.suffix:
                    out.mkdir(parents=True, exist_ok=True); out = out / f'{photo.stem}.fit.jpg'
            given = None
            if a.arc:
                x, y, r = (float(v) for v in a.arc.split(','))
                given = {'x': x, 'y': y, 'r': r}
            fit(photo, out, given, a.size, (1920, 1080) if a.aspect == '16:9' else (1080, 1920))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
