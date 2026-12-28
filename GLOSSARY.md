# Deterministic Parser

Turns born-digital PDFs into structured data, and generates PDFs that serve as real documents and as test data.

## Language

### Shared

**Document type**:
A kind of document, such as invoice, bank statement or terms and conditions.
_Avoid_: Category

**Dev loop**:
The work of extending the templates and the schema library when a PDF cannot be parsed completely. A human can do all of it; AI is optional.
_Avoid_: AI loop

**Layout**:
What the documents of one design have in common: fixed texts, places and fonts. A template makes documents of one layout, and a schema reads them. One billing program can give many issuers the same layout.
_Avoid_: Design family, issuer

**Invoice kind**:
What an invoice is for, such as a normal invoice or a credit note. It is a level below the document type.
_Avoid_: Invoice type, document type

### Generator

**Generator**:
The part that turns input into a PDF, for real use or as test data.
_Avoid_: Invoice app, renderer

**Template**:
A document design the generator can fill, identified by document type and name, such as Invoice / Wise Web.
_Avoid_: Schema, layout, theme

**Template version**:
One numbered design of a template, such as 0001. A different design is a new version.
_Avoid_: Variant

**Input schema**:
The definition of the data one template accepts. Always written with "input".
_Avoid_: Schema, invoice model

**Setting**:
A choice about how a template version presents or rounds the same data, such as showing a banner. It is not part of the data.
_Avoid_: Option, flag

**Sample pair**:
An input file and the PDF the generator made from it, both with fictional data.
_Avoid_: Fixture, golden file

**Render server**:
The program that the CLI starts on a user's machine to make PDFs for the web page. It stores nothing.
_Avoid_: Backend, PDF service

### Parser

**Parser**:
The part that reads a PDF and returns the matching schema version with the extracted data.
_Avoid_: Reader, extractor

**Schema**:
The parser's recogniser and parser for one document layout, or for several that it recognises reliably. "Schema" alone always means this; the JSON Schema standard is always written in full.
_Avoid_: Template, parser model

**Schema version**:
One numbered state of a schema for one design of its layout. A new layout is a new version; a fix for the same layout is not.
_Avoid_: Revision

**Output model**:
The definition of the data one schema returns. It inherits from the model of its document type.
_Avoid_: Parsed schema, output schema, invoice model

**Candidate**:
A schema whose cheap check says that the file might be its own.
_Avoid_: Match

**Complete parse**:
A parse in which every visible non-whitespace character is accounted for exactly once and no filled form field is left unhandled.
_Avoid_: Full match, perfect parse

**Leftover**:
A visible non-whitespace character that a candidate could not account for.
_Avoid_: Remainder, unmatched text

**Best match**:
The candidate with the fewest leftovers when no parse is complete.
_Avoid_: Closest schema

**Label**:
Text that says what the text next to it is, such as "Due date" beside a date. A schema recognises it by its place and role; its wording is only one signal and may differ between documents of the same layout, for example in another language.
_Avoid_: Caption, field name, fixed text

**Fixed text**:
Text that has the same wording in every document of a layout and is not a label, such as the name of the company in the footer.
_Avoid_: Static text, boilerplate

**Variable text**:
Text that is not a data field but may differ between documents of the same layout, such as a legal notice.
_Avoid_: Boilerplate, free text

**Original PDF**:
A PDF made by the real producer of a design, not by the generator.
_Avoid_: Real PDF, source PDF
