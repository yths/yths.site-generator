import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest

from yths_site_generator import build
from yths_site_generator.config import SiteConfig, load
from yths_site_generator.errors import BuildError
from yths_site_generator.layout import page_minutes, part_seconds, split, stylesheet, words
from yths_site_generator.markdown import marker

from htmlcheck import check

type MakeSite = Callable[[dict[str, str]], Path]

P = PurePosixPath

ESSAY = """\
---
thesis: "The short version: <one> line."
author: A. Writer
date: 1 March 2027
---

# The title with `code`

An introduction.

## First part

One ==key sentence== here.

<aside>**Term.** A [note](02-b.md).</aside>

## Second part

1. One
2. Two

- a
- b
"""


def build_site(config_path: Path, **change: object) -> build.Site:
    config = load(config_path)
    if change:
        config = SiteConfig.from_mapping({**config.to_dict(), **change})
    return build.run(config, config_path.parent)


def article(site: build.Site, path: str) -> str:
    text = site.pages[P(path)]
    return text[text.index("<main>") : text.index("</main>")]


@pytest.fixture
def essay_site(make_site: MakeSite) -> build.Site:
    files = {
        "index.md": "# Home\n",
        "s/index.md": "# Section\n",
        "s/c/index.md": "# Sub\n",
        "s/c/01-a.md": ESSAY,
        "s/c/02-b.md": "# Page B\n\nText.\n",
    }
    return build_site(make_site(files))


def test_reading_times() -> None:
    assert part_seconds(0) == 5 and part_seconds(96) == 25 and part_seconds(230) == 60
    assert page_minutes(0) == 1 and page_minutes(345) == 2 and page_minutes(344) == 1


def test_split() -> None:
    body = (
        marker("h1", "T")
        + "\n<p>intro</p>\n"
        + marker("h2", "A")
        + "\n<p>a b</p>\n"
        + marker("aside", "<p>n</p>\n")
        + marker("h2", "B")
        + "\n<p>c</p>\n"
    )
    result = split(body)
    assert result.title == "T" and result.intro == "<p>intro</p>"
    assert [(p.title, p.body, p.asides) for p in result.parts] == [
        ("A", "<p>a b</p>", ("<p>n</p>\n",)),
        ("B", "<p>c</p>", ()),
    ]
    assert result.parts[0].words == 4 and words("<p>x <b>y</b></p>") == 2


def test_each_page_is_valid(essay_site: build.Site) -> None:
    for output, text in essay_site.pages.items():
        assert check(text).problems == [], output


def test_the_essay(essay_site: build.Site) -> None:
    html = article(essay_site, "s/c/a.html")
    assert '<p class="es-meta">Section / Sub · 1 of 2 · A. Writer · 1 March 2027 · 1 min read</p>' in html
    assert '<h1 class="es-title">The title with <code>code</code></h1>' in html
    assert '<h2 id="es-short">The short version</h2>\n<p>The short version: &lt;one&gt; line.</p>' in html
    assert html.count('<a href="#es-') == 2 and 'aria-label="On this page"' in html
    assert '<span class="es-map-title">1 · First part</span><span class="es-map-time">5 sec</span>' in html
    assert '<p class="es-key">' in html and "<mark>key sentence</mark>" in html
    assert '<div class="es-intro">\n<p>An introduction.</p>\n</div>' in html
    assert '<section class="es-part" id="es-1">\n<span class="es-num" aria-hidden="true">1</span>' in html
    assert '<div class="es-body">\n<h2>First part</h2>' in html


def test_a_margin_note_is_beside_its_part(essay_site: build.Site) -> None:
    html = article(essay_site, "s/c/a.html")
    part = html[html.index('id="es-1"') : html.index('id="es-2"')]
    assert '</div>\n<aside>\n<p><strong>Term.</strong> A <a href="b.html">note</a>.</p>\n</aside>\n</section>' in part


def test_the_footer_has_the_next_page(essay_site: build.Site) -> None:
    first = article(essay_site, "s/c/a.html")
    assert '<a class="es-next" rel="next" href="b.html"><span class="es-next-label">Next</span>' in first
    assert "es-prev" not in first
    second = article(essay_site, "s/c/b.html")
    assert '<a class="es-prev" rel="prev" href="a.html">Previous: The title with code</a>' in second
    assert "es-next" not in second


def test_a_page_without_parts(essay_site: build.Site) -> None:
    html = article(essay_site, "s/c/b.html")
    assert "es-map" not in html and "es-thesis" not in html and "es-key" not in html and "es-part" not in html
    assert '<div class="es-intro">\n<p>Text.</p>\n</div>' in html
    assert '<p class="es-meta">Section / Sub · 2 of 2 · 1 min read</p>' in html


def test_crumbs_of_a_subsection_and_a_section(essay_site: build.Site) -> None:
    assert '<p class="es-meta">Section · 1 min read</p>' in article(essay_site, "s/c/index.html")
    assert '<p class="es-meta">1 min read</p>' in article(essay_site, "s/index.html")


def test_the_layouts_share_one_style() -> None:
    essay, project = stylesheet("essay"), stylesheet("project")
    shared = [rule for rule in essay.splitlines() if rule.replace("es-", "pj-").replace(".es", ".pj") in project]
    # Each space and each rule of the two layouts is a step of the scale.
    assert len(shared) > 50 and ".es-part{" in "".join(shared) and ".es-foot{" in "".join(shared)
    for css in (essay, project):
        assert not re.search(r"(margin|padding|gap|border)[a-z-]*:[^;}]*\d(px|vw)", css)
    assert "pj-" not in essay and "es-" not in project and stylesheet("plain") == ""


def test_the_plain_layout(make_site: MakeSite) -> None:
    site = build_site(make_site({"index.md": "# Home\n", "a.md": ESSAY, "02-b.md": "# B\n"}), layout="plain")
    html = article(site, "a.html")
    assert "es-" not in site.pages[P("a.html")]
    assert "<article>\n<h1>The title with <code>code</code></h1>" in html
    assert "<h2>First part</h2>" in html and "<mark>key sentence</mark>" in html
    assert "<aside>\n<p><strong>Term.</strong>" in html
    assert "\x00" not in html and check(site.pages[P("a.html")]).problems == []
    # Below the spanner navigation, the content starts on the edges of the navigation.
    style = site.pages[P("a.html")].split("</style>")[0]
    assert "body{margin:0}" in style and "padding:var(--gap-2) var(--pad-x) 0" in style
    assert "main>article{padding:var(--gap-block) var(--pad-x) var(--gap-part)}" in style


def test_a_page_without_a_design_has_no_scale(make_site: MakeSite) -> None:
    site = build_site(make_site({"index.md": "# Home\n"}), layout="plain", navigation="list")
    page = site.pages[P("index.html")]
    assert "--pad-x" not in page and "padding" not in page and "margin" not in page


def test_labels_follow_the_configuration(make_site: MakeSite) -> None:
    change = {
        "label_reading_time": "Lesezeit {minutes} Min.",
        "label_seconds": "{seconds} s",
        "label_position": "{index}/{count}",
        "label_short_version": "Kurz",
        "label_contents": "Inhalt",
    }
    files = {
        "index.md": "# H\n",
        "s/index.md": "# S\n",
        "s/c/index.md": "# C\n",
        "s/c/a.md": ESSAY,
        "s/c/02-b.md": "# B\n",
    }
    html = article(build_site(make_site(files), **change), "s/c/a.html")
    assert "2/2 · A. Writer · 1 March 2027 · Lesezeit 1 Min." in html
    assert ">Kurz</h2>" in html and 'aria-label="Inhalt"' in html and ">5 s</span>" in html


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("---\ntitle: X\n---\n# T\n", "the front matter key 'title' is not known"),
        ("---\nthesis:\n---\n# T\n", "the front matter key 'thesis' has no value"),
        ("---\nno colon\n---\n# T\n", "is not 'key: value'"),
        ("---\nthesis: x\n# T\n", "the front matter has no closing line"),
        ("# T\n\n<aside>\n## Heading in a note\n</aside>\n", "a margin note"),
    ],
)
def test_problems_stop_the_build(make_site: MakeSite, text: str, message: str) -> None:
    with pytest.raises(BuildError, match=message):
        build_site(make_site({"index.md": "# H\n", "page.md": text}))


def test_raw_html_other_than_a_top_level_aside_is_text(make_site: MakeSite) -> None:
    files = {"index.md": "# H\n\n<b>bold</b>\n\n> <aside>quoted</aside>\n"}
    html = article(build_site(make_site(files)), "index.html")
    assert "&lt;b&gt;bold&lt;/b&gt;" in html and "&lt;aside&gt;quoted&lt;/aside&gt;" in html
