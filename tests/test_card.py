import io
from pathlib import Path

from PIL import Image

from yths_site_generator import card
from yths_site_generator.config import FontFile

PAPER, INK = "#c20082", "#fffaf9"


def ink_rows(data: bytes) -> list[int]:
    """The rows of the image that have a pixel with the full colour of the ink."""
    with Image.open(io.BytesIO(data)) as image:
        assert image.format == "PNG" and image.size == (card.WIDTH, card.HEIGHT)
        rgb = image.convert("RGB")
    ink = (0xFF, 0xFA, 0xF9)
    return [y for y in range(rgb.height) if any(rgb.getpixel((x, y)) == ink for x in range(0, rgb.width, 2))]


def test_the_image_has_the_name_the_title_and_the_text() -> None:
    data = card.render("Example", "A title", "One sentence.", PAPER, INK, card.Faces())
    with Image.open(io.BytesIO(data)) as image:
        assert image.mode == "P" and len(image.getcolors() or []) <= card.LEVELS
        assert image.convert("RGB").getpixel((0, 0)) == (0xC2, 0x00, 0x82)
    rows = ink_rows(data)
    # All text is between the margins, and the rule below the name of the site is two pixels high.
    assert rows[0] >= card.MARGIN and rows[-1] < card.HEIGHT - card.MARGIN
    rule = card.MARGIN + card.SITE_SIZE + 24
    assert rule in rows and rule + 1 in rows
    # Without the sentence, the image has less text. The same input gives the same file.
    assert ink_rows(card.render("Example", "A title", "", PAPER, INK, card.Faces()))[-1] < rows[-1]
    assert data == card.render("Example", "A title", "One sentence.", PAPER, INK, card.Faces())


def test_a_long_text_stays_in_the_image() -> None:
    title = "A very long title that needs more than three lines at each size " * 4
    data = card.render("A site " * 40, title, "One sentence that does not end. " * 30, PAPER, INK, card.Faces())
    rows = ink_rows(data)
    assert rows[0] >= card.MARGIN and rows[-1] < card.HEIGHT - card.MARGIN + card.TEXT_SIZE // 2


def test_the_faces_come_from_the_font_files(tmp_path: Path) -> None:
    assert card.faces((), tmp_path) == card.Faces() and card.check(card.Faces()) == []
    regular, bold, italic = (FontFile(f"fonts/{name}.woff2", weight, style) for name, weight, style in
                             [("R", 400, "normal"), ("B", 700, "normal"), ("I", 400, "italic")])  # fmt: skip
    fonts = tmp_path / "fonts"
    assert card.faces((bold, regular, italic), tmp_path) == card.Faces(
        fonts / "R.woff2", fonts / "B.woff2", fonts / "I.woff2"
    )
    # A family with one file has that file for each face.
    assert card.faces((bold,), tmp_path) == card.Faces(fonts / "B.woff2", fonts / "B.woff2", fonts / "B.woff2")
    assert card.check(card.faces((bold,), tmp_path)) == [
        f"{fonts / 'B.woff2'}: the preview images cannot use this font file"
    ]
