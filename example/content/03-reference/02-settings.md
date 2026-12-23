---
thesis: Each setting of the site is a decision that the writer makes, and the generator makes none.
---

# Settings

The file `site.toml` in the same folder as `content/` has the settings of this site. The generator has no hidden
defaults: if a setting is missing, the build stops and names it.

## The site

| Setting | This site | Meaning |
|---|---|---|
| `title` | `"Example"` | The name of the site, in the title of each page and in the header. |
| `language` | `"en"` | The language of the content. |
| `url` | `"https://example.org/"` | The address of the site. With it, the site has a feed, a sitemap, a page for an address that does not exist, and the address of each page. |
| `github_pages` | `false` | The site has no files for GitHub Pages. With `true`, it gets `.nojekyll` and, for a domain of your own, `CNAME`. |
| `content` | `"content"` | The folder with the Markdown files. |
| `theme` | `"theme"` | The folder with the colours and the font. |
| `output` | `"out"` | The folder into which the build writes the site. |
| `footer` | `"_footer.md"` | The file with the text at the end of each page. |
| `icon` | `""` | No image: the icon of the site is a square in the highlight colour. |
| `font_fallback` | `"monospace"` | The font family if the reader does not have the theme font. |
| `font_files` | `[]` | The font files that the site brings with it. |
| `image_format` | `"webp"` | Each image is a WebP file, if that file is smaller and shows the same picture. |
| `image_quality` | `90` | The quality of a WebP image that comes from a JPEG image. |
| `preview_cards` | `true` | Each page has a preview image for a messenger or a social network. |

==The theme gives the colours and the font. The settings give all other decisions.==

<aside>**On the web.** The thesis of a page is also its description for a search engine, its summary in the [feed](../feed.xml) and the text of its preview image.</aside>

## The layout

| Setting | This site | Meaning |
|---|---|---|
| `navigation` | `"map"` | The map at the top of each page. |
| `navigation_sticky` | `true` | The map stays at the top of the window while the page scrolls. |
| `navigation_title_case` | `true` | Each word of the map shows with a capital first letter. |
| `layout` | `"essay"` | The layout of each page. |
| `mode_toggle` | `true` | The button for the light and the dark mode. |

<aside>**Plain.** Set `layout = "plain"` and `navigation = "list"` to get pages without the additions of this design.</aside>

## The words

The design writes some words of its own: labels and the position of a page. Each is a setting, thus a site
in a different language can give them in that language.

| Setting | This site |
|---|---|
| `label_navigation` | `"Site"` |
| `label_browse` | `"Browse"` |
| `label_previous` | `"Previous"` |
| `label_next` | `"Next"` |
| `label_short_version` | `"The short version"` |
| `label_contents` | `"On this page"` |
| `label_position` | `"{index} of {count}"` |
| `label_not_found` | `"Page not found"` |
| `mode_toggle_label` | `"Dark mode"` |
| `mode_toggle_label_light` | `"Light mode"` |

A label with a name in braces, such as `{index}`, must contain that name: the generator puts the number
there. ==An incorrect label stops the build, thus the error does not get to the reader.==
