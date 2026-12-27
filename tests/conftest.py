import json
import shutil
from collections.abc import Callable
from pathlib import Path

import pytest

from yths_site_generator.config import SiteConfig, render_toml

EXAMPLE = Path(__file__).parents[1] / "example"


@pytest.fixture
def make_site(tmp_path: Path) -> Callable[[dict[str, str]], Path]:
    """Make a site in ``tmp_path`` with the example theme and the given content files.

    Return the path of the configuration file.
    """

    def make(files: dict[str, str]) -> Path:
        shutil.copytree(EXAMPLE / "theme", tmp_path / "theme")
        for name, text in files.items():
            path = tmp_path / "content" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        config = tmp_path / "site.toml"
        config.write_text(render_toml(SiteConfig.proposed("Test")), encoding="utf-8")
        return config

    return make


def write_palette(theme: Path, change: Callable[[dict[str, dict[str, str]]], None]) -> None:
    """Change the palette of a theme folder in place."""
    path = theme / "palette.json"
    palette = json.loads(path.read_text(encoding="utf-8"))
    change(palette)
    path.write_text(json.dumps(palette), encoding="utf-8")


def keeps_case(folder: Path) -> bool:
    """True if two names in ``folder`` can differ only in capital and small letters. Not each disk permits that."""
    (folder / "case-check").write_text("", encoding="utf-8")
    different = not (folder / "CASE-CHECK").exists()
    (folder / "case-check").unlink()
    return different


def link(path: Path, target: Path | str) -> None:
    """Make ``path`` a link to the folder ``target``. Skip the test if the system does not permit a link."""
    try:
        path.symlink_to(target, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"this system does not permit a link: {error}")
