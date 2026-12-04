# First note

This page shows the inline elements and the blocks of Markdown, without front matter. A page without a
thesis, without highlights and without `## ` parts still gets the essay layout: the title, the reading
time and the text.

A paragraph can have *emphasis*, **strong text**, ***both***, ~~deleted text~~, `inline code` and a
[link to the lists of the second note](02-second.md#lists). A line can end with two spaces  
to make a line break in the same paragraph.

## Code

A fenced code block keeps its spaces and lines. A long line scrolls inside the block, and the page does
not get wider:

```python
def reading_time(words: int, words_per_minute: int = 230) -> int:
    """The minutes to read a page, at least one."""
    return max(1, round(words / words_per_minute))


print(reading_time(1200))  # 5 — and this comment is long so that the line is wider than the column of text
```

An indented block is code too:

    yths-site-generator build --config example/site.toml --out out

## A table

| Token | Use on this site | Example |
|---|---|---|
| `background` | the ground of the page | the paper |
| `foreground` | the text | the ink |
| `foreground_muted` | labels, captions and notes | a pencil |
| `highlight` | the thesis, key sentences and the current place | a marker |

### A heading of the third level

A `### ` heading is a heading inside a part. It does not start a new part, and it does not get a number.

## Quotations and rules

> A quotation. It can have more than one paragraph.
>
> Raw HTML such as <b>this</b> shows as text, so the page stays valid.

A thematic break follows:

---

The text after the break continues the same part.

## Footnotes

A sentence can have a footnote,[^first] and more than one.[^second] The notes are at the end of the page,
each with a link back to its reference.

[^first]: The first footnote.
[^second]: The second footnote. It can have `code` and a [link](02-second.md).
