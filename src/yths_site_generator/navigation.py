"""The site navigation: the tree of the site, and the two methods to show it.

The tree has three levels below the site: sections, subsections and pages.
A top-level page or folder of the content is a section. A page or a folder in
a section is a subsection. A page in a subsection is an item. A deeper page
is not in the tree. Its nearest subsection counts as the current one.

``list`` is a plain list of the sections.

``map`` shows the full site. The build renders it.
Each parent is on a rule that spans its children, as a spanner in a table: the site name spans the
sections, and a section spans its subsections. The items of the current
subsection are a row of ticks with previous and next. Each item has one tick,
for each number of items.

All sections and subsections are always visible, thus the layout is the same on each page. A
selection changes only a colour, never a size, thus nothing moves. A section
with a long row of subsections gets more of the width, thus the row does not
break while there is space.

On a screen narrower than 720 px, the map closes behind a button that shows
the current path, and the ticks become a slider. Without JavaScript, the map
stays open and the ticks stay visible. Each destination is a link.

With the setting ``navigation_sticky``, the navigation stays at the top of the
window while the page scrolls. With the setting ``navigation_title_case``, each
word of the navigation shows with a capital first letter.

The colours are tokens of the theme, and the font is the font of the theme.
The spaces and the rules are those of :mod:`yths_site_generator.scale`.
"""

import json
from dataclasses import dataclass
from html import escape
from pathlib import PurePosixPath

from yths_site_generator import assets
from yths_site_generator.config import SiteConfig
from yths_site_generator.links import href


@dataclass(frozen=True)
class Node:
    """One entry of the navigation."""

    title: str
    output: PurePosixPath
    #: For a folder: its path in the site. Each page below it is in this entry.
    folder: PurePosixPath | None = None
    #: For a section: its subsections. For a subsection: its items.
    children: tuple[Node, ...] = ()

    def contains(self, page: PurePosixPath) -> bool:
        """True if ``page`` is this entry or below its folder."""
        if page == self.output:
            return True
        if self.folder is None or not self.folder.parts:
            return False
        return page.parts[: len(self.folder.parts)] == self.folder.parts


@dataclass(frozen=True)
class Tree:
    """The site: its name, its home page and its sections."""

    title: str
    home: PurePosixPath
    sections: tuple[Node, ...]


@dataclass(frozen=True)
class Location:
    """Where a page is in the tree: the index of its section, subsection and item, or ``None``."""

    section: int | None = None
    subsection: int | None = None
    item: int | None = None


def locate(tree: Tree, page: PurePosixPath) -> Location:
    """The location of ``page``. A page below the tree has the location of its nearest entry."""
    for s, section in enumerate(tree.sections):
        if not section.contains(page):
            continue
        for c, subsection in enumerate(section.children):
            if not subsection.contains(page):
                continue
            for item_index, item in enumerate(subsection.children):
                if item.output == page:
                    return Location(s, c, item_index)
            return Location(s, c)
        return Location(s)
    return Location()


def _current(on: bool) -> str:
    return ' aria-current="page"' if on else ""


# ---------- list ----------


def plain(page: PurePosixPath, tree: Tree, config: SiteConfig, mode_button: str) -> str:
    """The ``list`` navigation: the site name, a list of the sections and the mode button."""
    at = locate(tree, page)
    items = ""
    for s, section in enumerate(tree.sections):
        state = _current(page == section.output) or (' aria-current="true"' if at.section == s else "")
        items += f'<li><a href="{href(page, section.output)}"{state}>{escape(section.title)}</a></li>\n'
    nav = f'<nav aria-label="{escape(config.label_navigation)}">\n<ul>\n{items}</ul>\n</nav>\n' if items else ""
    root = f'<a href="{href(page, tree.home)}"{_current(page == tree.home)}>{escape(tree.title)}</a>\n'
    return f"<header>\n{root}{nav}{mode_button}</header>\n"


# ---------- map ----------

_SVG = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="{}"/></svg>'  # noqa: E501
CHEVRON_DOWN = _SVG.format("m3 5 4 4 4-4")
CHEVRON_LEFT = _SVG.format("M9 3 5 7l4 4")
CHEVRON_RIGHT = _SVG.format("m5 3 4 4-4 4")


def _step(page: PurePosixPath, kind: str, item: Node | None, word: str) -> str:
    icon = CHEVRON_LEFT if kind == "prev" else CHEVRON_RIGHT
    label = f'<span class="mp-trunc">{escape(item.title if item else word)}</span>'
    inner = icon + label if kind == "prev" else label + icon
    if item is None:
        return f'<span class="mp-step mp-step--{kind} is-off" aria-hidden="true">{inner}</span>\n'
    title = escape(item.title)
    return (
        f'<a class="mp-step mp-step--{kind}" rel="{kind}" href="{href(page, item.output)}" title="{title}" '
        f'aria-label="{escape(word)}: {title}">{inner}</a>\n'
    )


def _scrubber(page: PurePosixPath, subsection: Node | None, at: Location, config: SiteConfig) -> str:
    items = subsection.children if subsection else ()
    if subsection is None or not items:
        return '<div class="mp-scrub mp-scrub--empty"></div>\n'
    count, current = len(items), at.item
    name = escape(subsection.title)
    position = f"{current + 1} / {count}" if current is not None else str(count)
    previous = items[current - 1] if current is not None and current > 0 else None
    following = items[current + 1] if current is not None and current < count - 1 else None
    if current is None:
        following = items[0]
    html = '<div class="mp-scrub">\n'
    html += f'<span class="mp-head mp-trunc" title="{name}" data-name="{name}">{name} · {position}</span>\n'
    html += _step(page, "prev", previous, config.label_previous)
    html += '<div class="mp-ticks">\n'
    for index, item in enumerate(items):
        on = index == current
        title = escape(item.title)
        html += (
            f'<a class="mp-tick{" is-on" if on else ""}" href="{href(page, item.output)}" title="{title}" '
            f'aria-label="{title}"{_current(on)}></a>\n'
        )
    html += "</div>\n"
    value = current + 1 if current is not None else 1
    html += (
        f'<input class="mp-range" type="range" min="1" max="{count}" step="1" value="{value}" '
        f'aria-label="{name}" aria-valuetext="{escape(items[value - 1].title)}">\n'
    )
    data = json.dumps([[item.title, href(page, item.output)] for item in items], ensure_ascii=False)
    html += f'<script type="application/json" class="mp-items">{data.replace("<", "\\u003c")}</script>\n'
    html += _step(page, "next", following, config.label_next)
    return html + "</div>\n"


def full_map(page: PurePosixPath, tree: Tree, config: SiteConfig, mode_button: str) -> str:
    """The ``map`` navigation of ``page``, in a ``header``."""
    at = locate(tree, page)
    section = tree.sections[at.section] if at.section is not None else None
    subsection = section.children[at.subsection] if section and at.subsection is not None else None
    names = [node.title for node in (section, subsection) if node is not None]
    path = " / ".join(names) or config.label_browse

    site = escape(tree.title)
    html = f'<nav class="mp" aria-label="{escape(config.label_navigation)}">\n<div class="mp-top">\n'
    html += (
        f'<a class="mp-root" href="{href(page, tree.home)}" title="{site}"{_current(page == tree.home)}>'
        f'<span class="mp-trunc">{site}</span></a>\n'
    )
    html += (
        '<button class="mp-toggle" type="button" aria-expanded="false" aria-controls="mp-sections">'
        f'<span class="mp-trunc">{escape(path)}</span>{CHEVRON_DOWN}</button>\n'
    )
    html += mode_button
    html += '</div>\n<div class="mp-line mp-line--root" aria-hidden="true"></div>\n'

    html += '<div class="mp-sections" id="mp-sections">\n'
    for s, column in enumerate(tree.sections):
        open_ = s == at.section
        title = escape(column.title)
        html += f'<div class="mp-col{" is-open" if open_ else ""}">\n'
        html += (
            f'<a class="mp-sec mp-trunc" href="{href(page, column.output)}" title="{title}"'
            f"{_current(page == column.output)}>{title}</a>\n"
        )
        html += '<div class="mp-line" aria-hidden="true"></div>\n<div class="mp-subs">\n'
        for c, child in enumerate(column.children):
            on = open_ and c == at.subsection
            name = escape(child.title)
            html += (
                f'<a class="mp-sub{" is-on" if on else ""}" href="{href(page, child.output)}" title="{name}"'
                f'{_current(page == child.output)}><span class="mp-trunc">{name}</span></a>\n'
            )
        html += "</div>\n</div>\n"
    html += "</div>\n"
    html += _scrubber(page, subsection, at, config)
    return f"<header>\n{html}</nav>\n</header>\n"


#: The script of the map navigation for the head: it marks that JavaScript runs.
MAP_HEAD = assets.js("map-head")

#: The script of the map navigation for the end of the body: the path button, and the slider of the phone
#: layout.
MAP_BODY = assets.js("map")

#: The style of the map navigation. The file tells the theme tokens that it uses.
MAP_CSS = assets.css("map")


#: The style of a navigation that stays at the top of the window while the page scrolls.
STICKY_CSS = assets.css("map-sticky")

#: The script of that navigation for the end of the body: it gives the height of the navigation to the style.
STICKY_BODY = assets.js("map-sticky")


#: The style of a navigation that shows each word with a capital first letter.
TITLE_CASE_CSS = assets.css("map-title-case")


def title_case(config: SiteConfig) -> bool:
    """True if each word of the navigation shows with a capital: the map navigation with the setting."""
    return config.navigation == "map" and config.navigation_title_case


def sticky(config: SiteConfig) -> bool:
    """True if the navigation stays at the top of the window: the map navigation with the setting."""
    return config.navigation == "map" and config.navigation_sticky


def scripts(config: SiteConfig) -> tuple[str, str]:
    """The script of the navigation for the head and for the end of the body. Empty for ``list``."""
    if config.navigation != "map":
        return "", ""
    return MAP_HEAD, ";".join((MAP_BODY, STICKY_BODY)) if sticky(config) else MAP_BODY


def render(page: PurePosixPath, tree: Tree, config: SiteConfig, mode_button: str) -> str:
    """The header with the navigation of ``page``."""
    if config.navigation == "map":
        return full_map(page, tree, config, mode_button)
    return plain(page, tree, config, mode_button)


def stylesheet(config: SiteConfig) -> str:
    """The style of the navigation."""
    if config.navigation != "map":
        return ""
    parts = (MAP_CSS, TITLE_CASE_CSS if title_case(config) else "", STICKY_CSS if sticky(config) else "")
    return "".join(part + "\n" for part in parts if part)
