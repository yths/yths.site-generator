from collections.abc import Callable
from pathlib import Path, PurePosixPath

import pytest

from yths_site_generator import build
from yths_site_generator.config import SiteConfig, load
from yths_site_generator.navigation import Location, Node, Tree, locate

from htmlcheck import check

type MakeSite = Callable[[dict[str, str]], Path]

P = PurePosixPath

# A site with each level: sections, subsections, items, and a page below the tree.
FILES = {
    "index.md": "# Home\n",
    "01-top.md": "# Top page\n",
    "02-guide/index.md": "# Guide\n",
    "02-guide/01-start.md": "# Start\n",
    "02-guide/02-topics/index.md": "# Topics\n",
    "02-guide/02-topics/01-one.md": "# One\n",
    "02-guide/02-topics/02-two.md": "# Two\n",
    "02-guide/02-topics/03-three.md": "# Three\n",
    "02-guide/02-topics/deep/page.md": "# Deep\n",
}


def build_site(config_path: Path, **change: object) -> build.Site:
    config = load(config_path)
    if change:
        config = SiteConfig.from_mapping({**config.to_dict(), **change})
    return build.run(config, config_path.parent)


@pytest.fixture
def site(make_site: MakeSite) -> build.Site:
    return build_site(make_site(FILES))


def page(site: build.Site, path: str) -> str:
    """The navigation of one page, without the style sheet and the scripts."""
    text = site.pages[P(path)]
    return text[text.index('<nav class="mp"') : text.index("</nav>")]


TREE = Tree(
    "Site",
    P("index.html"),
    (
        Node("Top", P("top.html")),
        Node(
            "Guide",
            P("guide/index.html"),
            P("guide"),
            (
                Node("Start", P("guide/start.html")),
                Node(
                    "Topics",
                    P("guide/topics/index.html"),
                    P("guide/topics"),
                    (Node("One", P("guide/topics/one.html")),),
                ),
            ),
        ),
    ),
)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("index.html", Location()),
        ("top.html", Location(0)),
        ("guide/index.html", Location(1)),
        ("guide/start.html", Location(1, 0)),
        ("guide/topics/index.html", Location(1, 1)),
        ("guide/topics/one.html", Location(1, 1, 0)),
        ("guide/topics/deep/page.html", Location(1, 1)),
        ("other/page.html", Location()),
    ],
)
def test_locate(path: str, expected: Location) -> None:
    assert locate(TREE, P(path)) == expected


def test_the_tree_has_three_levels(site: build.Site) -> None:
    topics = page(site, "guide/topics/index.html")
    assert topics.count('class="mp-tick"') == 3 and "Deep" not in topics


def test_each_page_is_valid(site: build.Site) -> None:
    for output, text in site.pages.items():
        assert check(text).problems == [], output


def test_the_map_is_the_same_on_each_page(site: build.Site) -> None:
    for text in site.pages.values():
        assert text.count('<div class="mp-col') == 2
        assert ">Top page</a>" in text and ">Guide</a>" in text and ">Start</span>" in text and ">Topics</span>" in text


def test_home(site: build.Site) -> None:
    home = page(site, "index.html")
    assert (
        '<a class="mp-root" href="index.html" title="Test" aria-current="page"><span class="mp-trunc">Test</span></a>'
        in home
    )
    assert "is-open" not in home and "is-on" not in home
    # The row of the scrubber stays, so the page does not move.
    assert '<div class="mp-scrub mp-scrub--empty"></div>' in home
    assert '<span class="mp-trunc">Browse</span>' in home


def test_a_section_page(site: build.Site) -> None:
    guide = page(site, "guide/index.html")
    assert '<div class="mp-col is-open">' in guide
    assert 'href="index.html" title="Guide" aria-current="page">Guide</a>' in guide
    assert '<span class="mp-trunc">Guide</span>' in guide


def test_a_subsection_page_shows_its_items(site: build.Site) -> None:
    topics = page(site, "guide/topics/index.html")
    assert '<a class="mp-sub is-on" href="index.html" title="Topics" aria-current="page">' in topics
    assert ">Topics · 3</span>" in topics
    assert topics.count('class="mp-tick"') == 3
    assert '<span class="mp-step mp-step--prev is-off" aria-hidden="true">' in topics
    assert '<a class="mp-step mp-step--next" rel="next" href="one.html" title="One" aria-label="Next: One">' in topics
    assert '<span class="mp-trunc">Guide / Topics</span>' in topics


def test_an_item_page(site: build.Site) -> None:
    two = page(site, "guide/topics/two.html")
    assert ">Topics · 2 / 3</span>" in two
    assert '<a class="mp-tick is-on" href="two.html" title="Two" aria-label="Two" aria-current="page"></a>' in two
    assert 'rel="prev" href="one.html"' in two and 'rel="next" href="three.html"' in two
    assert 'value="2" aria-label="Topics" aria-valuetext="Two"' in two
    assert '[["One", "one.html"], ["Two", "two.html"], ["Three", "three.html"]]' in two
    last = page(site, "guide/topics/three.html")
    assert '<span class="mp-step mp-step--next is-off" aria-hidden="true">' in last


def test_a_page_below_the_tree_is_in_its_subsection(site: build.Site) -> None:
    deep = page(site, "guide/topics/deep/page.html")
    assert '<a class="mp-sub is-on" href="../index.html" title="Topics">' in deep
    assert ">Topics · 3</span>" in deep and 'is-on" href="../one.html' not in deep


def test_many_items_are_ticks_too(make_site: MakeSite) -> None:
    files = {"index.md": "# Home\n", "s/index.md": "# S\n", "s/c/index.md": "# C\n"}
    files |= {f"s/c/{n:03}.md": f"# Item {n}\n" for n in range(200)}
    text = page(build_site(make_site(files)), "s/c/index.html")
    assert text.count('class="mp-tick"') == 200 and '<div class="mp-scrub">' in text
    assert 'max="200"' in text


def test_the_colour_of_a_text_tells_its_state(site: build.Site) -> None:
    style = site.pages[P("index.html")]
    style = style[style.index("body{margin:0}") : style.index("@media (prefers-reduced-motion")]
    # The rule for each link of the navigation must not win against the rule for the muted texts.
    muted = ".mp .mp-sub,.mp .mp-step,.mp .mp-toggle,.mp .mp-mode{color:var(--mp-muted)"
    assert style.index(".mp a{color:inherit") < style.index(muted)
    assert ".mp-root,.mp-sec{font-weight:600}" in style
    # The site name is on a block of the highlight colour, with the colour of the page as its text.
    assert "background:var(--mp-accent);color:var(--mp-on-accent)}" in style and "mp-dot" not in style
    assert style.count("font-weight") == 2 and style.count("font-size") == 1 and style.count("{color:var(--mp-") == 3


def test_labels_follow_the_configuration(make_site: MakeSite) -> None:
    labels = {
        "label_navigation": "Seite",
        "label_browse": "Stöbern",
        "label_previous": "Zurück",
        "label_next": "Weiter",
    }
    site = build_site(make_site(FILES), **labels)
    assert '<span class="mp-trunc">Stöbern</span>' in page(site, "index.html")
    # A screen reader tells the name of the navigation in the language of the content.
    assert '<nav class="mp" aria-label="Seite">' in page(site, "index.html")
    two = page(site, "guide/topics/two.html")
    assert 'aria-label="Zurück: One"' in two and 'aria-label="Weiter: Three"' in two


def test_titles_are_escaped(make_site: MakeSite) -> None:
    files = {"index.md": "# Home\n", "s/index.md": "# S\n", "s/c/index.md": "# C\n", "s/c/a.md": "# A </script> & B\n"}
    full = build_site(make_site(files)).pages[P("s/c/a.html")]
    text = full[full.index('<nav class="mp"') : full.index("</nav>")]
    assert "</script> & B" not in text and "A &lt;/script&gt; &amp; B" in text
    assert '"A \\u003c/script> & B"' in text
    assert check(full).problems == []


def test_the_style_uses_the_theme(site: build.Site) -> None:
    text = site.pages[P("index.html")]
    assert "--mp-ink:var(--foreground)" in text and "--mp-accent:var(--highlight)" in text
    assert "font-family:var(--font)" in text and "#" not in text.split(".mp{", 1)[1].split("}", 1)[0]


def test_the_navigation_stays_at_the_top(make_site: MakeSite) -> None:
    config = make_site(FILES)
    text = build_site(config).pages[P("index.html")]
    # Only with JavaScript, and only in a window that is high enough.
    assert "@media (min-height:560px){\n.mp-js body>header{position:sticky;top:0;z-index:1}" in text
    # The target of a link in the page stops below the navigation: the script gives its height.
    assert "html{scroll-padding-top:var(--mp-height,0px)}" in text and '"--mp-height"' in text
    assert check(text).problems == [] and text.count("<script>") == 2
    for change in ({"navigation_sticky": False}, {"navigation": "list"}):
        other = build_site(config, **change).pages[P("index.html")]
        assert "position:sticky" not in other and "--mp-height" not in other


def test_the_mode_button_looks_like_a_control(site: build.Site) -> None:
    text = site.pages[P("index.html")]
    assert '<button type="button" id="mode-toggle" class="mp-mode"' in text
    # A half disc before the label, and a box around both. The box does not change the height of the row.
    assert '.mp-mode::before{content:"";display:inline-block;width:.75em;height:.75em;' in text
    assert '.mp-mode::after{content:"";position:absolute;inset:50% 0 auto;' in text
    assert "border:var(--line) solid var(--mp-rule);transform:translateY(-50%)" in text
    # On a phone, the site name and the mode button keep their width: the path gets shorter.
    assert (
        ".mp-js .mp-root{flex:0 0 auto;max-width:45%}" in text and ".mp-mode{position:relative;flex:0 0 auto;" in text
    )


def test_each_word_of_the_navigation_has_a_capital(make_site: MakeSite) -> None:
    config = make_site(FILES)
    text = build_site(config).pages[P("index.html")]
    assert ".mp{text-transform:capitalize}\n.mp-root{text-transform:none}\n.mp button{text-transform:inherit}" in text
    # The name of the site is in the element that keeps the text of the writer.
    assert '<a class="mp-root" href="index.html" title="Test" aria-current="page"><span class="mp-trunc">Test<' in text
    for change in ({"navigation_title_case": False}, {"navigation": "list"}):
        assert "text-transform" not in build_site(config, **change).pages[P("index.html")]


def test_the_style_uses_the_scale(site: build.Site) -> None:
    text = site.pages[P("index.html")]
    style = text[text.index("<style>") : text.index("</style>")]
    assert style.index(":root{--pad-x:") < style.index(".mp{") < style.index(".es{")
    # The navigation and the content start on the same line.
    assert "padding:var(--gap-2) var(--pad-x) 0" in style
    # A section is as wide as its row of subsections needs, and not narrower than the minimum.
    assert "grid-template-columns:repeat(auto-fit,minmax(min(var(--mp-col-min),100%),auto))" in style
    assert "padding:var(--gap-block) var(--pad-x) var(--gap-part)" in style
