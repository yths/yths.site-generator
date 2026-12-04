---
thesis: A site can be a folder of plain text, and still read like a well-made book.
author: A. Writer
date: 28 November 2026
---

# Example

This site is the example of yths-site-generator. Each page is one Markdown file in `content/`, and each
folder is a part of the navigation above. Read it as a tour: each page shows a different part of the
default design.

![The navigation as a diagram: the site, its sections, the subsections and the pages of one subsection](images/site-map.png "The map at the top of each page. Each rule spans the rules below it.")

## What is on this site

The site has four sections. Each is a folder at the top of `content/`.

- [Notes](01-notes/) has two pages about the Markdown elements, a page of
  [figures](01-notes/04-figures.md), and a [series of five essays](01-notes/03-series/). The folder has no
  `index.md`, so the generator makes the list of its pages.
- [Projects](02-projects/) shows the project layout: pages that present a project and send the reader
  to where it lives. Compare them with the essays.
- [Reference](03-reference/) has a [glossary](03-reference/01-glossary/) of more than sixty terms. With so
  many pages, the row of ticks in the navigation becomes a slider.
- [About this site](04-about-this-site/) tells how the theme gives the colours and the font.

==Start with the series, then read a project page: the two layouts show the same content in two ways.==
The essays are short, and each one is a complete argument.

<aside>**Tip.** On a phone, touch the path at the top of the page to open the map of the site.</aside>

## Three speeds of reading

Each page of this site supports three speeds. The block under the title gives the page in one sentence.
The highlighted sentences give the argument in a few lines. The full text gives the reasons and the
examples.

1. Read only the thesis, to decide if the page is for you.
2. Read the highlighted sentences, to get the argument.
3. Read the full text, to check the argument.

A reader can stop at each step, and still leave with something complete. ==The design does not hide
the full text: it only shows the reader where the argument is.==

## How to look at it

Switch between the light and the dark mode with the button in the header, and make the window narrow to
see the phone layout. Print a page to see the print layout. Each of these uses only the colours and the
font of the [theme](04-about-this-site/index.md).

The folder also has the page `_draft.md`, but it is not on the site: its name starts with `_`. A link to
it would stop the build, because its target is not on the site.
