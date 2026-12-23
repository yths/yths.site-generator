import dataclasses
import io
import json
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest
from PIL import Image

from yths_site_generator import build, icon
from yths_site_generator.config import load
from yths_site_generator.errors import BuildError

from conftest import EXAMPLE
from htmlcheck import check

type MakeSite = Callable[[dict[str, str]], Path]

LIGHT, DARK = (0xC2, 0x00, 0x82), "#b85e8b"
SIZES = {"favicon.ico": 32, "apple-touch-icon.png": 180, "icon-192.png": 192, "icon-512.png": 512}


def run(config_path: Path, **change: object) -> build.Site:
    config = dataclasses.replace(load(config_path), **change)  # type: ignore[arg-type]
    return build.run(config, config_path.parent)


def problems(config_path: Path, **change: object) -> list[str]:
    with pytest.raises(BuildError) as error:
        run(config_path, **change)
    return list(error.value.problems)


def image(site: build.Site, name: str) -> Image.Image:
    data = site.files[PurePosixPath(name)]
    assert isinstance(data, bytes)
    return Image.open(io.BytesIO(data))


def write_icon(config: Path, name: str = "_icon.png", size: tuple[int, int] = (600, 600), kind: str = "PNG") -> None:
    """Write an image for the icon: a red disc on a transparent square."""
    picture = Image.new("RGBA", size, (0, 0, 0, 0))
    width, height = size
    for x in range(width // 4, 3 * width // 4):
        for y in range(height // 4, 3 * height // 4):
            picture.putpixel((x, y), (255, 0, 0, 255))
    path = config.parent / "content" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    (picture.convert("RGB") if kind == "JPEG" else picture).save(path, kind)


@pytest.fixture(scope="module")
def example() -> build.Site:
    return build.run(load(EXAMPLE / "site.toml"), EXAMPLE)


def test_the_icon_is_a_square_in_the_highlight_colour(example: build.Site) -> None:
    assert icon.outputs(own=False) <= set(example.files)
    for name, size in SIZES.items():
        picture = image(example, name)
        assert picture.size == (size, size), name
        # Each pixel has the highlight colour of the light mode.
        assert picture.convert("RGB").getcolors() == [(size * size, LIGHT)], name
    assert image(example, "favicon.ico").format == "ICO" and image(example, "icon-512.png").format == "PNG"
    # A square of one colour is a small file.
    assert all(len(example.files[output]) < 2_500 for output in icon.outputs(own=False))  # type: ignore[arg-type]


def test_the_drawing_has_the_colours_of_the_two_modes(example: build.Site) -> None:
    data = example.files[PurePosixPath("icon.svg")]
    assert isinstance(data, bytes)
    svg = ET.fromstring(data)
    assert svg.tag == "{http://www.w3.org/2000/svg}svg" and svg.get("viewBox") == "0 0 64 64"
    rect = svg.find("{http://www.w3.org/2000/svg}rect")
    assert rect is not None and (rect.get("width"), rect.get("height")) == ("64", "64")
    style = svg.find("{http://www.w3.org/2000/svg}style")
    assert style is not None and style.text is not None
    assert (
        "rect{fill:#c20082}" in style.text
        and f"@media (prefers-color-scheme:dark){{rect{{fill:{DARK}}}}}" in style.text
    )
    # The icon of before had the first letter of the title. A square has no text.
    assert svg.find("{http://www.w3.org/2000/svg}text") is None


def test_the_manifest_names_the_icons_of_a_home_screen(example: build.Site) -> None:
    data = example.files[PurePosixPath("manifest.webmanifest")]
    assert isinstance(data, bytes)
    manifest = json.loads(data)
    assert manifest == {
        "name": "Example",
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png"},
            # A device can cut each shape from a square of one colour.
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }


def test_each_page_names_the_icon(example: build.Site) -> None:
    lines = (
        '<link rel="icon" href="{0}favicon.ico" sizes="32x32">\n'
        '<link rel="icon" href="{0}icon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="{0}apple-touch-icon.png">\n'
        '<link rel="manifest" href="{0}manifest.webmanifest">\n'
    )
    assert lines.format("") in example.pages[PurePosixPath("index.html")]
    assert lines.format("../../") in example.pages[PurePosixPath("notes/series/part-3.html")]
    # The page for an address that does not exist starts each link at the address of the site.
    assert lines.format("") in example.pages[PurePosixPath("404.html")]
    for output, text in example.pages.items():
        assert text.count('rel="icon"') == 2 and "data:image" not in text, output


def test_a_site_on_a_disk_has_the_icon(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n", "a/b.md": "# B\n"}))
    assert set(site.files) == icon.outputs(own=False)
    page = site.pages[PurePosixPath("a/b.html")]
    assert check(page).problems == [] and '<link rel="icon" href="../icon.svg" type="image/svg+xml">' in page


def test_the_icon_from_an_image_of_the_writer(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    write_icon(config)
    site = run(config, icon="_icon.png")
    # The image of the writer is not a file of the site, and the site has no drawing.
    assert set(site.files) == icon.outputs(own=True) and PurePosixPath("icon.svg") not in site.files
    for name, size in SIZES.items():
        picture = image(site, name).convert("RGBA")
        assert picture.size == (size, size), name
        assert picture.getpixel((size // 2, size // 2)) == (255, 0, 0, 255), name
    # The corner stays transparent, but not in the Apple icon: there it has the background colour of the theme.
    assert image(site, "icon-512.png").convert("RGBA").getpixel((0, 0)) == (0, 0, 0, 0)
    assert image(site, "favicon.ico").convert("RGBA").getpixel((0, 0)) == (0, 0, 0, 0)
    apple = image(site, "apple-touch-icon.png")
    assert apple.mode == "RGB" and apple.getpixel((0, 0)) == (0xFF, 0xFA, 0xF9)
    page = site.pages[PurePosixPath("index.html")]
    assert check(page).problems == []
    assert (
        '<link rel="icon" href="favicon.ico" sizes="32x32">\n'
        '<link rel="icon" href="icon-192.png" type="image/png" sizes="192x192">\n'
        '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n'
        '<link rel="manifest" href="manifest.webmanifest">\n'
    ) in page
    data = site.files[PurePosixPath("manifest.webmanifest")]
    assert isinstance(data, bytes)
    assert [entry.get("purpose") for entry in json.loads(data)["icons"]] == [None, None]


def test_an_image_with_a_usual_name_is_also_a_file_of_the_site(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    write_icon(config, "images/logo.png", (512, 512))
    site = run(config, icon="images/logo.png", image_format="original")
    assert set(site.files) == icon.outputs(own=True) | {PurePosixPath("images/logo.png")}


def test_the_problems_of_the_image(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    folder = config.parent / "content"
    assert problems(config, icon="_icon.png") == [
        f"{folder / '_icon.png'}: the file of the setting icon does not exist"
    ]
    write_icon(config, "_wide.png", (600, 512))
    assert problems(config, icon="_wide.png") == [
        f"{folder / '_wide.png'}: the icon is 600 x 512 px. Use a square of 512 px or more"
    ]
    write_icon(config, "_small.png", (256, 256))
    assert "the icon is 256 x 256 px" in problems(config, icon="_small.png")[0]
    write_icon(config, "_photo.png", kind="JPEG")
    assert problems(config, icon="_photo.png") == [f"{folder / '_photo.png'}: the icon is not a PNG image"]
    (folder / "_text.png").write_text("not an image", encoding="utf-8")
    assert problems(config, icon="_text.png") == [f"{folder / '_text.png'}: the icon is not a PNG image"]


def test_the_names_of_the_icon_are_not_free(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n", "favicon.ico": "x", "icon.svg": "<svg/>", "manifest.webmanifest": "{}"})
    found = problems(config)
    assert len(found) == 3
    assert all("the site makes" in problem and "itself. Change the name" in problem for problem in found)
    assert any("favicon.ico: the site makes favicon.ico itself" in problem for problem in found)
    # With an image of the writer, the site makes no drawing: the name is free.
    (config.parent / "content" / "favicon.ico").unlink()
    (config.parent / "content" / "manifest.webmanifest").unlink()
    write_icon(config)
    site = run(config, icon="_icon.png")
    assert site.files[PurePosixPath("icon.svg")] == config.parent / "content" / "icon.svg"
