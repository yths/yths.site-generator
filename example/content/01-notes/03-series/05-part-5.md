---
thesis: A page that moves while it loads breaks the trust of the reader before they begin.
author: A. Writer
date: 27 November 2026
---

# Pages that do not move

You start to read, and the text jumps down by half a screen. An image has arrived above it, or an
advertisement, or a font. You find your place again, and it jumps again. Few things on the web feel as
careless, and few are as easy to prevent.

## Why pages jump

A browser shows a page before all of its files have arrived. That is good: the reader sees text sooner.
But each file that arrives late can change the layout. ==An image without a known size takes no space
until it arrives, and then pushes everything below it down.== A web font that arrives late can change the
width of every line, and so the height of every paragraph.

![Two pages: on the left, text moves down when an image arrives; on the right, a box keeps the space](../../images/layout-shift.png "Left: the image arrives late and pushes the text. Right: the space is kept from the start.")

<aside>**Layout shift.** A movement of visible content that the reader did not cause, for example by an image that loads late.</aside>

## Keeping the space

The cure for images is old and simple: give each image its width and height in the HTML. The browser then
keeps a box of the right shape before the image arrives, and nothing moves when it does.

```html
<img src="dusk.jpg" alt="Hills under an evening sky"
     width="1600" height="900" loading="lazy" decoding="async">
```

This generator reads the size from each image file and writes it into the page, so the writer never has to.
It also adds `loading="lazy"`, so an image far down the page loads only when the reader comes near it.

### Fonts and other late arrivals

A font is harder, because the browser cannot know its widths before it has it. Three habits help:

1. Put the font files on the same site, so they arrive as fast as the page.
2. Tell the browser early which font file it will need, so it starts to load it at once.
3. Choose a fallback font with similar widths, so the swap moves the text as little as possible.

## Fewer requests, less waiting

The fastest file is the one the browser does not have to request. Each page of this site has its style
and its small scripts inside it, so a page needs one request to show, and none of it comes from another
site. ==A page that has all it needs in one file cannot wait for a slow server somewhere else.==

None of this is visible when it works. The reader opens the page, the text is there, and it stays where it
is. That is the point of the whole series: ==a quiet page is not one with less in it, but one that never
makes the reader work to find their place.==
