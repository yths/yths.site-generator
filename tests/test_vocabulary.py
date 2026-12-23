import json

from yths_site_generator.vocabulary import MODES, TOKENS

from conftest import EXAMPLE


def test_the_example_palette_has_the_tokens() -> None:
    palette = json.loads((EXAMPLE / "theme" / "palette.json").read_text(encoding="utf-8"))
    assert list(palette) == list(MODES)
    assert list(palette["light"]) == list(TOKENS) == list(palette["dark"])


def test_the_format_is_one_fixed_set_of_names() -> None:
    assert len(TOKENS) == len(set(TOKENS)) == 24
    assert all(name == name.lower() and name.replace("_", "").isalpha() for name in TOKENS)
