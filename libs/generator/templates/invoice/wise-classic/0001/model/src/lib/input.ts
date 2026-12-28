import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'wise-classic', version: '0001' };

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
          'currency; all are printed. Without it the price is 0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units or hours, such as "7.5". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". It decides the number of decimals of the printed ' +
      'amounts and the symbol before them, as in $24.90. Without a common symbol the code is printed: CHF 24.90.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the invoice is rounded and printed. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed on the right in a space 84 points wide and 99 points high, which it fills as far as ' +
      'its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it no image is printed.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who issues the invoice, such as "Brightwater Widgets LLC". Printed large at the top. ' +
      'Without it its line stays empty.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City". ' +
      'Without it its place stays empty.',
  }),
  sellerPhone: textSchema.default('').meta({
    description:
      'Phone number of the seller, such as "555-0100", printed without a label. Without it nothing is printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the seller, such as "billing@brightwater.example.com", printed without a label. Its form is ' +
      'not checked. Without it nothing is printed.',
  }),
  sellerWebsite: textSchema.default('').meta({
    description:
      'Website of the seller, such as "www.brightwater.example.com", printed underlined but not as a link. Its form is ' +
      'not checked. Without it nothing is printed.',
  }),
  clientName: textSchema.default('').meta({
    description:
      'Name of the buyer, who pays the invoice, such as "Northfield Test Industries Inc.". The label BILLED TO above it ' +
      'is always printed.',
  }),
  clientAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, with a line break (\\n) between the lines, such as "200 Sample Avenue\\nTest Springs". ' +
      'Without it nothing is printed.',
  }),
  clientPhone: textSchema.default('').meta({
    description:
      'Phone number of the buyer, such as "555-0199", printed below the address without a label. Without it nothing is ' +
      'printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "INV-2026-0417". Also part of the title of the PDF. Without it only ' +
      'the label INVOICE NUMBER is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the invoice is issued, as YYYY-MM-DD, such as "2026-12-27". The setting dateFormat decides how it is ' +
      'printed. Without it only the label DATE OF ISSUE is printed; today is never filled in.',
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
        'Amount, not percentage, taken off the subtotal before tax, such as "50". Written without a minus sign, but ' +
        'printed with one. Also checked, but not expressed in this JSON Schema: it is not larger than the subtotal ' +
        'rounded to the decimals of the currency, and has no more decimals than the currency. Without it, or with "0", ' +
        'the line DISCOUNT is not printed.',
    }),
  taxRate: decimalSchema(3).default('0').meta({
    description:
      'Tax in percent of the subtotal after the discount, such as "8.25" for 8.25%. Without it "0%" is printed.',
  }),
  terms: textSchema.default('').meta({
    description:
      'Terms of payment or other notes, such as "Please pay the invoice within 15 days.". Line breaks (\\n) are kept. ' +
      'Without it the label TERMS is not printed either.',
  }),
  accountHolder: textSchema.default('').meta({
    description:
      'Holder of the bank account to pay to, printed after "Account holder:". Without it this line is not printed. ' +
      'Without any of the five fields for the bank account, the label BANK ACCOUNT DETAILS is not printed either.',
  }),
  accountNumber: textSchema.default('').meta({
    description:
      'Number of the bank account, such as "000000000000", printed after "Account number:". Without it this line is not ' +
      'printed.',
  }),
  abaRoutingNumber: textSchema.default('').meta({
    description:
      'Routing number of a bank in the USA for ACH payments, such as "000000000", printed after "ABA rtn:". Its form is ' +
      'not checked. Without it this line is not printed.',
  }),
  wireRoutingNumber: textSchema.default('').meta({
    description:
      'Routing number of a bank in the USA for wire transfers, such as "000000000", printed after "Wire rtn:". Its form ' +
      'is not checked. Without it this line is not printed.',
  }),
  otherBankDetails: textSchema.default('').meta({
    description:
      'Other lines below the bank account, such as "IBAN: XX00 0000 0000 0000\\nBIC: XXXXXXXX", with a line break (\\n) ' +
      'between them. Printed as they are. Without it nothing is printed.',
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
    title: 'Invoice / Wise Classic / 0001',
    description:
      'Input document of an invoice in the design of the invoice that Wise offers as a Word file. Subtotal, tax and ' +
      'total are calculated, so they are not fields. Money, quantities and percentages are strings, so that they stay ' +
      'exact. Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs ' +
      'and line breaks, or broken Unicode (half of a surrogate pair), and the fields logo and discount have rules in ' +
      'their descriptions. That of discount is checked only once all other fields are valid. Not reported: of a key ' +
      'that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds a discount with more decimals than the currency has. */
export function findPrecisionProblems({ currency, discount }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  return countDecimals(discount) > decimals ? [{ path: ['discount'], message }] : [];
}

/** Compares the discount with the subtotal as it is printed. */
export function findDiscountProblems(input: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[input.currency];
  const subtotal = calculateAmounts(input).subtotal.round(decimals, Big.roundHalfUp);
  const message = `Must not be larger than the subtotal, which is ${subtotal.toFixed(decimals)}`;
  return subtotal.lt(input.discount) ? [{ path: ['discount'], message }] : [];
}
