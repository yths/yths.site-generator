---
layout: project
promise: A folder of Markdown becomes a fast site that loads nothing from a different location.
kind: Case study
date: 2026-12-04
image: /images/projects/generator-hero.jpg
image_alt: An essay page of this site in the dark mode, with the map of the site above the title
cta_label: Get the code
cta_url: https://github.com/yths/yths.site-generator
cta_note: Opens github.com/yths/yths.site-generator
secondary_label: Read the example site
secondary_url: /index.md
---

# yths-site-generator

This page uses the project layout. An essay explains an idea. A project page persuades a reader to go
to a different place, where the project is. Compare it with [an essay of this site](../../01-notes/03-series/03-part-3.md).

## The problem | Why it exists

A personal site frequently has more than its text: a framework, a theme from a store, a font from a
service, a script for a menu. Each of these is a request to a different server, and each can be slow or
can stop. ==A page that waits for a different site is only as fast and as durable as that site.==

The writer pays two times: the writer waits for the installation of a build tool, and the readers wait
for the page.

## The idea | How it answers that

The folder structure is the site. Each Markdown file is a page, each folder is a part of the navigation,
and the colours and the font come from one theme folder. ==Each page is one HTML file that
contains its style, thus the browser shows it after one request.==

The generator does a check of all content before it writes a file. A broken link, a missing image or a
page without a title stops the build, and the message gives the file and the problem.

<aside>**Theme.** The colours and the font come from a theme folder with two files. The generator invents none of its own.</aside>

## The proof | What you can examine

- **1** request to show a page
- **0** files from other sites
- **3** runtime dependencies

==This site is the proof: it is the example of the generator, and the build makes it from the folder
`example/` of the repository.== Each page also operates without JavaScript, and on a phone.

> Nothing on the page is decoration. An addition must have one of these functions, or it must go.
>
> — The design notes of the essay and the project pages

![Phone. An essay with its thesis](/images/projects/phone-essay.jpg)
![Dark. The same design in the dark mode](/images/projects/phone-dark.jpg)
![Map. The map of the site, open](/images/projects/phone-map.jpg)
