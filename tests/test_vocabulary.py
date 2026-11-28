import ast
import json
from pathlib import Path

import pytest

from yths_site_generator.vocabulary import TOKENS

from conftest import EXAMPLE

DOT_FILES = Path(__file__).parents[2] / "yths.dot-files"


def test_the_example_palette_has_the_tokens() -> None:
    palette = json.loads((EXAMPLE / "theme" / "palette.json").read_text(encoding="utf-8"))
    assert list(palette["light"]) == list(TOKENS) == list(palette["dark"])


@pytest.mark.skipif(not DOT_FILES.is_dir(), reason="yths.dot-files is not next to this repository")
def test_the_tokens_are_those_of_yths_dot_files() -> None:
    source = (DOT_FILES / "helper" / "palette_tokens.py").read_text(encoding="utf-8")
    for node in ast.parse(source).body:
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "TOKENS":
            assert node.value is not None
            assert ast.literal_eval(node.value) == TOKENS
            return
    pytest.fail("helper/palette_tokens.py has no TOKENS")
