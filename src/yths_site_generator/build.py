"""The build: a sequence of steps, then one step that writes the files.

A step is a function from a :class:`State` to a new state. The state does not
change: a step returns a copy. The steps check all content and the theme
before :func:`write` writes a file. Thus a build that fails writes nothing.
"""

import shutil
from collections.abc import Callable
from dataclasses import dataclass, replace
from html import escape
from pathlib import Path, PurePosixPath

from yths_site_generator import content, markdown, theme
from yths_site_generator.config import SiteConfig
from yths_site_generator.css import font_url
from yths_site_generator.errors import BuildError
from yths_site_generator.html import document
from yths_site_generator.links import href
from yths_site_generator.model import Asset, Page, Rendered, Section
from yths_site_generator.navigation import Node, Tree

#: The root of the site.
HOME = PurePosixPath("index.html")


@dataclass(frozen=True)
class State:
    """What one step gives to the next step."""

    config: SiteConfig
    #: The folder of the configuration file. The paths of the configuration are relative to it.
    base: Path
    theme: theme.Theme | None = None
    root: Section | None = None
    assets: tuple[Asset, ...] = ()
    #: Each page, by its path in the site.
    rendered: tuple[Rendered, ...] = ()
    tree: Tree | None = None


@dataclass(frozen=True)
class Site:
    """The result: each file of the site, by its path in the site."""

    pages: dict[PurePosixPath, str]
    #: Site path → the file to copy.
    files: dict[PurePosixPath, Path]


def load_theme(state: State) -> State:
    """Read the theme and check the font files."""
    problems = []
    names: dict[str, str] = {}
    for font in state.config.font_files:
        path = state.base / font.path
        if not path.is_file():
            problems.append(f"{path}: the font file does not exist")
        name = font_url(font)
        if name in names:
            problems.append(f"{path}: has the same file name as {names[name]}")
        names[name] = font.path
    if problems:
        raise BuildError(problems)
    return replace(state, theme=theme.load(state.base / state.config.theme))


def discover(state: State) -> State:
    """Find the pages, the sections and the other files."""
    root, assets = content.discover(state.base / state.config.content)
    fonts = {PurePosixPath(font_url(font)) for font in state.config.font_files}
    folder = state.base / state.config.content
    clashes = [f"{folder / a.source}: the font files use {a.output}" for a in assets if a.output in fonts]
    if clashes:
        raise BuildError(clashes)
    return replace(state, root=root, assets=assets)


def _targets(state: State) -> markdown.Targets:
    assert state.root is not None
    files = {page.source: page.output for page in content.all_pages(state.root)}
    files.update({asset.source: asset.output for asset in state.assets})
    folders = {section.source: section.index_output for section in content.all_sections(state.root)}
    return markdown.Targets(state.base / state.config.content, files, folders)


def render(state: State) -> State:
    """Render each Markdown file. Collect the problems of all files, then stop if there is one."""
    assert state.root is not None
    targets = _targets(state)
    rendered = []
    problems: list[str] = []
    for page in content.all_pages(state.root):
        resolver = markdown.Resolver(targets, page.source, page.output)
        text = (targets.content_root / page.source).read_text(encoding="utf-8")
        try:
            result = markdown.render(text, resolver, state.config.layout)
        except BuildError as error:
            problems.extend(error.problems)
            continue
        meta = (result.meta, result.layout, result.image_size)
        rendered.append(Rendered(page.output, result.title, result.body, page.source, *meta))
    if problems:
        raise BuildError(problems)
    return replace(state, rendered=tuple(rendered))


def _section_title(section: Section, titles: dict[PurePosixPath, str], site_title: str) -> str:
    if section.index is not None:
        return titles[section.index.output]
    if section.output == PurePosixPath("."):
        return site_title
    # A folder name is usually in small letters, but each title that a writer gives starts with a capital.
    name = section.output.name
    return name[:1].upper() + name[1:]


def _listing(section: Section, titles: dict[PurePosixPath, str], site_title: str) -> Rendered:
    """The generated index page of a section without ``index.md``: a list of its pages and sections."""
    page = section.index_output
    children = [(p.source.name, titles[p.output], p.output) for p in section.pages] + [
        (s.source.name, _section_title(s, titles, site_title), s.index_output) for s in section.sections
    ]
    items = "".join(
        f'<li><a href="{href(page, output)}">{escape(title)}</a></li>\n' for _, title, output in sorted(children)
    )
    title = _section_title(section, titles, site_title)
    return Rendered(page, title, f"{markdown.marker('h1', escape(title))}\n<ul>\n{items}</ul>\n")


def _children(section: Section) -> list[tuple[str, Page | Section]]:
    """The pages and the subsections of ``section``, in the sequence of their source names."""
    entries: list[tuple[str, Page | Section]] = [(page.source.name, page) for page in section.pages]
    entries += [(child.source.name, child) for child in section.sections]
    return sorted(entries, key=lambda entry: entry[0])


def _node(entry: Page | Section, titles: dict[PurePosixPath, str], site_title: str, depth: int) -> Node:
    """One entry of the tree, with ``depth`` levels of children below it."""
    if isinstance(entry, Page):
        return Node(titles[entry.output], entry.output)
    # The children of a subsection are its pages only: a deeper folder is not in the tree.
    entries = [child for _, child in _children(entry) if depth > 1 or isinstance(child, Page)] if depth else []
    children = tuple(_node(child, titles, site_title, depth - 1) for child in entries)
    return Node(_section_title(entry, titles, site_title), entry.index_output, entry.output, children)


def navigate(state: State) -> State:
    """Make the index pages of the sections without ``index.md``, and the tree of the navigation."""
    assert state.root is not None
    titles = {page.output: page.title for page in state.rendered}
    title = state.config.title
    generated = [_listing(s, titles, title) for s in content.all_sections(state.root) if s.index is None]
    titles.update({page.output: page.title for page in generated})
    # Sections, subsections and items: two levels of children below a section.
    sections = tuple(_node(entry, titles, title, 2) for _, entry in _children(state.root))
    tree = Tree(title, HOME, sections)
    return replace(state, rendered=state.rendered + tuple(generated), tree=tree)


type Step = Callable[[State], State]

#: The build, in sequence.
STEPS: tuple[Step, ...] = (load_theme, discover, render, navigate)


def run(config: SiteConfig, base: Path) -> Site:
    """Build the site in memory. ``base`` is the folder of the configuration file."""
    state = State(config=config, base=base)
    for step in STEPS:
        state = step(state)
    assert state.theme is not None and state.tree is not None
    pages = {
        page.output: document(page, config, state.theme, state.tree)
        for page in sorted(state.rendered, key=lambda page: page.output)
    }
    content_root = base / config.content
    files = {asset.output: content_root / asset.source for asset in state.assets}
    files.update({PurePosixPath(font_url(font)): base / font.path for font in config.font_files})
    return Site(pages=pages, files=files)


def write(site: Site, out: Path) -> list[Path]:
    """Write the site to the folder ``out``. Return each written path."""
    written = []
    for output, text in site.pages.items():
        path = out / output
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        written.append(path)
    for output, source in sorted(site.files.items()):
        path = out / output
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, path)
        written.append(path)
    return written
