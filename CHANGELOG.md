# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- The `build` command: a folder of Markdown files becomes a static site with the same structure.
- The `init` command: it asks for each parameter and writes `site.toml` and `content/index.md`.
- A configuration file, `site.toml`, with all parameters and no hidden defaults.
- The colours and the font from a theme bundle in the format of yths.dot-files.
- Pages with an inline style sheet, no JavaScript and only relative links.
- Checks of the outline and of the links. A build with a problem writes nothing.
- The width and the height of PNG, GIF, JPEG and WebP images.
- The spanner navigation, the default: a map of the sections and subsections, with the pages of the
  current subsection as a row of ticks. On a phone, the map opens from the current path and the ticks
  become a slider. The parameters `navigation`, `label_browse`, `label_previous` and `label_next` are new.
- The essay layout, the default: the thesis, a map of the parts with reading times, numbered parts with
  margin notes, highlighted key sentences, ruled lists and tables, and the previous and the next page. The parameters `layout`,
  `label_short_version`, `label_contents`, `label_key`, `label_reading_time`, `label_seconds`,
  `label_minutes` and `label_position` are new.
- The project layout, for a page that presents a project that lives elsewhere: the promise beside the
  main image, numbered parts with subtitles, rows of facts, image rows and quotes, and a closing block
  with one main link. A page selects it with `layout: project` in its front matter. The parameters
  `label_promise`, `label_get`, `label_get_subtitle` and `label_closing` are new.
- Front matter with the keys `thesis`, `author` and `date`, and `layout` to select the layout of one page.
- `==text==` for a highlighted sentence, and a top-level `<aside>` block for a margin note.
- An optional mode button that switches between the light mode and the dark mode. The button shows the
  mode that it selects. The browser keeps the choice for all pages. The parameters `mode_toggle`,
  `mode_toggle_label` and `mode_toggle_label_light` are new.

### Changed

- The spanner navigation, the essay layout and the project layout use one scale of spaces and rules. The
  navigation and the content start on the same line. The two layouts have the same spaces, the same rules
  and the same caption of a figure (below a rule) for each element that they have in common.
- The spanner navigation needs about half of its height: each row has one height and each text has one
  size, and a section with a long row of subsections gets more of the width. On a touch screen, each row
  stays 44 px high. Each rule of the navigation stays between the edges of the content.
- Below the spanner navigation, a page with the plain layout starts on the edges of the navigation, and
  the navigation has the same position as on each other page.

### Fixed

- In a browser that makes each page dark by force and that prefers a dark colour scheme, the light mode
  that the visitor selects with the mode button stays light. Before, the browser made it dark again.
