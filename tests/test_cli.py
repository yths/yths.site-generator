import re
import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from yths_site_generator import build as builder
from yths_site_generator.cli import MARKER, main
from yths_site_generator.config import FontFile, SiteConfig, load

from conftest import EXAMPLE
from conftest import link as make_link


@pytest.fixture
def site(tmp_path: Path) -> Path:
    shutil.copytree(EXAMPLE, tmp_path / "site")
    return tmp_path / "site"


def test_init_proposed(tmp_path: Path) -> None:
    config = tmp_path / "my-site" / "site.toml"
    config.parent.mkdir()
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--proposed"])
    assert result.exit_code == 0, result.output
    assert load(config).title == "my-site"
    assert (tmp_path / "my-site" / "content" / "index.md").read_text(encoding="utf-8") == "# my-site\n"
    assert "Put a theme in" in result.output
    again = CliRunner().invoke(main, ["init", "--config", str(config), "--proposed"])
    assert again.exit_code != 0 and "--force" in again.output


def test_init_asks(tmp_path: Path) -> None:
    config = tmp_path / "site.toml"
    answers = (
        "My site\nde\nhttps://example.org/blog/\ny\n\n\ndocs\n_footer.md\n_icon.png\nserif\noriginal\n80\nn\n"
        "list\nn\nn\nSeite\nStöbern\nZurück\nWeiter\nplain\n" + "\n" * 7 + "Nicht gefunden\nn\nDunkel\nHell\n"
    )
    result = CliRunner().invoke(main, ["init", "--config", str(config)], input=answers)
    assert result.exit_code == 0, result.output
    loaded = load(config)
    assert (loaded.title, loaded.language, loaded.font_fallback) == ("My site", "de", "serif")
    assert (loaded.url, loaded.footer, loaded.label_not_found) == (
        "https://example.org/blog/",
        "_footer.md",
        "Nicht gefunden",
    )
    assert loaded.github_pages is True and loaded.output == "docs" and loaded.icon == "_icon.png"
    assert (loaded.image_format, loaded.image_quality, loaded.preview_cards) == ("original", 80, False)
    assert (loaded.navigation, loaded.label_browse, loaded.label_next) == ("list", "Stöbern", "Weiter")
    assert loaded.label_navigation == "Seite"
    assert loaded.navigation_sticky is False and loaded.navigation_title_case is False
    assert loaded.layout == "plain"
    assert (loaded.mode_toggle, loaded.mode_toggle_label, loaded.mode_toggle_label_light) == (False, "Dunkel", "Hell")


def test_build(site: Path) -> None:
    out = site.parent / "out"
    result = CliRunner().invoke(main, ["build", "--config", str(site / "site.toml"), "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert (out / "notes" / "second.html").is_file() and (out / "images" / "square.webp").is_file()
    assert "16 images are WebP now:" in result.output
    again = CliRunner().invoke(main, ["build", "--config", str(site / "site.toml"), "--out", str(out)])
    assert again.exit_code != 0 and "is not empty" in again.output
    forced = CliRunner().invoke(main, ["build", "--config", str(site / "site.toml"), "--out", str(out), "--force"])
    assert forced.exit_code == 0, forced.output


@pytest.mark.parametrize("out", [".", "..", "content", "theme", "content/sub"])
def test_build_does_not_replace_the_sources(site: Path, out: str) -> None:
    args = ["build", "--config", str(site / "site.toml"), "--out", str(site / out), "--force"]
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0 and "contains the site sources" in result.output
    assert (site / "content" / "index.md").is_file()


@pytest.mark.parametrize(
    ("content", "theme", "output"),
    [("site/content", "site/theme", "site"), ("content", "kept/theme", "kept"), ("pages/content", "theme", "pages")],
)
def test_build_does_not_delete_the_sources_in_the_folder_for_the_site(
    tmp_path: Path, content: str, theme: str, output: str
) -> None:
    # Before, --force deleted the content folder or the theme folder if it was in the folder for the site.
    shutil.copytree(EXAMPLE / "content", tmp_path / content)
    shutil.copytree(EXAMPLE / "theme", tmp_path / theme)
    text = (EXAMPLE / "site.toml").read_text(encoding="utf-8")
    for name, value in (("content", content), ("theme", theme), ("output", output)):
        text = re.sub(rf'(?m)^{name} = ".*"$', f'{name} = "{value}"', text)
    config = tmp_path / "site.toml"
    config.write_text(text, encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config), "--force"])
    assert result.exit_code != 0 and "contains the site sources" in result.output
    assert (tmp_path / content / "index.md").is_file() and (tmp_path / theme / "palette.json").is_file()


def test_build_does_not_delete_a_font_file(site: Path) -> None:
    (site / "fonts").mkdir()
    (site / "fonts" / "A.woff2").write_bytes(b"wOF2")
    config = site / "site.toml"
    text = config.read_text(encoding="utf-8")
    text = text.replace("font_files = []", 'font_files = [{ path = "fonts/A.woff2", weight = 400, style = "normal" }]')
    config.write_text(text.replace('output = "out"', 'output = "fonts"'), encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config), "--force"])
    assert result.exit_code != 0 and "contains the site sources" in result.output
    assert (site / "fonts" / "A.woff2").is_file()


def test_build_tells_a_problem_of_the_folder_before_it_builds(site: Path) -> None:
    config = site / "site.toml"
    # A file with the name of the folder.
    (site / "out").write_text("a file", encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.exit_code != 0 and "out is a file" in result.output and "Traceback" not in result.output
    assert not isinstance(result.exception, OSError)
    (site / "out").unlink()
    # A folder that is not empty stops the command before the build: a problem of the content does not show.
    (site / "out").mkdir()
    (site / "out" / "old.txt").write_text("old", encoding="utf-8")
    (site / "out" / MARKER).write_text("", encoding="utf-8")
    (site / "content" / "bad.md").write_text("no heading\n", encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.exit_code != 0 and "is not empty" in result.output and "bad.md" not in result.output
    # With --force, a site with a problem keeps the old files.
    result = CliRunner().invoke(main, ["build", "--config", str(config), "--force"])
    assert result.exit_code != 0 and "bad.md" in result.output and (site / "out" / "old.txt").is_file()


def test_build_deletes_only_the_files_of_a_folder_that_the_tool_made(site: Path, tmp_path: Path) -> None:
    config = site / "site.toml"
    # A folder of the user: a repository and a document. Before, --force deleted them.
    work = tmp_path / "work"
    (work / ".git").mkdir(parents=True)
    (work / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
    (work / "thesis.txt").write_text("a document", encoding="utf-8")
    for force in ([], ["--force"]):
        result = CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(work), *force])
        assert result.exit_code != 0 and "this tool did not make it" in result.output and MARKER in result.output
    assert (work / ".git" / "HEAD").is_file() and (work / "thesis.txt").read_text(encoding="utf-8") == "a document"
    assert not (work / "index.html").exists()
    # A folder that the tool made has the file, and --force replaces its files.
    out = tmp_path / "out"
    first = CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(out)])
    assert first.exit_code == 0 and (out / MARKER).is_file() and str(out / MARKER) in first.output
    (out / "old.txt").write_text("old", encoding="utf-8")
    assert (
        "Use --force to replace it"
        in CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(out)]).output
    )
    again = CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(out), "--force"])
    assert again.exit_code == 0 and not (out / "old.txt").exists() and (out / MARKER).is_file()
    # An empty folder, and a folder that does not exist, need no file.
    (tmp_path / "empty").mkdir()
    assert CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(tmp_path / "empty")]).exit_code == 0


def test_build_into_a_link_to_a_folder(site: Path, tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir()
    (real / "old.txt").write_text("old", encoding="utf-8")
    (real / "old").mkdir()
    (real / MARKER).write_text("", encoding="utf-8")
    link = tmp_path / "link"
    make_link(link, real)
    args = ["build", "--config", str(site / "site.toml"), "--out", str(link), "--force"]
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0, result.output
    # The link stays, the old files do not.
    assert link.is_symlink() and (real / "index.html").is_file()
    assert not (real / "old.txt").exists() and not (real / "old").exists()


def test_the_problems_of_the_settings_name_the_file(site: Path) -> None:
    config = site / "site.toml"
    text = config.read_text(encoding="utf-8")
    config.write_text(
        text.replace('language = "en"', 'language = "english language"') + 'colour = "blue"\n', encoding="utf-8"
    )
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    lines = [line.removeprefix("Error: ") for line in result.output.splitlines()]
    assert result.exit_code != 0 and len(lines) == 3 and all(line.startswith(f"{config}: ") for line in lines[:2])
    assert "unknown parameters: colour" in lines[0] and "language is not valid" in lines[1]
    # The last line tells the command that corrects the file.
    assert f"init --update --config {config}" in lines[2]
    config.write_text("title = = 1", encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.output.count(str(config)) == 1 and "the file is not valid TOML" in result.output
    config.write_bytes(b'title = "Caf\xe9"\n')
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.exit_code != 0 and "the file is not UTF-8 text" in result.output
    assert not isinstance(result.exception, UnicodeDecodeError)


def test_init_makes_the_folder_of_the_file(tmp_path: Path) -> None:
    config = tmp_path / "new" / "folder" / "site.toml"
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--proposed"])
    assert result.exit_code == 0, result.output
    assert load(config).title == "folder" and (config.parent / "content" / "index.md").is_file()


def test_build_with_a_problem_writes_nothing(site: Path) -> None:
    (site / "content" / "bad.md").write_text("no heading\n", encoding="utf-8")
    out = site.parent / "out"
    result = CliRunner().invoke(main, ["build", "--config", str(site / "site.toml"), "--out", str(out)])
    assert result.exit_code != 0 and "bad.md" in result.output
    assert not out.exists()


def test_build_writes_to_the_folder_of_the_setting(site: Path, tmp_path: Path) -> None:
    config = site / "site.toml"
    text = config.read_text(encoding="utf-8")
    assert text.count('output = "out"') == 1
    assert CliRunner().invoke(main, ["build", "--config", str(config)]).exit_code == 0
    assert (site / "out" / "index.html").is_file()
    # The folder is relative to the configuration file, not to the current folder.
    config.write_text(text.replace('output = "out"', 'output = "docs"'), encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.exit_code == 0 and (site / "docs" / "index.html").is_file()
    assert "is not empty" in CliRunner().invoke(main, ["build", "--config", str(config)]).output
    # The option replaces the setting for one build.
    other = tmp_path / "other"
    assert CliRunner().invoke(main, ["build", "--config", str(config), "--out", str(other)]).exit_code == 0
    assert (other / "index.html").is_file()
    # A folder with the sources of the site is not a folder for the site.
    config.write_text(text.replace('output = "out"', 'output = "content/site"'), encoding="utf-8")
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert result.exit_code != 0 and "contains the site sources" in result.output


def test_build_for_github_pages(site: Path, tmp_path: Path) -> None:
    text = (site / "site.toml").read_text(encoding="utf-8")
    assert text.count("github_pages = false") == 1 and text.count('url = "https://example.org/"') == 1
    text = text.replace("github_pages = false", "github_pages = true").replace('output = "out"', 'output = "docs"')
    (site / "site.toml").write_text(text, encoding="utf-8")
    docs = site / "docs"
    for _ in range(2):
        # The second build deletes the folder and writes the two files again.
        result = CliRunner().invoke(main, ["build", "--config", str(site / "site.toml"), "--force"])
        assert result.exit_code == 0, result.output
        assert (docs / ".nojekyll").read_bytes() == b"" and (docs / "CNAME").read_text(
            encoding="utf-8"
        ) == "example.org\n"
        assert (docs / "404.html").is_file() and (docs / "index.html").is_file()


def test_build_without_configuration(tmp_path: Path) -> None:
    result = CliRunner().invoke(main, ["build", "--config", str(tmp_path / "site.toml")])
    assert result.exit_code != 0 and "init" in result.output


def test_init_takes_each_proposed_value(tmp_path: Path) -> None:
    config = tmp_path / "site.toml"
    result = CliRunner().invoke(main, ["init", "--config", str(config)], input="\n" * 40)
    assert result.exit_code == 0, result.output
    # A site without an address and without a text at the end of each page: the two proposed values are empty.
    assert load(config) == SiteConfig.proposed(tmp_path.name)
    assert (load(config).url, load(config).footer) == ("", "")


def _old_file(site: Path) -> Path:
    """Change the configuration file of ``site`` into a file from a different version of the tool."""
    config = site / "site.toml"
    lines = config.read_text(encoding="utf-8").splitlines(keepends=True)
    # The file does not have one setting, has a value that is not valid now, and has a setting that is not known.
    lines = [line for line in lines if not line.startswith("label_navigation = ")]
    text = "".join(lines).replace('navigation = "map"', 'navigation = "spanner"')
    assert text.count('navigation = "spanner"') == 1 and text.count('\ntitle = "') == 1
    assert text.count("font_files = []") == 1
    text = text.replace("font_files = []", 'font_files = [{ path = "a.woff2", weight = 400, style = "normal" }]')
    config.write_text(text.replace('\ntitle = "', '\ntitle = "My ') + 'colour = "blue"\n', encoding="utf-8")
    return config


def test_init_update_keeps_the_values_and_asks_for_the_other_settings(site: Path) -> None:
    before = load(site / "site.toml")
    assert before.navigation == "map"
    config = _old_file(site)
    assert CliRunner().invoke(main, ["build", "--config", str(config)]).exit_code != 0
    # The two questions are in the sequence of the settings: the navigation, then its name.
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update"], input="list\nSeite\n")
    assert result.exit_code == 0, result.output
    after = load(config)
    assert (after.navigation, after.label_navigation, after.title) == ("list", "Seite", f"My {before.title}")
    # A list setting has no question. Its value stays also.
    assert after.font_files == (FontFile("a.woff2", 400, "normal"),)
    changed = {"navigation", "label_navigation", "title", "font_files"}
    assert all(value == after.to_dict()[name] for name, value in before.to_dict().items() if name not in changed)
    assert "navigation must be one of map, list" in result.output
    assert "does not have the setting label_navigation" in result.output
    assert "does not have the setting colour" in result.output
    # The command asks nothing about a setting that has a valid value.
    assert result.output.count("\nThe file ") == 2 and "Site title" not in result.output
    # The content stays as it is.
    assert not (site / "content" / "index.md").read_text(encoding="utf-8").startswith(f"# {after.title}\n")
    # The file is complete now: the build reads it, and stops only because the font file is not there.
    result = CliRunner().invoke(main, ["build", "--config", str(config)])
    assert "init --update" not in result.output and "a.woff2" in result.output


def test_init_update_with_the_proposed_values_asks_nothing(site: Path) -> None:
    config = _old_file(site)
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update", "--proposed"])
    assert result.exit_code == 0, result.output
    proposed = SiteConfig.proposed()
    assert (load(config).navigation, load(config).label_navigation) == (proposed.navigation, proposed.label_navigation)
    assert 'navigation = "map"' in result.output and load(config).title.startswith("My ")
    # A complete file stays as it is, and the command asks nothing.
    text = config.read_text(encoding="utf-8")
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update"])
    assert result.exit_code == 0 and config.read_text(encoding="utf-8") == text


def test_init_update_needs_a_file_that_it_can_read(tmp_path: Path) -> None:
    config = tmp_path / "site.toml"
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update"])
    assert result.exit_code != 0 and "does not exist" in result.output and not config.exists()
    config.write_text("title = = 1", encoding="utf-8")
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update"])
    assert result.exit_code != 0 and "the file is not valid TOML" in result.output
    assert config.read_text(encoding="utf-8") == "title = = 1"
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update", "--force"])
    assert result.exit_code != 0 and "not the two" in result.output
    # Without an option, the message names the two options.
    result = CliRunner().invoke(main, ["init", "--config", str(config)])
    assert result.exit_code != 0 and "--update" in result.output and "--force" in result.output


def test_build_keeps_the_old_site_if_it_cannot_write_the_new_site(
    site: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    out = tmp_path / "out"
    args = ["build", "--config", str(site / "site.toml"), "--out", str(out), "--force"]
    assert CliRunner().invoke(main, args).exit_code == 0
    before = {path.relative_to(out): path.read_bytes() for path in out.rglob("*") if path.is_file()}
    write = builder.write

    def fail(built: builder.Site, folder: Path) -> list[Path]:
        # The disk is full after the tool wrote the files.
        write(built, folder)
        raise OSError(28, "No space left on device", str(folder / "index.html"))

    monkeypatch.setattr(builder, "write", fail)
    result = CliRunner().invoke(main, args)
    assert result.exit_code != 0 and "No space left on device" in result.output
    assert {path.relative_to(out): path.read_bytes() for path in out.rglob("*") if path.is_file()} == before
    # The tool removes the folder in which it wrote the new site.
    assert [path.name for path in tmp_path.iterdir() if path.name not in ("site", "out")] == []
    monkeypatch.undo()
    result = CliRunner().invoke(main, args)
    assert result.exit_code == 0 and sorted(path.name for path in tmp_path.iterdir()) == ["out", "site"]
    # Each path in the output is a path of the site, not of the folder in which the tool wrote it.
    assert str(out / "index.html") in result.output.splitlines() and str(out / MARKER) in result.output.splitlines()


def test_init_update_changes_only_the_configuration_file(tmp_path: Path) -> None:
    config = tmp_path / "site.toml"
    config.write_text('title = "Mine"\n', encoding="utf-8")
    result = CliRunner().invoke(main, ["init", "--config", str(config), "--update", "--proposed"])
    assert result.exit_code == 0, result.output
    assert load(config) == SiteConfig.proposed("Mine")
    # The command makes no first page and tells nothing about the theme: the site exists.
    assert [path.name for path in tmp_path.iterdir()] == ["site.toml"] and "Put a theme" not in result.output
