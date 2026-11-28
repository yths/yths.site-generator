"""Errors a user can cause and fix."""

from collections.abc import Sequence


class BuildError(Exception):
    """The site cannot be built from its content or its theme.

    Raised instead of writing a site that is not correct. Each problem names
    the file that causes it and what to change.
    """

    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems: tuple[str, ...] = (problems,) if isinstance(problems, str) else tuple(problems)
        super().__init__("\n".join(self.problems))
