import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'terms-and-notes', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What was sold, such as "Watercolour Basics, live online class", printed below "ITEM NAME". A long name ' +
        'continues on the next line; line breaks (\\n) are kept. Without it the cell stays empty.',
    }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit, in the currency of the receipt, such as "12.50", printed below "PRICE". It may have more ' +
          'decimals than the currency; all are printed. Without it the price is 0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1", printed below "QTY". Without it the quantity is 0, which is printed.',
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
      'ISO 4217 code of the currency of every amount, such as "USD". It decides the sign and the number of decimals of ' +
      'the printed amounts, such as "$64.00"; a currency without a sign here has its code there, such as "CHF 64.00". ' +
      'The code is also printed in "Total (USD)" and "Amount Paid (USD)".',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the receipt is printed. A setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a square 96 points wide, which it fills as far as its ' +
      'proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the square stays empty.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Art School", printed in larger letters at the top right. Without it ' +
      'the line is not printed.',
  }),
  sellerPhone: textSchema.default('').meta({
    description:
      'Phone number of the seller, such as "(555) 010-0142", printed below the name. Its form is not checked. Without ' +
      'it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City, EX ' +
      '00000\\nSampleland". Without it nothing is printed.',
  }),
  sellerWebsite: textSchema.default('').meta({
    description:
      'Website of the seller, such as "https://brightwater.example.com", printed below the address as text, not as a ' +
      'link. Its form is not checked. Without it the line is not printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Casey Example", printed first below "Billed to". Without it the line is not ' +
      'printed; without customerPhone, customerEmail and customerAddress too, the label is not printed either.',
  }),
  customerPhone: textSchema.default('').meta({
    description:
      'Phone number of the buyer, such as "(555) 010-0177", printed below the name. Its form is not checked. Without ' +
      'it the line is not printed.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'Email address of the buyer, such as "casey@example.com". Its form is not checked. Without it the line is not ' +
      'printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the buyer below the email address, with a line break (\\n) between the lines. The originals print ' +
      'only the country, such as "Sampleland". Without it nothing is printed.',
  }),
  receiptNumber: textSchema.default('').meta({
    description:
      'Number that identifies the receipt, such as "RCT-20417", printed below "Receipt No". Also part of the title of ' +
      'the PDF. Without it the label is not printed either.',
  }),
  paidDate: dateSchema.optional().meta({
    description:
      'Day of the payment, as YYYY-MM-DD. "2027-03-09" is printed as "March 9, 2027" below "Date Paid". Without it the ' +
      'label is not printed either; today is never filled in.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What was sold, one table row for each item, in this order. The subtotal of a row is calculated: unitCost times ' +
        'quantity, rounded to the decimals of the currency, half away from zero. Without items only the header of the ' +
        'table is printed, and the amounts are 0.',
    }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Discount on the whole receipt as an amount, such as "10", printed as "-$10.00". Written without a minus sign. ' +
        'Also checked, but not expressed in this JSON Schema: it is not larger than the sum of the items, and has no ' +
        'more decimals than the currency. Without it, or with "0", the line is not printed.',
    }),
  terms: textSchema.default('').meta({
    description:
      'Terms and notes, such as "Classes can be moved until the day before.", printed below the amounts under "Terms & ' +
      'Notes"; line breaks (\\n) are kept. Without it the label is not printed either.',
  }),
});

/** The input document of this template version. */
export const receiptInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be compared.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findDiscountProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Terms and Notes / 0001',
    description:
      'Input document of a receipt that a seller of online courses sends after a payment, as of 2026, printed on a ' +
      'page of 22 by 30 cm. Its last heading is "Terms & Notes". Everything that identifies the seller is a field. ' +
      'Subtotals and total are calculated, so they are not fields. Money and quantities are strings, so that they stay ' +
      'exact. Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs ' +
      'and line breaks, or broken Unicode (half of a surrogate pair), and the fields logo and discount have rules in ' +
      'their descriptions. Those of discount are checked only once all other fields are valid. Not reported: of a key ' +
      'that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type ReceiptInput = z.output<typeof receiptInputSchema>;

/** Finds a discount that the currency cannot express, or that is larger than the sum of the items. */
export function findDiscountProblems(input: ReceiptInput): FieldProblem[] {
  const { currency, discount } = input;
  const decimals = currencyDecimals[currency];
  const { subtotal } = calculateAmounts(input);
  const checks = [
    {
      isWrong: countDecimals(discount) > decimals,
      message: `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    },
    {
      isWrong: subtotal.lt(discount),
      message: `Must not be larger than the sum of the items, which is ${subtotal.toFixed(decimals)}`,
    },
  ];
  return checks.filter(({ isWrong }) => isWrong).map(({ message }) => ({ path: ['discount'], message }));
}
