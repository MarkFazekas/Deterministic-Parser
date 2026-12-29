import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { countPrintedDecimals, currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'woocommerce', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description: 'Name of the product, such as "Pottery course". Without it the cell is empty.',
    }),
    quantity: decimalSchema(9).default('1').meta({
      description: 'How many were sold, such as "2". It is only printed, not multiplied. Without it the quantity is 1.',
    }),
    price: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'What the buyer pays for the whole row, so for all pieces together, such as "73" for 73.00 $. Also checked, ' +
          'but not expressed in this JSON Schema: it has no more decimals than the invoice prints in its currency. ' +
          'Without it the price is 0, which is printed.',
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
      'ISO 4217 code of the currency of every amount, such as "USD". It decides the sign after the amounts and the ' +
      'number of decimals, such as "73.00 $"; a currency without a sign here has its code there, such as "73.00 CHF". ' +
      'Forints ("HUF") have no decimals, such as "8400 Ft".',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 288 points wide and 85 points high, which it fills as ' +
      'far as its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it no image is printed, and the rest may move up.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Art School", printed in bold at the top right. Also part of the title ' +
      'of the PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'The other lines about the seller, with a line break (\\n) between them: the address and the tax number with its ' +
      'label, such as "14 Example Street\\nSample City\\nVAT: EX000000014". Without it nothing is printed.',
  }),
  customerName: textSchema.default('').meta({
    description: 'Name of the buyer, such as "Casey Example". Without it the line is not printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'The lines below the name, with a line break (\\n) between them: the company and the address without the ' +
      'country, such as "Northfield Ltd.\\n00200 Test Springs\\n200 Sample Avenue". Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "EX000000200", printed after "Tax Number:" below the address. Without it the ' +
      'line is not printed.',
  }),
  customerCountry: textSchema.default('').meta({
    description:
      'Country of the buyer, such as "Sampleland", printed below the tax number. Without it the line is not printed.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the buyer, such as "casey@example.com", the last line about the buyer. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "BW202700417", printed after "Invoice Number:". Also part of the ' +
      'title of the PDF. Without it the row is not printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the invoice, as YYYY-MM-DD. "2027-03-09" is printed as "March 9, 2027" after "Invoice Date:". Without it ' +
      'the row is not printed; today is never filled in.',
  }),
  orderNumber: textSchema.default('').meta({
    description:
      'Number of the order in the shop, such as "20417", printed after "Order Number:". Without it the row is not printed.',
  }),
  orderDate: dateSchema.optional().meta({
    description:
      'Day of the order, as YYYY-MM-DD, printed after "Order Date:" like issueDate. Without it the row is not printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer paid, such as "Credit card / debit card", printed after "Payment Method:". Without it the row is ' +
      'not printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. The subtotal and the total are both the sum of the ' +
        'prices. Without items only the header of the table is printed, and the total is 0.',
    }),
  footerHeading: textSchema.default('').meta({
    description:
      'Bold line above the text at the end, such as "Bank Details". Without it the line is not printed; without ' +
      'footerText too, the grey line above it is not printed either.',
  }),
  footerText: textSchema.default('').meta({
    description:
      'Centred text at the end, with a line break (\\n) between the lines, such as "Account: EX00 0000 0000 0000 ' +
      '0014\\nBIC: TESTGB00". It stands at the bottom of the page, or after the totals of an invoice of several pages. ' +
      'Without it nothing is printed.',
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
    title: 'Invoice / WooCommerce / 0001',
    description:
      'Input document of the invoice that web shops on WooCommerce send as a PDF, as of January 2026, printed on A4. ' +
      'Everything that identifies the seller is a field. Subtotal and total are calculated, so they are not fields; ' +
      'there is no tax and no discount. Money is a string, so that it stays exact. Also checked, but not expressed in ' +
      'this JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half ' +
      'of a surrogate pair), and the fields logo and price have rules in their descriptions. That of price is checked ' +
      'only once all other fields are valid. Not reported: of a key that is written twice in one object, only the last ' +
      'value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the prices that do not fit the currency. */
export function findProblems({ currency, items }: InvoiceInput): FieldProblem[] {
  const decimals = countPrintedDecimals(currency);
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return items.flatMap(({ price }, index) =>
    countDecimals(price) > decimals ? { path: ['items', index, 'price'], message } : [],
  );
}
