#!/usr/bin/env python3
"""Arc placement, made checkable.

    python3 scripts/arc_guide.py guide [--out work]          # arc-guide-16x9.png and arc-guide-9x16.png
    python3 scripts/arc_guide.py sheet work/assets/*.jpg      # contact sheet with the target arc drawn on every still

Give the guide to the image model as its first reference (edit_image `sources`) and ask for the object's curve to sit
on the white half-disc: the model then puts the motif in the same spot, at the same size, in every shot. The sheet
shows at a glance which stills missed it. Geometry is docs/STYLE.md section 2 and matches scripts/make_demo.py.
"""
from __future__ import annotations
import argparse, math
from pathlib import Path
from PIL import Image, ImageDraw

def geometry(w: int, h: int) -> tuple[float, float, float]:
    """Centre x, baseline y and radius of the motif for a frame."""
    portrait = h > w
    return w / 2, h * (.80 if portrait else .86), w * (.36 if portrait else .235)

def guide(w: int, h: int) -> Image.Image:
    img = Image.new('RGB', (w, h), (128, 128, 128))
    d = ImageDraw.Draw(img)
    cx, by, r = geometry(w, h)
    d.pieslice((cx - r, by - r, cx + r, by + r), 180, 360, fill=(236, 236, 236))
    d.line((0, by, w, by), fill=(90, 90, 90), width=3)
    return img

def sheet(paths: list[Path], out: Path, cell_w: int = 480) -> None:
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
        cx, by, r = geometry(cell_w, cell_h)
        g.arc((cx - r, by - r, cx + r, by + r), 180, 360, fill=(0, 255, 255), width=2)
        x, y = (i % cols) * cell_w, (i // cols) * (cell_h + 28)
        board.paste(im, (x, y))
        d.text((x + 6, y + cell_h + 6), p.stem[:40], fill=(220, 220, 220))
    board.save(out, quality=90)
    print(f'{out}: {len(ims)} stills, target arc in cyan')

def main() -> int:
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    sub = p.add_subparsers(dest='cmd', required=True)
    g = sub.add_parser('guide'); g.add_argument('--out', default='.')
    s = sub.add_parser('sheet'); s.add_argument('stills', nargs='+'); s.add_argument('--out', default='arc-check.jpg')
    a = p.parse_args()
    if a.cmd == 'guide':
        out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
        for (w, h), name in (((1920, 1080), 'arc-guide-16x9.png'), ((1080, 1920), 'arc-guide-9x16.png')):
            guide(w, h).save(out / name); print(out / name)
    else:
        sheet([Path(x) for x in a.stills], Path(a.out))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
