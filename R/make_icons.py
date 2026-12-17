"""Remake the SVG icons in icons/ from the site font (Atkinson Hyperlegible Next, weight 800).
Run in a container: pip install fonttools brotli, then
    python make_icons.py fonts/atkinson-hyperlegible-next-latin.woff2 icons
PNG sizes and the favicon set are made from the SVGs with ImageMagick."""
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

font_path, out = sys.argv[1], sys.argv[2]
f = TTFont(font_path)
if "fvar" in f:
    f = instantiateVariableFont(f, {"wght": 800})
gs, cmap = f.getGlyphSet(), f.getBestCmap()
BLUE = "#0072B2"


def word(text, box_w, box_h, cx, cy, gap=0.04):
    """Glyph outlines for text, scaled to fit box_w x box_h, centred on (cx, cy)."""
    names = [cmap[ord(ch)] for ch in text]
    # measure
    x, parts = 0, []
    for n in names:
        parts.append((n, x))
        x += gs[n].width
    total = x + gap * f["head"].unitsPerEm * (len(names) - 1)
    bp = BoundsPen(gs)
    xoff = 0
    for i, (n, _) in enumerate(parts):
        tp = TransformPen(bp, (1, 0, 0, 1, xoff, 0))
        gs[n].draw(tp)
        xoff += gs[n].width + gap * f["head"].unitsPerEm
    x0, y0, x1, y1 = bp.bounds
    s = min(box_w / (x1 - x0), box_h / (y1 - y0))
    pen = SVGPathPen(gs)
    xoff = 0
    for n, _ in parts:
        # flip y, scale, centre
        tx = cx - s * ((x0 + x1) / 2) + s * xoff
        ty = cy + s * ((y0 + y1) / 2)
        tp = TransformPen(pen, (s, 0, 0, -s, tx, ty))
        gs[n].draw(tp)
        xoff += gs[n].width + gap * f["head"].unitsPerEm
    return pen.getCommands()


def svg(body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">{body}</svg>\n'


designs = {
    "rw-ring": svg(f'<rect width="64" height="64" fill="{BLUE}"/><circle cx="32" cy="32" r="27" fill="#fff"/>'
                   f'<path d="{word("RW", 34, 20, 32, 32)}" fill="#000"/>'),
    "r-square": svg(f'<rect width="64" height="64" rx="12" fill="{BLUE}"/>'
                    f'<path d="{word("R", 40, 40, 32, 32)}" fill="#fff"/>'),
    "rw-circle": svg(f'<circle cx="32" cy="32" r="32" fill="{BLUE}"/>'
                     f'<path d="{word("RW", 42, 24, 32, 32)}" fill="#fff"/>'),
}
for name, s in designs.items():
    open(f"{out}/{name}.svg", "w").write(s)
print("wrote", ", ".join(designs))
