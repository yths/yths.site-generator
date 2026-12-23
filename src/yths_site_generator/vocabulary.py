"""The token names of a theme palette, and the meaning of each.

A palette gives a colour to each token, one time for the light mode and one
time for the dark mode. A token has a meaning, not a colour: a style uses a
token only for that meaning, thus each theme gives a correct page.

==================================  ==========================================
Token                               Meaning
==================================  ==========================================
``background``                      The ground of the page.
``foreground``                      The text.
``foreground_variant``              Text with more weight than ``foreground``.
``foreground_muted``                Text that the reader does not read first.
``highlight``                       Where the focus is.
``neutral``                         Borders and dividers.
``surface``                         A wash behind a part of the page.
``surface_variant``                 A second wash, with more weight.
``success``, ``failure``,           The state of a thing.
``warning``, ``notification``
``red`` to ``yellow``               The six hues.
``red_variant`` to                  A second step of each hue.
``yellow_variant``
==================================  ==========================================

The states, the hues and ``foreground_variant`` have no use in a page at this
time, thus no style uses them. A palette must have them all the same: the
format is one fixed set of names.
"""

#: The tokens, in the sequence in which a palette file has them.
TOKENS = (
    "background",
    "foreground",
    "highlight",
    "success",
    "failure",
    "notification",
    "red",
    "green",
    "blue",
    "cyan",
    "magenta",
    "yellow",
    "warning",
    "red_variant",
    "green_variant",
    "blue_variant",
    "cyan_variant",
    "magenta_variant",
    "yellow_variant",
    "neutral",
    "foreground_variant",
    "surface",
    "surface_variant",
    "foreground_muted",
)

#: The two modes of a palette.
MODES = ("light", "dark")
