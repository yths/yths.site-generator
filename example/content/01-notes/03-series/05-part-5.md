---
thesis: A page that moves while it loads breaks the trust of the reader before the first word.
author: A. Writer
date: 2026-11-27
---

# Pages that do not move

You start to read, and the text moves down by half a screen. An image came above it, or an
advertisement, or a font. You find your place again, and the text moves again. This is a careless
effect, and it is easy to prevent.

## Why pages move

A browser shows a page before it has all files of the page. That is good: the reader sees text earlier.
But each file that comes late can change the layout. ==An image without a known size uses no space until
it comes. Then it pushes all content below it down.== A web font that comes late can change the width of
each line, and thus the height of each paragraph.

![Two pages. On the left, text moves down when an image comes. On the right, a box keeps the space](../../images/layout-shift.png "Left: the image comes late and pushes the text. Right: the page keeps the space from the start.")

<aside>**Layout shift.** A movement of visible content that the reader did not cause, for example when an image loads late.</aside>

## Keep the space

The solution for images is old and simple: give each image its width and its height in the HTML. The
browser then keeps a box of the correct shape before the image comes. Nothing moves when it comes.

```html
<img src="dusk.jpg" alt="Hills under an evening sky"
     width="1600" height="900" loading="lazy" decoding="async">
```

This generator reads the size from each image file and writes it into the page. Thus the writer does not
do this work. The generator also adds `loading="lazy"`. Thus an image far down the page loads only when
the reader comes near it.

### Fonts and other late files

A font is more difficult, because the browser does not know its widths before it has the font. Three
rules help:

1. Put the font files on the same site. Then they come as fast as the page.
2. Tell the browser early which font file is necessary. Then it starts to load the file immediately.
3. Select a fallback font with almost the same widths. Then the change of font moves the text only a
   small distance.

## One request, no delay

The fastest file is a file that the browser does not request. Each page of this site contains its style
and its small scripts. Thus a page shows after one request, and no part of it comes from a different
site. ==A page that has all its parts in one file cannot wait for a slow server at a different
location.==

None of this is visible when it operates correctly. The reader opens the page, the text is there, and it stays there.
That is the point of the full series: ==a quiet page does not have less content. It is a page on which
the reader finds the correct place without work.==
