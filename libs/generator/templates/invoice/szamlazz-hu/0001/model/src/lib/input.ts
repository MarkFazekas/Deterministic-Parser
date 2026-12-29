import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'szamlazz-hu', version: '0001' };

/** The colour that the service gives a document whose seller has chosen none. */
export const defaultAccentColor = '#00adef';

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
      description: 'What is sold, such as "Garden bench". Without it the cell is empty.',
    }),
    note: textSchema.default('').meta({
      description:
        'More about the item, such as "Oak, oiled", printed in small letters below its row, over the whole width of ' +
        'the table. A line break (\\n) starts a new line. Without it nothing is printed.',
    }),
    quantity: signedSchema(6)
      .default('1')
      .meta({
        description:
          'How many are sold, such as "2", or "-2" in a credit note, which makes every amount of the row negative. ' +
          'Without it the quantity is 1.',
      }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "pcs", printed behind it. Without it only the number is printed.',
    }),
    unitCost: signedSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "5118.1102", or "-500" for a discount. Printed with all its decimals, without ' +
          'zeros at the end. The net amount of the row is this price times the quantity, rounded to the decimals of the ' +
          'currency. Without it the price is 0.',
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
        'Short code printed instead of a rate for an item without value added tax, such as "ABR". Keep it to three or ' +
        'four letters. Without it the rate is printed.',
    }),
    vatCodeName: textSchema.default('').meta({
      description:
        'What vatCode means, such as "Arbour relief", printed below the totals. Items with the same meaning ' +
        `share a line there. Without it the code is printed there too. ${alsoChecked}it needs a vatCode.`,
    }),
    vat: signedSchema(12)
      .optional()
      .meta({
        description:
          'Value added tax of the whole row, such as "1024", for an amount that differs from the calculated one by its ' +
          'rounding. Some sellers start from the gross price. Without it the tax is calculated from the exact net ' +
          `amount and rounded. ${alsoChecked}it is left out when the item has a vatCode.`,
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
      'ISO 4217 code of the currency of every amount, such as "HUF". It is printed only behind the total. It decides ' +
      'the number of decimals: forints have none, as in "64 500", and euros have two, as in "64 500,00".',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and how it looks. Each setting that is left out keeps its default.',
  }),
  accentColor: z
    .string({ error: 'Must be text in quotes' })
    .regex(/^#[\da-f]{6}$/i, { error: 'Must be a colour such as "#525f7f"' })
    .default(defaultAccentColor)
    .meta({
      description:
        'Colour of the lines, the due date and the total, as "#" and six hexadecimal digits. White letters stand on it, ' +
        `so it should be dark enough. Without it the colour is light blue, "${defaultAccentColor}".`,
    }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 90.7 points wide and 56.7 high, which it fills as far as ' +
      `its proportions allow: ${imageRule} Without it a square in the accent colour with the first letter of ` +
      'sellerName is printed.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "Brightwater Garden Goods", printed in bold at the top. Also part of the title of ' +
      'the PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "00014 Sample City\\n14 Example ' +
      'Street". Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'Tax numbers of the seller, such as "00000014-0-00, EX00000014", printed after "Tax number:". Without it the ' +
      'line is not printed.',
  }),
  sellerMailingAddress: textSchema.default('').meta({
    description:
      'Address for letters, such as "00014 Sample City, Mailbox 14", printed at the bottom of every page after "Mail ' +
      'to:". Keep it to ten lines: a longer one covers the items. Without it the line is not printed.',
  }),
  sellerPhone: textSchema.default('').meta({
    description:
      'Phone number of the seller, such as "+000000000014", printed after "Phone:": below the mailing address, or, if ' +
      'there is none, below the tax number at the top. Without it the line is not printed.',
  }),
  bankName: textSchema.default('').meta({
    description:
      'Bank of the seller, such as "Example Bank (fictional)", printed at the top right after "Bank name:". Without it ' +
      'the line is not printed.',
  }),
  bankAccount: textSchema.default('').meta({
    description:
      'Number of the bank account, such as "00000000-00000014", printed after "Account number:". Without it the line ' +
      'is not printed.',
  }),
  documentNumber: textSchema.default('').meta({
    description:
      'Number that identifies the document, such as "BW-2027-417", printed at the right below the title after ' +
      '"Number:". Also part of the title of the PDF. Without it the line is not printed.',
  }),
  referenceNumber: textSchema.default('').meta({
    description:
      'Number of the document that this one follows, such as "BW-2027-398", printed as a part of the title: a credit ' +
      'note has "BW-2027-398 CREDIT NOTE", and an invoice "INVOICE BASED ON PROFORMA BW-2027-398". Without it the ' +
      `title has no number. ${alsoChecked}only an invoice or a credit note can have it.`,
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Northfield Ltd.", printed in bold below "BUYER:". Without it the line is not printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, printed in bold, with a line break (\\n) between the lines, such as "00200 Test ' +
      'Springs\\n240 Sample Avenue". Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "00000200-0-00", printed after "Tax number:". Without it the line is not ' +
      'printed, as for a private person.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer pays, such as "bank transfer", printed after "Payment method:". Without it the line is not printed.',
  }),
  orderNumber: textSchema.default('').meta({
    description:
      'Number of the order, such as "W-20417", printed after "Order number:". Without it the line is not printed.',
  }),
  fulfilmentDate: dateSchema.optional().meta({
    description:
      'Day on which the goods or services were supplied, which decides the tax period, as YYYY-MM-DD. "2027-03-09" is ' +
      'printed as "2027.03.09." after "Date of supply:". Without it the line is not printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD, printed after "Date of issue:" like fulfilmentDate. Without it the line is ' +
      'not printed; today is never filled in.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed after "Payment due:" on the accent colour, like ' +
      'fulfilmentDate. Without it the coloured line is not printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. A discount is an item with a negative unitCost. ' +
        'Without items only the header of the table and the totals are printed.',
    }),
  comment: textSchema.default('').meta({
    description:
      'Text below the total, such as "The gate squeaks.\\nPlease ring twice.". A line break (\\n) starts a new ' +
      'paragraph, and an empty line stays empty. Without it nothing is printed.',
  }),
  serviceNote: textSchema.default('').meta({
    description:
      'What the invoicing service says about itself at the bottom of every page, such as "Example Billing lives in Sample City.". ' +
      'Without it the line is not printed.',
  }),
  serviceLogo: logoSchema.optional().meta({
    description:
      'Logo of the invoicing service, printed at the bottom right of every page, at most 113.4 points wide and 15.8 ' +
      `high, or 36.3 wide and 38.7 high with the setting design "earlier": ${imageRule} Without it the space stays empty.`,
  }),
  serviceName: textSchema.default('').meta({
    description:
      'Name of the invoicing service, such as "EXAMPLE BILLING", printed in large letters at the bottom right of every ' +
      `page. Without it the line is not printed. ${alsoChecked}only the setting design "earlier" has it.`,
  }),
  serviceSlogan: textSchema.default('').meta({
    description:
      'Slogan of the invoicing service, such as "UPHILL ALL THE WAY", printed below serviceName with wide gaps. Without ' +
      `it the line is not printed. ${alsoChecked}only the setting design "earlier" has it.`,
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
    title: 'Invoice / Szamlazz Hu / 0001',
    description:
      'Input document of the invoice, proforma, credit note or advance invoice that an invoicing service makes for its ' +
      'users, as of 2026, printed on A4 with English labels. Everything that identifies the seller or the service is a ' +
      'field. The net amount and the value added tax of a row are rounded half away from zero to the decimals of the ' +
      'currency, and all totals are sums of rounded amounts. Every page repeats the bottom, and the top with the seller, the title ' +
      'and the number. Only a top higher than a quarter of the page, as with a title of four lines or ten lines of ' +
      'address, stands on the first page alone. Numbers are strings, so that they stay exact. Also checked, but not expressed in this JSON ' +
      'Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair), and the fields whose descriptions say so have rules that need more than one field. Those are ' +
      'checked only once all fields are valid by themselves. Not reported: of a key that is written twice in one ' +
      'object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the settings or each other. */
export function findProblems({ settings, items, ...fields }: InvoiceInput): FieldProblem[] {
  const canFollow = settings.kind === 'invoice' || settings.kind === 'credit-note';
  const kindMessage = 'only an invoice or a credit note can have it';
  const earlierMessage = 'Must be left out unless the setting design is "earlier"';
  const problems: [boolean, FieldProblem][] = [
    [
      settings.electronic && !canFollow,
      { path: ['settings', 'electronic'], message: 'Must be false: only an invoice or a credit note is electronic' },
    ],
    [
      isFilled(fields.referenceNumber) && !canFollow,
      { path: ['referenceNumber'], message: `Must be left out: ${kindMessage}` },
    ],
    ...(['serviceName', 'serviceSlogan'] as const).map((field): [boolean, FieldProblem] => [
      isFilled(fields[field]) && settings.design !== 'earlier',
      { path: [field], message: earlierMessage },
    ]),
    ...items.flatMap((item, index) => findItemProblems(item, ['items', index])),
  ];
  return problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem);
}

function findItemProblems(
  { vatCode, vatCodeName, vatRate, vat }: InvoiceInput['items'][number],
  path: readonly [string, number],
): [boolean, FieldProblem][] {
  const hasCode = isFilled(vatCode);
  const message = 'Must be left out when the item has a vatCode';
  return [
    [hasCode && vatRate !== undefined, { path: [...path, 'vatRate'], message }],
    [hasCode && vat !== undefined, { path: [...path, 'vat'], message }],
    [
      !hasCode && isFilled(vatCodeName),
      { path: [...path, 'vatCodeName'], message: 'Must be left out unless the item has a vatCode' },
    ],
  ];
}

function isFilled(text: string): boolean {
  return text.trim() !== '';
}
