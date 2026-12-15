# SPDX-License-Identifier: AGPL-3.0-or-later
import zipfile
from datetime import UTC, datetime
from html import escape
from importlib.metadata import PackageNotFoundError, version
from importlib.resources import files as package_files
from pathlib import Path
from typing import IO

from booksmith.languages import epub_heading
from booksmith.layout import Heading, Note, Paragraph, Section
from booksmith.output.cover import Cover

from .models import Metadata
from .navigation import entries, nav_document, ncx_document
from .pages import colophon_page, cover_page, notes_page, section_page, title_page
from .style import STYLESHEET

CONTAINER = """\
<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles>
<rootfile full-path="EPUB/content.opf" media-type="application/oebps-package+xml"/>
</rootfiles>
</container>
"""

XHTML = "application/xhtml+xml"
FONTS = [
    "NotoSerif-Regular.ttf",
    "NotoSerif-Bold.ttf",
    "NotoSerif-Italic.ttf",
    "NotoSerifGeorgian-Regular.ttf",
    "NotoSerifGeorgian-Bold.ttf",
]


NOTES_FILE = "notes.xhtml"
COLOPHON_FILE = "about.xhtml"
SOURCE_URL = "https://github.com/andriaberi/Booksmith"
try:
    VERSION = version("booksmith")
except PackageNotFoundError:
    VERSION = "0"
CREDIT = f"""\
<dc:contributor id="producer">Booksmith</dc:contributor>
<meta refines="#producer" property="role" scheme="marc:relators">bkp</meta>
<meta name="generator" content="Booksmith {VERSION} ({SOURCE_URL})"/>
"""

MAX_PAGE_TEXT = 400_000


def write_epub(
    path: Path | IO[bytes],
    sections: list[Section],
    metadata: Metadata,
    cover: Cover | None = None,
    notes: list[Note] | None = None,
    credit: bool = True,
) -> None:
    sections = [part for section in sections for part in split_long(section)]
    files = [f"text/section-{number:04}.xhtml" for number in range(1, len(sections) + 1)]
    toc = entries(sections, files) or [(1, Heading(1, metadata.title), files[0])]
    notes_heading = epub_heading("notes", metadata.language)
    pictures = {
        id(paragraph): f"images/picture-{number:04}.jpg"
        for number, paragraph in enumerate(
            (p for section in sections for p in section.paragraphs if p.picture), start=1
        )
    }
    if notes:
        toc.append((1, Heading(1, notes_heading), NOTES_FILE))
    colophon = colophon_page(metadata)
    if colophon:
        toc.append((1, Heading(1, epub_heading("colophon", metadata.language)), COLOPHON_FILE))

    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as epub:
        # The mimetype must come first and stay uncompressed.
        epub.writestr("mimetype", "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        epub.writestr("META-INF/container.xml", CONTAINER)
        epub.writestr(
            "EPUB/content.opf",
            package_document(
                files,
                metadata,
                cover is not None,
                bool(notes),
                credit,
                list(pictures.values()),
                colophon is not None,
            ),
        )
        epub.writestr("EPUB/style.css", STYLESHEET)
        epub.writestr("EPUB/nav.xhtml", nav_document(toc, metadata.language))
        fonts = package_files("booksmith.output.epub") / "fonts"
        for font in FONTS:
            epub.writestr(f"EPUB/fonts/{font}", (fonts / font).read_bytes())
        epub.writestr("EPUB/toc.ncx", ncx_document(toc, metadata.title, metadata.identifier))
        if cover:
            epub.writestr("EPUB/images/cover.jpg", cover.data)
            epub.writestr("EPUB/cover.xhtml", cover_page(cover, metadata))
        epub.writestr("EPUB/title.xhtml", title_page(metadata))
        for section, file in zip(sections, files, strict=True):
            epub.writestr(f"EPUB/{file}", section_page(section, metadata, pictures))
            for paragraph in section.paragraphs:
                if paragraph.picture:
                    epub.writestr(f"EPUB/{pictures[id(paragraph)]}", paragraph.picture.data)
        if notes:
            page = notes_page(
                notes, note_sources(sections, files), notes_heading, metadata.language
            )
            epub.writestr(f"EPUB/{NOTES_FILE}", page)
        if colophon:
            epub.writestr(f"EPUB/{COLOPHON_FILE}", colophon)


def split_long(section: Section) -> list[Section]:
    parts: list[list[Paragraph]] = [[]]
    size = 0
    for paragraph in section.paragraphs:
        length = len(paragraph.text.encode())
        if parts[-1] and size + length > MAX_PAGE_TEXT:
            parts.append([])
            size = 0
        parts[-1].append(paragraph)
        size += length
    if len(parts) == 1:
        return [section]
    return [
        Section(
            section.heading if index == 0 else None,
            part,
            {
                mark: note
                for mark, note in section.notes.items()
                if any(f"[{mark}]" in paragraph.text for paragraph in part)
            },
        )
        for index, part in enumerate(parts)
    ]


def note_sources(sections: list[Section], files: list[str]) -> dict[str, str]:
    sources: dict[str, str] = {}
    for section, file in zip(sections, files, strict=True):
        for note in section.notes.values():
            sources.setdefault(note.id, file)
    return sources


def package_document(
    files: list[str],
    metadata: Metadata,
    has_cover: bool,
    has_notes: bool,
    credit: bool,
    pictures: list[str],
    has_colophon: bool,
) -> str:
    modified = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    creator = f"<dc:creator>{escape(metadata.author)}</dc:creator>\n" if metadata.author else ""
    if metadata.translator:
        creator += (
            f'<dc:contributor id="translator">{escape(metadata.translator)}</dc:contributor>\n'
            '<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>\n'
        )
    for name in ("date", "publisher", "source", "rights", "description"):
        if value := getattr(metadata, name):
            creator += f"<dc:{name}>{escape(value)}</dc:{name}>\n"
    for category in metadata.categories:
        creator += f"<dc:subject>{escape(category)}</dc:subject>\n"
    items = "\n".join(
        f'<item id="s{number}" href="{file}" media-type="{XHTML}"/>'
        for number, file in enumerate(files, start=1)
    )
    fonts = "\n".join(
        f'<item id="font{number}" href="fonts/{font}" media-type="font/ttf"/>'
        for number, font in enumerate(FONTS, start=1)
    )
    images = "".join(
        f'\n<item id="picture{number}" href="{file}" media-type="image/jpeg"/>'
        for number, file in enumerate(pictures, start=1)
    )
    spine = "\n".join(f'<itemref idref="s{number}"/>' for number in range(1, len(files) + 1))
    # The cover-image property is EPUB 3; the "cover" meta is for older readers.
    cover_meta = '<meta name="cover" content="cover-image"/>\n' if has_cover else ""
    cover_items = (
        '<item id="cover-image" href="images/cover.jpg" media-type="image/jpeg" '
        'properties="cover-image"/>\n'
        f'<item id="cover" href="cover.xhtml" media-type="{XHTML}" properties="svg"/>\n'
        if has_cover
        else ""
    )
    cover_spine = '<itemref idref="cover"/>\n' if has_cover else ""
    back_items = back_spine = ""
    if has_notes:
        back_items += f'\n<item id="notes" href="{NOTES_FILE}" media-type="{XHTML}"/>'
        back_spine += '\n<itemref idref="notes"/>'
    if has_colophon:
        back_items += f'\n<item id="colophon" href="{COLOPHON_FILE}" media-type="{XHTML}"/>'
        back_spine += '\n<itemref idref="colophon"/>'

    return f"""\
<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book-id" \
xml:lang="{escape(metadata.language)}">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
<dc:identifier id="book-id">{escape(metadata.identifier)}</dc:identifier>
<dc:title>{escape(metadata.title)}</dc:title>
<dc:language>{escape(metadata.language)}</dc:language>
{creator}{CREDIT if credit else ""}{cover_meta}<meta property="dcterms:modified">{modified}</meta>
</metadata>
<manifest>
<item id="nav" href="nav.xhtml" media-type="{XHTML}" properties="nav"/>
<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
<item id="css" href="style.css" media-type="text/css"/>
{cover_items}<item id="title" href="title.xhtml" media-type="{XHTML}"/>
{fonts}
{items}{back_items}{images}
</manifest>
<spine toc="ncx">
{cover_spine}<itemref idref="title"/>
<itemref idref="nav"/>
{spine}{back_spine}
</spine>
</package>
"""
