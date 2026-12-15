# SPDX-License-Identifier: AGPL-3.0-or-later
import re
import unicodedata

# "ფრეილინა[1]"
NOTE_MARK = re.compile(r"\[(\d+)\]")

# "pneumonia⁅79⁆", "word⁅*⁆"
RAISED_OPEN, RAISED_CLOSE = "⁅", "⁆"
RAISED_MARK = re.compile(rf"{RAISED_OPEN}(\d+|[*†‡]+){RAISED_CLOSE}")


def script_of(char: str) -> str | None:
    if not char.isalpha():
        return None
    return unicodedata.name(char, "").split(" ", 1)[0] or None
