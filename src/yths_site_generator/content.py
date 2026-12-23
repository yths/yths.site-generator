"""Find the pages, the sections and the other files in the content folder.

The folder structure is the structure of the site:

- ``name.md`` becomes ``name.html``, ``index.md`` becomes ``index.html``.
- A folder becomes a folder. A folder with Markdown files is a section.
- A number prefix such as ``01-`` sets the sequence, by the value of the number:
  ``2-`` is before ``10-``. A name without a prefix comes after these, in the
  sequence of the alphabet. In the site, the name of a Markdown file or of a
  folder does not have the prefix. Other files keep their names.
- A date such as ``2027-03-01-`` is one prefix, and the sequence is that of the
  dates. A name that is only a date keeps its name.
- A name that starts with ``.`` or ``_`` is not in the site.
- Two names of the site cannot be the same without the difference between
  capital and small letters. Some disks and some servers do not see that
  difference, and the site must be the same on each of them.
"""

import re
import unicodedata
from pathlib import Path, PurePosixPath

from yths_site_generator.errors import BuildError
from yths_site_generator.model import Asset, Page, Section

_PREFIX = re.compile(r"(\d+)-(?=.)")

# A date of the calendar as year-month-day, before ``-`` and a name, or before the end of the name.
_DATE = re.compile(r"(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?:-(?=.)|(?=\.|$))")


def _split(name: str) -> tuple[int | None, str]:
    """The number of the prefix of ``name`` and the name without the prefix. Without a prefix: no number."""
    if date := _DATE.match(name):
        number = int("".join(date.groups()))
        # A name that is only a date has the date as its sequence and as its name.
        return number, name[date.end() :] if name[date.end() - 1 : date.end()] == "-" else name
    if prefix := _PREFIX.match(name):
        return int(prefix.group(1)), name[prefix.end() :]
    return None, name


def key(path: PurePosixPath) -> str:
    """``path`` as a disk sees it that does not see the difference between capital and small letters."""
    return unicodedata.normalize("NFC", str(path)).casefold()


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
    number, rest = _split(name)
    if number is None:
        return 1, 0, name.casefold(), name
    return 0, number, rest.casefold(), name


def output_name(name: str) -> str:
    """The name in the site of a Markdown file or a folder: without the number prefix."""
    return _split(name)[1]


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
    # Each name of the site as :func:`key` gives it → the name, and the source of a file with that name.
    outputs: dict[str, tuple[PurePosixPath, PurePosixPath]] = {}
    problems = []
    generated = [(s.source, s.index_output) for s in all_sections(section) if s.index is None]
    items = [(p.source, p.output) for p in all_pages(section)] + [(a.source, a.output) for a in assets] + generated
    for item_source, item_output in items:
        found = outputs.setdefault(key(item_output), (item_output, item_source))
        if found[1] == item_source:
            continue
        if found[0] == item_output:
            problems.append(f"{root / item_source}: the site has {item_output} already from {found[1]}")
        elif found[0].name != item_output.name:
            problems.append(
                f"{root / item_source}: the site has {found[0]} from {found[1]}. The two names are the same "
                "without the difference between capital and small letters. Change one name"
            )
        # If only a folder has other letters, the check of the folders tells the problem one time.
    # A file cannot have the name of a folder of the site. Two folders with one name become one folder.
    folders: dict[str, PurePosixPath] = {}
    pairs: set[tuple[PurePosixPath, PurePosixPath]] = set()
    for item_output, _ in outputs.values():
        for parent in item_output.parents:
            other = folders.setdefault(key(parent), parent)
            if other != parent:
                pairs.add((other, parent))
    problems += [
        f"{root}: the site has the folders {one} and {two}. The two names are the same without the difference "
        "between capital and small letters. Change one name"
        for one, two in sorted(pairs)
    ]
    problems += [
        f"{root / outputs[name][1]}: the site has a folder with the name {folders[name]}. Change the name of the "
        "file or of the folder"
        for name in sorted(folders.keys() & outputs.keys())
    ]
    if problems:
        raise BuildError(problems)
    return section, tuple(assets)
