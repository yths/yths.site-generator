# Changelog

This file follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). The project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-23

The first version.

### Added

- The `build` command: a folder of Markdown files becomes a static site with the same structure.
- The `init` command: it asks for each parameter and writes `site.toml` and `content/index.md`. A list
  parameter has no question and gets its proposed value.
- `init --update`: it makes a `site.toml` from a different version of the tool correct for this version.
  It keeps each valid value, asks for each setting that is new or not valid, and removes each setting that
  the version does not have. If `build` stops because of the settings, its last line gives this command.
- `build` keeps the old site until the new site is complete. It writes the new site into a temporary
  folder adjacent to the folder for the site, then replaces the old files. Before, a build that stopped
  while it wrote the files left a folder with one part of a site.
- Each version has a tag, `v` and the version, and a release with the files of the package. The README
  tells how to install one version and how to change a site to a newer version.
- The styles and the scripts of the tool are files in the package that a person can read, in the folder
  `assets`. The tool removes their comments and the spaces without meaning when it makes a page. The names
  in the scripts are words now. Thus a page with the map navigation and the mode button is 0.4 kB larger,
  or 0.1 kB after compression.
- A text in `site.toml` with a line end or a different control character stays valid TOML when `init`
  writes the file.
- A configuration file, `site.toml`, with all parameters and no hidden defaults.
- The colours and the font from a theme: a folder with `config.json` (the font) and `palette.json` (24
  colour tokens for the light mode and for the dark mode).
- Pages with an inline style sheet, no JavaScript and only relative links.
- Checks of the outline and of the links. A build with a problem writes nothing.
- The width and the height of PNG, GIF, JPEG and WebP images.
- The parameters `image_format` and `image_quality`: the site contains each PNG, GIF and JPEG image as a
  WebP file, if that file is smaller and shows the same picture. A PNG or GIF image keeps each pixel. A
  JPEG image gets the quality of `image_quality`. Each link follows the new file name. The `build`
  command tells how many images it converted and how much smaller they are. Pillow is a new dependency.
- The parameter `url`, the address of the site on the web. With it, each page tells its address and its
  preview image to other programs. The site also gets `feed.xml` (an Atom feed of the pages with a date),
  `sitemap.xml` and `404.html`, the page for an address that does not exist. The parameter
  `label_not_found` is its title.
- The parameter `preview_cards`: a preview image for each page, with the title and the thesis on the
  highlight colour. A messenger or a social network shows it with a link to the page.
- The parameter `output`: the folder into which `build` writes the site, relative to `site.toml`, for
  example `docs` for GitHub Pages. Before, the folder was `out` in the current folder unless the option
  `--out` gave a different one. The option `--out` replaces the setting for one build.
- The parameter `github_pages`: the site gets the file `.nojekyll`, and GitHub Pages publishes each file
  as it is. The address in `url` can be a domain of your own without a path. Then the site also gets the
  file `CNAME` with the name of that domain. Thus a build into the folder `docs/` of a repository is a site
  that GitHub Pages can publish.
- The parameter `footer`: a Markdown file with the text at the end of each page, for example the
  contact, the licence and the link to the imprint.
- In each page: the thesis or the promise as its description.
- The icon of the site, in the files that browsers and phones ask for: `favicon.ico`, `icon.svg`,
  `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` and `manifest.webmanifest`. The parameter `icon`
  is a PNG image of your own for the icon. If it is empty, the icon is a square in the highlight colour of
  the theme. A file of the content cannot have one of these names in the top folder.
- The map navigation, the default: a map of the sections and subsections, with the pages of the
  current subsection as a row of ticks. On a phone, the map opens from the current path and the ticks
  become a slider. The parameters `navigation`, `label_browse`, `label_previous` and `label_next` are new.
- The parameter `label_navigation`: the name of the navigation for a screen reader, in the language of the
  content. Before, the name was the English word "Site" in each site.
- The parameter `navigation_sticky`: the map navigation stays at the top of the window while the page
  scrolls. A link to a part of the page stops below the navigation. In a window lower than 560 px and
  without JavaScript, the navigation moves with the page.
- The parameter `navigation_title_case`: each word of the map navigation shows with a capital first
  letter, thus all entries have the same capitalization. The titles in the content do not change, and
  the name of the site stays as you write it.
- The essay layout, the default: the thesis, a map of the parts and numbered parts with margin notes. It
  also has highlighted key sentences, ruled lists and tables, and the previous and the next page. The parameters
  `layout`, `label_short_version`, `label_contents` and `label_position` are new.
- The project layout, for a page that presents a project that is at a different location: the promise adjacent to the
  main image and numbered parts with subtitles. It also has rows of facts, image rows and quotes, and a closing block
  with one main link. A page selects it with `layout: project` in its front matter. The parameters
  `label_promise`, `label_get`, `label_get_subtitle` and `label_closing` are new.
- Front matter with the keys `thesis`, `author` and `date`, and `layout` to select the layout of one page.
- `==text==` for a highlighted sentence, and a top-level `<aside>` block for a margin note.
- An optional mode button that switches between the light mode and the dark mode. The button shows the
  mode that it selects. The browser keeps the selection for all pages. The parameters `mode_toggle`,
  `mode_toggle_label` and `mode_toggle_label_light` are new.

### Changed

- The `date` of the front matter must be year-month-day, for example `2027-03-01`. Before, it was a text
  that the page showed as it was. A date that a program can read is necessary for the feed and the sitemap. The page
  shows the date in a `time` element.
- The map navigation, the essay layout and the project layout use one scale of spaces and rules. The
  navigation and the content start on the same line. The two layouts have the same spaces, the same rules
  and the same caption of a figure (below a rule) for each element that they have in common.
- The map navigation uses approximately half of its height: each row has one height and each text has one
  size, and a section with a long row of subsections gets more of the width. On a touch screen, each row
  stays 44 px high. Each rule of the navigation stays between the edges of the content.
- In the map navigation, a subsection with more than 60 pages shows a row of ticks, as each other
  subsection. Before, it showed a slider. On a phone, each subsection keeps the slider.
- In the map navigation, the site name is on a block of the highlight colour, as the thesis and the
  highlighted sentences of a page. Before, a dot of that colour was before the name.
- In the map navigation, the mode button is in a box and starts with a half disc. Thus it does not
  have the appearance of an entry of the map. On a phone, the current path gets shorter before the site name does.
- The title of a folder without `index.md` is the folder name with a capital first letter. Before, it was
  the folder name as it is, thus the navigation showed `notes` adjacent to `Projects`.
- Below the map navigation, a page with the plain layout starts on the edges of the navigation. The
  navigation has the same position as on each other page.

### Fixed

- `build --force` deletes the files of a folder only if the tool made that folder. Each build writes the
  file `.yths-site-generator` into the folder for the site, and this file is necessary for `--force`. Before,
  `--out` with `--force` deleted each file of each folder, for example a repository.
- Two names of the site cannot be the same without the difference between capital and small letters, for
  example `About.md` and `about.md`. Before, one file replaced the other on a disk that does not see the
  difference.
- A date at the start of a name is one prefix: `2027-03-01-spring.md` becomes `spring.html`. Before, only
  the year was the prefix, and the page was `03-01-spring.html`.
- `build --force` does not delete the sources of the site. Before, it deleted the content folder, the theme
  folder or a font file if that source was in the folder for the site. `build` now stops for such a
  folder. It does the check of the folder before it builds the site.
- `build --force` deletes each file in the folder for the site and keeps the folder. Thus the folder can be
  a link to a different folder.
- A folder with two index pages, for example `index.md` and `00-index.md`, stops the build. Before, the
  site lost one of the two pages without a message.
- A file and a folder that get the same name in the site stop the build with a message. An example is the
  file `notes` and the folder `01-notes/`. Before, the build stopped while it wrote the files.
- A file that is not UTF-8 text gives a message that names the file: a Markdown file, a file of the theme
  or `site.toml`. A byte order mark at the start of such a file is not part of its text.
- `build` gives a message if the folder for the site has the name of a file. It also gives a message if the
  system cannot read or write a file. Before, it stopped with an error of the program. `init` makes the folder of `site.toml`
  if it does not exist.
- An image file that ends in its first bytes has no size in the page. Before, it stopped the build with an
  error of the program.
- The `# ` heading of a page cannot be in a list or a quotation. Before, such a page had two `h1` elements.
- A photograph with a tag that turns it by a quarter has the width and the height that the browser shows.
  Before, the two values were those of the file, thus the page kept a space with the incorrect shape.
- An image at a different address, for example `![](https://example.org/a.png)`, stops the build. Before,
  the page loaded the image from that address, and the README told that no page does this.
- The number of a prefix sets the sequence by its value: `2-` is before `10-`. Before, the sequence was that
  of the text, thus `10-` was before `2-`. A name without a prefix follows in the sequence of the alphabet,
  without a difference between capital and small letters.
- `build` shows each problem of `site.toml` at one time, and each line names the file. Before, it showed
  the first problem only. The message for a `url` or a `language` that is not valid tells the correct form.
- The feed has the address of the feed as its identifier. Before, the feed and the entry of a home page
  with a date had the same identifier.
- A link in the content folder to a folder that contains it stops the build. Before, the site got the same
  pages again and again, as deep as the system permits.
- A margin note and the text at the end of each page cannot contain a footnote. Before, two footnotes in one
  page got the same identifier.
- The character NUL in a Markdown file cannot damage the structure of a page.
- Each system writes the pages with the same line ends.
- In the map navigation, three texts have the muted colour, as the two buttons: the subsections
  where the reader is not, the previous page and the next page. Before, they had the colour of the text.
- Some browsers make each page dark by force. In such a browser that prefers a dark colour scheme, the
  light mode that the visitor selects with the mode button stays light. Before, the browser made it dark again.

[Unreleased]: https://github.com/yths/yths.site-generator/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/yths/yths.site-generator/releases/tag/v0.1.0
