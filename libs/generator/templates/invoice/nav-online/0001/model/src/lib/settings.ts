import * as z from 'zod';

/** What the document is for. It decides the title. */
const kindSchema = z.enum(['invoice', 'credit-note'], { error: 'Must be "invoice" or "credit-note"' });

/** The states of the design, which differ only in the numbers of the seller. */
const designSchema = z.enum(['newest', 'earlier'], { error: 'Must be "newest" or "earlier"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "INVOICE", and "credit-note", which takes back a whole ' +
        'invoice, prints "CANCELLATION INVOICE". No kind changes a sign: like the original, a credit note has negative ' +
        'quantities.',
    }),
    electronic: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(false)
      .meta({
        description:
          'Whether the invoice is valid as a file. true prints the title "e-INVOICE". Also checked, but not expressed in ' +
          'this JSON Schema: a credit note is not electronic, because the originals have none.',
      }),
    design: designSchema.default('newest').meta({
      description:
        'How the numbers of the seller are arranged. "newest" gives the registration number a row of its own, with ' +
        'the community VAT number beside it. "earlier", as until March 2024, prints the registration number at the right of ' +
        'the tax number and has no community VAT number.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "credit-note" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
