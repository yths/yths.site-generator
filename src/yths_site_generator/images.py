"""The size of an image, and the image in a smaller format.

With the width and the height of each ``img``, the browser keeps the space for
the image before it loads it. Thus the page does not move. :func:`size` reads them
from the header of the file, with the standard library only. An unknown format gives no size.

:func:`webp` gives a PNG, GIF or JPEG image as WebP, which all current browsers
show. The site must show the same picture as the file of the writer. Thus the
function gives no result if it cannot keep the picture or if WebP is not
smaller. The site then contains the file as it is.
"""

import io
import struct
from pathlib import Path

from PIL import Image

#: The file name endings of the images that :func:`webp` can convert.
CONVERTIBLE = frozenset({".png", ".gif", ".jpg", ".jpeg"})

#: The pixel formats that WebP keeps: black and white, grey, a palette and colour, each with or without
#: transparency. WebP does not keep others, for example the CMYK colours of a print file.
_MODES = frozenset({"1", "L", "LA", "P", "RGB", "RGBA"})

#: The gamma of sRGB, as a PNG file gives it. A browser shows a PNG with a different gamma in other colours,
#: and WebP cannot keep that.
_SRGB_GAMMA = 0.45455

# The tag of a photograph that tells how to turn it, and its values for a quarter turn.
_ORIENTATION = 0x0112
_QUARTER_TURNS = frozenset({5, 6, 7, 8})

# JPEG markers that start a frame and carry the size. 0xC4, 0xC8 and 0xCC are other segments.
_JPEG_FRAMES = frozenset(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


def _png(data: bytes) -> tuple[int, int] | None:
    if len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR":
        width, height = struct.unpack(">II", data[16:24])
        return width, height
    return None


def _gif(data: bytes) -> tuple[int, int] | None:
    if len(data) >= 10 and data[:6] in (b"GIF87a", b"GIF89a"):
        width, height = struct.unpack("<HH", data[6:10])
        return width, height
    return None


def _webp(data: bytes) -> tuple[int, int] | None:
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        return None
    chunk = data[12:16]
    # A file that ends before the size is not an image.
    if len(data) < (25 if chunk == b"VP8L" else 30):
        return None
    if chunk == b"VP8 " and data[23:26] == b"\x9d\x01\x2a":
        width, height = struct.unpack("<HH", data[26:30])
        return width & 0x3FFF, height & 0x3FFF
    if chunk == b"VP8L" and data[20:21] == b"\x2f":
        bits = int.from_bytes(data[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b"VP8X":
        return int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1
    return None


def _jpeg(path: Path) -> tuple[int, int] | None:
    with path.open("rb") as file:
        if file.read(2) != b"\xff\xd8":
            return None
        while True:
            byte = file.read(1)
            while byte == b"\xff":
                byte = file.read(1)
            if not byte:
                return None
            marker = byte[0]
            if marker in (0x01, *range(0xD0, 0xD9)):
                continue
            length_bytes = file.read(2)
            if len(length_bytes) < 2:
                return None
            length = struct.unpack(">H", length_bytes)[0]
            if marker in _JPEG_FRAMES:
                frame = file.read(5)
                if len(frame) < 5:
                    return None
                height, width = struct.unpack(">HH", frame[1:5])
                return width, height
            file.seek(length - 2, 1)


def _kept(image: Image.Image, head: bytes) -> bool:
    """True if WebP can show ``image`` as the browser shows the file."""
    if getattr(image, "is_animated", False) or image.mode not in _MODES:
        return False
    # A PNG with 16 bits for each channel has more steps of colour than WebP.
    if image.format == "PNG" and head[24] > 8:
        return False
    if "icc_profile" not in image.info and abs(image.info.get("gamma", _SRGB_GAMMA) - _SRGB_GAMMA) > 0.001:
        return False
    # The browser turns a photograph as its orientation tag tells. WebP from this build does not have the tag.
    return bool(image.getexif().get(_ORIENTATION, 1) == 1)


def _same(image: Image.Image, data: bytes) -> bool:
    """True if the WebP image ``data`` has exactly the pixels of ``image``."""
    with Image.open(io.BytesIO(data)) as result:
        return image.convert("RGBA").tobytes() == result.convert("RGBA").tobytes()


def webp(path: Path, quality: int) -> bytes | None:
    """The image of ``path`` as WebP, or ``None`` if the site must contain the file as it is.

    PNG and GIF have each pixel as the writer made it, thus their WebP has exactly the same pixels.
    JPEG lost detail before, thus the function makes its WebP with ``quality`` (1 to 100): a higher value keeps
    more of the picture and gives a larger file. The colour profile stays. Other information of the
    file, for example the camera and the location of a photograph, does not go into the site.

    There is no result in these conditions:

    - The file is not a PNG, GIF or JPEG image.
    - The image moves.
    - WebP cannot show the image in the same manner.
    - The WebP is not smaller than the file.
    """
    try:
        with path.open("rb") as file:
            head = file.read(32)
        with Image.open(path) as image:
            if image.format not in ("PNG", "GIF", "JPEG") or not _kept(image, head):
                return None
            buffer = io.BytesIO()
            profile = image.info.get("icc_profile")
            if image.format == "JPEG":
                image.save(buffer, "WEBP", quality=quality, method=6, icc_profile=profile)
            else:
                # ``exact`` keeps the colour of a pixel that is fully transparent.
                image.save(buffer, "WEBP", lossless=True, quality=90, method=6, exact=True, icc_profile=profile)
                if not _same(image, buffer.getvalue()):
                    return None
    except OSError, ValueError, SyntaxError, Image.DecompressionBombError:
        # Not an image, a damaged one or a very large one: the site contains the file as it is.
        return None
    data = buffer.getvalue()
    return data if len(data) < path.stat().st_size else None


def _on_its_side(path: Path) -> bool:
    """True if the browser shows the image turned by a quarter: the orientation tag of a photograph tells it."""
    try:
        with Image.open(path) as image:
            return image.getexif().get(_ORIENTATION, 1) in _QUARTER_TURNS
    except OSError, ValueError, SyntaxError, Image.DecompressionBombError:
        return False


def size(path: Path) -> tuple[int, int] | None:
    """The width and the height of the image as the browser shows it, in pixels, or ``None`` for an unknown format.

    A photograph can have a tag that tells the browser to turn it by a quarter. The browser then shows the
    height of the file as the width.
    """
    with path.open("rb") as file:
        head = file.read(32)
    found = _png(head) or _gif(head) or _webp(head)
    if found is None and head[:2] == b"\xff\xd8":
        found = _jpeg(path)
    if found is None or found[0] == 0 or found[1] == 0:
        return None
    return (found[1], found[0]) if _on_its_side(path) else found
