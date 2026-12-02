# SPDX-License-Identifier: AGPL-3.0-or-later
"""Convert PDF books into well-structured, reflowable EPUBs."""

from importlib.metadata import PackageNotFoundError, version

from booksmith.book import Book, HeadingBlock, PictureBlock, TextBlock
from booksmith.errors import BookError, ConvertError
from booksmith.pdf import render_page
from booksmith.pipeline import (
    STEPS,
    Options,
    Result,
    convert,
    read_book,
    write_book,
)

try:
    __version__ = version("booksmith")
except PackageNotFoundError:
    __version__ = "0"

__all__ = [
    "STEPS",
    "Book",
    "BookError",
    "ConvertError",
    "HeadingBlock",
    "Options",
    "PictureBlock",
    "Result",
    "TextBlock",
    "convert",
    "read_book",
    "render_page",
    "write_book",
]
