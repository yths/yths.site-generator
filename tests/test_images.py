import struct
import zlib
from pathlib import Path

import pytest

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
