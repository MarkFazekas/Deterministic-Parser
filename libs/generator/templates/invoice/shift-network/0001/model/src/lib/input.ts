import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'shift-network', version: '0001' };

/** An amount that may be negative. */
const signedAmountSchema = z
  .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
  .regex(/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/, {
    error: 'Must be a number such as 1249.50 or -1249.50, without thousands separator',
    abort: true,
  })
  .regex(/^-?\d{1,12}(?:\.\d{1,6})?$/, { error: 'Must have at most 12 digits before the point and 6 after it' });

const itemSchema = z.strictObject(
  {
    productNumber: textSchema.default('').meta({
      description:
        'Code or short name of what is sold, such as "PAINT01-standard", "SPRING 20% Off" or "Sales Tax". It is ' +
        'printed first in the description, followed by the unit price, as in "SPRING 20% Off - -$24.00". Without it ' +
        'only the description is printed, without a price in it.',
    }),
    description: textSchema.default('').meta({
      description:
        'What the buyer gets, such as "Five modules and their recordings.", printed after the ' +
        'productNumber and the price. Line breaks (\\n) are kept. Without it the text ends with the price.',
    }),
    unitCost: signedAmountSchema.default('0').meta({
      description:
        'Price of one unit in the currency of the invoice, such as "12.50", or "-12.50" for a discount. It may have ' +
        'more decimals than the currency; all are printed. Without it the price is 0, which is printed.',
    }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

const paymentSchema = z.strictObject(
  {
    date: dateSchema.optional().meta({
      description:
        'Day of the payment, as YYYY-MM-DD, such as "2026-12-07", printed as 12/7/2026. Without it the cell stays empty.',
    }),
    method: textSchema.default('').meta({
      description:
        'How it was paid and with what result, such as "Credit Card - Approved  (Visa XXXXX-0000)". Without it the ' +
        'cell stays empty.',
    }),
    amount: signedAmountSchema.default('0').meta({
      description:
        'Amount of the payment, such as "120", or "-120" for money that went back to the buyer. Also checked, but not ' +
        'expressed in this JSON Schema: it has no more decimals than the currency. Without it the amount is 0, which ' +
        'is printed.',
    }),
  },
  { error: 'Must be a payment in curly brackets, such as { "method": "Credit Card - Approved", "amount": "5" }' },
);

/** Every field of the input document, before the check that needs more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". Its sign is printed before each amount, as in ' +
      '$24.90, or the code where there is no usual sign, as in CHF 24.90. It also decides the number of decimals.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the invoice is calculated. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a square with sides of 112.5 points, which it fills as far as ' +
      'its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the space stays empty.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who issues the invoice, such as "Brightwater Courses Ltd", printed below the logo. Without ' +
      'it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City". ' +
      'Printed in blue below the name, as in the original. Without it nothing is printed.',
  }),
  clientName: textSchema.default('').meta({
    description: 'Name of the buyer, such as "Alex Sample", printed below "TO:". Without it the line is not printed.',
  }),
  clientAddress: textSchema.default('').meta({
    description:
      'Company, address and tax number of the buyer, with a line break (\\n) between the lines, such as "Northfield ' +
      'Test Industries Inc.\\n200 Sample Avenue\\nTest Springs". Without it nothing is printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "4401", printed below "Invoice #". Also part of the title of the ' +
      'PDF. Without it the cell stays empty.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the invoice is issued, as YYYY-MM-DD, such as "2026-12-07", printed below "Date" as December 7, 2026. ' +
      'Without it the cell stays empty; today is never filled in.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, such as "2026-12-07", printed below "Due Date" as 12/07/2026 and ' +
      'again below "Payments Due" as 12/7/2026. It is not compared with issueDate. Without it both places stay empty.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. Like in the original, a discount is an item with a ' +
        'negative unitCost, and a sales tax is an item of its own. The amount of a row is calculated: unitCost times ' +
        'quantity. Without items the table has only its header and "Total Purchases", which is 0.',
    }),
  payments: z
    .array(paymentSchema, { error: 'Must be a list of payments in square brackets' })
    .default([])
    .meta({
      description:
        'What has been paid already, one row below "Payments Made" for each payment, in this order. They are taken off ' +
        'the total. Without payments only their total is printed, which is 0.',
    }),
  accessUrl: textSchema.default('').meta({
    description:
      'Address where the buyer finds the purchase, such as "https://brightwater.example.com/access", printed after ' +
      '"Access to Your Purchase:", but not as a link. Its form is not checked. Without it the line is not printed.',
  }),
  offersUrl: textSchema.default('').meta({
    description:
      'Address of more offers, such as "https://brightwater.example.com/courses", printed after "Explore additional ' +
      'online programs and featured offerings here:", but not as a link. Its form is not checked. Without it the line ' +
      'is not printed.',
  }),
  supportEmail: textSchema.default('').meta({
    description:
      'E-mail address for questions, such as "help@brightwater.example.com", printed after "Customer Support Email:". ' +
      'Its form is not checked. Without it the line is not printed.',
  }),
  supportPhone: textSchema.default('').meta({
    description:
      'Phone number for questions, such as "+1-555-0100", printed after "Customer Support Phone:". Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, whose decimals cannot be counted.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findPaymentProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Shift Network / 0001',
    description:
      'Input document of an invoice in the design of The Shift Network, which sells online courses. It shows what was ' +
      'bought, what has been paid and what is still due. Everything that identifies the seller is a field. All totals ' +
      'are calculated, so they are not fields; the printed balance is negative when more was paid than bought. Money ' +
      'and quantities are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no ' +
      'text contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate ' +
      'pair), and the logo and the amounts of the payments have rules in their descriptions. The last one is checked ' +
      'only once all other fields are valid. Not reported: of a key that is written twice in one object, only the last ' +
      'value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the payments that do not fit the currency. */
export function findPaymentProblems({ currency, payments }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return payments.flatMap(({ amount }, index) =>
    countDecimals(amount) > decimals ? { path: ['payments', index, 'amount'], message } : [],
  );
}
