from dataclasses import dataclass


@dataclass
class Metadata:
    title: str
    author: str | None
    language: str
    identifier: str  # stable across reconversions
    # Filled in by a person, never guessed from the PDF.
    date: str | None = None  # the original's: "1884", "1884-05" or "1884-05-23"
    translator: str | None = None
    source: str | None = None  # the edition the text follows
    rights: str | None = None
    description: str | None = None
    publisher: str | None = None
    colophon: str | None = None  # the end page's text: parts split by blank lines
