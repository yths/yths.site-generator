"""The parts of a site.

A path in ``source`` is relative to the content folder. A path in ``output``
is relative to the site root and uses ``/``.
"""

from dataclasses import dataclass, field
from pathlib import PurePosixPath


@dataclass(frozen=True)
class Page:
    """One Markdown file."""

    source: PurePosixPath
    output: PurePosixPath


@dataclass(frozen=True)
class Asset:
    """A file that is not Markdown. The site contains it as it is, or an image in a smaller format."""

    source: PurePosixPath
    output: PurePosixPath


@dataclass(frozen=True)
class Section:
    """A folder that contains at least one Markdown file, also in a subfolder.

    ``index`` is the page of ``index.md``. If the folder has no ``index.md``,
    the generator makes a page with a list of the pages and the sections.
    """

    source: PurePosixPath
    output: PurePosixPath
    index: Page | None
    pages: tuple[Page, ...] = ()
    sections: tuple[Section, ...] = ()

    @property
    def index_output(self) -> PurePosixPath:
        """The path of the index page of this section."""
        return self.output / "index.html"


@dataclass(frozen=True)
class Rendered:
    """A page as HTML, with the information that other pages use."""

    output: PurePosixPath
    #: The text of the ``h1``, without markup.
    title: str
    #: The HTML of the content, with the marks of :func:`yths_site_generator.markdown.marker`.
    body: str
    #: Where the HTML comes from: a Markdown file, or ``None`` for a list that the build makes.
    source: PurePosixPath | None = None
    #: The values of the front matter.
    meta: dict[str, str] = field(default_factory=dict)
    #: The layout of the page, or ``None`` for the layout of the configuration.
    layout: str | None = None
    #: The width and the height of the main image of a project page, if the file gives them.
    image_size: tuple[int, int] | None = None
