import * as z from 'zod';

/** What the document is for. It decides the title. */
const kindSchema = z.enum(['invoice', 'advance-invoice'], { error: 'Must be "invoice" or "advance-invoice"' });

/** How the amounts of an item are rounded in forints. */
const roundingSchema = z.enum(['whole', 'two-decimals'], { error: 'Must be "whole" or "two-decimals"' });

/** The states of the design, which differ in the tax number of the buyer and in the font. */
const designSchema = z.enum(['newest', 'earlier', 'serif'], { error: 'Must be "newest", "earlier" or "serif"' });

const booleanError = { error: 'Must be true or false, without quotes' };

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the title "INVOICE", and "advance-invoice" prints "ADVANCE ' +
        'INVOICE". The invoice after an advance invoice takes the advance off with an item of its own, which has a ' +
        'negative unitCost.',
    }),
    electronic: z
      .boolean(booleanError)
      .default(false)
      .meta({
        description:
          'Whether the document is valid as a file. true prints the title "ELECTRONIC INVOICE" or "ELECTRONIC ADVANCE ' +
          'INVOICE".',
      }),
    paid: z.boolean(booleanError).default(false).meta({
      description:
        'Whether the document is paid. true prints the slanted red stamp "PAID" below the comment. No amount changes.',
    }),
    rounding: roundingSchema.default('whole').meta({
      description:
        'How the net amount and the value added tax of an item are rounded in forints: "whole" to whole forints, as in ' +
        '"9 451 Ft", or "two-decimals", as in "9 450,6 Ft". The totals are whole in both. The originals have both. ' +
        'Other currencies always have the decimals that ISO 4217 gives them.',
    }),
    design: designSchema.default('newest').meta({
      description:
        'How the document looks. "newest" has letters without serifs, and prints the tax number of the buyer in grey ' +
        'after "VAT ID:". "earlier", as until April 2025, prints only the number, in black as the last line of the ' +
        'address. "serif" does so too and has letters with serifs, as some sellers chose in 2020 and 2021.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "kind": "advance-invoice" }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
