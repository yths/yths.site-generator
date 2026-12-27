"""The parameters that the user sets.

Each parameter is a decision about the site that the generator cannot make.
There are no hidden defaults. A configuration is complete, or the generator rejects it.
Each parameter has a proposed value, which the interactive mode offers and the
user confirms or replaces.

The colours and the font family are not parameters here. They come from the
theme that the parameter ``theme`` names.
"""

import re
import tomllib
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

#: The default name of the configuration file.
CONFIG_NAME = "site.toml"

#: The CSS generic families that can follow the theme family.
GENERIC_FAMILIES = ("serif", "sans-serif", "monospace", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace")

#: The kinds of site navigation. ``map`` shows each section and subsection of the site, with the pages of the current
#: subsection as a row of ticks. ``list`` is a plain list of the top-level pages and sections.
NAVIGATIONS = ("map", "list")

#: The layouts of a page. ``essay`` shows the thesis, a map of the parts, numbered
#: parts with margin notes, and the next page. ``project`` presents a project at a different location: the
#: promise adjacent to the main image, numbered parts with facts, image rows and quotes, and one link to the
#: project. ``plain`` shows the content as it is.
LAYOUTS = ("essay", "project", "plain")

#: What the site does with the images. ``webp`` converts each PNG, GIF and JPEG image to WebP if the result
#: is smaller and shows the same picture. ``original`` copies each image as it is.
IMAGE_FORMATS = ("webp", "original")

#: The values of the CSS property ``font-style`` that a font file can have.
FONT_STYLES = ("normal", "italic", "oblique")

# The address of a site: http or https, a host, an optional path, and / at the end.
_URL = re.compile(r"https?://[^\s/?#]+(/[^\s?#]*)?/")

# A BCP 47 language tag: a primary subtag, then optional subtags.
_LANGUAGE = re.compile(r"[A-Za-z]{2,8}(-[A-Za-z0-9]{1,8})*")


class ConfigError(ValueError):
    """The configuration is incomplete or not valid."""


@dataclass(frozen=True)
class FontFile:
    """One font file of the theme family: a WOFF2 file and the face that it contains."""

    path: str
    weight: int
    style: str

    def __post_init__(self) -> None:
        if not self.path.endswith(".woff2"):
            raise ConfigError(f"font_files: {self.path!r} is not a .woff2 file")
        if type(self.weight) is not int or not 1 <= self.weight <= 1000:
            raise ConfigError(f"font_files: the weight of {self.path!r} must be an integer from 1 to 1000")
        if self.style not in FONT_STYLES:
            raise ConfigError(f"font_files: the style of {self.path!r} must be one of {', '.join(FONT_STYLES)}")


type Value = str | bool | int | tuple[FontFile, ...]


def _font_files(value: object) -> tuple[FontFile, ...]:
    if not isinstance(value, (list, tuple)):
        raise ConfigError(f"font_files must be a list of tables, got {value!r}")
    result = []
    for item in value:
        if isinstance(item, FontFile):
            result.append(item)
            continue
        if not isinstance(item, dict) or set(item) != {"path", "weight", "style"}:
            raise ConfigError(f"each entry of font_files must have exactly path, weight and style, got {item!r}")
        if not isinstance(item["path"], str) or not isinstance(item["style"], str):
            raise ConfigError(f"font_files: path and style must be strings, got {item!r}")
        result.append(FontFile(item["path"], item["weight"], item["style"]))
    return tuple(result)


@dataclass(frozen=True)
class Parameter:
    """One parameter: its proposed value and the text that explains it."""

    name: str
    proposed: Value
    question: str
    effect: str
    choices: tuple[str, ...] | None = None
    pattern: re.Pattern[str] | None = None
    #: For a text with a pattern: a sentence that tells the correct form.
    form: str = ""
    #: For a text template: the names that it must contain, each as ``{name}``.
    placeholders: tuple[str, ...] = ()
    #: For a number: the smallest and the largest value.
    limits: tuple[int, int] | None = None
    #: For a text: true if it can be empty. An empty text tells that the site does not have the thing.
    optional: bool = False

    def check(self, value: object) -> Value:
        """Return ``value`` if it is valid for this parameter, or raise :class:`ConfigError`."""
        if isinstance(self.proposed, tuple):
            return _font_files(value)
        if isinstance(self.proposed, bool):
            if type(value) is not bool:
                raise ConfigError(f"{self.name} must be true or false, got {value!r}")
            return value
        if isinstance(self.proposed, int):
            assert self.limits is not None
            low, high = self.limits
            if type(value) is not int or not low <= value <= high:
                raise ConfigError(f"{self.name} must be an integer from {low} to {high}, got {value!r}")
            return value
        if not isinstance(value, str):
            raise ConfigError(f"{self.name} must be a string, got {value!r}")
        if not value.strip():
            if self.optional:
                return ""
            raise ConfigError(f"{self.name} must not be empty")
        if self.choices is not None and value not in self.choices:
            raise ConfigError(f"{self.name} must be one of {', '.join(self.choices)}, got {value!r}")
        if self.pattern is not None and not self.pattern.fullmatch(value):
            raise ConfigError(f"{self.name} is not valid: {value!r}. {self.form}")
        if self.placeholders:
            names = ", ".join("{" + name + "}" for name in self.placeholders)
            try:
                value.format(**dict.fromkeys(self.placeholders, 0))
            except (KeyError, IndexError, ValueError) as error:
                raise ConfigError(f"{self.name} can contain only {names}, got {value!r}") from error
            missing = [name for name in self.placeholders if "{" + name + "}" not in value]
            if missing:
                raise ConfigError(f"{self.name} must contain {names}, got {value!r}")
        return value


#: Each parameter, in the sequence of the questions and of the file.
PARAMETERS: tuple[Parameter, ...] = (
    Parameter(
        "title",
        "Site",
        "Name of the site",
        "The name is in the title of each page and in the header of each page.",
    ),
    Parameter(
        "language",
        "en",
        "Language of the content, as a BCP 47 tag",
        "The tag is the lang attribute of each page. Screen readers and hyphenation use it.",
        pattern=_LANGUAGE,
        form="Write a tag such as en or de-CH.",
    ),
    Parameter(
        "url",
        "",
        "Address of the site on the web, with / at the end, or empty",
        "For example https://example.org/. With an address, each page names its address and its preview "
        "image, and the site gets feed.xml (the pages with a date), sitemap.xml and 404.html. Empty: the "
        "site has none of these, for example a site that is only on a disk.",
        pattern=_URL,
        form="Write an http or https address with / at the end, for example https://example.org/.",
        optional=True,
    ),
    Parameter(
        "github_pages",
        False,
        "Make the site ready for GitHub Pages",
        "The site then gets the file .nojekyll: GitHub Pages publishes each file as it is. The address in url "
        "can be your own domain without a path, for example https://example.org/. Then the site also gets the "
        "file CNAME with the name of that domain. Select no for each other server.",
    ),
    Parameter(
        "content",
        "content",
        "Folder with the Markdown files, relative to this file",
        "Each .md file becomes a page. The site contains each other file as it is.",
    ),
    Parameter(
        "theme",
        "theme",
        "Folder of the theme, relative to this file",
        "The folder has config.json (the font) and palette.json (the colours). The README tells the format.",
    ),
    Parameter(
        "output",
        "out",
        "Folder for the site, relative to this file",
        "The build command writes the site into this folder. GitHub Pages publishes the folder docs of a "
        "repository: use docs for such a site. The option --out of the build command replaces this value for "
        "one build.",
    ),
    Parameter(
        "footer",
        "",
        "Markdown file with the text at the end of each page, relative to the content folder, or empty",
        "For example _footer.md: a name that starts with _ is not a page of the site. Write there who makes "
        "the site, the licence, and the links to the contact, the imprint and the privacy page. The text "
        "cannot have a heading.",
        optional=True,
    ),
    Parameter(
        "icon",
        "",
        "PNG image for the icon of the site, relative to the content folder, or empty",
        "Empty: the icon is a square in the highlight colour of the theme. With an image, for example "
        "_icon.png: the icon is that image. It must be a square of 512 px or more. A name that starts with _ "
        "is not a file of the site. The site gets favicon.ico, the icons for the home screen of a phone and "
        "manifest.webmanifest.",
        optional=True,
    ),
    Parameter(
        "font_fallback",
        "sans-serif",
        "Generic font family after the theme family",
        "The browser uses this family if it does not have the theme family.",
        choices=GENERIC_FAMILIES,
    ),
    Parameter(
        "font_files",
        (),
        "WOFF2 files of the theme family, relative to this file",
        'Each entry is { path = "fonts/x.woff2", weight = 400, style = "normal" }. '
        "The site contains the files. Without files, the browser uses an installed font.",
    ),
    Parameter(
        "image_format",
        "webp",
        "Format of the images in the site",
        "webp converts each PNG, GIF and JPEG image to WebP, which all current browsers show. The picture stays "
        "the same: a PNG or GIF image keeps each pixel, and a JPEG image gets the quality of image_quality. An "
        "image stays as it is if WebP is not smaller or cannot show it in the same manner. The links in the "
        "pages follow the new file names. original copies each image as it is.",
        choices=IMAGE_FORMATS,
    ),
    Parameter(
        "image_quality",
        90,
        "Quality of a WebP image that comes from a JPEG image, from 1 to 100",
        "A higher value keeps more of the picture and gives a larger file. Only image_format = webp uses this "
        "setting, and only for JPEG images.",
        limits=(1, 100),
    ),
    Parameter(
        "preview_cards",
        True,
        "Make a preview image for each page",
        "A messenger or a social network that shows a link to a page shows this image: the title and the "
        "thesis of the page on the highlight colour. Each page adds one PNG file to the site. Only a site "
        "with url has preview images.",
    ),
    Parameter(
        "navigation",
        "map",
        "Kind of site navigation",
        "map shows each section and subsection, and the pages of the current subsection as a row of ticks. "
        "On a phone, the map opens from the current path. list is a plain list of the top-level pages.",
        choices=NAVIGATIONS,
    ),
    Parameter(
        "navigation_sticky",
        True,
        "Keep the map navigation at the top of the window while the page scrolls",
        "The navigation then always uses a part of the height of the window. It does not stay at the top in a "
        "window lower than 560 px or without JavaScript. The list navigation does not use this setting.",
    ),
    Parameter(
        "navigation_title_case",
        True,
        "Show each word of the map navigation with a capital first letter",
        "The titles in the content do not change: 'About this site' shows as 'About This Site' in the navigation "
        "only. The name of the site stays as you write it. Select no for a language that does not write titles "
        "in this manner, for example German. The list navigation does not use this setting.",
    ),
    Parameter(
        "label_navigation",
        "Site",
        "Name of the navigation for a screen reader, in the language of the content",
        "A screen reader tells this name when the reader goes to the navigation. The name is not visible.",
    ),
    Parameter(
        "label_browse",
        "Browse",
        "Text of the map button on a phone when the page is not in a section, in the language of the content",
        "Only the map navigation uses this text.",
    ),
    Parameter(
        "label_previous",
        "Previous",
        "Word for the previous page, in the language of the content",
        "Only the map navigation uses this word.",
    ),
    Parameter(
        "label_next",
        "Next",
        "Word for the next page, in the language of the content",
        "Only the map navigation uses this word.",
    ),
    Parameter(
        "layout",
        "essay",
        "Layout of a page",
        "essay shows the thesis, a map of the parts, numbered parts (one for each "
        "'## ' heading) with margin notes, and the next page. project presents a project at a different location. "
        "It shows the promise adjacent to the main image, and numbered parts with facts, image rows and quotes. "
        "It ends with one link to the project. plain shows the content as it is. A page can select a different "
        "layout in its front matter.",
        choices=LAYOUTS,
    ),
    Parameter(
        "label_short_version",
        "The short version",
        "Heading of the thesis of a page, in the language of the content",
        "Only the essay layout uses this text.",
    ),
    Parameter(
        "label_contents",
        "On this page",
        "Name of the map of the parts of a page, for screen readers",
        "The essay and the project layout use this text.",
    ),
    Parameter(
        "label_position",
        "{index} of {count}",
        "Position of a page in its subsection",
        "The essay and the project layout use this text. {index} is the position, {count} the number of pages.",
        placeholders=("index", "count"),
    ),
    Parameter(
        "label_promise",
        "The promise",
        "Heading of the promise of a project page, in the language of the content",
        "Only the project layout uses this text.",
    ),
    Parameter(
        "label_get",
        "Get it",
        "Heading of the closing block of a project page, with the link to the project",
        "Only the project layout uses this text.",
    ),
    Parameter(
        "label_get_subtitle",
        "Where it lives",
        "Subtitle of the closing block in the map of the parts of a project page",
        "Only the project layout uses this text.",
    ),
    Parameter(
        "label_closing",
        "The project itself lives outside this site.",
        "Sentence of the closing block of a project page, if its front matter has no 'closing'",
        "Only the project layout uses this text.",
    ),
    Parameter(
        "label_not_found",
        "Page not found",
        "Title of the page for an address that does not exist, in the language of the content",
        "Most servers show 404.html for such an address. Only a site with url has this page.",
    ),
    Parameter(
        "mode_toggle",
        True,
        "Show a button that switches between the light mode and the dark mode",
        "Without the button, each page follows the mode of the system. With the button, the browser keeps the "
        "selection for all pages. JavaScript is necessary for the button. Without JavaScript, the page shows no "
        "button.",
    ),
    Parameter(
        "mode_toggle_label",
        "Dark mode",
        "Text of the mode button while the page shows the light mode, in the language of the content",
        "The button shows the mode that it selects. This text names the dark mode.",
    ),
    Parameter(
        "mode_toggle_label_light",
        "Light mode",
        "Text of the mode button while the page shows the dark mode, in the language of the content",
        "The button shows the mode that it selects. This text names the light mode.",
    ),
)

BY_NAME = {parameter.name: parameter for parameter in PARAMETERS}


@dataclass(frozen=True)
class SiteConfig:
    """A complete configuration. See :data:`PARAMETERS` for the meaning of each field."""

    title: str
    language: str
    url: str
    github_pages: bool
    content: str
    theme: str
    output: str
    footer: str
    icon: str
    font_fallback: str
    font_files: tuple[FontFile, ...]
    image_format: str
    image_quality: int
    preview_cards: bool
    navigation: str
    navigation_sticky: bool
    navigation_title_case: bool
    label_navigation: str
    label_browse: str
    label_previous: str
    label_next: str
    layout: str
    label_short_version: str
    label_contents: str
    label_position: str
    label_promise: str
    label_get: str
    label_get_subtitle: str
    label_closing: str
    label_not_found: str
    mode_toggle: bool
    mode_toggle_label: str
    mode_toggle_label_light: str

    def __post_init__(self) -> None:
        for field in fields(self):
            object.__setattr__(self, field.name, BY_NAME[field.name].check(getattr(self, field.name)))

    @classmethod
    def proposed(cls, title: str | None = None) -> SiteConfig:
        """The configuration with each proposed value. ``title`` replaces the proposed title."""
        values: dict[str, Any] = {parameter.name: parameter.proposed for parameter in PARAMETERS}
        if title:
            values["title"] = title
        return cls(**values)

    @classmethod
    def from_mapping(cls, values: dict[str, Any]) -> SiteConfig:
        """Build a configuration. Each parameter must be present, and no other key."""
        missing = [parameter.name for parameter in PARAMETERS if parameter.name not in values]
        unknown = [name for name in values if name not in BY_NAME]
        problems = []
        if missing:
            problems.append(f"the configuration does not set: {', '.join(missing)}")
        if unknown:
            problems.append(f"the configuration has unknown parameters: {', '.join(unknown)}")
        # Tell each problem at one time: the user then corrects the file one time.
        for parameter in PARAMETERS:
            if parameter.name in values:
                try:
                    parameter.check(values[parameter.name])
                except ConfigError as error:
                    problems.append(str(error))
        if problems:
            raise ConfigError("\n".join(problems))
        return cls(**values)

    def to_dict(self) -> dict[str, Any]:
        """Plain-data form, as in the configuration file."""
        values = asdict(self)
        values["font_files"] = [asdict(font) for font in self.font_files]
        return values


assert [field.name for field in fields(SiteConfig)] == [parameter.name for parameter in PARAMETERS]


def read(path: Path) -> dict[str, Any]:
    """The values of a configuration file as they are, without a check.

    The message of a :class:`ConfigError` does not have the path.
    """
    try:
        # A byte order mark at the start of the file is not part of the text.
        return tomllib.loads(path.read_text(encoding="utf-8-sig"))
    except UnicodeDecodeError as error:
        raise ConfigError("the file is not UTF-8 text. Save it with the encoding UTF-8") from error
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"the file is not valid TOML: {error}") from error


def load(path: Path) -> SiteConfig:
    """Read a configuration file. A :class:`ConfigError` has one line for each problem, without the path."""
    return SiteConfig.from_mapping(read(path))


# The short forms of TOML for the characters that a text between quotation marks cannot contain as they are.
_ESCAPES = {"\\": "\\\\", '"': '\\"', "\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r"}


def toml_value(value: object) -> str:
    """One value as TOML."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        # TOML does not permit a control character in a text: each one gets its escape sequence.
        escaped = "".join(
            _ESCAPES.get(char) or (f"\\u{ord(char):04X}" if ord(char) < 0x20 or ord(char) == 0x7F else char)
            for char in value
        )
        return f'"{escaped}"'
    if isinstance(value, FontFile):
        return f"{{ path = {toml_value(value.path)}, weight = {value.weight}, style = {toml_value(value.style)} }}"
    if isinstance(value, tuple):
        if not value:
            return "[]"
        return "[\n" + "".join(f"    {toml_value(item)},\n" for item in value) + "]"
    raise TypeError(value)


def render_toml(config: SiteConfig) -> str:
    """The configuration as a TOML file. A comment explains each parameter."""
    lines = [
        "# yths-site-generator configuration.",
        "# Each value is a decision that you make. The generator does not make it.",
        "",
    ]
    for parameter in PARAMETERS:
        lines.append(f"# {parameter.question}.")
        lines.append(f"# {parameter.effect}")
        if parameter.choices is not None:
            lines.append(f"# Permitted values: {', '.join(parameter.choices)}.")
        if parameter.limits is not None:
            lines.append(f"# Permitted values: {parameter.limits[0]} to {parameter.limits[1]}.")
        lines.append(f"# Proposed value: {toml_value(parameter.proposed)}")
        lines.append(f"{parameter.name} = {toml_value(getattr(config, parameter.name))}")
        lines.append("")
    return "\n".join(lines)
