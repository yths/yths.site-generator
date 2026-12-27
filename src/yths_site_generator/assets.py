"""The styles and the scripts of the tool, as files that a person can read.

The folder ``assets`` contains them: a CSS file has one declaration on each line, and a JavaScript file has
names that tell what a thing is. The comments and the spaces of those files are not necessary in a page.
Thus :func:`css` and :func:`js` give the text of a file without them.

The two functions that remove them are small and know only a part of each language. They stop if a file
uses a part that they do not know. They do not change a name, a value or a text between quotation marks.
"""

import re
from functools import cache
from importlib import resources

# A text between quotation marks, a comment, one of the three signs that give a style sheet its structure,
# or other text.
_CSS_TOKEN = re.compile(r""""(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|/\*.*?\*/|[{};]|[^"'/{};]+|.""", re.DOTALL)

# The names of these rules start with @, but the rules contain declarations, not other rules.
_CSS_PLAIN_RULES = ("@font-face", "@page")

# In the cleaned text, this sign is where a text between quotation marks was.
_MARK = "\x00"


def _selector(text: str) -> str:
    """The text before ``{`` without the spaces that have no meaning."""
    text = " ".join(text.split())
    if text.startswith("@"):
        # A condition such as ``(max-width: 719px)``. A space between two words has a meaning.
        return re.sub(r"\s*,\s*", ",", re.sub(r":\s+", ":", text))
    # A space between two selectors has a meaning: it selects an element in an element.
    return re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", re.sub(r"\s*([,>+~])\s*", r"\1", text)))


def _declaration(text: str) -> str:
    """One declaration without the spaces that have no meaning. Empty if ``text`` has only spaces."""
    text = " ".join(text.split())
    if not text:
        return ""
    name, colon, value = text.partition(":")
    if not colon or not name.strip() or not value.strip():
        raise ValueError(f"this is not a declaration: {text}")
    # A space between two values has a meaning, also in a calculation. A space at a comma, at a bracket
    # and before ``!important`` does not.
    value = re.sub(r"\s*,\s*", ",", value.strip())
    value = re.sub(r"\s+!", "!", re.sub(r"\(\s+", "(", re.sub(r"\s+\)", ")", value)))
    return f"{name.strip()}:{value}"


def minify_css(text: str) -> str:
    """A style sheet without its comments and without the spaces that have no meaning.

    The result has one rule on each line. A group, for example ``@media``, has one line that opens it and
    one line that closes it. Its rules are on the lines between them. A rule in a rule stops the function.
    """
    lines: list[str] = []
    strings: list[str] = []
    piece = ""
    selector = ""
    rule: list[str] | None = None
    groups = 0

    def restore(cleaned: str) -> str:
        return re.sub(f"{_MARK}(\\d+){_MARK}", lambda match: strings[int(match[1])], cleaned)

    for token in _CSS_TOKEN.findall(text):
        if token.startswith("/*"):
            continue
        if token[0] in "\"'":
            # The function does not change a text between quotation marks.
            piece += f"{_MARK}{len(strings)}{_MARK}"
            strings.append(token)
        elif token == "{":
            if rule is not None:
                raise ValueError(f"a rule in a rule: {selector} {{ {restore(piece).strip()} {{")
            selector, piece = restore(_selector(piece)), ""
            if not selector:
                raise ValueError("a rule without a selector")
            if selector.startswith("@") and not selector.startswith(_CSS_PLAIN_RULES):
                lines.append(selector + "{")
                groups += 1
            else:
                rule = []
        elif token in (";", "}"):
            declaration, piece = restore(_declaration(piece)), ""
            if rule is not None:
                if declaration:
                    rule.append(declaration)
                if token == "}":
                    lines.append(f"{selector}{{{';'.join(rule)}}}")
                    rule = None
            elif token == "}" and groups and not declaration:
                lines.append("}")
                groups -= 1
            else:
                raise ValueError(f"this is not in a rule: {declaration}{token}")
        else:
            piece += token
    if rule is not None or groups or piece.strip():
        raise ValueError(f"the style sheet stops in a rule: {selector} {restore(piece).strip()}")
    return "\n".join(lines)


# A text between quotation marks, a comment, a set of spaces, a word (a name or a number), or one sign.
_JS_TOKEN = re.compile(r""""(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|//[^\n]*|/\*.*?\*/|\s+|[\w$]+|.""", re.DOTALL)

# After one of these signs at the end of a line, the statement continues on the next line: the line end
# has no meaning.
_JS_CONTINUES = frozenset(";{,([=?:&|")

# Before one of these signs at the start of a line, the line end has no meaning.
_JS_CLOSES = frozenset("})],;")


def minify_js(text: str) -> str:
    """A script without its comments and without the spaces that have no meaning.

    A line end can end a statement in JavaScript. Thus a line end stays, unless the sign before it or the
    sign after it shows that it ends nothing. The function knows texts between ``"`` or ``'`` only: a
    template text or a regular expression stops it.
    """
    out: list[str] = []
    space = ""
    for token in _JS_TOKEN.findall(text):
        if token.startswith(("//", "/*")):
            # A comment that ends a line keeps the line end: it is the next token.
            continue
        if token.isspace():
            space += token
            continue
        if token == "`":
            raise ValueError("a template text: use + to put texts together")
        if token == "/" and (not out or not (out[-1][-1].isalnum() or out[-1][-1] in "_$)]")):
            raise ValueError("a regular expression: use `new RegExp`")
        if out and space:
            last, first = out[-1][-1], token[0]
            word = (last.isalnum() or last in "_$") and (first.isalnum() or first in "_$")
            if "\n" in space and last not in _JS_CONTINUES and first not in _JS_CLOSES:
                out.append("\n")
            elif word or (last == first and first in "+-"):
                # Two words stay two words, and two signs do not become ++ or --.
                out.append(" ")
        out.append(token)
        space = ""
    return "".join(out).rstrip(";")


def _read(name: str) -> str:
    return resources.files(__package__).joinpath("assets", name).read_text(encoding="utf-8")


@cache
def css(name: str) -> str:
    """The style sheet ``name`` of the folder ``assets``, as a page gets it."""
    return minify_css(_read(f"{name}.css"))


@cache
def js(name: str) -> str:
    """The script ``name`` of the folder ``assets``, as a page gets it."""
    return minify_js(_read(f"{name}.js"))
