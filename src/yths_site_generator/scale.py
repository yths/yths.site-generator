"""The measures that the spanner navigation and the layouts share.

The navigation, the essay layout and the project layout are fixed designs.
They take each space and each rule from this one scale, thus the same
element has the same measure in each of them:

- ``--pad-x``: the left and the right edge of the page. The navigation and
  the content start on the same line.
- ``--gap-block``: the space between the blocks of the head of a page (the
  title, the thesis or the promise, the map of the parts), the space above
  the title, and the padding of a filled block.
- ``--gap-part``: the space above each part, above the closing block, above
  the previous and the next page, and below the page.
- ``--gap-1`` to ``--gap-6``: the fixed steps for all other spaces. A text
  under a rule is ``--gap-3`` away from it, and a small text ``--gap-2``.
- ``--line``: a thin rule. ``--line-thick``: a rule that starts a part or
  ends the page. ``--outline``: the outline of the element with the focus,
  and of a filled block on paper.
- ``--small``: the size of labels, captions, notes and of the navigation.

The list navigation does not use the scale, and the content of the plain
layout does not: they have no design. Below the spanner navigation, the plain
layout takes only its frame from the scale: the edges of the page, and the
space above and below the content.
"""

#: The scale as custom properties of the root element.
CSS = """\
:root{--pad-x:clamp(20px,4vw,56px);--gap-block:clamp(24px,3.4vw,44px);--gap-part:clamp(40px,6vw,80px);\
--gap-1:4px;--gap-2:8px;--gap-3:12px;--gap-4:16px;--gap-5:24px;--gap-6:48px;--line:1px;--line-thick:4px;\
--outline:2px;--small:.8125rem}
"""
