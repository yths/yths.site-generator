"""A static site generator: a folder of Markdown files to HTML pages.

The pages load nothing from other locations. The colours and the font come
from a theme: a folder with two files.
"""

from importlib.metadata import version

__version__ = version("yths-site-generator")

__all__ = ["__version__"]
