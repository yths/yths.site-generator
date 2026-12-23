"""The command line.

This module reads the configuration, asks questions and writes files. The
build is in the package: :func:`yths_site_generator.build.run` makes the same
site from a :class:`~yths_site_generator.config.SiteConfig`.
"""

import shutil
from dataclasses import replace
from pathlib import Path

import click

from yths_site_generator import __version__
from yths_site_generator.config import CONFIG_NAME, PARAMETERS, ConfigError, Parameter, SiteConfig, load, render_toml


def _ask(parameter: Parameter) -> object:
    """Ask for one parameter until the answer is valid. The proposed value is the default."""
    click.echo(f"\n{parameter.effect}")
    while True:
        choice = click.Choice(parameter.choices) if parameter.choices is not None else None
        if isinstance(parameter.proposed, bool):
            answer: object = click.confirm(parameter.question, default=parameter.proposed)
        else:
            answer = click.prompt(parameter.question, default=parameter.proposed, type=choice)
        try:
            return parameter.check(answer)
        except ConfigError as error:
            click.echo(f"Not valid: {error}")


def _interview(title: str) -> SiteConfig:
    """Ask for each parameter and return the configuration. A list parameter gets its proposed value."""
    click.echo("Each question sets one decision about the site.")
    click.echo("Press Enter to accept the proposed value.")
    proposed = SiteConfig.proposed(title).to_dict()
    answers: dict[str, object] = {}
    for parameter in PARAMETERS:
        if isinstance(parameter.proposed, tuple):
            answers[parameter.name] = parameter.proposed
        else:
            answers[parameter.name] = _ask(replace(parameter, proposed=proposed[parameter.name]))
    return SiteConfig.from_mapping(answers)


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, prog_name="yths-site-generator")
def main() -> None:
    """Make a static site from a folder of Markdown files."""


config_option = click.option(
    "--config",
    "config_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path(CONFIG_NAME),
    show_default=True,
    help="The configuration file. Its folder is the folder of the site.",
)


@main.command()
@config_option
@click.option("--proposed", is_flag=True, help="Write the proposed values and ask no questions.")
@click.option("--force", is_flag=True, help="Replace the configuration file if it exists.")
def init(config_path: Path, proposed: bool, force: bool) -> None:
    """Ask for each parameter, write the configuration file and a first page."""
    if config_path.exists() and not force:
        raise click.ClickException(f"{config_path} exists. Use --force to replace it.")
    base = config_path.resolve().parent
    config = SiteConfig.proposed(base.name) if proposed else _interview(base.name)
    config_path.write_text(render_toml(config), encoding="utf-8")
    click.echo(config_path)
    content = base / config.content
    if not content.exists():
        content.mkdir(parents=True)
        index = content / "index.md"
        index.write_text(f"# {config.title}\n", encoding="utf-8")
        click.echo(index)
    if not (base / config.theme).is_dir():
        click.echo(
            f"\nPut a theme in {base / config.theme}: config.json with the font and palette.json with the "
            "colours. The README tells the format, and the folder example/theme of the repository is a theme."
        )


@main.command()
@config_option
@click.option(
    "--out",
    "out_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="The folder for the site, relative to the current folder. [default: the folder of the setting output]",
)
@click.option("--force", is_flag=True, help="Delete the folder for the site if it is not empty.")
def build(config_path: Path, out_dir: Path | None, force: bool) -> None:
    """Build the site and write it to the folder of the setting output."""
    if not config_path.exists():
        raise click.ClickException(f"{config_path} does not exist. Run `yths-site-generator init` first.")
    try:
        config = load(config_path)
    except ConfigError as error:
        raise click.ClickException(f"{config_path}: {error}") from error

    base = config_path.resolve().parent
    # Import here: --help and --version then do not load the Markdown parser.
    from yths_site_generator import build as builder
    from yths_site_generator.errors import BuildError

    try:
        site = builder.run(config, base)
    except BuildError as error:
        # The tool writes nothing: a site with a problem is not a result.
        raise click.ClickException("the site has problems:\n" + "\n".join(error.problems)) from error

    if out_dir is None:
        # The setting is relative to the configuration file, as the content folder and the theme folder.
        out_dir = config_path.parent / config.output
    out = out_dir.resolve()
    sources = (base / config.content, base / config.theme)
    if out == base or out in base.parents or any(out.is_relative_to(source) for source in sources):
        raise click.ClickException(f"{out_dir} contains the site sources. Use a different folder.")
    if out_dir.exists() and any(out_dir.iterdir()):
        if not force:
            raise click.ClickException(f"{out_dir} is not empty. Use --force to replace it.")
        shutil.rmtree(out_dir)
    for path in builder.write(site, out_dir):
        click.echo(path)
    if site.converted:
        before = sum(source.stat().st_size for source in site.converted.values())
        after = sum((out_dir / output).stat().st_size for output in site.converted)
        click.echo(f"{len(site.converted)} images are WebP now: {before / 1000:.0f} kB before, {after / 1000:.0f} kB.")
