# yths-site-generator

yths-site-generator makes a static website from a folder of Markdown files. The folder structure is the
structure of the site.

- Each page is one HTML file that contains its style. A browser gets a page with one request.
- No page loads a file from a different location. Each link is relative, thus the site operates from a folder
  on a disk and from each path of a server.
- The colours and the font come from a theme: a folder with two files. Each page follows the light or the
  dark mode of the system of the visitor.
- The site contains each image in the WebP format if that file is smaller and shows the same picture.
- With the address of the site, each page tells its address and its preview image. The site also gets
  a feed, a sitemap and a page for an address that does not exist. Each page can end with your text: the
  contact, the licence, the imprint.
- The site has an icon in each file that browsers and phones ask for: a square in the highlight colour of
  the theme, or your image.
- Each page operates without JavaScript. With JavaScript, the visitor can select the mode, and the navigation
  is more compact on a phone.

## Install

Python 3.14 and [uv](https://docs.astral.sh/uv/) are necessary for yths-site-generator.

```bash
uv tool install git+https://github.com/yths/yths.site-generator.git
yths-site-generator --version
```

The first command installs the command `yths-site-generator`. The second command shows that it operates.

The command above installs the newest state of the repository. A version has a tag and does not change.
To install one version, put its tag at the end of the address:

```bash
uv tool install git+https://github.com/yths/yths.site-generator.git@v0.1.0
```

[CHANGELOG.md](CHANGELOG.md) lists the versions and the changes of each. See also
[Get a newer version](#get-a-newer-version).

Also get the repository. It has the example site and the theme of the example. They are necessary for
a first site:

```bash
git clone https://github.com/yths/yths.site-generator.git
```

## Build the example

Build the example site first. It shows each part of the design.

```bash
yths-site-generator build --config yths.site-generator/example/site.toml --out example-site
python -m http.server -d example-site    # Show the site on http://localhost:8000
```

`build` shows each file that it writes. You can also open `example-site/index.html` in a browser without a
server.

## Make a site

A site is a folder with three parts: the settings (`site.toml`), a theme (`theme/`) and the content
(`content/`). `build` makes the site from them and writes it to the folder of the setting `output`. The
proposed folder is `out/`.

```
my-site/
  site.toml         the settings          step 1
  theme/            the colours and font  step 2
    config.json
    palette.json
  content/          the Markdown files    step 3
    index.md
    _footer.md      the text at the end of each page (optional)
    _icon.png       the image of the icon (optional)
  out/              the site              step 4
```

**1. Make the folder and the settings.**

```bash
mkdir my-site && cd my-site
yths-site-generator init
```

`init` asks one question for each setting and proposes a value. Press Enter to accept the value. The
setting `font_files` is a list and has no question: it starts empty, and you write it in `site.toml`. `init`
writes `site.toml` and the home page, `content/index.md`. To write the proposed values without questions, use
`yths-site-generator init --proposed`.

**2. Add a theme.** The generator has no theme of its own: it does not select a colour or a font. Without a
theme, `build` stops with the message `the theme folder does not exist`. For a first site, copy the theme
of the example:

```bash
cp -r ../yths.site-generator/example/theme theme
```

To make a theme of your own, see [Theme](#theme).

**3. Write the content.** `content/index.md` is the home page. Each other Markdown file is a page, and
each folder is a section (see [Write the content](#write-the-content)). For example, add a page:

```bash
printf '# About\n\nThe first page of the site.\n' > content/01-about.md
```

**4. Build the site.**

```bash
yths-site-generator build
```

`build` writes the site to `out/`, the folder of the setting `output`, and shows each file. If the content or the theme has a problem, `build`
writes nothing and gives each problem with its file (see [If a build stops](#if-a-build-stops)).

**5. Look at the site.**

```bash
python -m http.server -d out             # Show the site on http://localhost:8000
```

You can also open `out/index.html` in a browser without a server.

**6. Change the site and build again.** Edit the content, the theme or `site.toml`. `build` does not replace
a folder that is not empty, thus build again with `--force`:

```bash
yths-site-generator build --force
```

`--force` deletes each file in the folder for the site. Thus the tool does this only in a folder that it
made: each build writes the file `.yths-site-generator` into the folder, and this file is necessary for
`--force`. A
folder with other files and without this file stays as it is, for example a folder with your documents
or a repository. Empty such a folder before the first build, or use a different folder.

The old site stays until the new site is complete. The build writes the new site into a temporary folder
adjacent to the folder for the site. Then it replaces the old files with the new files. If the build
stops before that, for example because the disk is full, the folder for the site has the old site.

To publish the site, copy the contents of `out/` to a web server. To publish it with GitHub Pages, see
[GitHub Pages](#github-pages).

### Get a newer version

A new version can add a setting, remove one or change the values that one permits. `build` does not
guess a value: it stops and names each such setting. To change a site to a newer version:

1. Read the section of each newer version in [CHANGELOG.md](CHANGELOG.md). A line below **Changed** can
   make a change of your content or your theme necessary.
2. Install the version. Use the command of [Install](#install) with the tag of the version.
3. In the folder of the site, run `yths-site-generator init --update`. The command keeps each valid
   value of `site.toml`. It asks for each setting that is new or has a value that is not valid now. It
   removes each setting that the version does not have. The comments in the new file are those of the
   version: a comment that you wrote goes away.
4. Build the site: `yths-site-generator build --force`.

The first number of the version is 0 at this time. A change that makes a step of this list necessary
increases the second number, for example from 0.1.0 to 0.2.0. Each other change increases the third number.

### The options of the commands

| Command | Effect |
|---|---|
| `yths-site-generator init` | Ask for each setting. Write `site.toml` and, if the content folder does not exist, `content/index.md`. |
| `yths-site-generator init --proposed` | Write the proposed value of each setting, without questions. |
| `yths-site-generator init --force` | Replace a `site.toml` that exists. Its values go away. |
| `yths-site-generator init --update` | Make a `site.toml` that exists correct for this version of the tool. Keep each valid value, ask for each setting that is new or not valid, and remove each setting that the version does not have. With `--proposed`: use the proposed values and ask nothing. |
| `yths-site-generator build` | Build the site and write it to the folder of the setting `output`. |
| `yths-site-generator build --force` | Delete each file in the folder for the site, then write the site. A site with a problem deletes nothing. The folder must have the file `.yths-site-generator`: only a build writes it. |
| `--config path/to/site.toml` | With `init` and `build`: use this file. Its folder is the folder of the site. |
| `--out path/to/folder` | With `build`: write the site to this folder, not to the folder of the setting `output`. The path is relative to the current folder. |
| `yths-site-generator --help` | Show the commands. `yths-site-generator build --help` shows the options of a command. |
| `yths-site-generator --version` | Show the version. |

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
    images/photo.png        -> images/photo.webp   an image in a smaller format
    downloads/list.txt      -> downloads/list.txt
```

| Rule | Effect |
|---|---|
| A `.md` file is a page. | `name.md` becomes `name.html`. `index.md` becomes `index.html`. |
| The `# ` heading is the title of the page. | Each page has exactly one `# ` heading, and it is the first heading. It cannot be in a list or a quotation. Do not skip a level: `###` cannot follow `#`. |
| A folder with a `.md` file is a section. | If the folder has no `index.md`, the site gets a page with a list of the pages in the folder. Its title is the folder name with a capital first letter: `notes` becomes `Notes`. For a different title, write an `index.md`. |
| A number prefix such as `01-` sets the sequence. | The value of the number sets the sequence: `2-` is before `10-`. A name without a prefix comes after these, in the sequence of the alphabet. In the site, the names of pages and folders do not have the prefix. |
| A date such as `2027-03-01-` is one prefix. | `2027-03-01-spring.md` becomes `spring.html`, and the sequence is that of the dates. A name that is only a date keeps its name: `2027-03-01.md` becomes `2027-03-01.html`. The date of the name is not the date of the page: write `date` in the front matter. |
| Two names cannot be the same without the difference between capital and small letters. | `About.md` and `about.md` stop the build. Some disks and some servers do not see the difference, and the site must be the same on each of them. |
| A name that starts with `.` or `_` is not in the site. | Use `_draft.md` for a page that is not ready. |
| The site contains each other file as it is. | Downloads and other files keep their names. An image can get the WebP format: see [Images](#images). |

### Links and images

Write each link to the Markdown file or to the folder. The link then also operates when you read the files
in an editor or on a code hosting site:

```markdown
[Install](02-guide/01-install.md)
[Colours](02-guide/02-topics/01-colours.md)
[The guide](02-guide/)
[Home](/index.md)                       <!-- a link that starts with / starts at content/ -->
```

A link to a page, a folder or a file that does not exist stops the build. An image must be a file of the
content folder: an image at a different address also stops the build.

An image alone in a paragraph, with a title, becomes a figure with a caption:

```markdown
![A grey square](images/square.png "The caption of the figure")
```

Each image gets its width and height (PNG, GIF, JPEG and WebP), thus the page does not move while it
loads. If a tag of a photograph tells the browser to turn it, the page has the width and the height that
the browser shows.

### Images

With `image_format = "webp"`, the site contains each PNG, GIF and JPEG image as a WebP file. All current
browsers show WebP, and the file is smaller. Write the name of your file in each link, for example
`images/photo.png`: the page then links to `images/photo.webp`. Your files in `content/` do not change.

The picture stays the same:

| Your file | The file in the site |
|---|---|
| PNG or GIF | WebP without loss: each pixel is the same. The build compares the two. The file of a drawing is frequently less than half as large. |
| JPEG | WebP with the quality of `image_quality`, from 1 to 100. A higher value keeps more of the picture and gives a larger file. With `90`, the difference is not visible in typical photographs, and the file is 10 % to 50 % smaller. |
| WebP, SVG and each other file | The file as it is. |

An image stays as it is, with its name, in each of these conditions:

- The WebP file is not smaller. This is frequent for a JPEG with a low quality.
- The image moves (an animated GIF or PNG).
- WebP cannot show the image in the same manner: print colours (CMYK), 16 bits for each channel, a
  gamma that is not that of sRGB, or a photograph with an orientation tag that turns it.

Consider these effects:

- A JPEG loses some detail a second time. If you have the picture without loss, give the generator the
  PNG: the result is then exact.
- The colour profile stays. Other information of the file does not go into the site, for example the
  camera and the location of a photograph.
- The build makes each image again each time. For a site with many large photographs, the build is
  slower.
- Two images with the same name, for example `a.png` and `a.jpg`, get the same WebP name. The build
  stops and names the two files.

With `image_format = "original"`, the site contains each image as it is.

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
date: 2027-03-12
---

# A rule is the smallest map
```

| Key | Effect |
|---|---|
| `thesis` | The page in one sentence. The essay layout shows it in a block below the title. |
| `author` | The author, in the line above the title. |
| `date` | The date as year-month-day, for example `2027-03-12`. It shows in the line above the title. A page with a date is in the [feed](#the-site-on-the-web). |

Each key is optional. The keys above are those of the essay layout. The key `layout` selects the layout
of one page, for example `layout: project`, and the [project layout](#project) has keys of its own. A key
that is not for the layout of the page stops the build. The title is always the `# ` heading.

## The site on the web

### The description and the icon

Each page with a `thesis` or a `promise` has that sentence as its description: a search engine shows it
below the title of the page. Write the sentence one time, and the page, the description, the feed and the
preview image use it.

Each site has an icon. The build makes the files that browsers, phones and search engines ask for, with
the usual names and sizes:

| File | Use |
|---|---|
| `favicon.ico` | 32 px. Each browser finds the icon at this name, and a program that does not read the page asks for this name. |
| `icon.svg` | A drawing. A current browser uses it before `favicon.ico`. |
| `apple-touch-icon.png` | 180 px. The home screen of an iPhone or an iPad. |
| `icon-192.png` and `icon-512.png` | 192 px and 512 px. The home screen of an Android device. |
| `manifest.webmanifest` | The name of the site and the names of the two PNG files, for an Android device. |

With `icon = ""`, the icon is a square in the highlight colour of the theme. `icon.svg` has the highlight
colour of the mode of the system. Each other file has the highlight colour of the light mode.

For an icon of your own, put a PNG image into the content folder and set `icon` to its name, for example
`icon = "_icon.png"`. A name that starts with `_` is not a file of the site. The image must be a square of
512 px or more. The build makes each file from this image. Consider these effects:

- The site has no `icon.svg`, because the build cannot make a drawing from a PNG image. Each page names
  `icon-192.png` in its place.
- In `apple-touch-icon.png`, a transparent part of the image gets the background colour of the theme. An
  iPhone shows a transparent part in black.

The icon is not in the page. The browser gets it one time for all pages, and it does not wait for the
icon before it shows the page.

The names in the table are the names of the site. A file of your own with such a name in the top folder
of the content stops the build.

### The address

Set `url` to the address of the site, with `/` at the end, for example `url = "https://example.org/"` or
`"https://example.org/blog/"`. Then:

| The site gets | Effect |
|---|---|
| The address of each page, in the page | A search engine knows the one address of the page. The index page of a folder has the address of the folder: `guide/index.html` is `https://example.org/guide/`. |
| `feed.xml` | A feed (Atom) with one entry for each page with a `date`, the newest first. A person who follows the site in a feed reader sees each new page. An entry has the title, the address, the date, the author and the thesis. A page without `author` has the title of the site as its author. Each page links to the feed, thus a feed reader finds it from each address. A site without a page with a date has no feed. |
| `sitemap.xml` | The address of each page, and its date. To tell the search engines, add the line `Sitemap: https://example.org/sitemap.xml` to the file `robots.txt` of your server. The generator does not write `robots.txt`: put your own into `content/`. |
| `404.html` | The page for an address that does not exist: the title of `label_not_found`, the map of the site and a list of the sections. Most servers and hosts show `404.html` of the top folder for such an address. Each link of this page starts at `url`, thus the page works at each address. |
| A preview image for each page, with `preview_cards = true` | See below. |

A page can link to `feed.xml` and `sitemap.xml`, as to a file in the top folder of the content:
`[Feed](/feed.xml)`. The text at the end of each page can also link to them.

With `url = ""`, the site has none of these. Use this for a site that is only on a disk. The names
`feed.xml`, `sitemap.xml`, `404.html` and the folder `cards/` belong to the generator if the site has an
address: a file of the content with such a name stops the build.

Consider these effects:

- The files do not contain the time of the build: the same content gives the same files. Thus the date
  of the feed is the date of the newest page, and each entry has the start of its day (UTC) as its time.
- The feed has the thesis of a page, not the full text.
- The address in each page is the address that you set. If you move the site, change `url` and build
  again.

### GitHub Pages

GitHub Pages can publish a site from the folder `docs/` of a repository. Keep the sources and the site
in one repository:

```
my-site/            the repository
  site.toml
  theme/
  content/
  docs/             the site, which GitHub Pages publishes
```

1. In `site.toml`, set `output = "docs"` and `github_pages = true`, and set `url` to the address of the
   site:

   | The site is at | `url` |
   |---|---|
   | A domain of your own | `"https://example.org/"` |
   | The address of a user or an organization | `"https://name.github.io/"` |
   | The address of one repository | `"https://name.github.io/repository/"` |

2. Build the site into `docs/`:

   ```bash
   yths-site-generator build --force
   ```

   If `docs/` has files that this tool did not make, for example an old site, the build stops. Delete
   those files first.

3. Commit the folder `docs/` and push it.

4. One time, on GitHub, open the settings of the repository. In "Pages", select "Deploy from a branch",
   then your branch and the folder `/docs`.

With `github_pages = true`, the site gets these files:

| File | Effect |
|---|---|
| `.nojekyll` | GitHub Pages publishes each file as it is. Without this file, GitHub Pages runs Jekyll, which changes some files and leaves out others. |
| `CNAME` | The name of your domain, for example `example.org`. GitHub Pages keeps the domain of a site in this file. The site gets it only if `url` is a domain of your own without a path. |

Consider these effects:

- `build --force` deletes `docs/` and writes each file again, also `CNAME`. Do not put a file into
  `docs/` by hand: put it into the content folder.
- An address at `github.io` and an address with a path, for example `https://example.org/blog/`, get no
  `CNAME`: GitHub gives these addresses itself. A domain of your own serves one repository, at the top
  of the domain.
- The file `CNAME` does not make the domain: you also set the DNS records of the domain at your provider,
  as the documentation of GitHub Pages tells.
- If the site makes `CNAME`, a file `CNAME` in the content folder stops the build. Remove your file.
- GitHub Pages shows `404.html` for an address that does not exist. The site has this page because it
  has an address.
- If a workflow of GitHub Actions publishes the site, GitHub does not read the two files: set the
  domain in the settings of the repository. The files do no harm.

### The preview image

A messenger or a social network that shows a link to a page shows an image with it. With
`preview_cards = true` and an address, the site has such an image for each page. The image shows the title of
the site on a rule, the title of the page and its thesis or promise. Its ground is the highlight colour of
the light mode. The images are PNG files of 1200 × 630 pixels in the folder `cards/`, approximately 10 kB each.

The text has the regular face of [`font_files`](#font-files). If you give them, the title of the site
has the bold face and the thesis has the italic face. Without font files, the generator has no file
of the theme font: the images then have the font that Pillow contains (Aileron). This is the only place
where the generator selects a font, and only in an image, not in a page. Give font files to have the font
of the theme in the images.

### The text at the end of each page

Set `footer` to a Markdown file in the content folder, for example `footer = "_footer.md"`. A name that
starts with `_` is not a page of the site. Each page then ends with this text:

```markdown
© 2027 A. Writer. The text is free to use: CC BY 4.0.

[Contact](about/contact.md) · [Imprint](about/imprint.md) · [Privacy](about/privacy.md) · [Feed](feed.xml)
```

A link is relative to the file, as in a page, and each page gets the correct path. The text cannot have a
heading. With the
map navigation or with the essay or project layout, the text is small, in the muted colour, below a
rule. With `footer = ""`, a page has no such text.

## Page layout

You select the layout of the pages with the setting `layout`. A page can select a different layout with the
key `layout` in its front matter.

The essay layout, the project layout and the map navigation use one scale of spaces and rules. Thus
the navigation and the content start on the same line. An element that two layouts have (a part, a
list, a table, a caption, a margin note) has the same spaces and the same rules in each of them.

### essay

The default. It gives each page three reading speeds: the thesis, the highlighted sentences, and the full
text.

- Above the title: the section and the subsection, the position of the page in its subsection (for example
  `3 of 5`), the author and the date.
- Under the title: the thesis from the front matter, in a block of the highlight colour.
- Each `## ` heading starts a numbered part. If a page has two or more parts, a map of the parts follows
  the thesis. The width of each entry follows the length of its part.
- The text before the first `## ` heading is an introduction without a number.
- A margin note shows adjacent to the end of its part.
- An ordered list is a ruled list with letters. A table has rules between its rows. The caption of a
  figure is below a rule.
- A page in a subsection ends with the previous page and the next page.

Write one highlighted sentence for each part: a reader can read only the thesis and the highlighted
sentences, and get the argument. A page without a thesis and without highlights is also correct.

On a screen narrower than 720 px, the numbers move above their headings and the margin notes move below
their parts. The map of the parts stacks, and a wide table scrolls sideways. On paper, the page does not
show the map and the next page, and the
thesis has an outline.

The essay layout uses the words of the settings `label_short_version`, `label_contents` and
`label_position`. Write them in the language of the content.

### project

For a page that presents a project that is at a different location: code, a product, an object. The essay
explains an idea. The project page persuades the reader in four steps (the problem, the idea, the proof)
and then sends them to the project with one main link.

```markdown
---
layout: project
promise: Show the whole site, quietly, on every page.
kind: Case study
date: 2027-03-12
image: /images/hero.jpg
image_alt: The menu on a phone
cta_label: Get the code
cta_url: https://example.org/project
cta_note: Opens example.org/project
secondary_label: Try the demo
secondary_url: https://example.org/demo
closing: The project itself lives outside this site.
---

# Map: a menu that hides nothing

## The problem | Why it exists

A paragraph with ==the point of this part==.

## The proof | What you can examine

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
| `promise` | The project in one sentence, in a block of the text colour below the title. |
| `kind` | The kind of page, for example `Case study`, in the line above the title. |
| `date` | The date as year-month-day, for example `2027-03-12`. It shows in the line above the title. A page with a date is in the [feed](#the-site-on-the-web). |
| `image`, `image_alt` | The main image and its alternative text. It is adjacent to the title, and the layout crops it to the height of the title. |
| `cta_label`, `cta_url` | The one main link: a button in the highlight colour, in a closing block at the end of the page. |
| `cta_note` | A note below the button that tells where the link goes. |
| `secondary_label`, `secondary_url` | A second, quieter link below the button. |
| `closing` | The sentence of the closing block. Without it, the page uses the setting `label_closing`. |

Each key is optional, but some keys go together: `image` with `image_alt`, and `cta_label` with
`cta_url`. `cta_note`, `secondary_url` and `closing` are possible only with `cta_url`. A link can be a path in the content
folder (the build does a check of it), an `http`, `https` or `mailto` URL. A link that leaves the site gets an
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
the closing block. On a screen narrower than 720 px, the main image moves below the promise, and the facts
and the image pairs stack. On paper, the two blocks have an outline.

The project layout uses the words of the settings `label_promise`, `label_get`, `label_get_subtitle`,
`label_closing`, `label_contents` and `label_position`.

### plain

The content as it is, without the additions of the essay layout. Below the map navigation, the content
starts on the edges of the navigation, with the space of the other layouts above and below it. With the
list navigation, the page has no spaces of its own.

## Navigation

The header of each page has the navigation of the site. You select it with the setting `navigation`.

### map


The default. It shows the map of the full site, the same on each page:

- The site name is on a block of the highlight colour, as the thesis and the highlighted sentences of a
  page. It is on a rule that spans all sections. Each section is on a rule that spans its
  subsections. The rule of the current section is dark, and the current subsection has a line below it.
- A section with a long row of subsections gets more of the width, thus the row does not break while
  there is space.
- Each row has one height and each text has one size. On a touch screen, each row is 44 px high.
- A name on a rule (the site, a section) is bold. Each other text is regular. The place of the reader has
  the colour of the text. Each other destination and each button has the muted colour.
- The pages of the current subsection are a row of ticks, with the previous page and the next page. The
  tick of the current page is a dot. Each subsection has ticks. With very many pages, the ticks are near
  together: then use the previous page and the next page.
- On a screen narrower than 720 px, the header shows the site name and the current path. Touch the path to
  open the map. The ticks become a slider: move it to see the page titles, and release it to open the page.

The map has three levels: sections, subsections, and the pages of a subsection. A section is a page or a
folder at the top level. A subsection is a page or a folder in a section. A page of the row is a page
in a subsection. A page in a deeper folder is a page of the site, but it is not in the map. Its nearest
subsection shows as the current one.

The navigation uses the words of the settings `label_navigation`, `label_browse`, `label_previous` and
`label_next`. Write them in the language of the content. `label_navigation` is the name of the
navigation for a screen reader: it is not visible. The list navigation uses it also.

Without JavaScript, the map and the ticks stay visible on each screen.

With `navigation_title_case = true`, each word of the navigation shows with a capital first letter: the
title `About this site` shows as `About This Site`, and the label `Dark mode` as `Dark Mode`. Thus all
entries have the same capitalization. The titles in the content do not change. Consider these effects:

- Each word gets a capital, also a short word such as `of`, and a name that you write in small letters.
- A word in capitals stays in capitals.
- The name of the site stays as you write it in `title`: it is a name, not a title.
- Some languages, for example German, do not write titles in this manner. For such a site, set `false`.

With `navigation_sticky = true`, the navigation stays at the top of the window while the page scrolls,
and the content moves below it. A link to a part of the page stops below the navigation. Consider these
effects:

- The navigation always uses a part of the height of the window: with the theme of the example,
  approximately 125 px on a large screen and 120 px on a phone. The reader sees less of the text at one
  time.
- In a window lower than 560 px, for example a phone that lies on its side, the navigation does not stay
  at the top: there, it uses too much of the height.
- JavaScript is necessary. Without JavaScript, the navigation moves with the page.
- On a phone, the open map covers the text until the reader closes it. A map that is higher than the
  window scrolls in itself.

### list

A plain list of the sections, after the site name.

## Mode button

With `mode_toggle = true`, the header has a button that switches between the light mode and the dark mode.
In the map navigation, the button is in a box and starts with a half disc. Thus it has the appearance of
a control, not of an entry of the map.

The button shows the mode that it selects: `mode_toggle_label` while the page shows the light mode, and
`mode_toggle_label_light` while the page shows the dark mode. The browser keeps the selection for all pages of
the site. To follow the system again, select the mode of the system. Without JavaScript, the button does
not show.

Some browsers can make each page dark by force. If such a browser tells the page that it prefers a dark
colour scheme, the site shows its own dark mode. The light mode that the visitor selects with the
button then stays light. If the browser tells the page that it prefers a light colour scheme, the browser
changes the colours of the light mode. A page cannot prevent that, and the two modes are then almost the
same. Set the browser to prefer a dark colour scheme.

## Theme

The theme sets the colours and the font of the site. It is a folder with two files, `config.json` and
`palette.json`. The setting `theme` gives the path of the folder, relative to `site.toml`.

The generator has no theme of its own and no proposed theme. There are two methods to get one.

### Use the theme of the example

The folder `example/theme` of the repository is a complete theme: the font Atkinson Mono NF at size 12, and
a palette for the light mode and for the dark mode. Copy it into the folder of the site:

```bash
cp -r yths.site-generator/example/theme my-site/theme
```

A visitor sees the font of the theme only if they have it installed, or if the site has its font files
(see [Font files](#font-files)). To use a different font, change `family` and `size` in `theme/config.json`.

### Make a theme

The two files are necessary for a theme of your own.

1. **The palette.** Write `theme/palette.json`. Start with a copy of `example/theme/palette.json`:
   keep each name and change its colour. The format and the meaning of each name are below. Make sure that
   the text is easy to read in each of the two modes: `foreground` and `foreground_muted` on `background`,
   and `background` on `highlight`. The generator does a check of the format of the palette, not of its contrast.

2. **The font.** Write `theme/config.json` with the family and the size of the font:

   ```json
   { "font": { "family": "Georgia", "size": 16 } }
   ```

Then build the site. If a file of the theme has a problem, `build` stops and names it (see
[The theme and the font files](#the-theme-and-the-font-files)).

### The two files

`config.json` sets the font. Other keys in the file have no effect:

```json
{ "font": { "family": "Atkinson Mono NF", "size": 12 } }
```

`palette.json` sets the colours. It has a light mode and a dark mode, each with exactly these 24 tokens:
`background`, `foreground`, `highlight`, `success`, `failure`, `notification`, `red`, `green`, `blue`,
`cyan`, `magenta`, `yellow`, `warning`, `red_variant`, `green_variant`, `blue_variant`, `cyan_variant`,
`magenta_variant`, `yellow_variant`, `neutral`, `foreground_variant`, `surface`, `surface_variant`,
`foreground_muted`. Each colour is `#rrggbb`.

A token has a meaning, not a colour. A style uses a token only for that meaning, thus each theme gives a
correct page:

| Token | Meaning |
|---|---|
| `background` | The ground of the page. |
| `foreground` | The text. |
| `foreground_variant` | Text with more weight than `foreground`. |
| `foreground_muted` | Text that the reader does not read first. |
| `highlight` | Where the focus is. |
| `neutral` | Borders and dividers. |
| `surface` | A wash behind a part of the page. |
| `surface_variant` | A second wash, with more weight. |
| `success`, `failure`, `warning`, `notification` | The state of a thing. |
| `red`, `green`, `blue`, `cyan`, `magenta`, `yellow` | The six hues. |
| `red_variant` to `yellow_variant` | A second step of each hue. |

The states, the hues and `foreground_variant` have no use in a page at this time. A palette must have
them all the same, because the format is one fixed set of names.

```json
{ "light": { "background": "#fffaf9", "foreground": "#535151", ... },
  "dark":  { "background": "#141313", "foreground": "#d5d1d0", ... } }
```

How the site uses the theme:

| Theme value | Use |
|---|---|
| `background`, `foreground` | The page and its text. |
| `foreground_muted` | Quotations, captions, labels, margin notes, and the inactive entries of the navigation. |
| `highlight` | The focus outline. In the navigation: the site name and the current location. In a page: the thesis block, the highlighted sentences and the main link of a project page. Text on the highlight colour has the `background` colour. |
| `foreground` on `background` | The promise and the closing block of a project page: the colours of the page, inverted. |
| `neutral` | Borders and dividers, and a step in the navigation that is not available. |
| `surface`, `surface_variant` | The background of code and of an image that loads, and the thin rules of the navigation and of the layouts. |
| `font.family` | The font of each page. |
| `font.size` | The text size, relative to the browser default of 16. A size of 14 is 87.5 %. Thus the font setting of the visitor continues to change the size. |

Each token is also a CSS custom property, for example `var(--foreground)`.

### Font files

Without font files, the browser uses `font.family` only if the visitor has it installed. If not, it uses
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
necessary: if one is missing, `build` stops and names it. `init --update` then asks for it and keeps each
other value.

| Setting | Proposed | Meaning |
|---|---|---|
| `title` | the name of the folder | The name of the site, in the title and the header of each page. |
| `language` | `"en"` | The language of the content, as a BCP 47 tag, for example `"en"` or `"de-CH"`. |
| `url` | `""` | The address of the site on the web, with `/` at the end, or empty. See [The site on the web](#the-site-on-the-web). |
| `github_pages` | `false` | Make the site ready for GitHub Pages: the files `.nojekyll` and, for a domain of your own, `CNAME`. See [GitHub Pages](#github-pages). |
| `content` | `"content"` | The folder with the Markdown files, relative to `site.toml`. |
| `theme` | `"theme"` | The folder of the theme, relative to `site.toml`. |
| `output` | `"out"` | The folder into which `build` writes the site, relative to `site.toml`. For GitHub Pages: `"docs"`. |
| `footer` | `""` | The Markdown file with the text at the end of each page, relative to the content folder, or empty. |
| `icon` | `""` | The PNG image for the icon of the site, relative to the content folder. Empty: a square in the highlight colour. See [The description and the icon](#the-description-and-the-icon). |
| `font_fallback` | `"sans-serif"` | The family if the browser does not have the theme font: `serif`, `sans-serif`, `monospace`, `system-ui`, `ui-serif`, `ui-sans-serif` or `ui-monospace`. |
| `font_files` | `[]` | The WOFF2 files of the theme font. |
| `image_format` | `"webp"` | The format of the images in the site: `webp` or `original`. See [Images](#images). |
| `image_quality` | `90` | The quality of a WebP image that comes from a JPEG image, from 1 to 100. |
| `preview_cards` | `true` | Make a preview image for each page. Only a site with `url` has them. |
| `navigation` | `"map"` | The navigation: `map` or `list`. |
| `navigation_sticky` | `true` | Keep the map navigation at the top of the window while the page scrolls. |
| `navigation_title_case` | `true` | Show each word of the map navigation with a capital first letter. |
| `label_navigation` | `"Site"` | The name of the navigation for a screen reader. It is not visible. |
| `label_browse` | `"Browse"` | The text of the map button on a phone, on a page that is not in a section. |
| `label_previous` | `"Previous"` | The word for the previous page. |
| `label_next` | `"Next"` | The word for the next page. |
| `layout` | `"essay"` | The page layout: `essay`, `project` or `plain`. A page can select a different one. |
| `label_short_version` | `"The short version"` | The heading of the thesis. |
| `label_contents` | `"On this page"` | The name of the map of the parts, for screen readers. |
| `label_position` | `"{index} of {count}"` | The position of a page in its subsection. It must contain `{index}` and `{count}`. |
| `label_promise` | `"The promise"` | The heading of the promise of a project page. |
| `label_get` | `"Get it"` | The heading of the closing block of a project page. |
| `label_get_subtitle` | `"Where it lives"` | The subtitle of the closing block in the map of the parts. |
| `label_closing` | `"The project itself lives outside this site."` | The sentence of the closing block, if the page has no `closing`. |
| `label_not_found` | `"Page not found"` | The title of `404.html`, the page for an address that does not exist. |
| `mode_toggle` | `true` | Show the mode button. |
| `mode_toggle_label` | `"Dark mode"` | The text of the mode button while the page shows the light mode. |
| `mode_toggle_label_light` | `"Light mode"` | The text of the mode button while the page shows the dark mode. |

## If a build stops

yths-site-generator does not write a site with a problem. It gives each problem with its file, and it
writes nothing. Correct the problems and build again. In the messages below, `...` is a name, a path or a
value.

### The settings

Each message starts with the path of `site.toml`. The command shows each problem of the file at one time.
The last line gives the command that corrects the file: `yths-site-generator init --update`. It keeps
each valid value and asks for the others. You can also correct the file in an editor.

| Message | Correction |
|---|---|
| ``... does not exist. Run `yths-site-generator init` first.`` | Run `init`, or give the path of the file with `--config`. |
| `the file is not valid TOML: ...` | Correct the syntax at the line that the message gives. Put each text in double quotes. |
| `the file is not UTF-8 text` | Save the file with the encoding UTF-8. The same message can name a Markdown file or a file of the theme. |
| `the configuration does not set: ...` | Run `init --update`, or add each named setting: the table in [Settings](#settings) gives a value for each. The version of the tool is possibly newer than the file. |
| `the configuration has unknown parameters: ...` | Run `init --update`, or remove each named setting, or correct its name. |
| `... must be true or false` | Write `true` or `false`, without quotes. |
| `... must be a string` | Put the value in double quotes. |
| `... must not be empty` | Give the setting a text. |
| `... must be one of ...` | Use one of the values in the message. |
| `language is not valid: ...` | Use a BCP 47 tag, for example `"en"` or `"de-CH"`. |
| `url is not valid: ...` | Write an `http` or `https` address with `/` at the end, for example `"https://example.org/"`, or `""`. |
| `... must contain {...}` | Put each name in braces into the label, for example `{index}`. |
| `... can contain only {...}` | Remove each other brace from the label. |
| `font_files must be a list of tables` | Write the list as in [Font files](#font-files). |
| `each entry of font_files must have exactly path, weight and style` | Give each entry these three keys, and no other key. |
| `font_files: path and style must be strings` | Put the path and the style in double quotes. |
| `font_files: ... is not a .woff2 file` | Use the WOFF2 file of the font. |
| `font_files: the weight of ... must be an integer from 1 to 1000` | Write the weight as a number without quotes, for example `400`. |
| `font_files: the style of ... must be one of normal, italic, oblique` | Use one of these styles. |

### The theme and the font files

| Message | Correction |
|---|---|
| `the theme folder does not exist` | Make the folder of the setting `theme`, and put the two files into it. |
| `the preview images cannot use this font file` | The file is not a font that the generator can read. Use a correct WOFF2 file, or set `preview_cards = false`. |
| `the theme does not have this file` | Add the named file: `config.json` or `palette.json`. |
| `not valid JSON: ...` | Correct the syntax at the position that the message gives. |
| `the key "font" must be an object with "family" and "size"` | Write the font as in [Theme](#theme). |
| `"font.family" must be a string that is not empty` | Give the name of the font family. |
| `"font.family" must not contain quotes, backslashes, < or >` | Remove these characters from the name. |
| `"font.size" must be a number more than 0` | Write the size as a number without quotes, for example `12`. |
| `the palette must have exactly the keys light, dark` | Give `palette.json` these two keys, and no other key. |
| `... must be an object of token names and colours` | Write the mode as in [Theme](#theme). |
| `... does not set: ...` | Add each named token to the mode. |
| `... has unknown tokens: ...` | Remove each named token from the mode, or correct its name. |
| `... must be a colour #rrggbb` | Write the colour as `#` and six hexadecimal digits. |
| `the font file does not exist` | Correct the path in `font_files`. It is relative to `site.toml`. |
| `... has the same file name as ...` | Two font files have the same name. The site puts all font files into `fonts/`. Rename one. |
| `the font files use fonts/...` | A file in the content folder has the path of a font file in the site. Rename it or move it. |

### The content

| Message | Correction |
|---|---|
| `the content folder does not exist` | Make the folder of the setting `content`, or correct the setting. |
| `the content folder has no Markdown file` | Add `index.md` to the folder. |
| `the page must have exactly one '# ' heading` | Give the page one `# ` heading. Make the other headings `##` or lower. |
| `the '# ' heading has no text` | Write the title after `# `. |
| `the first heading must be the '# ' heading` | Move the `# ` heading to the start of the page. |
| `the '# ' heading cannot be in a list or a quotation` | Write the `# ` heading at the start of a line, without `>` or `-` before it. |
| `... follows a heading of level 1. Do not skip a level.` | Use the next level: `##` after `#`, `###` after `##`. |
| `the link '...' has no target in the content folder` | Correct the path of the link or of the image, or add the file. |
| `the image '...' is not a file of the content folder` | A page loads only files of the site. Put the image into the content folder, and write its path. |
| `its WebP image gets the name ..., but ... has this name` | Two files get the same name in the site, for example `a.png` and `a.jpg`. Rename one. |
| `the site makes ... itself` | Each site makes the files of the icon: `favicon.ico`, `icon.svg`, `apple-touch-icon.png`, `icon-192.png`, `icon-512.png` and `manifest.webmanifest`. A site with `url` also makes `feed.xml`, `sitemap.xml`, `404.html` and, with `preview_cards`, the folder `cards/`. Rename your file or folder. For an icon of your own, use the setting `icon`. With `github_pages` and a domain of your own, the site makes `CNAME`: remove your file. |
| `the file of the setting icon does not exist` | Put the PNG image that `icon` names into the content folder, or set `icon = ""`. |
| `the icon is not a PNG image` | Save the image as a PNG file. The build cannot use a different format. |
| `the icon is ... px. Use a square of 512 px or more` | Make the image a square with a width of 512 px or more. |
| `the file of the setting footer does not exist` | Make the Markdown file that `footer` names, or set `footer = ""`. |
| `the text at the end of each page cannot contain a heading` | Remove the heading from the file of `footer`. |
| `the text at the end of each page cannot contain a footnote` | Remove the footnote from the file of `footer`. The numbers of the footnotes are those of the page. |
| `the site has ... already from ...` | Two files get the same name, for example `01-a.md` and `a.md`, or `index.md` and `00-index.md`. Rename one. |
| `the site has ... from .... The two names are the same without the difference between capital and small letters` | Two files have names such as `About.md` and `about.md`. Some disks and some servers keep only one of them. Rename one. |
| `the site has the folders ... and ...` | Two folders have names such as `Notes/` and `notes/`. Rename one, or put the files into one folder. |
| `the site has a folder with the name ...` | A file and a folder get the same name, for example the file `notes` and the folder `01-notes/`. Rename one. |
| `this link goes to a folder that contains it` | A link in the content folder goes to a folder above it, thus the content has no end. Remove the link. |
| `a margin note (<aside>) cannot contain a heading` | Remove the heading from the margin note. |
| `a margin note (<aside>) cannot contain a footnote` | Write the text of the footnote into the margin note. |

### The front matter

| Message | Correction |
|---|---|
| `the front matter has no closing line ---` | End the front matter with a line that contains only `---`. |
| `the front matter line '...' is not 'key: value'` | Write each line as a key, a colon and a value. |
| `the front matter key '...' is not known` | Use only the keys of the layout. Write the title as the `# ` heading. |
| `the front matter key '...' has no value` | Give the key a value, or remove the line. |
| `the layout '...' is not known` | Use `essay`, `project` or `plain`. |
| `the front matter key '...' is not for the ... layout` | Use the keys of the layout of the page, or select a different layout with `layout`. |
| `the date '...' must be year-month-day` | Write the date as `2027-03-01`: four digits, two digits, two digits, and a day that the calendar has. |
| `the front matter key '...' needs '...'` | Add the named key, for example `image_alt` for `image`. |
| `the front matter key '...' must be a path, an http(s) or a mailto URL` | Give a path in the content folder, or a URL that starts with `http://`, `https://` or `mailto:`. |

### The files that the commands write

| Message | Correction |
|---|---|
| `... is not empty. Use --force to replace it.` | Use `build --force`, or a different folder: change the setting `output` or use `--out`. |
| `... is not empty, and this tool did not make it` | The folder has files, but not the file `.yths-site-generator` that each build writes. The tool does not delete files that it did not make. Empty the folder, or use a different folder: change the setting `output` or use `--out`. |
| `... contains the site sources. Use a different folder.` | The folder for the site contains `site.toml`, the content folder, the theme folder or a font file. Or it is in the content folder or the theme folder. `--force` deletes each file in the folder for the site, thus the tool does not use such a folder. Change the setting `output` or use `--out`. |
| `... is a file. The folder for the site cannot have the name of a file.` | Change the setting `output`, or delete the file. |
| `... exists. Use --update to keep its values, or --force to replace it.` | `init` found a `site.toml`. Use `init --update` to make it correct for this version, `init --force` to start again, or a different `--config` path. |
| ``... does not exist. Run `yths-site-generator init` without --update.`` | `init --update` changes a file that exists. Without a file, use `init`. |
| `Use --update or --force, not the two` | `--update` keeps the values of the file, and `--force` does not. Use one of them. |

## License

MIT. See [LICENSE](LICENSE).
