import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'linkedin', version: '0001' };

const decimalsRule = 'Also checked, but not expressed in this JSON Schema: it has no more decimals than the currency.';
const cellRule = 'Without it the label is not printed either, and its place stays empty.';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What was sold, such as "Premium Plan". A line break (\\n) starts a new paragraph; the original has the period ' +
        'there, as in "Premium Plan\\nFrom March 9, 2027 to April 9, 2027". Without it the cell stays empty.',
    }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit without tax, such as "64", printed below "Rate" as "EUR64.00". It may have more decimals ' +
          'than the currency; all are printed. Without it the price is 0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "EUR", printed right before each number, as in ' +
      '"EUR64.00". It decides the number of decimals of the amounts.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the issuer, printed at the top left of every page in a square 30 points wide, which it fills as far as ' +
      'its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the square stays empty.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Legal name of the issuer, such as "Brightwater Networks Ltd.", printed at the top of every page as in "Tax ' +
      'Invoice from Brightwater Networks Ltd.", and in bold at the bottom. Also part of the title of the PDF. Without ' +
      'it the heading is only "Tax Invoice".',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the issuer in one line, such as "14 Example Street, Sample City, Sampleland", printed after the name ' +
      'at the bottom of every page. Without it nothing is printed there.',
  }),
  sellerTaxId: textSchema.default('').meta({
    description:
      'VAT number of the issuer, such as "EX000000014", printed as "VAT: EX000000014" at the bottom of every page. ' +
      'Without it the line is not printed.',
  }),
  effectiveDate: dateSchema.optional().meta({
    description:
      'First day of the period that is paid, as YYYY-MM-DD. "2027-03-09" is printed as "3/9/2027" below "Effective ' +
      `Date". ${cellRule} Today is never filled in.`,
  }),
  transactionId: textSchema.default('').meta({
    description: `Number of the payment, such as "P0000020417", printed below "Transaction ID". ${cellRule}`,
  }),
  invoiceNumber: textSchema.default('').meta({
    description: `Number that identifies the invoice, such as "700000020417", printed below "Invoice Number". ${cellRule}`,
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'Email address of the buyer, such as "casey@example.com", printed below "Purchaser Email". One wider than the ' +
      `column continues on the next line. Its form is not checked. ${cellRule}`,
  }),
  transactionDate: dateSchema.optional().meta({
    description:
      'Day of the payment, as YYYY-MM-DD. "2027-03-09" is printed as "3/9/2027" below "Transaction Date". ' +
      `${cellRule} Today is never filled in.`,
  }),
  billingFrequency: textSchema.default('').meta({
    description: `How often the buyer pays, such as "Monthly", printed below "Billing Frequency". ${cellRule}`,
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'Card or other way of the payment, such as "VISA ****0000", printed below "Payment Method". Only the last digits ' +
      `of a card belong here. ${cellRule}`,
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Casey Example", printed first below "Billed To". Without it the line is not ' +
      'printed; without customerLocation too, the label is not printed either.',
  }),
  customerLocation: textSchema.default('').meta({
    description:
      'Postal code and country of the buyer, such as "00200, Exampleland", printed below the name with a gap. Without ' +
      'it the line is not printed.',
  }),
  customerTaxId: textSchema.default('').meta({
    description: `VAT number of the buyer, such as "EX000000200", printed as "VAT: EX000000200" below "Customer Tax ID". ${cellRule}`,
  }),
  customerDetails: textSchema.default('').meta({
    description:
      'What the buyer wants on the invoice, usually the company with its address and tax number, such as "Northfield ' +
      'Test Industries Inc. 200 Sample Avenue 00200 Test Springs", printed in a box with round corners. Long lines ' +
      'continue on the next one; line breaks (\\n) are kept. Without it the box is not printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What was sold, one table row for each item, in this order and numbered from 1. The price of a row is ' +
        'calculated: unitCost times quantity, rounded to the decimals of the currency, half away from zero. Without ' +
        'items only the header of the table is printed, and the amounts are 0.',
    }),
  discountDescription: textSchema.default('').meta({
    description:
      'Name of the discount, such as "Promotion (20% off for 3 months)", printed as the last row of the table, with the ' +
      'next number. A percentage in it is not compared with the amount. Not printed without a discount.',
  }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Amount, not percentage, taken off the items before tax, such as "12.80", printed as "-EUR12.80" in the last ' +
        'row of the table. Written without a minus sign. Also checked, but not expressed in this JSON Schema: it is ' +
        'not larger than the sum of the items, and has no more decimals than the currency. Without it, or with "0", ' +
        'the row is not printed.',
    }),
  taxRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'VAT in percent of the subtotal, such as "20", printed as in "VAT : 20%". The tax is rounded to the decimals ' +
        'of the currency, half away from zero. Without it the rate is 0, which is printed. With 0, a note about the ' +
        'reverse charge follows on the last page.',
    }),
  renewalPrice: decimalSchema(12)
    .optional()
    .meta({
      description:
        'What each later month costs without tax, such as "64", printed on the last page as in "You‘ll pay EUR64.00 ' +
        `(plus applicable taxes) each month until you cancel." ${decimalsRule} Without it that paragraph, which also ` +
        'tells how to cancel, is not printed.',
    }),
  offerEndDate: dateSchema.optional().meta({
    description:
      'Last day of the discount, as YYYY-MM-DD. With "2027-06-09" the paragraph about the renewal starts with "When ' +
      'your offer ends on June 9, 2027 you‘ll pay". Not printed without renewalPrice.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be compared.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of [...findDecimalProblems(input), ...findDiscountProblems(input)]) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / LinkedIn / 0001',
    description:
      'Input document of the tax invoice that LinkedIn makes for a paid subscription, as of 2026, printed on US ' +
      'Letter. Everything that identifies the issuer is a field. The invoice is paid, so its amount and payment are the ' +
      'total, and its balance is 0. Subtotal, tax and total are calculated, so they are not fields. Money, quantities ' +
      'and percentages are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no ' +
      'text contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), ' +
      'and the fields logo, discount and renewalPrice have rules in their descriptions. Those of the last two are ' +
      'checked only once all other fields are valid. Not reported: of a key that is written twice in one object, only ' +
      'the last value counts.',
  });

/** A validated input document, with a default for each text, price and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the amounts that the currency cannot express. */
export function findDecimalProblems({ currency, discount, renewalPrice = '0' }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return Object.entries({ discount, renewalPrice })
    .filter(([, amount]) => countDecimals(amount) > decimals)
    .map(([field]) => ({ path: [field], message }));
}

/** Finds a discount that is larger than the sum of the items. */
export function findDiscountProblems(input: InvoiceInput): FieldProblem[] {
  const { sum } = calculateAmounts(input);
  const message = `Must not be larger than the sum of the items, which is ${sum.toFixed(currencyDecimals[input.currency])}`;
  return sum.lt(input.discount) ? [{ path: ['discount'], message }] : [];
}
