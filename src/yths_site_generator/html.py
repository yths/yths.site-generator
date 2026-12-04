"""The frame of each page: the document, the head, the header and the navigation.

Each page is one HTML file with its style sheet inline: the browser needs one
request for the page. Each link of the frame is relative, so the site works
from a folder and from each path of a server.

The JavaScript is inline in the page, and it is an addition: without
JavaScript, the page follows the mode of the system, shows no mode button,
and each link of the navigation works.
"""

from collections.abc import Sequence
from html import escape
from pathlib import PurePosixPath
from urllib.parse import quote

from yths_site_generator import layout, navigation, scale
from yths_site_generator.config import FontFile, SiteConfig
from yths_site_generator.css import font_url, stylesheet
from yths_site_generator.links import root
from yths_site_generator.model import Rendered
from yths_site_generator.theme import Theme

#: The key in ``localStorage`` for the mode that the visitor selects.
MODE_KEY = "mode"

#: In the head, before the browser draws the page: apply the stored mode, so the page does not flash.
MODE_HEAD = (
    f'try{{const m=localStorage.getItem("{MODE_KEY}");'
    'if(m==="light"||m==="dark")document.documentElement.dataset.mode=m}catch{}'
)

#: At the end of the body: show the button and connect it. The button shows the mode that it selects:
#: its text in the page names the dark mode, and its attribute ``data-light`` names the light mode. A
#: choice equal to the system mode removes the stored mode, thus the page follows the system again. The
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


def _script(*parts: str) -> str:
    code = ";".join(part for part in parts if part)
    return f"<script>{code}</script>\n" if code else ""


def document(rendered: Rendered, config: SiteConfig, theme: Theme, tree: navigation.Tree) -> str:
    """The complete HTML document of one page."""
    page = rendered.output
    same = page == tree.home and rendered.title == config.title
    title = config.title if same else f"{rendered.title} – {config.title}"
    light, dark = theme.palette["light"]["background"], theme.palette["dark"]["background"]
    css = stylesheet(theme, config.font_fallback, config.font_files, root(page), config.mode_toggle)
    kind = layout.layout_of(rendered, config)
    frame = navigation.stylesheet(config)
    design = frame + layout.stylesheet(kind, framed=bool(frame))
    css += (scale.CSS if design else "") + design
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
        f"{_script(mode_head, nav_head)}"
        f"{_preloads(page, config.font_files)}"
        f"<style>\n{css}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{navigation.render(page, tree, config, _toggle(config))}"
        "<main>\n"
        f"{layout.article(rendered, tree, config)}"
        "</main>\n"
        f"{_script(mode_body, nav_body)}"
        "</body>\n"
        "</html>\n"
    )
