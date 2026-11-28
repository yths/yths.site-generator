"""Markdown to HTML with mistune.

Raw HTML in the Markdown is escaped: it shows as text. Thus the generator
controls each element, and the result is valid HTML.

The renderer also:

- records the headings, for the title of the page and the check of the outline;
- changes a link to a Markdown file or a folder into a link to its HTML page,
  relative to the page, and stops the build if the target does not exist;
- gives each image its width and height, ``loading="lazy"`` and
  ``decoding="async"``. An image with a title that is alone in a paragraph
  becomes a ``figure`` with the title as its ``figcaption``;
- makes ``==text==`` a ``mark``: a key sentence;
- makes a top-level ``<aside>…</aside>`` block a margin note. Its content is
  Markdown. This is the only HTML that the Markdown can contain.

A page can start with front matter between two lines ``---``. Each line is
``key: value``, and the keys are those of :data:`FRONT_MATTER`.

The HTML of a page marks its title (the ``h1``), the start of each part (a
top-level ``h2``) and each margin note with :func:`marker`. A layout reads
the marks: :mod:`yths_site_generator.layout`.
"""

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
_ASIDE = re.compile(r"<aside>(.*)</aside>\s*", re.DOTALL)
_FRONT_LINE = re.compile(r"([a-z_]+):\s*(.*)")

#: The keys of the front matter: the thesis of the page (one sentence), its author and its date.
FRONT_MATTER = ("thesis", "author", "date")

#: The kinds of marks in the HTML of a page.
type Mark = Literal["h1", "h2", "aside"]


def marker(kind: Mark, html: str) -> str:
    """``html`` with a mark of its kind. Markdown text cannot contain the character NUL, so a mark is unique."""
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


class SiteRenderer(mistune.HTMLRenderer):
    """The HTML renderer of mistune with the changes that the module docstring gives."""

    def __init__(self, resolver: Resolver) -> None:
        super().__init__(escape=True)
        self.resolver = resolver
        self.headings: list[Heading] = []
        # An image with a title, as HTML → the same image as a figure.
        self._figures: dict[str, str] = {}

    def heading(self, text: str, level: int, **attrs: Any) -> str:
        self.headings.append(Heading(level, plain(text)))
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
        if note.headings:
            path = self.resolver.targets.content_root / self.resolver.source
            self.resolver.problems.append(f"{path}: a margin note (<aside>) cannot contain a heading")
        return marker("aside", html) + "\n"

    def link(self, text: str, url: str, title: str | None = None) -> str:
        href, _ = self.resolver.resolve(url)
        attrs: dict[str, object] = {"href": self.sanitize_url(href), "title": title or None}
        return f"<a{self.render_attrs(attrs)}>{text}</a>"

    def image(self, text: str, url: str, title: str | None = None) -> str:
        src, content = self.resolver.resolve(url)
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

    def thematic_break(self) -> str:
        return "<hr>\n"


@dataclass(frozen=True)
class Document:
    """One Markdown file as HTML, with the marks of :func:`marker`."""

    title: str
    body: str
    #: The values of the front matter.
    meta: dict[str, str] = field(default_factory=dict)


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
        if key not in FRONT_MATTER:
            known = ", ".join(FRONT_MATTER)
            problems.append(f"{path}: the front matter key {key!r} is not known. Use {known}.")
        elif not value:
            problems.append(f"{path}: the front matter key {key!r} has no value")
        else:
            meta[key] = value
    return meta, "\n".join(lines[end + 1 :]), problems


def _mark_top_level(markdown: mistune.Markdown, state: Any) -> None:
    """Mark the headings and the ``<aside>`` blocks that are not in another block."""
    for token in state.tokens:
        if token["type"] == "heading":
            token["attrs"]["top"] = True
        elif token["type"] == "block_html" and _ASIDE.fullmatch(token.get("raw", "")):
            token["type"] = "margin_note"


def _markdown(renderer: SiteRenderer) -> mistune.Markdown:
    markdown = mistune.create_markdown(
        renderer=renderer, plugins=["table", "strikethrough", "footnotes", "url", "mark"]
    )
    markdown.before_render_hooks.append(_mark_top_level)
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
    for previous, heading in pairwise(headings):
        if heading.level > previous.level + 1:
            problems.append(
                f"{path}: the heading {heading.text!r} (level {heading.level}) follows a heading of level "
                f"{previous.level}. Do not skip a level."
            )
    return problems


def render(text: str, resolver: Resolver) -> Document:
    """Render one Markdown file. Raise :class:`BuildError` with each problem of the file."""
    path = resolver.targets.content_root / resolver.source
    meta, text, problems = front_matter(text, path)
    renderer = SiteRenderer(resolver)
    body = _markdown(renderer)(text)
    assert isinstance(body, str)
    problems += check_outline(path, renderer.headings) + resolver.problems
    if problems:
        raise BuildError(problems)
    title = next(heading.text for heading in renderer.headings if heading.level == 1)
    return Document(title=title, body=body, meta=meta)
