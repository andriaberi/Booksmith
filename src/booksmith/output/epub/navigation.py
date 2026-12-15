# SPDX-License-Identifier: AGPL-3.0-or-later
from html import escape

from booksmith.languages import epub_heading
from booksmith.layout import Heading, Section

from .pages import page

Entry = tuple[int, Heading, str]  # level, heading, file


def entries(sections: list[Section], files: list[str]) -> list[Entry]:
    return [
        (section.heading.level, section.heading, file)
        for section, file in zip(sections, files, strict=True)
        if section.heading
    ]


def nav_document(toc: list[Entry], language: str) -> str:
    title = epub_heading("contents", language)
    lines = ['<nav epub:type="toc" id="toc">', f"<h1>{escape(title)}</h1>"]
    depth = 0
    for index, (level, heading, file) in enumerate(toc):
        level = min(level, depth + 1)  # a level can only go one deeper than the last
        if level > depth:
            lines.append("<ol>")
        else:
            lines.append("</li>")
            lines.extend("</ol></li>" for _ in range(depth - level))
        group = index + 1 < len(toc) and toc[index + 1][0] > heading.level
        lines.append(f"<li{' class="group"' if group else ''}>{contents_link(heading, file)}")
        depth = level
    lines.extend("</li></ol>" for _ in range(depth))
    lines.append("</nav>")
    return page(title, "\n".join(lines), language)


def contents_link(heading: Heading, file: str) -> str:
    label = escape(heading.label.rstrip("."))
    if not heading.title:
        return f'<a href="{file}"><span class="label">{label}</span></a>'
    return f'<a href="{file}"><span class="label">{label}:</span> {escape(heading.title)}</a>'


def ncx_document(toc: list[Entry], title: str, identifier: str) -> str:
    lines: list[str] = []
    depth = 0
    for order, (level, heading, file) in enumerate(toc, start=1):
        level = min(level, depth + 1)
        lines.extend("</navPoint>" for _ in range(depth - level + 1))
        lines.append(
            f'<navPoint id="nav-{order}" playOrder="{order}">'
            f"<navLabel><text>{escape(heading.text)}</text></navLabel>"
            f'<content src="{file}"/>'
        )
        depth = level
    lines.extend("</navPoint>" for _ in range(depth))

    return f"""\
<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
<head>
<meta name="dtb:uid" content="{escape(identifier)}"/>
<meta name="dtb:depth" content="{max((level for level, _, _ in toc), default=1)}"/>
<meta name="dtb:totalPageCount" content="0"/>
<meta name="dtb:maxPageNumber" content="0"/>
</head>
<docTitle><text>{escape(title)}</text></docTitle>
<navMap>
{chr(10).join(lines)}
</navMap>
</ncx>
"""
