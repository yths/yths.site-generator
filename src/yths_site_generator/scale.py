"""The measures that the map navigation and the layouts share.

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
  below a rule is ``--gap-3`` away from it, and a small text ``--gap-2``.
- ``--line``: a thin rule. ``--line-thick``: a rule that starts a part or
  ends the page. ``--outline``: the outline of the element with the focus,
  and of a filled block on paper.
- ``--small``: the size of labels, captions, notes and of the navigation.

The list navigation does not use the scale, and the content of the plain
layout does not: they have no design. Below the map navigation, the plain
layout takes only its frame from the scale: the edges of the page, and the
space above and below the content.
"""

from yths_site_generator import assets

#: The scale as custom properties of the root element.
CSS = assets.css("scale") + "\n"
