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

from yths_site_generator.config import SiteConfig
from yths_site_generator.links import href

#: The width below which the map closes behind the path button.
PHONE_WIDTH = 720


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


#: Before the browser draws the page: mark that JavaScript runs, thus the phone layout does not change after
#: the first paint.
MAP_HEAD = 'document.documentElement.classList.add("mp-js")'

#: At the end of the body: the path button, and the slider of the phone layout. The slider shows the title
#: of a page while it moves, and opens the page when it stops.
MAP_BODY = (
    '(()=>{const n=document.querySelector(".mp");if(!n)return;'
    'const t=n.querySelector(".mp-toggle");'
    't&&t.addEventListener("click",()=>t.setAttribute("aria-expanded",String(n.classList.toggle("is-open"))));'
    'const r=n.querySelector(".mp-range"),s=n.querySelector(".mp-items"),h=n.querySelector(".mp-head");'
    "if(!r||!s)return;const i=JSON.parse(s.textContent);"
    'r.addEventListener("input",()=>{const e=i[r.value-1];if(!e)return;r.setAttribute("aria-valuetext",e[0]);'
    'if(h)h.textContent=h.dataset.name+" · "+r.value+" / "+i.length+" · "+e[0]});'
    'r.addEventListener("change",()=>{const e=i[r.value-1];if(e)location.href=e[1]})})()'
)

#: The style of the map navigation. Theme tokens:
#:
#: - ``foreground``: the ink of the text, of the open rules and of the ticks.
#: - ``foreground_muted``: the text of the inactive subsections and of previous and next.
#: - ``neutral``: a disabled step.
#: - ``surface_variant``: each other rule.
#: - ``highlight``: the current location (the block of the site name, the underline, the current tick).
#:   It is never the colour of text: the site name on its block has the colour ``background``, as a
#:   highlighted sentence in the text of a page.
#:
#: The spaces and the rules are those of :mod:`yths_site_generator.scale`. Each row has one height. The row
#: is higher for a finger than for a mouse.
#:
#: Each text has one size and one line height. The weight tells the level: bold for a name on a rule (the
#: site, a section), regular for each other text. The colour tells the state: ``foreground`` for the place
#: of the reader (the site, the sections, the current subsection, the position), ``foreground_muted`` for
#: each other destination and each button, ``neutral`` for a step that is not there.
#:
#: The mode button is a control, not a destination. Thus it is in a box of the rule colour and starts with
#: a half disc, the sign for the contrast. The box is lower than the row, but the button keeps the height
#: of the row for a finger. The page has no margin, thus the
#: navigation is in the same position on each page, with each layout.
MAP_CSS = f"""\
body{{margin:0}}
.mp{{--mp-ink:var(--foreground);--mp-muted:var(--foreground_muted);--mp-off:var(--neutral);\
--mp-rule:var(--surface_variant);--mp-accent:var(--highlight);--mp-on-accent:var(--background);--mp-col-min:150px;--mp-row:max(28px,2.25rem);\
--mp-mark:7px;display:flex;flex-direction:column;padding:var(--gap-2) var(--pad-x) 0;\
background:var(--background);color:var(--mp-ink);font-family:var(--font);font-size:var(--small);font-weight:400;line-height:1.2;\
font-variant-numeric:tabular-nums}}
@media (pointer:coarse){{.mp{{--mp-row:44px}}}}
.mp *,.mp *::before,.mp *::after{{box-sizing:border-box}}
.mp a{{color:inherit;text-decoration:none}}
.mp-root,.mp-sec{{font-weight:600}}
.mp .mp-sub,.mp .mp-step,.mp .mp-toggle,.mp .mp-mode{{color:var(--mp-muted);transition:color .25s}}
.mp .mp-sub:hover,.mp .mp-sub.is-on,.mp .mp-step:hover,.mp .mp-toggle:hover,.mp .mp-mode:hover\
{{color:var(--mp-ink)}}
.mp .mp-step.is-off{{color:var(--mp-off);pointer-events:none}}
.mp a:focus-visible,.mp button:focus-visible,.mp input:focus-visible{{outline:var(--outline) solid var(--highlight);\
outline-offset:2px}}
.mp-trunc{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.mp-top{{display:flex;align-items:center;gap:var(--gap-3);min-width:0}}
.mp-root{{display:flex;align-items:center;min-width:0;min-height:var(--mp-row)}}
.mp-root>span{{padding:var(--gap-1) var(--gap-2);background:var(--mp-accent);color:var(--mp-on-accent)}}
.mp-line{{height:var(--line);background:var(--mp-rule);transition:background .3s}}
.mp-line--root{{background:var(--mp-ink)}}
.mp-toggle,.mp-mode{{min-width:0;min-height:var(--mp-row);padding:0;border:0;background:none;cursor:pointer;\
font:inherit}}
.mp-toggle{{display:none;margin-left:auto;align-items:center;gap:var(--gap-2);max-width:62%}}
.mp-toggle svg{{flex:0 0 auto;transition:transform .2s}}
.mp-toggle[aria-expanded="true"] svg{{transform:rotate(180deg)}}
.mp-mode{{position:relative;flex:0 0 auto;margin-left:auto;padding:0 var(--gap-2);white-space:nowrap}}
.mp-mode::before{{content:"";display:inline-block;width:.75em;height:.75em;margin-right:var(--gap-2);\
border:var(--line) solid currentColor;border-radius:50%;\
background:linear-gradient(90deg,currentColor 50%,transparent 0);vertical-align:-.08em}}
.mp-mode::after{{content:"";position:absolute;inset:50% 0 auto;height:calc(1.2em + 2*var(--gap-1));\
border:var(--line) solid var(--mp-rule);transform:translateY(-50%);transition:border-color .25s}}
.mp-mode:hover::after{{border-color:var(--mp-ink)}}
.mp-sections{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(var(--mp-col-min),100%),auto));\
gap:0 var(--gap-5)}}
.mp-col{{display:flex;flex-direction:column;min-width:0}}
.mp-sec{{align-self:flex-start;max-width:100%;min-height:var(--mp-row);line-height:var(--mp-row)}}
.mp-col.is-open>.mp-line{{background:var(--mp-ink)}}
.mp-subs{{display:flex;flex-wrap:wrap;gap:0 var(--gap-4);min-width:0}}
.mp-sub{{display:flex;align-items:center;max-width:100%;min-width:0;min-height:var(--mp-row)}}
.mp-sub>span{{padding:var(--gap-1) 0;border-bottom:var(--line) solid transparent;transition:border-color .25s}}
.mp-sub.is-on>span{{border-bottom-color:var(--mp-accent)}}
.mp-scrub{{display:flex;flex-wrap:wrap;align-items:center;gap:0 var(--gap-3);min-height:var(--mp-row);\
border-top:var(--line) solid var(--mp-rule);border-bottom:var(--line) solid var(--mp-rule)}}
.mp-head{{flex:0 1 180px;min-width:0;max-width:100%}}
.mp-step{{display:flex;align-items:center;gap:var(--gap-2);min-width:var(--mp-row);max-width:22%;\
min-height:var(--mp-row)}}
.mp-step svg{{flex:0 0 auto}}
.mp-step--prev{{justify-content:flex-end}}
.mp-ticks{{flex:1 1 0;min-width:0;height:var(--mp-row);display:flex;align-items:center}}
.mp-tick{{flex:1 1 0;min-width:0;height:var(--mp-row);display:flex;align-items:center;justify-content:center}}
.mp-tick::before{{content:"";flex:0 0 auto;width:var(--line);height:9px;background:var(--mp-ink);\
transition:transform .15s}}
.mp-tick:hover::before{{transform:scaleY(1.8)}}
.mp-tick.is-on{{position:relative;z-index:1}}
.mp-tick.is-on::before{{width:var(--mp-mark);height:var(--mp-mark);border-radius:50%;background:var(--mp-accent);\
transform:none}}
.mp-range{{display:none;flex:1 1 0;min-width:0;height:var(--mp-row);margin:0;accent-color:var(--mp-accent)}}
@media (max-width:{PHONE_WIDTH - 1}px){{
.mp-sections{{column-gap:var(--gap-4)}}
.mp-scrub--empty{{display:none}}
.mp-head{{flex-basis:100%;padding-top:var(--gap-2)}}
.mp-step>span{{display:none}}
.mp-js .mp-root{{flex:0 0 auto;max-width:45%}}
.mp-js .mp-toggle{{display:flex}}
.mp-js .mp-toggle+.mp-mode{{margin-left:0}}
.mp-js .mp-sections{{display:none}}
.mp-js .mp.is-open .mp-sections{{display:grid}}
.mp-js .mp:not(.is-open) .mp-scrub{{border-top:0}}
.mp-js .mp-ticks{{display:none}}
.mp-js .mp-range{{display:block}}
}}
@media (prefers-reduced-motion:reduce){{.mp *,.mp *::before{{transition:none!important}}}}"""


#: The lowest window in which the navigation stays at the top. In a lower window, for example a phone that
#: lies on its side, the navigation uses too much of the height there.
STICKY_HEIGHT = 560

#: The style of a navigation that stays at the top of the window while the page scrolls. JavaScript is
#: necessary: the script below measures the navigation. Without that measure, the target of a link in the
#: page stops below the navigation, where the reader cannot see it. ``scroll-padding-top`` keeps
#: the target of such a link, and the element with the focus, below the navigation. On a phone, an open map
#: that is higher than the window scrolls in itself. On paper, the navigation is at the start of the page.
STICKY_CSS = f"""\
@media (min-height:{STICKY_HEIGHT}px){{
.mp-js body>header{{position:sticky;top:0;z-index:1}}
.mp-js .mp.is-open{{max-height:100vh;max-height:100dvh;overflow-y:auto;overscroll-behavior:contain}}
html{{scroll-padding-top:var(--mp-height,0px)}}
}}
@media print{{.mp-js body>header{{position:static}}}}"""

#: At the end of the body: give the height of the navigation that stays at the top to the style. Keep
#: it correct when the navigation or the window changes its size. A page that opens at a target shows the
#: target below the navigation.
STICKY_BODY = (
    '(()=>{const h=document.querySelector("body>header"),r=document.documentElement;if(!h)return;'
    'const u=()=>r.style.setProperty("--mp-height",'
    '(getComputedStyle(h).position==="sticky"&&!h.querySelector(".mp.is-open")?h.offsetHeight:0)+"px");'
    'u();if("ResizeObserver"in window)new ResizeObserver(u).observe(h);addEventListener("resize",u);'
    "const e=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));"
    "e&&e.scrollIntoView()})()"
)


#: The style of a navigation that shows each word with a capital first letter. Thus all entries have the
#: same capitalization, for each manner in which the writer wrote the titles. The text in the page does not
#: change: a search in the page and a screen reader get the titles of the writer. A button does not take
#: this from its parent unless the style tells it to. The name of the site stays as the
#: writer wrote it: it is a name, not a title, and a name such as ``example.org`` has no capital.
TITLE_CASE_CSS = ".mp{text-transform:capitalize}\n.mp-root{text-transform:none}\n.mp button{text-transform:inherit}"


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
