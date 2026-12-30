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

`wise_web/v0001` becomes the name `wise-web` and the version `0001`. Every folder needs an empty `__init__.py`. Code that the versions of one schema share stands beside their folders, as in [Transaction Details](invoice/transaction_details), where each version states its measures as a `Design`. In [Billingo](invoice/billingo) each version states its measures, its labels and its table, and the shared modules read the rest. Code goes into a shared module only when a second schema needs exactly the same, and the results of no other schema may change. It stands beside the document types, not in a folder: [`currencies.py`](currencies.py) finds the currency of a printed symbol or code and the number of its decimals, [`money.py`](money.py) understands numbers and amounts, [`dates.py`](dates.py) makes dates, [`named_dates.py`](named_dates.py) reads dates with the name of a month [in any language](#dates-in-any-language), [`languages.py`](languages.py) reads the wordings of labels [in other languages](#wordings-in-other-languages), [`iban.py`](iban.py) verifies check digits, [`browser.py`](browser.py) finds the header and the footer of a browser, [`sums.py`](sums.py) checks whether the [amounts](#amounts-that-do-not-add-up) of an invoice add up, [`spacing.py`](spacing.py) measures the distances between lines, [`text_flow.py`](text_flow.py) tells whether a text [goes on at the next page](#texts-over-several-pages), [`free_text.py`](free_text.py) reads [names and addresses](#names-and-addresses), [`unusual_numbers.py`](unusual_numbers.py) warns about [numbers that something may touch](#numbers-that-something-touches), and [`status_words.py`](status_words.py) warns about [words such as "void"](#words-about-the-state-of-the-document). A long schema can have more modules in its version folder, as [Wise Web](invoice/wise_web/v0001) has.

Import from `deterministic_parser.schema` and Pydantic only. Never import pdfplumber.

## The check

```python
def check(first_page: Text) -> bool:
    return first_page.find_words("Acme Ltd") is not None
```

It answers whether the file might be of this layout. It sees the first page that has text. Be generous: a wrong yes costs one parse, a wrong no loses the document. If the layout exists in several languages, do not rely on one wording. Be specific too: the schema must not read a test PDF of another schema completely, and the tests check that. `check.py` runs for every file of the document type, so keep it fast and do not import `schema.py` or Pydantic in it.

`document_type.py` has the same check for the whole type, as `DOCUMENT_TYPE = DocumentType(model=Invoice, check=check)`. A file may belong to several types.

## The schema

```python
class AcmeInvoice(Invoice):
    due_date: date | None = None


DUE_DATE = Label("due date", "Due date", "Due date:", "Payable by")


def read(document: Document) -> None:
    page = document.pages[0]
    document.fixed_text(page, "Acme Ltd")
    # In this layout the first line with two parts is always the due date.
    label, day = next(line.cells for line in page.lines if len(line.cells) == 2)
    if document.label_by_place(label, DUE_DATE):
        document.data.read("due_date", day, convert=date.fromisoformat)


SCHEMA = Schema(model=AcmeInvoice, read=read, labels=(DUE_DATE,))
```

First find a `Text`, then claim it. Finding claims nothing.

| To find                                             | Use                                                        |
| --------------------------------------------------- | ---------------------------------------------------------- |
| Lines, or parts that lie clearly apart              | `text.lines`, `text.cells`                                 |
| What is between some edges                          | `text.within(top=label.bottom, right=other.left)`          |
| The part of a page or line that is one column       | `text.take_column(left=buyer.left, right=seller.left)`     |
| The lines of a text that is one column              | `text.take_column_lines(left=..., right=...)`              |
| Whether it is one text, or two that stand together  | `text.is_single`                                           |
| The two sides of an edge where columns nearly touch | `text.cut_before(left_edge)`, `text.cut_after(right_edge)` |
| Whole words, or any known wording of a label        | `text.find_words("Total")`, `text.find_words(TOTAL)`       |
| A label and the value behind it on the same line    | `document.split_label(line, VAT_ID)`                       |
| The columns of a table                              | `Columns`, see below                                       |
| A pattern                                           | `text.search(r"\d+")`                                      |
| Where it is, how large it is, and what it contains  | `left`, `top`, `right`, `bottom`, `page`, `size`, `text`   |
| How high its page is                                | `page_height`                                              |
| The names of its fonts                              | `fonts`, see below                                         |

`size` is the largest size in the text. It is the size that the font states, so text that looks the same has the same size, bold or not. Only if the letters are much smaller or larger than that, it is estimated from their widths. The parser measures lines, gaps and columns in the same size.

`fonts` has the names of the fonts, such as `Inter-Bold`. They differ between producers, so compare those of two texts: a bold row of a table is not the second line of a description in light letters above it. A name of its own counts only for a font that draws symbols and no letters, such as the modules of a QR code.

`is_single` tells whether nothing shows that a text is more than one: it is on one line, has no gap wider than one font size, and all its letters have the same size and stand at the same height. Small print between two words, such as a tiny "5" in "Pay once", does not change `size`, and the words with it look like one text. Only `is_single` notices it. `take_column_lines` and `Columns` leave out what is not single. Check `is_single` yourself where you read a value in another way, such as from `cells`, `within` or `search`.

Two texts are equal if they are the same characters of the document, so `line in lines` and `line != header` work. The same words at another place are not equal; compare `text.text` for that.

`find_words` and `search` return the first place in reading order, or `None`. Narrow the region down first, because the same words may also be in a description.

Use `take_column` and not `within` to separate columns. `within` cuts a text that is too long for its column in the middle of a word, and `take_column` leaves it out, so that it becomes a leftover.

Read a value with `take_column_lines`, unless its lines may have wide gaps. `take_column` joins two texts that stand side by side in the column, such as a name and a stamp beside it, to one value; `take_column_lines` leaves such a line out. It does not check where a line starts, so also compare the edge at which the column is aligned: a lone text elsewhere in the column is not its value. Two texts of the same size that are less than one font size apart count as one.

A user can type tabs or many spaces into a text such as terms or an address. On the page, such a wide gap looks the same as the one to a stamp beside the text, because a tab leaves nothing in the file and the parser knows only the places of the letters. So the line stays a leftover, and the document is incomplete instead of maybe wrong. Up to three spaces are narrower than one font size and do no harm. [Wise Web](invoice/wise_web/v0001/lines.py) has this rule for every text, also for the gap at the start of a line. `CELL_GAP` is this limit, for a schema that measures a gap itself.

Wordings must match exactly, except for gaps, line breaks and ligatures. Upper and lower case differ, and a colon counts: list `Due date`, `DUE DATE` and `Due date:` if a layout may have all of them.

Decide for each label how strict to be with a wording that you do not know:

- If only one thing can stand at the place, the wording does not matter. Take any with `label_by_place`.
- If another wording there would mean something else, such as "Booking date" for "Value date" or a row of the totals, ask for a known one with `label`.

Do not fit a schema to texts more than necessary. Look first at the place, the form of the value and the structure, and list only the wordings that you need. Hungarian wordings stand in a `.po` file, as [below](#wordings-in-other-languages), and Hungarian text nowhere else, also not in a comment, a test or a case.

A strict label can still allow other languages. Where an unknown wording would change the meaning, accept it only if the document is in a language that the schema does not know. `document.is_foreign(texts)` tells this for the whole document, so ask once and use the answer everywhere. Give it all texts that may be a label, from the title to the last block: one text anywhere that starts with a known label, such as "VAT ID: 17", means that the language is known, and an unknown wording beside it means something else. In another case, a wording counts only if no word follows it: "BILL TO: 17" starts with the label "Bill to", but "BILL TO Sample Ltd" does not, just as "Tax document" is something else than "TAX". So list a wording in upper case too if the layout may print it, or give `is_foreign` the label alone, such as `found.wording` of `split_label`. Leave out only a part that has the same labels in every language, such as a payment page that is always in English. Never decide it for one block, because all labels of a block can have another meaning while the rest is as usual. Words that other languages have too, such as "Description" and "Total", are no evidence; they are in [`label.py`](../label.py). So a schema with few labels needs more evidence, because an English page on which only such words are known counts as foreign too. In an unknown language, the place or the sums must still say what a text is.

Take a value that stands behind its label on the same line with `document.split_label`. It finds the value, but claims nothing, so the printed label still has to be claimed:

```python
for line in page.lines:
    found = document.split_label(line, VAT_ID, PHONE)
    if found and document.label(found.wording, found.label):
        document.data.read(FIELDS[found.label], found.rest)
```

The answer is `None` if the line starts with none of the given labels, or with a longer one of the schema. The `rest` is `None` if it is not certain that it is one value; then `read` stores nothing, and the text becomes a leftover:

- Any declared label follows, in upper or lower case, such as "17 PHONE: 23". A colon in the wording counts: with the label "Card:", "Gift card 5" stays a value. A label without a colon, such as "Total", refuses each value that has this word.
- A colon starts the rest, or a space follows one, as in "17 Fax: 23": that may be a label that nobody knows. A colon behind a digit or in "c/o:" is no such sign, nor is one without a space behind it, such as those of "10:30" and "https:". So "17 Fax:23", "17 Fax 23" and "17 Phone 2: 23" are read as values. A title such as "Volume one: the start" is refused; if a layout has such values, separate the label with `find_words` and look for the other labels yourself.
- There is a wide gap, also right behind the label, because an empty field with a stamp beside it looks the same. If the values have a column of their own, take them with `take_column_lines`.

A longer label that nobody has declared cannot be recognised: if only "Order" is known, "Order number 17" gives the value "number 17". So list the longer wordings that the layout may have, or check the form of the value with `convert`.

`read` itself does not look for labels, because words such as "Product" and "Total" are normal in a description or in terms. Where such a text can run into a label, look for it with `text.find_words(PHONE, any_case=True)`.

Declare all labels in `Schema(labels=...)`; using another one is an error. `label_by_place` accepts any wording except one that is known for another label of the schema, because then the document is not what the schema expects. It returns whether it accepted the label. Read the text of a label only if it did.

| To claim                            | Use                                                                                      |
| ----------------------------------- | ---------------------------------------------------------------------------------------- |
| Data                                | `document.data.read("total", text, convert=...)`                                         |
| A row of a list                     | `row = document.data.add_row("items")`, then `row.read(...)`                             |
| A label whose place says what it is | `document.label_by_place(text, LABEL)`; an unknown wording is a warning                  |
| A label whose place does not say it | `document.label(text, LABEL)`; an unknown wording stays a leftover                       |
| A name or an address                | `read_free_text(document, "buyer", lines, clear=...)`, see [below](#names-and-addresses) |
| Text that is always the same        | `document.fixed_text(region, "Thank you")`                                               |
| Text that may differ but is no data | `document.variable_text("notice", text)`                                                 |
| A sentence that the program hides   | `document.invisible_text("program_mark", "Powered by Example")`                          |
| A filled form field                 | `document.data.read("name", document.form_field("customer"))`                            |

- Text that cannot be seen is never data, and each page with some gives the warning `invisible_text`. If the program behind the layout hides the same sentence in every file, that warning tells nothing. `document.invisible_text` then returns the sentence as a variable text instead, but only for a page that has nothing else that cannot be seen.
- `document.data.derive("currency", "USD")` stores something that has no characters of its own. `document.warn(code, message)` tells the user what to check, such as amounts that do not add up. Given a text as its third argument, the warning repeats it with its place.
- If `convert` returns `None` or raises an error such as those of `Decimal` and `date`, the text stays a leftover and `read` returns `None`. So a schema need not check first whether a text is an amount or a date.
- `read` takes several texts, for one that continues on the next page, and joins them with a line break. If there is no text, the field stays empty.
- Data keeps the characters of the PDF. `find_words`, `search` and the labels see a ligature as its letters.
- A field holds text, a whole number, a `Decimal`, a date or a time. Floats are refused, also as the type of a field, because they change amounts.

## Names and addresses

A block such as an address has no labels of its own, so nothing tells a line that has come into it from the rest. Read it with `read_free_text`:

```python
# Nobody writes these into a name or an address. The other labels of this layout, such as "Total", are usual words.
CLEAR_LABELS = (INVOICE_NUMBER, DUE_DATE, BUYER)

lines = page.take_column_lines(left=buyer.left, right=seller.left)
if read_free_text(document, "buyer", lines, clear=CLEAR_LABELS):
    document.label(buyer, BUYER)
```

It reads all lines or none, and the answer tells which:

| Line                                                          | What happens                                         |
| ------------------------------------------------------------- | ---------------------------------------------------- |
| `VAT ID: 17`, `2nd Tax ID: 5`, `8 Lane, Fax: 23`              | It is read, with the warning `labelled_line_in_text` |
| `Total USD 17`, with any label, a word and a digit            | It is read, with the same warning                    |
| `Unit 5, Dock Road`, `Total 5`, with a usual label            | It is read, with the same warning                    |
| `c/o: Sam`, `Open 10:30`, `Total Tools Ltd`                   | It is read                                           |
| `DUE DATE 17`, `8 Lane, due date 17`, with a clear label      | The block stays a leftover                           |
| `Total`, `Total: 5`, `Total 5.00`, with any label             | The block stays a leftover                           |
| Small print, a wide gap, a line too close to the one above it | The block stays a leftover                           |

- Take the lines first, as the layout has them: their edge, their distance, and with [`TextFlow`](#texts-over-several-pages) whether they go on at the next page.
- If samples or originals have clear labels in such a text, give them as `usual=Usual(labels=...)` instead of `clear`, as [Stripe](invoice/stripe/v0001/labels.py) does. Then a line such as `8 Lane, date due 17` is read with the warning. `Date due 17` still makes the block a leftover, as with any label at the start of a line.
- A comment or a note can have the words of a label in a sentence. Give those labels as `usual=Usual(in_sentences=...)` instead of `clear`, as [TenSoft](invoice/tensoft/v0001/labels.py) does. Then `Please quote the invoice number` is read with the warning, and `Sam, invoice number: 17` still makes the block a leftover. Keep the labels of a total and of the amount payable in `clear`, because such an amount changes what the document says.
- `Maple Ltd. (Tax number: 5)` causes the warning too. If the originals have such brackets, `Usual(has_brackets=True)` leaves it out, as [Shift Network](invoice/shift_network/v0001/parties.py) does.
- For a text with other rules for known labels, `warn_about_labels(document, lines)` gives only the warnings. State the reason in the code. In [Wise Web](invoice/wise_web/v0001/top.py), for example, the user often types such a line, so a warning would say little.

## Words about the state of the document

A free text can say that the document is cancelled, void or paid, and nothing else on the page may show it. Such a word is read as part of the text, and `StatusWords` gives the warning `unknown_message` for it. Choose the rule by what is usual at the place, so that ordinary text causes no warning:

| Place                       | Use                                            | What causes the warning                                           |
| --------------------------- | ---------------------------------------------- | ----------------------------------------------------------------- |
| A comment, a note or a unit | `STATUS.warn_about_sentences(document, lines)` | A line with such a word                                           |
| Terms, an advertisement     | `STATUS.warn_about_prose(document, lines)`     | A line of a few words with such one                               |
| A name or an address        | `STATUS.warn_about_lines(document, lines)`     | A clear word, or a line of only such words                        |
| The name of an item         | `STATUS.warn_about_items(document, lines)`     | A clear word                                                      |
| A way of payment            | `STATUS.warn_about_method(document, *parts)`   | Such a word, except in "credit card", "direct debit" and the like |

A clear word is one that no name has, such as "cancelled", "void" and "invalid". The others, such as "paid", "copy" and "final", are common in names, so "Copy Shop" causes no warning. Only whole words count. Accents and upper case make no difference.

In the name of an item only a clear word counts, because an item can be a deposit, a sample or "Paid parking".

## Numbers that something touches

A digit or a word right behind a number becomes a part of it, and no gap shows that. If the label is known, the number is read, and `warn_about_form(document, number, "an order number", form)` gives the warning `unusual_number` if it has another form than usual. The default is the form of a serial number, which ends with digits. Give a stricter form if the originals have one, as [Billzone](invoice/billzone/v0001/doubts.py) does. Take the forms that the originals have, so that a usual number causes no warning. A digit at the end of a serial number cannot be noticed, nor in the default form a word inside it.

Three digits behind a point or a comma can be decimals or thousands. The amounts tell which, except in an item whose amount is zero. `warn_about_quantity(document, quantity)` gives the warning `ambiguous_number` for such an item.

## Wordings in other languages

The code has only English wordings. Those of another language stand in a `.po` file in the folder of the version, named after the language, such as `de.po`. Each version has its own files. A schema that has some makes its labels with `Languages`, as [elopage](invoice/elopage/v0001/labels.py) does:

```python
LANGUAGES = Languages(__file__)
DUE_DATE = LANGUAGES.label("due date", "Due date", "Due date:", "Payable by")
```

The context of an entry is the role of the label, and the message is its first English wording. If the language has several wordings, write each on a line of its own, with `\n` between them:

<!-- cspell:ignore fällig storniert ungültig bezahlt -- German wordings as examples -->

```po
msgid ""
msgstr ""
"Language: de\n"
"Content-Type: text/plain; charset=UTF-8\n"

msgctxt "due date"
msgid "Due date"
msgstr ""
"Fällig am\n"
"Fällig am:"
```

To add a language:

1. Copy a file of the version to the name of the new language, or start with the header above. Change `Language`.
2. Give each label of the schema its wordings as the layout prints them. If the layout prints no such label in this language, or the same one as in English, repeat the English wording; it adds nothing.
3. Add a case in this language, except for Hungarian, and run the tests. [`test_languages.py`](../../../tests/test_languages.py) finds every `.po` file, and refuses an entry that is missing, unknown, empty, fuzzy or there twice, and a wording without `\n` before the next one.

A file can also have [words about the state of the document](#words-about-the-state-of-the-document), one on each line, if the schema gives its `Languages` to `StatusWords`. The clear ones have the message `cancelled`, and the others `paid`. The code has the English ones, so both entries may be left out:

```po
msgctxt "words about the state of the document"
msgid "cancelled"
msgstr ""
"storniert\n"
"ungültig"

msgctxt "words about the state of the document"
msgid "paid"
msgstr "bezahlt"
```

For Hungarian there is no case, because a sample document would be Hungarian text outside of a `.po` file. Check `hu.po` with real documents on the owner's machine instead: read all originals of the layout without and with the file.

- Every value must stay the same. Only `kind` and the fields that need a known title or label may change, and no document may become incomplete.
- Every `kind` must agree with the title on the page.
- Count each warning before and after. `unknown_label` that is left shows a wording that is missing.
- Take only labels, titles and fixed sentences that the program prints itself. Most stand in documents of more than one issuer; a wording of a single one is fine if it is clearly a text of the program. A text that an issuer or buyer wrote never belongs into the file. The words about the state of the document are the only others, and only general ones.
- The privacy check allows a `hu.po` only by the checksum of its content, so a changed file needs a new `file` line in `apps/dev-loop/allowed.txt`, and all its wordings are read again for that.
- Report only counts and general reasons, and nothing of what the originals say.

These hold for the files of every language:

- `document.is_foreign` counts these wordings as known, so a document in this language is read as strictly as an English one.
- Other words of the layout, such as the weekdays, can stand in the file too. Make them with `LANGUAGES.label` in the module that needs them, and leave them out of `Schema(labels=...)`.
- A regular expression stays in the code. Build it from the wordings, with `re.escape`, as the [dates of elopage](invoice/elopage/v0001/dates.py) do.
- Loading Babel takes about 0.05 seconds for each document of such a schema, so import `languages.py` only if there is a file. Never use these wordings in `check.py`, because the check of every schema can run for every document.

## Dates in any language

`parse_named_date` reads a date with the name of a month in every language of the pinned library Babel, so no month of another language has to be in a schema or a `.po` file. Use it only for a layout that prints dates in the language of the reader. If a layout is always in English, use `make_date`, because there a month of another language means that the document is not what the schema expects.

```python
def parse_date(text: str) -> date | None:
    return parse_usual_date(text) or parse_named_date(text, orders=(Order.DAY_MONTH_YEAR,))
```

- Try the usual form of the layout first, and call `parse_named_date` only if the labels are in another language too (`document.is_foreign`). Loading the languages takes about half a second for each document that needs them, several seconds on an overloaded machine, and nothing for others. After that each different date takes a few milliseconds, so a table with thousands of them may reach the time limit.
- `orders` says in which orders the layout prints the day, the month and the year. Leave it out only if the order follows the language. The parts cannot be confused, because the year must have four digits.
- The text must be the date and nothing else. The weekday, words such as "de" and signs between the parts are understood if the language of the month writes them there. A comma behind the date is not a part of it.
- The answer is nothing if the date does not exist, if the weekday is wrong, for a year before 1900 or after 2099, and for the months of another calendar. The same holds for a word that is another month in another language. Even "mai" and "may" are such words, because one or two other languages shorten another month to them. A full name that Babel knows only from another language is read as the month of that language.
- An abbreviation such as "sep." is never enough, because programs shorten names in different ways. It needs a weekday or `beside`, and it stays unclear if the full names of two months begin with it in that language, such as "jui" in French.
- A word of the date, such as the weekday, can decide the language. So can another date of the same document: give it as `beside`, as [elopage](invoice/elopage/v0001/reader.py) does.

## Tables

`Columns` finds the columns by the line with their headers. A cell belongs to the column whose header has the same left edge or the same right edge, so amounts that are aligned to the right need nothing special. A cell that reaches below two headers is in no column and stays a leftover, because two values that nearly touch look like one cell. So does a cell that has no edge in common with its header. Read such a layout with `cut_before` and `cut_after`, as [Wise Classic](invoice/wise_classic/v0001/table.py) does. They cut each line at the edge at which its column is aligned: before the left edge of a column, or after the right edge of one whose numbers end there. The gap at the cut has to be at least 0.4 of the font size, which is wider than that between two words. If it is narrower, a text crosses the edge, and the line is in neither part. A part can still hold two texts or one at another place, so check `is_single` and the aligned edge of each part before you read it.

An item may take several lines and continue on the next page, below a repeated header. Collect its lines first, and then read them together:

```python
items: list[list[dict[str, Text]]] = []
for page in document.pages:
    header = next(line for line in page.lines if line.find_words("Description"))
    document.fixed_text(header, "Description Amount")
    columns = Columns(header, "description", "amount")
    for line in page.within(top=header.bottom).lines:
        cells = columns.split(line)
        # Only the first line of an item has an amount.
        if cells["amount"]:
            items.append([])
        items[-1].append(cells)
for lines in items:
    row = document.data.add_row("items")
    row.read("description", *(cells["description"] for cells in lines))
    row.read("amount", lines[0]["amount"], convert=Decimal)
```

The tiny schema of [River Bank](../../../tests/tiny_schemas/bank_statement/river_bank/v0001/schema.py) does this with a footer on each page.

## Texts over several pages

A text goes on at the next page only if its own page is full. Otherwise a stray text or an unknown label at the top of a page is joined to the address, the description or the terms of the page before. The place of the later text says nothing about this, so ask `TextFlow` wherever lines of several pages come into one field:

```python
# The space above and below the content of each page, in points.
MARGINS = (42.5, 25)

flow = TextFlow.between(document.pages, MARGINS, headers=repeated_headers, footers=page_numbers)
if flow.goes_on(last_line, first_line, distance=1.35 * size):
    ...
terms = flow.take_connected(terms, distance=1.35 * size)
```

- `goes_on` can be asked for any two texts. The answer is yes only if the second one stands at the top of the next page and had no space below the first one. A text above the content, in the margin of the page, is refused. The distance is the usual one from the top of a line to the top of the next, in points.
- `take_connected` takes the lines of one column until a page break at which the text does not go on. It does not look at the distances of lines on the same page.
- `can_start(above, block, distance)` is for a text that **starts** on the next page and has no known label, such as a legal notice. A stray text looks the same there. The layout keeps such a block together, so give all its lines: the block needs its whole height. The distance is the one from the line above it. A short notice after a page with room is refused, and so is a label with an unknown wording.
- The margins are those of the layout. Measure them at full pages in several documents: from the edge of the paper to the lowest line that is ever printed, without the footer. If the stated margin is too large, a stray text can be joined; if it is too small, a normal document becomes incomplete. The height of the paper comes from the page, so other sizes, turned pages and crop boxes need nothing.
- Give it the lines that are printed at the top or the end of a page if they reach into the content: the last line of a repeated table header as `headers`, a page number or a footer as `footers`. The lines of a browser stand in the margins. If the places of a layout are measured from its footer, state the edges yourself with `TextFlow({number: Body(top, bottom)})`, as [Digistore24](invoice/digistore24/v0001/furniture.py) does.
- A page may end one line early, because a browser leaves no line of a text alone. So a stray text after a page with room for up to about two and a half lines is still joined. It is more where a larger distance is allowed: about seven lines for the first note of Digistore24 below the totals, 74 points. A warning would not help, because it would also appear at every correct text.
- A new row, or a part with a known label of its own, needs no such question, because nothing is joined.
- A page that somebody has printed smaller in the corner of a larger paper never looks full, so a text that goes on there stays a leftover. A page whose empty end is cropped away looks full, because the parser knows only the visible part.

[`test_page_breaks.py`](../../../tests/test_page_breaks.py) finds many places that you forget. It takes each case in which a text goes on at the next page, moves the two parts some lines away from each other, and fails if they are still joined. It covers what `data.read` and `variable_text` join, and it cannot see:

- a text that starts on the next page, so test each such text yourself;
- a field that goes on at the next page in no case. Give each schema a case with such a text; one without any has to be listed in the test;
- margins that are too large, as long as the opened page still has more room.

## Amounts that do not add up

Two numbers that should be the same but differ are a warning, and no value changes. [`sums.py`](sums.py) makes it: `compare` for numbers that must be exactly the same, and `describe_mismatch` after a check of your own. The message names both numbers, so that a user can tell a cent from a lost row. The code says what the difference can be:

- `amounts_do_not_add_up`: a mistake, such as a lost row or a wrong digit. Use it unless the next point applies.
- `rounding_difference`: rounding alone can explain it. Use it only if correct originals of the layout have such differences, as those of [Rounded Table](invoice/rounded_table/v0001/sum_check.py) do. A simulation is not enough, because it does not know how the issuer calculates.

For the second one, tell `describe_mismatch` how many rounded amounts are in the two numbers. Each explains half a unit of the last decimal, and a larger difference stays a mistake. Count only amounts that the layout rounds: one too many can hide a wrong cent. Test that a lost row, a doubled row and a wrong digit are still mistakes.

If each row has a quantity, a unit price, a net amount, a VAT and a gross amount, `check_row` compares them, as in [Billsoft](invoice/billsoft/v0001/mistakes.py). The schema gives the number of decimals, and in `Allowed` how many rounded amounts explain a wrong VAT or gross amount. Its totals stay a matter of the schema. A quantity or a price of zero agrees with every amount of zero, so in an unknown language such a row proves nothing.

An amount that is not read is no zero. A message such as "The amounts add up to 90.04, but the total is 0.00" states a number that nobody printed. So check a sum only if every amount in it is read, as [LinkedIn](invoice/linkedin/v0001/items.py) does; the leftover already says what is missing. An optional row that is not printed counts as zero.

If the layout always loses something in one place, such as the rounding of a single product, allow it without a warning. A warning that most correct documents cause is not read.

## Missing and repeated pages

Somebody can lose a page of a document, put it in twice or put the pages in another order. Then rows are missing or counted twice, so the result must be incomplete or have a warning. [`test_missing_pages.py`](../../../tests/test_missing_pages.py) does all three with every page of every case, and needs no code for a new schema.

The engine warns with `repeated_page` if two pages have the same text at the same places. The rest is for the schema:

- If the layout prints page numbers, compare them with the pages, and leave a wrong one as a leftover.
- Warn if the items do not add up to the total.
- If the layout prints a heading or a label in every document, also above an empty part, warn with `part_missing` if it is not there, as [Exotic India](invoice/exotic_india/v0001/schema.py) does for the addresses at the end.

In a layout without page numbers, some changes cannot be noticed, because no other page shows them:

- The last page is missing, and it has only optional parts, such as terms, bank details, contacts, a footer or the details of the payment.
- A page is missing that has only lines of one free text, such as a long address.
- Two pages that have only whole items are swapped. All items are there, but in the wrong order.

The test fails for such a case until it is listed there with its reason. List a change only after you have looked at the pages and found nothing that shows it.

## Rules

- Never guess. If neither the place nor the wording says for certain what a text is, do not claim it. A leftover is a good answer, and wrong data is not.
- Never claim "everything else" as variable text. It would hide what the schema does not understand.
- Start a row only if it has all the parts that the layout always prints. A lone number in the column of the amounts is no item.
- Look at every document that you have before you write. Designs that differ in structure are two versions, each with a schema of its own; other wordings are not.
- Read a number, a code or a date only in the form that the layout prints, with `convert`: an invoice number, for example, has a digit and no space, and is never a date. A date such as 03/04/2026 has the one order of its layout.
- Where a layout prints the same fact twice, such as a title and the labels of the totals, or the header and a table of payments, compare them. A contradiction is at least a warning: real documents have amounts that do not add up. If it leaves open what a text means, that text stays a leftover.
- If the documents do not prove what a label means, for example because its amount is always zero, give it a field of its own name.
- Names, addresses and legal texts of the issuer change. Return them as data or variable text, and compare with a fixed text only what identifies the layout.
- `pick` only puts parts of the same page together; parts of another page are an error. `read` takes texts of several pages.
- Rely on relative places, such as below the header or left of the amount. Exact coordinates and font names differ between producers.
- A browser can add a header and a footer to each page, and prints a document at any scale. Leave out its lines before you read a list or a text that may continue on the next page, with [`browser.py`](browser.py), as [Wise Web](invoice/wise_web/v0001/schema.py) does. It returns them as variable text only if their place in the margin of the page is certain, and leaves them as leftovers otherwise. Their size does not tell them apart, because a scaled text can have the same. A number that the layout itself prints on each page, such as "Page 1 / 2", looks the same as that of a browser. So a schema of such a layout first claims its own lines and gives `find_browser_lines` the pages without them, as [Wise Classic](invoice/wise_classic/v0001/pages.py) does with its banner.
- Claiming a character twice, a field that the model does not have, and any error make the schema fail. What it had read until then is in the result.
- Texts that are printed over each other on one line are not offered to a schema and are always leftovers, because their letters are mixed. Neither is a letter that does not fit between its neighbours and is not drawn in one go with them, such as a digit over the gap between a label and its value. If it does fit there, or is drawn right after the one or right before the other, nothing tells it from the text. Letters that are only set tightly, such as the "r." of a web address, are offered. Two texts whose lines lie between each other are offered. If a block of the layout can run into another one, compare the distances of its lines, as [Wise Web](invoice/wise_web/v0001/closing.py) does with [`spacing.py`](spacing.py).
- Characters without a valid Unicode value, unless they can be [identified](#letters-that-the-pdf-does-not-name), text that the parser could not read, and text in annotations or patterns cannot be claimed and are always leftovers. Invisible text is not offered at all.
- A letter that is drawn again at almost the same place, for a bold look or a shadow, is offered once, and a warning gives the number of such letters. If it is not certain whether a letter repeats another one, it cannot be claimed and is a leftover.

## Letters that the PDF does not name

Some PDFs draw a letter without a valid Unicode value, for example as U+0000. The parser offers such a letter like any other if it is certain which one it is, and the warning `identified_letters` gives the number of them and their pages. A schema does nothing for it. A valid value is never replaced, even if it looks wrong.

Two things are certain: a standard name of the glyph, such as `hyphen` or `uni002D`, and an outline that is exactly the one of a letter in a known free font, at the same height. If they contradict each other, or if there is neither, the letter stays a leftover. The font's own code table, the number of the glyph and its width prove nothing.

| Letters that look alike                                        | Rule                                                                                                                        |
| -------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Hyphen, soft hyphen, non-breaking hyphen, U+2010               | They are one sign and become the plain `-`                                                                                  |
| Hyphen, minus, en dash, em dash                                | Different signs. The outline decides if it belongs to only one of them in all known fonts, else only a name                 |
| `I`, `l`, `\|` and `1`; `O` and `0`                            | The same                                                                                                                    |
| Latin, Greek and Cyrillic twins, Roman numerals such as U+2160 | Fonts draw them alike, so only a name decides                                                                               |
| Full stop and middle dot, colon and raised colon               | The height is part of the outline, so a dot in the middle of the line is never a full stop                                  |
| Raised digits and small capitals                               | A letter of its own, such as `²`, is read as that. A form of another letter, such as the glyph `two.sups`, stays a leftover |

The known outlines are in [`known_outlines.json`](../extraction/known_outlines.json), at present those of Inter 3.19 and 4.1 in the weights from 400 to 700. [`collect_outlines.py`](../../../scripts/collect_outlines.py) makes the file and says how to add a font. Outlines are compared only in composite fonts with TrueType letters; names are also read in the encoding of a simple font, but not in a Type 1 font file or for a symbolic TrueType font, and never in a Type 3 font, whose names are only the keys of its drawings.

## Known limits

Documents with one of these are never read completely, whatever the schema does:

- Text in a font with its own code table (an embedded CMap), as some Asian documents have.
- A form field that shows its value in another format than the stored one, such as `1,234.50` for `1234.5`.
- A shadow that is more than a tenth of the font size away from its text, letters set so tightly that they lie on top of each other, and bold text made by drawing it twice in a font that states no widths or that draws its letters with commands (Type 3).

These are offered although nobody sees them, because it is not certain enough:

- Text in a layer whose settings contradict each other or depend on the viewer, such as on the zoom.
- Text in a font that draws its letters with commands (Type 3), if it lies outside the area to which the drawing is limited.

In a font that states no widths, all letters of a word seem to be at the same place, so the right edge of a text is too far left. Its letters may also be much smaller or larger than the size that it states, and then rows, words and columns are not told apart correctly. The same holds for a font of which a page has only symbols. For every other font the widths show how large the letters are.

## A test case

A case needs no code. Put the PDF and the expected result into a folder of `libs/parser/tests/cases`:

```text
cases/shipped/invoice/acme/0001/two-pages/
  document.pdf
  expected.json
```

Write `expected.json` from what the page shows, never from the output of the parser. It has the fields of a [result](../../../../../README.md#run-the-parser). Empty fields may be left out, images and links are compared only if you state them, and boxes are never compared. If a result is incomplete, say why in a `comment`. The [tiny cases](../../../tests/cases/tiny) are examples, and their schemas are in [`tiny_schemas`](../../../tests/tiny_schemas).

Use made-up documents without personal data. Then run `npx nx test parser`, or one case with `uv run pytest libs/parser/tests -k two-pages`. While you work on a schema, `uv run deterministic-parser parse file.pdf` shows the data so far, the leftovers with their places, and the error.

Tests that ask the shipped library with the default limits read in the process of pytest, without the limits of time and memory; a test that is about those limits, or about the process, needs the mark `own_process`.
