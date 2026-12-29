import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'rounded-table', version: '0001' };

const roundingRule = 'It may have more decimals than the currency; it is printed rounded and calculated exactly.';
const creditRule =
  'Also checked, but not expressed in this JSON Schema: it is only there with the setting invoiceKind "credit-invoice".';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description: 'Name of the product, such as "Oak bench". Without it the cell is empty.',
    }),
    quantity: decimalSchema(9).default('1').meta({
      description: 'How many were sold, such as "2". Without it the quantity is 1.',
    }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one piece without tax, such as "64" for €64.00, printed below "Price". Written without a sign, ' +
          `also in a credit invoice. ${roundingRule} Without it the price is 0, printed as €0.`,
      }),
    tax: decimalSchema(12)
      .optional()
      .meta({
        description:
          'Tax of the whole row in a credit invoice, such as "51.20", for one that prints another tax than taxRate ' +
          'gives. The row then adds up to its price and this tax, but the tax at the end is still the part of the ' +
          `total that taxRate gives. Written without a sign. ${roundingRule} Without it the tax is calculated from ` +
          `taxRate. ${creditRule}`,
      }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "EUR"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "EUR". It decides the sign and the number of decimals, ' +
      'such as "€1.040.00": a point also stands between the thousands. An amount of nothing is printed as "€0". A ' +
      'currency without a sign here has its code there, such as "CHF 64.00".',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for. Without it the document is an invoice.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top right in a space 105 points wide and high, which it fills as far as its ' +
      'proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the space stays empty.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'First line about the buyer, such as "Northfield Ltd.", printed at the left without a heading. The original has ' +
      'no place for a tax number, so buyers write it here or in customerAddress. Without it the line is not printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'The lines below the name, with a line break (\\n) between them, such as "Casey Example\\n240 Sample ' +
      'Avenue\\n00200 Test Springs\\nSampleland". Without it nothing is printed.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the buyer, such as "casey@example.com", printed below the address. Its form is not checked. ' +
      'Without it the line is not printed.',
  }),
  customerPhone: textSchema.default('').meta({
    description:
      'Phone number of the buyer, such as "+000000000200", the last line about the buyer. Without it the line is not ' +
      'printed.',
  }),
  recipientName: textSchema.default('').meta({
    description:
      'First line about the person or company that gets the goods, such as "Jamie Example", printed below "Ship to". ' +
      'Without it the line is not printed; without recipientAddress, recipientEmail and recipientPhone too, the ' +
      'heading is not printed either.',
  }),
  recipientAddress: textSchema.default('').meta({
    description:
      'The lines below the name of the recipient, with a line break (\\n) between them, such as "7 Placeholder ' +
      'Lane\\n00300 Demo Harbour\\nSampleland". Without it nothing is printed.',
  }),
  recipientEmail: textSchema.default('').meta({
    description:
      'E-mail address of the recipient, such as "jamie@example.com", printed below that address. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  recipientPhone: textSchema.default('').meta({
    description:
      'Phone number of the recipient, such as "+000000000300", the last line below "Ship to". Without it the line is ' +
      'not printed.',
  }),
  orderNumber: textSchema.default('').meta({
    description:
      'Number of the order in the shop, such as "W-20417", printed at the right after "Order number:". Credit invoices ' +
      'of the original have none. Without it the line is not printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice or the credit invoice, such as "BW-270417", printed after "Invoice number:". ' +
      'Also part of the title of the PDF. Without it the line is not printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the invoice, as YYYY-MM-DD. "2027-03-09" is printed as "March 9 2027" after "Invoice date:". Without it ' +
      'the line is not printed; today is never filled in.',
  }),
  orderDate: dateSchema.optional().meta({
    description:
      'Day of the order, as YYYY-MM-DD, printed after "Order date:" like issueDate. Without it the line is not printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer pays, such as "PayPal", printed after "Payment Method:". Without it the line is not printed.',
  }),
  shippingMethod: textSchema.default('').meta({
    description:
      'How the goods are sent, such as "parcel service", printed after "Shipping method:". Without it the line is not ' +
      'printed.',
  }),
  originalInvoiceNumber: textSchema.default('').meta({
    description:
      'Number of the invoice that a credit invoice takes back, such as "BW-270398", printed after "Credit invoice ' +
      `for:". Without it the line is not printed. ${creditRule}`,
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. The total of a row is calculated: unitCost times ' +
        'quantity, and the tax. Without items only the header of the table and the totals are printed.',
    }),
  shipping: decimalSchema(12)
    .optional()
    .meta({
      description:
        'What the shipping costs without tax, such as "12.50", printed as the last row, "Shipping & packaging", with ' +
        `the quantity 1. Written without a sign, also in a credit invoice. ${roundingRule} Without it the row is not ` +
        'printed; "0" prints it.',
    }),
  taxRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'Value added tax in percent, such as "8.25", for the items and the shipping. Printed before the tax at the end, ' +
        'as in "VAT 8.25%". Without it the rate is 0, printed as "VAT 0%".',
    }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Garden Goods", the first line at the bottom left. Also part of the ' +
      'title of the PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\n00014 Sample ' +
      'City\\nSampleland". Without it nothing is printed.',
  }),
  sellerWebsite: textSchema.default('').meta({
    description:
      'Website of the seller, such as "www.brightwater.example.com", printed at the bottom in the middle, but not as a ' +
      'link. Its form is not checked. Without it the line is not printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the seller, such as "info@brightwater.example.com", printed below the website, but not as a ' +
      'link. Its form is not checked. Without it the line is not printed.',
  }),
  sellerNumbers: textSchema.default('').meta({
    description:
      'Bank account, tax number and other numbers of the seller, each with its label and with a line break (\\n) ' +
      'between them, such as "IBAN: EX00 0000 0000 0014\\nVAT no. EX000000014", printed at the bottom right. ' +
      'Without it nothing is printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong field.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Rounded Table / 0001',
    description:
      'Input document of the invoice or the credit invoice that a web shop sends for its goods, as of February 2025, ' +
      'printed on A4 with a blue table that has round corners. Everything that identifies the seller is a field. The ' +
      'taxes, the totals of the rows and those at the end are calculated exactly and rounded only for printing, half ' +
      'away from zero, so printed amounts can differ from their sum by a cent. There is no discount. Money and ' +
      'percentages are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no text ' +
      'contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and ' +
      'the fields logo, originalInvoiceNumber and tax have rules in their descriptions. Those of the last two are ' +
      'checked only once all other fields are valid. Not reported: of a key that is written twice in one object, only ' +
      'the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that only a credit invoice can have. */
export function findProblems({ settings, originalInvoiceNumber, items }: InvoiceInput): FieldProblem[] {
  if (settings.invoiceKind === 'credit-invoice') {
    return [];
  }
  const message = 'Must be left out unless the setting invoiceKind is "credit-invoice"';
  const problems: FieldProblem[] =
    originalInvoiceNumber.trim() === '' ? [] : [{ path: ['originalInvoiceNumber'], message }];
  for (const [index, { tax }] of items.entries()) {
    if (tax !== undefined) {
      problems.push({ path: ['items', index, 'tax'], message });
    }
  }
  return problems;
}
