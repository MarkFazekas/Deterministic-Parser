import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'hotmart', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What was sold, centred in its column, such as "Watercolour course\\nOnline lessons". The original prints the ' +
        'kind of the product on a second line; line breaks (\\n) are kept. Without it the cell stays empty.',
    }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit without tax, in the currency of the invoice, such as "12.50". It may have more decimals ' +
          'than the currency; all are printed. Without it the price is 0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the check that needs more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "EUR"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "EUR". Its sign, or the code if this template has no sign ' +
      'for it, is printed before each amount, as in € 24.90 or CHF 24.90. It also decides the number of decimals.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the invoice is rounded and printed. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 200 points wide and 88 points high, which it fills as ' +
      'far as its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it the space stays empty.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who issues the invoice, such as "Brightwater Courses Ltd", printed in bold below the logo. ' +
      'Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSampleland". ' +
      'Without it nothing is printed.',
  }),
  sellerVatNumber: textSchema.default('').meta({
    description:
      'VAT number of the seller, such as "EX0000000XX", printed after "VAT#". Its form is not checked. Without it the ' +
      'line is not printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "INV-2026-0417", printed after "Invoice #". Also part of the title ' +
      'of the PDF. Without it only the label is printed.',
  }),
  transactionNumber: textSchema.default('').meta({
    description:
      'Number of the payment at the seller, such as "TX-88", printed after "Transaction #". Without it the line is not ' +
      'printed.',
  }),
  statementDescriptor: textSchema.default('').meta({
    description:
      'Name under which the payment is on the statement of the buyer’s card, such as "BRIGHTWATER", printed after ' +
      '"Statement Descriptor". Without it the line is not printed.',
  }),
  purchaseDate: dateSchema.optional().meta({
    description:
      'Day of the purchase, as YYYY-MM-DD, such as "2026-12-27", printed after "Purchase date". The setting dateFormat ' +
      'decides how. It is not compared with issueDate. Without it the line is not printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the invoice is issued, as YYYY-MM-DD, such as "2026-12-27", printed after "Issue Date". The setting ' +
      'dateFormat decides how. Without it the line is not printed; today is never filled in.',
  }),
  clientName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Northfield Test Industries Inc.", printed after "Bill To". Without it the line is ' +
      'not printed.',
  }),
  clientAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, with a line break (\\n) between the lines, such as "200 Sample Avenue\\nExampleland". ' +
      'Without it nothing is printed.',
  }),
  clientEmail: textSchema.default('').meta({
    description:
      'E-mail address of the buyer, such as "alex@northfield.example.com", printed after "E-Mail:". Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  clientVatNumber: textSchema.default('').meta({
    description:
      'VAT number of the buyer, such as "EX 00000000", printed after "VAT". Its form is not checked. Without it the ' +
      'line is not printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one numbered table row for each item, in this order. The total of a row is calculated: unitCost ' +
        'times quantity. Without items only the header of the table is printed, and the subtotal is 0.',
    }),
  taxRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'Value added tax in percent of the subtotal, such as "23", printed as (23.00%). More decimals than two are all ' +
        'printed. Without it (0.00%) is printed.',
    }),
  installmentFee: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Fee for a payment in installments, such as "2.50", added after the tax and printed after "Installment fee". ' +
        'Also checked, but not expressed in this JSON Schema: it has no more decimals than the currency. Without it 0 ' +
        'is printed.',
    }),
  taxNote: textSchema.default('').meta({
    description:
      'Note on the tax, such as "Reverse charge", printed below the red line after "*", with another "*" at the tax. ' +
      'Without it neither is printed.',
  }),
  helpWebsite: textSchema.default('').meta({
    description:
      'Website where the seller answers questions, such as "help.brightwater.example.com", printed after "If you have ' +
      'any questions, access our Help Center". It looks like a link, but is none. Its form is not checked. Without it ' +
      'the sentence is not printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be compared.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findFeeProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Hotmart / 0001',
    description:
      'Input document of an invoice in the design of Hotmart, a platform that sells courses and e-books. The invoice ' +
      'says that it is paid in full. Everything that identifies the seller is a field. Subtotal, tax and total are ' +
      'calculated, so they are not fields. Money, quantities and percentages are strings, so that they stay exact. ' +
      'Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs and ' +
      'line breaks, or broken Unicode (half of a surrogate pair), and the fields logo and installmentFee have rules in ' +
      'their descriptions. That of installmentFee is checked only once all other fields are valid. Not reported: of a ' +
      'key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds a fee that the currency cannot express. */
export function findFeeProblems({ currency, installmentFee }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return countDecimals(installmentFee) > decimals ? [{ path: ['installmentFee'], message }] : [];
}
