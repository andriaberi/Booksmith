# End page ("About this edition")

## Why

Books made with Booksmith will be published. A published book should show readers the
additional information about it: the license, the source edition, credits (cover design,
editing, the tool that made it) and anything else the publisher wants to say. Today
`rights` and `source` exist only in the hidden package metadata, which most reading apps
never show.

## Approaches

- **One free-text `colophon` field, blank lines separate parts (chosen).** The smallest
  change that gives each part its own spaced block. Easy to type in any form.
- Label + text pairs. Allows styling labels apart from names, but needs a row editor in
  every form. Not needed now.
- Fixed fields (license, designer, engine…). Rejected: the user decides what goes there.

## Design

- `Metadata.colophon: str | None`, written by a person and never guessed from the PDF.
  `book.py` checks it like the other optional text fields.
- `about.xhtml` is the last page, after the notes (`epub:type="colophon"`). It has the
  translated heading "About this edition" / "ამ გამოცემის შესახებ", then each
  blank-line-separated part of `colophon` as its own spaced block, with line breaks kept
  inside a block, then `rights` as the final block when set. It is listed in the spine
  and table of contents.
- When both `colophon` and `rights` are empty, no page is written, so existing books
  come out unchanged.
- `colophon` is added to `HEADINGS` and to `en.toml` and `ka.toml`.

## Not now

Separate styling for labels and names, generated text, and the Bookflow editor field
(a follow-up in that repo).

## Tests

- The page is written with one block per part and `rights` as the last block.
- No page is written when both fields are empty.
