# Deterministic Parser

Turns born-digital (not scanned) PDF files into structured data with a library of versioned schemas. No AI runs in the product: the same file always gives the same answer.

A separate generator fills HTML + CSS templates to make PDF documents, both for real use and as test data for the parser. Invoices come first; other document types follow.

The generator is under construction. Its command line turns a JSON file into a PDF with one of the [templates](libs/generator/templates), which `list` names. Its web page, the [Document Generator](https://markfazekas.github.io/Deterministic-Parser/generator/), has a form for each of them and shows the amounts while you type. In both, the print dialog of the browser makes the PDF, or one click with a [render server](#one-click-pdf-in-the-ui). A document can be saved as a JSON file, which the command line accepts too, and loaded again.

## Set up

The repository pins its Node version in `.nvmrc`; Node 24.15 or later in the 24 line, or 26 and later, also works. With [nvm](https://github.com/nvm-sh/nvm), this installs the pinned version without changing your default one:

```sh
nvm install
npm ci
npx playwright install --only-shell chromium
```

In a new terminal, run `nvm use` first. `npm ci` refuses an unsupported Node version. The last command downloads the Chromium version that belongs to the installed Playwright; repeat it after an update of Playwright.

The parser needs [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs the Python version and the packages by itself on the first `uv run`. It runs on Python 3.14.

## Run the parser

```sh
uv run deterministic-parser parse invoice.pdf
```

The command prints the result as JSON. The schema library reads these layouts, and the [guide for schema authors](libs/parser/src/deterministic_parser/schemas/README.md) tells how to add a schema:

- Invoice / alza
- Invoice / Billingo, also in its blue design and its older design with grey lines
- Invoice / Billsoft
- Invoice / billzone
- Invoice / DHL Duty
- Invoice / Digistore24
- Invoice / elopage
- Invoice / Exotic India
- Invoice / Hotmart
- Invoice / Innvoice
- Invoice / Libristo
- Invoice / LinkedIn
- Invoice / Nav Online, in its present and its earlier design
- Invoice / Netfone
- Invoice / Postal Services
- Invoice / Purchase Confirmed
- Invoice / Rounded Table
- Invoice / Shift Network
- Invoice / Stripe
- Invoice / szamlazz-hu
- Invoice / Teachable
- Invoice / TenSoft
- Invoice / Terms and Notes
- Invoice / ThriveCart
- Invoice / Transaction Details, in its present and its older design
- Invoice / Wise Classic
- Invoice / Wise Web
- Invoice / WooCommerce
- Invoice / Yettel
- Transaction statement / Card Payment

The exit code tells the status:

| Exit code | `status`           | Meaning                                                                                                   |
| --------- | ------------------ | --------------------------------------------------------------------------------------------------------- |
| 0         | `complete`         | One schema accounted for every visible character                                                          |
| 2         | no JSON            | Wrong call, or the file cannot be opened; the message is on the standard error                            |
| 3         | `incomplete`       | No schema read everything; the result has the data of the best match and the leftovers                    |
| 4         | `ambiguous`        | Several schemas read everything; the result has the data of each                                          |
| 5         | `unknown_layout`   | No schema recognised the file                                                                             |
| 6         | `no_readable_text` | The PDF has no text, so OCR may help                                                                      |
| 7         | `unreadable_file`  | Empty, damaged, encrypted, not a PDF, or over a limit; `reason` is for programs and `message` for reading |

Every result has the fields `status`, `schema_version`, `data`, `variable_texts`, `warnings`, `images` and `links`; those that do not apply are `null` or empty. Decimals are strings with the printed digits, never with an exponent, and dates are `YYYY-MM-DD`. Text that cannot be seen, such as white text on white, is not data and causes a warning. A letter that is printed twice at the same place for a bold look counts once, also with a warning. A letter that the PDF does not name is read, with a warning, if its font says for certain which one it is. A PDF that is encrypted but opens without a password is read. So is one with other bytes before its header, if the header starts in the first 1024 bytes of the file; a warning gives their number, unless they are only whitespace.

From Python, `parse_pdf` takes the bytes of a PDF and returns the same result as a value:

```python
from deterministic_parser import parse_pdf, serialize_result

print(serialize_result(parse_pdf(pdf)))
```

Another thread can end a parse through the `stopper` parameter; `parse_pdf` then raises `ParseStoppedError`.

Each PDF is read in a process of its own, so that a file that hangs or crashes cannot harm the caller. The limits are 10 MB, 250 pages, 60 seconds and 1 GB of memory. The caller can raise each: with the `limits` parameter of `parse_pdf`, or with the options `--max-megabytes`, `--max-pages`, `--max-seconds` and `--max-memory-megabytes` of the command. Only Linux enforces the limit of the memory.

### Parse over HTTP

```sh
uv run deterministic-parser-api serve
```

This starts a service on your machine and prints its address, `http://localhost:4281`. `POST /parse` takes the bytes of a PDF as `application/pdf` and returns the JSON of the command line; every `status` is an ordinary answer with HTTP status 200. `GET /` says that the service is running.

```sh
curl --data-binary @invoice.pdf -H "Content-Type: application/pdf" "http://localhost:4281/parse?max_pages=20"
```

A request can change the limits with the parameters `max_megabytes`, `max_pages`, `max_seconds` and `max_memory_megabytes`, up to the maximum that the service was started with.

| Option                       | Effect                                                                                                           |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `--port <number>`            | Another port than 4281; with 0 the system chooses a free one                                                     |
| `--origin <address>`         | Also answers the web page at this address. Only the published page and `http://localhost:4200` are built in      |
| `--host <address>`           | Listens on another address than 127.0.0.1, so that other machines can reach it. It has no password or encryption |
| `--max-megabytes <number>`   | The largest size of a PDF that a request can ask for; the default limit unless changed, like the next three      |
| `--max-pages <number>`       | The most pages                                                                                                   |
| `--max-seconds <number>`     | The longest time for one PDF                                                                                     |
| `--max-memory-megabytes <n>` | The most memory for one PDF                                                                                      |

The service reads as many files at once as the machine has processor cores. The others wait, which does not count towards their time limit. A file whose client leaves is given up, and so is every file when the service stops. It stores and logs nothing of a PDF, neither its content nor its name, also not in a crash report of the system.

A request that is wrong in itself gets another HTTP status and says why in `detail`:

| HTTP status | Meaning                                                                                                                    |
| ----------- | -------------------------------------------------------------------------------------------------------------------------- |
| 400         | The request is malformed, which is answered in plain text, or the PDF did not arrive completely                            |
| 408         | The PDF took longer than a minute, plus a second for each megabyte of the limit, or nothing more of it came for 30 seconds |
| 403         | The web page is not allowed, or the `Host` is not `localhost`, an address in numbers or the value of `--host`              |
| 413         | The PDF is larger than the limit; the body is the result `unreadable_file` with the reason `too_large`, not a `detail`     |
| 415         | The body is not sent as `application/pdf`                                                                                  |
| 422         | A limit is wrong or over the maximum                                                                                       |
| 500         | The service failed; its window shows where                                                                                 |
| 503         | The service is stopping                                                                                                    |

`uv run deterministic-parser-api openapi` prints the OpenAPI description without starting the service. A running one has it at `/openapi.json`.

### Parse in the browser

The [PDF Parser](https://markfazekas.github.io/Deterministic-Parser/parser/) sends a PDF to this service and offers the JSON as a download. Start the service, enter its address on the page, and choose or drop a PDF. The page shows the status with the schema and its version, or the error, but not the data. It contacts only the address that you enter, and the browser keeps nothing else.

Chrome asks once whether the page may reach your own computer. If you refuse, the page says that the server cannot be reached; change it in the settings of the site, to the left of the address. Safari may refuse such a connection altogether.

`npx nx serve parser-ui` serves the page at <http://localhost:4200>, an address that the service answers without `--origin`. The generator uses the same port, so run one of them at a time.

The types of the answers in `apps/parser-ui` are made from the OpenAPI description of the service. After a change of the service or of the result, make them again and commit them; `npm run typecheck` and CI fail when they are out of date:

```sh
npm run api-types
```

## Run the CLI

This is the command line of the generator.

```sh
npm run -s cli -- list
npm run -s cli -- schema invoice/wise-web/0001
npm run -s cli -- validate invoice.json
npm run -s cli -- render invoice.json invoice.pdf
npm run -s cli -- fill invoice.json > invoice.html
```

The commands list the available templates, print what a template accepts, check a JSON file without making a PDF, make a PDF with the template named in the file, and print the filled HTML document. An example of a JSON file:

```json
{
  "template": "invoice/wise-web/0001",
  "currency": "USD",
  "settings": { "rounding": "match-wise", "dateFormat": "DD/MM/YYYY" },
  "invoiceNumber": "INV-2026-0417",
  "purchaseOrder": "PO-88231",
  "issueDate": "2026-12-27",
  "dueDate": "2027-01-11",
  "companyDetails": "Brightwater Widgets LLC\nbilling@brightwater.example.com",
  "billTo": "Northfield Test Industries Inc.\n200 Sample Avenue",
  "items": [{ "description": "Consulting services (hourly)", "unitCost": "95", "quantity": "7.5" }],
  "discount": "50",
  "taxRate": "8.25",
  "shipping": "24.90",
  "terms": "Payment is due within 15 days.",
  "bankDetails": "Example Bank (fictional)\nAccount number: 000000000000"
}
```

Only `template` and `currency` are required, and a missing number counts as 0. Numbers are written as strings, so that they stay exact. A file has at most 10 million characters. The template offers the [active currencies](libs/generator/templates/invoice/wise-web/0001/model/src/lib/currency.ts) of the original. `discount` and `shipping` cannot have more decimals than the currency; `unitCost` can.

`logo` is a PNG or JPEG image of up to 5 MB and 5000 x 5000 pixels, written as a data URL: `data:image/png;base64,...`. It prints at the top right with its longer side at 40 mm.

The settings of Wise Web start as in the original:

| Setting      | Value         | Effect                                                                                                        |
| ------------ | ------------- | ------------------------------------------------------------------------------------------------------------- |
| `rounding`   | `match-wise`  | The default. Rounds only when printing, and prints like Wise: line amounts unrounded, whole amounts as `$ 50` |
|              | `per-line`    | Rounds each line and the tax, then adds the rounded amounts                                                   |
|              | `at-end`      | Rounds only when printing, so printed amounts can differ from the total by a cent                             |
| `dateFormat` | `DD/MM/YYYY`  | The default, `27/12/2026`                                                                                     |
|              | `YYYY-MM-DD`  | `2026-12-27`                                                                                                  |
|              | `DD MMM YYYY` | `27 Dec 2026`                                                                                                 |

Card Payment (`transaction-statement/card-payment/0001`) prints a transaction statement. The name, logo and texts of the bank are fields too; the samples use an invented bank. Only `template`, `currency`, `bankName`, `generatedDate`, `valueDate` and `amount` are required, and `schema` describes the others. The sample [`every-field-logo-qr`](libs/generator/templates/transaction-statement/card-payment/0001/samples/every-field-logo-qr/input.json) uses all of them.

`npm run -s cli -- help` shows all commands. The CLI is built first if needed. Results go to the standard output, messages to the standard error.

| Exit code | Meaning                                                                       |
| --------- | ----------------------------------------------------------------------------- |
| 0         | Success                                                                       |
| 2         | Wrong command, or a file or address that cannot be used                       |
| 3         | Invalid input, also a file that is too long, not JSON or not in UTF-8         |
| 4         | The PDF could not be made, for example because it took longer than 30 seconds |
| 5         | Unknown template; the message lists the valid ones                            |

A PDF from `render` uses the bundled free font even where the original, such as Arial, is installed. With `--original-fonts` it uses an installed original, and the bundled font only where that is missing. A substitute that Linux offers under the name of the original does not count. Characters that the bundled font lacks, such as Chinese, Hebrew or emoji, come from the fonts of the machine, so they can look different elsewhere. The HTML document prefers the original font where it is installed.

### Wise Classic

`invoice/wise-classic/0001` copies the invoice that Wise offers as a Word file, on US Letter. `schema` describes its fields. They differ from those of Wise Web: the parties and the bank account have a field for each part, and there is no due date, purchase order or shipping.

```json
{
  "template": "invoice/wise-classic/0001",
  "currency": "USD",
  "settings": { "rounding": "per-line", "dateFormat": "MM/DD/YYYY", "banner": false },
  "sellerName": "Brightwater Widgets LLC",
  "sellerAddress": "14 Example Street\nSample City",
  "sellerEmail": "billing@brightwater.example.com",
  "clientName": "Northfield Test Industries Inc.",
  "invoiceNumber": "INV-2026-0417",
  "issueDate": "2026-12-27",
  "items": [{ "description": "Consulting services (hourly)", "unitCost": "95", "quantity": "7.5" }],
  "taxRate": "8.25",
  "accountNumber": "000000000000",
  "otherBankDetails": "Bank: Example Bank (fictional)"
}
```

`rounding` is `per-line` by default or `at-end`. `dateFormat` is `MM/DD/YYYY` by default, or one of the other two formats above. `banner` prints "Send money abroad with Wise." with the logo of Wise at the bottom of every page.

### Stripe

`invoice/stripe/0001` copies the invoice that Stripe makes for the sellers who use it, as of December 2026, on US Letter. `invoice/stripe/0002` is the design of 2024 and `invoice/stripe/0003` that of 2023; all take the same fields. The seller is any company, so its name, logo and colour are fields too.

```json
{
  "template": "invoice/stripe/0001",
  "currency": "EUR",
  "accentColor": "#0b7a75",
  "invoiceNumber": "A1B2C3D4-0001",
  "issueDate": "2027-03-09",
  "dueDate": "2027-03-24",
  "sellerName": "Brightwater Widgets LLC",
  "sellerTaxIds": [{ "name": "EX VAT", "value": "EX000000014" }],
  "clientName": "Northfield Test Industries Inc.",
  "items": [{ "description": "Team plan\nMar 9–Apr 9, 2027", "unitCost": "27.30", "quantity": "4" }],
  "reverseCharge": true
}
```

A negative `unitCost` is a credit. With the setting `kind` as `receipt`, the document confirms a payment with `receiptNumber`, `paidDate`, `paymentMethod` and `closingNote`. An invoice has either a `taxRate`, which adds the lines of the tax to the totals, or `reverseCharge`, which prints 0% beside each item with a note. The settings are `rounding`, as in Wise Classic; `payOnline` and `footerReference`, which switch off a line that some originals do not have; `pricesExcludeTax`, which prints "(excl. tax)" above the prices; `reverseChargeNote`, which moves the note about the tax into the `totals`; and `bankInstructions`, `ach` for a bank in the USA.

### Alza

`invoice/alza/0001` copies the invoice and the credit note that the web shop of this name sends for its goods, on A4, with English labels. Everything that identifies the shop is a field, also its stamp, its terms and its advertisement, so any shop can use it. `unitPrice` includes the VAT, and the net amounts are calculated from it. A discount is an item with a negative price. In forints, the amount to pay is rounded to whole tens, and "Rounding:" prints the difference. The setting `kind` makes a credit note: its prices are negative, and it has the original invoice instead of the bank account, and a line for a signature. The notes, offers, erasure codes and the advertisement are only for an invoice. `documentNumber` also prints as a barcode of the type Code 39, so it can have only capital letters, digits and a few signs. `offers` and `erasureCodes` are lists of their own. [Standard](libs/generator/templates/invoice/alza/0001/samples/standard/input.json) is an example.

### elopage

`invoice/elopage/0001` copies the invoice of the sales platform elopage, on A4, with labels in English or German. An item can have a period and a discount, the VAT can be left to the customer (reverse charge), and an invoice can be cancelled. With any field about the payment, a page with the payment details follows. [Standard](libs/generator/templates/invoice/elopage/0001/samples/standard/input.json) is an example.

### Digistore24

`invoice/digistore24/0001` copies the invoice and the credit note of the reseller Digistore24, on A4. The seller is a field like the client, so any company can use it. The setting `invoiceKind` is `invoice` by default; `credit-note` prints other labels and every amount with a minus sign. The discount is an amount (`discount`) or a percentage (`discountRate`). `rounding` and `dateFormat` are those of Wise Classic. [Standard](libs/generator/templates/invoice/digistore24/0001/samples/standard/input.json) is an example.

### Teachable

`invoice/teachable/0001` copies the receipt that Teachable shows the buyer of an online course, as of July 2025, on A4. The school is any company; Teachable is the supplier, whose address and tax number are fields too. A receipt has one course.

```json
{
  "template": "invoice/teachable/0001",
  "currency": "USD",
  "schoolName": "Brightwater Art School",
  "ownerName": "Brightwater Widgets LLC",
  "customerName": "Casey Example",
  "orderNumber": "20417",
  "purchaseDate": "2027-03-09",
  "paymentMethod": "Visa- *0000",
  "productName": "Watercolour Basics",
  "price": "64",
  "discountCode": "WELCOME",
  "discount": "12.80",
  "reverseCharge": true
}
```

A receipt has either a `taxRate` or `reverseCharge`, which prints a note. The settings are `numberLabel`, "Order Number" by default or "Invoice Number", and `schoolNameOnTop`.

### Billsoft

`invoice/billsoft/0001` copies the invoice and the proforma that an invoicing program makes for its users, on A4, with English labels. An invoice is printed twice in one file, as the original and a copy that says so, each with its own page numbers; the setting `kind` as `proforma` prints one. The `description` of an item stands on a row of its own above the numbers, with its `classification` in brackets, and `note` below it. An item has a `vatRate`, or a `vatCode` with its meaning. The total also stands in English words. `proformaNumber` is for an invoice that a paid proforma has settled. What the program says about itself is a field. [Standard](libs/generator/templates/invoice/billsoft/0001/samples/standard/input.json) is an example.

### Billzone

`invoice/billzone/0001` copies the electronic invoice that an invoicing service makes for its users, on A4. The original has each label in English and, smaller, in a second language; here a second English wording stands in its place. Every seller can use it, because the logo, the texts of the bank and the name of the service are fields. An item has a `vatRate` with an optional `vatCode`, which prints in brackets, as in "20% (K1)". Amounts have a comma between the thousands and a point before the decimals; forints have two decimals in the items and none in the summary. It has no settings. [Standard](libs/generator/templates/invoice/billzone/0001/samples/standard/input.json) is an example.

### Exotic India

`invoice/exotic-india/0001` copies the invoice that the web shop Exotic India shows for an order, on A4. The seller is a field like the client. The first line of a `description` prints in bold and the others small below it. Amounts print as in the shop: whole ones without decimals, and euros with a comma. `discount` is what a coupon takes off. There is no tax, and there are no settings. [Standard](libs/generator/templates/invoice/exotic-india/0001/samples/standard/input.json) is an example.

### Dhl Duty

`invoice/dhl-duty/0001` copies the invoice that an express carrier sends for a shipment with customs charges, on A4, with English labels. Everything that identifies the carrier is a field. `items` are the services of the carrier, and only they make the total of the invoice. `customsDuty` and `importVat`, which the carrier paid to the customs office, print in a notice of their own and are added to the amount to pay. An item has a `vatRate`, and a `vatCode` with its name for the VAT breakdown, whose last row has the public charges. `waybillNumber` and `invoiceNumber` also print as barcodes of the type Code 39, so they can have only capital letters, digits and a few signs; a third barcode has the amount to pay. It has no settings. [Standard](libs/generator/templates/invoice/dhl-duty/0001/samples/standard/input.json) is an example.

### Hotmart

`invoice/hotmart/0001` copies the invoice of the sales platform Hotmart, on A4. The seller is a field like the client, so any company can use it. The invoice says "Amount is paid in full". `taxNote` prints a note such as "Reverse charge" below the totals, with an asterisk at the tax. `rounding` is that of Wise Classic, and `dateFormat` is `DD/MM/YYYY` by default. [Standard](libs/generator/templates/invoice/hotmart/0001/samples/standard/input.json) is an example.

### Shift Network

`invoice/shift-network/0001` copies the invoice that The Shift Network sends by e-mail for its online courses, on A4. The seller is a field like the client. A discount is an item with a negative `unitCost`, and a sales tax is an item of its own, as in the original. `payments` lists what has been paid; the balance is calculated. The only setting is `rounding`, as in Wise Classic. [Standard](libs/generator/templates/invoice/shift-network/0001/samples/standard/input.json) is an example.

### Innvoice

`invoice/innvoice/0001` copies the electronic invoice and the proforma that an invoicing service makes for its users, on A4, with English labels. The setting `kind` chooses between them, and `paid` prints "PAID!" at the end of an invoice. Only an invoice has a `fulfilmentDate` and the `proformaNumber` of the proforma that it follows. An item has a `note` in italics below its `description`, and a `vatRate` or a `vatCode`, whose meaning prints below the total. The total also stands in English words. Dates look like "2027.05.18." and amounts like "14 650,00". What the service says about itself is a field. [Standard](libs/generator/templates/invoice/innvoice/0001/samples/standard/input.json) is an example.

### Libristo

`invoice/libristo/0001` copies the invoice and the order confirmation that a web shop sends to a business in another country, on A4, with English labels. The setting `kind` is `invoice` by default, or `order`, which prints the `orderNumber` as its title and has no VAT summary. Everything that identifies the shop is a field. An item has a `price` for the whole row, a `quantity` that is only printed, and a `code` right behind the description. There is no VAT: an invoice says that its total was paid in advance and repeats it in a VAT summary, which `vatCurrency` and `exchangeRate` convert row by row. A total in forints is rounded to a multiple of 5, with a row for the difference. [Standard](libs/generator/templates/invoice/libristo/0001/samples/standard/input.json) is an example.

### LinkedIn

`invoice/linkedin/0001` copies the tax invoice that LinkedIn makes for a paid subscription, on US Letter. The issuer is a field like the buyer, so the samples use an invented one. Every page repeats the heading and the address of the issuer, and the notes have a page of their own. The invoice is paid: its payment is the total, and its balance is 0. `discount` prints as the last row of the items. `renewalNote` and `helpNote` print on the last page, where text in square brackets looks like a link. Without a `taxRate` the VAT is 0%, and a note about the reverse charge is printed. Every currency has its code before the amount, as in "EUR64.00". It has no settings. [Standard](libs/generator/templates/invoice/linkedin/0001/samples/standard/input.json) is an example.

### Nav Online

`invoice/nav-online/0001` copies the invoice that a free invoicing tool on the web makes for sole traders and small companies, on A4, with English labels. The setting `kind` is `invoice` by default, or `credit-note`, which takes back a whole invoice: it prints `referenceNumber` at the top and has negative quantities, because no kind changes a sign. `periodStart` and `periodEnd` are for services that are settled by the period. An item has a `vatRate`, or a `vatCode` with its meaning, and prints its `classification` and `note` below the row. Amounts have the decimals of the currency, also forints, with a space between the thousands. The logo and the name of the tool are fields, and the setting `design` chooses between its two states, which differ in the numbers of the seller. [Standard](libs/generator/templates/invoice/nav-online/0001/samples/standard/input.json) is an example; `schema` describes the other settings.

### Netfone

`invoice/netfone/0001` copies the monthly invoice that a telephone company makes with its own system, on A4, with English labels. Everything that identifies the company is a field. The items stand in `sections`: a section can start a contract (`contractNumber`), a phone number within it (`phoneNumber`), or both, and those last until the next one starts. The template calculates their subtotals. A section with a `name` prints it above its items. The `duration` of calls, such as `4:30`, is printed instead of the quantity and gives the minutes to calculate with; a discount has a negative `unitCost`. Forints have decimals in the items and none in the totals, and a row shows the difference. A negative total leaves nothing to pay. `barcode` prints up to 26 digits as Code 128. The setting `resoldServices` switches a line below the total. [Standard](libs/generator/templates/invoice/netfone/0001/samples/standard/input.json) is an example.

### Purchase Confirmed

`invoice/purchase-confirmed/0001` copies the receipt "Your purchase is confirmed" that the buyer of an online course gets by email, on A4. The originals do not name the software behind it. The seller is a field, so any company can use it. A receipt has one `productName` with a `price`. The discount of a coupon is an amount (`discount`) or a percentage (`discountRate`), and a `taxRate` adds a line for the tax. It has no settings. [Standard](libs/generator/templates/invoice/purchase-confirmed/0001/samples/standard/input.json) is an example.

### Rounded Table

`invoice/rounded-table/0001` copies the invoice and the credit invoice that a web shop sends for its goods, on A4, with a blue table that has round corners. It is named after its layout, and the seller is a field like the buyer, so any shop can use it. `recipientName` and the fields after it print below "Ship to", and `shipping` is the last row of the table. The setting `invoiceKind` makes a credit invoice: it prints every amount with a minus sign, and `originalInvoiceNumber`. There an item can have a `tax` of its own, because the original prints one that does not fit the rate. Amounts print as in the original, with a point also between the thousands, as in "€1.040.00", and nothing as "€0". [Standard](libs/generator/templates/invoice/rounded-table/0001/samples/standard/input.json) is an example.

### Billingo

`invoice/billingo/0001` copies the documents that the invoicing service of this name makes for its users, on A4, with English labels. The setting `kind` is `invoice` by default, `proforma` or `corrective-invoice`, and `electronic` changes the title. No kind changes a sign: as in the original, a corrective invoice takes the wrong items back with negative quantities and lists the right ones after them. `referenceNumber` starts the comment with the number of the earlier document, and the setting `paid` prints a stamp. An item has a `vatRate` or a `vatCode`. Rows in forints print up to two decimals and totals none, as in the original. Everything that the service prints about itself is a field, and the setting `design` chooses between its two states, which differ in the tax number of the buyer. [Standard](libs/generator/templates/invoice/billingo/0001/samples/standard/input.json) is an example.

`invoice/billingo/0002` is the older design of the same service, with grey lines, which it still printed in 2025. It has the same fields and other settings: `kind` is `invoice` or `advance-invoice`, `rounding` rounds the rows in forints to whole ones or to two decimals, and `design` is `newest` by default, `earlier`, which prints the tax number of the buyer without a label, or `serif`, which does so too and has letters with serifs. An invoice that settles an advance names it in `referenceNumber` and takes it off with an item of its own. [Standard](libs/generator/templates/invoice/billingo/0002/samples/standard/input.json) is an example.

`invoice/billingo/0003` is the blue design of the same service, seen in 2023 and 2024, with bands behind the dates and the total. Its `kind` is `invoice` by default, which prints "ELECTRONIC INVOICE", or `proforma`, and `paid` prints the stamp. It has no `referenceNumber`. Rows in forints are calculated with two decimals, but every amount prints as a whole number, also a unit price, so the printed rows can differ from the totals by a few forints. [Standard](libs/generator/templates/invoice/billingo/0003/samples/standard/input.json) is an example.

### Szamlazz Hu

`invoice/szamlazz-hu/0001` copies the documents that the invoicing service of this name makes for its users, on A4, with English labels. The setting `kind` is `invoice` by default, `proforma`, `credit-note` or `advance-invoice`. No kind changes a sign: as in the original, a credit note has negative quantities, and a discount is an item with a negative `unitCost`. `referenceNumber` puts the number of the earlier document into the title. An item has a `vatRate`, or a `vatCode` with its meaning, and a `vat` of its own where the original rounds in another way. Forints print without decimals, with a space between the thousands. Everything that the service prints about itself is a field, and the setting `design` chooses between its two states, which differ in the bottom of the page. [Standard](libs/generator/templates/invoice/szamlazz-hu/0001/samples/standard/input.json) is an example; `schema` describes the other settings.

### Tensoft

`invoice/tensoft/0001` copies the invoice of an invoicing program that prints it to a PDF, on A4, with English labels. The `description` of an item stands above its numbers, beside its `identifier`. The items are added up for each rate of the VAT. `accountingDate` is the date of supply for accounting, beside the `fulfilmentDate` for the tax, and `customerNumber` prints in brackets behind the name. Dates look like "2027.03.11" and amounts like "86,300.00". What the program says about itself is a field. It has no settings. [Standard](libs/generator/templates/invoice/tensoft/0001/samples/standard/input.json) is an example.

### Terms and Notes

`invoice/terms-and-notes/0001` copies the receipt that a seller of online courses sends after a payment, on a page of 22 by 30 cm. The originals do not name the software behind it, so the template has the name of its last heading, "Terms & Notes". The seller is a field, so any company can use it. `discount` is an amount for the whole receipt, and there is no tax. The only setting is `showTotal`: with `false`, only "Amount Paid" is printed below the subtotal, without "Total". [Standard](libs/generator/templates/invoice/terms-and-notes/0001/samples/standard/input.json) is an example.

### ThriveCart

`invoice/thrivecart/0001` copies the invoice that the checkout software ThriveCart makes for the sellers who use it, on A4. The seller is a field like the buyer; without its name, address and logo the buyer moves to the top, as in the original. An item has a `price` and a small `note`. Payments that start later get a row of their own with `laterPayment` and `laterPrice`, which do not count towards the total. A `taxRate`, also "0", adds lines for the subtotal and the tax. It has no settings. [Standard](libs/generator/templates/invoice/thrivecart/0001/samples/standard/input.json) is an example.

### Transaction Details

`invoice/transaction-details/0001` copies the page on which a payment provider shows the buyer one payment, as a browser prints it on A4. The name and the texts of the provider are fields, and so is the seller, so the samples use invented ones. It covers payments that were sent, not refunds. All amounts are written without a sign; those that were paid print with a minus, and with a comma before the decimals. A payment without `items` has an `amount`, and `paidFor` says what it was for. The settings are `design`, whose `earlier` state differs only in its Arial, `pageName`, `purchaseTotal` and `showZeroRows`; `schema` describes them. [Standard](libs/generator/templates/invoice/transaction-details/0001/samples/standard/input.json) is an example.

`invoice/transaction-details/0002` is the design before that, in Arial and with boxed tables. It has the fields that its originals show, so it has no steps, no payment without `items`, no memo and no settings. A `sellerWebsite` underlines itself and the name of the seller like links, and `helpLink` names the words of `helpNote` that are underlined. [Standard](libs/generator/templates/invoice/transaction-details/0002/samples/standard/input.json) is an example.

`invoice/transaction-details/0003` is the oldest design, with grey bands and dotted lines. Its address is the `shippingAddress`, and it adds `discountName`, `paidTo` and `memo` to the fields; it has no phone number of the seller. `helpLink` names the words of `helpNote` that are printed darker. The only setting is `design`, whose `earlier` state prints the heading of the address plain. [Standard](libs/generator/templates/invoice/transaction-details/0003/samples/standard/input.json) is an example.

### WooCommerce

`invoice/woocommerce/0001` copies the PDF invoice that web shops on WooCommerce send, on A4. The seller is a field like the buyer, so any shop can use it. An item has a `price` for the whole row; the `quantity` is only printed. The subtotal and the total are the sum of the prices, because the originals have neither a tax nor a discount. Amounts print as in the original, without a separator between the thousands, and forints without decimals. `footerHeading` and `footerText` stand at the bottom of the page. It has no settings. [Standard](libs/generator/templates/invoice/woocommerce/0001/samples/standard/input.json) is an example.

### Postal Services

`invoice/postal-services/0001` copies the invoice that a postal company sends to business customers with its accounting system, on pages of 595 x 864 points, with English labels. Everything that identifies the company is a field. An item with a `pricePer` such as `1000` has its price for that many units, and a third line says so. The VAT is calculated from the sum of each rate, and the largest item takes the difference to the rounded VAT of the items. `offices` print on a page of their own, with their values and days, which nothing compares with the items. Discounts and surcharges always print as 0. It has no settings. [Standard](libs/generator/templates/invoice/postal-services/0001/samples/standard/input.json) is an example.

### Yettel

`invoice/yettel/0001` copies the monthly invoice that a mobile telephone company makes with its own system, on pages of 595.2 x 840 points, with English labels, many of them double. Everything that identifies the company is a field. The first page has the totals, the amount to pay and a QR code with the text of `qrCode`; the appendix after it has the details. The items stand in `sections`, and a section can start a phone number (`phoneNumber`), which lasts until the next one starts and gets a table with its sums. The `quantity` is a number or a part of a month, such as `9/30`. An item starts from its price with tax, whose digits after the decimals are cut off; the sums calculate the tax again. In forints, the net amount and the tax are each rounded to whole ones to get the amount to pay. `previousBalance` and `payments` lead to the closing balance. It has no settings. [Standard](libs/generator/templates/invoice/yettel/0001/samples/standard/input.json) is an example.

### For scripts and AI

`schema <template>` prints the input schema as [JSON Schema](https://json-schema.org/) 2020-12, with the meaning, the format and the default of every field. JSON Schema cannot express every rule. The descriptions name the others, so a file that matches the JSON Schema can still be invalid; `validate` decides.

`validate <file>` prints every problem on its own line, and nothing for a valid file. With `--json` it prints the same problems to the standard output, on one line:

```json
{ "problems": [{ "path": ["items", 0, "unitCost"], "message": "Must be a decimal number in quotes, ..." }] }
```

- `path` holds the keys and the list positions, counted from 0, that lead to the field. It is empty when the problem is the whole document. The text form writes it as `items[0].unitCost`, or `document` when it is empty.
- `message` is for reading and may change. The exit code is the same with and without `--json`, and a valid file gives an empty list.
- With exit code 2 there is no JSON, only a message on the standard error.
- Rules that need several fields, such as the limit of the discount, are checked once every field is right by itself. Validate again after a correction.
- Of a key written twice in one object, the last value counts, and no problem is reported.

### One-click PDF in the UI

```sh
npm run -s cli -- serve
```

This starts a render server and prints its address, `http://localhost:4280`. Enter it on the start page of the [Document Generator](https://markfazekas.github.io/Deterministic-Parser/generator/); every form then has the button "Download the PDF". The published page and a local one work the same way. Chrome asks once whether the page may reach your own computer. If you refuse, the page says that the server cannot be reached; change it in the settings of the site, to the left of the address. Safari may refuse such a connection altogether.

The server uses the original fonts that are installed on its machine. It makes up to four PDFs at once and refuses more with a message. It stores and logs nothing of a document.

| Option               | Effect                                                                                                           |
| -------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `--port <number>`    | Another port than 4280; with 0 the system chooses a free one                                                     |
| `--origin <address>` | Also answers the web page at this address. Only the published page and `http://localhost:4200` are built in      |
| `--host <address>`   | Listens on another address than 127.0.0.1, so that other machines can reach it. It has no password or encryption |

`POST /pdf` takes the JSON document as `application/json` and returns the PDF, or problems in the form of `validate --json`: status 422 for invalid input, 413 and 415 for a wrong size or type, 503 when it is busy, 500 when the PDF could not be made. `GET /` names the service. Every request needs the `Origin` of an allowed page, and a `Host` that is `localhost`, an address in numbers or the value of `--host`; otherwise the answer is 403.

## Run the UI

```sh
npm start
```

This serves the UI at <http://localhost:4200> and reloads it on every change. It is the same UI as the published one and also works with the [render server](#one-click-pdf-in-the-ui).

## Publish

`npx nx build site` puts the published site together in `dist/apps/site`: a start page, and each app in its own folder, such as `generator/`. All paths are relative, so the same files work under any address. A push to `main` that changes `apps/site`, `apps/generator-ui`, `apps/parser-ui`, `libs/generator`, the dependencies or the shared build configuration publishes the site to GitHub Pages; a change to unit tests alone does not.

The workflow builds the site once. Its browser tests run on that build in parallel parts, and only when all of them pass is the same build published.

To add an app, change only `apps/site` (copy the build in `project.json`, link it on the start page) and the paths that start [`pages.yml`](.github/workflows/pages.yml).

## Check a change

Before a push, check only the project that you changed. The [push hook](#dev-loop) checks privacy, and CI does the rest:

```sh
npx nx run-many -t lint typecheck test -p generator-core
```

In a pull request, CI runs the projects and end-to-end tests that the change can affect, by the project graph and the `inputs` in each `project.json`; `node tools/src/print-ci-scope.ts origin/main` prints them for your commits. A file that no project knows makes everything run, and so does a push to `main`. The exceptions are the files that no test reads, such as Markdown, `cspell.json` and the `allowed.txt` of a template: only the job `repository` checks them. The list is `repositoryFiles` in [`ci-scope.ts`](tools/src/ci-scope.ts).

The end-to-end tests of the generator are divided into parts that run at the same time, one for every seven template versions to test, so the number of parts grows with the library.

When a change belongs to some templates only, CI leaves out the end-to-end tests of the others. It knows the tests of a template by their names, so keep to them: `invoice-wise-web-0001/` for the folder of its browser tests, `wise-web-pages.spec.ts` for its CLI tests, and its full name, such as `invoice/wise-web/0001/`, in the title of a test that runs for every template.

These commands check the whole workspace and load the machine heavily:

| Command                | What it does                                                          |
| ---------------------- | --------------------------------------------------------------------- |
| `npm run check`        | Everything below but `e2e`; CI also scans the git history for secrets |
| `npm run format:check` | Prettier; `npm run format` fixes the files                            |
| `npm run lint`         | Type-checked ESLint and the project boundaries; ruff and flake8       |
| `npm run lint:styles`  | Stylelint                                                             |
| `npm run typecheck`    | TypeScript, mypy, and the types made from the OpenAPI description     |
| `npm test`             | Vitest and pytest; fails below 95% coverage in any project            |
| `npm run build`        | Builds into `dist/`                                                   |
| `npm run e2e`          | Every sample pair with the built CLI; Playwright and axe on both UIs  |
| `npm run knip`         | Unused files, exports and dependencies                                |
| `npm run spell`        | Spelling; add a new correct word to `cspell.json`                     |
| `npm run hungarian`    | Hungarian words outside `.po` files; a part of `npm run spell`        |
| `npm run suppressions` | Reasons of suppression comments outside TypeScript                    |
| `npm run audit`        | Fails on high and critical vulnerabilities in any npm dependency      |

The tests of the renderer, the CLI and the UI need the Chromium of the [setup](#set-up). In the browser tests, import `test` from `apps/generator-ui-e2e/src/test.ts`: it fails any test whose page contacts another origin, leaves something in the browser or reports an error. A test that asks for the fixture `renderServer` gets a running one, which its page may contact and whose address it may store. The parser page has a guard of its own in `apps/parser-ui-e2e/src/test.ts`, with the fixtures `service`, the real one, and `preparedService`, whose prepared answers show the statuses that the schemas cannot bring about yet.

`npx nx test parser` checks one project. pytest runs two tests at a time in each Python project, and as many as there are cores in CI, where the tests are also divided between the parts of the job `python`; `python-coverage` then checks the coverage of all parts together. To choose another number, set `PYTEST_ADDOPTS=--numprocesses=4`, or 0 for a debugger. A test must therefore not depend on another one, on a fixed port or on the machine being idle. The Python lint configuration is in `pyproject.toml` and `.flake8`; it is taken over from [ApplicantFilterSystemO](https://github.com/MarkFazekas/ApplicantFilterSystemO/tree/main/manager_backend). `uv run ruff format .` formats the Python code. flake8 checks the spelling of names too: add a new correct word to `whitelist.txt`.

Lint only through Nx: `npm run lint`, or `npx nx lint generator-core` for one project. Plain `eslint` can silently skip the boundary rule.

A comment that switches a rule off must state its reason after `--`, for example `// eslint-disable-next-line no-console -- the CLI has no other output`. Prettier obeys only a bare `prettier-ignore`, so its reason goes in a comment on the line above. In Python, write `# noqa: S301 -- the reason`.

## Dev loop

The dev loop extends the library from a folder of real documents. Its steps are in the [skill](.claude/skills/update-schema-library/SKILL.md), which a person can follow too. These commands help:

| `npm run -s dev-loop -- ...` | What it does                                                                                                   |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------- |
| `parse <folder> [layout]`    | Runs the parser over documents and counts them by status; run it again to continue, as for `inventory`         |
| `inventory <folder>`         | Sorts documents into layouts; stops after about a minute, and the next run continues                           |
| `measure <pdf>`              | Prints texts, fonts, colours, lines and images with their places, and draws the pages                          |
| `compare <original> <ours>`  | Compares texts, places, sizes, colours, boldness, lines, fills and pictures; fails beyond the limits           |
| `scaffold <template>`        | Writes and registers an empty template version                                                                 |
| `privacy [file...]`          | Fails if the commits that are not on `origin/main`, the branch name or the files contain a part of an original |

Everything that shows a part of an original goes to the ignored folder `private/dev-loop` of the main clone, also from a worktree. The privacy check knows the originals of every folder whose inventory was taken, and fails when one of them is missing, new or changed since then. It compares amounts and dates only with the layouts of the touched templates and parser schemas, asks once for a layout that it does not know, and lists the files whose amounts it could not compare. It lists the newly allowed texts and the pictures, which a person has to judge. `git config core.hooksPath .githooks` runs it before every push.

## Sample pairs

`npm run samples` makes the PDF of every sample pair again, and `npm run samples -- invoice/wise-web/0001` only those of one template version; without the version, those of all its versions. It leaves a PDF alone when only its date would change. Run it after a change that alters a PDF, look at the new files and commit them. It prints what changed in each sample: text, page count, paper size, fonts, and which pages look different. The end-to-end test compares text, page count, paper size and embedded fonts with the committed PDF. It also draws both and compares every pixel. For a page that differs it saves the expected image, the actual one and their difference in `dist/test-results`; CI keeps them as artifacts whose names start with `sample-differences`.

To add a sample, write `samples/<name>/input.json` in the folder of the template version, next to `model`, and run the command. It becomes a test by itself. Use fictional data only.

Three samples have a second PDF, `output-arial.pdf`, with the original Arial instead of Arimo, because the parser has to read both. This makes them again:

```sh
npm run samples:original
```

Run it on Windows, in a Windows terminal and in a clone on a Windows drive with its own [setup](#set-up). It does not work in WSL, which has no Arial. The nvm of the setup needs WSL, Git Bash or Cygwin on Windows, so install the Node version of `.nvmrc` directly from [nodejs.org](https://nodejs.org/en/download) there.

Run it after `npm run samples` has changed the `output.pdf` of one of them. It replaces a file only if the new one really embeds Arial and has the same text, pages and paper size as `output.pdf`. CI reads these files and never makes them. [Microsoft's terms allow this](docs/ai/research/arial-embedding.md), but no font file may be committed. The list is in `apps/generator-cli-e2e/src/samples.ts`; add a sample only if the parser learns something new from it.

Two samples of Wise Web also have PDFs printed as a browser prints the document of the UI, with several settings of the print dialog. Their [README](libs/generator/templates/invoice/wise-web/0001/samples/README.md) tells what differs from the PDF of the command line. This makes them again:

```sh
npm run samples:browser
```

Run it after a change of the template, on Linux or WSL without Arial or a substitute such as Liberation Sans, which the browser would take instead of Arimo. A file stays as it is when only its date would change. CI only reads these files and checks that they have the text of `output.pdf` and only free fonts.

## Layout

| Folder                     | Content                                                                                |
| -------------------------- | -------------------------------------------------------------------------------------- |
| `apps/dev-loop`            | Tools for developers who add layouts; no product imports them                          |
| `apps/generator-cli`       | The command line, a thin adapter over the core                                         |
| `apps/generator-cli-e2e`   | Tests of the built CLI with the sample pairs, and the command that makes them          |
| `apps/generator-ui`        | The UI shell: template picker and the frame around each page                           |
| `apps/generator-ui-e2e`    | Browser tests of the UI, as a part of the published site                               |
| `apps/site`                | The published site: its start page, and the build that puts the apps beside it         |
| `apps/parser-api`          | The parser's HTTP service, a thin adapter over the parse operation                     |
| `apps/parser-ui`           | The parser's web page, a client of the service; it shares no code with the generator   |
| `apps/parser-ui-e2e`       | Browser tests of that page with the real service, as a part of the published site      |
| `libs/generator/core`      | Validates a document and fills its template, free of any framework, DOM or Node API    |
| `libs/generator/form`      | Parts of a form that several template pages use, such as the currency and the items    |
| `libs/generator/renderer`  | Turns an HTML document into a PDF with Chromium                                        |
| `libs/generator/shared`    | The template contract, and building blocks for template models                         |
| `libs/generator/templates` | The templates, with a [guide for template authors](libs/generator/templates/README.md) |
| `libs/parser`              | The parser: the parse operation, the result format, the schemas and the command line   |
| `tools`                    | Our own lint rules and the project boundaries                                          |

The picker offers the templates that have a page in `apps/generator-ui/src/app/template-pages.ts`, grouped by document type. The names there are all that the start page downloads; a page and its model come when the user opens it. So the shell must not import `@generator/core`, which holds every template; it checks files with `@generator/core/check-document` and fills the template of the open page with `@generator/core/fill-template`. The shell moves the focus to the `h1` of an opened page, so every page needs one from the start.

The shell adds the print button to every page. It prints the filled document from a hidden frame in which no script can run. While a render server answers, a second button sends the document there and downloads the PDF. The title of the document, which its template chooses, becomes the suggested file name.

The shell also saves and loads every page. It checks a file with its template before it leaves the open page, and then opens the template with a new page. It asks before unsaved changes are lost: a page has some when its document differs from the one it was opened with or last saved, or when a value needs correction. The browser keeps nothing but the address of the render server.

## Project tags

The tags in `project.json` decide which rules a project gets and what it may import. Lint fails on a missing or wrong tag.

| Tag               | Project                                               | May import                   |
| ----------------- | ----------------------------------------------------- | ---------------------------- |
| `type:shared`     | Template contract and shared helpers                  | `shared`                     |
| `type:model`      | Input schema, calculation, HTML and CSS of a template | `shared`                     |
| `type:core`       | Template registry and filling                         | `shared`, `model`            |
| `type:renderer`   | HTML to PDF                                           | nothing                      |
| `type:form`       | Shared parts of the template pages                    | `shared`                     |
| `type:page`       | Angular page of a template                            | `shared`, `model`, `form`    |
| `type:cli`        | Command line                                          | `shared`, `core`, `renderer` |
| `type:app`        | UI shell                                              | `shared`, `core`, `page`     |
| `type:site`       | Published site                                        | nothing                      |
| `type:e2e`        | Browser and CLI end-to-end tests                      | `shared`, `core`             |
| `type:parser-app` | Web page of the parser                                | nothing                      |
| `type:parser-e2e` | Browser tests of that page                            | nothing                      |
| `type:tool`       | Workspace tooling                                     | nothing                      |
| `type:python`     | Python project; ESLint does not check it              | nothing                      |

A model and a page also carry the tag of their template version, such as `template:invoice/wise-web/0001`, and cannot import another template.

- `shared`, `model`, `core`, `renderer` and `cli` cannot import Angular or RxJS.
- `shared`, `model` and `core` cannot use `Number`, `parseFloat`, `Intl`, `Date`, locale methods or the native `toFixed`.
- The CSS of a `model` may use its own colours and `!important`, but no `@import` and no URL other than `data:`.

The rules are in `tools/src/projects.ts`, `eslint.config.mjs` and `stylelint.config.mjs`.

## Licence

Proprietary, all rights reserved; see [LICENSE](LICENSE). No permission to reuse the code is given.
