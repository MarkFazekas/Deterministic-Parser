import * as z from 'zod';

/**
 * How amounts are rounded:
 * - `match-wise` calculates like `at-end` and prints like the original, with unrounded line amounts.
 * - `per-line` rounds each line and the tax, and adds the rounded amounts.
 * - `at-end` calculates exactly and rounds each amount only for printing.
 */
const roundingSchema = z.enum(['match-wise', 'per-line', 'at-end'], {
  error: 'Must be "match-wise", "per-line" or "at-end"',
});

/** 27/12/2026, 2026-12-27 or 27 Dec 2026. The first is the original's; 12/27/2026 would be ambiguous beside it. */
const dateFormatSchema = z.enum(['DD/MM/YYYY', 'YYYY-MM-DD', 'DD MMM YYYY'], {
  error: 'Must be "DD/MM/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
});

/** The settings of this template version; one that is left out starts as in the original. */
export const settingsSchema = z.strictObject(
  {
    rounding: roundingSchema.default('match-wise'),
    dateFormat: dateFormatSchema.default('DD/MM/YYYY'),
  },
  { error: 'Must be settings in curly brackets, such as { "rounding": "per-line" }' },
);

/** How amounts are rounded and printed. */
export type Rounding = z.output<typeof roundingSchema>;

/** How dates are printed. */
export type DateFormat = z.output<typeof dateFormatSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
