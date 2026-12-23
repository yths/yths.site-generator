"""The theme: a folder with the colours and the font of a site.

A theme is a folder with ``config.json`` and ``palette.json``. The generator reads only the
key ``font`` of ``config.json``: ``{"family": str, "size": number}``. The
palette is ``{"light": {token: "#rrggbb"}, "dark": {token: "#rrggbb"}}`` with
exactly the tokens of :data:`~yths_site_generator.vocabulary.TOKENS` in each
mode.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from yths_site_generator.errors import BuildError
from yths_site_generator.vocabulary import MODES, TOKENS

_HEX = re.compile(r"#[0-9a-fA-F]{6}")
# Characters that cannot be in a quoted CSS family name without an escape.
_FAMILY_FORBIDDEN = re.compile(r'["\\\n\r\f<>]')


@dataclass(frozen=True)
class Theme:
    """The font and the two palettes of a theme."""

    family: str
    #: The font size of the theme. The size of the browser default (16) is 100 %.
    size: float
    #: Mode → token → colour, each as ``#rrggbb`` in lower case, in the sequence of the tokens.
    palette: dict[str, dict[str, str]]


def _read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise BuildError(f"{path}: the theme does not have this file") from error
    except UnicodeDecodeError as error:
        raise BuildError(f"{path}: the file is not UTF-8 text. Save it with the encoding UTF-8") from error
    except json.JSONDecodeError as error:
        raise BuildError(f"{path}: not valid JSON: {error}") from error


def _font(path: Path, config: Any) -> tuple[str, float]:
    font = config.get("font") if isinstance(config, dict) else None
    if not isinstance(font, dict):
        raise BuildError(f'{path}: the key "font" must be an object with "family" and "size"')
    family, size = font.get("family"), font.get("size")
    problems = []
    if not isinstance(family, str) or not family.strip():
        problems.append(f'{path}: "font.family" must be a string that is not empty')
    elif _FAMILY_FORBIDDEN.search(family):
        problems.append(f'{path}: "font.family" must not contain quotes, backslashes, < or >')
    if isinstance(size, bool) or not isinstance(size, (int, float)) or not size > 0:
        problems.append(f'{path}: "font.size" must be a number more than 0')
    if problems:
        raise BuildError(problems)
    assert isinstance(family, str) and isinstance(size, (int, float))
    return family.strip(), float(size)


def _palette(path: Path, data: Any) -> dict[str, dict[str, str]]:
    if not isinstance(data, dict) or set(data) != set(MODES):
        raise BuildError(f"{path}: the palette must have exactly the keys {', '.join(MODES)}")
    problems = []
    palette = {}
    for mode in MODES:
        colours = data[mode]
        if not isinstance(colours, dict):
            problems.append(f"{path}: {mode} must be an object of token names and colours")
            continue
        missing = [token for token in TOKENS if token not in colours]
        unknown = [token for token in colours if token not in TOKENS]
        if missing:
            problems.append(f"{path}: {mode} does not set: {', '.join(missing)}")
        if unknown:
            problems.append(f"{path}: {mode} has unknown tokens: {', '.join(unknown)}")
        for token in TOKENS:
            value = colours.get(token)
            if token in colours and not (isinstance(value, str) and _HEX.fullmatch(value)):
                problems.append(f"{path}: {mode}.{token} must be a colour #rrggbb, got {value!r}")
        palette[mode] = {token: str(colours.get(token, "")).lower() for token in TOKENS}
    if problems:
        raise BuildError(problems)
    return palette


def load(directory: Path) -> Theme:
    """Read a theme and do a check of it."""
    if not directory.is_dir():
        raise BuildError(f"{directory}: the theme folder does not exist")
    config_path, palette_path = directory / "config.json", directory / "palette.json"
    family, size = _font(config_path, _read_json(config_path))
    return Theme(family=family, size=size, palette=_palette(palette_path, _read_json(palette_path)))
