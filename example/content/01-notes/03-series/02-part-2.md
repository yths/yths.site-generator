---
thesis: A column of text should be narrow enough that the eye finds the next line without searching.
author: A. Writer
date: 9 November 2026
---

# The measure of a line

Typographers call the length of a line the *measure*. It is one of the oldest settings in the trade, and
one of the most often wrong on the web, where a column of text can stretch to the width of any screen.

![Grey lines in three columns: a narrow one, a medium one in black, and a wide one](../../images/measure.png "Too narrow, comfortable and too wide. The middle column has about 66 characters on a line.")

## Why lines get tiring

At the end of each line, the eye jumps back to the start of the next. This jump, the *return sweep*, is
fast but not free. On a long line, the eye travels far, and it can land on the wrong line: the reader
reads a line twice or skips one, and must stop to find their place.

==The longer the line, the more often the return sweep misses.== A reader does not notice each miss, but
they feel the result. A wide page feels harder to read than a narrow one with the same words, and the
reader often cannot say why.

Short lines have a cost too. When a line holds only a few words, the eye returns so often that the rhythm
of the sentence breaks. Hyphens and ragged gaps multiply. Text in a narrow column reads like a list.

<aside>**Return sweep.** The movement of the eye from the end of one line to the start of the next.</aside>

## The usual range

Most guides give a range of 45 to 75 characters on a line, with about 66 as the ideal for continuous
text. The numbers vary from source to source, but the shape of the advice does not:

| Characters on a line | Effect |
|---|---|
| fewer than 40 | The rhythm breaks; many hyphens and short lines. |
| 45 to 75 | Comfortable for continuous reading. |
| more than 90 | The return sweep misses; readers lose their place. |

These figures are for body text. Captions, notes and labels can be narrower, because the reader reads
only a few lines of them. A headline can be wider, because it is read once and not line by line.

### Measure in a responsive page

A web page does not know the width of the screen in advance. The answer is to set a maximum measure, in
units that grow with the text, and to let the column get narrower on a small screen. ==A measure in `em`
or `rem` stays correct when the reader makes the text larger.== A measure in pixels does not: the text
grows, and the line holds fewer and fewer words.

## The width that is left

On a large screen, a narrow column leaves space on each side. That space is not waste. It can hold the
notes that belong to the text, like the margin of a book, or it can stay empty and give the page calm.

What a page should not do is fill the space by widening the column. ==Space beside the text is cheap;
attention lost to long lines is not.== The page in front of you keeps its column at about forty `rem`,
and puts its notes in the margin when there is room for them, and below their part when there is not.
