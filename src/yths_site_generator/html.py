"""The frame of each page: the document, the head, the header and the navigation.

Each page is one HTML file with its style sheet inline: the browser gets the
page with one request. Each link of the frame is relative, thus the site operates
from a folder and from each path of a server.

The JavaScript is inline in the page, and it is an addition: without
JavaScript, the page follows the mode of the system, shows no mode button,
and each link of the navigation operates.

The head also tells other programs what the page is: its description (the
thesis or the promise), the icon of the site and, if the site has an address,
the address of the page, its preview image and the feed. The icon is in the
page, thus the browser does not ask for a file.
"""

from collections.abc import Sequence
from html import escape
from pathlib import PurePosixPath
from urllib.parse import quote

from yths_site_generator import card, feed, layout, navigation, scale
from yths_site_generator.config import FontFile, SiteConfig
from yths_site_generator.css import font_url, stylesheet
from yths_site_generator.links import address, root
from yths_site_generator.model import Rendered
from yths_site_generator.theme import Theme

#: The page that a server shows for an address that does not exist. Only a site with an address has it.
NOT_FOUND = PurePosixPath("404.html")

#: The feed of the site, and the folder of the preview images.
FEED = PurePosixPath("feed.xml")
CARDS = PurePosixPath("cards")

#: The style of the text at the end of each page, on a page that has the scale: the text is between the
#: edges of the content, below a rule, small and in the muted colour.
FOOTER_CSS = """\
body>footer{margin:0 var(--pad-x);padding:var(--gap-5) 0 var(--gap-6);\
border-top:var(--line) solid var(--surface_variant);font-size:var(--small);line-height:1.5;\
color:var(--foreground_muted)}
body>footer p{margin:0}
body>footer p+p{margin-top:var(--gap-2)}
"""

#: The key in ``localStorage`` for the mode that the visitor selects.
MODE_KEY = "mode"

#: In the head, before the browser draws the page: apply the stored mode, thus the page does not flash.
MODE_HEAD = (
    f'try{{const m=localStorage.getItem("{MODE_KEY}");'
    'if(m==="light"||m==="dark")document.documentElement.dataset.mode=m}catch{}'
)

#: At the end of the body: show the button and connect it. The button shows the mode that it selects:
#: its text in the page names the dark mode, and its attribute ``data-light`` names the light mode. A
#: selection equal to the system mode removes the stored mode, thus the page follows the system again. The
#: theme colour of the browser follows.
MODE_BODY = (
    '(()=>{const r=document.documentElement,b=document.getElementById("mode-toggle"),'
    'q=matchMedia("(prefers-color-scheme: dark)"),t=[b.textContent,b.dataset.light],'
    'dark=()=>r.dataset.mode?r.dataset.mode==="dark":q.matches,'
    "show=()=>{b.textContent=t[+dark()];"
    'const c=getComputedStyle(r).getPropertyValue("--background").trim();'
    'for(const t of document.querySelectorAll("meta[name=theme-color]"))t.content=c};'
    'b.addEventListener("click",()=>{const m=dark()?"light":"dark";'
    'if((m==="dark")===q.matches)delete r.dataset.mode;else r.dataset.mode=m;'
    f'try{{r.dataset.mode?localStorage.setItem("{MODE_KEY}",m):localStorage.removeItem("{MODE_KEY}")}}catch{{}}'
    'show()});q.addEventListener("change",show);show();b.hidden=false})()'
)

#: The font files that each page preloads: the regular face. The other faces load when a page uses them.
PRELOAD = (400, "normal")


def _toggle(config: SiteConfig) -> str:
    if not config.mode_toggle:
        return ""
    dark, light = escape(config.mode_toggle_label), escape(config.mode_toggle_label_light)
    css_class = ' class="sn-mode"' if config.navigation == "spanner" else ""
    return f'<button type="button" id="mode-toggle"{css_class} data-light="{light}" hidden>{dark}</button>\n'


def _preloads(page: PurePosixPath, fonts: Sequence[FontFile]) -> str:
    return "".join(
        f'<link rel="preload" href="{root(page)}{quote(font_url(font))}" as="font" type="font/woff2" crossorigin>\n'
        for font in fonts
        if (font.weight, font.style) == PRELOAD
    )


def card_path(page: PurePosixPath) -> PurePosixPath:
    """The path of the preview image of ``page`` in the site."""
    return CARDS / page.with_suffix(".png")


def icon(config: SiteConfig, theme: Theme) -> str:
    """The icon of the site as a URL that contains the image: the first letter of the title on the highlight colour.

    The icon follows the mode of the system. The letter has the generic family of the configuration,
    because an icon cannot load the font of the theme.
    """
    light, dark = theme.palette["light"], theme.palette["dark"]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
        f"<style>rect{{fill:{light['highlight']}}}text{{fill:{light['background']}}}"
        f"@media (prefers-color-scheme:dark){{rect{{fill:{dark['highlight']}}}text{{fill:{dark['background']}}}}}"
        '</style><rect width="64" height="64"/>'
        f'<text x="32" y="46" text-anchor="middle" font-family="{config.font_fallback}" font-weight="700" '
        f'font-size="40">{escape(config.title.strip()[:1].upper())}</text></svg>'
    )
    return "data:image/svg+xml," + quote(svg, safe="")


def _property(name: str, content: str) -> str:
    return f'<meta property="{name}" content="{escape(content)}">\n'


def _about(rendered: Rendered, config: SiteConfig, theme: Theme, has_feed: bool) -> str:
    """The lines of the head that tell other programs what the page is."""
    page = rendered.output
    text = feed.summary(rendered)
    html = f'<meta name="description" content="{escape(text)}">\n' if text else ""
    html += f'<link rel="icon" href="{icon(config, theme)}">\n'
    if not config.url:
        return html
    if page == NOT_FOUND:
        # A server shows this page at each address that does not exist: each link starts at the site address.
        return html + f'<base href="{escape(config.url)}">\n<meta name="robots" content="noindex">\n'
    here = address(config.url, page)
    html += f'<link rel="canonical" href="{escape(here)}">\n'
    if has_feed:
        title = escape(config.title)
        html += f'<link rel="alternate" type="application/atom+xml" title="{title}" href="{root(page)}{FEED}">\n'
    html += _property("og:title", rendered.title) + _property("og:site_name", config.title)
    html += _property("og:type", "article" if "date" in rendered.meta else "website") + _property("og:url", here)
    if text:
        html += _property("og:description", text)
    if "date" in rendered.meta:
        html += _property("article:published_time", rendered.meta["date"])
    if config.preview_cards:
        html += _property("og:image", address(config.url, card_path(page)))
        html += _property("og:image:width", str(card.WIDTH)) + _property("og:image:height", str(card.HEIGHT))
        html += _property("og:image:alt", rendered.title)
    kind = "summary_large_image" if config.preview_cards else "summary"
    return html + f'<meta name="twitter:card" content="{kind}">\n'


def _script(*parts: str) -> str:
    code = ";".join(part for part in parts if part)
    return f"<script>{code}</script>\n" if code else ""


def document(
    rendered: Rendered,
    config: SiteConfig,
    theme: Theme,
    tree: navigation.Tree,
    footer: str = "",
    has_feed: bool = False,
) -> str:
    """The complete HTML document of one page.

    ``footer`` is the HTML of the text at the end of the page. ``has_feed`` is true if the site has a feed.
    """
    page = rendered.output
    same = page == tree.home and rendered.title == config.title
    title = config.title if same else f"{rendered.title} – {config.title}"
    light, dark = theme.palette["light"]["background"], theme.palette["dark"]["background"]
    css = stylesheet(theme, config.font_fallback, config.font_files, root(page), config.mode_toggle)
    kind = layout.layout_of(rendered, config)
    frame = navigation.stylesheet(config)
    design = frame + layout.stylesheet(kind, framed=bool(frame))
    css += (scale.CSS if design else "") + design + (FOOTER_CSS if design and footer else "")
    nav_head, nav_body = navigation.scripts(config)
    mode_head, mode_body = (MODE_HEAD, MODE_BODY) if config.mode_toggle else ("", "")
    return (
        "<!doctype html>\n"
        f'<html lang="{escape(config.language)}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        f'<meta name="theme-color" media="(prefers-color-scheme: light)" content="{light}">\n'
        f'<meta name="theme-color" media="(prefers-color-scheme: dark)" content="{dark}">\n'
        f"<title>{escape(title)}</title>\n"
        f"{_about(rendered, config, theme, has_feed)}"
        f"{_script(mode_head, nav_head)}"
        f"{_preloads(page, config.font_files)}"
        f"<style>\n{css}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{navigation.render(page, tree, config, _toggle(config))}"
        "<main>\n"
        f"{layout.article(rendered, tree, config)}"
        "</main>\n"
        f"{f'<footer>\n{footer}</footer>\n' if footer else ''}"
        f"{_script(mode_body, nav_body)}"
        "</body>\n"
        "</html>\n"
    )
