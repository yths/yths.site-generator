---
thesis: The theme gives each colour and the font. The design only gives each one its place.
---

# About this site

The colours and the font come from `theme/`, a folder with two files. Each page follows
the light or the dark mode of the system, and the reader can select the mode with the button in the
header.

## The font

`theme/config.json` gives the font family and its size. This site uses a monospace family at size 12.
The size is relative to the browser default of 16, thus the font setting of the reader continues to
change it.

==Each page uses one font, and shows its structure with size, weight and italics.== If the reader does
not have the family, the browser uses the fallback of the settings.

## The colours

`theme/palette.json` gives 24 colours for the light mode and 24 for the dark mode. The design uses seven of
them:

| Token | Use |
|---|---|
| `background` | The page, and the text on the highlight colour. |
| `foreground` | The text, and the heavy rules. |
| `foreground_muted` | Labels, captions and margin notes. |
| `highlight` | The thesis, the key sentences, the site name and the current place in the map. |
| `neutral` | The borders of a table, and a step of the map that has no page. |
| `surface` | Code, and the thin rules of the map. |
| `surface_variant` | The thin rules between the entries of a list. |

<aside>**Try it.** Switch the mode with the button in the header. Each colour on this page changes, and nothing moves.</aside>

## On paper

On paper, the page does not show the map of the parts and the link to the next page, because a reader
cannot follow them. The thesis has an outline, not a coloured block. This uses less ink.
