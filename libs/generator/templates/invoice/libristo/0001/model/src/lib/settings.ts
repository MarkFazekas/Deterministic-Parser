import * as z from 'zod';

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: z
      .enum(['invoice', 'order'], { error: 'Must be "invoice" or "order"' })
      .default('invoice')
      .meta({
        description:
          'What the document is. "invoice" is a paid invoice: it prints the invoice number as its title, the order ' +
          'number below it, the VAT summary, and that the whole total was paid in advance. "order" confirms an order ' +
          'before the invoice: it prints the order number as its title and ends with the total.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "order" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new document. */
export const defaultSettings = settingsSchema.parse({});
