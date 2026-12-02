# Credits Page Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** End each EPUB with a credits page built from user-written `credits` text plus `rights`.

**Architecture:** A new optional `Metadata.credits` string, checked in `Book.problems()`. A `credits_page()` in `epub/pages.py` renders it, and `write_epub` adds it last to the zip, manifest, spine and table of contents, the same way the notes page is added.

**Tech Stack:** Python 3, pytest, stdlib `zipfile`/`html`.

**Spec:** `docs/superpowers/specs/2026-12-01-credits-page-design.md`

## Global Constraints

- `credits` is written by a person and never guessed from the PDF.
- No page when both `credits` and `rights` are empty, so existing books come out byte-for-byte the same apart from the `modified` timestamp.
- Heading words: en `credits = "Credits"`, ka `credits = "კრედიტები"`.
- Commits: `feat:`/`test:` prefixes, with no co-author trailer. Push after each commit.

## Review Focus

- A `credits` value with only whitespace or blank lines: no page (unless `rights` is set) and no empty `<p>`.
- `&`, `<` in credits or rights: escaped, and the page parses as XML.
- Windows line endings (`\r\n\r\n`) between credits: still split into blocks.
- A book.json saved before this change (no `credits` key): reads back with `credits is None`.
- A book with both notes and credits: credits comes after notes in the spine and in the table of contents.

---

### Task 1: `credits` metadata field

**Files:**
- Modify: `src/booksmith/epub/models.py` (add field after `publisher`)
- Modify: `src/booksmith/book.py:179` (add `"credits"` to the text-or-none loop)
- Test: `tests/test_book.py`

**Interfaces:**
- Produces: `Metadata.credits: str | None = None`

- [ ] **Step 1: Write the failing tests.** In `test_library_metadata_reads_back_and_may_be_missing`, also set `book.metadata.credits = "Cover design\nNino K."`, and also `del data["metadata"]["credits"]`. Then assert `Book.from_dict(data).metadata.credits is None`. Add a parametrize case to `test_problems_in_edited_data`: `(lambda d: d["metadata"].update(credits=3), "the credits must be text")`.
- [ ] **Step 2: Run** `pytest tests/test_book.py -q`. Expected: FAIL (unexpected keyword `credits` / missing problem).
- [ ] **Step 3: Add the field and the check.** The loop's message reads "the credits must be text", which is fine as is.
- [ ] **Step 4: Run** `pytest tests/test_book.py -q`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: Hold credits written for the book` and push.

### Task 2: Credits page

**Files:**
- Modify: `src/booksmith/languages/__init__.py:21` (`HEADINGS` gains `"credits"`)
- Modify: `src/booksmith/languages/en.toml`, `ka.toml` (`[headings]` gains `credits`)
- Modify: `src/booksmith/epub/pages.py` (new `credits_page`)
- Modify: `src/booksmith/epub/writer.py` (write, manifest, spine, toc)
- Modify: `src/booksmith/epub/style.py` (`.credits` styles after `.titlepage`)
- Test: `tests/epub/test_writer.py`

**Interfaces:**
- Consumes: `Metadata.credits` (Task 1)
- Produces: `credits_page(metadata: Metadata) -> str | None` returns `None` when there is nothing to show. `CREDITS_FILE = "credits.xhtml"` in `writer.py`.

- [ ] **Step 1: Write the failing tests** in `tests/epub/test_writer.py`:

```python
def test_credits_get_a_spaced_page_at_the_end(tmp_path: Path) -> None:
    metadata = replace(
        METADATA,
        credits="Cover design\nNino & K.\r\n\r\n  \n\nMade with\nBooksmith",
        rights="CC BY-SA 4.0",
    )
    note = Note("note-1", "1", "შენიშვნა.")
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, metadata, notes=[note])
    epub = zipfile.ZipFile(path)
    page = epub.read("EPUB/credits.xhtml").decode()
    minidom.parseString(page)
    assert "<h1>კრედიტები</h1>" in page
    assert page.count("<p") == 3
    assert "<p>Cover design<br/>Nino &amp; K.</p>" in page
    assert page.index("Made with") < page.index('<p class="rights">CC BY-SA 4.0</p>')
    opf = epub.read("EPUB/content.opf").decode()
    assert opf.index('<itemref idref="notes"/>') < opf.index('<itemref idref="credits"/>')
    nav = epub.read("EPUB/nav.xhtml").decode()
    assert nav.index('href="notes.xhtml"') < nav.index('href="credits.xhtml"')


def test_rights_alone_make_a_credits_page(tmp_path: Path) -> None:
    path = tmp_path / "book.epub"
    write_epub(path, SECTIONS, replace(METADATA, credits=" \n\n ", rights="Public domain"))
    page = zipfile.ZipFile(path).read("EPUB/credits.xhtml").decode()
    assert page.count("<p") == 1


def test_no_credits_page_without_credits_or_rights(tmp_path: Path) -> None:
    epub = written(tmp_path)
    assert "EPUB/credits.xhtml" not in epub.namelist()
    assert "credits" not in epub.read("EPUB/content.opf").decode()
```

- [ ] **Step 2: Run** `pytest tests/epub/test_writer.py -q`. Expected: the first two FAIL (no `credits.xhtml`), and the third passes.
- [ ] **Step 3: Add the heading** to `HEADINGS` and to both toml files.
- [ ] **Step 4: Implement `credits_page`.** Split `credits` on `re.split(r"\r?\n\s*\n", text)` and drop blocks that are blank after `strip()`. Each block becomes `<p>` with its lines escaped and joined by `<br/>`. `rights` becomes `<p class="rights">`. Wrap everything in `<section class="credits" epub:type="colophon">` with `<h1>{epub_heading("credits", language)}</h1>`, and render through `page(...)` like `notes_page`. Return `None` when there are no blocks and no rights.
- [ ] **Step 5: Wire it into `write_epub`.** Mirror the notes page. Compute the page before the toc is finished, and append `(1, Heading(1, credits_heading), CREDITS_FILE)` to `toc` after the notes entry. Write `EPUB/credits.xhtml` last. Pass `has_credits` to `package_document`, which adds `<item id="credits" …>` and `<itemref idref="credits"/>` after the notes ones.
- [ ] **Step 6: Add styles.** `.credits` is centred. `.credits p` has `text-indent: 0` and `margin: 0 0 2em`. `.credits .rights` has `margin-top: 3em` and `font-size: 0.9em`.
- [ ] **Step 7: Run** `pytest -q`. Expected: all PASS, including `tests/test_languages.py` with the new heading.
- [ ] **Step 8: Commit** `feat: End the book with a credits page from the credits and rights` and push.
