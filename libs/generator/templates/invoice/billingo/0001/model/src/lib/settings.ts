import * as z from 'zod';

/** What the document is for. It decides the title, the label of the issue date and what referenceNumber means. */
const kindSchema = z.enum(['invoice', 'proforma', 'corrective-invoice'], {
  error: 'Must be "invoice", "proforma" or "corrective-invoice"',
});

/** The states of the design, which differ only in the tax number of the buyer. */
const designSchema = z.enum(['newest', 'earlier'], { error: 'Must be "newest" or "earlier"' });

const booleanError = { error: 'Must be true or false, without quotes' };

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "Invoice", "proforma" prints "Proforma" and ' +
        '"corrective-invoice" prints "Corrective invoice". No kind changes a sign: like the original, a corrective ' +
        'invoice takes back the wrong items with negative quantities and lists the right ones after them.',
    }),
    electronic: z
      .boolean(booleanError)
      .default(false)
      .meta({
        description:
          'Whether the document is valid as a file. true prints the title "Electronic invoice" or "Electronic ' +
          'corrective invoice". Also checked, but not expressed in this JSON Schema: a proforma cannot be electronic.',
      }),
    paid: z.boolean(booleanError).default(false).meta({
      description:
        'Whether the document is paid. true prints the slanted red stamp "PAID" below the comment. No amount changes.',
    }),
    design: designSchema.default('newest').meta({
      description:
        'How the tax number of the buyer looks. "newest" prints it in grey after "VAT ID:", like that of the seller. ' +
        '"earlier", as until April 2025, prints only the number, in black as the last line of the address.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "proforma" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
