"""The style sheet of the site.

The style sheet sets the theme and nothing more. Each palette token is a
custom property. A rule uses a token only for the meaning that
:mod:`yths_site_generator.vocabulary` gives it:

- ``background`` and ``foreground``: the ground and the text.
- ``highlight``: where the focus is.
- ``neutral``: borders and dividers.
- ``surface``: a wash, here behind code.
- ``foreground_muted``: text that the reader does not read first, here captions and quotations.

The hues, the states and ``foreground_variant`` have no use in a page, thus no
rule uses them. The style sheet sets no width, no spacing and no layout: these are decisions of a design.
"""

from collections.abc import Sequence

from yths_site_generator.config import FontFile
from yths_site_generator.theme import Theme
from yths_site_generator.vocabulary import TOKENS

#: The rules that use the tokens. They are the same for each theme.
BASE = """\
html{color-scheme:light dark;background:var(--background);color:var(--foreground)}
html{font-family:var(--font);font-size:var(--size)}
:focus-visible{outline:2px solid var(--highlight)}
hr{border:0;border-top:1px solid var(--neutral)}
table{border-collapse:collapse}
th,td{border:1px solid var(--neutral)}
code{background:var(--surface)}
pre{background:var(--surface);overflow-x:auto}
pre code{background:none}
blockquote,figcaption{color:var(--foreground_muted)}
a{color:inherit}
img{max-width:100%;height:auto}"""


#: The rules for a mode that the visitor selects. ``color-scheme`` also sets the
#: colours of the controls and of the scroll bars of the browser.
#:
#: Some browsers can make each page dark by force. Such a browser changes the colours of a page that
#: is ``light``, but not of a page that is ``only light``. Thus the light mode that the visitor selects
#: is ``only light``: without it, the button changes the dark mode into a light mode that the browser
#: makes dark again. A browser that does not know ``only`` uses the declaration before it.
MODE_RULES = """\
html[data-mode=light]{color-scheme:light;color-scheme:only light}
html[data-mode=dark]{color-scheme:dark}"""


def _properties(colours: dict[str, str]) -> str:
    return ";".join(f"--{token}:{colours[token]}" for token in TOKENS)


def font_url(font: FontFile) -> str:
    """The path of a font file in the site, relative to the site root."""
    return "fonts/" + font.path.rsplit("/", 1)[-1]


def stylesheet(theme: Theme, fallback: str, fonts: Sequence[FontFile], root: str, toggle: bool) -> str:
    """The style sheet for one page. ``root`` is the relative path from the page to the site root.

    Each page follows the mode of the system. If ``toggle`` is true, the
    attribute ``data-mode`` of the root element (``light`` or ``dark``)
    replaces the mode of the system: the mode button sets it.
    """
    faces = "".join(
        f'@font-face{{font-family:"{theme.family}";src:url("{root}{font_url(font)}") format("woff2");'
        f"font-weight:{font.weight};font-style:{font.style};font-display:swap}}\n"
        for font in fonts
    )
    size = f"{theme.size / 16 * 100:g}%"
    light, dark = _properties(theme.palette["light"]), _properties(theme.palette["dark"])
    if toggle:
        modes = (
            f"@media (prefers-color-scheme:dark){{:root:not([data-mode=light]){{{dark}}}}}\n"
            f":root[data-mode=dark]{{{dark}}}\n"
            f"{MODE_RULES}\n"
        )
    else:
        modes = f"@media (prefers-color-scheme:dark){{:root{{{dark}}}}}\n"
    return f'{faces}:root{{{light};--font:"{theme.family}",{fallback};--size:{size}}}\n{modes}{BASE}\n'
