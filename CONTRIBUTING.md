# Contributing

## Checks

Run these commands before each commit. The CI runs the same commands.

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

The CI runs the tests on Linux, macOS and Windows. It also builds the package with `uv build` and builds
the example with the installed package. Thus a file that is not in the package stops the CI.

Not each computer has each thing that is necessary for a test. A test without that thing skips itself:

- `node` is necessary for the tests of the scripts.
- A system that permits links is necessary for the tests of links.
- For some tests of names, two names on the disk must be able to differ only in capital and small letters.

## Rules

1. **No design decision in the content style.** The generator does not select a colour, a font, a width or
   a spacing for the content. A colour or a font comes from the theme. A rule in `css.py` uses a token only
   for its meaning in `vocabulary.py`.

   The map navigation is a fixed design: its sizes are part of it, but its colours are theme tokens and its font is the theme font. The
   same is true of the essay and the project layout. These three take each space and each rule from the
   scale in `scale.py`: do not write a length for a margin, a padding, a gap or a border into their styles.
   A rule that the two layouts have in common is in `assets/layout.css`, and only there.
2. **No hidden defaults.** A decision that the user makes is a parameter in `config.py`. `config.py`
   proposes a value, and the user confirms it.
3. **Valid HTML or no HTML.** Each element has its meaning: `header`, `nav`, `main`, `article`, `figure`.
   Markdown cannot add raw HTML, except a top-level `<aside>` block: a margin note with Markdown content. A page with a problem stops the build, and the build writes nothing.
   Collect all problems before you stop, and name the file of each problem.
4. **Nothing from other locations.** A page loads only files of the site, with relative links. Do not add
   a CDN or a remote font.
5. **JavaScript is an addition.** Each page operates without JavaScript. A script is inline and small. The
   scripts are the mode button and the phone behaviour of the map navigation. They are files in `assets/`.
6. **One request for a page.** The style sheet is in the page. Images have a width and a height. The
   icon is the exception: programs ask for it by its name, thus it is a set of files. The browser gets it
   one time for all pages and does not wait for it.
7. **No dependency on a theme.** The generator has no theme of its own. `vocabulary.py` gives the names of
   the tokens and the meaning of each, and `theme.py` does a check of a theme against them. The format is one fixed
   set of names: do not add a token for one design.

## Styles and scripts

The styles and the scripts of the tool are the files in `src/yths_site_generator/assets/`. Write them for
a reader: one declaration on each line, names that are words, and a comment where a decision is not
clear. `assets.py` removes the comments and the spaces without meaning when the tool makes a page. It
does not change a name or a value.

`assets.py` knows only a part of each language, and it stops if a file uses a different part:

- In a style sheet: no rule in a rule. A rule in `@media` is correct.
- In a script: no template text and no regular expression. End each statement with `;`.

Three things are in more than one file, because a file cannot share them. A test makes sure that the
files agree:

- The width of a phone, `719px`, is in `map.css`, `layout.css` and `project.css`.
- The key of the stored mode, `"mode"`, is in `mode-head.js` and `mode.js`.
- `LAYOUT` in `layout.css` is the place of the prefix of a layout: `es` or `pj`.

The tests run the scripts in `node` with an imitation of a page, `tests/page.js`. They do not run a
browser. Thus, after a change of a script, also build the example and use each control in a browser: the
mode button, the path button on a narrow window, and the slider.

## Dependencies

`pyproject.toml` gives the oldest version of each dependency that the tool operates with. A dependency
has an upper limit only if the tool uses parts of it that a new major version can change: this is
`mistune`. An installation from the repository does not use `uv.lock`, thus it gets the newest permitted
versions. The workflow `newest.yml` runs the tests with those versions each week.

## Versions

Each change that a user can see gets a line below `## [Unreleased]` in `CHANGELOG.md`.

The first number of the version is 0 at this time. Some changes make a user change `site.toml`, the
content or the theme: `feat!:` or `fix!:`. Such a change increases the second number. Each other change
increases the third number. A new setting is such a change, because there are no hidden defaults.
`init --update` is the path for the user: make sure that it operates with a `site.toml` of the previous
version.

To make a version:

1. Set the version: `uv version 0.2.0`. The command also updates `uv.lock`.
2. In `CHANGELOG.md`, put the lines below `## [Unreleased]` into a new section `## [0.2.0] - 2027-01-31`,
   with the date of the day. Add the link of the version at the end of the file and change the link of
   `[Unreleased]`.
3. Commit the two changes with the message `chore: release 0.2.0`, and merge the commit into `main`.
4. Make the tag and push it: `git tag v0.2.0 && git push origin v0.2.0`.

The workflow `release.yml` then runs the checks. It makes sure that the tag is the version of
`pyproject.toml` and that `CHANGELOG.md` has a section for it. Then it makes a release with the files of
the package and with the text of that section.

## Text

Write documentation, messages and commit messages in ASD-STE100 Simplified Technical English where
possible: short sentences, active voice, simple present tense, one meaning for each word.

## Commits

Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `test:`,
`refactor:`, `ci:`, `chore:`. Write the subject in the imperative mood.

## Layout

```
src/yths_site_generator/
  cli.py          the command line: read the configuration, ask questions, write files
  config.py       the parameters that the user sets, and the configuration file
  errors.py       BuildError: a problem that the user can correct
  vocabulary.py   the token names of a theme palette, and the meaning of each
  theme.py        read a theme and do a check of it
  assets.py       read a style or a script of the folder assets, without comments and spare spaces
  assets/         the styles (.css) and the scripts (.js) of the tool, as files for a reader
  css.py          the style sheet: the tokens as custom properties, and the rules that use them
  content.py      find the pages, the sections and the other files
  model.py        Page, Asset, Section and Rendered
  markdown.py     Markdown to HTML (mistune), front matter, links, images, margin notes, the check of
                  the outline, and the marks of the title, the parts and the margin notes
  images.py       the size of an image from its header, and an image as a smaller WebP file
  feed.py         the feed and the sitemap of a site with an address
  card.py         the preview image of a page
  icon.py         the icon of the site: the files and the lines of the head that name them
  links.py        relative links between the files of the site, and the address of a page on the web
  scale.py        the spaces and the rules that the map navigation and the layouts share
  navigation.py   the tree of the site, and the two navigations: map and list
  layout.py       the layout of the content: essay, project and plain
  html.py         the frame of a page: head, scripts, style sheet, header, the text at the end
  build.py        the sequence of the steps, and the step that writes the files
tests/            the tests, htmlcheck.py: a strict check of the HTML structure, and page.js: an
                  imitation of a page for the scripts
example/          a complete site, which the tests build
```

To add a build step: write a function from `State` to `State` in `build.py`, and add it to `STEPS`.
