---
thesis: An essay explains an idea. A project page persuades the reader to go to the location of the project.
author: A. Writer
date: 2026-12-04
---

# Projects

This section shows the project layout. Each page selects it with one line of front matter:
`layout: project`. This page itself is an essay, the layout of the configuration.

## Two jobs, two layouts

An essay is complete: the reader came to read, and the page gives three speeds for that. A project page
is one step to a different place. The project (code, a product, an object) is at a different location,
and ==the page did its job when the reader follows its one main link.==

Thus the project layout keeps the reading speeds of the essay (a sentence first, key sentences, then
the full text) and adds what persuades: a main image, the proof, and the link.

## What changes

| | Essay | Project |
|---|---|---|
| First sentence | The thesis, in a block of the highlight colour | The promise, in a block of the text colour, adjacent to the main image |
| Map of the parts | Width follows the length of each part | Subtitle of each part, after a vertical bar in its heading. Equal widths. A last entry for the link |
| Proof | Text | Rows of facts, image rows (before and after, galleries) and quotes with an attribution |
| End | The next page | A closing block with one main link, a second link, and an arrow on each link that leaves the site |
| Front matter | `thesis`, `author`, `date` | `promise`, `kind`, `date`, `image`, `cta_label`, `cta_url` and more |

<aside>**Same idea, two pages.** The essay [A rule is the smallest map](../01-notes/03-series/03-part-3.md) and the project page [Spanner](01-tools/02-spanner-navigation.md) are about the same navigation.</aside>

## How to write a project page

1. Write the promise: the project in one sentence.
2. Write three parts: the problem, the idea, and the proof. Give each a subtitle after ` | `.
3. Give the proof as facts: a list where each item starts with a **bold** figure.
4. Put two images in one paragraph for a before and after, three or four for a gallery.
5. End a quotation with a line that starts with `—` to name its source.
6. Give the one main link in `cta_label` and `cta_url`.

==If a project has no proof to show, an essay is better for it.== The [tools](01-tools/) show the
layout with all its parts, and with a small number of parts.
