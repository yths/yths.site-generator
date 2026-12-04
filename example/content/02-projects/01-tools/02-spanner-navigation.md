---
layout: project
promise: Show the whole site, quietly, on every page.
kind: Component
date: 20 November 2026
image: /images/projects/spanner-hero.jpg
image_alt: A phone with the map of this site open under the site name
cta_label: Read the source
cta_url: https://github.com/yths/yths.site-generator/blob/main/src/yths_site_generator/navigation.py
cta_note: Opens the navigation module on github.com
secondary_label: Read the essay on the same idea
secondary_url: ../../01-notes/03-series/03-part-3.md
closing: The navigation is part of the generator, and each site gets it.
---

# Spanner: a menu that hides nothing

## The problem | Why it exists

A site with forty pages usually shows a visitor five words and a button. Everything else is a guess.
==People cannot choose what they cannot see.==

Hiding the structure also makes every other element work harder: bigger labels, louder colours, more
animation, all to say what a visible map would have said for free.

## The idea | How it answers that

Tables solved this long ago: put the heading on a rule and let the rule span what belongs to it.
==Spanner applies that one device to a whole site.== The site name spans the sections, each section spans
its subsections, and the pages inside become a row of ticks.

![Before. A header with a menu button and nothing else](/images/projects/spanner-before.png)
![After. The same page with the whole map above the title](/images/projects/spanner-after.jpg)

<aside>**Spanner.** In table design, a heading that stretches across several columns, set on a rule that spans them.</aside>

## The proof | What can be checked

- **0** clicks to see the whole site on a large screen
- **3** levels: sections, subsections and pages
- **60** pages in a row of ticks before it becomes a slider

==Every entry is a plain link, so the map works with JavaScript switched off.== The current place only
changes colour, so the layout is the same on every page.

The [glossary](../../03-reference/01-glossary/) of this site has 66 pages: open it to see the slider.
