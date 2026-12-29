#!/usr/bin/env python3
"""Draws the profile banner and crops the game art into assets/.

    pip install fonttools brotli uharfbuzz pillow
    python3 tools/make-assets.py <nikooiko.github.io checkout> <dtptech.studio checkout>

Type is outlined, because GitHub does not load web fonts inside SVG images.
Colours: brand/tokens.json in dtptech.studio. Mark: "Cut", docs/brand/ in nikooiko.github.io.
"""
import io
import json
import re
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

site, studio = Path(sys.argv[1]), Path(sys.argv[2])
out = Path(__file__).resolve().parent.parent / "assets"
W, H, PAD = 1280, 440, 64


def load(name):
    font = TTFont(site / "src/fonts" / name)
    axes = {a.axisTag: a for a in font["fvar"].axes}
    pins = {"wght": 400} if "wght" in axes else {}
    if "opsz" in axes:
        pins["opsz"] = axes["opsz"].maxValue  # display cut: this type is set large
    font = instantiateVariableFont(font, pins)
    font.flavor = None
    data = io.BytesIO()
    font.save(data)
    return font, hb.Font(hb.Face(data.getvalue()))


def outline(face, text, x, y, size, tracking):
    font, shaper = face
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(shaper, buf)
    scale = size / font["head"].unitsPerEm
    glyphs = font.getGlyphSet()
    pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        shift = (scale, 0, 0, -scale, x + pos.x_offset * scale, y)
        glyphs[font.getGlyphName(info.codepoint)].draw(TransformPen(pen, shift))
        x += pos.x_advance * scale + tracking * size
    return pen.getCommands()


roman, italic = load("newsreader.woff2"), load("newsreader-italic.woff2")
name = outline(roman, "Nikos", PAD - 4, 160, 148, -0.02) + outline(
    roman, "Oikonomou", PAD - 4, 290, 148, -0.02
)
role = outline(italic, "Software engineer and engineering leader", PAD, 376, 46, -0.005)
mark = (site / "docs/brand/mark.svg").read_text()
mark = re.search(r"<defs>.*</defs>", mark)[0] + re.search(r"<g fill.*</g>", mark)[0]

tokens = json.loads((studio / "brand/tokens.json").read_text())
for scheme, colors in (("light", tokens["color"]), ("dark", tokens["scheme"]["dark"])):
    paper, ink, muted = (colors[k]["value"] for k in ("paper", "ink", "muted"))
    drawn = re.sub(r'<g fill="#\w+"', f'<g fill="{ink}"', mark)
    (out / f"banner-{scheme}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"'
        f' role="img" aria-label="Nikos Oikonomou, software engineer and engineering leader">'
        f'<rect width="{W}" height="{H}" fill="{paper}"/>'
        f'<path fill="{ink}" d="{name}"/><path fill="{muted}" d="{role}"/>'
        # The mark fills 96..416 of its 512 grid. Here it spans the two lines of the name.
        f'<g transform="translate({W - PAD - 416 * 0.72:.1f} {290 - 416 * 0.72:.1f}) scale(.72)">{drawn}</g>'
        "</svg>\n"
    )

images = studio / "src/images"
# Both images are 3:2, so the two cells of the table line up.
dusk = Image.open(images / "shuttered-hearth/dusk-1600.webp").convert("RGB")
dusk.crop((110, 0, 1460, 900)).resize((960, 640), Image.LANCZOS).save(
    out / "shuttered-hearth.jpg", quality=86, optimize=True, progressive=True
)
# The puzzle board alone, without the phone interface.
board = Image.open(images / "remanence/play_390x744_dark_twilight.webp").convert("RGB")
board.crop((22, 200, 367, 430)).resize((960, 640), Image.LANCZOS).save(
    out / "remanence.jpg", quality=88, optimize=True, progressive=True
)
