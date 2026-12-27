# Deterministic Parser

Turns born-digital PDFs into structured data, and generates PDFs that serve as real invoices and as test documents.

## Language

### Shared

**Document type**:
A kind of document, such as invoice, bank statement or terms and conditions.
_Avoid_: Category

**Dev loop**:
The work of extending the templates and the schema library when a PDF cannot be parsed completely. A human can do all of it; AI is optional.
_Avoid_: AI loop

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
A choice about how a template version presents or rounds the same invoice data, such as showing a banner. It is not part of the invoice data.
_Avoid_: Option, flag

**Sample pair**:
An input file and the PDF the generator made from it, both with fictional data.
_Avoid_: Fixture, golden file

### Parser

**Parser**:
The part that reads a PDF and returns the matching schema version with the extracted data.
_Avoid_: Reader, extractor

**Schema**:
The parser's recogniser and parser for one document layout. "Schema" alone always means this; the JSON Schema standard is always written in full.
_Avoid_: Template, parser model

**Original PDF**:
A PDF made by the real producer of a design, not by the generator.
_Avoid_: Real PDF, source PDF
