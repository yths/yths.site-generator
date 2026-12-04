"""The layout of the content of a page.

The HTML of a page has marks for its title, its parts and its margin notes
(:func:`yths_site_generator.markdown.marker`). A layout makes the ``article``
of the page from it.

``plain`` shows the content as it is. Below a navigation with a design, it
starts on the edges of that navigation; its content has no style.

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
The two layouts share one style for all that they have in common, and the
spaces and the rules are those of :mod:`yths_site_generator.scale`.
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
from yths_site_generator.navigation import PHONE_WIDTH, Node, Tree, locate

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


#: The style that the essay layout and the project layout share: the frame of the page, the line above the
#: title, the title, the map of the parts, the parts and their content, the margin notes, and the previous
#: and the next page. ``{p}`` is the prefix of the layout, and ``{b}`` selects the text of a part and of the
#: introduction.
#:
#: Theme tokens: ``foreground`` is the ink of the text and of the rules that start or end something;
#: ``foreground_muted`` the labels, the reading times, the captions and the margin notes;
#: ``surface_variant`` the thin rules between the items of one thing; ``surface`` the background of code.
#: ``highlight`` is the point: the key sentences, with the text in ``background``. The two make the same
#: pair of colours as the highlight on the background, thus they have its contrast.
#:
#: The spaces and the rules are those of :mod:`yths_site_generator.scale`.
SHARED_CSS = """\
body{margin:0}
.{p}{--{p}-ink:var(--foreground);--{p}-muted:var(--foreground_muted);--{p}-rule:var(--surface_variant);\
--{p}-hi:var(--highlight);--{p}-on-hi:var(--background);--{p}-measure:40rem;--{p}-wide:var(--{p}-measure);\
--{p}-num:8.25rem;display:flex;flex-direction:column;padding:var(--gap-block) var(--pad-x) var(--gap-part);\
color:var(--{p}-ink);font-family:var(--font)}
.{p} *,.{p} *::before,.{p} *::after{box-sizing:border-box}
.{p} a{color:inherit}
.{p} a:focus-visible{outline:var(--outline) solid var(--highlight);outline-offset:2px}
.{p}-meta{margin:0;font-size:var(--small);font-weight:500;color:var(--{p}-muted)}
.{p}-title{margin:0;font-size:clamp(2.75rem,7.4vw,7rem);line-height:.98;font-weight:500;letter-spacing:-.035em;\
text-wrap:balance;overflow-wrap:anywhere}
.{p}-map{display:flex;flex-wrap:wrap;gap:0 var(--gap-3);margin-top:var(--gap-block)}
.{p}-map a{flex:1 1 180px;display:flex;flex-direction:column;gap:var(--gap-1);min-height:44px;\
padding:var(--gap-3) 0;border-top:var(--line-thick) solid var(--{p}-ink);text-decoration:none}
.{p}-map a:hover .{p}-map-title{text-decoration:underline;text-underline-offset:3px}
.{p}-map-title{font-size:.9375rem;font-weight:600}
.{p}-map-time,.{p}-map-sub{font-size:var(--small);color:var(--{p}-muted)}
.{p}-intro{max-width:var(--{p}-measure);margin-top:var(--gap-part);margin-left:calc(var(--{p}-num) + var(--gap-6))}
.{p}-part{display:flex;flex-wrap:wrap;gap:var(--gap-2) var(--gap-6);margin-top:var(--gap-part);\
scroll-margin-top:var(--gap-4)}
.{p}-num{flex:0 0 var(--{p}-num);font-size:4.5rem;line-height:.85;font-weight:500;letter-spacing:-.04em}
.{p}-body{flex:1 1 27.5rem;min-width:0;max-width:var(--{p}-wide)}
{b}>*{margin:0 0 var(--gap-4);max-width:var(--{p}-measure)}
{b}>:last-child{margin-bottom:0}
{b} h2{font-size:1.375rem;line-height:1.2;font-weight:600;letter-spacing:-.01em}
{b} h3{margin-top:var(--gap-5);font-size:1.0625rem;font-weight:600}
{b} p{font-size:1.25rem;line-height:1.6}
.{p} mark{background:var(--{p}-hi);color:var(--{p}-on-hi);padding:.08em .1em;-webkit-box-decoration-break:clone;\
box-decoration-break:clone}
{b} a{text-decoration:underline;text-underline-offset:3px}
{b}>ol{padding:0;list-style:none;counter-reset:{p}-li;font-size:1.25rem;line-height:1.45;\
border-top:var(--line) solid var(--{p}-ink);border-bottom:var(--line) solid var(--{p}-ink)}
{b}>ol>li{counter-increment:{p}-li;display:flex;gap:var(--gap-4);padding:var(--gap-3) 0}
{b}>ol>li+li{border-top:var(--line) solid var(--{p}-rule)}
{b}>ol>li::before{content:counter({p}-li,lower-alpha);flex:0 0 auto;padding-top:var(--gap-1);font-size:.9375rem;\
font-weight:600}
{b} ul{padding-left:1.1em;font-size:1.25rem;line-height:1.6}
{b}>blockquote{margin-left:0;margin-right:0;padding:var(--gap-3) 0;border-top:var(--line) solid var(--{p}-rule);\
border-bottom:var(--line) solid var(--{p}-rule);font-size:1.375rem;line-height:1.4;font-style:italic}
{b}>blockquote p{margin:0;font-size:inherit;line-height:inherit}
{b}>blockquote p+p{margin-top:.6em}
{b}>hr{border-top:var(--line) solid var(--{p}-rule)}
{b} img,{b} video{display:block;max-width:100%;height:auto}
{b} figure{margin-left:0;margin-right:0}
{b} figcaption{margin-top:var(--gap-2);padding-top:var(--gap-2);border-top:var(--line) solid var(--{p}-ink);\
font-size:var(--small);line-height:1.5;color:var(--{p}-muted)}
{b} figcaption strong{font-weight:600;color:var(--{p}-ink)}
.{p} code{font-family:inherit;font-size:.85em}
.{p} mark code{background:none}
.{p} pre code{font-size:inherit}
{b} pre{overflow-x:auto;padding:var(--gap-4);background:var(--surface);font-size:.9375rem;line-height:1.5}
{b} table{width:100%;font-size:.9375rem;line-height:1.45;border-top:var(--line) solid var(--{p}-ink);\
border-bottom:var(--line) solid var(--{p}-ink)}
{b} th,{b} td{padding:var(--gap-2) var(--gap-4) var(--gap-2) 0;border:0;text-align:left;vertical-align:top}
{b} th{font-weight:600}
{b} td{border-top:var(--line) solid var(--{p}-rule)}
.{p}-part>aside{flex:0 1 210px;align-self:flex-end;padding-top:var(--gap-2);\
border-top:var(--line) solid var(--{p}-ink);font-size:var(--small);line-height:1.5;color:var(--{p}-muted)}
.{p}-part>aside strong{font-weight:600;color:var(--{p}-ink)}
.{p}-part>aside p{margin:0}
.{p}-foot{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;\
gap:var(--gap-2) var(--gap-5);margin-top:var(--gap-part);padding-top:var(--gap-3);\
border-top:var(--line-thick) solid var(--{p}-ink)}
.{p}-foot a{display:flex;align-items:baseline;gap:var(--gap-4);min-height:44px;text-decoration:none}
.{p}-foot a.{p}-prev{align-items:center;font-size:.9375rem;font-weight:500;color:var(--{p}-muted)}
.{p}-next{margin-left:auto}
.{p}-next-label{font-size:.9375rem;font-weight:600}
.{p}-next-title{font-size:clamp(2rem,4.4vw,3.75rem);line-height:1;font-style:italic;letter-spacing:-.025em}
@media (max-width:{phone}px){
.{p}-num{flex-basis:100%;font-size:3.5rem}
.{p}-intro{margin-left:0}
.{p}-part>aside{flex-basis:100%;align-self:auto}
{b} table{display:block;overflow-x:auto}
}
@media print{
.{p}-map,.{p}-foot{display:none}
}"""

#: The style of the essay layout only. The block of the thesis is in ``highlight``, with its text in
#: ``background``.
ESSAY_CSS = """\
.es-title{margin-top:var(--gap-4);max-width:11em}
.es-thesis{display:flex;flex-direction:column;gap:var(--gap-4);margin-top:var(--gap-block);\
padding:var(--gap-block);background:var(--es-hi);color:var(--es-on-hi)}
.es-thesis h2{margin:0;font-size:var(--small);font-weight:600}
.es-thesis p{margin:0;max-width:18em;font-size:clamp(1.875rem,4.4vw,3.75rem);line-height:1.02;font-style:italic;\
letter-spacing:-.025em;text-wrap:balance}
.es-key{margin:var(--gap-2) 0 0;display:flex;align-items:center;gap:var(--gap-3);font-size:var(--small);\
color:var(--es-muted)}
.es-key::before{content:"";flex:0 0 auto;width:var(--gap-5);height:var(--gap-3);background:var(--es-hi)}
@media print{
.es-key{display:none}
.es-thesis{background:none;color:var(--es-ink);border:var(--outline) solid var(--es-ink)}
}"""


#: The style of the project layout only. The two blocks (the promise and the closing block) have
#: ``foreground`` as their background and ``background`` as their text: the pair of the page, inverted, thus
#: with its contrast. The one main link is in ``highlight``, with its text in ``background``. ``surface`` is
#: behind each image while it loads. A row of facts, a row of images and a quote can be wider than the text.
PROJECT_CSS = """\
.pj{--pj-wide:56.75rem;--pj-fill:var(--surface)}
.pj img{display:block;max-width:100%;height:auto}
.pj-arrow{flex:0 0 auto;width:14px;height:14px;margin-left:var(--gap-2)}
.pj-head{display:flex;flex-wrap:wrap;align-items:stretch;gap:var(--gap-5) var(--gap-6)}
.pj-head-text{flex:1 1 460px;min-width:0;display:flex;flex-direction:column;gap:var(--gap-4)}
.pj-title{max-width:8em}
.pj-hero{flex:1 1 320px;margin:0;min-height:360px;background:var(--pj-fill)}
.pj .pj-hero img{width:100%;height:100%;object-fit:cover}
.pj-promise,.pj-get{padding:var(--gap-block);background:var(--pj-ink);color:var(--background)}
.pj-promise{margin-top:auto;display:flex;flex-direction:column;gap:var(--gap-4)}
.pj-promise h2,.pj-get h2{margin:0;font-size:var(--small);font-weight:600}
.pj-promise p,.pj-get-text p{margin:0;max-width:14em;font-size:clamp(1.875rem,4.4vw,3.75rem);line-height:1.02;\
font-style:italic;letter-spacing:-.025em;text-wrap:balance}
.pj-body>:where(.pj-facts,.pj-shots,.pj-quote){margin:var(--gap-5) 0}
.pj-body>.pj-facts,.pj-body>.pj-shots{max-width:var(--pj-wide);display:grid;\
grid-template-columns:repeat(auto-fit,minmax(min(200px,100%),1fr));gap:var(--gap-3)}
.pj-facts>div{display:flex;flex-direction:column;gap:var(--gap-2);padding-top:var(--gap-3);\
border-top:var(--line) solid var(--pj-ink)}
.pj-facts dd{order:-1;margin:0;font-size:4.5rem;line-height:.9;font-weight:500;letter-spacing:-.04em;\
overflow-wrap:anywhere}
.pj-facts dt{font-size:.9375rem;font-weight:600}
.pj-body>.pj-shots-2{grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))}
.pj-body>.pj-shots-3,.pj-body>.pj-shots-4{grid-template-columns:repeat(auto-fit,minmax(96px,1fr))}
.pj-shots figure{margin:0}
.pj-shots img{width:100%;background:var(--pj-fill)}
.pj-shots-2 img{aspect-ratio:4/3;object-fit:cover}
.pj-shots-3 img,.pj-shots-4 img{aspect-ratio:1/1;object-fit:cover}
.pj-body>.pj-quote{display:flex;flex-direction:column;gap:var(--gap-3);padding:var(--gap-4) 0;\
border-top:var(--line) solid var(--pj-ink);border-bottom:var(--line) solid var(--pj-ink)}
.pj-quote blockquote{margin:0;color:var(--pj-ink);font-size:clamp(1.5rem,2.8vw,2.125rem);line-height:1.2;\
font-style:italic;letter-spacing:-.015em}
.pj-quote blockquote p{margin:0;font-size:inherit;line-height:inherit}
.pj-quote blockquote p+p{margin-top:.4em}
.pj-body>.pj-quote figcaption{margin:0;padding:0;border:0}
.pj-get{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;\
gap:var(--gap-5) var(--gap-6);margin-top:var(--gap-part);scroll-margin-top:var(--gap-4)}
.pj-get-text{flex:1 1 420px;min-width:0;display:flex;flex-direction:column;gap:var(--gap-4)}
.pj-get-actions{display:flex;flex-direction:column;align-items:flex-start;gap:var(--gap-3)}
.pj .pj-cta{display:flex;align-items:center;min-height:var(--gap-6);padding:0 var(--gap-5);background:var(--pj-hi);\
color:var(--pj-on-hi);font-size:1.0625rem;font-weight:600;text-decoration:none}
.pj-cta:hover{text-decoration:underline;text-underline-offset:3px}
.pj-get a:focus-visible{outline-color:var(--background)}
.pj-cta-note{font-size:var(--small)}
.pj-second{display:flex;align-items:center;min-height:44px;font-size:.9375rem;font-weight:500;\
text-underline-offset:3px}
@media (max-width:{phone}px){
.pj-hero{min-height:0;aspect-ratio:4/3}
.pj-promise{margin-top:0}
.pj-facts dd{font-size:3.5rem}
}
@media print{
.pj-promise,.pj-get{background:none;color:var(--pj-ink);border:var(--outline) solid var(--pj-ink)}
.pj .pj-cta{background:none;color:var(--pj-ink);border:var(--outline) solid var(--pj-ink)}
}"""


def _css(prefix: str, own: str) -> str:
    """The style of one layout: the shared style with the prefix of the layout, then its own style."""
    css = SHARED_CSS.replace("{b}", ":is(.{p}-body,.{p}-intro)") + "\n" + own
    return css.replace("{p}", prefix).replace("{phone}", str(PHONE_WIDTH - 1))


#: The frame of the plain layout on a page that has the scale: the content starts on the edges of the
#: navigation, with the spaces of the other layouts above and below it. The content itself has no style.
PLAIN_FRAME_CSS = "main>article{padding:var(--gap-block) var(--pad-x) var(--gap-part)}"

#: The style of each layout.
STYLESHEETS = {"essay": _css("es", ESSAY_CSS), "project": _css("pj", PROJECT_CSS), "plain": ""}


def stylesheet(kind: str, framed: bool = False) -> str:
    """The style of the layout ``kind``.

    ``framed`` is true if the navigation of the page has a design. The plain layout then gets the frame
    of the other layouts. Without it, the plain layout has no style.
    """
    css = STYLESHEETS[kind] or (PLAIN_FRAME_CSS if framed else "")
    return css + "\n" if css else ""
