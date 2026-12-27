# Invoice generator and PDF rendering: research

Date: 2026-12-27. Scope: the stateless invoice generator that also produces test data for the deterministic parser.

Labels: **[doc]** stated by the linked source. **[test]** measured in a throwaway benchmark for this document (method in section 2.2). **[inference]** our reasoning, not stated by a source. This is not legal or tax advice.

## Recommendations

1. **Render with one pinned Chromium build through Playwright.** Templates are HTML+CSS, and it combined native print CSS, a TypeScript API and repeatable output in our tests. Pin the Playwright version, use the same browser binary everywhere, bundle the fonts, and launch with `--font-render-hinting=none`.
2. **Do not aim for a purely client-side UI in v1.** A browser page cannot silently produce the same PDF as the CLI. Let the UI edit and preview HTML locally, and get the PDF from a small stateless render endpoint that calls the same core. Keep the core behind a `renderPdf(html, options)` port so the browser-free parts run anywhere.
3. **Define "same result" as same normalised bytes within one pinned environment, and same extracted text across environments.** Chromium writes the current time into the PDF; overwrite both dates with a fixed value after rendering.
4. **Use LiquidJS for templates**, with HTML escaping on by default, strict variables and filters, and no file-system access. Do all arithmetic and formatting in the core. Handlebars is an acceptable second choice; do not accept JSX or Angular templates as uploads.
5. **Treat every uploaded template as hostile.** JavaScript off, network off, all requests aborted, load by `setContent` rather than a `file://` URL, assets inlined as `data:` URIs, plus a time limit and an isolated process.
6. **Shape the canonical JSON on EN 16931 concepts, with readable names and a mapping to BT/BG codes.** Add a Hungarian extension. Keep presentation options outside the invoice data.
7. **Represent money as decimal strings plus an ISO currency code**, and calculate with a decimal library. Never use a JSON number.
8. **Ship original, neutrally named templates.** Do not commit Stripe or Wise logos, names, fonts, copied CSS or provider files. Two MIT-licensed templates are usable starting points.

## 1. Wise invoice generator: feature inventory

Source for the whole section: <https://wise.com/us/invoice-generator/>. A plain fetch does not show the form, so the page was loaded in a headless browser. Calculations were tried with dummy numbers after the browser was put offline, so nothing was submitted.

| Area | What the page offers |
|---|---|
| Header | Invoice number, purchase order (both free text) |
| Logo | Upload, JPG/JPEG/PNG, under 5 MB |
| Parties | "Your company details" and "Bill to", each one free-text block |
| Currency | Dropdown, default US dollar. The first entries are euro, pound and US dollar, then alphabetical |
| Dates | Invoice date (default today), due date (default today + 15 days) |
| Line items | Description, unit cost, quantity, computed amount; add, remove, and an up arrow (apparently move up) |
| Free text | Notes / payment terms (placeholder "Payment is due within 15 days"), bank account details |
| Totals | Subtotal, one tax %, one discount as an amount, shipping fee, total |
| Output | "Create the invoice" button; the page promises a PDF download |

Statements in its FAQ **[doc]**: no data is saved, recurring invoices are not possible, and the generator produces English invoices only.

Calculation behaviour **[test]**:

- `total = (subtotal - discount) * (1 + tax%) + shipping`. Tax applies after the discount; shipping is not taxed.
- Lines are not rounded before totals. 10.555 x 3 shows 31.67, and with 10% tax, 5 discount and 7 shipping the total is 36.33. Rounding the line first would give 36.34.
- Fractional quantities work. Entering `-4` as unit cost behaved as `4`.

**Not seen:** the generated PDF, its layout, validation on submit, and whether the PDF is made in the browser or on a server (the create button was deliberately not pressed). The full currency list was also not captured, because only the first 12 entries were rendered.

**What it lacks for our purpose [inference]:** structured addresses and tax numbers, tax per line, several tax rates, unit of measure, supply date, line discounts, prepaid amount, exchange rate, template choice and show/hide options. Match its simplicity in the UI, not in the data model.

Stripe is a better reference for template options **[doc]**: logo, icon, brand colour, memo, footer, up to four custom fields, tax IDs, A4 or Letter, grouped line items, tax-inclusive or exclusive prices, language, shipping address. Source: <https://docs.stripe.com/invoicing/customize>.

## 2. HTML-to-PDF rendering

### 2.1 Comparison

All tested tools produced extractable text with Hungarian accents intact (ő, ű) and embedded subset fonts.

| Tool | Input and CSS | Pagination | Reproducibility | In a browser page? | Licence |
|---|---|---|---|---|---|
| Playwright / Puppeteer Chromium | Full browser CSS | Repeated headers and page x of y **[test]** | Equal bytes once dates are normalised **[test]** | No, needs a browser process | Apache-2.0 ([1](https://github.com/microsoft/playwright), [2](https://github.com/puppeteer/puppeteer)) |
| WeasyPrint 70 | Own engine; flex and grid supported ([doc](https://doc.courtbouillon.org/weasyprint/stable/api_reference.html)) | Repeated headers and page x of y **[test]** | Equal bytes with a fixed `pdf_identifier` and `SOURCE_DATE_EPOCH` **[test]** | No; Python plus Pango ([doc](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)) | [BSD-3](https://github.com/Kozea/WeasyPrint) |
| Paged.js | Polyfill on top of a browser ([doc](https://pagedjs.org/en/documentation/1-the-big-picture/)) | Header missing on page 2 **[test]**; [open issue](https://github.com/pagedjs/pagedjs/issues/36) | Depends on the browser that prints | Preview yes; PDF through the browser's own print | [MIT](https://github.com/pagedjs/pagedjs) |
| Vivliostyle | HTML+CSS; not tested | Not tested | Not tested | Not tested; its CLI can drive Chromium ([doc](https://docs.vivliostyle.org/en/)) | [AGPL-3.0](https://github.com/vivliostyle/vivliostyle.js) |
| Typst | Own language, not HTML | Repeated headers and page x of y **[test]** | Equal bytes with date `none` **[test]**; [documented](https://typst.app/docs/reference/model/document/) | Via a WebAssembly build ([typst.ts](https://github.com/Myriad-Dreamin/typst.ts)), not tested | [Apache-2.0](https://github.com/typst/typst) |
| react-pdf | React components, not HTML | Fixed elements and page numbers **[test]** | Equal bytes with fixed dates **[test]** | [Yes](https://github.com/diegomura/react-pdf) | MIT |
| pdfmake | JSON document definition, not HTML | Repeated headers and page x of y **[test]** | Equal bytes with fixed dates **[test]** | [Yes](https://pdfmake.github.io/docs/0.3/) | [MIT](https://github.com/bpampuch/pdfmake/blob/master/LICENSE) |

Install weight **[test]**, unpacked on Linux: Chromium headless shell 273 MB (full Chromium 403 MB) plus 14 MB for `playwright-core`; the Python environment with WeasyPrint, Typst and two PDF readers 213 MB in total; pdfmake 12 MB; `@react-pdf` 2.6 MB before dependencies. Playwright can install only the shell with `--only-shell` ([doc](https://playwright.dev/docs/browsers)).

Typst, react-pdf and pdfmake do not take HTML+CSS, so choosing one means giving up the uploadable HTML template requirement.

### 2.2 What makes Chromium output repeatable

Method: one two-page A4 invoice with 60 rows, embedded Noto Sans, CSS grid, letter-spacing and `@page` margin boxes; Chromium 156; text and word positions read with pdfplumber.

- Chromium sets creation and modification date from the current time ([source](https://chromium.googlesource.com/chromium/src/+/main/printing/common/metafile_utils.cc)). Skia deliberately omits the random document ID outside PDF/A mode, to keep output reproducible ([source](https://skia.googlesource.com/skia/+/main/src/pdf/SkPDFDocument.cpp)).
- Five fresh browser launches gave identical bytes after replacing the two dates with a same-length constant, and the file still parsed in strict mode **[test]**.
- Headless shell and full Chromium of the *same version* gave the same words, but x positions differed by up to 4.2 pt. With `--font-render-hinting=none` the positions were identical **[test]**. This matters because a parser may use coordinates.
- The two binaries still differ in bytes; for one thing, they write a different `Creator` value **[test]**.
- Each Playwright version requires specific browser versions ([doc](https://playwright.dev/docs/browsers)), so an upgrade is a deliberate golden-file update.
- Chrome supports page margin boxes since version 131 ([doc](https://developer.chrome.com/blog/print-margins)), so page numbers can live in template CSS instead of Playwright's separate header/footer templates.
- Tagged PDF raised the file from 23 kB to 122 kB **[test]**. Playwright defaults to untagged ([doc](https://playwright.dev/docs/api/class-page)) and Puppeteer to tagged ([source](https://github.com/puppeteer/puppeteer/blob/main/packages/puppeteer-core/src/common/PDFOptions.ts)). Set it explicitly.
- Not tested: other operating systems, CPU architectures, or system fonts. Fonts should be bundled; Noto and Inter are OFL-1.1 ([Noto](https://github.com/notofonts/noto-fonts), [Inter](https://github.com/rsms/inter)).

Extraction hazard to use on purpose **[test]**: a letter-spaced heading was read as separate letters ("S Z Á M L A"). Such styles make useful parser test variants.

### 2.3 Is a purely client-side UI feasible?

**Not with matching output from HTML templates.** `window.print()` only opens the print dialog ([doc](https://developer.mozilla.org/en-US/docs/Web/API/Window/print)); the user's browser, version, fonts and settings then decide the result **[inference]**. Screenshot-based libraries would lose real text, which defeats the parser test purpose **[inference]**.

| Option | Same as CLI? | Cost |
|---|---|---|
| **A. UI plus small render endpoint (recommended)** | Yes, same code and binary | Needs a local process or a container when hosted |
| B. UI with browser print | No | None; possible later as a "quick print" extra |
| C. pdfmake or react-pdf everywhere | Likely, same library on both sides; not tested in a browser | Loses HTML+CSS templates |
| D. Typst in WebAssembly | Possibly; not tested | Loses HTML+CSS templates; new template language |

With option A the endpoint stays stateless: JSON in, PDF out, nothing stored. The live preview can show the filled HTML in a sandboxed iframe, but its page breaks are only approximate; the PDF is authoritative.

## 3. Template engine and security

### 3.1 Engine choice

| Engine | For | Against |
|---|---|---|
| Mustache | Smallest language; escapes variables by default ([doc](https://github.com/janl/mustache.js/blob/master/README.md)) | Show/hide and loop details need extra prepared data; last push June 2024 |
| Handlebars | Escapes `{{ }}` by default; active | `{{{ }}}` bypasses escaping; its docs require an isolated sandbox for user templates ([doc](https://handlebarsjs.com/guide/security.html)) |
| **LiquidJS** | Conditions, loops and filters; strict modes; parse, render and memory limits | Escaping is off unless `outputEscape` is set ([doc](https://liquidjs.com/tutorials/options.html)); its limits are "not strict runtime isolation" ([doc](https://github.com/harttle/liquidjs/blob/master/docs/source/tutorials/security-model.md)) |
| JSX / Angular templates | Type-checked, familiar | They are code; an uploaded one means running the uploader's code **[inference]** |

Set `outputEscape: "escape"`, `strictVariables`, `strictFilters` and `ownPropertyOnly: true` explicitly. The two LiquidJS pages above disagree on the default of `ownPropertyOnly`. Remove or lint the `raw` filter, which bypasses escaping.

HTML escaping does not protect values placed in URLs or CSS ([doc](https://handlebarsjs.com/guide/security.html)). Keep user data out of `<style>` and URL attributes; pass colours and logos through validated fields only.

### 3.2 Risk when Chromium renders an uploaded template

Tested with a template containing a script, a CSS import, an image and iframes pointing at a local web server and a local file **[test]**:

| Loading method | Reached local server | Local file text in PDF | Script ran |
|---|---|---|---|
| `setContent`, defaults | Yes | No | Yes |
| `file://` navigation, defaults | Yes | **Yes** | Yes |
| Either, JavaScript off and all other requests aborted | No | No | No |
| `setContent`, JavaScript off, context offline | No | No | No |

So default settings allow server-side request forgery, and `file://` loading leaks local files. Required controls:

1. New browser context per render, `javaScriptEnabled: false`, `offline: true`, and a route handler that aborts everything.
2. `setContent` only. Fonts, logo and images are inlined by the core from an allowlist, with size limits.
3. Reject `script`, `iframe`, `object`, `embed`, `link`, `base`, `meta refresh`, `on*` attributes, CSS `@import` and non-`data:` URLs at upload, with a clear error. This is a second layer, not the main one.
4. Time limit, input size limit, page-count limit; kill the browser on timeout.
5. If the endpoint is ever public: container without network egress or secrets, non-root, Chromium sandbox on, and rate limits.
6. Bind the local endpoint to loopback and check the Origin header, so other websites cannot use it **[inference]**.

WeasyPrint is not a shortcut here: its own documentation warns about untrusted HTML and CSS, local file access and endless rendering ([doc](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)).

### 3.3 Template package

Suggested layout **[inference]**: `templates/invoice/<name>/<version>/` with `template.liquid`, `style.css`, `manifest.json` (id, version, option schema with defaults, page size, locales, fonts, licence and origin) and `fixtures/`. Published versions are immutable; a visual change creates a new version, because parser schemas will depend on it.

## 4. Invoice data model

### 4.1 Standard to follow

EN 16931 is the European semantic invoice model; Peppol BIS Billing 3.0 is a freely readable usage specification of it with UBL syntax ([doc](https://docs.peppol.eu/poacc/billing/3.0/bis)). Use its *concepts*, not UBL's XML structure. Factur-X embeds invoice XML in a PDF and is worth a later look as an export; it was not researched further.

A new edition, EN 16931-1:2026, was approved in March 2026 and is not backward compatible, while Peppol stays on the 2017 edition for now; the article expects Peppol BIS 4.0 in production in 2027. Reported changes include decimals by currency instead of a fixed two, half-up rounding, and an exchange-rate field. This comes from a vendor article, not the standard itself: <https://econnect.eu/en/docs/knowledge/document-formats/formats/en-16931-2026-wijzigingen>. **Consequence:** store a schema version and a rounding policy, and do not hard-code two decimals.

### 4.2 Concepts to adopt

| Group | Fields (EN 16931 code where checked) |
|---|---|
| Document | number, type (invoice, credit note, correction, advance), issue date, due date, supply date or period (BT-73/74), purchase order, preceding invoice, language |
| Currency | invoice currency (BT-5), VAT accounting currency (BT-6), VAT total in that currency (BT-111), exchange rate with source and date |
| Parties | seller, buyer, optional tax representative and delivery party: name, structured address, tax identifiers as `{scheme, value}`, contact |
| Lines | description, quantity, unit, net unit price, line allowances and charges, VAT category and rate, line net (BT-131) |
| Document adjustments | allowances (BT-92) and charges (BT-99), each with a reason and VAT category; shipping is a charge |
| VAT breakdown | per category and rate: taxable amount (BT-116), rate (BT-119), tax (BT-117), exemption reason |
| Totals | lines (BT-106), allowances (BT-107), charges (BT-108), net (BT-109), VAT (BT-110), gross (BT-112), paid (BT-113), rounding (BT-114), due (BT-115) |
| Payment | method, account holder, IBAN or local account, BIC, reference, terms text, payment link |

Rules to implement, from the Peppol specification **[doc]**:

- BT-109 = sum of BT-131 - BT-107 + BT-108
- BT-117 = BT-116 x BT-119 / 100, rounded; BT-110 = sum of BT-117
- BT-112 = BT-109 + BT-110; BT-115 = BT-112 - BT-113 + BT-114
- Line net and document amounts are rounded to two decimals; sums of rounded amounts are not rounded again.

This differs from Wise, which carries unrounded lines (section 1). Real invoices will also differ, so make the policy explicit, for example `lineThenTotal` or `totalOnly`.

### 4.3 One schema for generator and parser

**[inference]** Use three layers:

1. **`InvoiceInput`**: what the user supplies. No totals.
2. **`Invoice`** (canonical): input plus calculated breakdown and totals. This is the generator's ground truth and the parser's target.
3. **`RenderRequest`**: `{ template: {type, name, version}, options, locale, invoice }`. Show/hide options live here.

A hidden field exists in `Invoice` but not on the PDF, so the parser cannot return it. The generator should therefore also emit the list of fields actually rendered, and tests compare only those. The parser must report printed totals as printed and flag mismatches, never recalculate silently.

### 4.4 Money, quantity and dates

- Money: `{"amount": "1234.50", "currency": "HUF"}`, or a decimal string with the currency fixed at document level. Validate by pattern; reject exponents, separators and JSON numbers.
- Decimal strings are better here than integer minor units, because unit prices and exchange rates need more decimals than the currency has **[inference]**. They also pass unchanged between TypeScript and Python.
- Quantities, rates and percentages are decimal strings too. Calculate with a decimal library and round half away from zero at the named points only.
- Dates are ISO `YYYY-MM-DD` strings without time zone. Never default to today inside the core; the CLI or UI supplies the date, otherwise equal JSON gives different PDFs.
- Formatting (`1 234,50 Ft`) belongs to the core with fixed rules. Relying on the runtime's locale data could change output between Node versions **[inference]**.

### 4.5 Hungarian specifics

Source unless noted: VAT Act (2007. evi CXXVII. torveny), text dated 2026-12-01, <https://njt.jog.gov.hu/jogszabaly/2007-127-00-00>.

- **Mandatory content (section 169):** issue date; unique serial number; seller tax number; names and addresses of both parties; description and quantity; supply date if different from the issue date; taxable amount, net unit price and any discount not in the unit price (quantity and unit price only where a natural unit exists); VAT rate; VAT charged; the fiscal representative's name, address and tax number where there is one. New vehicles need extra data.
- **Buyer tax number:** the first eight digits for a domestic taxable buyer when the seller is established in Hungary; the buyer's tax number also for reverse charge and intra-Community supply.
- **Mandatory phrases where they apply:** "pénzforgalmi elszámolás" (cash accounting), "önszámlázás" (self-billing), "fordított adózás" (reverse charge), margin-scheme phrases, and a reference for exemption.
- **Dual currency (section 172):** on domestic supplies the VAT charged must be shown in HUF even when everything else is in a foreign currency. Only the VAT amount is required in HUF.
- **Exchange rate (sections 80 and 80/A):** a licensed domestic bank's foreign-currency selling rate, or by prior notice the MNB rate, or the ECB rate. Store rate, source and date; the generator must not fetch rates.
- **Simplified invoice (section 176):** allowed in listed cases, including up to the equivalent of EUR 100. In cases (1) a, b and d it shows the gross amount and a percentage contained in it, and VAT must *not* be shown. Cases c and e show the consideration without a percentage. Some supplies are excluded from the EUR 100 case. The model needs the simplified case, not just one flag.
- **Language (section 178):** Hungarian or any living foreign language.
- **Tax number format:** 8-digit core number, 1-digit VAT code, 2-digit county code ([NAV schema](https://github.com/nav-gov-hu/Online-Invoice/blob/master/src/schemas/nav/gov/hu/OSA/invoiceBase.xsd)), usually printed `12345678-2-41`. Store the parts, plus a separate EU VAT number (`HU12345678`) and group number. A check-digit rule was not verified.
- **Precision:** NAV allows up to 18 digits with 2 decimals for amounts, and 6 decimals for the exchange rate ([data schema](https://github.com/nav-gov-hu/Online-Invoice/blob/master/src/schemas/nav/gov/hu/OSA/invoiceData.xsd)).
- **Cash rounding:** a HUF cash total not ending in a multiple of 5 is rounded for payment; showing the difference is optional ([2008. evi III. torveny](https://njt.hu/jogszabaly/2008-3-00-00)). It fits BT-114.

**Compliance boundary:** Hungarian rules require invoicing software to include a tax-authority export function and, for reportable invoices, data reporting to NAV ([23/2014. NGM decree](https://njt.jog.gov.hu/jogszabaly/2014-23-20-2X)). A stateless generator does neither. Present it as a test-data tool and say in the UI that it is not certified for issuing Hungarian invoices. Whether it counts as invoicing software needs a tax adviser.

NAV's repository also contains sample invoice XML files (foreign currency, simplified, several VAT rates, advance, correction) under an [MIT licence](https://github.com/nav-gov-hu/Online-Invoice/blob/master/LICENCE.md). They are good sources for canonical fixtures.

## 5. Templates: licences and lookalike risk

### 5.1 Usable sources

| Source | Licence | Note |
|---|---|---|
| [sparksuite/simple-html-invoice-template](https://github.com/sparksuite/simple-html-invoice-template) | MIT | One HTML file; very widely copied |
| [anvilco/html-pdf-invoice-template](https://github.com/anvilco/html-pdf-invoice-template) | MIT | HTML and print CSS made for PDF output |
| [typst/packages](https://github.com/typst/packages) | Apache-2.0 for the repository | Design ideas only; check each package's own licence |
| [EN 16931 validation artefacts](https://github.com/ConnectingEurope/eInvoicing-EN16931) | EUPL 1.2 | Validation rules, not templates; keep separate from MIT code |

Keep the original copyright notice for MIT material and record source and licence in each template manifest. "Free download" templates from invoice providers are not openly licensed by default; none was found with a licence allowing republication. Use them as local reference only.

### 5.2 Stripe and Wise lookalikes

- **Trademark.** Stripe's terms cover names, logos, icons, design elements and trade dress, and forbid confusingly similar identifiers and implied endorsement ([terms](https://stripe.com/legal/marks)). No public Wise brand guide was found; Wise gives a contact address for questions ([page](https://wise.com/help/articles/79CxCv9Qj1r7mDPJuIwUA3/wise-intellectual-property)). EU law lets an owner stop confusing use in trade, with a limited exception for honest references to the owner's product ([Regulation 2017/1001, Art. 9 and 14](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32017R1001)).
- **Copyright.** In the US, general layout, blank forms and typefaces are not protected, but creative content and artwork can be ([Circular 33](https://www.copyright.gov/circs/circ33.pdf)). In the EU, originality is the only test, also for designs ([summary of Cofemel, C-683/17](https://cms.law/en/gbr/legal-updates/EU-copyright-in-designs-CJEU-rule-in-Cofemel-that-originality-is-the-only-requirement-for-protection)). A plain table layout is low risk; copied CSS, icons or text is not **[inference]**.
- **Misuse.** A public tool that produces convincing Stripe or Wise invoices can be used for invoice fraud **[inference]**. This is the stronger practical reason to avoid close copies.

Mitigation:

1. Name templates by structure, not brand: `invoice/two-column-minimal/0001` instead of `invoice/stripe/0001`. A private local file may map them to providers.
2. Rebuild from a written description of the structure (field order, labels, table columns, date formats). That is what the parser needs. Do not copy markup, CSS, icons, fonts or colours.
3. Use fictional companies, reserved domains (`example.com`) and obviously fake account numbers.
4. Add an optional "SAMPLE" mark, on by default for the hosted UI, and a non-affiliation note in the README.
5. Keep exact lookalikes and real invoices outside the repository, in an ignored folder, with a CI check that blocks unexpected PDFs.
6. Parser schemas may still name the provider they read, since that describes compatibility **[inference]**.

## Open decisions for the owner

1. **UI delivery:** is a local or hosted render endpoint acceptable (recommended), or is a static site without a server a hard requirement? The latter means giving up HTML templates or CLI parity.
2. **Template naming:** neutral names in the public repo (recommended), or `stripe` / `wise` with the risk above?
3. **Uploads in v1:** only repository templates and local CLI files (recommended), or uploads through a hosted UI, which needs the full isolation in 3.2? The recommendation would postpone the owner's requirement to upload templates from the UI.
4. **Reproducibility target:** normalised byte equality in one pinned container plus text equality elsewhere (recommended), or text and position equality only?
5. **Hungarian scope in v1:** full mandatory content with dual-currency VAT (recommended), or simple international invoices first?
6. **Rounding default:** EN 16931 line-then-total (recommended) or Wise-style total-only, with the other as an option?
7. **EN edition:** start from 2017/Peppol 3.0 with 2026-ready fields (recommended), or obtain the 2026 text now?
8. **Licence of this repository:** MIT or Apache-2.0 fits every recommended dependency; it also decides how third-party templates are credited.
