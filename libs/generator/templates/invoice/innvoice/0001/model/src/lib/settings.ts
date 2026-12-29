import * as z from 'zod';

/** What the document is for. It decides the title and which fields the document has. */
const kindSchema = z.enum(['invoice', 'proforma'], { error: 'Must be "invoice" or "proforma"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "ELECTRONIC INVOICE", as all invoices of this design have ' +
        'it. "proforma" prints "PROFORMA INVOICE", has no date of supply, and repeats its number below the total.',
    }),
    paid: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(false)
      .meta({
        description:
          'Whether the invoice is already paid. true prints "PAID!" as the last line below the total. No amount ' +
          'changes. Also checked, but not expressed in this JSON Schema: only an invoice can be paid.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "proforma" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
