# Adding a schema

A schema reads the documents of one layout. It accounts for every visible character, and the engine reports what it leaves out. The terms are in the [glossary](../../../../../GLOSSARY.md).

Adding a schema changes no other file. The folders name it, so its identity cannot clash or be mistyped:

```text
schemas/
  invoice/                  document type
    document_type.py        its output model and its cheap check
    acme/                   name
      v0001/                version
        check.py            cheap check
        schema.py           output model and `read`
```

`wise_web/v0001` becomes the name `wise-web` and the version `0001`. Every folder needs an empty `__init__.py`. Code that several schemas share goes into a module beside them, not into a folder.

Import from `deterministic_parser.schema` and Pydantic only. Never import pdfplumber.

## The check

```python
def check(first_page: Text) -> bool:
    return first_page.find("Acme Ltd") is not None
```

It answers whether the file might be of this layout. It sees the first page that has text. Be generous: a wrong yes costs one parse, a wrong no loses the document. If the layout exists in several languages, do not rely on one wording. `check.py` runs for every file of the document type, so keep it fast and do not import `schema.py` or Pydantic in it.

`document_type.py` has the same check for the whole type, as `DOCUMENT_TYPE = DocumentType(model=Invoice, check=check)`. A file may belong to several types.

## The schema

```python
class AcmeInvoice(Invoice):
    due_date: date | None = None


DUE_DATE = Label("due date", "Due date", "Payable by")


def read(document: Document) -> None:
    page = document.pages[0]
    document.fixed_text(page, "Acme Ltd")
    label, day = page.within(top=100, bottom=120).cells
    document.label_by_place(label, DUE_DATE)
    document.data.read("due_date", day, convert=date.fromisoformat)


SCHEMA = Schema(model=AcmeInvoice, read=read)
```

First find a `Text`, then claim it. Finding claims nothing.

| To find                                            | Use                                                      |
| -------------------------------------------------- | -------------------------------------------------------- |
| Lines, or parts that lie clearly apart             | `text.lines`, `text.cells`                               |
| What is between some edges                         | `text.within(top=label.bottom, right=other.left)`        |
| Whole words, or any known wording of a label       | `text.find("Total")`, `text.find(TOTAL)`                 |
| A pattern                                          | `text.search(r"\d+")`                                    |
| Where it is, how large it is, and what it contains | `left`, `top`, `right`, `bottom`, `page`, `size`, `text` |

`find` and `search` return the first place in reading order, or `None`. Narrow the region down first, because the same words may also be in a description.

| To claim                            | Use                                                                     |
| ----------------------------------- | ----------------------------------------------------------------------- |
| Data                                | `document.data.read("total", text, convert=...)`                        |
| A row of a list                     | `row = document.data.add_row("items")`, then `row.read(...)`            |
| A label whose place says what it is | `document.label_by_place(text, LABEL)`; an unknown wording is a warning |
| A label whose place does not say it | `document.label(text, LABEL)`; an unknown wording stays a leftover      |
| Text that is always the same        | `document.fixed_text(region, "Thank you")`                              |
| Text that may differ but is no data | `document.variable_text("notice", text)`                                |
| A filled form field                 | `document.data.read("name", document.form_field("customer"))`           |

- `document.data.derive("currency", "USD")` stores something that has no characters of its own. `document.warn(code, message)` tells the user what to check, such as amounts that do not add up.
- `read` takes several texts, for one that continues on the next page, and joins them with a line break. If there is no text, the field stays empty.
- Data keeps the characters of the PDF. `find`, `search` and the labels see a ligature as its letters.
- A field holds text, a whole number, a `Decimal`, a date or a time. Floats are refused, because they change amounts.

## Rules

- Never guess. If neither the place nor the wording says for certain what a text is, do not claim it. A leftover is a good answer, and wrong data is not.
- Never claim "everything else" as variable text. It would hide what the schema does not understand.
- Rely on relative places, not on exact coordinates or font names, which differ between producers.
- Claiming a character twice, a field that the model does not have, and any error make the schema fail. What it had read until then is in the result.
- Characters without a Unicode value, and text in annotations or patterns, cannot be claimed and are always leftovers. Invisible text is not offered at all.

## A test case

A case needs no code. Put the PDF and the expected result into a folder of `libs/parser/tests/cases`:

```text
cases/shipped/invoice/acme/0001/two-pages/
  document.pdf
  expected.json
```

Write `expected.json` from what the page shows, never from the output of the parser. It has the fields of a [result](../../../../../README.md#run-the-parser); one that is empty may be left out, and images and links are compared only if you state them. The [tiny cases](../../../tests/cases/tiny) are examples, and their schemas are in [`tiny_schemas`](../../../tests/tiny_schemas).

Use made-up documents without personal data. Then run `npx nx test parser`, or one case with `uv run pytest libs/parser/tests -k two-pages`. While you work on a schema, `uv run deterministic-parser parse file.pdf` shows the data so far, the leftovers with their places, and the error.
