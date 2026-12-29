import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billsoft', version: '0001' };

const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Mantel clock, new spring". Printed in bold on a grey row of its own above the numbers. ' +
        'Without it and without a classification the grey row is empty.',
    }),
    classification: textSchema.default('').meta({
      description:
        'Statistical code of the goods or the service, such as "00.14", printed behind the description as ' +
        '"(Goods / service: 00.14)". Without it nothing is printed there.',
    }),
    note: textSchema.default('').meta({
      description:
        'More about the item, such as why it has no value added tax, printed between the description and the numbers. A ' +
        'line break (\\n) starts a new line. Without it the row is not printed.',
    }),
    quantity: decimalSchema(6).default('1').meta({
      description: 'How many are sold, such as "2", printed with at least two decimals as "2.00". Without it it is 1.',
    }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "pcs", printed behind it. Without it only the number is printed.',
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit before the discount, such as "4350", printed with at least two decimals as ' +
          '"4 350.00". Without it the price is 0.',
      }),
    discountRate: decimalSchema(3)
      .regex(/^(?:\d{1,2}(?:\.\d+)?|100(?:\.0+)?)$/, { error: 'Must be at most 100' })
      .default('0')
      .meta({
        description:
          'Discount in percent, such as "5", printed as "5 %", at most "100". The net amount of the row is the price ' +
          'times the quantity less this share. Without it the discount is 0, printed as "0 %".',
      }),
    vatRate: decimalSchema(3)
      .optional()
      .meta({
        description:
          'Value added tax of the item in percent, such as "20", printed as "20 %". Without it the rate is 0, printed ' +
          `as "0 %", unless the item has a vatCode. ${alsoChecked}it is left out when the item has a vatCode.`,
      }),
    vatCode: textSchema.default('').meta({
      description:
        'Short code printed instead of a rate for an item without value added tax, such as "NTR". Keep it to three or ' +
        'four letters. Without it the rate is printed.',
    }),
    vatCodeName: textSchema.default('').meta({
      description:
        'What vatCode means, such as "No tax on repairs", printed behind it in the summary as "NTR (No tax on ' +
        `repairs)". Without it only the code is printed there. ${alsoChecked}it needs a vatCode.`,
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "HUF". Its sign, "Ft" or "€", or its code is printed ' +
      'behind every gross amount. It decides the number of decimals: forints have none, as in "64 500 Ft", and euros ' +
      'have two, as in "64 500.00 €".',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for. Without it the document is an invoice.',
  }),
  documentNumber: textSchema.default('').meta({
    description:
      'Number that identifies the document, such as "TK-2027-417", printed in the darker cell at the top and at the ' +
      'bottom left of every page. Also part of the title of the PDF. Without it the cell has only its label.',
  }),
  proformaNumber: textSchema.default('').meta({
    description:
      'Number of the proforma that has already been paid, such as "TKP-2027-398". Printed below the total as "Based on ' +
      'proforma TKP-2027-398. This invoice needs no payment!". Without it the line is not printed. ' +
      `${alsoChecked}only an invoice can have it.`,
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Tidewater Clock Workshop", printed in bold in the left box. Also part of the title ' +
      'of the PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, such as "00014 Sample City, 14 Example Street". A line break (\\n) starts a new line. ' +
      'Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the seller, such as "00000014-0-00", printed after "Tax number:". Without it the line is not printed.',
  }),
  bankAccount: textSchema.default('').meta({
    description:
      'Bank account of the seller with the name of the bank, such as "00000000-00000014 (Example Bank)", printed after ' +
      '"Bank account number:". Without it the line is not printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'Email address of the seller, such as "clocks@example.com", printed after "E-mail:". Without it the line is not ' +
      'printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the customer, such as "Northfield Ltd.", printed in bold in the right box. Without it the line is not ' +
      'printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description: 'Address of the customer, written like sellerAddress. Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the customer, such as "00000200-0-00", printed after "Tax number:". Without it the line is not ' +
      'printed, as for a private person.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the customer pays, such as "Bank transfer", printed below "Payment method". Without it the cell has only its ' +
      'label.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD, printed the same way below "Issued". Without it the cell has only its ' +
      'label; today is never filled in.',
  }),
  fulfilmentDate: dateSchema.optional().meta({
    description:
      'Day on which the goods or services were supplied, which decides the tax period, as YYYY-MM-DD, printed the same ' +
      'way below "Supplied". Without it the cell has only its label.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed the same way below "Due date". Without it the cell has only its ' +
      'label.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, in this order, each with a row for its description, one for its note and one for its numbers. ' +
        'Without items only the header of the table and the totals are printed.',
    }),
  softwareNote: textSchema.default('').meta({
    description:
      'What the invoicing program says about itself, such as "Example Billing - https://billing.example.com", printed at ' +
      'the bottom left of every page. Keep it to three lines. Without it nothing is printed there.',
  }),
  complianceNote: textSchema.default('').meta({
    description:
      'What the invoicing program says about the document, such as "Made with a registered program", printed at the ' +
      'bottom right of every page. Keep it to three lines. Without it nothing is printed there.',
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
    title: 'Invoice / Billsoft / 0001',
    description:
      'Input document of the invoice or proforma that an invoicing program makes for its users, as of 2023 and 2024, ' +
      'printed on A4 with English labels. Everything that identifies the seller or the program is a field. An invoice ' +
      'is printed twice in the same file, as an original and a copy, each with its own page numbers. The net amount and ' +
      'the value added tax of a row are rounded half away from zero to the decimals of the currency, and all totals ' +
      'are sums of rounded amounts. The total is also printed in English words. Every page repeats the bottom and the ' +
      'top down to the dates. Only a top higher than a quarter of the page, as with an address of four lines, stands ' +
      'on the first page alone. Numbers are strings, so that they stay exact. Also checked, but not expressed in this ' +
      'JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair), and the fields whose descriptions say so have rules of their own. Those are checked only once ' +
      'all fields are valid by themselves. Not reported: of a key that is written twice in one object, only the last ' +
      'value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the kind of the document or each other. */
export function findProblems({ settings, proformaNumber, items }: InvoiceInput): FieldProblem[] {
  const problems: [boolean, FieldProblem][] = [
    [
      settings.kind !== 'invoice' && isFilled(proformaNumber),
      { path: ['proformaNumber'], message: 'Must be left out: only an invoice can have it' },
    ],
    ...items.flatMap((item, index) => findItemProblems(item, ['items', index])),
  ];
  return problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem);
}

function findItemProblems(
  { vatCode, vatCodeName, vatRate }: InvoiceInput['items'][number],
  path: readonly [string, number],
): [boolean, FieldProblem][] {
  return [
    [
      isFilled(vatCode) && vatRate !== undefined,
      { path: [...path, 'vatRate'], message: 'Must be left out when the item has a vatCode' },
    ],
    [
      !isFilled(vatCode) && isFilled(vatCodeName),
      { path: [...path, 'vatCodeName'], message: 'Must be left out unless the item has a vatCode' },
    ],
  ];
}

function isFilled(text: string): boolean {
  return text.trim() !== '';
}
