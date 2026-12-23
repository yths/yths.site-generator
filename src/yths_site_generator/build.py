"""The build: a sequence of steps, then one step that writes the files.

A step is a function from a :class:`State` to a new state. The state does not
change: a step returns a copy. The steps do a check of all content and of the theme
before :func:`write` writes a file. Thus a build that fails writes nothing.
"""

import shutil
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from html import escape
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from yths_site_generator import card, content, feed, icon, images, markdown, theme
from yths_site_generator.config import SiteConfig
from yths_site_generator.css import font_url
from yths_site_generator.errors import BuildError
from yths_site_generator.html import CARDS, FEED, NOT_FOUND, card_path, document
from yths_site_generator.links import address, href
from yths_site_generator.model import Asset, Page, Rendered, Section
from yths_site_generator.navigation import Node, Tree

#: The root of the site.
HOME = PurePosixPath("index.html")

#: The list of the addresses of all pages. Only a site with an address has it.
SITEMAP = PurePosixPath("sitemap.xml")

#: The files of a site for GitHub Pages. ``.nojekyll`` tells GitHub Pages to publish each file as it is:
#: without it, GitHub Pages runs Jekyll, which changes some files and leaves out others. ``CNAME`` has the
#: name of the domain of the user. GitHub Pages keeps the domain of a site in this file, thus each build
#: must write it.
NO_JEKYLL = PurePosixPath(".nojekyll")
CNAME = PurePosixPath("CNAME")

#: The domain at which GitHub gives each user and each organization an address.
GITHUB_DOMAIN = ".github.io"


@dataclass(frozen=True)
class State:
    """What one step gives to the next step."""

    config: SiteConfig
    #: The folder of the configuration file. The paths of the configuration are relative to it.
    base: Path
    theme: theme.Theme | None = None
    root: Section | None = None
    assets: tuple[Asset, ...] = ()
    #: The images that the site contains in a smaller format: content path → the new file.
    converted: dict[PurePosixPath, bytes] | None = None
    #: Each page, by its path in the site.
    rendered: tuple[Rendered, ...] = ()
    tree: Tree | None = None
    #: The HTML of the text at the end of each page, by the path of the page. Its links are relative to the page.
    footers: dict[PurePosixPath, str] | None = None
    #: The files that the build makes: for GitHub Pages, and the feed, the sitemap and the preview images.
    made: dict[PurePosixPath, bytes] | None = None


@dataclass(frozen=True)
class Site:
    """The result: each file of the site, by its path in the site."""

    pages: dict[PurePosixPath, str]
    #: Site path → the file to copy, or the content of a file that the build made.
    files: dict[PurePosixPath, Path | bytes]
    #: For each image that the build converted: site path → the file of the writer.
    converted: dict[PurePosixPath, Path]


def load_theme(state: State) -> State:
    """Read the theme and do a check of the font files."""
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


def domain(config: SiteConfig) -> str:
    """The domain of the user at which GitHub Pages serves the site. Empty if the site has no such domain.

    A domain of the user serves one repository, at the top of the domain. Thus an address with a path
    is a site below the domain of a different repository, and it has no domain of its own. An address at
    ``github.io`` is not a domain of the user.
    """
    if not (config.github_pages and config.url):
        return ""
    parts = urlsplit(config.url)
    host = parts.netloc.lower()
    own = parts.path == "/" and ":" not in host and "@" not in host and not host.endswith(GITHUB_DOMAIN)
    return host if own else ""


def discover(state: State) -> State:
    """Find the pages, the sections and the other files."""
    root, assets = content.discover(state.base / state.config.content)
    folder = state.base / state.config.content
    # The names of the files that the build makes: the icon, and more for a site with an address.
    names = icon.outputs(own=bool(state.config.icon))
    cards = False
    if state.config.url:
        names |= {FEED, SITEMAP, NOT_FOUND} | ({CNAME} if domain(state.config) else set())
        cards = state.config.preview_cards
    # A name of the writer cannot be such a name, also with other capital and small letters: see content.key.
    made = {content.key(name): name for name in names}
    fonts = {content.key(PurePosixPath(font_url(font))): font_url(font) for font in state.config.font_files}
    font_folders = {content.key(PurePosixPath(name).parent): PurePosixPath(name).parent for name in fonts.values()}
    sources = [(page.source, page.output) for page in content.all_pages(root)]
    sources += [(asset.source, asset.output) for asset in assets]
    clashes = []
    for source, output in sources:
        name, top = content.key(output), PurePosixPath(output.parts[0])
        if name in fonts:
            clashes.append(f"{folder / source}: the font files use {fonts[name]}")
        elif name in made:
            clashes.append(f"{folder / source}: the site makes {made[name]} itself. Change the name")
        elif cards and content.key(top) == content.key(CARDS):
            clashes.append(f"{folder / source}: the site makes the folder {CARDS} itself. Change the name")
        elif font_folders.get(content.key(top), top) != top:
            clashes.append(
                f"{folder / source}: the font files use the folder {font_folders[content.key(top)]}. The two "
                "names are the same without the difference between capital and small letters. Change the name"
            )
    if state.config.icon:
        image = folder / state.config.icon
        if image.is_file():
            clashes += icon.check(image)
        else:
            clashes.append(f"{image}: the file of the setting icon does not exist")
    if state.config.footer and not (folder / state.config.footer).is_file():
        clashes.append(f"{folder / state.config.footer}: the file of the setting footer does not exist")
    if clashes:
        raise BuildError(clashes)
    return replace(state, root=root, assets=assets)


def convert(state: State) -> State:
    """Make a smaller WebP file of each image, if the configuration selects WebP.

    An image that has a WebP file gets the name of that file in the site. Each link to the image
    follows, because a link goes to the path of the file in the site.
    """
    assert state.root is not None
    if state.config.image_format != "webp":
        return replace(state, converted={})
    folder = state.base / state.config.content
    quality = state.config.image_quality
    candidates = [asset for asset in state.assets if asset.source.suffix.lower() in images.CONVERTIBLE]
    # The encoder does not hold the interpreter lock, thus the threads make the images at the same time.
    with ThreadPoolExecutor() as pool:
        results = list(pool.map(lambda asset: images.webp(folder / asset.source, quality), candidates))
    converted = {asset.source: data for asset, data in zip(candidates, results, strict=True) if data is not None}

    used = {page.output: page.source for page in content.all_pages(state.root)}
    used.update({s.index_output: s.source for s in content.all_sections(state.root) if s.index is None})
    used.update({asset.output: asset.source for asset in state.assets if asset.source not in converted})
    used.update({PurePosixPath(font_url(font)): PurePosixPath(font.path) for font in state.config.font_files})
    assets = []
    problems = []
    for asset in state.assets:
        if asset.source in converted:
            output = asset.output.with_suffix(".webp")
            if output in used:
                problems.append(
                    f"{folder / asset.source}: its WebP image gets the name {output}, "
                    f"but {used[output]} has this name. Change the name of one of the two files"
                )
            used[output] = asset.source
            asset = replace(asset, output=output)
        assets.append(asset)
    if problems:
        raise BuildError(problems)
    return replace(state, assets=tuple(assets), converted=converted)


def _targets(state: State, has_feed: bool) -> markdown.Targets:
    """What a link can point to: the pages, the other files and, for a site with an address, the files it makes."""
    assert state.root is not None
    files = {page.source: page.output for page in content.all_pages(state.root)}
    files.update({asset.source: asset.output for asset in state.assets})
    if state.config.url:
        files.update({path: path for path in ((SITEMAP, FEED) if has_feed else (SITEMAP,))})
    folders = {section.source: section.index_output for section in content.all_sections(state.root)}
    return markdown.Targets(state.base / state.config.content, files, folders)


def render(state: State) -> State:
    """Render each Markdown file. Collect the problems of all files, then stop if there is one."""
    assert state.root is not None
    folder = state.base / state.config.content
    texts = {}
    unread: list[str] = []
    for page in content.all_pages(state.root):
        try:
            texts[page] = content.read(folder / page.source)
        except BuildError as error:
            unread.extend(error.problems)
    if unread:
        raise BuildError(unread)
    # A page can link to the feed, thus the build must know now if the site has one: if a page has a date.
    has_feed = any("date" in markdown.front_matter(text, folder / page.source)[0] for page, text in texts.items())
    targets = _targets(state, has_feed)
    rendered = []
    problems: list[str] = []
    for page, text in texts.items():
        resolver = markdown.Resolver(targets, page.source, page.output)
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
    """The index page that the build makes for a section without ``index.md``: a list of its pages and sections."""
    page = section.index_output
    children = [(p.source.name, titles[p.output], p.output) for p in section.pages] + [
        (s.source.name, _section_title(s, titles, site_title), s.index_output) for s in section.sections
    ]
    items = "".join(
        f'<li><a href="{href(page, output)}">{escape(title)}</a></li>\n'
        for _, title, output in sorted(children, key=lambda child: content.sequence(child[0]))
    )
    title = _section_title(section, titles, site_title)
    return Rendered(page, title, f"{markdown.marker('h1', escape(title))}\n<ul>\n{items}</ul>\n")


def _children(section: Section) -> list[tuple[str, Page | Section]]:
    """The pages and the subsections of ``section``, in the sequence of :func:`content.sequence`."""
    entries: list[tuple[str, Page | Section]] = [(page.source.name, page) for page in section.pages]
    entries += [(child.source.name, child) for child in section.sections]
    return sorted(entries, key=lambda entry: content.sequence(entry[0]))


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
    if state.config.url:
        generated.append(_not_found(tree, state.config.label_not_found))
    return replace(state, rendered=state.rendered + tuple(generated), tree=tree)


def _not_found(tree: Tree, title: str) -> Rendered:
    """The page for an address that does not exist: its title and a list of the sections."""
    items = "".join(
        f'<li><a href="{href(NOT_FOUND, section.output)}">{escape(section.title)}</a></li>\n'
        for section in (Node(tree.title, tree.home), *tree.sections)
    )
    return Rendered(NOT_FOUND, title, f"{markdown.marker('h1', escape(title))}\n<ul>\n{items}</ul>\n")


def _has_feed(state: State) -> bool:
    """True if the site has a feed: it has an address and a page with a date."""
    return bool(state.config.url) and any("date" in page.meta for page in state.rendered)


def footer(state: State) -> State:
    """Render the text at the end of each page. Each page gets its own text, because the links are relative."""
    name = state.config.footer
    if not name:
        return replace(state, footers={})
    targets = _targets(state, _has_feed(state))
    source = PurePosixPath(name)
    text = content.read(targets.content_root / source)
    footers = {}
    problems: list[str] = []
    for page in state.rendered:
        resolver = markdown.Resolver(targets, source, page.output)
        footers[page.output] = markdown.fragment(text, resolver)
        # Each page has the same problems: tell them one time.
        problems = problems or resolver.problems
    if problems:
        raise BuildError(problems)
    return replace(state, footers=footers)


def publish(state: State) -> State:
    """Make the files that are not pages and not files of the writer.

    For each site: the files of the icon. For GitHub Pages: ``.nojekyll`` and, for a domain of the
    user, ``CNAME``. For a site with an address: the feed, the sitemap and the preview image of each page.
    """
    assert state.theme is not None
    config = state.config
    made: dict[PurePosixPath, bytes] = (
        icon.from_image(state.base / config.content / config.icon, config.title, state.theme)
        if config.icon
        else icon.square(config.title, state.theme)
    )
    if config.github_pages:
        made[NO_JEKYLL] = b""
        if name := domain(config):
            made[CNAME] = f"{name}\n".encode()
    if not config.url:
        return replace(state, made=made)
    pages = [page for page in state.rendered if page.output != NOT_FOUND]
    made[SITEMAP] = feed.sitemap(config, pages).encode()
    if _has_feed(state):
        subtitle = next((feed.summary(page) for page in pages if page.output == HOME), "")
        made[FEED] = feed.atom(config, pages, address(config.url, FEED), subtitle).encode()
    if config.preview_cards:
        found = card.faces(config.font_files, state.base)
        if problems := card.check(found):
            raise BuildError(problems)
        light = state.theme.palette["light"]
        paper, ink = light["highlight"], light["background"]

        def draw(page: Rendered) -> bytes:
            return card.render(config.title, page.title, feed.summary(page), paper, ink, found)

        with ThreadPoolExecutor() as pool:
            made.update(zip((card_path(page.output) for page in pages), pool.map(draw, pages), strict=True))
    return replace(state, made=made)


type Step = Callable[[State], State]

#: The build, in sequence.
STEPS: tuple[Step, ...] = (load_theme, discover, convert, render, navigate, footer, publish)


def run(config: SiteConfig, base: Path) -> Site:
    """Build the site in memory. ``base`` is the folder of the configuration file."""
    state = State(config=config, base=base)
    for step in STEPS:
        state = step(state)
    assert state.theme is not None and state.tree is not None and state.converted is not None
    assert state.footers is not None and state.made is not None
    pages = {
        page.output: document(
            page, config, state.theme, state.tree, state.footers.get(page.output, ""), FEED in state.made
        )
        for page in sorted(state.rendered, key=lambda page: page.output)
    }
    content_root = base / config.content
    files: dict[PurePosixPath, Path | bytes] = {
        asset.output: state.converted.get(asset.source) or content_root / asset.source for asset in state.assets
    }
    files.update({PurePosixPath(font_url(font)): base / font.path for font in config.font_files})
    files.update(state.made)
    sources = {asset.output: content_root / asset.source for asset in state.assets if asset.source in state.converted}
    return Site(pages=pages, files=files, converted=sources)


def write(site: Site, out: Path) -> list[Path]:
    """Write the site to the folder ``out``. Return each written path."""
    written = []
    for output, text in site.pages.items():
        path = out / output
        path.parent.mkdir(parents=True, exist_ok=True)
        # Each system gets the same file: the line ends do not follow the system.
        path.write_text(text, encoding="utf-8", newline="\n")
        written.append(path)
    for output, source in sorted(site.files.items()):
        path = out / output
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, bytes):
            path.write_bytes(source)
        else:
            shutil.copyfile(source, path)
        written.append(path)
    return written
