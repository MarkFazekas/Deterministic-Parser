import * as z from 'zod';

/** What the document is for. A credit note prints its amounts with a minus sign, under labels of its own. */
const invoiceKindSchema = z.enum(['invoice', 'credit-note'], { error: 'Must be "invoice" or "credit-note"' });

/**
 * How amounts are rounded:
 * - `per-line` rounds each line, the discount and the tax, and adds the rounded amounts.
 * - `at-end` calculates exactly and rounds each amount only for printing.
 */
const roundingSchema = z.enum(['per-line', 'at-end'], { error: 'Must be "per-line" or "at-end"' });

/** 12/27/2026, 2026-12-27 or 27 Dec 2026. The first is the original's; 27/12/2026 would be ambiguous beside it. */
const dateFormatSchema = z.enum(['MM/DD/YYYY', 'YYYY-MM-DD', 'DD MMM YYYY'], {
  error: 'Must be "MM/DD/YYYY", "YYYY-MM-DD" or "DD MMM YYYY"',
});

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    invoiceKind: invoiceKindSchema.default('invoice').meta({
      description:
        'What the document is for. "invoice" prints the heading "Tax Invoice". "credit-note" prints "Credit note due ' +
        'to cancellation" and other labels, and every amount with the opposite sign: a unitCost of "50" as USD -50.00.',
    }),
    rounding: roundingSchema.default('per-line').meta({
      description:
        'How amounts are rounded, always half away from zero. "per-line" rounds each line, the discount and the tax, ' +
        'then adds the rounded amounts. "at-end" rounds only for printing, so printed amounts can differ from the ' +
        'total by a cent.',
    }),
    dateFormat: dateFormatSchema.default('MM/DD/YYYY').meta({
      description:
        'How both dates are printed: "MM/DD/YYYY" as 12/27/2026, "YYYY-MM-DD" as 2026-12-27, "DD MMM YYYY" as ' +
        '27 Dec 2026. The dates in this document are always written as YYYY-MM-DD.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "invoiceKind": "credit-note" }' },
);

/** What the document is for. */
export type InvoiceKind = z.output<typeof invoiceKindSchema>;

/** How amounts are rounded. */
export type Rounding = z.output<typeof roundingSchema>;

/** How dates are printed. */
export type DateFormat = z.output<typeof dateFormatSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
