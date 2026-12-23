"""A strict check of the structure of an HTML page, with the standard library only."""

from html.parser import HTMLParser
from itertools import pairwise

VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"})
# Elements that cannot be in a paragraph: the parser of a browser closes the paragraph before them.
BLOCK = frozenset(
    {"address", "article", "aside", "blockquote", "div", "dl", "figure", "footer", "form", "h1", "h2", "h3", "h4",
     "h5", "h6", "header", "hr", "main", "nav", "ol", "p", "pre", "section", "table", "ul"}
)  # fmt: skip


class Checker(HTMLParser):
    """Collects the problems of one page, and the elements and attributes in it."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.problems: list[str] = []
        self.counts: dict[str, int] = {}
        self.headings: list[int] = []
        self.urls: list[str] = []
        #: The URLs that the browser loads with the page: each ``src``, and the ``href`` of each ``link``.
        self.loads: list[str] = []
        self.starts: list[tuple[str, dict[str, str | None]]] = []
        self.doctype = False

    def handle_decl(self, decl: str) -> None:
        self.doctype = decl.lower() == "doctype html"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.starts.append((tag, dict(attrs)))
        self.counts[tag] = self.counts.get(tag, 0) + 1
        if tag in BLOCK and "p" in self.stack:
            self.problems.append(f"<{tag}> in <p>")
        if tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            self.headings.append(int(tag[1]))
        for name, value in attrs:
            if name in {"href", "src"} and value is not None:
                self.urls.append(value)
                # The address of the page and of the feed are links that the browser does not load.
                names = dict(attrs).get("rel") in ("canonical", "alternate")
                if name == "src" or (tag == "link" and not names):
                    self.loads.append(value)
        if tag not in VOID:
            self.stack.append(tag)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in VOID:
            self.handle_starttag(tag, attrs)
        elif "svg" in self.stack:
            # A foreign element in SVG can close itself.
            self.starts.append((tag, dict(attrs)))
        else:
            self.problems.append(f"<{tag} /> is not a void element")

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID:
            self.problems.append(f"</{tag}> for a void element")
        elif not self.stack or self.stack[-1] != tag:
            self.problems.append(f"</{tag}> does not close the open element {self.stack[-1:]}")
        else:
            self.stack.pop()


def check(text: str) -> Checker:
    """Parse ``text`` and add the problems of the document structure to the result."""
    checker = Checker()
    checker.feed(text)
    checker.close()
    if not checker.doctype:
        checker.problems.append("no <!doctype html>")
    if checker.stack:
        checker.problems.append(f"elements are not closed: {checker.stack}")
    for tag in ("html", "head", "body", "title", "main", "h1"):
        if checker.counts.get(tag) != 1:
            checker.problems.append(f"<{tag}> must occur once, it occurs {checker.counts.get(tag, 0)} times")
    first = checker.starts[2] if len(checker.starts) > 2 else None
    if first != ("meta", {"charset": "utf-8"}):
        checker.problems.append("<meta charset> is not the first element of <head>")
    if checker.starts and not checker.starts[0][1].get("lang"):
        checker.problems.append("<html> has no lang attribute")
    for previous, level in pairwise(checker.headings):
        if level > previous + 1:
            checker.problems.append(f"h{level} follows h{previous}")
    return checker
