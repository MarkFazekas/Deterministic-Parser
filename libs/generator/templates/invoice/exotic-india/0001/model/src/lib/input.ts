import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'exotic-india', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold. The first line is printed in bold and usually starts with the number of the product, such as ' +
        '"TST100: Garden Lantern"; every further line (\\n), such as the material, is printed small below it. ' +
        'Without it the space of the first line stays empty.',
    }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit, in the currency of the invoice, such as "12.50". It is not printed, only the amount of the ' +
          'item. It may have more decimals than the currency: an amount that only rounding makes whole is printed as ' +
          '"$48.00", and one that is whole as "$48". Without it the price is 0.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1", printed after "Quantity:". Without it the quantity is 0.',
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
      'the printed amounts. Whole amounts have no decimals, such as "$48", and euros have a comma, such as "€12,50".',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed in the middle at the top in a space 150 points wide and 30.75 points high, which it ' +
      'fills as far as its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the space stays empty.',
  }),
  clientName: textSchema.default('').meta({
    description:
      'Name of the buyer in the greeting, such as "Casey Example" for "Hey Casey Example,". Without it there is no ' +
      'greeting, and its space stays empty.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "INV-2027-0417", printed after "INVOICE NO.". Also part of the ' +
      'title of the PDF. Without it only the label is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the invoice, as YYYY-MM-DD. "2027-03-09" is printed as "Mar 9, 2027". Without it nothing is printed; ' +
      'today is never filled in.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, in this order. The amount of an item is calculated: unitCost times quantity, rounded to the ' +
        'decimals of the currency, half away from zero. Without items the total is 0.',
    }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Amount, not percentage, that a coupon takes off the sum of the items, such as "5". Written without a minus ' +
        'sign, but printed as "(-)$5" after "Adjustments (Coupon)". Also checked, but not expressed in this JSON Schema: ' +
        'it is not larger than the sum of the items, and has no more decimals than the currency. Without it, or with ' +
        '"0", its line is not printed.',
    }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Name, address and tax number of the seller, with a line break (\\n) between the lines, such as "Brightwater ' +
      'Widgets LLC\\n14 Example Street\\nSample City". Printed below "EXPORTER ADDRESS". Without it only the label is ' +
      'printed.',
  }),
  billingAddress: textSchema.default('').meta({
    description:
      'Name and address of the buyer, with a line break (\\n) between the lines, such as "Northfield Test Industries ' +
      'Inc.\\n200 Sample Avenue\\nTest Springs". Printed below "BILLING ADDRESS". Without it only the label is printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be calculated.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of [...findDecimalProblems(input), ...findDiscountProblems(input)]) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Exotic India / 0001',
    description:
      'Input document of the invoice that the web shop Exotic India shows for an order, printed on A4. Everything that ' +
      'identifies the seller is a field. The amounts of the items and the total are calculated, so they are not fields. ' +
      'The original names no tax. Money and quantities are strings, so that they stay exact. Also checked, but not ' +
      'expressed in this JSON Schema: no text contains control characters other than tabs and line breaks, or broken ' +
      'Unicode (half of a surrogate pair), and the fields logo and discount have rules in their descriptions. Those of ' +
      'discount are checked only once all other fields are valid. Not reported: of a key that is written twice in one ' +
      'object, only the last value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Checks that the discount can be printed in the currency. */
export function findDecimalProblems({ currency, discount }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return countDecimals(discount) > decimals ? [{ path: ['discount'], message }] : [];
}

/** Compares the discount with the sum of the items. */
export function findDiscountProblems(input: InvoiceInput): FieldProblem[] {
  const { subtotal } = calculateAmounts(input);
  const message = `Must not be larger than the sum of the items, which is ${subtotal.toFixed()}`;
  return subtotal.lt(input.discount) ? [{ path: ['discount'], message }] : [];
}
