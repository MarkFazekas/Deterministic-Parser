import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billingo', version: '0001' };

const imageRule =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';
const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';

/** A number that is negative where something is taken back. */
function signedSchema(maxIntegerDigits: number): z.ZodString {
  return z
    .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
    .regex(/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/, {
      error: 'Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
      abort: true,
    })
    .regex(new RegExp(String.raw`^-?\d{1,${String(maxIntegerDigits)}}(?:\.\d{1,6})?$`), {
      error: `Must have at most ${String(maxIntegerDigits)} digits before the point and 6 after it`,
    });
}

/** The description of a line that starts with a label. */
function describeLine(what: string, label: string): string {
  return `${what}, printed after "${label}". Without it the line is not printed.`;
}

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description: 'What is sold, such as "Kayak paddle". Without it the cell is empty.',
    }),
    note: textSchema.default('').meta({
      description:
        'More about the item, such as "Ash wood, two parts", printed in small grey letters below its row, over the ' +
        'whole width of the table. A line break (\\n) starts a new line. Without it nothing is printed.',
    }),
    quantity: signedSchema(6)
      .default('1')
      .meta({
        description:
          'How many are sold, such as "2", or "-2" for something that a corrective invoice takes back, which makes ' +
          'the amounts of the row negative. Without it the quantity is 1.',
      }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "pcs", printed behind it. Without it only the number is printed.',
    }),
    unitCost: signedSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "6237.795", or "-450" for a discount. Printed with all its decimals. The net ' +
          'amount of the row is this price times the quantity, rounded to the decimals that ISO 4217 gives the ' +
          'currency, two for forints. Without it the price is 0.',
      }),
    vatRate: decimalSchema(3)
      .optional()
      .meta({
        description:
          'Value added tax of the item in percent, such as "20", printed as "20%". Without it the rate is 0, printed as ' +
          `"0%", unless the item has a vatCode. ${alsoChecked}it is left out when the item has a vatCode.`,
      }),
    vatCode: textSchema.default('').meta({
      description:
        'Short code printed instead of a rate for an item without value added tax, such as "NTX", also before "VAT:" ' +
        'in the totals. Keep it to three or four letters. Without it the rate is printed.',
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
      'ISO 4217 code of the currency of every amount, such as "HUF". Its sign, or the code if it has none here, is ' +
      'printed behind every amount. Whole forints have no decimals, as in "64 380 Ft", and euros have two, as in ' +
      '"64 380,00 €".',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and how it looks. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top right of every page, at most 180 points wide and 60.6 high: ' +
      `${imageRule} Without it the space stays empty.`,
  }),
  documentNumber: textSchema.default('').meta({
    description:
      'Number that identifies the document, such as "RP-2028-316", printed in large grey letters below the title. Also ' +
      'part of the title of the PDF. Without it the line stays empty.',
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number of the document that this one follows, printed as the first line of the comment: an invoice has "Based on ' +
      'proforma RP-P-57", and a corrective invoice "Reference invoice number: RP-2028-316". Without it the line is not ' +
      `printed. ${alsoChecked}a proforma cannot have it.`,
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Riverside Paddles", printed in bold below "SELLER". Also part of the title of the ' +
      'PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "Sample City\\n14 Example Street' +
      '\\n00014\\nExampleland". Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description: describeLine('Tax number of the seller, such as "00000014-0-00"', 'VAT ID:'),
  }),
  sellerCompanyNumber: textSchema.default('').meta({
    description: describeLine(
      'Number of the seller in the register of companies, such as "00-00-000014"',
      'COMPANY REGISTRATION NUMBER:',
    ),
  }),
  sellerEuVatNumber: textSchema.default('').meta({
    description: describeLine(
      'Tax number of the seller for trade inside the European Union, such as "EX00000014"',
      'EU VAT ID:',
    ),
  }),
  bankAccount: textSchema.default('').meta({
    description: describeLine('Number of the bank account, such as "00000000-00000014"', 'BANK ACCOUNT NO.:'),
  }),
  iban: textSchema.default('').meta({
    description: describeLine('Bank account number in the form of an IBAN, such as "EX00000000000014"', 'IBAN:'),
  }),
  bankName: textSchema.default('').meta({
    description: describeLine('Bank of the seller, such as "Example Bank (fictional)"', 'BANK:'),
  }),
  bankCode: textSchema.default('').meta({
    description: describeLine('SWIFT or BIC code of the bank, such as "EXAMPLE0"', 'SWIFT/BIC:'),
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Northfield Ltd.", printed in bold below "BUYER". Without it the line is not printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, with a line break (\\n) between the lines, such as "Test Springs\\n240 Sample ' +
      'Avenue\\n00200". Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed after "VAT ID:", or without a label with the setting ' +
      'design "earlier". Without it the line is not printed, as for a private person.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD. "2028-02-09" is printed as "2028. 02. 09." after "ISSUE DATE:", or after ' +
      '"PROFORMA DATE:" in a proforma. Without it the line is not printed; today is never filled in.',
  }),
  fulfilmentDate: dateSchema.optional().meta({
    description:
      'Day on which the goods or services were supplied, which decides the tax period, as YYYY-MM-DD, printed after ' +
      '"FULFILLMENT DATE:" like issueDate. Without it the line is not printed.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed in bold after "DUE DATE:" like issueDate. Without it the line ' +
      'is not printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description: describeLine('How the buyer pays, such as "Bank transfer"', 'PAYMENT METHOD:'),
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one numbered table row for each item, in this order. A discount is an item with a negative ' +
        'unitCost. Without items only the header of the table and the totals are printed.',
    }),
  comment: textSchema.default('').meta({
    description:
      'Text below the totals, such as "Paddles float.\\nPlease test it.", printed in italic letters below "COMMENT". A ' +
      'line break (\\n) starts a new line. Without it, without referenceNumber and without the setting paid, the ' +
      'heading is not printed either.',
  }),
  legalNote: textSchema.default('').meta({
    description:
      'Sentence about the law at the bottom left of every page, below the page number, such as "Printed with care." A ' +
      'line break (\\n) starts a new line. Keep it to five lines: a longer one leaves the page. Without it nothing is ' +
      'printed; the original has none in a proforma.',
  }),
  serviceNote: textSchema.default('').meta({
    description:
      'What the invoicing service says about itself at the bottom of every page, beside its logo, such as "Example ' +
      'Billing prints it.". A line break (\\n) starts a new line. Keep it to six lines. Without it nothing is printed.',
  }),
  serviceLogo: logoSchema.optional().meta({
    description:
      'Logo of the invoicing service, printed at the bottom right of every page, at most 78 points wide and 19.8 ' +
      `high: ${imageRule} Without it the space stays empty.`,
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
    title: 'Invoice / Billingo / 0001',
    description:
      'Input document of the invoice, proforma or corrective invoice that an invoicing service makes for its users, as ' +
      'of 2026, printed on A4 with English labels. Everything that identifies the seller or the service is a field. The ' +
      'net amount and the value added tax of a row are rounded half away from zero to the decimals that ISO 4217 gives ' +
      'the currency. All totals are sums of rounded amounts; in forints each is rounded once more to a whole number, so ' +
      'the net total and the tax can differ from the total by 1. Every page repeats the title, the number, the logo and ' +
      'the bottom. Numbers are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: ' +
      'no text contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate ' +
      'pair), and the fields whose descriptions say so have rules that need more than one field. Those are checked only ' +
      'once all fields are valid by themselves. Not reported: of a key that is written twice in one object, only the ' +
      'last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the settings or each other. */
export function findProblems({ settings, referenceNumber, items }: InvoiceInput): FieldProblem[] {
  const isProforma = settings.kind === 'proforma';
  const problems: [boolean, FieldProblem][] = [
    [
      settings.electronic && isProforma,
      { path: ['settings', 'electronic'], message: 'Must be false: a proforma cannot be electronic' },
    ],
    [
      isFilled(referenceNumber) && isProforma,
      { path: ['referenceNumber'], message: 'Must be left out: a proforma cannot have it' },
    ],
    ...items.map(({ vatCode, vatRate }, index): [boolean, FieldProblem] => [
      isFilled(vatCode) && vatRate !== undefined,
      { path: ['items', index, 'vatRate'], message: 'Must be left out when the item has a vatCode' },
    ]),
  ];
  return problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem);
}

function isFilled(text: string): boolean {
  return text.trim() !== '';
}
