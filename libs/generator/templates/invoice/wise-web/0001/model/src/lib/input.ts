import { formatTemplateId, type TemplateId } from '@generator/shared';
import Big from 'big.js';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes, getCurrency } from './currency';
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
    description: textSchema
      .default('')
      .meta({ description: 'What is sold, such as "Consulting services (hourly)". Without it the cell stays empty.' }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit in the currency of the invoice, such as "12.50". It may have more decimals than the ' +
          'currency. Without it the price is 0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units or hours, such as "7.5". Without it the quantity is 0, which is printed.',
    }),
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
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". It decides the symbol and the number of decimals ' +
      'of the printed amounts.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the invoice is rounded and printed. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top right with its longer side at 40 mm: a PNG or JPEG file as a data URL, ' +
      '"data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not expressed in this JSON ' +
      'Schema: the Base64 has padding and no line breaks, the file is complete and of the type that the URL names, ' +
      'has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it no image is printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "INV-2026-0417". Also part of the title of the PDF. Without it only ' +
      'the label INVOICE NUMBER is printed.',
  }),
  purchaseOrder: textSchema.default('').meta({
    description:
      'Number of the buyer\'s purchase order, such as "PO-88231". Without it only the label PURCHASE ORDER is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the invoice is issued, as YYYY-MM-DD, such as "2026-12-27". The setting dateFormat decides how it is ' +
      'printed. Without it only the label DATE OF ISSUE is printed; today is never filled in.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day of payment, as YYYY-MM-DD, such as "2027-01-11". It is not compared with issueDate. Without it only ' +
      'the label DUE DATE is printed.',
  }),
  companyDetails: textSchema.default('').meta({
    description:
      'The seller, who issues the invoice: name, address and contact, with a line break (\\n) between the lines. ' +
      'Without it only the label FROM is printed.',
  }),
  billTo: textSchema.default('').meta({
    description:
      'The buyer, who pays the invoice: name and address, with a line break (\\n) between the lines. Without it only ' +
      'the label BILLED TO is printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is invoiced, one table row for each item, in this order. The amount of a row is calculated: unitCost times ' +
        'quantity. Without items only the header of the table is printed, and the subtotal is 0.',
    }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Amount, not percentage, taken off the subtotal before tax, such as "50". Written without a minus sign. Also ' +
        'checked, but not expressed in this JSON Schema: it is not larger than the subtotal rounded to the decimals of ' +
        'the currency, and has no more decimals than the currency. Without it, or with "0", the line DISCOUNT is not ' +
        'printed.',
    }),
  taxRate: decimalSchema(3).default('0').meta({
    description:
      'Tax in percent of the subtotal after the discount, such as "8.25" for 8.25 %. Without it "0 %" is printed.',
  }),
  shipping: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Cost of shipping, such as "24.90", added to the total and not taxed. Also checked, but not expressed in this ' +
        'JSON Schema: it has no more decimals than the currency. Without it a shipping cost of 0 is printed.',
    }),
  terms: textSchema.default('').meta({
    description:
      'Terms of payment or other notes, such as "Payment is due within 15 days.". Line breaks (\\n) are kept. Without ' +
      'it the label TERMS is not printed either.',
  }),
  bankDetails: textSchema.default('').meta({
    description:
      'Where to pay: bank, account holder and account number, with a line break (\\n) between the lines. Without it ' +
      'the label BANK ACCOUNT DETAILS is not printed either.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be calculated.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of [...findPrecisionProblems(input), ...findDiscountProblems(input)]) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Wise Web / 0001',
    description:
      'Input document of an invoice in the design of the Wise invoice generator on the web. Subtotal, tax and total are ' +
      'calculated, so they are not fields. Money, quantities and percentages are strings, so that they stay exact. ' +
      'Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs and line ' +
      'breaks, or broken Unicode (half of a surrogate pair), and the fields logo, discount and shipping have rules in ' +
      'their descriptions. Not reported: of a key that is written twice in one object, only the last value counts.',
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
