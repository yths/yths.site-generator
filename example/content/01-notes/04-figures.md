# Figures

The generator reads the width and the height of each PNG, GIF, JPEG and WebP image, and writes them into
the page. Thus the browser keeps the space for an image before the image arrives, and the text does not
move. Each image also loads only when it comes near the screen.

![Two pages: on the left, text moves down when an image arrives; on the right, a box keeps the space](../images/layout-shift.png "With its size, an image keeps its space (right). Without it, the text moves when the image arrives (left).")

## Photographs

A JPEG is the format for a photograph. This one is wider than the column, so it gets the width of the
column, and its height follows.

![Hills in four layers under an evening sky with a pale sun](../images/dusk.jpg "JPEG: 1600 × 900 pixels, 23 KB.")

<aside>**Size.** Make each image no wider than two times the width of the column. A larger file only makes the page slower.</aside>

## Other formats

WebP is smaller than JPEG for the same quality, and all current browsers show it.

![Lines on paper with fibres](../images/paper.webp "WebP: 1200 × 600 pixels.")

GIF and PNG are for drawings with few colours. A small image stays small: the generator does not make an
image larger than its file.

![A grid of black dots of different sizes, with one orange dot](../images/dots.gif "GIF: 600 × 300 pixels.")

![Five panels of text from light grey to black](../images/contrast.png "PNG: 1200 × 300 pixels, 16 colours, 2 KB.")

## Alternative text

Each image needs an alternative text: the words between `[` and `]`. A screen reader reads it, and the
browser shows it if the image cannot load. Describe what the image shows, not what it is:

| Weak | Better |
|---|---|
| `![image](dusk.jpg)` | `![Hills in four layers under an evening sky](dusk.jpg)` |
| `![chart](contrast.png)` | `![Five panels of text from light grey to black](contrast.png)` |
