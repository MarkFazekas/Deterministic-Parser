# Product requirements

What the owner asked for, condensed from the kickoff brief of 2026-12-27. Only the owner's decisions and wishes belong here; findings and proposals live in [`docs/ai`](../ai/).

## The parts

1. **Deterministic parser.** Reads a born-digital PDF, tries to match it to a known schema, and returns the schema version with the extracted data.
2. **Test data generator.** Fills an HTML + CSS template and produces a PDF. Used to test existing and new schemas.
3. **Dev loop.** When a PDF cannot be parsed character for character, a developer extends the generator and the schema library. AI may help but is never required.

Order of work: the generator first, then the parser once the generator produces stable, complex and varied test data.

## Test data generator

- A TypeScript core, usable from a CLI and from a UI, by a human or by an AI.
- Templates are organised as type / template / version, for example Invoice / Stripe / 0001, Invoice / Wise / 0001, Bank statement / Wise / 0001.
- Users can upload an HTML + CSS template from the UI and from the CLI.
- A template can have settings that show or hide parts of the document.
- Output is PDF only at first.
- **First milestone:** a fully working, stateless invoice generator UI, comparable to the [Wise invoice generator](https://wise.com/us/invoice-generator/).
- Templates come from the Wise Word template the owner supplied, from templates found online, and from sanitised recreations of the owner's own invoices.
- Later: a full terms and conditions editor with pagination. Not part of the first milestone.

## Deterministic parser

- Invoices first. Later bank transactions and statements, terms and conditions, bank notices and other unstructured but not scanned PDFs.
- Expected scale: 1,000 to 10,000 schemas per document type.
- The first deliverable is a Python core only. A FastAPI service with its own UI, independent of the generator, comes later, and so does an MCP server.
- Schemas live in this repository at first. Much later the engine and the schemas are separated.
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

## Dev loop

- A developer takes the failed PDF and the best-match data and runs a skill in this repository (working name `update-schema-library`). The session reads the PDF both as an image and as parsed data, then creates or changes the generator template and the schema.
- The product code never calls an AI and contains none.
- Any human can do the same work by hand.

## Private documents

- The owner will give access to personal invoices for local development.
- Originals never enter the repository. Only templates recreated from them may be committed. This also binds the AI-assisted dev loop.
