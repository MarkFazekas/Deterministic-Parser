import * as z from 'zod';

/**
 * How amounts are rounded:
 * - `per-line` rounds each line and the tax, and adds the rounded amounts.
 * - `at-end` calculates exactly and rounds each amount only for printing.
 */
const roundingSchema = z.enum(['per-line', 'at-end'], { error: 'Must be "per-line" or "at-end"' });

/** What the document is for. */
const kindSchema = z.enum(['invoice', 'receipt'], { error: 'Must be "invoice" or "receipt"' });

/** How the payment to the bank account is explained. */
const bankInstructionsSchema = z.enum(['bank-transfer', 'ach'], { error: 'Must be "bank-transfer" or "ach"' });

/** Where the invoice says that the buyer pays the tax. */
const reverseChargeNoteSchema = z.enum(['items', 'totals'], { error: 'Must be "items" or "totals"' });

const switchSchema = z.boolean({ error: 'Must be true or false, without quotes' });

/** The settings of every version of the template; one that is left out starts as in most originals. */
export const settingsSchema = z.strictObject(
  {
    kind: kindSchema.default('invoice').meta({
      description:
        '"invoice" asks for a payment: it prints the issue date, the due date and "Pay online". "receipt" confirms one: ' +
        'it prints the fields receiptNumber, paidDate, paymentMethod and closingNote instead.',
    }),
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
    pricesExcludeTax: switchSchema.default(false).meta({
      description: 'Whether "(excl. tax)" is printed below the headings Unit price and Amount.',
    }),
    reverseChargeNote: reverseChargeNoteSchema.default('items').meta({
      description:
        'Where an invoice with reverseCharge says so: "items" prints 0% beside each item and a note at the end, ' +
        '"totals" prints the same sentence as a line of the totals.',
    }),
    bankInstructions: bankInstructionsSchema.default('bank-transfer').meta({
      description:
        'How the invoice explains the payment to the bank account, if it has one. "bank-transfer" names the amount and ' +
        'the reference and speaks of two business days. "ach" is for the USA: it speaks of ACH and five business days, ' +
        'without amount and reference.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "payOnline": false }' },
);

/** What the document is for. */
export type Kind = z.output<typeof kindSchema>;

/** How amounts are rounded. */
export type Rounding = z.output<typeof roundingSchema>;

/** How the payment to the bank account is explained. */
export type BankInstructions = z.output<typeof bankInstructionsSchema>;

/** Where the invoice says that the buyer pays the tax. */
export type ReverseChargeNote = z.output<typeof reverseChargeNoteSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
