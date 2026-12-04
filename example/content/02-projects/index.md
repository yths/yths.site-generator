---
thesis: An essay explains an idea; a project page persuades the reader to go where the project lives.
author: A. Writer
date: 4 December 2026
---

# Projects

This section shows the project layout. Each page selects it with one line of front matter:
`layout: project`. This page itself is an essay, the layout of the configuration.

## Two jobs, two layouts

An essay is complete in itself: the reader came to read, and the page gives them three speeds to do it.
A project page is a step on the way. The project itself (code, a product, an object) lives somewhere
else, and ==the page has done its job when the reader follows its one main link.==

Thus the project layout keeps the reading speeds of the essay (a sentence first, key sentences, then
the full text) and adds what persuades: a main image, the proof, and the link.

## What changes

| | Essay | Project |
|---|---|---|
| First sentence | The thesis, in a block of the highlight colour | The promise, in a block of the text colour, beside the main image |
| Map of the parts | Reading time of each part; width follows its length | Subtitle of each part, after a vertical bar in its heading; equal widths; a last entry for the link |
| Proof | Text | Rows of facts, image rows (before and after, galleries) and quotes with an attribution |
| End | The next page | A closing block with one main link, a second link, and an arrow on each link that leaves the site |
| Front matter | `thesis`, `author`, `date` | `promise`, `kind`, `date`, `image`, `cta_label`, `cta_url` and more |

<aside>**Same idea, two pages.** The essay [A rule is the smallest map](../01-notes/03-series/03-part-3.md) and the project page [Spanner](01-tools/02-spanner-navigation.md) are about the same navigation.</aside>

## How to write a project page

1. Write the promise: the project in one sentence.
2. Write three parts: the problem, the idea, and the proof. Give each a subtitle after ` | `.
3. Give the proof as facts: a list where each item starts with a **bold** figure.
4. Put two images in one paragraph for a before and after, three or four for a gallery.
5. End a quotation with a line that starts with `—` to name who said it.
6. Give the one main link in `cta_label` and `cta_url`.

==If a project has no proof to show, an essay serves it better.== The [tools](01-tools/) show the layout
with all its parts, and with few.
