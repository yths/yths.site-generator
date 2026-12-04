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

Each key is optional. The keys above are those of the essay layout. The key `layout` selects the layout
of one page, for example `layout: project`, and the [project layout](#project) has keys of its own. A key
that is not for the layout of the page stops the build. The title is always the `# ` heading.

## Page layout

You select the layout of the pages with the setting `layout`. A page can select another layout with the
key `layout` in its front matter.

The essay layout, the project layout and the spanner navigation use one scale of spaces and rules. Thus
the navigation and the content start on the same line, and an element that two layouts have (a part, a
list, a table, a caption, a margin note) has the same spaces and the same rules in each of them.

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
- An ordered list is a ruled list with letters. A table has rules between its rows. The caption of a
  figure is below a rule.
- A page in a subsection ends with the previous page and the next page.

Write one highlighted sentence for each part: a reader can read only the thesis and the highlighted
sentences, and still get the argument. A page without a thesis and without highlights also works.

On a screen narrower than 720 px, the numbers move above their headings, the margin notes move below their
parts, the map of the parts stacks, and a wide table scrolls sideways. On paper, the map and the next page are not printed, and the
thesis has an outline.

The essay layout uses the words of the settings `label_short_version`, `label_contents`, `label_key`,
`label_reading_time`, `label_seconds`, `label_minutes` and `label_position`. Write them in the language
of the content. The reading time is for 230 words per minute.

### project

For a page that presents a project that lives somewhere else: code, a product, an object. The essay
explains an idea; the project page persuades the reader in four steps (the problem, the idea, the proof)
and then sends them to the project with one main link.

```markdown
---
layout: project
promise: Show the whole site, quietly, on every page.
kind: Case study
date: 12 March 2027
image: /images/hero.jpg
image_alt: The menu on a phone
cta_label: Get the code
cta_url: https://example.org/project
cta_note: Opens example.org/project
secondary_label: Try the demo
secondary_url: https://example.org/demo
closing: The project itself lives outside this site.
---

# Spanner: a menu that hides nothing

## The problem | Why it exists

A paragraph with ==the point of this part==.

## The proof | What can be checked

- **0** dependencies
- **3** levels

> A sentence from someone who used it.
>
> — Name, role

![Before. The old menu](/images/before.png)
![After. The new menu](/images/after.png)
```

| Key | Effect |
|---|---|
| `promise` | The project in one sentence, in a block of the text colour under the title. |
| `kind` | The kind of page, for example `Case study`, in the line above the title. |
| `date` | The date as you write it, in the line above the title. |
| `image`, `image_alt` | The main image and its alternative text. It stands beside the title, cropped to its height. |
| `cta_label`, `cta_url` | The one main link: a button in the highlight colour, in a closing block at the end of the page. |
| `cta_note` | A note under the button that says where it goes. |
| `secondary_label`, `secondary_url` | A second, quieter link under the button. |
| `closing` | The sentence of the closing block. Without it, the page uses the setting `label_closing`. |

Each key is optional, but some need others: `image` and `image_alt` go together, as do `cta_label` and
`cta_url`. `cta_note`, `secondary_url` and `closing` need `cta_url`. A link can be a path in the content
folder (the build checks it), an `http`, `https` or `mailto` URL. A link that leaves the site gets an
arrow.

In the body of a project page:

| Markdown | Effect |
|---|---|
| `## Title \| Subtitle` | A numbered part. The map of the parts shows the subtitle. |
| A list where each item starts with bold text | A row of facts: the bold text as a large figure, the rest as its label. |
| Two or more images in one paragraph, one on each line | An image row: two side by side at 4:3, three or four as squares. The alternative text of each image is its caption, and a first sentence such as `Before.` is bold. |
| A quotation whose last paragraph starts with `—` | A quotation with that paragraph as its attribution. |

The rest is as in the essay layout: highlighted sentences, margin notes, ruled lists, and the previous
page and the next page. The map of the parts gives equal space to each part, and its last entry leads to
the closing block. On a screen narrower than 720 px, the main image moves under the promise, and the facts
and the image pairs stack. On paper, the two blocks have an outline.

The project layout uses the words of the settings `label_promise`, `label_get`, `label_get_subtitle`,
`label_closing`, `label_contents`, `label_reading_time` and `label_position`.

### plain

The content as it is, without the additions of the essay layout. Below the spanner navigation, the content
starts on the edges of the navigation, with the space of the other layouts above and below it. With the
list navigation, the page has no spaces of its own.

## Navigation

The header of each page has the navigation of the site. You select it with the setting `navigation`.

### spanner

The default. It shows the map of the whole site, the same on each page:

- The site name is on a rule that spans all sections. Each section is on a rule that spans its
  subsections. The rule of the current section is dark, and the current subsection is underlined.
- A section with a long row of subsections gets more of the width, thus the row does not break while
  there is space.
- Each row has one height and each text has one size. On a touch screen, each row is 44 px high.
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
The button shows the mode that it selects: `mode_toggle_label` while the page shows the light mode, and
`mode_toggle_label_light` while the page shows the dark mode. The browser keeps the choice for all pages of
the site. To follow the system again, select the mode of the system. Without JavaScript, the button does
not show.

Some browsers can make each page dark by force. If such a browser tells the page that it prefers a dark
colour scheme, the site shows its own dark mode, and the light mode that the visitor selects with the
button stays light. If the browser tells the page that it prefers a light colour scheme, the browser
changes the colours of the light mode, and a page cannot prevent that. The light mode and the dark mode
then look almost the same. Set the browser to prefer a dark colour scheme.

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
| `highlight` | The focus outline, the current location in the navigation, the thesis block, the highlighted sentences and the main link of a project page. Text on the highlight colour has the `background` colour. |
| `foreground` on `background` | The promise and the closing block of a project page: the colours of the page, inverted. |
| `neutral` | Borders and dividers, and a step in the navigation that is not available. |
| `surface`, `surface_variant` | The background of code and of an image that loads, and the thin rules of the navigation and of the layouts. |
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
| `layout` | `"essay"` | The page layout: `essay`, `project` or `plain`. A page can select another one. |
| `label_short_version` | `"The short version"` | The heading of the thesis. |
| `label_contents` | `"On this page"` | The name of the map of the parts, for screen readers. |
| `label_key` | `"Highlighted sentences carry the argument. Read only those for the short version."` | The explanation of the highlighted sentences. |
| `label_reading_time` | `"{minutes} min read"` | The reading time of a page. It must contain `{minutes}`. |
| `label_seconds` | `"{seconds} sec"` | The reading time of a short part. It must contain `{seconds}`. |
| `label_minutes` | `"{minutes} min"` | The reading time of a long part. It must contain `{minutes}`. |
| `label_position` | `"{index} of {count}"` | The position of a page in its subsection. It must contain `{index}` and `{count}`. |
| `label_promise` | `"The promise"` | The heading of the promise of a project page. |
| `label_get` | `"Get it"` | The heading of the closing block of a project page. |
| `label_get_subtitle` | `"Where it lives"` | The subtitle of the closing block in the map of the parts. |
| `label_closing` | `"The project itself lives outside this site."` | The sentence of the closing block, if the page has no `closing`. |
| `mode_toggle` | `true` | Show the mode button. |
| `mode_toggle_label` | `"Dark mode"` | The text of the mode button while the page shows the light mode. |
| `mode_toggle_label_light` | `"Light mode"` | The text of the mode button while the page shows the dark mode. |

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
| `the front matter key '...' is not known` | Use only the keys of the layout. Write the title as the `# ` heading. |
| `the front matter key '...' is not for the ... layout` | Use the keys of the layout of the page, or select another layout with `layout`. |
| `the front matter key '...' needs '...'` | Add the named key, for example `image_alt` for `image`. |
| `a margin note (<aside>) cannot contain a heading` | Remove the heading from the margin note. |
| `... is not empty. Use --force to replace it.` | Use `--force`, or another `--out` folder. |

## License

MIT. See [LICENSE](LICENSE).
