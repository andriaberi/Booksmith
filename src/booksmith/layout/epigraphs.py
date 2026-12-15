# SPDX-License-Identifier: AGPL-3.0-or-later
from booksmith.labels import numeral_value
from booksmith.layout.measure import SET_APART, Layout
from booksmith.layout.paragraphs import paragraph_of
from booksmith.page import Line

from .headings import is_label, is_named_section, is_set_right
from .models import Paragraph


def take_epigraph(
    paragraphs: list[Paragraph], index: int, page: int, column: Layout
) -> tuple[list[Paragraph], int]:
    start = index
    while index < len(paragraphs) and is_epigraph_part(paragraphs[index], page, column):
        index += 1
    lines = [line for paragraph in paragraphs[start:index] for line in paragraph.lines]
    return quotations(lines, paragraphs[start].page if lines else page, column), index


def is_epigraph_part(paragraph: Paragraph, page: int, column: Layout) -> bool:
    return (
        paragraph.page in (page, page + 1)
        and not paragraph.scene_break
        and all(is_set_right(line, column) for line in paragraph.lines)
        and not is_label(paragraph, column)
        and not is_named_section(paragraph, column)
        and numeral_value(paragraph.text) is None
    )


def quotations(lines: list[Line], page: int, column: Layout) -> list[Paragraph]:
    parts: list[Paragraph] = []
    quote: list[Line] = []
    for line in lines:
        if quote and line.x0 - min(q.x0 for q in quote) > SET_APART * column.line_height:
            parts.append(paragraph_of(quote, page, epigraph=True))
            parts.append(Paragraph(line.text, page, [line], epigraph=True, attribution=True))
            quote = []
        else:
            quote.append(line)
    if quote:
        parts.append(paragraph_of(quote, page, epigraph=True))
    return parts
