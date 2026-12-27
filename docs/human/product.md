# Product requirements

What the owner asked for, condensed from the kickoff brief of 2026-12-27 and later decisions. Only the owner's decisions and wishes belong here; findings and proposals live in [`docs/ai`](../ai/).

## The parts

1. **Deterministic parser.** Reads a born-digital PDF, tries to match it to a known schema, and returns the schema version with the extracted data.
2. **Test data generator.** Fills an HTML + CSS template and produces a PDF, as a real invoice or as test data for the parser.
3. **Dev loop.** When a PDF cannot be parsed character for character, a developer extends the generator and the schema library. AI may help but is never required.

The generator and the parser are fully independent; see [ADR 0001](../adr/0001-generator-and-parser-are-independent.md). Terms such as "schema" and "input schema" are defined in the [glossary](../../GLOSSARY.md).

Order of work: the generator first, then the parser once the generator produces stable, complex and varied test data.

## Test data generator

- It has two equal goals: real invoices for business partners, and test data for the parser. Where they conflict, the real user wins in the UI, and rare cases go to advanced settings or to the JSON only.
- A TypeScript core, usable from a CLI and from a UI, by a human or by an AI.
- The users are abroad. The UI is in English.
- A user fills a template in the UI, an AI through the CLI or another interface.
- New templates are added to the repository in the dev loop, by a developer or an AI session. The UI offers the templates that exist, with their settings; it has no template upload.
- Output is PDF only at first.

### First milestone

- A fully working, stateless invoice generator UI, better than the [Wise invoice generator](https://wise.com/us/invoice-generator/). Business partners should be able to send a proper PDF from it instead of a Word file.
- It makes normal invoices only, no other invoice kinds.
- Hungarian invoice rules are not part of it. The fields of a template for the Hungarian tax authority's online invoicing tool are worked out when the owner brings an example.
- Later: a full terms and conditions editor with pagination.

### Second milestone

- The second document type is the transaction statement, after a real example the owner supplied.
- The bank's name is input, and its logo is picked from the computer. A Revolut statement can be made too.

### Templates

- Templates are organised as type / template / version. The order of work:
  1. Invoice / Wise Classic / 0001. It comes from the Word file the owner supplied; the output is a PDF like that of every template.
  2. Invoice / Wise Web / 0001, from the Wise web generator.
  3. Stripe.
  4. Templates recreated from invoices the owner received, translated to English where needed, with fictional data.
- Templates found online are a later source.
- Each template has its own fields, language, tax handling, invoice kind (normal, credit note and so on), calculation and full UI page. There is no common invoice model; see [ADR 0002](../adr/0002-each-template-owns-its-whole-stack.md).
- A new design is a new template version. A field that is only sometimes shown on the same design is a setting.
- The layout of a released version changes only to fix a wrong copy of the original.
- Templates do not copy the defects of the original.
- Dates in both Wise templates print in the original's format by default, 27/12/2026 for Wise Web and 12/27/2026 for Wise Classic. The user can choose another format, but a template never offers the other's slash format, because the parser must be able to read a date in only one way. The paper size stays the original's: A4 for Wise Web, US Letter for Wise Classic.
- **Wise Classic:** the "Send money abroad with Wise." banner is a setting, off by default. The Wise logo in it is in the repository, so that the original can be reproduced as it is.
- **Wise Web:** follows the original layout while the content fits. It has no 8-item limit, never cuts text, and continues on new pages with a repeated table header.

### Calculation

- The user cannot override totals.
- Amounts can be rounded per line or only at the end. Where the original has its own way, that is the one selected at the start.
- Wise Web starts with "match Wise" selected, which prints unrounded line amounts (31.665) and rounds only at the end. The other settings print 31.67.

### UI and output

- The UI is a static site. It works standalone: the browser's print dialog makes the PDF. The user can also enter the address of a server that runs the CLI's renderer, above the template picker. The browser keeps it in local storage. The UI checks whether it answers and shows a one-click PDF button only if it does. The parser must read the PDFs of both.
- There is one UI for local use, GitHub Pages and Cloudflare Pages. Little effort goes into differences between them.
- These are the only two ways to make a PDF in the first version: Chromium through the CLI's renderer, and the browser's own print. More engines (jsPDF, WeasyPrint, Word and others) are reconsidered once the parser exists. Coordinate-based PDF generation is started only if its output really differs and that helps to test the parser.
- Nothing is stored on a server, and the browser stores nothing of an invoice automatically. The user can save the invoice as a JSON file and load it again. The same file is the input of the CLI.
- The same JSON gives the same content everywhere. Pagination may differ in a PDF printed by a browser, and PDFs do not have to be byte-identical.
- There is no live preview. It would take too much space.

### Company designs

- Templates follow the design of the real invoices and carry the company's name, because the parser has to recognise those layouts. The CSS is our own work, rebuilt from the extracted PDF data.
- The logo can be chosen in the UI with a file picker. A company's logo is one separate file, so it can be deleted if the company objects. Anything else a company objects to is removed as well.
- For a protected font, the generator uses the closest available one. Finding a very close one is worth real effort for every new font. Run locally on Windows, with the UI alone or with the backend renderer, it can use the installed original, such as Segoe UI.
- If a font's own licence allows it to be in the repository with a notice, the original is included with that notice.
- Test PDFs exist with the protected font as well as with the free one, because the parser must read both. The protected version is generated once on Windows and committed.
- No "SAMPLE" mark is added, because it would get in the way of a later OCR step. The exception is a template whose real source document carries one.
- The UI's disclaimer is only: "Not certified invoicing software."
- The templates folder gets a `NOTES.md` with this text:

> - These templates produce test data for the parser. They are not affiliated with or endorsed by the companies they are named after.
> - They imitate the layout of real invoices but are not identical. Logos and proprietary fonts are replaced where they cannot be used, and all sample data is fictional.
> - This is not certified invoicing software. It does not report to the Hungarian tax authority (NAV).

## Deterministic parser

- Invoices first. Later bank transactions and statements, terms and conditions, bank notices and other unstructured but not scanned PDFs.
- Recognition is optimised for foreign invoices, because Hungarian ones can be synced as XML from the tax authority's system.
- Expected scale: 1,000 to 10,000 schemas per document type.
- The first deliverable is a Python core only. A FastAPI service with its own UI, independent of the generator, comes later, and so does an MCP server.
- Schemas live in this repository at first. Much later the engine and the schemas are separated.
- OCR may come later, outside the core. The core stays unchanged: when it returns an error, the service that calls it sends the file to OCR, parses it again and returns the result. The core's error tells two cases apart: no readable text, where OCR helps, and an unknown layout, which needs a new schema.
- The parser has its own Pydantic model of the output.
- The owner proposed pdfplumber but is not attached to it if another library is better.

Processing levels:

| Level | Step | Cost |
| --- | --- | --- |
| 0 | Choose a route by file type (later, when more formats exist) | trivial |
| 1 | Extract the raw content of the PDF | once per file |
| 2 | Recognise the document type; several types may match | cheap, regex or similar |
| 3 | Each schema of those types says whether the file might be its own | cheap, regex or similar |
| 4 | A candidate schema parses the file; Python code is allowed | full parse |
| 5 | If characters are left over, try the next candidate; if none succeeds, return an error with the data of the best match | |

- Invoice output is well-structured data. Terms and conditions output is probably Markdown.
- Later input formats: TSV, CSV, XSL, XML, XLS, XLSX, DOC, DOCX and others, with the same loop.

### Test PDFs

- The generator commits sample pairs, each an `input.json` and its PDF. A human or an AI copies the PDF to the parser's tests and writes the expected result there, in the parser's own structure.
- The tests also need original PDFs from the real producer. The Wise web generator makes its PDFs with jsPDF, so their internals differ from ours even when they look alike.
- Originals in the repository contain only fictional data. The rules for [private documents](#private-documents) still apply.

## Dev loop

- A developer takes the failed PDF and the best-match data and runs a skill in this repository (working name `update-schema-library`). The session reads the PDF both as an image and as parsed data, then creates or changes the generator template and the schema.
- The product code never calls an AI and contains none.
- Any human can do the same work by hand.

## Private documents

- The owner will give access to personal invoices for local development.
- These originals never enter the repository. Only templates recreated from them may be committed. This also binds the AI-assisted dev loop.
