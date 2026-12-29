import * as z from 'zod';

/** What the document is for. It decides the title, the fields below "Bank account:" and the place for a signature. */
const kindSchema = z.enum(['invoice', 'credit-note'], { error: 'Must be "invoice" or "credit-note"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "Invoice", "Warranty card and receipt" and the bank ' +
        'account. "credit-note" prints the title "Credit note", the invoice that it corrects instead of the bank ' +
        'account, and a line for the signature of the customer. No kind changes the sign of a price: like the ' +
        'original, a credit note has negative prices, and their total cannot be positive. Only its VAT summary prints without the minus.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "credit-note" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
