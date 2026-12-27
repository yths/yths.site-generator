"""The command line.

This module reads the configuration, asks questions and writes files. The
build is in the package: :func:`yths_site_generator.build.run` makes the same
site from a :class:`~yths_site_generator.config.SiteConfig`.
"""

import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

import click

from yths_site_generator import __version__
from yths_site_generator.config import (
    BY_NAME,
    CONFIG_NAME,
    PARAMETERS,
    ConfigError,
    Parameter,
    SiteConfig,
    read,
    render_toml,
    toml_value,
)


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


def _update(config_path: Path, proposed: bool) -> SiteConfig:
    """The configuration of a file that a different version of the tool wrote.

    Each valid value of the file stays. Each setting that the file does not have, or that has a value
    that is not valid now, gets a new value: the answer to a question, or the proposed value with
    ``proposed``. A list setting gets its proposed value. A setting that this version does not have
    goes away.
    """
    try:
        stored = read(config_path)
    except ConfigError as error:
        raise click.ClickException(f"{config_path}: {error}") from error
    start = SiteConfig.proposed(config_path.resolve().parent.name).to_dict()
    values: dict[str, object] = {}
    for parameter in PARAMETERS:
        name = parameter.name
        if name in stored:
            try:
                values[name] = parameter.check(stored[name])
                continue
            except ConfigError as error:
                click.echo(f"\nThe file has a value that is not valid: {error}")
        else:
            click.echo(f"\nThe file does not have the setting {name}.")
        if proposed or isinstance(parameter.proposed, tuple):
            values[name] = parameter.check(start[name])
            click.echo(f"The setting gets the proposed value: {name} = {toml_value(values[name])}")
        else:
            values[name] = _ask(replace(parameter, proposed=start[name]))
    for name in stored:
        if name not in BY_NAME:
            click.echo(f"\nThis version does not have the setting {name}. The new file does not contain it.")
    return SiteConfig.from_mapping(values)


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
@click.option("--force", is_flag=True, help="Replace the configuration file if it exists. Its values go away.")
@click.option(
    "--update",
    is_flag=True,
    help="Keep each valid value of the configuration file. Ask only for the settings that are new or not valid.",
)
def init(config_path: Path, proposed: bool, force: bool, update: bool) -> None:
    """Ask for each setting, write the configuration file and a first page.

    With --update, the command changes a configuration file from a different version of the tool into a
    file for this version. The comments in the new file are those of this version.
    """
    if update and force:
        raise click.ClickException("Use --update or --force, not the two: --force does not keep the values.")
    if update and not config_path.exists():
        raise click.ClickException(f"{config_path} does not exist. Run `yths-site-generator init` without --update.")
    if config_path.exists() and not (force or update):
        raise click.ClickException(f"{config_path} exists. Use --update to keep its values, or --force to replace it.")
    base = config_path.resolve().parent
    if update:
        config = _update(config_path, proposed)
    else:
        config = SiteConfig.proposed(base.name) if proposed else _interview(base.name)
    base.mkdir(parents=True, exist_ok=True)
    config_path.write_text(render_toml(config), encoding="utf-8")
    click.echo(config_path)
    if update:
        # The site exists: the command changes only the configuration file.
        return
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


#: The file that tells that this tool made a folder. ``--force`` deletes the files of such a folder only.
MARKER = ".yths-site-generator"

_MARKER_TEXT = (
    "yths-site-generator made this folder.\n"
    "The command `build --force` deletes each file in a folder that has this file.\n"
)


def _check_folder(out_dir: Path, config_path: Path, config: SiteConfig, force: bool) -> None:
    """Stop if the build cannot write the site to ``out_dir`` without damage.

    ``--force`` deletes each file in the folder. Thus the folder cannot contain a source of the site: the
    configuration file, the content folder, the theme folder or a font file. It also cannot be in the
    content folder or the theme folder, because the next build then reads the site as a source.

    The tool deletes only the files of a folder that it made: such a folder has the file :data:`MARKER`.
    A folder with other files, for example a repository or the documents of the user, stays as it is.
    """
    base = config_path.resolve().parent
    out = out_dir.resolve()
    folders = [(base / config.content).resolve(), (base / config.theme).resolve()]
    sources = [config_path.resolve(), *folders, *((base / font.path).resolve() for font in config.font_files)]
    if any(source.is_relative_to(out) for source in sources) or any(out.is_relative_to(folder) for folder in folders):
        raise click.ClickException(f"{out_dir} contains the site sources. Use a different folder.")
    if out_dir.exists() and not out_dir.is_dir():
        raise click.ClickException(f"{out_dir} is a file. The folder for the site cannot have the name of a file.")
    if not out_dir.is_dir() or not any(out_dir.iterdir()):
        return
    if not (out_dir / MARKER).is_file():
        raise click.ClickException(
            f"{out_dir} is not empty, and this tool did not make it: the folder does not have the file {MARKER}. "
            "The tool does not delete files that it did not make. Empty the folder, or use a different folder."
        )
    if not force:
        raise click.ClickException(f"{out_dir} is not empty. Use --force to replace it.")


def _empty(folder: Path) -> None:
    """Delete each file and each folder in ``folder``. The folder stays: it can be a link to a different folder."""
    if not folder.is_dir():
        return
    for entry in folder.iterdir():
        if entry.is_dir() and not entry.is_symlink():
            shutil.rmtree(entry)
        else:
            entry.unlink()


def _stage(out_dir: Path) -> Path:
    """A new, empty folder in which the build writes the site before it replaces the old site.

    The folder is adjacent to the folder for the site. Thus it is on the same disk, and the files move
    to the site without a copy. If the tool cannot make a folder there, the folder is in the folder of
    the system for temporary files.
    """
    out = out_dir.resolve()
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        return Path(tempfile.mkdtemp(prefix=f".{out.name}-", dir=out.parent))
    except OSError:
        return Path(tempfile.mkdtemp(prefix="yths-site-generator-"))


def _replace(out_dir: Path, stage: Path) -> None:
    """Make the content of ``stage`` the content of ``out_dir``. The old content of ``out_dir`` goes away."""
    _empty(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for entry in sorted(stage.iterdir()):
        shutil.move(entry, out_dir / entry.name)


def _system_problem(error: OSError) -> str:
    """The message for a file that the system cannot read or write."""
    name = f"{error.filename}: " if error.filename else ""
    return f"{name}{error.strerror or error}"


@main.command()
@config_option
@click.option(
    "--out",
    "out_dir",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="The folder for the site, relative to the current folder. [default: the folder of the setting output]",
)
@click.option("--force", is_flag=True, help="Delete each file in the folder for the site if it is not empty.")
def build(config_path: Path, out_dir: Path | None, force: bool) -> None:
    """Build the site and write it to the folder of the setting output."""
    if not config_path.exists():
        raise click.ClickException(f"{config_path} does not exist. Run `yths-site-generator init` first.")
    try:
        values = read(config_path)
    except ConfigError as error:
        raise click.ClickException(f"{config_path}: {error}") from error
    try:
        config = SiteConfig.from_mapping(values)
    except ConfigError as error:
        # Each problem is one line, and each line names the file.
        lines = "\n".join(f"{config_path}: {line}" for line in str(error).splitlines())
        update = f"yths-site-generator init --update --config {config_path}"
        raise click.ClickException(
            f"{lines}\nTo correct the file, run `{update}`: the command keeps each valid value and asks for the others."
        ) from error

    base = config_path.resolve().parent
    if out_dir is None:
        # The setting is relative to the configuration file, as the content folder and the theme folder.
        out_dir = config_path.parent / config.output
    # Before the build: a folder that the tool cannot use stops the command immediately.
    _check_folder(out_dir, config_path, config, force)

    # Import here: --help and --version then do not load the Markdown parser.
    from yths_site_generator import build as builder
    from yths_site_generator.errors import BuildError

    try:
        site = builder.run(config, base)
    except BuildError as error:
        # The tool writes nothing: a site with a problem is not a result.
        raise click.ClickException("the site has problems:\n" + "\n".join(error.problems)) from error
    except OSError as error:
        raise click.ClickException(_system_problem(error)) from error

    # The old site stays until the new site is complete: a disk that is full, or a command that the
    # user stops, does not leave a folder with one half of a site.
    try:
        stage = _stage(out_dir)
        try:
            written = builder.write(site, stage)
            marker = stage / MARKER
            marker.write_text(_MARKER_TEXT, encoding="utf-8", newline="\n")
            written.append(marker)
            _replace(out_dir, stage)
        finally:
            shutil.rmtree(stage, ignore_errors=True)
    except OSError as error:
        raise click.ClickException(_system_problem(error)) from error
    for path in written:
        click.echo(out_dir / path.relative_to(stage))
    if site.converted:
        before = sum(source.stat().st_size for source in site.converted.values())
        after = sum((out_dir / output).stat().st_size for output in site.converted)
        click.echo(f"{len(site.converted)} images are WebP now: {before / 1000:.0f} kB before, {after / 1000:.0f} kB.")
