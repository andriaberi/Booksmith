import zipfile
from dataclasses import replace
from pathlib import Path
from xml.dom import minidom
from xml.etree import ElementTree

import pytest

from booksmith.layout import Heading, Note, Paragraph, Section
from booksmith.output.cover import Cover
from booksmith.output.epub import Metadata, write_epub
from booksmith.page import Line

METADATA = Metadata(title="საბრალონი", author="ვიქტორ ჰიუგო", language="ka", identifier="urn:x")


def paragraph(text: str) -> Paragraph:
    return Paragraph(text, 1)


SECTIONS = [
    Section(None, [paragraph("წინასიტყვაობა & <შესავალი>")]),
    Section(Heading(1, "წიგნი პირველი", "კაცი მართალი")),
    Section(Heading(2, "თავი პირველი", "ბატონი მირიელი"), [paragraph("ერთი."), paragraph("ორი.")]),
    Section(Heading(2, "თავი მეორე"), [paragraph("სამი.")]),
    Section(Heading(1, "წიგნი მეორე")),
    Section(Heading(2, "თავი პირველი"), [paragraph("ოთხი.")]),
]


def written(tmp_path: Path) -> zipfile.ZipFile:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, METADATA)
    return zipfile.ZipFile(path)


def test_mimetype_comes_first_uncompressed(tmp_path: Path) -> None:
    epub = written(tmp_path)
    first = epub.infolist()[0]
    assert first.filename == "mimetype"
    assert first.compress_type == zipfile.ZIP_STORED
    assert epub.read("mimetype") == b"application/epub+zip"


def test_every_file_is_well_formed_xml(tmp_path: Path) -> None:
    epub = written(tmp_path)
    for name in epub.namelist():
        if name.endswith((".xhtml", ".opf", ".ncx", ".xml")):
            minidom.parseString(epub.read(name))


def test_each_section_is_its_own_page(tmp_path: Path) -> None:
    epub = written(tmp_path)
    pages = sorted(n for n in epub.namelist() if n.startswith("EPUB/text/"))
    assert len(pages) == len(SECTIONS)
    chapter = epub.read(pages[2]).decode()
    assert '<h2><span class="label">თავი პირველი</span>ბატონი მირიელი</h2>' in chapter
    assert "<p>ერთი.</p>" in chapter


def test_text_is_escaped(tmp_path: Path) -> None:
    front = written(tmp_path).read("EPUB/text/section-0001.xhtml").decode()
    assert "წინასიტყვაობა &amp; &lt;შესავალი&gt;" in front


def test_language_is_set_everywhere(tmp_path: Path) -> None:
    epub = written(tmp_path)
    assert "<dc:language>ka</dc:language>" in epub.read("EPUB/content.opf").decode()
    assert 'xml:lang="ka"' in epub.read("EPUB/text/section-0003.xhtml").decode()


def test_table_of_contents_is_nested(tmp_path: Path) -> None:
    nav = ElementTree.fromstring(written(tmp_path).read("EPUB/nav.xhtml"))
    xhtml = "{http://www.w3.org/1999/xhtml}"

    def text(link: ElementTree.Element) -> str:
        return "".join(link.itertext())

    books = nav.findall(f".//{xhtml}nav/{xhtml}ol/{xhtml}li")
    assert [text(book.find(f"{xhtml}a")) for book in books] == [  # type: ignore[arg-type]
        "წიგნი პირველი: კაცი მართალი",
        "წიგნი მეორე",
    ]
    chapters = books[0].findall(f"{xhtml}ol/{xhtml}li/{xhtml}a")
    assert [text(chapter) for chapter in chapters] == [
        "თავი პირველი: ბატონი მირიელი",
        "თავი მეორე",
    ]


def test_contents_marks_parts_holding_chapters(tmp_path: Path) -> None:
    nav = written(tmp_path).read("EPUB/nav.xhtml").decode()
    assert '<li class="group"><a href="text/section-0002.xhtml"><span class="label">' in nav
    assert '<span class="label">თავი პირველი:</span> ბატონი მირიელი</a>' in nav


def test_heading_without_title_shows_its_label_as_the_title(tmp_path: Path) -> None:
    chapter = written(tmp_path).read("EPUB/text/section-0004.xhtml").decode()
    assert "<h2>თავი მეორე</h2>" in chapter


def test_fonts_are_embedded(tmp_path: Path) -> None:
    epub = written(tmp_path)
    assert "EPUB/fonts/NotoSerifGeorgian-Regular.ttf" in epub.namelist()
    assert 'media-type="font/ttf"' in epub.read("EPUB/content.opf").decode()
    assert "url(fonts/NotoSerifGeorgian-Regular.ttf)" in epub.read("EPUB/style.css").decode()


def test_contents_is_a_page_of_the_book(tmp_path: Path) -> None:
    opf = written(tmp_path).read("EPUB/content.opf").decode()
    assert '<itemref idref="title"/>\n<itemref idref="nav"/>' in opf
    assert "<h1>სარჩევი</h1>" in written(tmp_path).read("EPUB/nav.xhtml").decode()


def test_cover_comes_first(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, METADATA, Cover(b"\xff\xd8jpeg", 600, 900))
    epub = zipfile.ZipFile(path)
    assert epub.read("EPUB/images/cover.jpg") == b"\xff\xd8jpeg"
    opf = epub.read("EPUB/content.opf").decode()
    assert 'properties="cover-image"' in opf
    assert '<meta name="cover" content="cover-image"/>' in opf
    assert '<spine toc="ncx">\n<itemref idref="cover"/>' in opf
    page = epub.read("EPUB/cover.xhtml").decode()
    assert 'viewBox="0 0 600 900"' in page
    minidom.parseString(page)


def test_metadata_credits_booksmith_as_the_producer(tmp_path: Path) -> None:
    opf = written(tmp_path).read("EPUB/content.opf").decode()

    assert '<dc:contributor id="producer">Booksmith</dc:contributor>' in opf
    assert '<meta refines="#producer" property="role" scheme="marc:relators">bkp</meta>' in opf
    assert '<meta name="generator" content="Booksmith ' in opf
    assert "https://github.com/andriaberi/Booksmith" in opf
    assert opf.count("<dc:creator>") == 1


def test_library_metadata_is_written_and_credited(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    metadata = replace(
        METADATA,
        date="1862",
        translator="ნიკო & სხვ.",
        source="1950 edition",
        rights="Public domain",
        description="A novel.",
        publisher="ეტრატი",
    )
    write_epub(path, SECTIONS, metadata)
    epub = zipfile.ZipFile(path)
    opf = epub.read("EPUB/content.opf").decode()
    title = epub.read("EPUB/title.xhtml").decode()

    assert '<dc:contributor id="translator">ნიკო &amp; სხვ.</dc:contributor>' in opf
    assert '<meta refines="#translator" property="role" scheme="marc:relators">trl</meta>' in opf
    for element in ("<dc:date>1862<", "<dc:source>1950 edition<", "<dc:rights>Public domain<"):
        assert element in opf
    assert "<dc:description>A novel.<" in opf and "<dc:publisher>ეტრატი<" in opf
    assert '<p class="credit">მთარგმნელი: ნიკო &amp; სხვ.</p>' in title
    assert '<p class="publisher">ეტრატი</p>' in title
    minidom.parseString(opf)


def test_unset_library_metadata_is_left_out(tmp_path: Path) -> None:
    epub = written(tmp_path)
    opf = epub.read("EPUB/content.opf").decode()
    assert "dc:date" not in opf and "translator" not in opf and "dc:rights" not in opf
    assert "credit" not in epub.read("EPUB/title.xhtml").decode()


def test_credit_can_be_left_out(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, METADATA, credit=False)
    opf = zipfile.ZipFile(path).read("EPUB/content.opf").decode()

    assert "Booksmith" not in opf
    assert "dc:contributor" not in opf


def test_no_cover_without_one(tmp_path: Path) -> None:
    epub = written(tmp_path)
    assert "EPUB/cover.xhtml" not in epub.namelist()
    assert "cover-image" not in epub.read("EPUB/content.opf").decode()


def test_notes_get_a_page_and_marks_link_to_them(tmp_path: Path) -> None:
    note = Note("note-1", "1", "ფრეილინა – მხლებელი.")
    chapter = Section(Heading(1, "თავი პირველი"), [paragraph("ფრეილინა[1] & [2].")])
    chapter.notes["1"] = note
    path = tmp_path / "book.epub"
    write_epub(path, [chapter], METADATA, notes=[note])
    epub = zipfile.ZipFile(path)

    text = epub.read("EPUB/text/section-0001.xhtml").decode()
    assert 'id="ref-note-1" href="../notes.xhtml#note-1">1</a> &amp; [2].' in text
    notes = epub.read("EPUB/notes.xhtml").decode()
    assert '<li id="note-1" epub:type="endnote">' in notes
    assert 'href="text/section-0001.xhtml#ref-note-1"' in notes
    minidom.parseString(notes)
    assert '<itemref idref="notes"/>' in epub.read("EPUB/content.opf").decode()
    assert '<a href="notes.xhtml">' in epub.read("EPUB/nav.xhtml").decode()


def test_note_without_a_mark_shows_no_number(tmp_path: Path) -> None:
    note = Note("note-1", "", "მერი _ ქალაქის უფროსი.")
    path = tmp_path / "book.epub"
    chapter = Section(Heading(1, "თავი პირველი"), [paragraph("ტექსტი.")])
    write_epub(path, [chapter], METADATA, notes=[note])
    notes = zipfile.ZipFile(path).read("EPUB/notes.xhtml").decode()
    assert '<li id="note-1" epub:type="endnote"><p>მერი _ ქალაქის უფროსი.</p></li>' in notes


def test_no_notes_page_without_notes(tmp_path: Path) -> None:
    assert "EPUB/notes.xhtml" not in written(tmp_path).namelist()


def test_verse_keeps_its_line_breaks(tmp_path: Path) -> None:
    lines = [Line(text, 0, 0, 0, 0) for text in ("ერთი,", "ორი & სამი")]
    verse = Paragraph("ერთი, ორი & სამი", 1, lines, verse=True)
    path = tmp_path / "book.epub"
    write_epub(path, [Section(Heading(1, "თავი პირველი"), [verse])], METADATA)
    text = zipfile.ZipFile(path).read("EPUB/text/section-0001.xhtml").decode()
    assert '<div class="verse"><p>ერთი,</p><p>ორი &amp; სამი</p></div>' in text


def test_epigraph_is_set_apart_with_its_source(tmp_path: Path) -> None:
    quote = Paragraph("დაყოვნება საქმეს შველის.", 1, epigraph=True)
    source = Paragraph("ენიუსი", 1, epigraph=True, attribution=True)
    path = tmp_path / "book.epub"
    sections = [Section(Heading(1, "V", "მოლაპარაკება"), [quote, source, paragraph("ტექსტი.")])]
    write_epub(path, sections, METADATA)
    text = zipfile.ZipFile(path).read("EPUB/text/section-0001.xhtml").decode()
    assert (
        '<div class="epigraph"><p>დაყოვნება საქმეს შველის.</p>'
        '<p class="attribution">ენიუსი</p></div>\n<p>ტექსტი.</p>'
    ) in text


def test_book_without_headings_is_listed_by_its_title(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, [Section(None, [paragraph("ერთი."), paragraph("ორი.")])], METADATA)
    epub = zipfile.ZipFile(path)
    nav = epub.read("EPUB/nav.xhtml").decode()
    assert '<a href="text/section-0001.xhtml">' in nav
    assert "საბრალონი" in nav
    assert "<navPoint" in epub.read("EPUB/toc.ncx").decode()


def test_long_section_goes_on_over_several_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("booksmith.output.epub.writer.MAX_PAGE_TEXT", 15)
    first, second = Note("note-1", "1", "პირველი."), Note("note-2", "2", "მეორე.")
    chapter = Section(
        Heading(1, "თავი პირველი"),
        [paragraph("first text[1]"), paragraph("second text"), paragraph("third[2]")],
        {"1": first, "2": second},
    )
    path = tmp_path / "book.epub"
    write_epub(path, [chapter], METADATA, notes=[first, second])
    epub = zipfile.ZipFile(path)
    pages = sorted(n for n in epub.namelist() if n.startswith("EPUB/text/"))
    assert pages == [f"EPUB/text/section-000{n}.xhtml" for n in (1, 2, 3)]
    assert "<h1" in epub.read(pages[0]).decode()
    assert "<h1" not in epub.read(pages[2]).decode()
    nav = epub.read("EPUB/nav.xhtml").decode()
    assert nav.count('href="text/') == 1
    notes = epub.read("EPUB/notes.xhtml").decode()
    assert 'href="text/section-0001.xhtml#ref-note-1"' in notes
    assert 'href="text/section-0003.xhtml#ref-note-2"' in notes


def test_italics_and_bold_are_kept(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    sections = [Section(None, [paragraph("A <i>very</i> good day & <b>not</b> over.")])]
    write_epub(path, sections, METADATA)
    page = zipfile.ZipFile(path).read("EPUB/text/section-0001.xhtml").decode()
    assert "<p>A <em>very</em> good day &amp; <strong>not</strong> over.</p>" in page


def test_colophon_gets_a_spaced_page_at_the_end(tmp_path: Path) -> None:
    metadata = replace(
        METADATA,
        colophon="Cover design\nNino & K.\r\n\r\n  \n\nMade with\nBooksmith",
        rights="CC BY-SA 4.0",
    )
    note = Note("note-1", "1", "შენიშვნა.")
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, metadata, notes=[note])
    epub = zipfile.ZipFile(path)
    page = epub.read("EPUB/about.xhtml").decode()
    minidom.parseString(page)
    assert "<h1>გამოცემის შესახებ</h1>" in page
    assert page.count("<p") == 2
    assert "<p>Cover design<br/>Nino &amp; K.</p>" in page
    # The rights stay in the metadata only; the end page has just what was written.
    assert "CC BY-SA 4.0" not in page
    opf = epub.read("EPUB/content.opf").decode()
    assert opf.index('<itemref idref="notes"/>') < opf.index('<itemref idref="colophon"/>')
    nav = epub.read("EPUB/nav.xhtml").decode()
    assert nav.index('href="notes.xhtml"') < nav.index('href="about.xhtml"')


def test_no_colophon_page_without_colophon_even_with_rights(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, replace(METADATA, colophon=" \n\n ", rights="Public domain"))
    epub = zipfile.ZipFile(path)
    assert "EPUB/about.xhtml" not in epub.namelist()
    assert "colophon" not in epub.read("EPUB/content.opf").decode()


def test_categories_become_subjects(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, replace(METADATA, categories=["story", "R&D"]))
    opf = zipfile.ZipFile(path).read("EPUB/content.opf").decode()
    assert "<dc:subject>story</dc:subject>" in opf and "<dc:subject>R&amp;D</dc:subject>" in opf
