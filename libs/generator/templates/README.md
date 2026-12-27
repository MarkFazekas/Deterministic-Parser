# Templates

Each template version has two Nx projects in `<document type>/<name>/<version>`: the `model`, which the CLI uses too, and the `page`, its form in the UI. It shares nothing with the others; see [ADR 0002](../../../docs/adr/0002-each-template-owns-its-whole-stack.md). [`invoice/wise-web/0001`](invoice/wise-web/0001) is the example to follow.

## Parts of a model

| File in `src`         | Content                                                                                             |
| --------------------- | --------------------------------------------------------------------------------------------------- |
| `lib/input.ts`        | The input schema (Zod): fields, limits, error messages and descriptions                             |
| `lib/settings.ts`     | The settings, each with the original's way as its default                                           |
| `lib/logo.ts`         | Checks an embedded image: real file type, size and dimensions                                       |
| `lib/calculation.ts`  | Exact decimal arithmetic with Big.js; it rounds only where the specification says so                |
| `lib/currency.ts`     | The currencies that the original offers, with its symbols                                           |
| `lib/format.ts`       | Numbers, money and dates as the original or the settings want them                                  |
| `lib/presentation.ts` | Calculates and formats: turns the input into the finished values of the body                        |
| `lib/review.ts`       | For the page: the amounts and all problems of an unfinished document, although a field is wrong     |
| `body.liquid`         | The content of `<body>` in [Liquid](https://liquidjs.com). It only places values, repeats and hides |
| `styles.css`          | The design, measured from the original                                                              |
| `fonts/`              | Free fonts as WOFF2, with their licence and origin                                                  |
| `lib/template.ts`     | Puts the parts together as a `Template`, the contract in [`shared`](../shared/src/lib/template.ts)  |

The core does the rest: it finds the template by the `template` field of the document, validates, inlines the CSS and fonts, and escapes every value.

## Parts of a page

The page is an Angular component with its own fields, built with [signal forms](https://angular.dev/guide/forms/signals/overview) and Angular Material.

- It keeps the fields as typed and turns them into an input document without the empty ones (`lib/invoice-data.ts`).
- It does not calculate, format or check anything itself: amounts, printed dates and messages come from the model.
- An important field that is empty gets a warning, never an error.
- It implements [`TemplatePage`](../shared/src/lib/template-page.ts), through which the shell prints, saves and loads: the errors, the input document, and filling in the form from one.
- What a loaded document leaves out stays empty in the form, also a date. Saving it again must give a document that prints the same.
- Its `index.ts` exports the page, the template and the labels of all fields (`lib/labels.ts`), which the shell needs before the page is open. The form takes its labels from there too, so that a message names a field as the user sees it. A test of the shell fails when a field of the input schema has no label.
- It has one `h1`, and its component prefix is `gen`.

## Add a template version

1. Copy the project files of an existing model and change the name and the `template:` tag in `project.json`.
2. Add its import path to `tsconfig.base.json`, and the template to the list in [`templates.ts`](../core/src/lib/templates.ts).
3. Add at least one [sample pair](../../../README.md#sample-pairs) in `samples` next to `model`.
4. Test calculation, formats and validation in the model, and the filled document in the core.
5. For the UI, copy a `page` in the same way and add it to [`template-pages.ts`](../../../apps/generator-ui/src/app/template-pages.ts). Test it in the browser, in a folder of [`generator-ui-e2e`](../../../apps/generator-ui-e2e/src/invoice-wise-web-0001).

## Pages

A document has no length limit, so a template must break well anywhere. [`styles.css`](invoice/wise-web/0001/model/src/styles.css) of Wise Web shows how, with print CSS only:

- `break-inside: avoid` on table rows and on the totals. A block that is taller than a page is still split. Chromium repeats the `thead` by itself.
- A block beside a longer one, such as the totals beside the terms, needs `align-items: start`. Stretched, it would be as long as its neighbour and could not stay together.
- `box-decoration-break: clone` repeats the padding of a filled block on each page.
- No `position: relative` on a block with text. Chromium paints it after everything else, and the text of the PDF follows the order of painting.
- `print-color-adjust: exact` on the body, because browsers print no fills by default.

## Rules that are easy to miss

- Lint bans `Number`, `Intl`, `Date` and similar, because the output must not depend on the machine.
- A model also runs in the browser, so it cannot use Node APIs.
- The body has no script and the CSS no web address. A value never goes into a style or a URL, except an image that the input schema has checked.
- Take the decimals of a currency from [`currency.ts`](../shared/src/lib/currency.ts) in `shared`. Which currencies a template offers, their symbols and where these go is up to the template.
- A value missing from the presentation and an unknown filter are errors. An empty string is true in Liquid: compare with `blank`.
- Describe the document and every field with `.meta()`, for a reader who has never seen the template: meaning, format, an example, and what is printed without it. The CLI prints this as JSON Schema, which leaves out every `refine` and `superRefine` without a warning, so state such a rule in the description of its field.
- Reject a field that the template does not print yet. Ignoring it would hide a mistake.
- Name the original font first and the free one second. The free one needs the same letter widths, or lines break elsewhere. Name the original in `standsInFor` too; otherwise an installed original gets into the PDFs of the CLI.
