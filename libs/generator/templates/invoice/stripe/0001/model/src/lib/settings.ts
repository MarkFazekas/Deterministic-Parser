import * as z from 'zod';

/**
 * How amounts are rounded:
 * - `per-line` rounds each line and the tax, and adds the rounded amounts.
 * - `at-end` calculates exactly and rounds each amount only for printing.
 */
const roundingSchema = z.enum(['per-line', 'at-end'], { error: 'Must be "per-line" or "at-end"' });

const switchSchema = z.boolean({ error: 'Must be true or false, without quotes' });

/** The settings of this template version; one that is left out starts as in the newest original. */
export const settingsSchema = z.strictObject(
  {
    rounding: roundingSchema.default('per-line').meta({
      description:
        'How amounts are rounded, always half away from zero. "per-line" rounds each line and the tax, then adds the ' +
        'rounded amounts. "at-end" rounds only for printing, so printed amounts can differ from the total by a cent.',
    }),
    payOnline: switchSchema.default(true).meta({
      description:
        'Whether "Pay online" is printed below the amount due, blue and underlined. The PDF does not open an address.',
    }),
    footerReference: switchSchema.default(true).meta({
      description:
        'Whether the number, the amount due and the due date are repeated at the bottom left of every page, beside the ' +
        'page number. Stripe left this line out for some time.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "payOnline": false }' },
);

/** How amounts are rounded. */
export type Rounding = z.output<typeof roundingSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
