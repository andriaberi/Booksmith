# SPDX-License-Identifier: AGPL-3.0-or-later
import re
from dataclasses import dataclass, field

from booksmith.page import Line, Picture

# "*", "* * *", "⁂", or "---"; a lone dash opens speech.
SCENE_BREAK = re.compile(r"^(?:[*⁂•~=_]\s*)+$|^(?:[—–-]\s*){3,}$")


@dataclass
class Paragraph:
    text: str
    page: int
    lines: list[Line] = field(default_factory=list)
    verse: bool = False
    apart: bool = False
    after_page_gap: bool = False
    epigraph: bool = False
    attribution: bool = False
    # "body", "contents", "preface", "front", "title-page", "reprint" or "back".
    role: str = "body"
    picture: Picture | None = None

    @property
    def scene_break(self) -> bool:
        return is_scene_break(self.text)


def is_scene_break(text: str) -> bool:
    return SCENE_BREAK.match(text) is not None


@dataclass
class Heading:
    level: int  # 1 is the outermost division the book uses
    label: str  # "თავი მეორე", "Chapter 2"
    title: str | None = None
    page: int = field(default=0, compare=False)  # where it is printed, 0 if not known
    role: str = "body"

    @property
    def text(self) -> str:
        label = self.label.rstrip(".")
        return f"{label}: {self.title}" if self.title else label


@dataclass
class Note:
    id: str  # unique in the book
    mark: str
    text: str


@dataclass
class Section:
    heading: Heading | None
    paragraphs: list[Paragraph] = field(default_factory=list)
    notes: dict[str, Note] = field(default_factory=dict)
