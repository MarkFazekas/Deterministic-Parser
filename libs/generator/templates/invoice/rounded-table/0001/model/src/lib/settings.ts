import * as z from 'zod';

/** What the document is for. A credit invoice prints its amounts with a minus sign. */
const invoiceKindSchema = z.enum(['invoice', 'credit-invoice'], { error: 'Must be "invoice" or "credit-invoice"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    invoiceKind: invoiceKindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the heading "Invoice". "credit-invoice" prints "Credit invoice", ' +
        'and every amount with a minus sign: a unitCost of "64" as €-64.00.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "invoiceKind": "credit-invoice" }' },
);

/** What the document is for. */
export type InvoiceKind = z.output<typeof invoiceKindSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
