# Credits page

## Why

Books made with booksmith will be published. A published book should show its credits
(cover design, editing, the tool that made it…) and its license to readers. Today
`rights` and `source` exist only in the hidden package metadata, which most reading
apps never show.

## Approaches

- **One free-text `credits` field, blank lines separate credits (chosen).** Smallest
  change that gives each credit its own spaced block. Easy to type in any form.
- Label + text pairs. Allows styling labels apart from names, but needs a row editor
  in every form. Not needed now.
- Fixed fields (license, designer, engine…). Rejected: the user chooses the labels.

## Design

- `Metadata.credits: str | None`, written by a person and never guessed from the PDF.
  `book.py` checks it like the other optional text fields.
- `credits.xhtml` is the last page, after the notes. It has the translated "Credits"
  heading, then each blank-line-separated block of `credits` as its own spaced block,
  then `rights` as the final block when set. It is listed in the spine and table of
  contents.
- When both `credits` and `rights` are empty, no page is written, so existing books
  come out unchanged.
- `credits` is added to `HEADINGS`, with headings in `en.toml` ("Credits") and
  `ka.toml` ("კრედიტები").

## Not now

Separate styling for labels and names, generated credits, and the Bookflow editor field
(a follow-up in that repo).

## Tests

- The page is written with one block per credit and `rights` as the last block.
- No page is written when both fields are empty.
