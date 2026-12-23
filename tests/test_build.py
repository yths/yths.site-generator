import posixpath
import re
import shutil
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest

from yths_site_generator import build
from yths_site_generator.config import FontFile, SiteConfig, load
from yths_site_generator.errors import BuildError

from conftest import EXAMPLE
from htmlcheck import check

type MakeSite = Callable[[dict[str, str]], Path]


@pytest.fixture(scope="module")
def example() -> build.Site:
    return build.run(load(EXAMPLE / "site.toml"), EXAMPLE)


def run(config_path: Path, **change: object) -> build.Site:
    config = load(config_path)
    if change:
        config = SiteConfig.from_mapping({**config.to_dict(), **change})
    return build.run(config, config_path.parent)


def test_the_structure_of_the_example(example: build.Site) -> None:
    pages = sorted(str(page) for page in example.pages if page.parent.name != "glossary")
    assert pages == [
        "about-this-site/index.html",
        "index.html",
        "notes/figures.html",
        "notes/first.html",
        "notes/index.html",
        "notes/second.html",
        "notes/series/index.html",
        "notes/series/part-1.html",
        "notes/series/part-2.html",
        "notes/series/part-3.html",
        "notes/series/part-4.html",
        "notes/series/part-5.html",
        "notes/series/sources/further-reading.html",
        "notes/series/sources/index.html",
        "notes/series/sources/notes-on-the-images.html",
        "projects/index.html",
        "projects/tools/index.html",
        "projects/tools/site-generator.html",
        "projects/tools/spanner-navigation.html",
        "projects/tools/theme-format.html",
        "reference/index.html",
        "reference/settings.html",
    ]
    # The glossary has its index page and a long row of pages.
    glossary = [page for page in example.pages if page.parent.name == "glossary"]
    assert len(glossary) > 60
    # A draft is not on the site.
    assert not any("draft" in str(page) for page in example.pages)
    assert sorted(map(str, example.files)) == [
        "downloads/checklist.txt",
        "images/contrast.webp",
        "images/dots.webp",
        "images/dusk.webp",
        "images/layout-shift.webp",
        "images/measure.webp",
        "images/paper.webp",
        "images/projects/generator-hero.webp",
        "images/projects/palette-dark.webp",
        "images/projects/palette-light.webp",
        "images/projects/phone-dark.webp",
        "images/projects/phone-essay.webp",
        "images/projects/phone-map.webp",
        "images/projects/spanner-after.webp",
        "images/projects/spanner-before.webp",
        "images/projects/spanner-hero.webp",
        "images/site-map.webp",
        "images/square.webp",
    ]


def test_the_images_of_the_example_are_webp(example: build.Site) -> None:
    # Each PNG, GIF and JPEG image is smaller as WebP. The WebP image of the writer stays as it is.
    assert len(example.converted) == 16 and PurePosixPath("images/paper.webp") not in example.converted
    for output, source in example.converted.items():
        data = example.files[output]
        assert isinstance(data, bytes) and data[8:12] == b"WEBP" and len(data) < source.stat().st_size, output
    assert example.files[PurePosixPath("images/paper.webp")] == EXAMPLE / "content" / "images" / "paper.webp"
    assert example.files[PurePosixPath("downloads/checklist.txt")] == EXAMPLE / "content/downloads/checklist.txt"


def test_an_image_gets_its_new_name_in_each_link(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n\n![A picture](img/a.png)\n\n[The file](img/a.png)\n"})
    image = config.parent / "content" / "img" / "a.png"
    image.parent.mkdir()
    shutil.copyfile(EXAMPLE / "content" / "images" / "contrast.png", image)
    site = run(config)
    page = site.pages[PurePosixPath("index.html")]
    assert '<img src="img/a.webp" alt="A picture" width="1200" height="300"' in page
    assert '<a href="img/a.webp">The file</a>' in page
    assert list(map(str, site.files)) == ["img/a.webp"] and site.converted == {PurePosixPath("img/a.webp"): image}
    # With the original format, the site contains the file as it is.
    original = run(config, image_format="original")
    assert '<img src="img/a.png"' in original.pages[PurePosixPath("index.html")]
    assert original.files == {PurePosixPath("img/a.png"): image} and original.converted == {}


def test_two_images_with_one_name_stop_the_build(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    folder = config.parent / "content"
    shutil.copyfile(EXAMPLE / "content" / "images" / "contrast.png", folder / "a.png")
    shutil.copyfile(EXAMPLE / "content" / "images" / "paper.webp", folder / "a.webp")
    with pytest.raises(BuildError, match=r"a\.png: its WebP image gets the name a\.webp, but a\.webp has this name"):
        run(config)
    assert sorted(map(str, run(config, image_format="original").files)) == ["a.png", "a.webp"]


def test_each_page_is_valid(example: build.Site) -> None:
    for output, text in example.pages.items():
        assert check(text).problems == [], output


def test_each_relative_link_has_a_target(example: build.Site) -> None:
    outputs = set(example.pages) | set(example.files)
    for output, text in example.pages.items():
        for url in check(text).urls:
            if url.startswith("#") or re.match(r"[a-z]+:", url):
                continue
            target = PurePosixPath(posixpath.normpath(posixpath.join(str(output.parent), url.split("#")[0])))
            assert target in outputs, f"{output}: {url}"


def test_no_page_loads_from_another_location(example: build.Site) -> None:
    for text in example.pages.values():
        assert "//" not in "".join(check(text).loads)
        # Each script is inline: one in the head, one at the end of the body.
        assert text.count("<script>") == 2 and "<script src" not in text
        assert not re.search(r"url\((?!\"(\.\./)*fonts/)", text)


def test_navigation_and_current_page(example: build.Site) -> None:
    page = example.pages[PurePosixPath("notes/first.html")]
    assert '<div class="sn-col is-open">\n<a class="sn-sec sn-trunc" href="index.html" title="Notes">Notes</a>' in page
    assert '<a class="sn-sub is-on" href="first.html" title="First note" aria-current="page">' in page
    assert '<a class="sn-root" href="../index.html" title="Example">' in page
    assert '<a href="second.html#lists">' in page
    section = example.pages[PurePosixPath("notes/index.html")]
    # The folder "notes" has no index.md: its title is the folder name with a capital first letter.
    assert 'href="index.html" title="Notes" aria-current="page">Notes</a>' in section
    assert "<title>Notes – Example</title>" in section and ">Notes</h1>" in section
    assert "<title>First note – Example</title>" in page
    assert "<title>Example</title>" in example.pages[PurePosixPath("index.html")]


def test_images_and_figures(example: build.Site) -> None:
    home = example.pages[PurePosixPath("index.html")]
    assert '<figure>\n<img src="images/site-map.webp" alt="The navigation as a diagram' in home
    assert "<figcaption>The map at the top of each page. Each rule spans the rules below it.</figcaption>" in home
    inline = example.pages[PurePosixPath("notes/second.html")]
    assert '<img src="../images/square.webp" alt="a grey square" width="64" height="64" loading="lazy"' in inline
    figures = example.pages[PurePosixPath("notes/figures.html")]
    for name, width, height in [("dusk.webp", 1600, 900), ("paper.webp", 1200, 600), ("dots.webp", 600, 300)]:
        assert re.search(
            rf'<img src="../images/{re.escape(name)}" alt="[^"]+" width="{width}" height="{height}"', figures
        )


def test_raw_html_is_text(example: build.Site) -> None:
    assert "&lt;b&gt;this&lt;/b&gt;" in example.pages[PurePosixPath("notes/first.html")]


def test_a_number_prefix_sets_the_sequence(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n", "02-a.md": "# A\n", "01-b.md": "# B\n"}))
    home = site.pages[PurePosixPath("index.html")]
    assert home.index('href="b.html"') < home.index('href="a.html"')


def test_a_folder_without_markdown_is_not_a_section(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n", "files/a.txt": "a", ".hidden.md": "#", "_draft.md": "#"}))
    assert list(map(str, site.pages)) == ["index.html"]
    assert list(map(str, site.files)) == ["files/a.txt"]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("No heading.\n", "exactly one '# ' heading, it has 0"),
        ("# One\n\n# Two\n", "exactly one '# ' heading, it has 2"),
        ("## First\n\n# Title\n", "the first heading must be the '# ' heading"),
        ("# Title\n\n### Deep\n", "'Deep' \\(level 3\\) follows a heading of level 1"),
        ("# Title\n\n[x](missing.md)\n", "the link 'missing.md' has no target"),
        ("# Title\n\n![x](missing.png)\n", "the link 'missing.png' has no target"),
        ("# Title\n\n[x](../../outside.md)\n", "has no target"),
    ],
)
def test_content_problems_stop_the_build(make_site: MakeSite, text: str, message: str) -> None:
    config = make_site({"index.md": "# Home\n", "page.md": text})
    with pytest.raises(BuildError, match=message) as error:
        run(config)
    assert "page.md" in str(error.value)


def test_all_problems_are_reported(make_site: MakeSite) -> None:
    with pytest.raises(BuildError) as error:
        run(make_site({"a.md": "text\n", "b.md": "# B\n\n[x](nope.md)\n"}))
    assert len(error.value.problems) == 2


def test_two_sources_for_one_output_stop_the_build(make_site: MakeSite) -> None:
    with pytest.raises(BuildError, match=r"the site has a\.html already"):
        run(make_site({"a.md": "# A\n", "01-a.md": "# A\n"}))


def test_links_are_rewritten(make_site: MakeSite) -> None:
    files = {
        "index.md": "# Home\n\n[d](01-docs/) [p](01-docs/02-page.md?x=1#part) [r](/01-docs/02-page.md) [e](https://a.b/c.md)\n",
        "01-docs/02-page.md": "# Page\n\n[home](../index.md) [docs](./)\n",
    }  # fmt: skip
    site = run(make_site(files))
    home = site.pages[PurePosixPath("index.html")]
    assert 'href="docs/index.html"' in home
    assert 'href="docs/page.html?x=1#part"' in home
    assert 'href="docs/page.html"' in home
    assert 'href="https://a.b/c.md"' in home
    page = site.pages[PurePosixPath("docs/page.html")]
    assert 'href="../index.html">home' in page and 'href="index.html">docs' in page


def test_a_generated_root_index(make_site: MakeSite) -> None:
    site = run(make_site({"a.md": "# A\n"}))
    home = site.pages[PurePosixPath("index.html")]
    assert '<h1 class="es-title">Test</h1>' in home and '<li><a href="a.html">A</a></li>' in home
    assert check(home).problems == []


def test_font_files(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n", "sub/page.md": "# Page\n"})
    (config.parent / "fonts").mkdir()
    for name in ("A-Regular.woff2", "A-Bold.woff2"):
        (config.parent / "fonts" / name).write_bytes(b"wOF2")
    fonts = [
        {"path": "fonts/A-Regular.woff2", "weight": 400, "style": "normal"},
        {"path": "fonts/A-Bold.woff2", "weight": 700, "style": "normal"},
    ]
    site = run(config, font_files=fonts)
    assert {"fonts/A-Regular.woff2", "fonts/A-Bold.woff2"} <= set(map(str, site.files))
    page = site.pages[PurePosixPath("sub/page.html")]
    # Only the regular face is preloaded. The other faces load when a page uses them.
    assert page.count('rel="preload"') == 1
    assert '<link rel="preload" href="../fonts/A-Regular.woff2" as="font" type="font/woff2" crossorigin>' in page
    assert 'url("../fonts/A-Bold.woff2")' in page


def test_a_missing_font_file_stops_the_build(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    with pytest.raises(BuildError, match="the font file does not exist"):
        run(config, font_files=[FontFile("fonts/none.woff2", 400, "normal")])


def test_write(example: build.Site, tmp_path: Path) -> None:
    written = build.write(example, tmp_path / "out")
    assert len(written) == len(example.pages) + len(example.files)
    assert (tmp_path / "out" / "notes" / "first.html").read_text(encoding="utf-8").startswith("<!doctype html>")
    assert (tmp_path / "out" / "images" / "dusk.webp").read_bytes() == example.files[PurePosixPath("images/dusk.webp")]
    assert (tmp_path / "out" / "downloads" / "checklist.txt").is_file()


def test_the_mode_button(example: build.Site) -> None:
    page = example.pages[PurePosixPath("notes/first.html")]
    # Without JavaScript the button stays hidden, and the page follows the system mode.
    # The button shows the mode that it selects. The script changes its text to the other label.
    assert (
        '<button type="button" id="mode-toggle" class="sn-mode" data-light="Light mode" hidden>Dark mode</button>'
        in page
    )
    assert "t=[b.textContent,b.dataset.light]" in page and "b.textContent=t[+dark()]" in page
    assert "aria-pressed" not in page
    head, body = page.split("</head>")
    assert 'localStorage.getItem("mode")' in head and head.index("<script>") < head.index("<style>")
    assert 'getElementById("mode-toggle")' in body


def test_no_mode_button(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n"}), mode_toggle=False)
    page = site.pages[PurePosixPath("index.html")]
    assert "mode-toggle" not in page and "data-mode" not in page and "localStorage" not in page


def test_no_script_with_the_list_navigation_and_no_mode_button(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n", "a.md": "# A\n"}), mode_toggle=False, navigation="list")
    page = site.pages[PurePosixPath("a.html")]
    assert "<script" not in page and "<button" not in page and "sn-" not in page
    # The list navigation has no design, but the essay layout has: the page has the scale.
    assert "--pad-x:" in page
    assert '<nav aria-label="Site">\n<ul>\n<li><a href="a.html" aria-current="page">A</a></li>' in page
    assert check(page).problems == []
