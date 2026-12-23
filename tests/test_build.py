import io
import posixpath
import re
import shutil
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path, PurePosixPath
from urllib.parse import unquote

import pytest
from PIL import Image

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
        "404.html",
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
    assert sorted(str(file) for file in example.files if file.parts[0] != "cards") == [
        "downloads/checklist.txt",
        "feed.xml",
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
        "sitemap.xml",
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


# ---------- a site with an address ----------

ATOM = "{http://www.w3.org/2005/Atom}"
SITEMAP = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
PART = PurePosixPath("notes/series/part-3.html")


def file(site: build.Site, path: str) -> bytes:
    data = site.files[PurePosixPath(path)]
    assert isinstance(data, bytes)
    return data


def test_the_head_tells_what_the_page_is(example: build.Site) -> None:
    page = example.pages[PART]
    thesis = "If the structure is visible, the interface can be quiet."
    assert f'<meta name="description" content="{thesis}">' in page
    assert '<link rel="canonical" href="https://example.org/notes/series/part-3.html">' in page
    assert '<link rel="alternate" type="application/atom+xml" title="Example" href="../../feed.xml">' in page
    for name, content in [
        ("og:title", "A rule is the smallest map"),
        ("og:site_name", "Example"),
        ("og:type", "article"),
        ("og:url", "https://example.org/notes/series/part-3.html"),
        ("og:description", thesis),
        ("article:published_time", "2026-11-16"),
        ("og:image", "https://example.org/cards/notes/series/part-3.png"),
        ("og:image:width", "1200"),
        ("og:image:height", "630"),
    ]:
        assert f'<meta property="{name}" content="{content}">' in page, name
    assert '<meta name="twitter:card" content="summary_large_image">' in page
    # An index page has the address of its folder. A page without a date is not an article.
    home = example.pages[PurePosixPath("index.html")]
    assert '<link rel="canonical" href="https://example.org/">' in home
    glossary = example.pages[PurePosixPath("reference/glossary/index.html")]
    assert '<link rel="canonical" href="https://example.org/reference/glossary/">' in glossary
    assert '<meta property="og:type" content="website">' in glossary and "article:published_time" not in glossary
    assert 'name="description"' not in example.pages[PurePosixPath("notes/first.html")]


def test_the_icon_is_in_the_page(example: build.Site) -> None:
    page = example.pages[PART]
    match = re.search(r'<link rel="icon" href="(data:image/svg\+xml,[^"]+)">', page)
    assert match is not None and "/" not in match.group(1).split(",", 1)[1]
    svg = ET.fromstring(unquote(match.group(1).split(",", 1)[1]))
    assert svg.tag == "{http://www.w3.org/2000/svg}svg"
    text = svg.find("{http://www.w3.org/2000/svg}text")
    assert text is not None and text.text == "E" and text.get("font-family") == "monospace"
    # The colours of the two modes of the theme.
    style = svg.find("{http://www.w3.org/2000/svg}style")
    assert style is not None and style.text is not None
    assert "rect{fill:#c20082}" in style.text and "prefers-color-scheme:dark" in style.text


def test_the_feed(example: build.Site) -> None:
    feed = ET.fromstring(file(example, "feed.xml"))
    assert feed.findtext(f"{ATOM}title") == "Example" and feed.findtext(f"{ATOM}id") == "https://example.org/"
    assert (
        feed.findtext(f"{ATOM}subtitle")
        == "A site can be a folder of plain text, and a reader can read it as a well-made book."
    )
    links = {link.get("rel"): link.get("href") for link in feed.findall(f"{ATOM}link")}
    assert links == {"self": "https://example.org/feed.xml", "alternate": "https://example.org/"}
    entries = feed.findall(f"{ATOM}entry")
    dated = [text for text in example.pages.values() if "article:published_time" in text]
    assert len(entries) == len(dated) == 9
    # The newest first, and the date of the newest is the date of the feed.
    dates = [entry.findtext(f"{ATOM}updated", "") for entry in entries]
    assert (
        dates == sorted(dates, reverse=True) and feed.findtext(f"{ATOM}updated") == dates[0] == "2026-12-04T00:00:00Z"
    )
    part = next(entry for entry in entries if entry.findtext(f"{ATOM}title") == "A rule is the smallest map")
    assert part.findtext(f"{ATOM}id") == "https://example.org/notes/series/part-3.html"
    assert part.findtext(f"{ATOM}published") == "2026-11-16T00:00:00Z"
    assert part.findtext(f"{ATOM}author/{ATOM}name") == "A. Writer"
    assert part.findtext(f"{ATOM}summary") == "If the structure is visible, the interface can be quiet."
    # A page without an author has the name of the site.
    assert all(entry.findtext(f"{ATOM}author/{ATOM}name") for entry in entries)


def test_the_sitemap(example: build.Site) -> None:
    urls = ET.fromstring(file(example, "sitemap.xml")).findall(f"{SITEMAP}url")
    addresses = [url.findtext(f"{SITEMAP}loc") for url in urls]
    assert len(addresses) == len(example.pages) - 1 and not any("404" in str(address) for address in addresses)
    assert "https://example.org/" in addresses and "https://example.org/reference/glossary/spanner.html" in addresses
    dates = {url.findtext(f"{SITEMAP}loc"): url.findtext(f"{SITEMAP}lastmod") for url in urls}
    assert dates["https://example.org/notes/series/part-3.html"] == "2026-11-16"
    assert dates["https://example.org/notes/first.html"] is None


def test_the_page_for_an_address_that_does_not_exist(example: build.Site) -> None:
    page = example.pages[PurePosixPath("404.html")]
    assert check(page).problems == []
    assert "<title>Page not found – Example</title>" in page
    # A server shows the page at each address: each link starts at the address of the site.
    assert '<base href="https://example.org/">\n<meta name="robots" content="noindex">' in page
    assert '<li><a href="index.html">Example</a></li>\n<li><a href="notes/index.html">Notes</a></li>' in page
    assert "canonical" not in page and "og:" not in page and "aria-current" not in page
    assert PurePosixPath("cards/404.png") not in example.files


def test_the_text_at_the_end_of_each_page(example: build.Site) -> None:
    page = example.pages[PART]
    assert "</main>\n<footer>\n<p>An example site of yths-site-generator." in page
    assert '<a href="../../about-this-site/index.html">About this site</a>' in page
    assert '<a href="../../feed.xml">Feed</a></p>\n</footer>\n<script>' in page
    assert "body>footer{margin:0 var(--pad-x);" in page
    home = example.pages[PurePosixPath("index.html")]
    assert '<a href="about-this-site/index.html">About this site</a>' in home and '<a href="feed.xml">Feed</a>' in home
    # The file of the text is not a page of the site.
    assert not any("footer" in str(output) for output in example.pages)


def test_each_page_has_a_preview_image(example: build.Site) -> None:
    cards = {output for output in example.files if output.parts[0] == "cards"}
    assert cards == {PurePosixPath("cards") / page.with_suffix(".png") for page in example.pages} - {
        PurePosixPath("cards/404.png")
    }
    with Image.open(io.BytesIO(file(example, "cards/notes/series/part-3.png"))) as image:
        assert image.format == "PNG" and image.size == (1200, 630)
        # The highlight colour of the light mode, and some text in the colour of the page.
        colours = {colour for _, colour in image.convert("RGB").getcolors() or []}
        assert image.convert("RGB").getpixel((0, 0)) == (0xC2, 0x00, 0x82) and (0xFF, 0xFA, 0xF9) in colours
    assert all(len(file(example, str(output))) < 30_000 for output in cards)


def test_a_site_without_an_address(make_site: MakeSite) -> None:
    config = make_site({"index.md": "---\nthesis: One sentence.\ndate: 2027-03-01\n---\n\n# Home\n", "a.md": "# A\n"})
    site = run(config)
    assert sorted(map(str, site.pages)) == ["a.html", "index.html"] and site.files == {}
    home = site.pages[PurePosixPath("index.html")]
    # The description and the icon need no address.
    assert '<meta name="description" content="One sentence.">' in home and '<link rel="icon" href="data:' in home
    for text in ("canonical", "og:", "twitter:", "feed.xml", "<base", "<footer"):
        assert text not in home, text
    # With an address but without preview images, and a feed only if a page has a date.
    site = run(config, url="https://example.org/blog/", preview_cards=False)
    assert sorted(map(str, site.files)) == ["feed.xml", "sitemap.xml"]
    home = site.pages[PurePosixPath("index.html")]
    assert '<link rel="canonical" href="https://example.org/blog/">' in home and "og:image" not in home
    assert '<meta name="twitter:card" content="summary">' in home
    assert '<base href="https://example.org/blog/">' in site.pages[PurePosixPath("404.html")]
    assert "https://example.org/blog/a.html" in file(site, "sitemap.xml").decode()


def test_a_site_without_a_date_has_no_feed(make_site: MakeSite) -> None:
    site = run(make_site({"index.md": "# Home\n"}), url="https://example.org/", preview_cards=False)
    assert list(map(str, site.files)) == ["sitemap.xml"]
    assert "application/atom+xml" not in site.pages[PurePosixPath("index.html")]


def test_a_page_can_link_to_the_feed_and_the_sitemap(make_site: MakeSite) -> None:
    files = {
        "index.md": "---\ndate: 2027-03-01\n---\n\n# Home\n",
        "a/b.md": "# B\n\n[Feed](/feed.xml) [Map](../sitemap.xml)\n",
    }
    config = make_site(files)
    page = run(config, url="https://example.org/", preview_cards=False).pages[PurePosixPath("a/b.html")]
    assert '<a href="../feed.xml">Feed</a> <a href="../sitemap.xml">Map</a>' in page
    # A site without an address has no such files, and a site without a date has no feed.
    assert "the link '/feed.xml' has no target" in "\n".join(_problems(config))
    (config.parent / "content" / "index.md").write_text("# Home\n", encoding="utf-8")
    problems = _problems(config, url="https://example.org/", preview_cards=False)
    assert len(problems) == 1 and "the link '/feed.xml' has no target" in problems[0]


def test_a_date_is_year_month_day(make_site: MakeSite) -> None:
    for date in ("1 March 2027", "2027-3-1", "2027-02-30"):
        config = make_site({"index.md": f"---\ndate: {date}\n---\n\n# Home\n"})
        with pytest.raises(
            BuildError, match=rf"index\.md: the date '{date}' must be year-month-day, for example 2027-03-01"
        ):
            run(config)
        shutil.rmtree(config.parent / "content")
        shutil.rmtree(config.parent / "theme")


def test_the_problems_of_the_text_at_the_end(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n", "a/b.md": "# B\n", "_end.md": "## A heading\n\n[Nothing](none.md)\n"})
    with pytest.raises(BuildError, match="the file of the setting footer does not exist"):
        run(config, footer="_footer.md")
    with pytest.raises(BuildError) as error:
        run(config, footer="_end.md")
    # Each problem one time, not one time for each page.
    assert len(error.value.problems) == 2
    assert "_end.md: the link 'none.md' has no target in the content folder" in error.value.problems[0]
    assert "_end.md: the text at the end of each page cannot contain a heading" in error.value.problems[1]
    # Without the design of a navigation or of a layout, the text has no style.
    (config.parent / "content" / "_end.md").write_text("[Home](index.md)\n", encoding="utf-8")
    page = run(config, footer="_end.md", navigation="list", layout="plain").pages[PurePosixPath("a/b.html")]
    assert '<footer>\n<p><a href="../index.html">Home</a></p>\n</footer>' in page and "body>footer" not in page


def test_the_names_that_the_site_makes_itself(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n", "404.md": "# Gone\n", "cards/a.md": "# A\n"})
    (config.parent / "content" / "feed.xml").write_text("<feed/>", encoding="utf-8")
    # Without an address, the site makes none of these files.
    assert sorted(map(str, run(config).pages)) == ["404.html", "cards/a.html", "cards/index.html", "index.html"]
    with pytest.raises(BuildError) as error:
        run(config, url="https://example.org/")
    problems = "\n".join(error.value.problems)
    assert "404.md: the site makes 404.html itself" in problems
    assert "feed.xml: the site makes feed.xml itself" in problems
    assert "a.md: the site makes the folder cards itself" in problems
    assert "the folder cards" not in "\n".join(_problems(config, url="https://example.org/", preview_cards=False))


def test_a_site_for_github_pages(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    # Without an address, GitHub Pages publishes each file as it is, and the site has no domain.
    assert run(config, github_pages=True).files == {PurePosixPath(".nojekyll"): b""}
    assert run(config, url="https://example.org/", preview_cards=False).files.keys() == {PurePosixPath("sitemap.xml")}

    def files(url: str) -> dict[str, bytes | Path]:
        site = run(config, github_pages=True, url=url, preview_cards=False)
        return {str(output): data for output, data in site.files.items()}

    # A domain of the user: the site tells GitHub Pages its name.
    assert files("https://Example.org/")["CNAME"] == b"example.org\n"
    own = files("https://example.org/")
    assert sorted(own) == [".nojekyll", "CNAME", "sitemap.xml"] and own["CNAME"] == b"example.org\n"
    assert files("https://www.example.org/")["CNAME"] == b"www.example.org\n"
    # GitHub gives each other address itself: the address of a user, of a repository, and a path below a domain.
    for url in (
        "https://name.github.io/",
        "https://name.github.io/repository/",
        "https://example.org/blog/",
        "http://localhost:8000/",
    ):
        assert sorted(files(url)) == [".nojekyll", "sitemap.xml"], url


def test_the_domain_file_of_the_writer(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    (config.parent / "content" / "CNAME").write_text("other.example\n", encoding="utf-8")
    # The site contains the file of the writer as it is, if the site does not make the file.
    for change in ({}, {"url": "https://example.org/"}, {"url": "https://name.github.io/", "github_pages": True}):
        site = run(config, preview_cards=False, **change)
        assert site.files[PurePosixPath("CNAME")] == config.parent / "content" / "CNAME"
    problems = _problems(config, url="https://example.org/", github_pages=True, preview_cards=False)
    assert len(problems) == 1 and "CNAME: the site makes CNAME itself" in problems[0]


def _problems(config: Path, **change: object) -> list[str]:
    with pytest.raises(BuildError) as error:
        run(config, **change)
    return list(error.value.problems)


def test_a_font_file_that_the_preview_images_cannot_use(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Home\n"})
    (config.parent / "fonts").mkdir()
    (config.parent / "fonts" / "A.woff2").write_bytes(b"wOF2")
    fonts = [{"path": "fonts/A.woff2", "weight": 400, "style": "normal"}]
    assert run(config, font_files=fonts).files  # Without an address, the build does not read the font.
    with pytest.raises(BuildError, match=r"A\.woff2: the preview images cannot use this font file"):
        run(config, font_files=fonts, url="https://example.org/")
