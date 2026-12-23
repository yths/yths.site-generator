---
layout: project
promise: One theme folder gives every page its colours and its font.
kind: Format
cta_label: See the format
cta_url: https://github.com/yths/yths.site-generator#theme
cta_note: Opens the README on github.com
closing: The README of the generator tells the format.
---

# A theme in two files

This page has no main image, no date and no second link: each is optional, and the layout closes up
without them.

## The problem | Why it exists

A design often has its colours in many places: one in the style of the navigation, one in the style of a
heading, one in a button. Change the look, and you change it in ten places, and some of them drift.
==Colours that are set in ten places are ten themes, not one.==

## The idea | One file for each concern

A theme is a folder with two files. `config.json` names the font and its size. `palette.json` gives the
colours of the light mode and of the dark mode, each as the same set of named tokens. ==A style reads the
tokens by their meaning, not by their colour,== so `highlight` is the point and `foreground_muted` is a
label, in every theme.

![Light. The 24 colours of the light mode of this site](/images/projects/palette-light.png)
![Dark. The 24 colours of the dark mode](/images/projects/palette-dark.png)

## The proof | What can be checked

- **24** colours in each mode
- **2** modes: light and dark
- **2** files in a theme folder

This site uses seven of the tokens; [About this site](../../04-about-this-site/index.md) tells which, and
what each one does.
