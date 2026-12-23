# Figures

The generator reads the width and the height of each PNG, GIF, JPEG and WebP image, and writes them into
the page. Thus the browser keeps the space for an image before the image arrives, and the text does not
move. Each image also loads only when it comes near the screen.

![Two pages. On the left, text moves down when an image comes. On the right, a box keeps the space](../images/layout-shift.png "With its size, an image keeps its space (right). Without it, the text moves when the image arrives (left).")

## Photographs

A JPEG is the format for a photograph. This one is wider than the column, thus it gets the width of the
column, and its height follows.

![Hills in four layers under an evening sky with a pale sun](../images/dusk.jpg "A JPEG file of 1600 × 900 pixels and 23 KB. In the site: a WebP file of 11 KB.")

<aside>**Size.** Make each image a maximum of two times as wide as the column. A larger file only makes the page slower.</aside>

## Other formats

WebP is smaller than JPEG for the same quality, and all current browsers show it. Thus, with the setting
`image_format = "webp"`, the site contains each PNG, GIF and JPEG image as a WebP file. The condition
is that the file is smaller and shows the same picture. The files of the writer do not change, and each link follows the new
name. ==The picture stays, only the file gets smaller.==

![Lines on paper with fibres](../images/paper.webp "A WebP file of 1200 × 600 pixels. The site contains it as it is.")

GIF and PNG are for drawings with a small number of colours. A small image stays small: the generator does not make an
image larger than its file. As WebP, such an image keeps each pixel: the build compares the two.

![A grid of black dots of different sizes, with one orange dot](../images/dots.gif "A GIF file of 600 × 300 pixels and 3.3 KB. In the site: WebP, 0.7 KB, with the same pixels.")

![Five panels of text from light grey to black](../images/contrast.png "A PNG file of 1200 × 300 pixels with 16 colours and 1.8 KB. In the site: WebP, 0.5 KB, with the same pixels.")

## Alternative text

An alternative text is necessary for each image: the words between `[` and `]`. A screen reader reads it, and the
browser shows it if the image cannot load. Describe what the image shows, not what it is:

| Weak | Better |
|---|---|
| `![image](dusk.jpg)` | `![Hills in four layers under an evening sky](dusk.jpg)` |
| `![chart](contrast.png)` | `![Five panels of text from light grey to black](contrast.png)` |
