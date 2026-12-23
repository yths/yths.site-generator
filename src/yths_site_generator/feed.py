"""The files that tell other programs what the site contains: the feed and the sitemap.

The address of the site is necessary for the two, because each of their links is a full address.

The feed (Atom) has one entry for each page with a date, the newest first. A feed reader shows a new
entry to each person who follows the site. An entry has the title, the address, the date, the author
and, as its summary, the thesis or the promise of the page.

The sitemap has the address of each page. A search engine reads it to find all pages.

The date of a page is a day without a time. A time is necessary in the feed, thus each entry has the start of
its day in UTC. The files have no time of the build: the same content gives the same files.
"""

from collections.abc import Sequence
from xml.sax.saxutils import escape, quoteattr

from yths_site_generator.config import SiteConfig
from yths_site_generator.links import address
from yths_site_generator.model import Rendered

#: The front matter keys that hold the one sentence of a page, in the sequence of their use.
SUMMARIES = ("thesis", "promise")


def summary(page: Rendered) -> str:
    """The one sentence of ``page``: its thesis or its promise. Empty if it has none."""
    return next((page.meta[key] for key in SUMMARIES if key in page.meta), "")


def dated(pages: Sequence[Rendered]) -> list[Rendered]:
    """The pages with a date, the newest first. Pages of one day are in the sequence of their paths."""
    with_date = sorted((page for page in pages if "date" in page.meta), key=lambda page: page.output)
    return sorted(with_date, key=lambda page: page.meta["date"], reverse=True)


def _time(date: str) -> str:
    return f"{date}T00:00:00Z"


def atom(config: SiteConfig, pages: Sequence[Rendered], feed: str, subtitle: str) -> str:
    """The Atom feed of ``pages``, which all have a date. ``feed`` is the address of the feed."""
    entries = dated(pages)
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang={quoteattr(config.language)}>',
        f"<title>{escape(config.title)}</title>",
    ]
    if subtitle:
        lines.append(f"<subtitle>{escape(subtitle)}</subtitle>")
    lines += [
        # The feed has the address of the feed as its identifier: the home page can be an entry with its own.
        f"<id>{escape(feed)}</id>",
        f'<link rel="self" type="application/atom+xml" href={quoteattr(feed)}/>',
        f'<link rel="alternate" type="text/html" href={quoteattr(config.url)}/>',
        f"<updated>{_time(entries[0].meta['date'])}</updated>",
    ]
    for page in entries:
        link = address(config.url, page.output)
        time = _time(page.meta["date"])
        lines += [
            "<entry>",
            f"<title>{escape(page.title)}</title>",
            f"<id>{escape(link)}</id>",
            f'<link rel="alternate" type="text/html" href={quoteattr(link)}/>',
            f"<published>{time}</published>",
            f"<updated>{time}</updated>",
            # An author is necessary in each entry. A page without one has the name of the site.
            f"<author><name>{escape(page.meta.get('author', config.title))}</name></author>",
        ]
        if text := summary(page):
            lines.append(f"<summary>{escape(text)}</summary>")
        lines.append("</entry>")
    return "\n".join([*lines, "</feed>", ""])


def sitemap(config: SiteConfig, pages: Sequence[Rendered]) -> str:
    """The sitemap of ``pages``: the address of each page, and its date if it has one."""
    lines = ['<?xml version="1.0" encoding="utf-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for page in sorted(pages, key=lambda page: page.output):
        date = f"<lastmod>{page.meta['date']}</lastmod>" if "date" in page.meta else ""
        lines.append(f"<url><loc>{escape(address(config.url, page.output))}</loc>{date}</url>")
    return "\n".join([*lines, "</urlset>", ""])
