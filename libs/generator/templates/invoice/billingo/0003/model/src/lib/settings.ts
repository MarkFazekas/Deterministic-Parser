import * as z from 'zod';

/** What the document is for. It decides the title and the label of the issue date. */
const kindSchema = z.enum(['invoice', 'proforma'], { error: 'Must be "invoice" or "proforma"' });

const booleanError = { error: 'Must be true or false, without quotes' };

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "ELECTRONIC INVOICE", as all invoices of this design ' +
        'have it, and "proforma" prints "PROFORMA".',
    }),
    paid: z.boolean(booleanError).default(false).meta({
      description:
        'Whether the document is paid. true prints the slanted red stamp "PAID" below the comment. No amount changes.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "proforma" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
