import * as z from 'zod';

/**
 * How amounts are rounded:
 * - `per-line` rounds each line and adds the rounded amounts.
 * - `at-end` adds exact amounts and rounds the sum. The payments are taken off the rounded sum in both cases.
 */
const roundingSchema = z.enum(['per-line', 'at-end'], { error: 'Must be "per-line" or "at-end"' });

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    rounding: roundingSchema.default('per-line').meta({
      description:
        'How amounts are rounded, always half away from zero. "per-line" rounds each line, then adds the rounded ' +
        'amounts. "at-end" adds the exact amounts and rounds the sum, so the printed lines can differ from it by a cent.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "rounding": "at-end" }' },
);

/** How amounts are rounded. */
export type Rounding = z.output<typeof roundingSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
