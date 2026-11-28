# yths-site-generator

yths-site-generator makes a static website from a folder of Markdown files. The folder structure is the
structure of the site.

- Each page is one HTML file with its style inside. A browser needs one request for a page.
- No page loads a file from another location. Each link is relative, thus the site works from a folder
  on a disk and from each path of a server.
- The colours and the font come from a theme in the format of
  [yths.dot-files](https://github.com/yths/yths.dot-files). Each page follows the light or the dark mode
  of the system of the visitor.
- Each page works without JavaScript. With JavaScript, the visitor can select the mode, and the navigation
  is more compact on a phone.

## Install

yths-site-generator needs Python 3.14 and [uv](https://docs.astral.sh/uv/).

```bash
uv tool install git+https://github.com/yths/yths.site-generator.git
```

## Make a site

```bash
mkdir my-site && cd my-site
yths-site-generator init                 # Ask for each setting, write site.toml and content/index.md
yths-site-generator build                # Build the site and write it to out/
python -m http.server -d out             # Show the site on http://localhost:8000
```

Put a theme in `theme/` before you build (see [Theme](#theme)). To publish the site, copy the contents of
`out/` to a web server.

`build` does not replace a folder that is not empty. To build again into the same folder, use
`yths-site-generator build --force`. To use other paths, use `--config path/to/site.toml` and
`--out path/to/folder`.

## Write the content

```
my-site/
  site.toml                 the settings
  theme/                    the colours and the font
  content/
    index.md                -> index.html          the home page
    01-about.md             -> about.html          a section without subsections
    02-guide/               -> guide/              a section
      index.md              -> guide/index.html
      01-install.md         -> guide/install.html  a subsection
      02-topics/            -> guide/topics/       a subsection with pages
        01-colours.md       -> guide/topics/colours.html
        02-fonts.md         -> guide/topics/fonts.html
    images/photo.png        -> images/photo.png
```

| Rule | Effect |
|---|---|
| A `.md` file is a page. | `name.md` becomes `name.html`. `index.md` becomes `index.html`. |
| The `# ` heading is the title of the page. | Each page has exactly one `# ` heading, and it is the first heading. Do not skip a level: `###` cannot follow `#`. |
| A folder with a `.md` file is a section. | If the folder has no `index.md`, the site gets a page with a list of the pages in the folder. Its title is the folder name. |
| A number prefix such as `01-` sets the sequence. | The prefix is removed from the names of pages and folders. Without a prefix, the sequence is alphabetical. |
| A name that starts with `.` or `_` is not in the site. | Use `_draft.md` for a page that is not ready. |
| Each other file is copied as it is. | Images, downloads and other files keep their names. |

### Links and images

Write each link to the Markdown file or to the folder. The link then also works when you read the files
in an editor or on a code hosting site:

```markdown
[Install](02-guide/01-install.md)
[Colours](02-guide/02-topics/01-colours.md)
[The guide](02-guide/)
[Home](/index.md)                       <!-- a link that starts with / starts at content/ -->
```

A link to a page, a folder or a file that does not exist stops the build.

An image alone in a paragraph, with a title, becomes a figure with a caption:

```markdown
![A grey square](images/square.png "The caption of the figure")
```

Each image gets its width and height (PNG, GIF, JPEG and WebP), thus the page does not move while it
loads.

### Markdown

The Markdown is CommonMark with tables, strikethrough, footnotes and automatic links, and these additions:

| Markdown | Effect |
|---|---|
| `==text==` | A highlighted key sentence. |
| `<aside>A note.</aside>` | A margin note. Write it as a block of its own, without blank lines in it. Its content is Markdown, for example `<aside>**Term.** A short note.</aside>`. |

Other HTML in the Markdown shows as text.

### Front matter

A page can start with front matter. Each line is `key: value`:

```markdown
---
thesis: If the structure is visible, the interface can be quiet.
author: A. Writer
date: 12 March 2027
---

# A rule is the smallest map
```

| Key | Effect |
|---|---|
| `thesis` | The page in one sentence. The essay layout shows it in a block under the title. |
| `author` | The author, in the line above the title. |
| `date` | The date as you write it, in the line above the title. |

Each key is optional. Other keys stop the build. The title is always the `# ` heading.

## Page layout

You select the layout of the pages with the setting `layout`.

### essay

The default. It gives each page three reading speeds: the thesis, the highlighted sentences, and the full
text.

- Above the title: the section and the subsection, the position of the page in its subsection (for example
  `3 of 5`), the author, the date and the reading time.
- Under the title: the thesis from the front matter, in a block of the highlight colour.
- Each `## ` heading starts a numbered part. If a page has two or more parts, a map of the parts follows
  the thesis. Each entry shows the reading time of its part, and its width follows the length of the part.
- The text before the first `## ` heading is an introduction without a number.
- A margin note shows beside the end of its part.
- An ordered list is a ruled list with letters.
- A page in a subsection ends with the previous page and the next page.

Write one highlighted sentence for each part: a reader can read only the thesis and the highlighted
sentences, and still get the argument. A page without a thesis and without highlights also works.

On a screen narrower than 720 px, the numbers move above their headings, the margin notes move below their
parts, and the map of the parts stacks. On paper, the map and the next page are not printed, and the
thesis has an outline.

The essay layout uses the words of the settings `label_short_version`, `label_contents`, `label_key`,
`label_reading_time`, `label_seconds`, `label_minutes` and `label_position`. Write them in the language
of the content. The reading time is for 230 words per minute.

### plain

The content as it is, without the additions of the essay layout.

## Navigation

The header of each page has the navigation of the site. You select it with the setting `navigation`.

### spanner

The default. It shows the map of the whole site, the same on each page:

- The site name is on a rule that spans all sections. Each section is on a rule that spans its
  subsections. The rule of the current section is dark, and the current subsection is underlined.
- The pages of the current subsection are a row of ticks, with the previous page and the next page. The
  tick of the current page is a dot. With more than 60 pages, a slider replaces the ticks.
- On a screen narrower than 720 px, the header shows the site name and the current path. Touch the path to
  open the map. The ticks become a slider: move it to see the page titles, and release it to open the page.

The map has three levels: sections, subsections, and the pages of a subsection. Make a top-level page or
folder for a section, a page or folder in a section for a subsection, and a page in a subsection for each
page of the row. A page in a deeper folder is a page of the site, but it is not in the map. Its nearest
subsection shows as the current one.

The navigation uses the words of the settings `label_browse`, `label_previous` and `label_next`. Write
them in the language of the content.

Without JavaScript, the map and the ticks stay visible on each screen.

### list

A plain list of the sections, after the site name.

## Mode button

With `mode_toggle = true`, the header has a button that switches between the light mode and the dark mode.
The button is pressed when the page shows the dark mode. The browser keeps the choice for all pages of the
site. To follow the system again, select the mode of the system. Without JavaScript, the button does not
show.

## Theme

The theme is a folder with two files in the format of yths.dot-files.
[chromalytica](https://github.com/yths/chromalytica) makes the palette.

`config.json` sets the font. Other keys in the file have no effect:

```json
{ "font": { "family": "Atkinson Mono NF", "size": 12 } }
```

`palette.json` sets the colours. It has a light mode and a dark mode, each with exactly these 24 tokens:
`background`, `foreground`, `highlight`, `success`, `failure`, `notification`, `red`, `green`, `blue`,
`cyan`, `magenta`, `yellow`, `warning`, `red_variant`, `green_variant`, `blue_variant`, `cyan_variant`,
`magenta_variant`, `yellow_variant`, `neutral`, `foreground_variant`, `surface`, `surface_variant`,
`foreground_muted`. Each colour is `#rrggbb`.

```json
{ "light": { "background": "#fffaf9", "foreground": "#535151", ... },
  "dark":  { "background": "#141313", "foreground": "#d5d1d0", ... } }
```

How the site uses the theme:

| Theme value | Use |
|---|---|
| `background`, `foreground` | The page and its text. |
| `foreground_muted` | Quotations, captions, labels, reading times, margin notes, and the inactive entries of the navigation. |
| `highlight` | The focus outline, the current location in the navigation, the thesis block and the highlighted sentences. Text on the highlight colour has the `background` colour. |
| `neutral` | Borders and dividers, and a step in the navigation that is not available. |
| `surface`, `surface_variant` | The background of code, and the thin rules of the navigation and of the essay layout. |
| `font.family` | The font of each page. |
| `font.size` | The text size, relative to the browser default of 16. A size of 14 is 87.5 %. Thus the font setting of the visitor still changes the size. |

Each token is also a CSS custom property, for example `var(--foreground)`.

### Font files

Without font files, the browser uses `font.family` only if the visitor has it installed. Otherwise it uses
the family of the setting `font_fallback`. To put the font into the site, add its WOFF2 files:

```toml
font_files = [
    { path = "fonts/MyFont-Regular.woff2", weight = 400, style = "normal" },
    { path = "fonts/MyFont-Bold.woff2", weight = 700, style = "normal" },
]
```

The site gets the files in `fonts/`. Each page loads the regular face (weight 400, style normal) first.

## Settings

`site.toml` contains all settings. `init` writes a comment that explains each setting. Each setting is
necessary: if one is missing, `build` stops and names it.

| Setting | Proposed | Meaning |
|---|---|---|
| `title` | the name of the folder | The name of the site, in the title and the header of each page. |
| `language` | `"en"` | The language of the content, as a BCP 47 tag, for example `"en"` or `"de-CH"`. |
| `content` | `"content"` | The folder with the Markdown files, relative to `site.toml`. |
| `theme` | `"theme"` | The folder of the theme, relative to `site.toml`. |
| `font_fallback` | `"sans-serif"` | The family if the browser does not have the theme font: `serif`, `sans-serif`, `monospace`, `system-ui`, `ui-serif`, `ui-sans-serif` or `ui-monospace`. |
| `font_files` | `[]` | The WOFF2 files of the theme font. |
| `navigation` | `"spanner"` | The navigation: `spanner` or `list`. |
| `label_browse` | `"Browse"` | The text of the map button on a phone, on a page that is not in a section. |
| `label_previous` | `"Previous"` | The word for the previous page. |
| `label_next` | `"Next"` | The word for the next page. |
| `layout` | `"essay"` | The page layout: `essay` or `plain`. |
| `label_short_version` | `"The short version"` | The heading of the thesis. |
| `label_contents` | `"On this page"` | The name of the map of the parts, for screen readers. |
| `label_key` | `"Highlighted sentences carry the argument. Read only those for the short version."` | The explanation of the highlighted sentences. |
| `label_reading_time` | `"{minutes} min read"` | The reading time of a page. It must contain `{minutes}`. |
| `label_seconds` | `"{seconds} sec"` | The reading time of a short part. It must contain `{seconds}`. |
| `label_minutes` | `"{minutes} min"` | The reading time of a long part. It must contain `{minutes}`. |
| `label_position` | `"{index} of {count}"` | The position of a page in its subsection. It must contain `{index}` and `{count}`. |
| `mode_toggle` | `true` | Show the mode button. |
| `mode_toggle_label` | `"Dark mode"` | The text of the mode button. |

## If a build stops

yths-site-generator does not write a site with a problem. It gives each problem with its file, and it
writes nothing. Correct the problems and build again.

| Message | Correction |
|---|---|
| `the page must have exactly one '# ' heading` | Give the page one `# ` heading. Make the other headings `##` or lower. |
| `the first heading must be the '# ' heading` | Move the `# ` heading to the start of the page. |
| `... follows a heading of level 1. Do not skip a level.` | Use the next level: `##` after `#`, `###` after `##`. |
| `the link '...' has no target in the content folder` | Correct the path of the link or of the image, or add the file. |
| `the site has ... already from ...` | Two files get the same name, for example `01-a.md` and `a.md`. Rename one. |
| `... does not set: ...` | Add the named setting or palette token. |
| `the front matter key '...' is not known` | Use only `thesis`, `author` and `date`. Write the title as the `# ` heading. |
| `a margin note (<aside>) cannot contain a heading` | Remove the heading from the margin note. |
| `... is not empty. Use --force to replace it.` | Use `--force`, or another `--out` folder. |

## License

MIT. See [LICENSE](LICENSE).
