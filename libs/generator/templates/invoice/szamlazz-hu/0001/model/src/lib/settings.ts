import * as z from 'zod';

/** What the document is for. It decides the title and the sentence below the total. */
const kindSchema = z.enum(['invoice', 'proforma', 'credit-note', 'advance-invoice'], {
  error: 'Must be "invoice", "proforma", "credit-note" or "advance-invoice"',
});

/** How the currency is written behind the total. */
const currencySignSchema = z.enum(['symbol', 'code'], { error: 'Must be "symbol" or "code"' });

/** How wide the comment is. */
const commentWidthSchema = z.enum(['full', 'half'], { error: 'Must be "full" or "half"' });

/** The states of the design, which differ only in the bottom of the page. */
const designSchema = z.enum(['newest', 'earlier'], { error: 'Must be "newest" or "earlier"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "INVOICE", "proforma" prints "PROFORMA", "credit-note" ' +
        'prints "CREDIT NOTE" and "advance-invoice" prints "ADVANCE INVOICE". No kind changes a sign: like the ' +
        'original, a credit note has negative quantities.',
    }),
    electronic: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(false)
      .meta({
        description:
          'Whether the document is valid as a file. true prints "This is an electronic invoice." below the title, and ' +
          'an invoice without referenceNumber has the title "ELECTRONIC INVOICE". false prints below the total that ' +
          'the document is valid without signature and stamp. Also checked, but not expressed in this JSON Schema: ' +
          'only an invoice or a credit note can be electronic.',
      }),
    currencySign: currencySignSchema.default('symbol').meta({
      description:
        'How the currency is written behind the total: "symbol" as in "64 500 Ft", or "code" as in "64 500 HUF". A ' +
        'currency without a symbol here always has its code.',
    }),
    commentWidth: commentWidthSchema.default('full').meta({
      description: 'How wide the comment is: "full" as the page, or "half" of it. The originals have both.',
    }),
    design: designSchema.default('newest').meta({
      description:
        'How the bottom of the page looks. "newest" has a short line with serviceNote below it, and serviceLogo at the ' +
        'right. "earlier", as until 2023, has a larger block at the right: serviceLogo beside serviceName, ' +
        'serviceSlogan and serviceNote.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "proforma" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
