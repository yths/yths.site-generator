import re
from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest

from yths_site_generator import build
from yths_site_generator.config import load
from yths_site_generator.errors import BuildError
from yths_site_generator.layout import ARROW, subtitle

from htmlcheck import check

type MakeSite = Callable[[dict[str, str]], Path]

P = PurePosixPath

PROJECT = """\
---
layout: project
promise: Show the <whole> site.
kind: Case study
date: 1 March 2027
image: /images/hero.png
image_alt: The main image
cta_label: Get the code
cta_url: https://example.org/code
cta_note: Opens example.org
secondary_label: Read the notes
secondary_url: /notes.md
---

# A project

An introduction.

## The problem | Why it exists

Text with ==a key sentence==.

<aside>**Note.** A margin note.</aside>

## The proof | What can be checked

- **0** dependencies
- **2** *modes*

> A quoted sentence.
>
> — A. Person, role

![Before. The old one](/images/a.png)
![After. The new one](/images/b.png)

![One](/images/a.png)
![Two](/images/b.png)
![Three](/images/a.png)
"""

#: A PNG of 4 by 3 pixels: the signature and the header chunk are enough for its size.
PNG = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x04\x00\x00\x00\x03\x08\x02\x00\x00\x00\x00\x00\x00\x00"


def site(make_site: MakeSite, files: dict[str, str]) -> build.Site:
    config = make_site(files)
    for name in ("hero.png", "a.png", "b.png"):
        (config.parent / "content" / "images" / name).write_bytes(PNG)
    return build.run(load(config), config.parent)


@pytest.fixture
def page(make_site: MakeSite) -> str:
    files = {"index.md": "# Home\n", "notes.md": "# Notes\n", "work/index.md": "# Work\n"}
    files |= {"work/sub/index.md": "# Sub\n", "work/sub/01-a.md": PROJECT, "work/sub/02-b.md": "# B\n"}
    result = site(make_site, {**files, "images/.keep": ""})
    return result.pages[P("work/sub/a.html")]


def test_the_page_is_valid(page: str) -> None:
    assert check(page).problems == []
    assert '<article class="pj">' in page and "es-" not in page.split("<main>")[1]


def test_the_header(page: str) -> None:
    assert '<p class="pj-meta">Work / Sub · 1 of 2 · Case study · 1 March 2027 · 1 min read</p>' in page
    assert '<h1 class="pj-title">A project</h1>' in page
    assert '<h2 id="pj-promise">The promise</h2>\n<p>Show the &lt;whole&gt; site.</p>' in page
    assert '<figure class="pj-hero"><img src="../../images/hero.png" alt="The main image" width="4" height="3"' in page


def test_the_map_has_the_subtitles_and_the_closing_block(page: str) -> None:
    nav = page[page.index('<nav class="pj-map"') : page.index("</nav>", page.index('<nav class="pj-map"'))]
    assert '<span class="pj-map-title">1 · The problem</span><span class="pj-map-sub">Why it exists</span>' in nav
    assert '<a href="#pj-get"><span class="pj-map-title">3 · Get it</span>' in nav
    assert "<h2>The problem</h2>" in page and "| Why it exists</h2>" not in page


def test_facts_shots_and_quote(page: str) -> None:
    assert '<dl class="pj-facts">\n<div><dt>dependencies</dt><dd>0</dd></div>' in page
    assert "<div><dt><em>modes</em></dt><dd>2</dd></div>" in page
    assert '<figure class="pj-quote">\n<blockquote>\n<p>A quoted sentence.</p>\n</blockquote>' in page
    assert "<figcaption>A. Person, role</figcaption>" in page
    assert '<div class="pj-shots pj-shots-2">' in page and '<div class="pj-shots pj-shots-3">' in page
    assert "<figcaption><strong>Before.</strong> The old one</figcaption>" in page
    assert "<figcaption>Three</figcaption>" in page


def test_the_closing_block(page: str) -> None:
    get = page[page.index('<section class="pj-get"') :]
    assert '<h2 id="pj-get-h">3 · Get it</h2>\n<p>The project itself lives outside this site.</p>' in get
    assert f'<a class="pj-cta" href="https://example.org/code"><span>Get the code</span>{ARROW}</a>' in get
    # A link inside the site gets no arrow.
    assert '<a class="pj-second" href="../../notes.html"><span>Read the notes</span></a>' in get
    assert '<a class="pj-next" rel="next" href="b.html">' in get


def test_only_the_project_layout_has_its_style(page: str) -> None:
    assert ".pj{" in page and ".es{" not in page


def test_the_essay_does_not_change_project_blocks(make_site: MakeSite) -> None:
    config = make_site({"index.md": "# Essay\n\n- **0** dependencies\n\n> Quote.\n>\n> — Name\n"})
    page = build.run(load(config), config.parent).pages[P("index.html")]
    assert "<ul>\n<li><strong>0</strong> dependencies</li>" in page and "pj-facts" not in page.split("<main>")[1]
    assert "<blockquote>\n<p>Quote.</p>\n<p>— Name</p>\n</blockquote>" in page


def test_a_page_selects_its_layout(make_site: MakeSite) -> None:
    config = make_site({"index.md": "---\nlayout: plain\n---\n\n# Home\n\n## Part\n"})
    page = build.run(load(config), config.parent).pages[P("index.html")]
    assert "<article>\n<h1>Home</h1>" in page and ".es{" not in page


def test_a_minimal_project_page(make_site: MakeSite) -> None:
    config = make_site({"index.md": "---\nlayout: project\n---\n\n# Home\n\nText.\n"})
    page = build.run(load(config), config.parent).pages[P("index.html")]
    assert check(page).problems == []
    assert "pj-promise" not in page.split("<main>")[1] and "pj-get" not in page.split("<main>")[1]
    assert "pj-map" not in page.split("<main>")[1] and "pj-hero" not in page.split("<main>")[1]


@pytest.mark.parametrize(
    ("front", "message"),
    [
        ("layout: project\nthesis: A thesis.", "the front matter key 'thesis' is not for the project layout"),
        ("promise: A promise.", "the front matter key 'promise' is not for the essay layout"),
        ("layout: poster", "the layout 'poster' is not known"),
        ("layout: project\nimage: a.png", "the front matter key 'image' needs 'image_alt'"),
        ("layout: project\ncta_label: Go", "the front matter key 'cta_label' needs 'cta_url'"),
        ("layout: project\nclosing: Bye.", "the front matter key 'closing' needs 'cta_url'"),
        ("layout: project\ncta_label: Go\ncta_url: javascript:alert(1)", "must be a path, an http(s) or a mailto"),
        ("layout: project\ncta_label: Go\ncta_url: missing.md", "the link 'missing.md' has no target"),
        ("layout: project\nimage: missing.png\nimage_alt: A", "the link 'missing.png' has no target"),
    ],
)
def test_front_matter_problems(make_site: MakeSite, front: str, message: str) -> None:
    config = make_site({"index.md": f"---\n{front}\n---\n\n# Home\n"})
    with pytest.raises(BuildError) as error:
        build.run(load(config), config.parent)
    assert any(re.search(re.escape(message), problem) for problem in error.value.problems), error.value.problems


def test_subtitle() -> None:
    assert subtitle("The problem | Why it exists") == ("The problem", "Why it exists")
    assert subtitle("A|B") == ("A|B", "")
