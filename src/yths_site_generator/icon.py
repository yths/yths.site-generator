"""The icon of the site: the files that a browser, a phone and a search engine ask for.

The files have the names and the sizes that current browsers use:

- ``favicon.ico``, 32 px. Each browser finds it at this name, and a program that does not read the
  page asks for this name.
- ``icon.svg``. A current browser uses it before the ICO file. It has the colours of the two modes.
- ``apple-touch-icon.png``, 180 px, for the home screen of an iPhone or an iPad.
- ``icon-192.png`` and ``icon-512.png``, for the home screen of an Android device. The file
  ``manifest.webmanifest`` gives their names.

Without an image of the writer, the icon is a square in the highlight colour of the theme. A square
of one colour is correct in each shape that a device cuts from it. Thus the manifest also gives it as
a ``maskable`` icon.

With an image of the writer, each file is that image in the necessary size. The site then has no
``icon.svg``, because the build cannot make a drawing from a PNG image: the page names
``icon-192.png`` in its place. The Apple icon cannot be transparent, thus its transparent parts get
the background colour of the theme.

The icon is not in the page: a program asks for it by its name. The browser gets it one time for all
pages, and it does not wait for it before it shows the page.
"""

import io
import json
from pathlib import Path, PurePosixPath

from PIL import Image

from yths_site_generator.theme import Theme

ICO = PurePosixPath("favicon.ico")
SVG = PurePosixPath("icon.svg")
APPLE = PurePosixPath("apple-touch-icon.png")
SMALL = PurePosixPath("icon-192.png")
LARGE = PurePosixPath("icon-512.png")
MANIFEST = PurePosixPath("manifest.webmanifest")

#: The width and the height of each image, in px.
ICO_SIZE = 32
APPLE_SIZE = 180
SMALL_SIZE = 192
LARGE_SIZE = 512


def outputs(own: bool) -> set[PurePosixPath]:
    """The names of the files that the build makes. ``own`` is true if the writer gives the image."""
    return {ICO, APPLE, SMALL, LARGE, MANIFEST} | (set() if own else {SVG})


def check(path: Path) -> list[str]:
    """The problems of the image of the writer: it must be a square PNG image of 512 px or more."""
    try:
        with Image.open(path) as image:
            kind, (width, height) = image.format, image.size
    except OSError, ValueError, SyntaxError, Image.DecompressionBombError:
        kind, width, height = None, 0, 0
    if kind != "PNG":
        return [f"{path}: the icon is not a PNG image"]
    if width != height or width < LARGE_SIZE:
        return [f"{path}: the icon is {width} x {height} px. Use a square of {LARGE_SIZE} px or more"]
    return []


def _channels(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def _png(image: Image.Image) -> bytes:
    data = io.BytesIO()
    image.save(data, "PNG", optimize=True)
    return data.getvalue()


def _ico(image: Image.Image) -> bytes:
    data = io.BytesIO()
    image.save(data, "ICO", sizes=[(ICO_SIZE, ICO_SIZE)])
    return data.getvalue()


def _manifest(title: str, maskable: bool) -> bytes:
    def entry(name: PurePosixPath, size: int) -> dict[str, str]:
        return {"src": str(name), "sizes": f"{size}x{size}", "type": "image/png"}

    icons = [entry(SMALL, SMALL_SIZE), entry(LARGE, LARGE_SIZE)]
    if maskable:
        icons.append(entry(LARGE, LARGE_SIZE) | {"purpose": "maskable"})
    return (json.dumps({"name": title, "icons": icons}, ensure_ascii=False, indent=2) + "\n").encode()


def square(title: str, theme: Theme) -> dict[PurePosixPath, bytes]:
    """The files of the icon without an image of the writer: a square in the highlight colour."""
    light, dark = theme.palette["light"]["highlight"], theme.palette["dark"]["highlight"]

    def plain(size: int) -> Image.Image:
        return Image.new("RGB", (size, size), _channels(light))

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f"<style>rect{{fill:{light}}}@media (prefers-color-scheme:dark){{rect{{fill:{dark}}}}}</style>"
        '<rect width="64" height="64"/></svg>\n'
    )
    return {
        ICO: _ico(plain(ICO_SIZE)),
        SVG: svg.encode(),
        APPLE: _png(plain(APPLE_SIZE)),
        SMALL: _png(plain(SMALL_SIZE)),
        LARGE: _png(plain(LARGE_SIZE)),
        MANIFEST: _manifest(title, maskable=True),
    }


def from_image(path: Path, title: str, theme: Theme) -> dict[PurePosixPath, bytes]:
    """The files of the icon from the image of the writer. :func:`check` finds no problem in ``path``."""
    with Image.open(path) as source:
        image = source.convert("RGBA")

    def sized(size: int) -> Image.Image:
        return image.resize((size, size), Image.Resampling.LANCZOS)

    paper = Image.new("RGBA", (APPLE_SIZE, APPLE_SIZE), (*_channels(theme.palette["light"]["background"]), 255))
    paper.alpha_composite(sized(APPLE_SIZE))
    return {
        ICO: _ico(sized(ICO_SIZE)),
        APPLE: _png(paper.convert("RGB")),
        SMALL: _png(sized(SMALL_SIZE)),
        LARGE: _png(sized(LARGE_SIZE)),
        MANIFEST: _manifest(title, maskable=False),
    }


def links(root: str, own: bool) -> str:
    """The lines of the head that name the icon. ``root`` is the relative path from the page to the site root."""
    modern = (
        f'<link rel="icon" href="{root}{SMALL}" type="image/png" sizes="{SMALL_SIZE}x{SMALL_SIZE}">\n'
        if own
        else f'<link rel="icon" href="{root}{SVG}" type="image/svg+xml">\n'
    )
    return (
        f'<link rel="icon" href="{root}{ICO}" sizes="{ICO_SIZE}x{ICO_SIZE}">\n'
        f"{modern}"
        f'<link rel="apple-touch-icon" href="{root}{APPLE}">\n'
        f'<link rel="manifest" href="{root}{MANIFEST}">\n'
    )
