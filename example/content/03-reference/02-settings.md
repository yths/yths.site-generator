---
thesis: Each setting of the site is a decision that the writer makes, and the generator makes none.
---

# Settings

The file `site.toml` next to `content/` holds the settings of this site. The generator has no hidden
defaults: if a setting is missing, the build stops and names it.

## The site

| Setting | This site | Meaning |
|---|---|---|
| `title` | `"Example"` | The name of the site, in the title of each page and in the header. |
| `language` | `"en"` | The language of the content. |
| `content` | `"content"` | The folder with the Markdown files. |
| `theme` | `"theme"` | The folder with the colours and the font. |
| `font_fallback` | `"monospace"` | The font family if the reader does not have the theme font. |
| `font_files` | `[]` | The font files that the site brings with it. |
| `image_format` | `"webp"` | Each image is a WebP file, if that file is smaller and shows the same picture. |
| `image_quality` | `90` | The quality of a WebP image that comes from a JPEG image. |

==The theme gives the colours and the font; the settings give everything else.==

## The layout

| Setting | This site | Meaning |
|---|---|---|
| `navigation` | `"spanner"` | The map at the top of each page. |
| `navigation_sticky` | `true` | The map stays at the top of the window while the page scrolls. |
| `navigation_title_case` | `true` | Each word of the map shows with a capital first letter. |
| `layout` | `"essay"` | The layout of each page. |
| `mode_toggle` | `true` | The button for the light and the dark mode. |

<aside>**Plain.** Set `layout = "plain"` and `navigation = "list"` to get pages without the additions of this design.</aside>

## The words

The design writes some words of its own: labels and the position of a page. Each is a setting, so a site
in another language can give them in that language.

| Setting | This site |
|---|---|
| `label_browse` | `"Browse"` |
| `label_previous` | `"Previous"` |
| `label_next` | `"Next"` |
| `label_short_version` | `"The short version"` |
| `label_contents` | `"On this page"` |
| `label_position` | `"{index} of {count}"` |
| `mode_toggle_label` | `"Dark mode"` |
| `mode_toggle_label_light` | `"Light mode"` |

A label with a name in braces, such as `{index}`, must contain that name: the generator puts the number
there. ==A wrong label stops the build, so a typo never reaches the reader.==
