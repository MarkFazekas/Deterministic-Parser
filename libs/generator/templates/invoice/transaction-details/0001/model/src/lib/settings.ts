import * as z from 'zod';

const designSchema = z.enum(['newest', 'earlier'], { error: 'Must be "newest" or "earlier"' });

const pageNameSchema = z.enum(['Transaction details', 'Invoice'], {
  error: 'Must be "Transaction details" or "Invoice"',
});

const purchaseTotalSchema = z.enum(['negative', 'plain', 'hidden'], {
  error: 'Must be "negative", "plain" or "hidden"',
});

/** The settings of this template version; one that is left out starts as in most originals. */
export const settingsSchema = z.strictObject(
  {
    design: designSchema.default('newest').meta({
      description:
        'State of the design. "earlier" is how the page looked until summer 2026: the same, but with the text above ' +
        'the title, the headings, the tables, trackingNote, agreementNote and helpNote in Arial.',
    }),
    pageName: pageNameSchema.default('Transaction details').meta({
      description:
        'Small text above the title. The original prints "Invoice" when the payment answers an invoice that the ' +
        'receiver sent through the provider.',
    }),
    purchaseTotal: purchaseTotalSchema.default('negative').meta({
      description:
        'How the sum of the items is printed again among the amounts. "negative" prints it as money that was paid, ' +
        'such as "-$1 249,50 USD". Some originals print it without a minus and without a space between the thousands, ' +
        'as "plain" does: "$1249,50 USD". "hidden" leaves the row out, as in the original of a repeated payment. ' +
        'The sum below the items is always printed.',
    }),
    showZeroRows: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(true)
      .meta({
        description:
          'Whether Sales Tax, Shipping Amount, Handling Amount and Insurance Amount are printed although they are 0. If ' +
          'false, only those that are not 0 are printed. Without items they are never printed as 0.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "showZeroRows": false }' },
);

/** The state of the design. */
export type Design = z.output<typeof designSchema>;

/** The small text above the title. */
export type PageName = z.output<typeof pageNameSchema>;

/** The texts to choose from. */
export const pageNames: readonly PageName[] = pageNameSchema.options;

/** How the sum of the items is printed among the amounts. */
export type PurchaseTotal = z.output<typeof purchaseTotalSchema>;

/** The settings of a new document. */
export const defaultSettings = settingsSchema.parse({});
