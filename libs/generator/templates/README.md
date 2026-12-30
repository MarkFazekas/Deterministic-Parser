# Templates

Each template version has two Nx projects in `<document type>/<name>/<version>`: the `model`, which the CLI uses too, and the `page`, its form in the UI. It never imports another template; see [ADR 0002](../../../docs/adr/0002-each-template-owns-its-whole-stack.md). Versions of one template may share what is the same for the same reason, in `common` next to them: [Stripe](invoice/stripe/common) shares everything but the measures. [Transaction Details](invoice/transaction-details/common) shares the fields, the calculation and a part of the form, and each version has its own design. A version that needs another field or calculation gets its own copy instead of a condition. The examples to follow are [`invoice/wise-web/0001`](invoice/wise-web/0001), and [`invoice/wise-classic/0001`](invoice/wise-classic/0001) for content side by side and a banner on every page. [`transaction-statement/card-payment/0001`](transaction-statement/card-payment/0001) is no invoice and has page numbers.

## Parts of a model

| File in `src`         | Content                                                                                             |
| --------------------- | --------------------------------------------------------------------------------------------------- |
| `lib/input.ts`        | The input schema (Zod): fields, limits, error messages and descriptions                             |
| `lib/settings.ts`     | The settings, each with the original's way as its default                                           |
| `lib/calculation.ts`  | Exact decimal arithmetic with Big.js; it rounds only where the specification says so                |
| `lib/currency.ts`     | The currencies that the template offers, with its symbols                                           |
| `lib/format.ts`       | Only formats that the original has and `shared` lacks                                               |
| `lib/presentation.ts` | Calculates and formats: turns the input into the finished values of the body                        |
| `lib/review.ts`       | Only with a page: the amounts and all problems of an unfinished document, although a field is wrong |
| `body.liquid`         | The content of `<body>` in [Liquid](https://liquidjs.com). It only places values, repeats and hides |
| `styles.css`          | The design, measured from the original                                                              |
| `fonts/`              | Free fonts of this template only, as WOFF2, with their licence and origin                           |
| `lib/template.ts`     | Puts the parts together as a `Template`, the contract in [`shared`](../shared/src/lib/template.ts)  |

`@generator/shared/model` has what every kind of document needs: the schemas of a decimal number, a text, a date and an embedded image, the formats of numbers and dates, and barcodes of the types Code 39 and Code 128. The fonts are `@generator/shared/arimo`, which stands in for Arial, `@generator/shared/roboto`, the regular Roboto, `@generator/shared/inter`, the Inter 3 of Stripe in three weights, `@generator/shared/dejavu-sans`, regular and bold, and `@generator/shared/open-sans`, in three weights; each has its own entry point, so that a page downloads only its own fonts. Use what fits; nothing is obligatory. Move code there only when the same reason would change it in every template. Labels, calculation, symbols and settings stay in the template. `readDraft` helps `lib/review.ts`: it reads an unfinished document although a value is wrong.

The core does the rest: it finds the template by the `template` field of the document, validates, inlines the CSS and fonts, and escapes every value.

## Parts of a page

The page is an Angular component with its own fields, built with [signal forms](https://angular.dev/guide/forms/signals/overview) and Angular Material.

- [`@generator/form`](../form/src/index.ts) has parts that several pages use: the fields of a text, number, date, currency, and logo or other image, the items with unit cost and quantity, the totals, the list of open points, and the way from a problem of the model to its field. Use what fits; nothing is obligatory. A part gets its labels, currencies and hints from the page. Move code there only when a second page needs the same for the same reason. The fields, their order, the choice of important ones and the texts stay in the page.
- Its styles start with `@use 'page-layout';`, the [layout](../form/src/styles/page-layout.scss) that all pages share: the title, the sections, and fields in one or two columns. Below it stands only what this page has of its own.
- It keeps the fields as typed and turns them into an input document without the empty ones (`lib/invoice-data.ts`).
- It does not calculate, format or check anything itself: amounts, printed dates and messages come from the model.
- Under a date field, `describeDate` of `@generator/form` adds the month in words to the printed date, because the browser chooses the order of day and month in the field.
- An important field that is empty gets a warning, never an error. Only a field that the input schema requires blocks the PDF while it is empty: keep it in the document as an empty text, so that the model reports it, and pass it to the open points as `required`.
- It implements [`TemplatePage`](../shared/src/lib/template-page.ts), through which the shell prints, saves and loads: the errors, the input document, and filling in the form from one.
- What a loaded document leaves out stays empty in the form, also a date. Saving it again must give a document that prints the same.
- Its `index.ts` exports the page, the template and the labels of all fields (`lib/labels.ts`), which the shell needs before the page is open. The form takes its labels from there too, so that a message names a field as the user sees it. A test of the shell fails when a field of the input schema has no label.
- It has one `h1`, and its component prefix is `gen`.

## Add a template version

1. Run `npm run -s dev-loop -- scaffold invoice/acme/0001` with the new name. It writes the project files, a model that prints only a heading, a test and a sample.
2. It also adds the import path to `tsconfig.base.json` and the template to [`templates.ts`](../core/src/lib/templates.ts) and its test. Nothing else has to be registered for the CLI.
3. Add [sample pairs](../../../README.md#sample-pairs) in `samples` next to `model`: only required fields, every field with a logo, long unbroken words, each setting, and one named `several-pages`, which is also printed without backgrounds. The samples use the currencies of the originals, and at most one other common one. Add none for its number of decimals: the tests of the currencies and number formats in `shared` cover 0, 2 and 3.
4. Test calculation, formats and validation in the model, and the order of the filled document in the core. Test the page breaks in [`generator-cli-e2e`](../../../apps/generator-cli-e2e/src/wise-classic-pages.spec.ts). Valid HTML, hostile text in every field and the descriptions of the fields are tested for all templates in [`every-template.spec.ts`](../../../apps/generator-cli-e2e/src/every-template.spec.ts), with the sample that has the most fields.
5. For the UI, copy a `page` in the same way and add it to [`template-pages.ts`](../../../apps/generator-ui/src/app/template-pages.ts). Test it with `OpenForm` of `@generator/form/testing`, and in the browser, in a folder of [`generator-ui-e2e`](../../../apps/generator-ui-e2e/src/invoice-wise-classic-0001). Test there only what the page has of its own, and every sample; the tests of Wise Web cover the shared parts and the shell.

## Copy an original

- Measure a PDF of the original with `npm run -s dev-loop -- measure`: baselines, fills and widths. `compare` checks ours against it. If there is only a Word file, LibreOffice makes one, with the original fonts at hand; without them the lines break elsewhere. Then compare the baselines of a sample with the same texts.
- Look for mixed fonts: Wise Classic prints some numbers in Roboto and the others in Arial.
- Give an optional part a minimum height where the rest must keep its place without it.
- Decide what happens to the longest number that the input schema allows, because a column of the original may be only 48 pt wide.
- A company's logo is one file that can be deleted without a change of code; see the [banner](invoice/wise-classic/0001/model/src/banner/README.md) of Wise Classic. Give the file its own entry under `paths` in `tsconfig.base.json`, with an empty stand-in file as second path, and import it by that name: only such a name falls back when the first file is missing. Lint wants a relative path inside a project, so the import needs an exception from `@nx/enforce-module-boundaries` with this reason. An `.svg` file is imported as Base64, like a font.

## Pages

A document has no length limit, so a template must break well anywhere. [`styles.css`](invoice/wise-web/0001/model/src/styles.css) of Wise Web shows how, with print CSS only:

- `break-inside: avoid` on table rows and on the totals. A block that is taller than a page is still split. Chromium repeats the `thead` by itself.
- A block beside a longer one, such as the totals beside the terms, needs `align-items: start`. Stretched, it would be as long as its neighbour and could not stay together.
- `box-decoration-break: clone` repeats the padding of a filled block on each page.
- A footer on every page is a `position: fixed` box at the end of the body. It needs a page without bottom margin and a repeated padding that keeps its space free. A margin box of `@page` looks the same, but its text comes first in the text of the PDF. Use one only for the page number, which nothing else can print; Card Payment lifts it beside its footer with a negative margin.
- No `position: relative` on a block with text. Chromium paints it after everything else, and the text of the PDF follows the order of painting.
- `@page` margins in whole pixels, which are 0.75 pt each. With fractions, the start of the pages can drift in a long document, until the edge of one page shows on another.
- `print-color-adjust: exact` on the body, because browsers print no fills by default.

## Rules that are easy to miss

- Lint bans `Number`, `Intl`, `Date` and similar, because the output must not depend on the machine.
- A model also runs in the browser, so it cannot use Node APIs.
- The body has no script and the CSS no web address. A value never goes into a style or a URL, except an image that the input schema has checked. A colour goes into the `fill` of an SVG shape, and the input schema allows only six hexadecimal digits; see Stripe.
- Take the decimals of a currency from [`currency.ts`](../shared/src/lib/currency.ts) in `shared`. Which currencies a template offers, their symbols and where these go is up to the template.
- A value missing from the presentation and an unknown filter are errors. An empty string is true in Liquid: compare with `blank`.
- Describe the document and every field with `.meta()`, for a reader who has never seen the template: meaning, format, an example, and what is printed without it. The CLI prints this as JSON Schema, which leaves out every `refine` and `superRefine` without a warning, so state such a rule in the description of its field.
- Reject a field that the template does not print yet. Ignoring it would hide a mistake.
- Bold text from a font that has only its regular weight here is made by the browser, with unchanged letter widths. In the PDF it is a Type 3 font of about 3 kB for each letter, and its text can be read as usual. Do not use `-webkit-text-stroke`: its text is in the PDF twice.
- Draw a line thinner than 0.75 pt as an inset `box-shadow`, as [Hotmart](invoice/hotmart/0001/model/src/styles.css) does. A browser prints no border thinner than one pixel, which is 0.75 pt.
- Name the original font first and the free one second. The free one needs the same letter widths, or lines break elsewhere. Name the original in `standsInFor` too; otherwise an installed original gets into the PDFs of the CLI.
