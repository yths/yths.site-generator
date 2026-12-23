"""Markdown to HTML with mistune.

The renderer escapes raw HTML in the Markdown: it shows as text. Thus the generator
controls each element, and the result is valid HTML.

The renderer also does these things:

- It records the headings, for the title of the page and the check of the outline.
- It changes a link to a Markdown file or a folder into a link to its HTML page,
  relative to the page. It stops the build if the target does not exist.
- It gives each image its width and height, ``loading="lazy"`` and
  ``decoding="async"``. An image with a title that is alone in a paragraph
  becomes a ``figure`` with the title as its ``figcaption``.
- It makes ``==text==`` a ``mark``: a key sentence.
- It makes a top-level ``<aside>…</aside>`` block a margin note. Its content is
  Markdown. This is the only HTML that the Markdown can contain.

A page can start with front matter between two lines ``---``. Each line is
``key: value``. The key ``layout`` selects the layout of the page, and the
other keys are those of the layout: :data:`FRONT_MATTER`.

On a page with the ``project`` layout, the renderer also makes these elements:

- A row of facts from a list where each item starts with bold text: a ``dl`` with
  the bold text as the figure of each fact.
- An image row from a paragraph with two or more images and no other content:
  each image is a ``figure`` with its alternative text as its caption.
- A ``figure`` from a quotation with a last paragraph that starts with a dash:
  the figure has the quotation, and that paragraph is its attribution.

The HTML of a page marks its title (the ``h1``), the start of each part (a
top-level ``h2``) and each margin note with :func:`marker`. A layout reads
the marks: :mod:`yths_site_generator.layout`.
"""

import datetime
import posixpath
import re
from dataclasses import dataclass, field
from html import unescape
from itertools import pairwise
from pathlib import Path, PurePosixPath
from typing import Any, Literal
from urllib.parse import quote, unquote

import mistune
from mistune.util import striptags

from yths_site_generator import images
from yths_site_generator.errors import BuildError

_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")
_FACT = re.compile(r"<strong>(.*?)</strong>\s*(.*)", re.DOTALL)
_IMG = re.compile(r"<img\b[^>]*>")
_ALT = re.compile(r'\balt="([^"]*)"')
_LABEL = re.compile(r"([^.]{1,24}\.)\s+(.+)", re.DOTALL)
_BY = re.compile(r"<p>(.*)</p>", re.DOTALL)
_DASHES = ("—", "–", "--")
_LINK_SCHEMES = frozenset({"http:", "https:", "mailto:"})
_ASIDE = re.compile(r"<aside>(.*)</aside>\s*", re.DOTALL)
_FRONT_LINE = re.compile(r"([a-z_]+):\s*(.*)")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
_PLUGINS = ["table", "strikethrough", "footnotes", "url", "mark"]

# The start of the reference of a footnote in the HTML of mistune.
_FOOTNOTE = '<sup class="footnote-ref"'

#: The keys of the front matter of each layout. ``layout`` is a key of each layout.
FRONT_MATTER: dict[str, tuple[str, ...]] = {
    # The thesis of the page (one sentence), its author and its date. The date is year-month-day, thus the
    # feed and the sitemap can use it.
    "essay": ("thesis", "author", "date"),
    # The promise (one sentence), the kind of project, the date, the main image and its alternative text.
    # Then the one main link to the project with a note on where it goes, and an optional second link.
    # Last, the sentence of the closing block.
    "project": (
        "promise",
        "kind",
        "date",
        "image",
        "image_alt",
        "cta_label",
        "cta_url",
        "cta_note",
        "secondary_label",
        "secondary_url",
        "closing",
    ),
    "plain": ("thesis", "author", "date"),
}

#: The keys for which a different key is necessary: key → the necessary keys.
_NEEDS = {
    "image": ("image_alt",),
    "image_alt": ("image",),
    "cta_url": ("cta_label",),
    "cta_label": ("cta_url",),
    "cta_note": ("cta_url",),
    "secondary_url": ("secondary_label", "cta_url"),
    "secondary_label": ("secondary_url",),
    "closing": ("cta_url",),
}

_ALL_KEYS = frozenset({"layout"}.union(*FRONT_MATTER.values()))

#: The kinds of marks in the HTML of a page.
type Mark = Literal["h1", "h2", "aside"]


def marker(kind: Mark, html: str) -> str:
    """``html`` with a mark of its kind. Markdown text cannot contain the character NUL, thus a mark is unique."""
    return f"\x00{kind}\x00{html}\x00/{kind}\x00"


def marks(kind: Mark) -> re.Pattern[str]:
    """The pattern of the marks of ``kind``. Group 1 is the marked HTML."""
    return re.compile(f"\x00{kind}\x00(.*?)\x00/{kind}\x00\n?", re.DOTALL)


_IMAGE_EXTENSIONS = frozenset({".png", ".gif", ".jpg", ".jpeg", ".webp"})


def plain(html: str) -> str:
    """The text of an HTML fragment, without markup and without entities."""
    return " ".join(unescape(striptags(html)).split())


@dataclass(frozen=True)
class Targets:
    """What a link in the content can point to: content path → site path."""

    content_root: Path
    files: dict[PurePosixPath, PurePosixPath]
    folders: dict[PurePosixPath, PurePosixPath]


@dataclass(frozen=True)
class Heading:
    level: int
    text: str
    #: True if the heading is not in a different block, for example a list or a quotation.
    top: bool = True


@dataclass
class Resolver:
    """Resolves the links of one page."""

    targets: Targets
    source: PurePosixPath
    output: PurePosixPath
    problems: list[str] = field(default_factory=list)

    def _content_path(self, path: str) -> PurePosixPath | None:
        joined = path.lstrip("/") if path.startswith("/") else posixpath.join(str(self.source.parent), path)
        normal = posixpath.normpath(joined)
        if normal == ".." or normal.startswith("../"):
            return None
        return PurePosixPath(normal)

    def resolve(self, url: str) -> tuple[str, PurePosixPath | None]:
        """The URL for the site and, for a file of the content, its content path."""
        if not url or url.startswith(("#", "//")) or _SCHEME.match(url):
            return url, None
        path, hash_, fragment = url.partition("#")
        path, question, query = path.partition("?")
        suffix = question + query + hash_ + fragment
        content = self._content_path(unquote(path))
        target: PurePosixPath | None = None
        if content is not None:
            target = self.targets.files.get(content) or self.targets.folders.get(content)
        if target is None:
            self.problems.append(
                f"{self.targets.content_root / self.source}: the link {url!r} has no target in the content folder"
            )
            return url, None
        relative = posixpath.relpath(str(target), str(self.output.parent))
        return quote(relative) + suffix, content

    def image(self, url: str) -> tuple[str, PurePosixPath | None]:
        """As :func:`resolve`, for an image: a page shows only an image that is a file of the content."""
        if not url or url.startswith(("#", "//")) or _SCHEME.match(url):
            self.problems.append(
                f"{self.targets.content_root / self.source}: the image {url!r} is not a file of the content "
                "folder. A page loads only files of the site: put the image into the content folder"
            )
        return self.resolve(url)


class SiteRenderer(mistune.HTMLRenderer):
    """The HTML renderer of mistune with the changes that the module docstring gives."""

    def __init__(self, resolver: Resolver) -> None:
        super().__init__(escape=True)
        self.resolver = resolver
        self.headings: list[Heading] = []
        # An image with a title, as HTML → the same image as a figure.
        self._figures: dict[str, str] = {}

    def heading(self, text: str, level: int, **attrs: Any) -> str:
        self.headings.append(Heading(level, plain(text), bool(attrs.get("top"))))
        if attrs.get("top") and level in (1, 2):
            return marker("h1" if level == 1 else "h2", text) + "\n"
        return f"<h{level}>{text}</h{level}>\n"

    def margin_note(self, raw: str) -> str:
        """A top-level ``<aside>`` block: its content is Markdown."""
        match = _ASIDE.fullmatch(raw)
        assert match is not None
        note = SiteRenderer(self.resolver)
        html = _markdown(note)(match.group(1).strip())
        assert isinstance(html, str)
        path = self.resolver.targets.content_root / self.resolver.source
        if note.headings:
            self.resolver.problems.append(f"{path}: a margin note (<aside>) cannot contain a heading")
        if _FOOTNOTE in html:
            # The numbers of the footnotes are those of the page: a note has no numbers of its own.
            self.resolver.problems.append(f"{path}: a margin note (<aside>) cannot contain a footnote")
        return marker("aside", html) + "\n"

    def link(self, text: str, url: str, title: str | None = None) -> str:
        href, _ = self.resolver.resolve(url)
        attrs: dict[str, object] = {"href": self.sanitize_url(href), "title": title or None}
        return f"<a{self.render_attrs(attrs)}>{text}</a>"

    def image(self, text: str, url: str, title: str | None = None) -> str:
        src, content = self.resolver.image(url)
        attrs: dict[str, object] = {"src": self.sanitize_url(src), "alt": plain(text)}
        if content is not None and content.suffix.lower() in _IMAGE_EXTENSIONS:
            found = images.size(self.resolver.targets.content_root / content)
            if found is not None:
                attrs["width"], attrs["height"] = found
        attrs["loading"], attrs["decoding"] = "lazy", "async"
        if not title:
            return f"<img{self.render_attrs(attrs)}>"
        with_title = f"<img{self.render_attrs({**attrs, 'title': title})}>"
        self._figures[with_title] = (
            f"<figure>\n<img{self.render_attrs(attrs)}>\n<figcaption>{self.text(title)}</figcaption>\n</figure>\n"
        )
        return with_title

    def paragraph(self, text: str) -> str:
        figure = self._figures.get(text.strip())
        if figure is not None:
            return figure
        return f"<p>{text}</p>\n"

    def linebreak(self) -> str:
        return "<br>\n"

    def facts(self, text: str) -> str:
        """A list where each item starts with bold text: a row of facts."""
        return f'<dl class="pj-facts">\n{text}</dl>\n'

    def fact(self, text: str) -> str:
        match = _FACT.fullmatch(text.strip())
        assert match is not None
        return f"<div><dt>{match.group(2).strip()}</dt><dd>{match.group(1)}</dd></div>\n"

    def shots(self, text: str, count: int) -> str:
        """A paragraph of images: an image row. The alternative text of each image is its caption."""
        figures = []
        for img in _IMG.findall(text):
            alt_match = _ALT.search(img)
            alt = alt_match.group(1) if alt_match else ""
            label = _LABEL.fullmatch(alt)
            caption = f"<strong>{label.group(1)}</strong> {label.group(2)}" if label else alt
            figures.append(f"<figure>\n{img}\n<figcaption>{caption}</figcaption>\n</figure>\n")
        return f'<div class="pj-shots pj-shots-{min(4, count)}">\n{"".join(figures)}</div>\n'

    def quote(self, text: str) -> str:
        """A quotation with its attribution: the last paragraph, without its dash."""
        start = text.rindex("<p>")
        match = _BY.fullmatch(text[start:].strip())
        assert match is not None
        by = match.group(1).strip()
        for dash in _DASHES:
            if by.startswith(dash):
                by = by[len(dash) :].strip()
                break
        quoted = text[:start]
        return (
            f'<figure class="pj-quote">\n<blockquote>\n{quoted}</blockquote>\n'
            f"<figcaption>{by}</figcaption>\n</figure>\n"
        )

    def thematic_break(self) -> str:
        return "<hr>\n"


@dataclass(frozen=True)
class Document:
    """One Markdown file as HTML, with the marks of :func:`marker`."""

    title: str
    body: str
    #: The values of the front matter. The links and the image are paths of the site, relative to the page.
    meta: dict[str, str] = field(default_factory=dict)
    #: The layout of the page: from the front matter, or the layout of the configuration.
    layout: str = "essay"
    #: The width and the height of the main image of a project page, if the file gives them.
    image_size: tuple[int, int] | None = None


def front_matter(text: str, path: Path) -> tuple[dict[str, str], str, list[str]]:
    """The front matter of ``text``, the text after it, and the problems of the front matter."""
    lines = text.split("\n")
    if lines[0].rstrip() != "---":
        return {}, text, []
    try:
        end = next(index for index, line in enumerate(lines[1:], 1) if line.rstrip() == "---")
    except StopIteration:
        return {}, text, [f"{path}: the front matter has no closing line ---"]
    meta: dict[str, str] = {}
    problems = []
    for line in lines[1:end]:
        if not line.strip():
            continue
        match = _FRONT_LINE.fullmatch(line.strip())
        if match is None:
            problems.append(f"{path}: the front matter line {line.strip()!r} is not 'key: value'")
            continue
        key, value = match.group(1), match.group(2).strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1].strip()
        if key not in _ALL_KEYS:
            known = ", ".join(sorted(_ALL_KEYS))
            problems.append(f"{path}: the front matter key {key!r} is not known. Use {known}.")
        elif not value:
            problems.append(f"{path}: the front matter key {key!r} has no value")
        else:
            meta[key] = value
    return meta, "\n".join(lines[end + 1 :]), problems


def _mark_top_level(markdown: mistune.Markdown, state: Any) -> None:
    """Mark the headings and the ``<aside>`` blocks that are not in a different block."""
    for token in state.tokens:
        if token["type"] == "heading":
            token["attrs"]["top"] = True
        elif token["type"] == "block_html" and _ASIDE.fullmatch(token.get("raw", "")):
            token["type"] = "margin_note"


def _inline(markdown: mistune.Markdown, state: Any, token: dict[str, Any]) -> list[dict[str, Any]]:
    """The inline tokens of a block. mistune parses them when it renders: this parses them now, in the same manner."""
    if "text" in token:
        token["children"] = markdown.inline(token.pop("text").strip(" \r\n\t\f"), state.env)
    children: list[dict[str, Any]] = token.get("children", [])
    return children


def _starts_bold(markdown: mistune.Markdown, state: Any, item: dict[str, Any]) -> bool:
    children = item.get("children", [])
    if len(children) != 1 or children[0]["type"] not in ("block_text", "paragraph"):
        return False
    inline = _inline(markdown, state, children[0])
    return bool(inline) and inline[0]["type"] == "strong"


def _only_images(markdown: mistune.Markdown, state: Any, paragraph: dict[str, Any]) -> list[dict[str, Any]] | None:
    images = []
    for child in _inline(markdown, state, paragraph):
        if child["type"] == "image":
            images.append(child)
        elif child["type"] not in ("softbreak", "linebreak") and not (
            child["type"] == "text" and not child.get("raw", "").strip()
        ):
            return None
    return images if len(images) >= 2 else None


def _attributed(markdown: mistune.Markdown, state: Any, quote: dict[str, Any]) -> bool:
    children = [child for child in quote.get("children", []) if child["type"] != "blank_line"]
    if len(children) < 2 or children[-1]["type"] != "paragraph":
        return False
    inline = _inline(markdown, state, children[-1])
    return bool(inline) and inline[0]["type"] == "text" and inline[0].get("raw", "").startswith(_DASHES)


def _mark_project_blocks(markdown: mistune.Markdown, state: Any) -> None:
    """Mark the top-level blocks that the project layout shows in its own manner: facts, image rows, quotes."""
    for token in state.tokens:
        if (
            token["type"] == "list"
            and not token["attrs"]["ordered"]
            and all(_starts_bold(markdown, state, item) for item in token["children"])
        ):
            token["type"], token["attrs"] = "facts", {}
            for item in token["children"]:
                item["type"] = "fact"
                item["children"][0]["type"] = "block_text"
        elif token["type"] == "paragraph" and (images := _only_images(markdown, state, token)) is not None:
            token["type"], token["children"], token["attrs"] = "shots", images, {"count": len(images)}
        elif token["type"] == "block_quote" and _attributed(markdown, state, token):
            token["type"] = "quote"


def _markdown(renderer: SiteRenderer, project: bool = False) -> mistune.Markdown:
    markdown = mistune.create_markdown(renderer=renderer, plugins=_PLUGINS)
    markdown.before_render_hooks.append(_mark_top_level)
    if project:
        markdown.before_render_hooks.append(_mark_project_blocks)
    return markdown


def check_outline(path: Path, headings: list[Heading]) -> list[str]:
    """The problems of the heading outline: one ``h1`` first, and no level skipped."""
    problems = []
    first_levels = [heading for heading in headings if heading.level == 1]
    if len(first_levels) != 1:
        problems.append(f"{path}: the page must have exactly one '# ' heading, it has {len(first_levels)}")
    elif not first_levels[0].text:
        problems.append(f"{path}: the '# ' heading has no text")
    elif headings[0].level != 1:
        problems.append(f"{path}: the first heading must be the '# ' heading, not {headings[0].text!r}")
    elif not headings[0].top:
        problems.append(f"{path}: the '# ' heading cannot be in a list or a quotation")
    for previous, heading in pairwise(headings):
        if heading.level > previous.level + 1:
            problems.append(
                f"{path}: the heading {heading.text!r} (level {heading.level}) follows a heading of level "
                f"{previous.level}. Do not skip a level."
            )
    return problems


def check_meta(meta: dict[str, str], layout: str, path: Path) -> list[str]:
    """The problems of the front matter for ``layout``."""
    problems = []
    for key in meta:
        if key != "layout" and key not in FRONT_MATTER[layout]:
            known = ", ".join(("layout", *FRONT_MATTER[layout]))
            problems.append(f"{path}: the front matter key {key!r} is not for the {layout} layout. Use {known}.")
            continue
        missing = [need for need in _NEEDS.get(key, ()) if need not in meta]
        if missing:
            problems.append(f"{path}: the front matter key {key!r} needs {', '.join(map(repr, missing))}")
    if "date" in meta and not is_date(meta["date"]):
        problems.append(f"{path}: the date {meta['date']!r} must be year-month-day, for example 2027-03-01")
    return problems


def is_date(text: str) -> bool:
    """True if ``text`` is a date of the calendar as year-month-day."""
    if not _DATE.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _resolve_meta(meta: dict[str, str], resolver: Resolver) -> tuple[dict[str, str], tuple[int, int] | None]:
    """The front matter with its links and its image as paths of the site, and the size of the image."""
    meta = dict(meta)
    size = None
    for key in ("cta_url", "secondary_url"):
        if key in meta:
            scheme = _SCHEME.match(meta[key])
            if scheme and scheme.group(0).lower() not in _LINK_SCHEMES:
                path = resolver.targets.content_root / resolver.source
                resolver.problems.append(
                    f"{path}: the front matter key {key!r} must be a path, an http(s) or a mailto URL"
                )
            meta[key], _ = resolver.resolve(meta[key])
    if "image" in meta:
        meta["image"], content = resolver.image(meta["image"])
        if content is not None and content.suffix.lower() in _IMAGE_EXTENSIONS:
            size = images.size(resolver.targets.content_root / content)
    return meta, size


def render(text: str, resolver: Resolver, layout: str = "essay") -> Document:
    """Render one Markdown file. ``layout`` is the layout of a page without ``layout`` in its front matter.

    Raise :class:`BuildError` with each problem of the file.
    """
    path = resolver.targets.content_root / resolver.source
    meta, text, problems = front_matter(text, path)
    layout = meta.pop("layout", layout)
    if layout not in FRONT_MATTER:
        problems.append(f"{path}: the layout {layout!r} is not known. Use {', '.join(FRONT_MATTER)}.")
        layout = "plain"
    problems += check_meta(meta, layout, path)
    meta, size = _resolve_meta(meta, resolver)
    renderer = SiteRenderer(resolver)
    body = _markdown(renderer, project=layout == "project")(text)
    assert isinstance(body, str)
    problems += check_outline(path, renderer.headings) + resolver.problems
    if problems:
        raise BuildError(problems)
    title = next(heading.text for heading in renderer.headings if heading.level == 1)
    return Document(title=title, body=body, meta=meta, layout=layout, image_size=size)


def fragment(text: str, resolver: Resolver) -> str:
    """Render Markdown that is not a page: the text at the end of each page.

    The links are relative to the page of ``resolver``. The text cannot have a heading, because the
    headings of a page are its outline. Each problem goes to ``resolver.problems``.
    """
    renderer = SiteRenderer(resolver)
    html = mistune.create_markdown(renderer=renderer, plugins=_PLUGINS)(text)
    assert isinstance(html, str)
    path = resolver.targets.content_root / resolver.source
    if renderer.headings:
        resolver.problems.append(f"{path}: the text at the end of each page cannot contain a heading")
    if _FOOTNOTE in html:
        resolver.problems.append(f"{path}: the text at the end of each page cannot contain a footnote")
    return html
