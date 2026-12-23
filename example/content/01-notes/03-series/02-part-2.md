---
thesis: A column of text must be so narrow that the eye finds the next line immediately.
author: A. Writer
date: 2026-11-09
---

# The measure of a line

Typographers call the length of a line the *measure*. It is one of the oldest settings in typography. On
the web, it is frequently incorrect, because a column of text can be as wide as the screen.

![Grey lines in three columns: a narrow one, a medium one in black, and a wide one](../../images/measure.png "Too narrow, correct and too wide. The middle column has approximately 66 characters on a line.")

## Why long lines make the reader tired

At the end of each line, the eye goes back to the start of the next line. This movement, the *return
sweep*, is fast, but it has a cost. On a long line, the eye moves a long distance and can come to the
incorrect line. The reader then reads a line two times or misses one, and must stop to find the correct
place.

==The longer the line, the more frequently the return sweep fails.== A reader does not see each failure,
but feels the result. A wide page is more difficult to read than a narrow page with the same words.
Frequently, the reader cannot tell the cause.

Short lines also have a cost. When a line has only three or four words, the eye goes back so frequently
that the rhythm of the sentence breaks. There are more hyphens and more irregular gaps. Text in a narrow
column reads as a list.

<aside>**Return sweep.** The movement of the eye from the end of one line to the start of the next.</aside>

## The usual range

Most guides give a range of 45 to 75 characters on a line, with approximately 66 as the best value for
continuous text. The numbers are different from source to source, but the advice is the same:

| Characters on a line | Effect |
|---|---|
| less than 40 | The rhythm breaks. There are many hyphens and short lines. |
| 45 to 75 | Easy to read as continuous text. |
| more than 90 | The return sweep fails. The reader loses the correct place. |

These numbers are for body text. Captions, notes and labels can be narrower, because the reader reads
only a small number of lines of them. A headline can be wider, because the reader reads it one time and
not line by line.

### Measure in a responsive page

A web page does not know the width of the screen before it shows. The solution is a maximum measure in
units that grow with the text. On a small screen, the column gets narrower. ==A measure in `em` or `rem`
stays correct when the reader makes the text larger.== A measure in pixels does not: the text grows, and
the line holds a smaller number of words.

## The width that stays

On a large screen, a narrow column leaves space on each side. That space is not waste. It can hold the
notes that belong to the text, as the margin of a book does. It can also stay empty and make the page
calm.

Do not fill the space with a wider column. ==Space adjacent to the text has a low cost. Attention that
long lines lose has a high cost.== The page that you read now keeps its column at approximately forty
`rem`. It puts its notes in the margin when there is space for them, and below their part when there is
not.
