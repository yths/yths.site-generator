"""The errors that a user can cause and correct."""

from collections.abc import Sequence


class BuildError(Exception):
    """The build cannot make the site from its content or its theme.

    The build raises it and writes no site, because the site is not correct. Each problem names
    the file that causes it and what to change.
    """

    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems: tuple[str, ...] = (problems,) if isinstance(problems, str) else tuple(problems)
        super().__init__("\n".join(self.problems))
