import json
import shutil
from pathlib import Path

import pytest

from yths_site_generator import theme
from yths_site_generator.config import FontFile
from yths_site_generator.css import stylesheet
from yths_site_generator.errors import BuildError
from yths_site_generator.vocabulary import TOKENS

from conftest import EXAMPLE, write_palette


@pytest.fixture
def bundle(tmp_path: Path) -> Path:
    shutil.copytree(EXAMPLE / "theme", tmp_path / "theme")
    return tmp_path / "theme"


def test_the_example_theme_loads(bundle: Path) -> None:
    loaded = theme.load(bundle)
    font = json.loads((bundle / "config.json").read_text(encoding="utf-8"))["font"]
    assert loaded.family == font["family"] and loaded.size == font["size"]
    assert list(loaded.palette["light"]) == list(TOKENS) == list(loaded.palette["dark"])


def test_other_keys_of_the_config_are_ignored(bundle: Path) -> None:
    path = bundle / "config.json"
    path.write_text(json.dumps({"font": {"family": "X", "size": 16}, "symbols": {"a": "b"}}), encoding="utf-8")
    assert theme.load(bundle).family == "X"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda p: p["light"].pop("surface"), "light does not set: surface"),
        (lambda p: p["dark"].update(extra="#000000"), "dark has unknown tokens: extra"),
        (lambda p: p["dark"].update(foreground="red"), "dark.foreground must be a colour"),
        (lambda p: p.pop("dark"), "exactly the keys light, dark"),
    ],
)
def test_a_palette_that_is_not_valid_is_rejected(bundle: Path, change: object, message: str) -> None:
    write_palette(bundle, change)  # type: ignore[arg-type]
    with pytest.raises(BuildError, match=message):
        theme.load(bundle)


@pytest.mark.parametrize(
    "font",
    [None, {"family": "", "size": 14}, {"family": 'A"B', "size": 14}, {"family": "A", "size": 0}, {"family": "A"}],
)
def test_a_font_that_is_not_valid_is_rejected(bundle: Path, font: object) -> None:
    (bundle / "config.json").write_text(json.dumps({"font": font}), encoding="utf-8")
    with pytest.raises(BuildError, match="font"):
        theme.load(bundle)


def test_a_missing_file_is_named(bundle: Path) -> None:
    (bundle / "palette.json").unlink()
    with pytest.raises(BuildError, match=r"palette\.json: the theme does not have this file"):
        theme.load(bundle)


def test_the_stylesheet_has_each_token_in_each_mode(bundle: Path) -> None:
    loaded = theme.load(bundle)
    css = stylesheet(loaded, "monospace", (), "", False)
    light, dark = css.split("@media (prefers-color-scheme:dark)")
    for token in TOKENS:
        assert f"--{token}:{loaded.palette['light'][token]}" in light
        assert f"--{token}:{loaded.palette['dark'][token]}" in dark
    assert f'--font:"{loaded.family}",monospace' in css
    # Relative to the browser default of 16: the visitor's font setting still scales the text.
    assert f"--size:{loaded.size / 16 * 100:g}%" in css


def test_the_font_size_is_relative_to_the_browser_default(bundle: Path) -> None:
    (bundle / "config.json").write_text(json.dumps({"font": {"family": "A", "size": 14}}), encoding="utf-8")
    assert "--size:87.5%" in stylesheet(theme.load(bundle), "serif", (), "", False)


def test_font_files_are_relative_to_the_page(bundle: Path) -> None:
    css = stylesheet(theme.load(bundle), "serif", (FontFile("f/A.woff2", 700, "italic"),), "../../", False)
    assert 'src:url("../../fonts/A.woff2") format("woff2");font-weight:700;font-style:italic;font-display:swap' in css


def test_a_selected_mode_replaces_the_system_mode(bundle: Path) -> None:
    loaded = theme.load(bundle)
    dark = loaded.palette["dark"]["background"]
    css = stylesheet(loaded, "serif", (), "", True)
    assert f"@media (prefers-color-scheme:dark){{:root:not([data-mode=light]){{--background:{dark}" in css
    assert f":root[data-mode=dark]{{--background:{dark}" in css
    # "only light": a browser that makes pages dark by force does not change the mode that the visitor selects.
    assert "html[data-mode=light]{color-scheme:light;color-scheme:only light}" in css
    assert "html[data-mode=dark]{color-scheme:dark}" in css
    assert "data-mode" not in stylesheet(loaded, "serif", (), "", False)
