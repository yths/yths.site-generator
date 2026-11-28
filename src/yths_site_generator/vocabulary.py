"""The token names of a theme palette.

The names are the palette keys of yths.dot-files. Only the names, their
sequence and the file format come from that repository. No colour value does.
That repository has the same tuple in ``helper/palette_tokens.py`` and the
meaning of each name in ``docs/palette-semantics.md``.
"""

#: The tokens of yths.dot-files, in the sequence in which that repository writes them.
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
