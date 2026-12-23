# Booksmith

A Python library that converts Georgian PDF books into reflowable EPUBs.

Georgian books in PDF could not be turned into e-books worth reading. General converters
lose the Georgian letters, both in Word PDFs set in Sylfaen and in text typed in the old
ProgTV font, and they don't rebuild the book's structure.

Booksmith is made for these books. It recovers the Georgian text and rebuilds the book as
an EPUB that reflows to any screen, broken into volumes, parts and chapters, with a table
of contents and linked notes. It handles English books too.

It has converted 20+ books, each checked by proofreading it in full, and is covered by
300+ tests in CI.

<table>
  <tr>
    <th>The PDF</th>
    <th>Calibre's EPUB</th>
    <th>Booksmith's EPUB</th>
  </tr>
  <tr>
    <td><img src="docs/images/pdf-page.png" alt="The first page of Ilia Chavchavadze's Otaraant Kvrivi as printed in the PDF" height="460"></td>
    <td><img src="docs/images/calibre-chapter.png" alt="The same chapter in Calibre's EPUB at phone width: the title is plain text and blank lines sit between the paragraphs" height="460"></td>
    <td><img src="docs/images/epub-chapter.png" alt="The same chapter in Booksmith's EPUB at phone width, with its numbered heading and reflowed paragraphs" height="460"></td>
  </tr>
</table>

<sub>Ilia Chavchavadze, <i>ოთარაანთ ქვრივი</i> (Otaraant Kvrivi), chapter I.</sub>

## Features

- Removes page numbers, running headers and website credits
- Rebuilds paragraphs, including ones broken across pages, double-spaced text, and
  words broken at a line's end with or without a hyphen
- Finds volumes, parts and chapters, and builds the table of contents from them. It
  follows the PDF's own outline when that matches the text; a book with no headings
  gets numbered chapters wherever it leaves a blank line
- Links notes to their marks in the text, numbered or starred, and footnotes too
- Keeps the line breaks of verse, and sets epigraphs apart under their chapter
- Keeps italics and bold
- Keeps the pictures printed in the book, where they are printed
- Uses the PDF's cover, or an image you give it
- Reads the Georgian letters of Word PDFs set in Sylfaen that lost them, and Georgian
  typed in the old ProgTV font

## Installation

Booksmith is a Python library. Add it to a project straight from GitHub:

```sh
uv add "booksmith @ git+https://github.com/andriaberi/Booksmith.git"
```

### Versions

Every change to `main` that passes the checks is released on its own, as
`major.minor.patch` bumped by the commits' prefixes: `feat!:` (or a `BREAKING CHANGE:` line)
bumps major, `feat:` minor, and anything else patch, while a push of only `docs:`, `chore:`,
`ci:`, `test:`, `refactor:`, `style:` or `build:` commits releases nothing. Each is a tag and a
[GitHub release](https://github.com/andriaberi/Booksmith/releases) with its changes
listed. To stay on one release, name its tag:

```sh
uv add "booksmith @ git+https://github.com/andriaberi/Booksmith.git@v1.0.0"
```

The installed version is `booksmith.__version__`.

## Usage

### Converting

```python
from booksmith import ConvertError, Options, convert

try:
    result = convert(Options(pdf="book.pdf"), "book.epub", progress=print)
except ConvertError as e:
    print(f"Can't convert: {e}")
else:
    print(result.headings, result.paragraphs, result.notes, result.pictures, result.cover)
```

`convert` calls `progress` with the name of each step as it starts; `STEPS` lists them in
order.

| Option | Description |
|---|---|
| `pdf` | The PDF book. |
| `pages` | Convert only some pages, such as `"1-3,7,10-12"`. |
| `title` | The book's title. Default: from the PDF, else the file name. |
| `author` | The book's author. Default: from the PDF. |
| `language` | The book's language, such as `"ka"` or `"en"`. Default: detected. |
| `cover` | A cover image, a path or its bytes, used when the PDF has no cover of its own. |
| `pictures` | Keep the pictures printed in the book. Default: `True`. |
| `credit` | Name Booksmith in the EPUB's metadata, as its producer and with the release that wrote it. Readers don't show it. Default: `True`; `write_book` takes it too. |

The EPUB can be written to a path or to a binary file object such as `io.BytesIO`.

### Editing before writing

To look at the book or change it before it is written, read and write it in two steps:

```python
from booksmith import Options, read_book, write_book

book = read_book(Options(pdf="book.pdf"))  # the first three steps
book.metadata.title = "A better title"
write_book(book, "book.epub")
```

A `Book` holds the metadata, the notes, the cover and the book's blocks in reading
order: each a `HeadingBlock` (level, label, title), a `TextBlock` (a paragraph, verse
with its `lines`, or an epigraph) or a `PictureBlock` (a JPEG `data`, `width` and
`height`). A text's italics and bold are in `<i>` and `<b>` tags, `"a <i>very</i> good
day"`; a tag an edit leaves open closes at the paragraph's end. A heading starts a
section that runs to the next one. Every block has an `id`, the `page` of the PDF it is
printed on, and `include`: set it to `False` to leave the block out of the EPUB. A
left-out heading's text joins the section before it. Writing leaves the book unchanged,
so it can be written again.

A block's `role` says where it belongs. Only the body is included at first; the rest
is found and kept, to be included if wanted:

| Role | What it is |
|---|---|
| `body` | The book itself |
| `contents` | The printed table of contents, a block per page, line by line |
| `preface` | A foreword or preface, with its heading |
| `front` | Other text before the first heading: credits, a translator's note |
| `title-page` | The book's own title page, or its title and author repeated |
| `reprint` | The title page printed again before a later volume |
| `back` | Who translated or published the book, and when, after its last line |

Set `book.include_notes = False` to write the book without its notes; removing a note
from `book.notes` leaves out that note alone. Either way the marks that pointed to it
are taken out of the text.

`book.set_cover(image)` replaces the cover with an image, a path or its bytes.
`render_page("book.pdf", block.page, width=800)` gives a page of the PDF as a PNG, to
show next to the blocks printed on it.

The metadata holds the `title`, `author`, `language` and `identifier` found in the PDF.
Six more are never guessed and are left empty, to be filled in by a person: `date` (the
original's, `"1884"`, `"1884-05"` or `"1884-05-23"`), `translator`, `source` (the edition
the text follows), `rights`, `description` and `publisher`. The EPUB names whichever are
set, and its title page shows the translator, the year and, at its foot, the publisher as
given. `categories` is a list of words the library chooses, such as `["story"]`, and
the EPUB names each as a subject.

### Keeping the book between requests

`book.to_dict()` gives the book as JSON-able data, and `Book.from_dict(data)` reads it
back. Fields it doesn't know are ignored and missing optional ones get their defaults, so
data from a newer or older Booksmith still reads; data of another version, or with a
required part missing or of the wrong kind, raises `BookError`.

`book.problems()` lists what an edit has broken, such as a heading without a label, an
unknown role or nothing left to write; `write_book` refuses a book with problems.

### Errors

Every error is a `ConvertError` with a message to show: a PDF, page or cover that can't
be read, an output that can't be written, or a `BookError` for book data that can't be
used.

## Limitations

- Scanned PDFs need a text layer first. `ocrmypdf` can add one.
- Chapters are found by their headings ("თავი I", "Chapter 3", "XII"), or by blank
  lines in a book with none. A blank line at a page's top or foot is seen by the page
  starting lower or ending higher than the book's pages do; one that falls exactly
  between two full pages can't be seen, so such a chapter break is missed. A book
  with neither headings nor blank lines comes out as one text, listed by its title.
- Footnotes at the bottom of a page are linked when their marks are set raised in the
  text, as Word sets them, or glued to the word they follow: "word12", "word.12",
  "word*". A footnote whose mark isn't found on its page is removed.
- Pictures are kept when the PDF holds them as images; charts and drawings made of
  lines are not. A picture goes between paragraphs, so one printed in the middle of a
  paragraph comes after it. A scanned book's pictures are not kept: each of its pages
  is one.
- Only languages with a file in `src/booksmith/languages/` are detected; for others pass
  `language`.

## Languages

The words Booksmith reads books with, such as "თავი" and "Chapter", the contents and
notes titles, and its own headings, are in `src/booksmith/languages/`, one TOML file per
language named by its code (`ka.toml`, `en.toml`). To add a language, copy one, name it by
the new code and fill in every field. It is picked up on its own: books in its script are
detected as it, and its `common` words tell it from other languages in the same script.

## Development

From a clone of the repository:

```sh
make install
```

This creates a virtual environment in `.venv` with Booksmith installed from the folder,
so changes take effect at once. To try a book, run `.venv/bin/python` and convert it:

```python
from booksmith import Options, convert

result = convert(Options(pdf="book.pdf"), "book.epub", progress=print)
print(result.headings, result.paragraphs, result.notes, result.pictures, result.cover)
```

| Command | Description |
|---|---|
| `make check` | Lint, type-check and test |
| `make format` | Format the code |
| `make test` | Run the tests |
| `make clean` | Remove caches |

## Contributing

Contributions are welcome under the [Developer Certificate of Origin](https://developercertificate.org/):
sign off each commit (`git commit -s`) to certify you wrote it, or otherwise have the right
to submit it under this project's license. See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)
and the [code of conduct](docs/CODE_OF_CONDUCT.md). Security problems go privately, as
[docs/SECURITY.md](docs/SECURITY.md) says.

## License

[GNU AGPL-3.0](LICENSE) or later, with one added term (see [NOTICE](NOTICE)): anything
that uses Booksmith, including a website built on it, must show its users this credit:

> Uses Booksmith by Andria Beridze (https://github.com/andriaberi/Booksmith)

Under the AGPL, anyone who shares a program built on Booksmith, or runs one as a service
for others, must also offer its source under the same license. PyMuPDF, which Booksmith
reads PDFs with, is AGPL too. The embedded Noto fonts are under the SIL Open Font
License (`src/booksmith/output/epub/fonts/OFL.txt`).
