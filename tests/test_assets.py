import json
import re
import shutil
import subprocess
from importlib import resources
from pathlib import Path

import pytest

from yths_site_generator import assets, html, navigation
from yths_site_generator.config import SiteConfig

FILES = sorted(resources.files("yths_site_generator").joinpath("assets").iterdir(), key=lambda file: file.name)
SHEETS = [file.name.removesuffix(".css") for file in FILES if file.name.endswith(".css")]
SCRIPTS = [file.name.removesuffix(".js") for file in FILES if file.name.endswith(".js")]


def test_a_style_sheet_loses_only_what_has_no_meaning() -> None:
    source = """\
/* A comment { with: signs; } */
.a > .b,
.a + .c ~ .d:is(.e, .f) {
  margin: 0 auto;   /* a space between two values stays */
  height: calc(1.2em + 2 * var( --gap ));
  font-family: "A, B  { ; } /* no comment */", serif;
  color: red !important;
}

@media (max-width: 719px) and (pointer: coarse), print {
  .a .b::before {
    content: 'x: y';
  }
}

@font-face {
  font-family: "A";
  src: url("a.woff2") format("woff2")
}
"""
    assert assets.minify_css(source).split("\n") == [
        ".a>.b,.a+.c~.d:is(.e,.f){margin:0 auto;height:calc(1.2em + 2 * var(--gap));"
        'font-family:"A, B  { ; } /* no comment */",serif;color:red!important}',
        "@media (max-width:719px) and (pointer:coarse),print{",
        ".a .b::before{content:'x: y'}",
        "}",
        '@font-face{font-family:"A";src:url("a.woff2") format("woff2")}',
    ]
    assert assets.minify_css("") == "" and assets.minify_css("/* only a comment */\n") == ""


@pytest.mark.parametrize(
    ("source", "message"),
    [
        (".a { .b { color: red } }", "a rule in a rule"),
        (".a { color red }", "this is not a declaration"),
        (".a { color: }", "this is not a declaration"),
        ("color: red;", "this is not in a rule"),
        (".a { color: red } }", "this is not in a rule"),
        (".a { color: red", "the style sheet stops in a rule"),
        ("@media print { .a { color: red }", "the style sheet stops in a rule"),
        ("{ color: red }", "a rule without a selector"),
    ],
)
def test_a_style_sheet_that_the_tool_does_not_know_stops_it(source: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        assets.minify_css(source)


def test_a_script_loses_only_what_has_no_meaning() -> None:
    source = """\
// A comment with "a text" and a sign: {
(() => {
  const first = document.querySelector("a  >  b"); // The text keeps its spaces.
  if (!first) return;
  /* A comment
     on two lines. */
  const sum = first.value + +first.dataset.more - -1;
  let count = 0;
  count++
  first.textContent = 'it\\'s // not a comment' + sum / 2;
  const show = () => {
    first.hidden = false
  }
  if ("hidden" in first) show();
  else first.focus();
  return [
    count,
    sum,
  ];
})();
"""
    assert assets.minify_js(source).split("\n") == [
        '(()=>{const first=document.querySelector("a  >  b");if(!first)return;'
        "const sum=first.value+ +first.dataset.more- -1;let count=0;count++",
        # A line end that can end a statement stays.
        "first.textContent='it\\'s // not a comment'+sum/2;const show=()=>{first.hidden=false}",
        'if("hidden"in first)show();else first.focus();return[count,sum,];})()',
    ]


@pytest.mark.parametrize(
    ("source", "message"),
    [("const a = `b ${c}`;", "a template text"), ("const a = /b+/.test(c);", "a regular expression")],
)
def test_a_script_that_the_tool_does_not_know_stops_it(source: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        assets.minify_js(source)


def test_each_file_is_a_style_sheet_or_a_script() -> None:
    assert SHEETS and SCRIPTS and len(SHEETS) + len(SCRIPTS) == len(FILES)


@pytest.mark.parametrize("name", SHEETS)
def test_each_style_sheet_becomes_short(name: str) -> None:
    text = assets.css(name)
    assert text and "/*" not in text and "  " not in text and ": " not in text and "; " not in text
    assert text.count("{") == text.count("}")
    # The short form does not change if the tool makes it again.
    assert assets.minify_css(text) == text


@pytest.mark.parametrize("name", SCRIPTS)
def test_each_script_becomes_short(name: str) -> None:
    text = assets.js(name)
    assert text and "//" not in text and "  " not in text and not text.endswith(";")
    assert assets.minify_js(text) == text
    # A script is in a script element of the page: it cannot contain the end of that element.
    assert "</" not in text


@pytest.mark.parametrize("name", SCRIPTS)
def test_each_script_is_valid_javascript(name: str, tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    for kind, text in (("short", assets.js(name)), ("source", assets._read(f"{name}.js"))):
        path = tmp_path / f"{kind}.js"
        path.write_text(text, encoding="utf-8")
        result = subprocess.run([node, "--check", str(path)], capture_output=True, text=True, check=False)
        assert result.returncode == 0, result.stderr


def test_the_style_sheets_agree_about_the_phone() -> None:
    # A style sheet cannot share a number with a different one: each of the three has the width itself.
    widths = {name: set(re.findall(r"\(max-width:(\d+)px\)", assets.css(name))) for name in SHEETS}
    assert {name for name, found in widths.items() if found} == {"map", "layout", "project"}
    assert all(found == {"719"} for found in widths.values() if found)


def test_the_two_mode_scripts_agree_about_the_stored_mode() -> None:
    keys = re.findall(r'localStorage\.\w+\(("[^"]+")', assets.js("mode-head") + assets.js("mode"))
    assert len(keys) == 3 and set(keys) == {'"mode"'}


def test_the_layout_style_has_a_place_for_the_prefix() -> None:
    from yths_site_generator import layout

    assert "LAYOUT" in assets.css("layout")
    assert all("LAYOUT" not in text for text in layout.STYLESHEETS.values())
    assert ".es-thesis{" in layout.STYLESHEETS["essay"] and ".pj-arrow{" in layout.STYLESHEETS["project"]
    assert ".es{" in layout.STYLESHEETS["essay"] and ".pj{--pj-ink:" in layout.STYLESHEETS["project"]


def test_the_scripts_of_a_page_operate(tmp_path: Path) -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed")
    # The two scripts of a page with the map navigation that stays at the top, and with the mode button.
    config = SiteConfig.proposed("Test")
    assert navigation.sticky(config) and config.mode_toggle
    nav_head, nav_body = navigation.scripts(config)
    for name, parts in (("head.js", (html.MODE_HEAD, nav_head)), ("body.js", (html.MODE_BODY, nav_body))):
        code = html._script(*parts).removeprefix("<script>").removesuffix("</script>\n")
        (tmp_path / name).write_text(code, encoding="utf-8")
    command = [node, str(Path(__file__).with_name("page.js")), str(tmp_path / "head.js"), str(tmp_path / "body.js")]
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", check=False)
    assert result.returncode == 0, result.stderr
    scenes = json.loads(result.stdout)
    light, dark = ["#ffffff", "#ffffff"], ["#000000", "#000000"]

    # The head script marks the page before the browser draws it. The button is not visible then.
    assert scenes["head"]["marked"] is True and scenes["head"]["button"] is None
    start = scenes["body"]
    assert (start["mode"], start["stored"], start["button"], start["colours"]) == (None, None, "Dark mode", light)
    assert start["height"] == "86px" and start["target"] == 0
    # The button shows the mode that it selects. The browser keeps the selection.
    assert scenes["dark"] == start | {"mode": "dark", "stored": "dark", "button": "Light mode", "colours": dark}
    # A selection equal to the mode of the system removes the stored mode.
    assert scenes["system"] == start
    # An open map covers nothing below it: the height for the targets is 0.
    assert scenes["open"] == start | {"open": True, "expanded": "true", "height": "0px"}
    assert scenes["closed"] == start | {"expanded": "false"}
    # The slider shows the title of a page while it moves, and opens the page when it stops.
    moved = scenes["closed"] | {"position": "Notes · 2 / 2 · Two", "value": "Two"}
    assert scenes["moved"] == moved and scenes["outside"] == moved
    assert scenes["stopped"] == moved | {"address": "two.html"}

    # The head script applies the stored mode. The page shows the target of its address.
    assert scenes["storedHead"]["mode"] == "dark" and scenes["storedHead"]["button"] is None
    stored = scenes["storedBody"]
    assert (stored["mode"], stored["button"], stored["colours"], stored["target"]) == ("dark", "Light mode", dark, 1)
    # A selected mode stays when the system changes its mode.
    assert scenes["systemDark"] == stored
    assert scenes["light"] == stored | {"mode": "light", "stored": "light", "button": "Dark mode", "colours": light}

    # A stored text that is not a mode has no effect.
    assert scenes["notAMode"] == start | {"stored": "blue"}
    # Without the store, the button changes the mode of the page that is open.
    assert scenes["noStore"] == start | {"mode": "light", "button": "Dark mode", "colours": light}
