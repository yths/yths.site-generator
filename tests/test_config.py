import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from yths_site_generator.config import PARAMETERS, ConfigError, FontFile, SiteConfig, load, render_toml

PROPOSED = SiteConfig.proposed()


def test_proposed_configuration_is_complete_and_valid() -> None:
    assert list(PROPOSED.to_dict()) == [parameter.name for parameter in PARAMETERS]
    assert all(parameter.question and parameter.effect for parameter in PARAMETERS)
    assert SiteConfig.proposed("My site").title == "My site"


def test_there_are_no_hidden_defaults() -> None:
    with pytest.raises(TypeError):
        SiteConfig()  # type: ignore[call-arg]
    values = PROPOSED.to_dict()
    del values["language"]
    with pytest.raises(ConfigError, match="does not set: language"):
        SiteConfig.from_mapping(values)


def test_unknown_parameters_are_rejected() -> None:
    with pytest.raises(ConfigError, match="unknown parameters: colour"):
        SiteConfig.from_mapping({**PROPOSED.to_dict(), "colour": "blue"})


@pytest.mark.parametrize(
    "change",
    [
        {"title": ""},
        {"title": "   "},
        {"title": 1},
        {"url": "example.org"},
        {"url": "https://example.org"},
        {"url": "ftp://example.org/"},
        {"url": "https://example.org/a page/"},
        {"url": 1},
        {"github_pages": "yes"},
        {"footer": 1},
        {"icon": 1},
        {"output": ""},
        {"output": 1},
        {"preview_cards": "yes"},
        {"label_not_found": ""},
        {"language": "english language"},
        {"language": "e"},
        {"font_fallback": "fantasy"},
        {"image_format": "avif"},
        {"image_quality": 0},
        {"image_quality": 101},
        {"image_quality": "90"},
        {"image_quality": 90.0},
        {"image_quality": True},
        {"navigation_sticky": "yes"},
        {"navigation_title_case": "yes"},
        {"mode_toggle": "yes"},
        {"mode_toggle": 1},
        {"mode_toggle_label": ""},
        {"mode_toggle_label_light": ""},
        {"layout": "magazine"},
        {"label_position": "of"},
        {"label_position": "{index} of {counts}"},
        {"label_position": "{index}"},
        {"label_position": "{index} of {count} {"},
        {"font_files": "fonts/a.woff2"},
        {"font_files": [{"path": "a.ttf", "weight": 400, "style": "normal"}]},
        {"font_files": [{"path": "a.woff2", "weight": 0, "style": "normal"}]},
        {"font_files": [{"path": "a.woff2", "weight": 400.0, "style": "normal"}]},
        {"font_files": [{"path": "a.woff2", "weight": 400, "style": "slanted"}]},
        {"font_files": [{"path": "a.woff2", "weight": 400}]},
    ],
)
def test_values_that_are_not_valid_are_rejected(change: dict[str, object]) -> None:
    with pytest.raises(ConfigError):
        replace(PROPOSED, **change)  # type: ignore[arg-type]


def test_a_site_can_be_without_an_address_and_without_a_footer() -> None:
    assert (PROPOSED.url, PROPOSED.footer) == ("", "")
    assert replace(PROPOSED, url="  ", footer=" ").url == ""
    for url in ("https://example.org/", "http://localhost:8000/", "https://example.org/blog/2027/"):
        assert replace(PROPOSED, url=url).url == url


def test_a_template_can_have_other_text() -> None:
    changed = replace(PROPOSED, label_position="Seite {index} von {count}")
    assert changed.label_position.format(index=3, count=5) == "Seite 3 von 5"


def test_file_round_trip(tmp_path: Path) -> None:
    fonts = (FontFile("fonts/A-Regular.woff2", 400, "normal"), FontFile("fonts/A-Italic.woff2", 400, "italic"))
    changed = replace(
        PROPOSED, title='A "quoted" site', language="de-CH", font_files=fonts, mode_toggle=False, image_quality=77
    )
    text = render_toml(changed)
    assert tomllib.loads(text) == changed.to_dict()
    path = tmp_path / "site.toml"
    path.write_text(text, encoding="utf-8")
    assert load(path) == changed
    for parameter in PARAMETERS:
        assert f"# {parameter.question}." in text and f"\n{parameter.name} = " in text


def test_file_with_a_syntax_error(tmp_path: Path) -> None:
    path = tmp_path / "site.toml"
    path.write_text("title = = 1", encoding="utf-8")
    with pytest.raises(ConfigError, match="not valid TOML"):
        load(path)
