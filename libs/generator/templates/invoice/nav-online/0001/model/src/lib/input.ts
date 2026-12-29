import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'nav-online', version: '0001' };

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

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description: 'What is sold, such as "Kite repair", printed in bold. Without it the cell is empty.',
    }),
    classification: textSchema.default('').meta({
      description:
        'Number of the item in a list of goods and services, with the name of the list, such as "List K: 40-7", ' +
        'printed below the row. Without it nothing is printed.',
    }),
    note: textSchema.default('').meta({
      description:
        'More about the item, such as "New spars and a longer tail", printed below the row after the classification, ' +
        'over the whole width of the table. A line break (\\n) starts a new line. Without it nothing is printed.',
    }),
    quantity: signedSchema(6)
      .default('1')
      .meta({
        description:
          'How many are sold, such as "2", printed as "2,00", or "-2" in a credit note, which makes every amount of ' +
          'the row negative. Without it the quantity is 1.',
      }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "pcs", in a column of its own. Without it the cell is empty.',
    }),
    unitCost: signedSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "7350", or "-500" for a discount. Printed with all its decimals, at least ' +
          'those of the currency. The net amount of the row is this price times the quantity, rounded to the decimals ' +
          'of the currency. Without it the price is 0.',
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
        'Short code printed instead of a rate for an item without value added tax, such as "MGN". Keep it to three or ' +
        'four letters. Without it the rate is printed.',
    }),
    vatCodeName: textSchema.default('').meta({
      description:
        'What vatCode means, such as "Margin scheme". It is printed below the row, once at the start and once after ' +
        `"Exemption details:", and below the code in the summary. Without it neither is printed. ${alsoChecked}it needs ` +
        'a vatCode.',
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
      'ISO 4217 code of the currency of every amount, such as "HUF", printed after "Currency:" and behind every amount ' +
      'of the summary. It decides the number of decimals: two for forints and euros, as in "7 350,00", none for yen.',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and how it looks. Each setting that is left out keeps its default.',
  }),
  serviceLogo: logoSchema.optional().meta({
    description:
      'Logo of the invoicing tool, printed at the top left of every page in a space 84 points wide and 39 high, which ' +
      `it fills as far as its proportions allow: ${imageRule} Without it the space stays empty.`,
  }),
  serviceNote: textSchema.default('').meta({
    description:
      'Name and web address of the invoicing tool, such as "Example Billing | billing.example.com", printed after "Made ' +
      'with:" at the bottom of every page. Without it only the page number is printed there.',
  }),
  documentNumber: textSchema.default('').meta({
    description:
      'Number that identifies the document, such as "TK-2027-58", printed at the top right of every page after ' +
      '"Number:". Also part of the title of the PDF. Without it the line is not printed.',
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number of the invoice that a credit note takes back, such as "TK-2027-58", printed after "Cancelled invoice:". ' +
      `Without it the line is not printed. ${alsoChecked}only a credit note can have it.`,
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Tandem Kite Works", printed in bold after "Seller:". Also part of the title of the ' +
      'PDF. Without it only the label is printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, such as "Exampleland 00027 Sample City, 27 Example Street". The original has it on one ' +
      'line; a line break (\\n) starts a new one. Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the seller in its own country, such as "00000027-0-00", printed after "Local tax number:". Without ' +
      'it the row is not printed.',
  }),
  sellerRegistrationNumber: textSchema.default('').meta({
    description:
      'Number of a sole trader in the public register, such as "00002742", printed after "Registration number:". ' +
      'Without it the row is not printed.',
  }),
  sellerCommunityVatNumber: textSchema.default('').meta({
    description:
      'VAT number of the seller for trade inside the European Union, such as "EX00000027", printed after ' +
      `"Community VAT no.:" beside the registration number. Without it the other rows are wider. ${alsoChecked}only the setting ` +
      'design "newest" has it.',
  }),
  bankAccount: textSchema.default('').meta({
    description:
      'Number of the bank account, such as "00000000-00000027-00000000", printed after "Bank account no.:". Without it ' +
      'the row is not printed.',
  }),
  sellerStatus: textSchema.default('').meta({
    description:
      'What kind of business the seller is, such as "Workers\' cooperative", printed below the numbers without a label. ' +
      'Without it the line is not printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Northfield Ltd.", printed in bold after "Buyer:". Without it only the label is printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, such as "Exampleland 00200 Test Springs, 240 Sample Avenue", which continues on the next ' +
      'line where it is too long. Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed after "Local tax number:". Without it the row is not ' +
      'printed, as for a private person.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer pays, such as "bank transfer", printed after "Payment via:". Without it neither is printed.',
  }),
  fulfilmentDate: dateSchema.optional().meta({
    description:
      'Day on which the goods or services were supplied, which decides the tax period, as YYYY-MM-DD. "2027-03-09" is ' +
      'printed as "2027.03.09." after "Delivered:". Without it neither is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD, printed after "Issued on:" like fulfilmentDate. Without it neither is ' +
      'printed; today is never filled in.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed after "Payment due on:" like fulfilmentDate. Without it neither ' +
      'is printed.',
  }),
  periodStart: dateSchema.optional().meta({
    description:
      'First day of the period that the invoice covers, as YYYY-MM-DD, for services that are settled by the period. With ' +
      '"2027-02-08" and the periodEnd "2027-02-21", "2027.02.08.-2027.02.21." is printed after "Supplied in period:", and ' +
      `"Settlement/payment by the period" at the right. Without it neither is printed. ${alsoChecked}it needs a periodEnd ` +
      'that is not earlier.',
  }),
  periodEnd: dateSchema.optional().meta({
    description: `Last day of the period, as YYYY-MM-DD; see periodStart. ${alsoChecked}it needs a periodStart.`,
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. Without items only the header of the table and the ' +
        'summary are printed.',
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
    title: 'Invoice / Nav Online / 0001',
    description:
      'Input document of the invoice or credit note that a free invoicing tool on the web makes for sole traders and ' +
      'small companies, as of 2026, printed on A4 with English labels. Everything that identifies the seller or the tool ' +
      'is a field. The net amount and the value added tax of a row are rounded half away from zero to the decimals of ' +
      'the currency, and all totals are sums of rounded amounts. Every page repeats the bottom, and the top with the ' +
      'logo, the title and the number. Only a top higher than a quarter of the page, as with a number of many lines, ' +
      'stands on the first page alone. Numbers are strings, so that they stay exact. Also checked, but not expressed in ' +
      'this JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of ' +
      'a surrogate pair), and the fields whose descriptions say so have rules that need more than one field. Those are ' +
      'checked only once all fields are valid by themselves. Not reported: of a key that is written twice in one ' +
      'object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the settings or each other. */
export function findProblems({ settings, items, ...fields }: InvoiceInput): FieldProblem[] {
  const isCredit = settings.kind === 'credit-note';
  const { periodStart, periodEnd } = fields;
  const problems: [boolean, FieldProblem][] = [
    [
      settings.electronic && isCredit,
      { path: ['settings', 'electronic'], message: 'Must be false: a credit note is not electronic' },
    ],
    [
      isFilled(fields.referenceNumber) && !isCredit,
      { path: ['referenceNumber'], message: 'Must be left out: only a credit note can have it' },
    ],
    [
      isFilled(fields.sellerCommunityVatNumber) && settings.design === 'earlier',
      { path: ['sellerCommunityVatNumber'], message: 'Must be left out unless the setting design is "newest"' },
    ],
    [
      periodStart === undefined && periodEnd !== undefined,
      { path: ['periodStart'], message: 'Must be filled in, because there is a periodEnd' },
    ],
    [
      periodStart !== undefined && periodEnd === undefined,
      { path: ['periodEnd'], message: 'Must be filled in, because there is a periodStart' },
    ],
    [
      // Dates in this format are in the order of the alphabet.
      periodStart !== undefined && periodEnd !== undefined && periodEnd < periodStart,
      { path: ['periodEnd'], message: 'Must not be earlier than periodStart' },
    ],
    ...items.flatMap((item, index) => findItemProblems(item, ['items', index])),
  ];
  return problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem);
}

function findItemProblems(
  { vatCode, vatCodeName, vatRate }: InvoiceInput['items'][number],
  path: readonly [string, number],
): [boolean, FieldProblem][] {
  const hasCode = isFilled(vatCode);
  return [
    [
      hasCode && vatRate !== undefined,
      { path: [...path, 'vatRate'], message: 'Must be left out when the item has a vatCode' },
    ],
    [
      !hasCode && isFilled(vatCodeName),
      { path: [...path, 'vatCodeName'], message: 'Must be left out unless the item has a vatCode' },
    ],
  ];
}

function isFilled(text: string): boolean {
  return text.trim() !== '';
}
