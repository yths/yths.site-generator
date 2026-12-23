"""Relative links between the files of the site, and the address of a page on the web."""

import posixpath
from pathlib import PurePosixPath
from urllib.parse import quote


def href(page: PurePosixPath, target: PurePosixPath) -> str:
    """The relative URL from ``page`` to ``target``. The two are paths relative to the site root."""
    return quote(posixpath.relpath(str(target), str(page.parent)))


def root(page: PurePosixPath) -> str:
    """The relative path from ``page`` to the site root: empty, or ``../`` for each folder."""
    return "../" * len(page.parent.parts)


def address(url: str, page: PurePosixPath) -> str:
    """The address of ``page`` on the web. ``url`` is the address of the site, with ``/`` at the end.

    An index page has the address of its folder: ``guide/index.html`` is ``guide/``.
    """
    if page.name != "index.html":
        return url + quote(str(page))
    return url + (quote(str(page.parent)) + "/" if page.parent.parts else "")
