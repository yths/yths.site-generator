"""The layout of the content of a page.

The HTML of a page has marks for its title, its parts and its margin notes
(:func:`yths_site_generator.markdown.marker`). A layout makes the ``article``
of the page from it.

``plain`` shows the content as it is.

``essay`` gives a page three reading speeds. The thesis comes first: one
sentence from the front matter. The highlighted sentences (``==text==``)
carry the argument. The full text follows in numbered parts: one part for
each top-level ``## `` heading, with its margin notes beside its end. A map
of the parts shows the reading time of each part, and the width of an entry
follows the length of its part. The text before the first part is an
introduction without a number. A page in a subsection ends with the next
page.

``project`` presents a project that lives elsewhere, in four steps: the
problem, the idea, the proof, and one link to the project. The title and the
promise (one sentence from the front matter) stand beside the main image. A
``## Title | Subtitle`` heading starts a numbered part, and the map of the
parts shows the subtitles. The parts can have rows of facts, rows of images
and quotes (:mod:`yths_site_generator.markdown`). A closing block ends the
page with the main link, an optional second link, and an arrow on each link
that leaves the site.

Each element has one meaning: the highlight colour is the point, the block
of the thesis appears once, a thick rule starts a part or ends the page, a
thin rule separates the items of a part, and the left edge (numerals and
headings) is where to look next.

The colours are tokens of the theme and the font is the font of the theme.
The sizes are relative to the font size of the theme.
"""

import math
import re
from dataclasses import dataclass
from html import escape
from pathlib import PurePosixPath

from yths_site_generator.config import SiteConfig
from yths_site_generator.links import href
from yths_site_generator.markdown import marks, plain
from yths_site_generator.model import Rendered
from yths_site_generator.navigation import Node, Tree, locate

#: The silent reading speed of the reading times, in words per minute.
WORDS_PER_MINUTE = 230

_H1, _H2, _ASIDE = marks("h1"), marks("h2"), marks("aside")


def words(html: str) -> int:
    """The number of words in an HTML fragment."""
    return len(plain(html).split())


def _round(value: float) -> int:
    """Round half up, as people expect: 2.5 is 3."""
    return math.floor(value + 0.5)


def part_seconds(count: int) -> int:
    """The reading time of a part: in seconds, rounded to 5, at least 5."""
    return max(5, _round(count / WORDS_PER_MINUTE * 60 / 5) * 5)


def page_minutes(count: int) -> int:
    """The reading time of a page: in minutes, at least 1."""
    return max(1, _round(count / WORDS_PER_MINUTE))


@dataclass(frozen=True)
class Part:
    """One part of a page: the text from a top-level ``## `` heading to the next one."""

    title: str
    body: str
    asides: tuple[str, ...]

    @property
    def words(self) -> int:
        return words(self.title) + words(self.body) + sum(words(aside) for aside in self.asides)


@dataclass(frozen=True)
class Split:
    """The HTML of a page, split by its marks."""

    title: str
    intro: str
    parts: tuple[Part, ...]


def _aside(html: str) -> str:
    return f"<aside>\n{html}</aside>\n"


def split(body: str) -> Split:
    """Split marked HTML into its title, its introduction and its parts."""
    title_match = _H1.search(body)
    title = title_match.group(1) if title_match else ""
    body = _H1.sub("", body, count=1)
    pieces = _H2.split(body)
    # A margin note in the introduction stays where it is.
    intro = _ASIDE.sub(lambda match: _aside(match.group(1)), pieces[0]).strip()
    parts = []
    for heading, text in zip(pieces[1::2], pieces[2::2], strict=True):
        asides = tuple(match.group(1) for match in _ASIDE.finditer(text))
        parts.append(Part(heading, _ASIDE.sub("", text).strip(), asides))
    return Split(title, intro, tuple(parts))


def plain_article(rendered: Rendered) -> str:
    """The ``plain`` layout: the content as it is."""
    body = _H1.sub(lambda match: f"<h1>{match.group(1)}</h1>\n", rendered.body)
    body = _H2.sub(lambda match: f"<h2>{match.group(1)}</h2>\n", body)
    body = _ASIDE.sub(lambda match: _aside(match.group(1)), body)
    return f"<article>\n{body}</article>\n"


@dataclass(frozen=True)
class Context:
    """Where the page is in the site: its ancestors, its position, and its neighbours."""

    crumbs: tuple[str, ...] = ()
    position: tuple[int, int] | None = None
    previous: Node | None = None
    next: Node | None = None


def context(tree: Tree, page: PurePosixPath) -> Context:
    """The context of ``page`` in the navigation tree."""
    at = locate(tree, page)
    if at.section is None or at.subsection is None:
        return Context()
    section = tree.sections[at.section]
    subsection = section.children[at.subsection]
    if subsection.output == page:
        return Context((section.title,))
    crumbs = (section.title, subsection.title)
    if at.item is None:
        return Context(crumbs)
    items = subsection.children
    previous = items[at.item - 1] if at.item > 0 else None
    following = items[at.item + 1] if at.item < len(items) - 1 else None
    return Context(crumbs, (at.item + 1, len(items)), previous, following)


def _time(seconds: int, config: SiteConfig) -> str:
    if seconds < 60:
        return config.label_seconds.format(seconds=seconds)
    return config.label_minutes.format(minutes=_round(seconds / 60))


def _bits(where: Context, rendered: Rendered, keys: tuple[str, ...], total: int, config: SiteConfig) -> str:
    """The line above the title: the path, the position, the values of ``keys``, and the reading time."""
    bits = [escape(crumb) for crumb in (" / ".join(where.crumbs),) if crumb]
    if where.position is not None:
        index, count = where.position
        bits.append(escape(config.label_position.format(index=index, count=count)))
    bits += [escape(rendered.meta[key]) for key in keys if key in rendered.meta]
    bits.append(escape(config.label_reading_time.format(minutes=page_minutes(total))))
    return " · ".join(bits)


def _foot(prefix: str, page: PurePosixPath, where: Context, config: SiteConfig) -> str:
    """The end of a page in a subsection: the previous page and the next page."""
    if not (where.previous or where.next):
        return ""
    html = f'<footer class="{prefix}-foot">\n'
    if where.previous:
        html += (
            f'<a class="{prefix}-prev" rel="prev" href="{href(page, where.previous.output)}">'
            f"{escape(config.label_previous)}: {escape(where.previous.title)}</a>\n"
        )
    if where.next:
        html += (
            f'<a class="{prefix}-next" rel="next" href="{href(page, where.next.output)}">'
            f'<span class="{prefix}-next-label">{escape(config.label_next)}</span>'
            f'<span class="{prefix}-next-title">{escape(where.next.title)}</span></a>\n'
        )
    return html + "</footer>\n"


def essay_article(rendered: Rendered, tree: Tree, config: SiteConfig) -> str:
    """The ``essay`` layout."""
    page = rendered.output
    doc = split(rendered.body)
    where = context(tree, page)
    total = words(doc.intro) + sum(part.words for part in doc.parts)
    all_text = doc.intro + "".join(part.body for part in doc.parts)

    bits = _bits(where, rendered, ("author", "date"), total, config)

    html = '<article class="es">\n<header>\n'
    html += f'<p class="es-meta">{bits}</p>\n'
    html += f'<h1 class="es-title">{doc.title or escape(rendered.title)}</h1>\n</header>\n'

    thesis = rendered.meta.get("thesis")
    if thesis:
        html += (
            '<section class="es-thesis" aria-labelledby="es-short">\n'
            f'<h2 id="es-short">{escape(config.label_short_version)}</h2>\n<p>{escape(thesis)}</p>\n</section>\n'
        )

    if len(doc.parts) > 1:
        html += f'<nav class="es-map" aria-label="{escape(config.label_contents)}">\n'
        for number, part in enumerate(doc.parts, 1):
            html += (
                f'<a href="#es-{number}" style="flex-grow:{max(1, part.words)}">'
                f'<span class="es-map-title">{number} · {escape(plain(part.title))}</span>'
                f'<span class="es-map-time">{escape(_time(part_seconds(part.words), config))}</span></a>\n'
            )
        html += "</nav>\n"
    if re.search(r"<mark\b", all_text):
        html += f'<p class="es-key">{escape(config.label_key)}</p>\n'

    if doc.intro:
        html += f'<div class="es-intro">\n{doc.intro}\n</div>\n'

    for number, part in enumerate(doc.parts, 1):
        html += f'<section class="es-part" id="es-{number}">\n'
        html += f'<span class="es-num" aria-hidden="true">{number}</span>\n'
        html += f'<div class="es-body">\n<h2>{part.title}</h2>\n{part.body}\n</div>\n'
        html += "".join(_aside(aside) for aside in part.asides)
        html += "</section>\n"

    html += _foot("es", page, where, config)
    return html + "</article>\n"


#: The arrow of a link that leaves the site.
ARROW = (
    '<svg class="pj-arrow" viewBox="0 0 14 14" fill="none" stroke="currentColor" stroke-width="1.5" '
    'aria-hidden="true"><path d="M4 10 10 4M5 4h5v5"/></svg>'
)

_EXTERNAL = re.compile(r"(https?:)?//", re.IGNORECASE)


def _link(css_class: str, label: str, url: str) -> str:
    """A link of the closing block. A link that leaves the site gets the arrow."""
    external = bool(_EXTERNAL.match(url))
    arrow = ARROW if external else ""
    return f'<a class="{css_class}" href="{escape(url)}"><span>{escape(label)}</span>{arrow}</a>\n'


def subtitle(title: str) -> tuple[str, str]:
    """The title and the subtitle of a part: ``Title | Subtitle``."""
    head, _, sub = title.partition(" | ")
    return head.strip(), sub.strip()


def project_article(rendered: Rendered, tree: Tree, config: SiteConfig) -> str:
    """The ``project`` layout."""
    page = rendered.output
    meta = rendered.meta
    doc = split(rendered.body)
    where = context(tree, page)
    total = words(doc.intro) + sum(part.words for part in doc.parts)

    html = '<article class="pj">\n<header class="pj-head">\n<div class="pj-head-text">\n'
    html += f'<p class="pj-meta">{_bits(where, rendered, ("kind", "date"), total, config)}</p>\n'
    html += f'<h1 class="pj-title">{doc.title or escape(rendered.title)}</h1>\n'
    if "promise" in meta:
        html += (
            '<section class="pj-promise" aria-labelledby="pj-promise">\n'
            f'<h2 id="pj-promise">{escape(config.label_promise)}</h2>\n<p>{escape(meta["promise"])}</p>\n'
            "</section>\n"
        )
    html += "</div>\n"
    if "image" in meta:
        size = ""
        if rendered.image_size is not None:
            size = f' width="{rendered.image_size[0]}" height="{rendered.image_size[1]}"'
        html += (
            f'<figure class="pj-hero"><img src="{escape(meta["image"])}" alt="{escape(meta["image_alt"])}"{size}'
            ' fetchpriority="high" decoding="async"></figure>\n'
        )
    html += "</header>\n"

    get = len(doc.parts) + 1
    if len(doc.parts) + ("cta_url" in meta) > 1:
        html += f'<nav class="pj-map" aria-label="{escape(config.label_contents)}">\n'
        for number, part in enumerate(doc.parts, 1):
            title, sub = subtitle(part.title)
            sub_html = f'<span class="pj-map-sub">{escape(plain(sub))}</span>' if sub else ""
            html += (
                f'<a href="#pj-{number}"><span class="pj-map-title">{number} · {escape(plain(title))}</span>'
                f"{sub_html}</a>\n"
            )
        if "cta_url" in meta:
            html += (
                f'<a href="#pj-get"><span class="pj-map-title">{get} · {escape(config.label_get)}</span>'
                f'<span class="pj-map-sub">{escape(config.label_get_subtitle)}</span></a>\n'
            )
        html += "</nav>\n"

    if doc.intro:
        html += (
            f'<div class="pj-part">\n<span class="pj-num"></span>\n<div class="pj-body">\n{doc.intro}\n</div>\n</div>\n'
        )

    for number, part in enumerate(doc.parts, 1):
        title, _ = subtitle(part.title)
        html += f'<section class="pj-part" id="pj-{number}">\n'
        html += f'<span class="pj-num" aria-hidden="true">{number}</span>\n'
        html += f'<div class="pj-body">\n<h2>{title}</h2>\n{part.body}\n</div>\n'
        html += "".join(_aside(aside) for aside in part.asides)
        html += "</section>\n"

    if "cta_url" in meta:
        closing = meta.get("closing", config.label_closing)
        html += '<section class="pj-get" id="pj-get" aria-labelledby="pj-get-h">\n'
        html += (
            f'<div class="pj-get-text">\n<h2 id="pj-get-h">{get} · {escape(config.label_get)}</h2>\n'
            f"<p>{escape(closing)}</p>\n</div>\n"
        )
        html += '<div class="pj-get-actions">\n' + _link("pj-cta", meta["cta_label"], meta["cta_url"])
        if "cta_note" in meta:
            html += f'<span class="pj-cta-note">{escape(meta["cta_note"])}</span>\n'
        if "secondary_url" in meta:
            html += _link("pj-second", meta["secondary_label"], meta["secondary_url"])
        html += "</div>\n</section>\n"

    html += _foot("pj", page, where, config)
    return html + "</article>\n"


def layout_of(rendered: Rendered, config: SiteConfig) -> str:
    """The layout of a page: its own, or the layout of the configuration."""
    return rendered.layout or config.layout


def article(rendered: Rendered, tree: Tree, config: SiteConfig) -> str:
    """The ``article`` of a page in its layout."""
    kind = layout_of(rendered, config)
    if kind == "essay":
        return essay_article(rendered, tree, config)
    if kind == "project":
        return project_article(rendered, tree, config)
    return plain_article(rendered)


#: The style of the essay layout. Theme tokens: ``foreground`` is the ink of the text and of the thick
#: rules; ``foreground_muted`` the labels, the reading times and the margin notes; ``surface_variant`` the
#: thin rules; ``surface`` the background of code. ``highlight`` is the point: the block of the thesis and
#: the key sentences, each with the text in ``background``. The two make the same pair of colours as the
#: highlight on the background, thus they have its contrast.
ESSAY_CSS = """\
body{margin:0}
.es{--es-ink:var(--foreground);--es-muted:var(--foreground_muted);--es-rule:var(--surface_variant);\
--es-hi:var(--highlight);--es-on-hi:var(--background);--es-pad-x:clamp(20px,4vw,56px);--es-measure:40rem;\
--es-num:8.25rem;display:flex;flex-direction:column;\
padding:clamp(28px,4vw,56px) var(--es-pad-x) clamp(40px,6vw,72px);color:var(--es-ink);font-family:var(--font)}
.es *,.es *::before,.es *::after{box-sizing:border-box}
.es a{color:inherit}
.es a:focus-visible{outline:2px solid var(--highlight);outline-offset:2px}
.es-meta{margin:0;font-size:.8125rem;font-weight:500;color:var(--es-muted)}
.es-title{margin:clamp(14px,2vw,24px) 0 0;max-width:11em;font-size:clamp(2.75rem,7.4vw,7rem);line-height:.98;\
font-weight:500;letter-spacing:-.035em;text-wrap:balance;overflow-wrap:anywhere}
.es-thesis{display:flex;flex-direction:column;gap:14px;margin-top:clamp(24px,3.4vw,44px);\
padding:clamp(24px,3.4vw,44px) clamp(20px,3vw,40px);background:var(--es-hi);color:var(--es-on-hi)}
.es-thesis h2{margin:0;font-size:.8125rem;font-weight:600}
.es-thesis p{margin:0;max-width:18em;font-size:clamp(1.875rem,4.4vw,3.75rem);line-height:1.02;font-style:italic;\
letter-spacing:-.025em;text-wrap:balance}
.es-map{display:flex;flex-wrap:wrap;gap:0 12px;margin-top:clamp(24px,3.4vw,44px)}
.es-map a{flex-shrink:1;flex-basis:200px;display:flex;flex-direction:column;gap:4px;min-height:44px;\
padding:10px 0 12px;border-top:4px solid var(--es-ink);text-decoration:none}
.es-map a:hover .es-map-title{text-decoration:underline;text-underline-offset:3px}
.es-map-title{font-size:.9375rem;font-weight:600}
.es-map-time{font-size:.8125rem;color:var(--es-muted)}
.es-key{margin:8px 0 0;display:flex;align-items:center;gap:10px;font-size:.8125rem;color:var(--es-muted)}
.es-key::before{content:"";flex:0 0 auto;width:28px;height:14px;background:var(--es-hi)}
.es-intro{max-width:var(--es-measure);margin-top:clamp(28px,4vw,48px);margin-left:calc(var(--es-num) + 48px)}
.es-part{display:flex;flex-wrap:wrap;gap:8px 48px;margin-top:clamp(40px,6vw,80px);scroll-margin-top:16px}
.es-num{flex:0 0 var(--es-num);font-size:4.5rem;line-height:.85;font-weight:500;letter-spacing:-.04em}
.es-body{flex:1 1 27.5rem;min-width:0;max-width:var(--es-measure)}
.es-body>*,.es-intro>*{margin:0 0 14px}
.es-body>:last-child,.es-intro>:last-child{margin-bottom:0}
.es-body h2{font-size:1.375rem;line-height:1.2;font-weight:600;letter-spacing:-.01em}
.es-body p,.es-intro p{font-size:1.25rem;line-height:1.6}
.es mark{background:var(--es-hi);color:var(--es-on-hi);padding:.08em .1em;-webkit-box-decoration-break:clone;\
box-decoration-break:clone}
.es-body>ol,.es-intro>ol{padding:0;list-style:none;counter-reset:es-li;font-size:1.25rem;line-height:1.45;\
border-top:1px solid var(--es-ink);border-bottom:1px solid var(--es-ink)}
.es-body>ol>li,.es-intro>ol>li{counter-increment:es-li;display:flex;gap:18px;padding:12px 0}
.es-body>ol>li+li,.es-intro>ol>li+li{border-top:1px solid var(--es-rule)}
.es-body>ol>li::before,.es-intro>ol>li::before{content:counter(es-li,lower-alpha);flex:0 0 auto;padding-top:4px;\
font-size:.9375rem;font-weight:600}
.es-part>aside{flex:0 1 210px;align-self:flex-end;padding-top:10px;border-top:1px solid var(--es-ink);\
font-size:.8125rem;line-height:1.5;color:var(--es-muted)}
.es-part>aside strong{font-weight:600;color:var(--es-ink)}
.es-part>aside p{margin:0}
.es-foot{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px;\
margin-top:clamp(48px,7vw,96px);padding-top:14px;border-top:4px solid var(--es-ink)}
.es-foot a{display:flex;align-items:baseline;gap:14px;min-height:44px;text-decoration:none}
.es-foot a.es-prev{align-items:center;font-size:.9375rem;font-weight:500;color:var(--es-muted)}
.es-next{margin-left:auto}
.es-next-label{font-size:.9375rem;font-weight:600}
.es-next-title{font-size:clamp(2rem,4.4vw,3.75rem);line-height:1;font-style:italic;letter-spacing:-.025em}
.es-body h3{font-size:1.0625rem;font-weight:600;margin-top:28px}
.es-body ul,.es-intro ul{padding-left:1.1em;font-size:1.25rem;line-height:1.6}
.es-body blockquote{margin-left:0;margin-right:0;padding:12px 0;border-top:1px solid var(--es-rule);\
border-bottom:1px solid var(--es-rule);font-size:1.375rem;line-height:1.4;font-style:italic}
.es-body blockquote p{margin:0;font-size:inherit;line-height:inherit}
.es-body img,.es-body video{display:block;max-width:100%;height:auto}
.es-body figure,.es-intro figure{margin-left:0;margin-right:0}
.es figcaption{margin-top:8px;font-size:.8125rem;color:var(--es-muted)}
.es code{font-family:inherit;font-size:.85em}
.es mark code{background:none}
.es pre code{font-size:inherit}
.es-body pre{overflow-x:auto;padding:14px 16px;background:var(--surface);font-size:.9375rem;line-height:1.5}
.es-body blockquote p+p{margin-top:.6em}
.es-body table{width:100%;font-size:.9375rem;line-height:1.45;border-top:1px solid var(--es-ink);\
border-bottom:1px solid var(--es-ink)}
.es-body th,.es-body td{padding:8px 16px 8px 0;border:0;text-align:left;vertical-align:top}
.es-body th{font-weight:600}
.es-body td{border-top:1px solid var(--es-rule)}
.es-body a,.es-intro a{text-decoration:underline;text-underline-offset:3px}
@media (max-width:719px){
.es-num{flex-basis:100%;font-size:3.5rem}
.es-intro{margin-left:0}
.es-part>aside{flex-basis:100%;align-self:auto}
.es-body table{display:block;overflow-x:auto}
}
@media print{
.es-map,.es-key,.es-foot{display:none}
.es-thesis{background:none;color:var(--es-ink);border:2px solid var(--es-ink)}
}"""


#: The style of the project layout. The tokens have the meanings of the essay layout. The two blocks (the
#: promise and the closing block) have ``foreground`` as their background and ``background`` as their text:
#: the pair of the page, inverted, thus with its contrast. The one main link is in ``highlight``, with its
#: text in ``background``. ``surface`` is behind each image while it loads.
PROJECT_CSS = """\
body{margin:0}
.pj{--pj-ink:var(--foreground);--pj-muted:var(--foreground_muted);--pj-rule:var(--surface_variant);\
--pj-hi:var(--highlight);--pj-on-hi:var(--background);--pj-fill:var(--surface);--pj-pad-x:clamp(20px,4vw,56px);\
--pj-measure:40rem;--pj-wide:56.75rem;--pj-num:8.25rem;display:flex;flex-direction:column;\
padding:clamp(28px,4vw,56px) var(--pj-pad-x) clamp(40px,6vw,72px);color:var(--pj-ink);font-family:var(--font)}
.pj *,.pj *::before,.pj *::after{box-sizing:border-box}
.pj a{color:inherit}
.pj a:focus-visible{outline:2px solid var(--highlight);outline-offset:2px}
.pj img{display:block;max-width:100%;height:auto}
.pj-arrow{flex:0 0 auto;width:14px;height:14px;margin-left:10px}
.pj-head{display:flex;flex-wrap:wrap;align-items:stretch;gap:24px 48px}
.pj-head-text{flex:1 1 460px;min-width:0;display:flex;flex-direction:column;gap:clamp(14px,2vw,24px)}
.pj-meta{margin:0;font-size:.8125rem;font-weight:500;color:var(--pj-muted)}
.pj-title{margin:0;max-width:8em;font-size:clamp(2.75rem,7.4vw,7rem);line-height:.98;font-weight:500;\
letter-spacing:-.035em;text-wrap:balance;overflow-wrap:anywhere}
.pj-hero{flex:1 1 320px;margin:0;min-height:360px;background:var(--pj-fill)}
.pj .pj-hero img{width:100%;height:100%;object-fit:cover}
.pj-promise,.pj-get{background:var(--pj-ink);color:var(--background)}
.pj-promise{margin-top:auto;display:flex;flex-direction:column;gap:14px;\
padding:clamp(24px,3.4vw,44px) clamp(20px,3vw,40px)}
.pj-promise h2,.pj-get h2{margin:0;font-size:.8125rem;font-weight:600}
.pj-promise p,.pj-get-text p{margin:0;max-width:14em;font-size:clamp(1.875rem,4.4vw,3.75rem);line-height:1.02;\
font-style:italic;letter-spacing:-.025em;text-wrap:balance}
.pj-map{display:flex;flex-wrap:wrap;gap:0 12px;margin-top:clamp(24px,3.4vw,44px)}
.pj-map a{flex:1 1 180px;display:flex;flex-direction:column;gap:4px;min-height:44px;padding:10px 0 12px;\
border-top:4px solid var(--pj-ink);text-decoration:none}
.pj-map a:hover .pj-map-title{text-decoration:underline;text-underline-offset:3px}
.pj-map-title{font-size:.9375rem;font-weight:600}
.pj-map-sub{font-size:.8125rem;color:var(--pj-muted)}
.pj-part{display:flex;flex-wrap:wrap;gap:8px 48px;margin-top:clamp(40px,6vw,80px);scroll-margin-top:16px}
.pj-num{flex:0 0 var(--pj-num);font-size:4.5rem;line-height:.85;font-weight:500;letter-spacing:-.04em}
.pj-body{flex:1 1 27.5rem;min-width:0;max-width:var(--pj-wide)}
.pj-body>*{margin:0 0 14px;max-width:var(--pj-measure)}
.pj-body>:last-child{margin-bottom:0}
.pj-body h2{font-size:1.375rem;line-height:1.2;font-weight:600;letter-spacing:-.01em}
.pj-body h3{font-size:1.0625rem;font-weight:600;margin-top:28px}
.pj-body p{font-size:1.25rem;line-height:1.6}
.pj mark{background:var(--pj-hi);color:var(--pj-on-hi);padding:.08em .1em;-webkit-box-decoration-break:clone;\
box-decoration-break:clone}
.pj-body a{text-decoration:underline;text-underline-offset:3px}
.pj-body>ol{padding:0;list-style:none;counter-reset:pj-li;font-size:1.25rem;line-height:1.45;\
border-top:1px solid var(--pj-ink);border-bottom:1px solid var(--pj-ink)}
.pj-body>ol>li{counter-increment:pj-li;display:flex;gap:18px;padding:12px 0}
.pj-body>ol>li+li{border-top:1px solid var(--pj-rule)}
.pj-body>ol>li::before{content:counter(pj-li,lower-alpha);flex:0 0 auto;padding-top:4px;font-size:.9375rem;\
font-weight:600}
.pj-body ul{padding-left:1.1em;font-size:1.25rem;line-height:1.6}
.pj-body>.pj-facts{max-width:var(--pj-wide);margin:6px 0 20px;display:grid;\
grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:12px}
.pj-facts>div{display:flex;flex-direction:column;gap:6px;padding-top:12px;border-top:1px solid var(--pj-ink)}
.pj-facts dd{order:-1;margin:0;font-size:4.5rem;line-height:.9;font-weight:500;letter-spacing:-.04em;\
overflow-wrap:anywhere}
.pj-facts dt{font-size:.9375rem;font-weight:600}
.pj-body>.pj-shots{max-width:var(--pj-wide);margin:6px 0 20px;display:grid;\
grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:12px}
.pj-body>.pj-shots-2{grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
.pj-body>.pj-shots-3,.pj-body>.pj-shots-4{grid-template-columns:repeat(auto-fit,minmax(96px,1fr))}
.pj-shots figure,.pj-body>figure{margin:0;display:flex;flex-direction:column;gap:8px}
.pj-shots img{width:100%;background:var(--pj-fill)}
.pj-shots-2 img{aspect-ratio:4/3;object-fit:cover}
.pj-shots-3 img,.pj-shots-4 img{aspect-ratio:1/1;object-fit:cover}
.pj-body figcaption{padding-top:8px;border-top:1px solid var(--pj-ink);font-size:.8125rem;line-height:1.5;\
color:var(--pj-muted)}
.pj-body figcaption strong{font-weight:600;color:var(--pj-ink)}
.pj-body>.pj-quote{margin:6px 0 20px;display:flex;flex-direction:column;gap:10px;padding:16px 0;\
border-top:1px solid var(--pj-ink);border-bottom:1px solid var(--pj-ink)}
.pj-quote blockquote{margin:0;color:var(--pj-ink);font-size:clamp(1.5rem,2.8vw,2.125rem);line-height:1.2;\
font-style:italic;letter-spacing:-.015em}
.pj-quote blockquote p{margin:0;font-size:inherit;line-height:inherit}
.pj-quote blockquote p+p{margin-top:.4em}
.pj-body>.pj-quote figcaption{padding:0;border:0}
.pj-body>blockquote{margin-left:0;margin-right:0;padding:12px 0;border-top:1px solid var(--pj-rule);\
border-bottom:1px solid var(--pj-rule);font-size:1.375rem;line-height:1.4;font-style:italic}
.pj-body>blockquote p{margin:0;font-size:inherit;line-height:inherit}
.pj code{font-family:inherit;font-size:.85em}
.pj mark code{background:none}
.pj pre code{font-size:inherit}
.pj-body pre{overflow-x:auto;padding:14px 16px;background:var(--surface);font-size:.9375rem;line-height:1.5}
.pj-body table{width:100%;font-size:.9375rem;line-height:1.45;border-top:1px solid var(--pj-ink);\
border-bottom:1px solid var(--pj-ink)}
.pj-body th,.pj-body td{padding:8px 16px 8px 0;border:0;text-align:left;vertical-align:top}
.pj-body th{font-weight:600}
.pj-body td{border-top:1px solid var(--pj-rule)}
.pj-part>aside{flex:0 1 210px;align-self:flex-end;padding-top:10px;border-top:1px solid var(--pj-ink);\
font-size:.8125rem;line-height:1.5;color:var(--pj-muted)}
.pj-part>aside strong{font-weight:600;color:var(--pj-ink)}
.pj-part>aside p{margin:0}
.pj-get{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:28px 48px;\
margin-top:clamp(48px,7vw,96px);scroll-margin-top:16px;padding:clamp(28px,4vw,56px) clamp(20px,3vw,40px)}
.pj-get-text{flex:1 1 420px;min-width:0;display:flex;flex-direction:column;gap:14px}
.pj-get-actions{display:flex;flex-direction:column;align-items:flex-start;gap:10px}
.pj .pj-cta{display:flex;align-items:center;min-height:52px;padding:0 22px;background:var(--pj-hi);\
color:var(--pj-on-hi);font-size:1.0625rem;font-weight:600;text-decoration:none}
.pj-cta:hover{text-decoration:underline;text-underline-offset:3px}
.pj-get a:focus-visible{outline-color:var(--background)}
.pj-cta-note{font-size:.8125rem}
.pj-second{display:flex;align-items:center;min-height:44px;font-size:.9375rem;font-weight:500;\
text-underline-offset:3px}
.pj-foot{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:8px 24px;\
margin-top:clamp(40px,6vw,72px);padding-top:14px;border-top:4px solid var(--pj-ink)}
.pj-foot a{display:flex;align-items:baseline;gap:14px;min-height:44px;text-decoration:none}
.pj-foot a.pj-prev{align-items:center;font-size:.9375rem;font-weight:500;color:var(--pj-muted)}
.pj-next{margin-left:auto}
.pj-next-label{font-size:.9375rem;font-weight:600}
.pj-next-title{font-size:clamp(2rem,4.4vw,3.75rem);line-height:1;font-style:italic;letter-spacing:-.025em}
@media (max-width:719px){
.pj-num{flex-basis:100%;font-size:3.5rem}
.pj-part>aside{flex-basis:100%;align-self:auto}
.pj-hero{min-height:0;aspect-ratio:4/3}
.pj-promise{margin-top:0}
.pj-facts dd{font-size:3.5rem}
.pj-body table{display:block;overflow-x:auto}
}
@media print{
.pj-map,.pj-foot{display:none}
.pj-promise,.pj-get{background:none;color:var(--pj-ink);border:2px solid var(--pj-ink)}
.pj .pj-cta{background:none;color:var(--pj-ink);border:2px solid var(--pj-ink)}
}"""

#: The style of each layout.
STYLESHEETS = {"essay": ESSAY_CSS, "project": PROJECT_CSS, "plain": ""}


def stylesheet(kind: str) -> str:
    """The style of the layout ``kind``."""
    css = STYLESHEETS[kind]
    return css + "\n" if css else ""
