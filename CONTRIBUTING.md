# Contributing

## Checks

Run these commands before each commit. The CI runs the same commands.

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

## Rules

1. **No design decision in the content style.** The generator does not select a colour, a font, a width or
   a spacing for the content. A colour or a font comes from the theme. A rule in `css.py` uses a token only
   for its meaning in `vocabulary.py`.

   The map navigation is a fixed design: its sizes are part of it, but its colours are theme tokens and its font is the theme font. The
   same is true of the essay and the project layout. These three take each space and each rule from the
   scale in `scale.py`: do not write a length for a margin, a padding, a gap or a border into their styles.
   A rule that the two layouts have in common is in `SHARED_CSS` of `layout.py`, and only there.
2. **No hidden defaults.** A decision that the user makes is a parameter in `config.py`. `config.py`
   proposes a value, and the user confirms it.
3. **Valid HTML or no HTML.** Each element has its meaning: `header`, `nav`, `main`, `article`, `figure`.
   Markdown cannot add raw HTML, except a top-level `<aside>` block: a margin note with Markdown content. A page with a problem stops the build, and the build writes nothing.
   Collect all problems before you stop, and name the file of each problem.
4. **Nothing from other locations.** A page loads only files of the site, with relative links. Do not add
   a CDN or a remote font.
5. **JavaScript is an addition.** Each page operates without JavaScript. A script is inline and small. The
   scripts are the mode button and the phone behaviour of the map navigation.
6. **One request for a page.** The style sheet is in the page. Images have a width and a height. The
   icon is the exception: programs ask for it by its name, thus it is a set of files. The browser gets it
   one time for all pages and does not wait for it.
7. **No dependency on a theme.** The generator has no theme of its own. `vocabulary.py` gives the names of
   the tokens and the meaning of each, and `theme.py` does a check of a theme against them. The format is one fixed
   set of names: do not add a token for one design.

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
tests/            the tests, and htmlcheck.py: a strict check of the HTML structure
example/          a complete site, which the tests build
```

To add a build step: write a function from `State` to `State` in `build.py`, and add it to `STEPS`.
