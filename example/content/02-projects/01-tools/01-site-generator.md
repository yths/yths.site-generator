---
layout: project
promise: A folder of Markdown becomes a fast site, with nothing loaded from elsewhere.
kind: Case study
date: 4 December 2026
image: /images/projects/generator-hero.jpg
image_alt: An essay page of this site in the dark mode, with the map of the site above the title
cta_label: Get the code
cta_url: https://github.com/yths/yths.site-generator
cta_note: Opens github.com/yths/yths.site-generator
secondary_label: Read the example site
secondary_url: /index.md
---

# yths-site-generator

This page uses the project layout. An essay explains an idea; a project page persuades a reader to go
somewhere else, where the project lives. Compare it with [an essay of this site](../../01-notes/03-series/03-part-3.md).

## The problem | Why it exists

A personal site often needs more than the writing in it: a framework, a theme from a store, a font from a
service, a script to make a menu work. Each of these is a request to another server, and each can be slow
or go away. ==A page that waits for another site is only as fast and as durable as that site.==

The writer pays twice. They wait for a build tool to install, and their readers wait for the page.

## The idea | How it answers that

The folder structure is the site. Each Markdown file is a page, each folder is a part of the navigation,
and the colours and the font come from one theme folder. ==Each page is one HTML file with its style
inside it, so the browser needs one request to show it.==

The generator checks everything before it writes anything. A broken link, a missing image or a page
without a title stops the build, with the file and the problem.

<aside>**Theme.** The colours and the font come from a bundle in the format of yths.dot-files. The generator invents none of its own.</aside>

## The proof | What can be checked

- **1** request to show a page
- **0** files from other sites
- **3** runtime dependencies

==The site you are reading is the proof: it is the example of the generator, built from the folder
`example/` of the repository.== Each page also works without JavaScript, and on a phone.

> Nothing on the page is decorative. Additions should fit one of these roles or be left out.
>
> — The design notes of the essay and the project pages

![Phone. An essay with its thesis](/images/projects/phone-essay.jpg)
![Dark. The same design in the dark mode](/images/projects/phone-dark.jpg)
![Map. The map of the site, open](/images/projects/phone-map.jpg)
