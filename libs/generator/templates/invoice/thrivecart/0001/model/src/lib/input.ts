import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'thrivecart', version: '0001' };

const decimalsRule = 'Also checked, but not expressed in this JSON Schema: it has no more decimals than the currency.';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description: 'Name of the product, such as "Watercolour Basics". Without it the cell has only the note.',
    }),
    note: textSchema.default('').meta({
      description:
        'Small text below the name, such as "One-time payment ($64.00)" or "Monthly payments, starting Tue 9th Mar ' +
        `'27". An amount in it is not compared with the price. Without it nothing is printed.`,
    }),
    price: decimalSchema(12)
      .default('0')
      .meta({
        description:
          `What the buyer pays now for the product, without tax, such as "64" for $64.00. ${decimalsRule} Without it ` +
          'the price is 0, which is printed.',
      }),
    laterPayment: textSchema.default('').meta({
      description:
        `Payments that start later, such as "Monthly payments, starting Fri 9th Apr '27", printed in a row of its own ` +
        'below the product. Without it and laterPrice the row is not printed.',
    }),
    laterPrice: decimalSchema(12)
      .optional()
      .meta({
        description:
          'Amount of each later payment, such as "18.50", printed beside laterPayment. It does not count towards the ' +
          `total. ${decimalsRule} Without it nothing is printed there.`,
      }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "price": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD", printed above the total as in "Total (USD)". It ' +
      'decides the sign and the number of decimals of the amounts, such as "$64.00"; a currency without a sign here ' +
      'has its code there, such as "CHF 64.00".',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the invoice, as YYYY-MM-DD, printed at the top right without a label. "2027-03-09" is printed as "March ' +
      '9th 2027". Without it nothing is printed; today is never filled in.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "000020417", printed after "Invoice". A later payment of the same ' +
      'order has a number with an ending, such as "000020417-1". Also part of the title of the PDF. Without it only ' +
      'the label is printed.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 120 points wide and 60 points high, which it fills as ' +
      'far as its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it no image is printed.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Art School", printed in bold below "Company info". Also part of the ' +
      'title of the PDF. Without it the line is not printed; without sellerAddress too, the label is not printed ' +
      'either, and without a logo as well, the buyer moves up beside the number of the invoice.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City\\nEX, ' +
      '00014\\nSampleland". Without it nothing is printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'First line about the buyer, such as "Casey Example", printed below "Billing info". The original has no place ' +
      'for a tax number, so buyers write it here, as in "Northfield Ltd. VAT ID: EX000000200". Without it the line is ' +
      'not printed; without customerAddress too, the label is not printed either.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'The other lines about the buyer, with a line break (\\n) between them: the company, the address and the phone ' +
      'number, such as "200 Sample Avenue\\nTest Springs\\nEX, 00200\\nSampleland". Without it nothing is printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer paid, such as "credit card", printed as "Paid via credit card" below the total at the top. ' +
      'Without it the line is not printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. The total is the sum of the prices and the tax. ' +
        'Without items only the header of the table is printed, and the total is 0.',
    }),
  taxRate: decimalSchema(3)
    .optional()
    .meta({
      description:
        'Sales tax in percent of the sum of the prices, such as "8.25", printed as in "Sales tax (8.25%):". The tax is ' +
        'rounded to the decimals of the currency, half away from zero. Without it neither the tax nor the subtotal is ' +
        'printed; "0" prints both, the tax with the amount 0.',
    }),
  supportContact: textSchema.default('').meta({
    description:
      'E-mail address or website for questions, such as "help@brightwater.example.com", printed after "Contact ' +
      'support:" at the end, underlined, but not as a link. Its form is not checked. Without it the line is not printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, whose decimals cannot be counted.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / ThriveCart / 0001',
    description:
      'Input document of the invoice that the checkout software ThriveCart makes for the sellers who use it, as of ' +
      'October 2025, printed on A4. Everything that identifies the seller is a field. Subtotal, tax and total are ' +
      'calculated, so they are not fields. Money and percentages are strings, so that they stay exact. Also checked, ' +
      'but not expressed in this JSON Schema: no text contains control characters other than tabs and line breaks, or ' +
      'broken Unicode (half of a surrogate pair), and the fields logo, price and laterPrice have rules in their ' +
      'descriptions. Those of the last two are checked only once all other fields are valid. Not reported: of a key ' +
      'that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each text, price and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the prices that do not fit the currency. */
export function findProblems({ currency, items }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return items.flatMap(({ price, laterPrice = '0' }, index) =>
    Object.entries({ price, laterPrice })
      .filter(([, amount]) => countDecimals(amount) > decimals)
      .map(([field]) => ({ path: ['items', index, field], message })),
  );
}
