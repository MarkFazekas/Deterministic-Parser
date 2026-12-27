import { currencyCodes, formatTemplateId, getCurrency, type TemplateId } from '@generator/shared';
import Big from 'big.js';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { findLogoProblem, logoPrefix } from './logo';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'wise-web', version: '0001' };

/** A decimal number in a string. The length limits keep every line amount within the width of the page. */
function decimalSchema(maxIntegerDigits: number): z.ZodString {
  return z
    .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
    .regex(/^(?:0|[1-9]\d*)(?:\.\d+)?$/, {
      error: 'Must be a number such as 1249.50, without sign or thousands separator',
      abort: true,
    })
    .regex(new RegExp(String.raw`^\d{1,${String(maxIntegerDigits)}}(?:\.\d{1,6})?$`), {
      error: `Must have at most ${String(maxIntegerDigits)} digits before the point and 6 after it`,
    });
}

/** HTML cannot carry control characters other than tabs and line breaks, nor half surrogate pairs. */
const forbiddenCharacter = /(?![\t\n\r])[\p{Cc}\p{Cs}]/u;

/** Free text. The search for one bad character needs no stack, unlike a pattern that repeats over a long text. */
const textSchema = z.string({ error: 'Must be text in quotes' }).refine((text) => !forbiddenCharacter.test(text), {
  error: 'Must not contain control characters or broken Unicode',
});

const dateSchema = z.iso.date({ error: 'Must be an existing date in the form "2026-12-27"' });

/** Like the original, an unfinished item counts a missing number as zero. */
const itemSchema = z.strictObject(
  {
    description: textSchema.default(''),
    unitCost: decimalSchema(12).default('0'),
    quantity: decimalSchema(9).default('0'),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

const logoFormatError =
  'Must be a PNG or JPEG image that starts with "data:image/png;base64," or "data:image/jpeg;base64,"';

/** An image as a data URL, so that one file holds the whole invoice. */
export const logoSchema = z
  .string({ error: logoFormatError })
  .regex(logoPrefix, { error: logoFormatError, abort: true })
  .superRefine((dataUrl, context) => {
    const message = findLogoProblem(dataUrl);
    if (message === undefined) {
      return;
    }
    context.addIssue({ code: 'custom', message });
  });

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z.literal(formatTemplateId(templateId)),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "USD"' }),
  settings: settingsSchema.prefault({}),
  logo: logoSchema.optional(),
  invoiceNumber: textSchema.default(''),
  purchaseOrder: textSchema.default(''),
  issueDate: dateSchema.optional(),
  dueDate: dateSchema.optional(),
  companyDetails: textSchema.default(''),
  billTo: textSchema.default(''),
  items: z.array(itemSchema, { error: 'Must be a list of items in square brackets' }).default([]),
  discount: decimalSchema(12).default('0'),
  taxRate: decimalSchema(3).default('0'),
  shipping: decimalSchema(12).default('0'),
  terms: textSchema.default(''),
  bankDetails: textSchema.default(''),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema.superRefine((input, context) => {
  // Zod gets here even with a wrong number, which cannot be calculated.
  if (context.issues.length > 0) {
    return;
  }
  for (const { path, message } of [...findPrecisionProblems(input), ...findDiscountProblems(input)]) {
    context.addIssue({ code: 'custom', path: [...path], message });
  }
});

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** One reason why an input document is not valid. */
export interface InvoiceProblem {
  /** The keys and list positions that lead to the field. */
  readonly path: readonly PropertyKey[];
  readonly message: string;
}

/** Finds the amounts with more decimals than the currency has. */
export function findPrecisionProblems(input: InvoiceInput): InvoiceProblem[] {
  const { decimals } = getCurrency(input.currency);
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${input.currency}`;
  return (['discount', 'shipping'] as const)
    .filter((field) => countDecimals(input[field]) > decimals)
    .map((field) => ({ path: [field], message }));
}

/** Compares the discount with the subtotal as it is printed. */
export function findDiscountProblems(input: InvoiceInput): InvoiceProblem[] {
  const { decimals } = getCurrency(input.currency);
  const { discount, subtotal } = calculateAmounts(input);
  const printedSubtotal = subtotal.round(decimals, Big.roundHalfUp);
  const message = `Must not be larger than the subtotal, which is ${printedSubtotal.toFixed(decimals)}`;
  return discount.gt(printedSubtotal) ? [{ path: ['discount'], message }] : [];
}

/** Trailing zeros do not count. */
function countDecimals(value: string): number {
  return new Big(value).toFixed().split('.', 2)[1]?.length ?? 0;
}
