"""Find the pages, the sections and the other files in the content folder.

The folder structure is the structure of the site:

- ``name.md`` becomes ``name.html``, ``index.md`` becomes ``index.html``.
- A folder becomes a folder. A folder with Markdown files is a section.
- A number prefix such as ``01-`` sets the sequence, by the value of the number:
  ``2-`` is before ``10-``. A name without a prefix comes after these, in the
  sequence of the alphabet. In the site, the name of a Markdown file or of a
  folder does not have the prefix. Other files keep their names.
- A name that starts with ``.`` or ``_`` is not in the site.
"""

import re
from pathlib import Path, PurePosixPath

from yths_site_generator.errors import BuildError
from yths_site_generator.model import Asset, Page, Section

_PREFIX = re.compile(r"\d+-(?=.)")


def read(path: Path) -> str:
    """The text of a file of the writer.

    A byte order mark at the start of the file is not part of the text. The character NUL cannot be
    in the text, because the renderer uses it for its marks: the sign for an unknown character replaces it.
    """
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise BuildError(f"{path}: the file is not UTF-8 text. Save it with the encoding UTF-8") from error
    return text.replace("\x00", "\ufffd")


def _visible(path: Path) -> bool:
    return not path.name.startswith((".", "_"))


def sequence(name: str) -> tuple[int, int, str, str]:
    """The place of the file or folder ``name`` in its folder: the number of the prefix, then the alphabet."""
    prefix = _PREFIX.match(name)
    if prefix is None:
        return 1, 0, name.casefold(), name
    return 0, int(prefix.group(0)[:-1]), name[prefix.end() :].casefold(), name


def output_name(name: str) -> str:
    """The name in the site of a Markdown file or a folder: without the number prefix."""
    return _PREFIX.sub("", name, count=1)


def _walk(
    root: Path, source: PurePosixPath, output: PurePosixPath, assets: list[Asset], above: frozenset[Path]
) -> Section | None:
    """The section of the folder ``source``. ``above`` has the folders that contain it, without links."""
    directory = root / source
    above = above | {directory.resolve()}
    pages: list[Page] = []
    sections: list[Section] = []
    index: Page | None = None
    for entry in sorted(directory.iterdir(), key=lambda path: sequence(path.name)):
        if not _visible(entry):
            continue
        entry_source = source / entry.name
        if entry.is_dir():
            if entry.resolve() in above:
                raise BuildError(f"{entry}: this link goes to a folder that contains it. Remove the link")
            section = _walk(root, entry_source, output / output_name(entry.name), assets, above)
            if section is not None:
                sections.append(section)
        elif entry.suffix == ".md":
            stem = output_name(entry.stem)
            page = Page(entry_source, output / f"{stem}.html")
            if stem == "index" and index is None:
                index = page
            else:
                # A second index page stays a page: the check of the names then finds it.
                pages.append(page)
        elif entry.is_file():
            assets.append(Asset(entry_source, output / entry.name))
    if index is None and not pages and not sections:
        return None
    return Section(source, output, index, tuple(pages), tuple(sections))


def all_pages(section: Section) -> list[Page]:
    """Each page of ``section`` and of its subsections, with the index pages."""
    pages = ([section.index] if section.index else []) + list(section.pages)
    for child in section.sections:
        pages.extend(all_pages(child))
    return pages


def all_sections(section: Section) -> list[Section]:
    """``section`` and each of its subsections."""
    return [section, *(nested for child in section.sections for nested in all_sections(child))]


def discover(root: Path) -> tuple[Section, tuple[Asset, ...]]:
    """The root section and the other files of the content folder ``root``."""
    if not root.is_dir():
        raise BuildError(f"{root}: the content folder does not exist")
    assets: list[Asset] = []
    section = _walk(root, PurePosixPath("."), PurePosixPath("."), assets, frozenset())
    if section is None:
        raise BuildError(f"{root}: the content folder has no Markdown file")
    outputs: dict[PurePosixPath, PurePosixPath] = {}
    problems = []
    generated = [(s.source, s.index_output) for s in all_sections(section) if s.index is None]
    items = [(p.source, p.output) for p in all_pages(section)] + [(a.source, a.output) for a in assets] + generated
    for item_source, item_output in items:
        if item_output in outputs:
            problems.append(f"{root / item_source}: the site has {item_output} already from {outputs[item_output]}")
        else:
            outputs[item_output] = item_source
    # A file cannot have the name of a folder of the site.
    folders = {parent for item_output in outputs for parent in item_output.parents}
    problems += [
        f"{root / outputs[name]}: the site has a folder with the name {name}. Change the name of the file "
        "or of the folder"
        for name in sorted(folders & outputs.keys())
    ]
    if problems:
        raise BuildError(problems)
    return section, tuple(assets)
