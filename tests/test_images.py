import io
import struct
import zlib
from pathlib import Path

import pytest
from PIL import Image

from yths_site_generator import images


def png(width: int, height: int) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"".join(b"\x00" + b"\x80" * width for _ in range(height)))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", pixels) + chunk(b"IEND", b"")


def jpeg(width: int, height: int) -> bytes:
    app0 = b"\xff\xe0" + struct.pack(">H", 16) + b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof0 = b"\xff\xc0" + struct.pack(">HBHHB", 11, 8, height, width, 1) + b"\x01\x11\x00"
    return b"\xff\xd8" + app0 + sof0 + b"\xff\xd9"


SAMPLES = {
    "a.png": (png(3, 5), (3, 5)),
    "a.gif": (b"GIF89a" + struct.pack("<HH", 7, 2) + b"\x00" * 30, (7, 2)),
    "a.jpg": (jpeg(640, 480), (640, 480)),
    "a.webp": (b"RIFF\x00\x00\x00\x00WEBPVP8X" + b"\x00" * 8 + (99).to_bytes(3, "little") + (49).to_bytes(3, "little"),
               (100, 50)),
    "a.bin": (b"not an image" * 4, None),
}  # fmt: skip


@pytest.mark.parametrize("name", SAMPLES)
def test_size_from_the_header(tmp_path: Path, name: str) -> None:
    data, expected = SAMPLES[name]
    path = tmp_path / name
    path.write_bytes(data)
    assert images.size(path) == expected


def picture(mode: str = "RGB", width: int = 96, height: int = 64) -> Image.Image:
    """A picture with areas of colour and a soft change of colour, as a drawing or a photograph has."""
    image = Image.new("RGB", (width, height))
    image.putdata([(x * 255 // width, y * 255 // height, 255 if (x // 16 + y // 16) % 2 else 40)
                   for y in range(height) for x in range(width)])  # fmt: skip
    return image.convert(mode)


def pixels(data: bytes) -> bytes:
    with Image.open(io.BytesIO(data)) as image:
        return image.convert("RGBA").tobytes()


def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


@pytest.mark.parametrize("mode", ["RGB", "RGBA", "P", "L", "LA", "1"])
def test_a_png_keeps_each_pixel(tmp_path: Path, mode: str) -> None:
    image = picture(mode)
    if "A" in mode:
        # Pixels that are fully transparent and have a colour: the colour stays too.
        image.putalpha(picture("L").point(lambda value: 0 if value < 60 else value))
    path = tmp_path / "a.png"
    image.save(path)
    data = images.webp(path, 90)
    assert data is not None and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    assert len(data) < path.stat().st_size and pixels(data) == image.convert("RGBA").tobytes()
    assert images.size(path) == (96, 64)


def test_a_gif_keeps_each_pixel(tmp_path: Path) -> None:
    path = tmp_path / "a.gif"
    picture("P").save(path)
    data = images.webp(path, 90)
    assert data is not None and pixels(data) == pixels(path.read_bytes())


def test_a_jpeg_uses_the_quality(tmp_path: Path) -> None:
    path = tmp_path / "a.jpg"
    picture(width=320, height=240).save(path, quality=95)
    high, low = images.webp(path, 90), images.webp(path, 40)
    assert high is not None and low is not None and len(low) < len(high) < path.stat().st_size
    with Image.open(io.BytesIO(high)) as image:
        assert image.size == (320, 240)


def test_the_colour_profile_stays(tmp_path: Path) -> None:
    path = tmp_path / "a.jpg"
    profile = b"not a real profile, but the bytes must stay" * 4
    picture(width=320, height=240).save(path, quality=95, icc_profile=profile)
    data = images.webp(path, 80)
    assert data is not None
    with Image.open(io.BytesIO(data)) as image:
        assert image.info["icc_profile"] == profile


def test_an_image_that_webp_cannot_keep_stays_as_it_is(tmp_path: Path) -> None:
    moving = tmp_path / "moving.gif"
    picture("P").save(moving, save_all=True, append_images=[picture("P").rotate(180)], duration=100)
    print_colours = tmp_path / "print.jpg"
    picture("CMYK").save(print_colours)
    turned = tmp_path / "turned.jpg"
    exif = Image.Exif()
    exif[0x0112] = 6
    picture().save(turned, exif=exif)
    # A PNG with 16 bits for each channel, and a PNG with a gamma that is not that of sRGB.
    deep = tmp_path / "deep.png"
    rows = zlib.compress(b"".join(b"\x00" + b"\x12\x34" * 3 * 8 for _ in range(8)))
    header = chunk(b"IHDR", struct.pack(">IIBBBBB", 8, 8, 16, 2, 0, 0, 0))
    deep.write_bytes(b"\x89PNG\r\n\x1a\n" + header + chunk(b"IDAT", rows) + chunk(b"IEND", b""))
    gamma = tmp_path / "gamma.png"
    buffer = io.BytesIO()
    picture().save(buffer, "PNG")
    plain = buffer.getvalue()
    gamma.write_bytes(plain[:33] + chunk(b"gAMA", struct.pack(">I", 100000)) + plain[33:])
    text = tmp_path / "text.png"
    text.write_text("not an image", encoding="utf-8")
    for path in (moving, print_colours, turned, deep, gamma, text):
        assert images.webp(path, 90) is None, path.name
    # The same PNG without the gamma becomes WebP.
    (tmp_path / "plain.png").write_bytes(plain)
    assert images.webp(tmp_path / "plain.png", 90) is not None


def test_an_image_stays_if_webp_is_not_smaller(tmp_path: Path) -> None:
    path = tmp_path / "a.jpg"
    picture(width=320, height=240).save(path, quality=5)
    assert images.webp(path, 100) is None


@pytest.mark.parametrize("name", SAMPLES)
def test_a_file_that_ends_early_has_no_size(tmp_path: Path, name: str) -> None:
    # Before, a file that ended in its header stopped the build with an error of the program.
    data, expected = SAMPLES[name]
    path = tmp_path / name
    for length in range(len(data)):
        path.write_bytes(data[:length])
        # A cut file has no size, or the size is complete before the cut.
        assert images.size(path) in (None, expected), (name, length)


@pytest.mark.parametrize(("orientation", "shown"), [(1, (96, 64)), (3, (96, 64)), (6, (64, 96)), (8, (64, 96))])
def test_a_turned_photograph_has_the_size_that_the_browser_shows(
    tmp_path: Path, orientation: int, shown: tuple[int, int]
) -> None:
    path = tmp_path / "photo.jpg"
    exif = Image.Exif()
    exif[0x0112] = orientation
    picture().save(path, "JPEG", exif=exif)
    assert images.size(path) == shown
    # The site contains a turned photograph as it is.
    assert (images.webp(path, 90) is None) == (orientation != 1)
