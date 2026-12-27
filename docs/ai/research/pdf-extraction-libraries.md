# PDF extraction library for the deterministic parser

Researched 2026-12-27. **[M]** = measured in the benchmark below, **[D]** = from the linked source, **[J]** = judgement.

## Recommendation

**Use `pdfplumber` as the only source of extracted characters, reading `page.chars` and never `extract_text()` for accounting.** Keep it behind a small adapter that returns our own character, rectangle and image records.

- It returned every visible character of the benchmark invoices (order not checked), invented no spaces, and kept off-page, clipped and overprinted text. [M]
- An unmapped glyph becomes a visible `(cid:N)` marker, not a plausible wrong letter. [M]
- It is MIT licensed, and includes rectangles, lines, images and table finding. [D]
- It is the slowest candidate at about 70 ms per page. That is acceptable because extraction runs once per document, not once per schema. [J]

**Use `pypdfium2` as a helper, not as a second text source.** pdfplumber already depends on it ([PyPI][plumber-pypi]). It can render pages for the development loop and answer two questions pdfplumber does not: text render mode, and whether a Unicode mapping is invalid.

**Fallback if speed becomes a problem:** `playa-pdf`. It returned the same number of characters as pdfplumber in every benchmark PDF at about 2.4 times the speed [M], but it is a small project. The adapter keeps this switch cheap.

**Avoid PyMuPDF while its licence question is open.** The owner may sell the project later, and its AGPL or commercial licence may conflict with that. [J] It is technically strong and roughly 29 times faster than pdfplumber here. [M]

`pypdfplumber` does not exist on PyPI: its [JSON endpoint](https://pypi.org/pypi/pypdfplumber/json) returned no project. The intended package is `pdfplumber`.

## Rules this implies for the parser

1. Account for **non-whitespace characters only**. Spaces may be missing from the PDF, so derive word gaps from coordinates.
2. Compare text after our own explicit normalisation. pdfplumber returns the fi ligature as one character (`U+FB01`); NFKC turns it into `fi`. Keep the raw value too.
3. Treat any `(cid:N)` as an extraction error, not as text to match.
4. Classify hidden characters explicitly (white, tiny, covered, off-page) instead of silently dropping them.
5. Read form fields and annotations separately. They are not in `page.chars`. [M]

## Comparison

| Library (tested version) | Licence | Python | Per-character data | Invents spaces? | Main problem for us |
|---|---|---|---|---|---|
| [pdfplumber][plumber-pypi] 0.11.11 | MIT | >=3.8 | box, font, size, colour, matrix | Not in `chars`; yes in `extract_text()` | Slowest; no render mode |
| [pdfminer.six][miner-pypi] 20260107 | MIT | >=3.10 | box, font, size, colour, matrix | Yes, as separate `LTAnno` objects | Default layout reorders text |
| [pypdfium2][pdfium-pypi] 5.16.1 | Apache-2.0 / BSD-3 | >=3.6 | box, font, size, colour, render mode through the raw API | Yes, flagged as generated | Loses real spaces and overprinted duplicates |
| [PyMuPDF][mupdf-pypi] 2.3 | AGPL-3.0 or commercial | >=3.11 | box, font, size, colour, alpha | Yes, flagged `synthetic` | Licence; drops off-page text |
| [pypdf][pypdf-pypi] 7.4.2 | BSD-3 | >=3.10 | Text chunks through visitors, no character boxes | Yes, not flagged | Not enough geometry |
| [playa-pdf][playa-pypi] 1.1.0 | MIT | >=3.8 | box, font, size, matrix (colour not checked) | No | Small project |
| [pdf-oxide][oxide-pypi] 0.3.82 | MIT or Apache-2.0 | >=3.11 | box, font, size, colour, render mode, sequence | No | Silently drops some characters; pre-1.0 |
| [docling-parse][docling-pypi] 7.29.1 | MIT | >=3.10 | character cells | No | Changes characters (em dash became `-`) |

Licences and Python versions are from the linked PyPI pages. The space column is measured, except `extract_text()`, which is documented in the [pdfplumber README][plumber]. All eight resolved from binary wheels for Python 3.11 and 3.14 on Linux x86_64. [M]

### Graphics and tables

- **pdfplumber:** exposes lines, rectangles, curves and images, and finds tables from lines or text alignment ([README][plumber]). It found one 5-column table per page with the right row count (16 and 15). [M]
- **PyMuPDF** found the same table sizes, and **pdf-oxide** found one table per page. [M]
- **pypdfium2** exposes path and image objects. I saw no table finder in its bindings.
- Chromium draws table borders as filled rectangles: pdfplumber reported 186 rectangles and 0 lines on page 1. Fingerprints must not rely on `page.lines`. [M]
- Table support was not checked for playa-pdf or docling-parse.

### Render order

`page.chars` followed drawing order in our test. pdfplumber groups objects by type, but its underlying `page.layout` kept characters and rectangles in one sequence, which helps to detect covered text. [M]

pdfminer.six groups characters into lines and boxes with position heuristics ([docs][miner-layout]). Its default output moved off-page text first and rotated text last. [M]

### Maintenance

| Library | Latest release | GitHub stars |
|---|---|---|
| [pdfplumber](https://github.com/jsvine/pdfplumber/releases) | 2026-11-21 | 11,000 |
| [pdfminer.six](https://github.com/pdfminer/pdfminer.six/releases) | 2026-01-07 | 7,066 |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2/releases) | 2026-12-26 | 891 |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF/releases) | 2026-12-18 | 11,395 |
| [pypdf](https://github.com/py-pdf/pypdf/releases) | 2026-12-19 | 10,349 |
| [playa-pdf](https://github.com/dhdaines/playa/releases) | 2026-03-09 | 48 |
| [pdf-oxide](https://github.com/yfedoseev/pdf_oxide/releases) | 2026-12-25 | 1,258 |
| [docling-parse](https://github.com/docling-project/docling-parse/releases) | 2026-12-11 | 364 |

pdf-oxide has published 87 PyPI releases since November 2025. It is worth another look after 1.0. [J]

### PyMuPDF licence

PyMuPDF is offered under AGPL or a commercial licence from Artifex ([docs][mupdf-about]). A public repo does not settle the matter by itself:

- Distributing a work based on it generally means licensing the whole work under AGPL-compatible terms ([sections 5 and 6][agpl]).
- Section 13 requires a **modified** version to offer its source to users who interact with it over a network ([text][agpl]). A hosted parser built on PyMuPDF could be treated as one, so a later closed service would be at risk.

This is a reading of the licence, not legal advice. PyMuPDF 2.3 also requires `onnxruntime` ([PyPI][mupdf-pypi]), an odd dependency for an AI-free parser.

## Benchmark

**Environment:** Linux x86_64 (WSL2), Intel i7-10750H, 15 GB RAM, Python 3.13.13. PDFs came from headless Chromium 156 through Playwright, plus ReportLab 5.2.0 for cases Chromium does not produce.

**Data:** invented two-page A4 invoices with accented letters (U+0150, U+0151, U+0170, U+0171), ff/fi/ffi ligatures, two-line table rows and a table continuing on page 2. Each has 2,484 non-whitespace characters. The expected text came from the browser DOM and was compared as NFKC character counts, so **order was not checked**.

**Timing:** median of 20 runs on one two-page invoice, including opening the file. Both figures are shown because the benchmark ran twice. "First parse" is the first run's two-page parse including library import. Libraries return different amounts of detail, so treat small differences as noise.

| Library | ms per page (run 1 / run 2) | First parse, ms | Missing / extra characters | Spaces found (349 expected) |
|---|---|---|---|---|
| pdfplumber | 74.4 / 69.6 | 256 | 0 / 0 | 349 |
| pdfminer.six | 66.2 / 62.7 | 217 | 0 / 0 | 351 |
| pypdfium2 | 9.7 / 10.3 | 41 | 0 / 0 | 415 |
| PyMuPDF | 2.5 / 2.4 | 66 | 0 / 0 | 349 |
| pypdf | 22.3 / 23.2 | 110 | 0 / 0 | 502 |
| playa-pdf | 29.7 / 30.1 | 112 | 0 / 0 | 349 |
| pdf-oxide | 1.7 / 2.6 | 37 | 0 / 0 | 349 |
| docling-parse | 33.5 / 34.1 | 475 | 30 / 30 | 349 |

The accented letters survived in every library.

**Determinism:** each library gave identical output in 21 consecutive runs per file. pdfplumber and pypdfium2 also gave identical hashes on Python 3.11, 3.13 and 3.14. Other operating systems and library versions were not tested. pdfplumber took 84-93 ms per page on 3.11 and 75-79 ms on 3.14 for the Chromium files.

### Difficult cases

| Case | pdfplumber | pypdfium2 | PyMuPDF | playa-pdf | pdf-oxide |
|---|---|---|---|---|---|
| Words placed with no space characters (719 gaps) | 0 spaces | 640 spaces plus line breaks | 640 spaces | 0 spaces | 0 spaces |
| Invisible (render mode 3), white, tiny or covered text | kept | kept | kept | kept | kept |
| Text outside the page | kept | kept | **dropped** | kept | **dropped** |
| Clipped text | kept in full | kept in full | visible part only | kept in full | visible part only |
| Word printed twice, 0.3 pt apart | both | **one** | both | both | **one** |
| fi ligature drawn by the font | one `U+FB01` | `f` + `i` | `f` + `i` | one `U+FB01` | `f` + `i` |
| ToUnicode removed, Chromium file | recovered | **wrong characters** | **wrong characters** | recovered | recovered |
| ToUnicode removed, ReportLab file | `(cid:N)` | control characters | control characters | `U+FFFD` | **mostly dropped** |
| Form field value | not in `chars` | not in text | included | not in text | not in text |

- pypdfium2 flagged bad mappings through `FPDFText_HasUnicodeMapError` in both files without ToUnicode. The function is declared in [PDFium's header][pdfium-h].
- PDFium marks inserted characters through `FPDFText_IsGenerated` ([header][pdfium-h]). In Chromium PDFs **all** spaces carried that flag, although the file contains real ones, and two consecutive real spaces became one in the ReportLab file. It cannot be used to count spaces.
- PyMuPDF gave the first letter of an expanded ligature the whole width and the others zero width. pypdfium2 and pdf-oxide split the width.
- Chromium leaves out `display:none`, `visibility:hidden`, `opacity:0`, far off-page and fully clipped text. White, 1 px and covered text does reach the PDF.
- pdfplumber returned a CSS soft hyphen as an ordinary space, another reason to ignore whitespace.

## Risks

- **Real invoices will be messier.** These files came from two generators. Encrypted files, Type 3 fonts, right-to-left text and other producers were not tested.
- **A perfect character match can still be wrong.** A PDF with an incorrect but valid ToUnicode table yields plausible wrong text in any library. Totals and checksums (sum of lines, tax, IBAN) are needed as a second check.
- **Upgrades can change output.** pdfplumber pins one exact pdfminer.six version ([PyPI][plumber-pypi]). Commit `uv.lock` and run golden-file tests on every upgrade.
- **PDFium is not thread-safe** ([README][pdfium]). Use processes for parallel work.
- **Untrusted uploads** need page, size and time limits. No hostile files were tested.
- **Markdown for long text** needs our own reading-order logic on top of characters. No library was evaluated for it.

## Open decisions for the owner

1. **What does "every character" cover?** Suggested: all non-whitespace characters in `page.chars`, with hidden ones reported separately, plus a warning when form fields or annotations exist.
2. **Should hidden text block a match?** Suggested: yes, unless the schema explicitly allows it.
3. **Are images and unmatched graphics part of "no leftovers"?** Text in a logo is invisible to every library here. Suggested: report images, but do not fail on them in version 1.
4. **Is PyMuPDF ruled out?** Its AGPL or commercial licence may conflict with a possible sale of the project. [J] Suggested: keep it out, including from development tools that ship with the repository.
5. **Is about 70 ms per page acceptable?** If not, decide on a target before switching to playa-pdf.

[plumber]: https://github.com/jsvine/pdfplumber
[plumber-pypi]: https://pypi.org/project/pdfplumber/
[miner-pypi]: https://pypi.org/project/pdfminer.six/
[miner-layout]: https://pdfminersix.readthedocs.io/en/latest/topic/converting_pdf_to_text.html
[pdfium]: https://github.com/pypdfium2-team/pypdfium2
[pdfium-pypi]: https://pypi.org/project/pypdfium2/
[pdfium-h]: https://pdfium.googlesource.com/pdfium/+/refs/heads/main/public/fpdf_text.h
[mupdf-pypi]: https://pypi.org/project/PyMuPDF/
[mupdf-about]: https://pymupdf.readthedocs.io/en/latest/about.html
[pypdf-pypi]: https://pypi.org/project/pypdf/
[playa-pypi]: https://pypi.org/project/playa-pdf/
[oxide-pypi]: https://pypi.org/project/pdf-oxide/
[docling-pypi]: https://pypi.org/project/docling-parse/
[agpl]: https://www.gnu.org/licenses/agpl-3.0.txt
