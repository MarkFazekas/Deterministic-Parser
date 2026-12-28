import * as z from 'zod';

/**
 * How amounts are rounded:
 * - `per-line` rounds each line and the tax, and adds the rounded amounts.
 * - `at-end` calculates exactly and rounds each amount only for printing.
 */
const roundingSchema = z.enum(['per-line', 'at-end'], { error: 'Must be "per-line" or "at-end"' });

/** 27/12/2026, 2026-12-27 or 27 Dec 2026. The first is the original's; 12/27/2026 would be ambiguous beside it. */
const dateFormatSchema = z.enum(['DD/MM/YYYY', 'YYYY-MM-DD', 'DD MMM YYYY'], {
  error: 'Must be "DD/MM/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
});

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    rounding: roundingSchema.default('per-line').meta({
      description:
        'How amounts are rounded, always half away from zero. "per-line" rounds each line and the tax, then adds the ' +
        'rounded amounts. "at-end" rounds only for printing, so printed amounts can differ from the total by a cent.',
    }),
    dateFormat: dateFormatSchema.default('DD/MM/YYYY').meta({
      description:
        'How both dates are printed: "DD/MM/YYYY" as 27/12/2026, "YYYY-MM-DD" as 2026-12-27, "DD MMM YYYY" as ' +
        '27 Dec 2026. The dates in this document are always written as YYYY-MM-DD.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "rounding": "at-end" }' },
);

/** How amounts are rounded. */
export type Rounding = z.output<typeof roundingSchema>;

/** How dates are printed. */
export type DateFormat = z.output<typeof dateFormatSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
