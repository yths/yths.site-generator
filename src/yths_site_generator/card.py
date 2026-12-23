"""The preview image of a page.

A messenger or a social network that shows a link to a page shows this image. The image is the block
of the highlight colour that the navigation and the layouts use: the name of the site on a rule, the
title of the page and, below it, the thesis or the promise.

The colours are those of the light mode of the theme. The font is the regular face of the font files
of the configuration. If the files give them, the name of the site has the bold face and the thesis has
the italic face. A theme without font files gives no font to the generator: the
image then has the font that Pillow contains. This is the only place where the generator uses a font
that is not from the theme. The image is a file of the site, not a page.
"""

import io
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from yths_site_generator.config import FontFile

#: The size that the networks ask for: a ratio of 1.91 to 1.
WIDTH, HEIGHT = 1200, 630

#: The space between the text and the edge of the image.
MARGIN = 80

#: The sizes of the text. The title gets the largest of its sizes with which it has a maximum of three lines.
SITE_SIZE = 34
TITLE_SIZES = (104, 92, 80, 68, 56)
TITLE_LINES = 3
TEXT_SIZE = 38


@dataclass(frozen=True)
class Faces:
    """The font files of the three faces of an image. ``None`` is the font that Pillow contains."""

    regular: Path | None = None
    bold: Path | None = None
    italic: Path | None = None


def faces(fonts: Sequence[FontFile], base: Path) -> Faces:
    """Select the faces from the font files of the configuration. ``base`` is the folder of the paths."""
    if not fonts:
        return Faces()

    def find(weights: range, style: str) -> Path | None:
        found = [font for font in fonts if font.weight in weights and font.style == style]
        return base / found[0].path if found else None

    regular = find(range(400, 401), "normal") or base / fonts[0].path
    return Faces(regular, find(range(600, 1001), "normal") or regular, find(range(400, 401), "italic") or regular)


def _font(path: Path | None, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    return ImageFont.load_default(size) if path is None else ImageFont.truetype(str(path), size)


def check(found: Faces) -> list[str]:
    """The problems of the font files: a file that Pillow cannot read."""
    problems = []
    for path in sorted({path for path in (found.regular, found.bold, found.italic) if path is not None}):
        try:
            _font(path, TEXT_SIZE)
        except OSError:
            problems.append(f"{path}: the preview images cannot use this font file")
    return problems


def _wrap(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, width: int) -> list[str]:
    """``text`` in lines that are not wider than ``width``. A word that is too wide has its own line."""
    lines: list[str] = []
    for word in text.split():
        if lines and font.getlength(f"{lines[-1]} {word}") <= width:
            lines[-1] = f"{lines[-1]} {word}"
        else:
            lines.append(word)
    return lines


def _balance(text: str, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, width: int) -> list[str]:
    """``text`` in the minimum number of lines for ``width``, with lines of almost the same length."""
    lines = _wrap(text, font, width)
    # Find the smallest width that gives the same number of lines.
    low, high = 0, width
    while high - low > 8:
        middle = (low + high) // 2
        narrow = _wrap(text, font, middle)
        if len(narrow) == len(lines) and all(font.getlength(line) <= middle for line in narrow):
            high, lines = middle, narrow
        else:
            low = middle
    return lines


def _cut(lines: list[str], count: int, font: ImageFont.FreeTypeFont | ImageFont.ImageFont, width: int) -> list[str]:
    """The first ``count`` lines. If the text has more lines, the last line ends with an ellipsis."""
    if len(lines) <= count:
        return lines
    kept = lines[:count]
    if not kept:
        return kept
    words = kept[-1].split()
    while len(words) > 1 and font.getlength(" ".join(words) + " …") > width:
        words.pop()
    kept[-1] = " ".join(words) + " …"
    return kept


#: The steps of colour between the paper and the ink, for the soft edges of the letters.
LEVELS = 16


def _channels(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def render(site: str, title: str, text: str, paper: str, ink: str, found: Faces) -> bytes:
    """The preview image as PNG: ``site``, ``title`` and ``text`` in the colour ``ink`` on ``paper``.

    The two colours are ``#rrggbb``.
    """
    # The image has one channel: how much ink a pixel has. The palette then gives each step its colour.
    image = Image.new("L", (WIDTH, HEIGHT), 0)
    draw = ImageDraw.Draw(image)
    ink_value = 255
    inner = WIDTH - 2 * MARGIN
    bottom = HEIGHT - MARGIN

    site_font = _font(found.bold, SITE_SIZE)
    draw.text(
        (MARGIN, MARGIN), _cut(_wrap(site, site_font, inner), 1, site_font, inner)[0], font=site_font, fill=ink_value
    )
    # The name of the site is on a rule, as in the navigation.
    rule = MARGIN + SITE_SIZE + 24
    draw.rectangle((MARGIN, rule, WIDTH - MARGIN, rule + 1), fill=ink_value)

    y = rule + 40
    for size in TITLE_SIZES:
        title_font = _font(found.regular, size)
        lines = _balance(title, title_font, inner)
        if len(lines) <= TITLE_LINES:
            break
    for line in _cut(lines, TITLE_LINES, title_font, inner):
        draw.text((MARGIN, y), line, font=title_font, fill=ink_value)
        y += round(size * 1.08)

    text_font = _font(found.italic, TEXT_SIZE)
    step = round(TEXT_SIZE * 1.3)
    y += 28
    for line in _cut(_wrap(text, text_font, inner), max(0, (bottom - y) // step), text_font, inner):
        draw.text((MARGIN, y), line, font=text_font, fill=ink_value)
        y += step

    # A small number of steps is sufficient for text on one colour, and they make the file small.
    steps = image.point([value * (LEVELS - 1) // 255 for value in range(256)])
    start, end = _channels(paper), _channels(ink)
    palette = [
        round(a + (b - a) * step / (LEVELS - 1)) for step in range(LEVELS) for a, b in zip(start, end, strict=True)
    ]
    steps.putpalette(palette)
    buffer = io.BytesIO()
    steps.save(buffer, "PNG", optimize=True, bits=4)
    return buffer.getvalue()
