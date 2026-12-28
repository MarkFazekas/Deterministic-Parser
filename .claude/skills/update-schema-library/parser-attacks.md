# Attacks on a schema

Each of these gave a wrong complete result in a real schema. Carry each over to every place of the new layout where it fits, not only to that of the example. An attack fails, as it should, when the text becomes a leftover, or a warning where the [guide](../../../libs/parser/src/deterministic_parser/schemas/README.md) asks for one.

Make the PDFs with the `made_*.py` modules in `libs/parser/tests`. Start with a scan: put a stray word, and then a stray number, at a grid of places over each page. It finds most of the defects. A complete result that has the stray text in a value, or does not mention it, is one.

## Places

- A text beside a value or a wrapped line, above or below the items, or alone in the column of an empty field: a stamp "Paid" where the due date is missing.
- Texts that overlap, stand closer than normal or cross the edge of a column: two very long amounts side by side.
- A gap wider than one font size inside a text: a name and a stamp on one line.
- A digit over the gap between a label and its value.
- A place that is accepted in two forms: move the text that turns the one into the other.

## Labels

- Known labels swapped, or at a wrong place: "Tax" and "Discount" exchanged.
- A related label with another meaning: "Ship to" for "Billed to", "Due date" for "Issue date".
- A second label, known or unknown, one space behind a value: "Order 17 Phone 23". Try it for every labelled field.
- An unknown label with its value as the last line of a block without labels: "VAT ID: 17" below an address.
- A second copy of a known label with another value, above all where the layout has fields that the user names.
- A label whose meaning no original proves.

## Numbers and codes

- A sign, symbol or decimal that does not fit: "No$ 92.50" in a document in US$, "US$−5", "$.50", "1.234 EUR".
- A word or number one space behind a value, or a word instead of it: "17 Paid", "17 88", "Invoice no. Paid".
- A digit directly behind an amount, above all in a font that states no width for the currency sign.
- A digit that touches a number which nothing else checks, such as a quantity without a unit price. It cannot be prevented; name it as a known doubt.
- A value that is usually checked against a second one, on a page where the second one is missing: the total of a headline without the row of the totals.

## Tables and totals

- An item without one of the numbers that the layout always prints.
- A digit directly below a number that may wrap: with the quantity 1 or the price 0, the product does not show it.
- An extra row, known or unknown, in the totals: a deposit, a late fee.
- A contradiction in the document: a title "Invoice" above "Credit note total", a balance that the total and the payments do not give, a table of payments with another date than the header.

## Pages

- A page break at every place: raise the number of items one by one, until each kind of row, such as a discount or the total, was the first of a page.
- An item that is broken over two pages, a line without numbers at the top of a page, a repeated header, page numbers that do not match.
- A text at the top of a page, or in its margin, although the page before was not full: an unknown label that continues the address.
- A notice that starts, and does not only continue, at the top of a page.
- The header and footer of a browser, if the layout is printed from one.

## Free texts

- A text that runs into the next block or ends just above it: terms that touch the bank details.
- A known label inside the text: at the start of the line directly below it, and in the middle of a line. Try it in each free text, not only in the last one.
- Any text directly below a field that may wrap, when the next label has not moved down.

## Language

- All labels of one block replaced by known-looking ones with another meaning, while the rest keeps its labels: "Booking date" for "Value date". The document is not foreign then.
- In a foreign document, an optional line replaced by another one with the same kind of value: an order number for the customer number.

## Optional parts

- Each part present and absent, in all combinations that are cheap to make.
