import * as z from 'zod';

/** What the document is for. It decides the title and the number of copies. */
const kindSchema = z.enum(['invoice', 'proforma'], { error: 'Must be "invoice" or "proforma"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "Invoice" and the whole document twice: the original, ' +
        'and then a copy that says so below its title. "proforma" prints the title "Proforma", once.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "proforma" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
