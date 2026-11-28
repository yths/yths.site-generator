"""Relative links between the files of the site."""

import posixpath
from pathlib import PurePosixPath
from urllib.parse import quote


def href(page: PurePosixPath, target: PurePosixPath) -> str:
    """The relative URL from ``page`` to ``target``. Both are paths relative to the site root."""
    return quote(posixpath.relpath(str(target), str(page.parent)))


def root(page: PurePosixPath) -> str:
    """The relative path from ``page`` to the site root: empty, or ``../`` for each folder."""
    return "../" * len(page.parent.parts)
