---
layout: project
promise: Show the full site on each page, without noise.
kind: Component
date: 2026-11-20
image: /images/projects/map-hero.jpg
image_alt: A phone with the map of this site open below the site name
cta_label: Read the source
cta_url: https://github.com/yths/yths.site-generator/blob/main/src/yths_site_generator/navigation.py
cta_note: Opens the navigation module on github.com
secondary_label: Read the essay on the same idea
secondary_url: ../../01-notes/03-series/03-part-3.md
closing: The navigation is part of the generator, and each site gets it.
---

# Map: a menu that hides nothing

## The problem | Why it exists

A site with forty pages usually shows a visitor five words and a button. The visitor must guess the other
content. ==You cannot select what you cannot see.==

A hidden structure also gives more work to each other element: larger labels, louder colours and more
animation. All of these tell what a visible map tells without cost.

## The idea | How it answers that

Tables solved this a long time ago: put the heading on a rule, and let the rule span what belongs to the
heading. ==The map uses that one tool for a full site.== The site name spans the sections, each section
spans its subsections, and the pages of a subsection become a row of ticks.

![Before. A header with a menu button and nothing else](/images/projects/map-before.png)
![After. The same page with the full map above the title](/images/projects/map-after.jpg)

<aside>**Spanner.** In a table, a heading that spans two or more columns. It is on a rule that spans them. The map is made of spanners.</aside>

## The proof | What you can examine

- **0** clicks to see the full site on a large screen
- **3** levels: sections, subsections and pages
- **66** pages in the longest row of ticks of this site

==Each entry is a plain link, thus the map operates without JavaScript.== The current place changes only
its colour, thus the layout is the same on each page.

The [glossary](../../03-reference/01-glossary/) of this site has 66 pages: open it to see that row.
