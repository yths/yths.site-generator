"""The site navigation: the tree of the site, and the two methods to show it.

The tree has three levels below the site: sections, subsections and pages.
A top-level page or folder of the content is a section. A page or a folder in
a section is a subsection. A page in a subsection is an item. A deeper page
is not in the tree. Its nearest subsection counts as the current one.

``list`` is a plain list of the sections.

``spanner`` is a map of the full site, which the build renders.
Each parent is on a rule that spans its children: the site name spans the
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


def plain(page: PurePosixPath, tree: Tree, mode_button: str) -> str:
    """The ``list`` navigation: the site name, a list of the sections and the mode button."""
    at = locate(tree, page)
    items = ""
    for s, section in enumerate(tree.sections):
        state = _current(page == section.output) or (' aria-current="true"' if at.section == s else "")
        items += f'<li><a href="{href(page, section.output)}"{state}>{escape(section.title)}</a></li>\n'
    nav = f'<nav aria-label="Site">\n<ul>\n{items}</ul>\n</nav>\n' if items else ""
    root = f'<a href="{href(page, tree.home)}"{_current(page == tree.home)}>{escape(tree.title)}</a>\n'
    return f"<header>\n{root}{nav}{mode_button}</header>\n"


# ---------- spanner ----------

_SVG = '<svg width="14" height="14" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><path d="{}"/></svg>'  # noqa: E501
CHEVRON_DOWN = _SVG.format("m3 5 4 4 4-4")
CHEVRON_LEFT = _SVG.format("M9 3 5 7l4 4")
CHEVRON_RIGHT = _SVG.format("m5 3 4 4-4 4")


def _step(page: PurePosixPath, kind: str, item: Node | None, word: str) -> str:
    icon = CHEVRON_LEFT if kind == "prev" else CHEVRON_RIGHT
    label = f'<span class="sn-trunc">{escape(item.title if item else word)}</span>'
    inner = icon + label if kind == "prev" else label + icon
    if item is None:
        return f'<span class="sn-step sn-step--{kind} is-off" aria-hidden="true">{inner}</span>\n'
    title = escape(item.title)
    return (
        f'<a class="sn-step sn-step--{kind}" rel="{kind}" href="{href(page, item.output)}" title="{title}" '
        f'aria-label="{escape(word)}: {title}">{inner}</a>\n'
    )


def _scrubber(page: PurePosixPath, subsection: Node | None, at: Location, config: SiteConfig) -> str:
    items = subsection.children if subsection else ()
    if subsection is None or not items:
        return '<div class="sn-scrub sn-scrub--empty"></div>\n'
    count, current = len(items), at.item
    name = escape(subsection.title)
    position = f"{current + 1} / {count}" if current is not None else str(count)
    previous = items[current - 1] if current is not None and current > 0 else None
    following = items[current + 1] if current is not None and current < count - 1 else None
    if current is None:
        following = items[0]
    html = '<div class="sn-scrub">\n'
    html += f'<span class="sn-head sn-trunc" title="{name}" data-name="{name}">{name} · {position}</span>\n'
    html += _step(page, "prev", previous, config.label_previous)
    html += '<div class="sn-ticks">\n'
    for index, item in enumerate(items):
        on = index == current
        title = escape(item.title)
        html += (
            f'<a class="sn-tick{" is-on" if on else ""}" href="{href(page, item.output)}" title="{title}" '
            f'aria-label="{title}"{_current(on)}></a>\n'
        )
    html += "</div>\n"
    value = current + 1 if current is not None else 1
    html += (
        f'<input class="sn-range" type="range" min="1" max="{count}" step="1" value="{value}" '
        f'aria-label="{name}" aria-valuetext="{escape(items[value - 1].title)}">\n'
    )
    data = json.dumps([[item.title, href(page, item.output)] for item in items], ensure_ascii=False)
    html += f'<script type="application/json" class="sn-items">{data.replace("<", "\\u003c")}</script>\n'
    html += _step(page, "next", following, config.label_next)
    return html + "</div>\n"


def spanner(page: PurePosixPath, tree: Tree, config: SiteConfig, mode_button: str) -> str:
    """The ``spanner`` navigation of ``page``, in a ``header``."""
    at = locate(tree, page)
    section = tree.sections[at.section] if at.section is not None else None
    subsection = section.children[at.subsection] if section and at.subsection is not None else None
    names = [node.title for node in (section, subsection) if node is not None]
    path = " / ".join(names) or config.label_browse

    site = escape(tree.title)
    html = '<nav class="sn" aria-label="Site">\n<div class="sn-top">\n'
    html += (
        f'<a class="sn-root" href="{href(page, tree.home)}" title="{site}"{_current(page == tree.home)}>'
        f'<span class="sn-trunc">{site}</span></a>\n'
    )
    html += (
        '<button class="sn-toggle" type="button" aria-expanded="false" aria-controls="sn-map">'
        f'<span class="sn-trunc">{escape(path)}</span>{CHEVRON_DOWN}</button>\n'
    )
    html += mode_button
    html += '</div>\n<div class="sn-line sn-line--root" aria-hidden="true"></div>\n'

    html += '<div class="sn-map" id="sn-map">\n'
    for s, column in enumerate(tree.sections):
        open_ = s == at.section
        title = escape(column.title)
        html += f'<div class="sn-col{" is-open" if open_ else ""}">\n'
        html += (
            f'<a class="sn-sec sn-trunc" href="{href(page, column.output)}" title="{title}"'
            f"{_current(page == column.output)}>{title}</a>\n"
        )
        html += '<div class="sn-line" aria-hidden="true"></div>\n<div class="sn-subs">\n'
        for c, child in enumerate(column.children):
            on = open_ and c == at.subsection
            name = escape(child.title)
            html += (
                f'<a class="sn-sub{" is-on" if on else ""}" href="{href(page, child.output)}" title="{name}"'
                f'{_current(page == child.output)}><span class="sn-trunc">{name}</span></a>\n'
            )
        html += "</div>\n</div>\n"
    html += "</div>\n"
    html += _scrubber(page, subsection, at, config)
    return f"<header>\n{html}</nav>\n</header>\n"


#: Before the browser draws the page: mark that JavaScript runs, thus the phone layout does not change after
#: the first paint.
SPANNER_HEAD = 'document.documentElement.classList.add("sn-js")'

#: At the end of the body: the path button, and the slider of the phone layout. The slider shows the title
#: of a page while it moves, and opens the page when it stops.
SPANNER_BODY = (
    '(()=>{const n=document.querySelector(".sn");if(!n)return;'
    'const t=n.querySelector(".sn-toggle");'
    't&&t.addEventListener("click",()=>t.setAttribute("aria-expanded",String(n.classList.toggle("is-open"))));'
    'const r=n.querySelector(".sn-range"),s=n.querySelector(".sn-items"),h=n.querySelector(".sn-head");'
    "if(!r||!s)return;const i=JSON.parse(s.textContent);"
    'r.addEventListener("input",()=>{const e=i[r.value-1];if(!e)return;r.setAttribute("aria-valuetext",e[0]);'
    'if(h)h.textContent=h.dataset.name+" · "+r.value+" / "+i.length+" · "+e[0]});'
    'r.addEventListener("change",()=>{const e=i[r.value-1];if(e)location.href=e[1]})})()'
)

#: The style of the spanner navigation. Theme tokens:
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
SPANNER_CSS = f"""\
body{{margin:0}}
.sn{{--sn-ink:var(--foreground);--sn-muted:var(--foreground_muted);--sn-off:var(--neutral);\
--sn-rule:var(--surface_variant);--sn-accent:var(--highlight);--sn-on-accent:var(--background);--sn-col-min:150px;--sn-row:max(28px,2.25rem);\
--sn-mark:7px;display:flex;flex-direction:column;padding:var(--gap-2) var(--pad-x) 0;\
background:var(--background);color:var(--sn-ink);font-family:var(--font);font-size:var(--small);font-weight:400;line-height:1.2;\
font-variant-numeric:tabular-nums}}
@media (pointer:coarse){{.sn{{--sn-row:44px}}}}
.sn *,.sn *::before,.sn *::after{{box-sizing:border-box}}
.sn a{{color:inherit;text-decoration:none}}
.sn-root,.sn-sec{{font-weight:600}}
.sn .sn-sub,.sn .sn-step,.sn .sn-toggle,.sn .sn-mode{{color:var(--sn-muted);transition:color .25s}}
.sn .sn-sub:hover,.sn .sn-sub.is-on,.sn .sn-step:hover,.sn .sn-toggle:hover,.sn .sn-mode:hover\
{{color:var(--sn-ink)}}
.sn .sn-step.is-off{{color:var(--sn-off);pointer-events:none}}
.sn a:focus-visible,.sn button:focus-visible,.sn input:focus-visible{{outline:var(--outline) solid var(--highlight);\
outline-offset:2px}}
.sn-trunc{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.sn-top{{display:flex;align-items:center;gap:var(--gap-3);min-width:0}}
.sn-root{{display:flex;align-items:center;min-width:0;min-height:var(--sn-row)}}
.sn-root>span{{padding:var(--gap-1) var(--gap-2);background:var(--sn-accent);color:var(--sn-on-accent)}}
.sn-line{{height:var(--line);background:var(--sn-rule);transition:background .3s}}
.sn-line--root{{background:var(--sn-ink)}}
.sn-toggle,.sn-mode{{min-width:0;min-height:var(--sn-row);padding:0;border:0;background:none;cursor:pointer;\
font:inherit}}
.sn-toggle{{display:none;margin-left:auto;align-items:center;gap:var(--gap-2);max-width:62%}}
.sn-toggle svg{{flex:0 0 auto;transition:transform .2s}}
.sn-toggle[aria-expanded="true"] svg{{transform:rotate(180deg)}}
.sn-mode{{position:relative;flex:0 0 auto;margin-left:auto;padding:0 var(--gap-2);white-space:nowrap}}
.sn-mode::before{{content:"";display:inline-block;width:.75em;height:.75em;margin-right:var(--gap-2);\
border:var(--line) solid currentColor;border-radius:50%;\
background:linear-gradient(90deg,currentColor 50%,transparent 0);vertical-align:-.08em}}
.sn-mode::after{{content:"";position:absolute;inset:50% 0 auto;height:calc(1.2em + 2*var(--gap-1));\
border:var(--line) solid var(--sn-rule);transform:translateY(-50%);transition:border-color .25s}}
.sn-mode:hover::after{{border-color:var(--sn-ink)}}
.sn-map{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(var(--sn-col-min),100%),auto));\
gap:0 var(--gap-5)}}
.sn-col{{display:flex;flex-direction:column;min-width:0}}
.sn-sec{{align-self:flex-start;max-width:100%;min-height:var(--sn-row);line-height:var(--sn-row)}}
.sn-col.is-open>.sn-line{{background:var(--sn-ink)}}
.sn-subs{{display:flex;flex-wrap:wrap;gap:0 var(--gap-4);min-width:0}}
.sn-sub{{display:flex;align-items:center;max-width:100%;min-width:0;min-height:var(--sn-row)}}
.sn-sub>span{{padding:var(--gap-1) 0;border-bottom:var(--line) solid transparent;transition:border-color .25s}}
.sn-sub.is-on>span{{border-bottom-color:var(--sn-accent)}}
.sn-scrub{{display:flex;flex-wrap:wrap;align-items:center;gap:0 var(--gap-3);min-height:var(--sn-row);\
border-top:var(--line) solid var(--sn-rule);border-bottom:var(--line) solid var(--sn-rule)}}
.sn-head{{flex:0 1 180px;min-width:0;max-width:100%}}
.sn-step{{display:flex;align-items:center;gap:var(--gap-2);min-width:var(--sn-row);max-width:22%;\
min-height:var(--sn-row)}}
.sn-step svg{{flex:0 0 auto}}
.sn-step--prev{{justify-content:flex-end}}
.sn-ticks{{flex:1 1 0;min-width:0;height:var(--sn-row);display:flex;align-items:center}}
.sn-tick{{flex:1 1 0;min-width:0;height:var(--sn-row);display:flex;align-items:center;justify-content:center}}
.sn-tick::before{{content:"";flex:0 0 auto;width:var(--line);height:9px;background:var(--sn-ink);\
transition:transform .15s}}
.sn-tick:hover::before{{transform:scaleY(1.8)}}
.sn-tick.is-on{{position:relative;z-index:1}}
.sn-tick.is-on::before{{width:var(--sn-mark);height:var(--sn-mark);border-radius:50%;background:var(--sn-accent);\
transform:none}}
.sn-range{{display:none;flex:1 1 0;min-width:0;height:var(--sn-row);margin:0;accent-color:var(--sn-accent)}}
@media (max-width:{PHONE_WIDTH - 1}px){{
.sn-map{{column-gap:var(--gap-4)}}
.sn-scrub--empty{{display:none}}
.sn-head{{flex-basis:100%;padding-top:var(--gap-2)}}
.sn-step>span{{display:none}}
.sn-js .sn-root{{flex:0 0 auto;max-width:45%}}
.sn-js .sn-toggle{{display:flex}}
.sn-js .sn-toggle+.sn-mode{{margin-left:0}}
.sn-js .sn-map{{display:none}}
.sn-js .sn.is-open .sn-map{{display:grid}}
.sn-js .sn:not(.is-open) .sn-scrub{{border-top:0}}
.sn-js .sn-ticks{{display:none}}
.sn-js .sn-range{{display:block}}
}}
@media (prefers-reduced-motion:reduce){{.sn *,.sn *::before{{transition:none!important}}}}"""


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
.sn-js body>header{{position:sticky;top:0;z-index:1}}
.sn-js .sn.is-open{{max-height:100vh;max-height:100dvh;overflow-y:auto;overscroll-behavior:contain}}
html{{scroll-padding-top:var(--sn-height,0px)}}
}}
@media print{{.sn-js body>header{{position:static}}}}"""

#: At the end of the body: give the height of the navigation that stays at the top to the style. Keep
#: it correct when the navigation or the window changes its size. A page that opens at a target shows the
#: target below the navigation.
STICKY_BODY = (
    '(()=>{const h=document.querySelector("body>header"),r=document.documentElement;if(!h)return;'
    'const u=()=>r.style.setProperty("--sn-height",'
    '(getComputedStyle(h).position==="sticky"&&!h.querySelector(".sn.is-open")?h.offsetHeight:0)+"px");'
    'u();if("ResizeObserver"in window)new ResizeObserver(u).observe(h);addEventListener("resize",u);'
    "const e=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));"
    "e&&e.scrollIntoView()})()"
)


#: The style of a navigation that shows each word with a capital first letter. Thus all entries have the
#: same capitalization, for each manner in which the writer wrote the titles. The text in the page does not
#: change: a search in the page and a screen reader get the titles of the writer. A button does not take
#: this from its parent unless the style tells it to. The name of the site stays as the
#: writer wrote it: it is a name, not a title, and a name such as ``example.org`` has no capital.
TITLE_CASE_CSS = ".sn{text-transform:capitalize}\n.sn-root{text-transform:none}\n.sn button{text-transform:inherit}"


def title_case(config: SiteConfig) -> bool:
    """True if each word of the navigation shows with a capital: the spanner navigation with the setting."""
    return config.navigation == "spanner" and config.navigation_title_case


def sticky(config: SiteConfig) -> bool:
    """True if the navigation stays at the top of the window: the spanner navigation with the setting."""
    return config.navigation == "spanner" and config.navigation_sticky


def scripts(config: SiteConfig) -> tuple[str, str]:
    """The script of the navigation for the head and for the end of the body. Empty for ``list``."""
    if config.navigation != "spanner":
        return "", ""
    return SPANNER_HEAD, ";".join((SPANNER_BODY, STICKY_BODY)) if sticky(config) else SPANNER_BODY


def render(page: PurePosixPath, tree: Tree, config: SiteConfig, mode_button: str) -> str:
    """The header with the navigation of ``page``."""
    if config.navigation == "spanner":
        return spanner(page, tree, config, mode_button)
    return plain(page, tree, mode_button)


def stylesheet(config: SiteConfig) -> str:
    """The style of the navigation."""
    if config.navigation != "spanner":
        return ""
    parts = (SPANNER_CSS, TITLE_CASE_CSS if title_case(config) else "", STICKY_CSS if sticky(config) else "")
    return "".join(part + "\n" for part in parts if part)
