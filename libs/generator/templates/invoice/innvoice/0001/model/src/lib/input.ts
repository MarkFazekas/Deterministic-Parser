import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'innvoice', version: '0001' };

const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Box kite, 90 cm". A line break (\\n) starts a new line. Without it the cell has only ' +
        'the note.',
    }),
    note: textSchema.default('').meta({
      description:
        'More about the item, such as "with a spare tail", printed in italics below the description. A line break (\\n) ' +
        'starts a new line. Without it nothing is printed there.',
    }),
    quantity: decimalSchema(6).default('1').meta({
      description: 'How many are sold, such as "2" or "1.5", printed as "2" and "1,5". Without it it is 1.',
    }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "pcs". The column is narrow. Without it the cell is empty.',
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "4350", printed with at least two decimals as "4 350,00". Without it the ' +
          'price is 0.',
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
        'Short code of an item without value added tax, such as "KTX", printed instead of a rate as "0% - KTX". Keep it ' +
        'to three or four letters. Without it the rate is printed.',
    }),
    vatCodeName: textSchema.default('').meta({
      description:
        'What vatCode means, such as "No tax on school kites", printed below the total as "0% - KTX: No tax on school ' +
        `kites", once for all items that share both. Without it the line is not printed. ${alsoChecked}it needs a ` +
        'vatCode.',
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
      'behind every amount of the summary, but not in the rows of the items. It decides the number of decimals: ' +
      'forints have none, as in "64 500 Ft", and euros have two, as in "64 500,00 €".',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What the document is for and whether it is paid. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left of the first page, as large as it fits into 172.5 x 57.5 points: a ' +
      'PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
      'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the ' +
      'type that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it the space stays ' +
      'empty.',
  }),
  documentNumber: textSchema.default('').meta({
    description:
      'Number that identifies the document, such as "2027/000417", printed large at the top right and at the bottom of ' +
      'every page, and in a proforma also below the total as "Proforma: 2027/000417". Also part of the title of the ' +
      'PDF. Without it only its label is printed.',
  }),
  proformaNumber: textSchema.default('').meta({
    description:
      'Number of the proforma that this invoice follows, such as "630014", printed below the total as "Issued on the ' +
      `basis of proforma 630014.". Without it the line is not printed. ${alsoChecked}only an invoice can have it.`,
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, such as "High Wind Kite Loft", printed in bold in the left box. Also part of the title of the ' +
      'PDF. Without it the line is not printed.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, such as "Sample City\\n14 Example Street\\n00014". A line break (\\n) starts a new line; ' +
      'the originals have the town, the street and the postal code below each other. Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the seller, such as "00000014-0-00", printed after "Tax number:". Without it the line is not printed.',
  }),
  sellerEuVatNumber: textSchema.default('').meta({
    description:
      'Tax number of the seller for trade within the European Union, such as "XX00000014", printed after "EU tax ' +
      'number:". Without it the line is not printed.',
  }),
  bankAccount: textSchema.default('').meta({
    description:
      'Bank account of the seller, such as "XX00 00000000-00000014", printed after "Bank account number:". Without it ' +
      'the line is not printed.',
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
      'How the customer pays, such as "bank transfer", printed below "Payment method". Without it only the label is ' +
      'printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD, printed as "2027.03.18." below "Invoice date". Without it only the label is ' +
      'printed; today is never filled in.',
  }),
  fulfilmentDate: dateSchema.optional().meta({
    description:
      'Day on which the goods or services were supplied, which decides the tax period, as YYYY-MM-DD, printed like ' +
      `issueDate below "Date of supply". Without it only the label is printed. ${alsoChecked}only an invoice can have ` +
      'it; a proforma has no label for it either.',
  }),
  dueDate: dateSchema.optional().meta({
    description:
      'Last day for the payment, as YYYY-MM-DD, printed like issueDate below "Payment due". Without it only the label ' +
      'is printed.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one row for each item, in this order. Without items only the header of the table and the totals ' +
        'are printed.',
    }),
  note: textSchema.default('').meta({
    description:
      'Free text below the total, such as "Dry the kite before you fold it.", in an invoice after an empty line. A line ' +
      'break (\\n) starts a new line, and empty lines before, within and after the text are kept. Without it nothing is printed ' +
      'there.',
  }),
  softwareNote: textSchema.default('').meta({
    description:
      'What the invoicing service says about itself, such as "Made with Example Billing (billing.example.com)", printed ' +
      'at the bottom left of every page. Keep it to two lines. Without it nothing is printed there.',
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
    title: 'Invoice / Innvoice / 0001',
    description:
      'Input document of the electronic invoice or the proforma that an invoicing service makes for its users, as of ' +
      '2021 to 2025, printed on A4 with English labels. Everything that identifies the seller or the service is a ' +
      'field. The net amount and the value added tax of a row are each rounded half away from zero to the decimals of ' +
      'the currency, and all totals are sums of these rounded amounts. The total is also printed in English words, in ' +
      'small letters and without the currency; decimals follow as a fraction, as in "sixty-three 50/100". Numbers are ' +
      'strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no text contains control ' +
      'characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and the fields whose ' +
      'descriptions say so have rules of their own. Those are checked only once all fields are valid by themselves. ' +
      'Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the kind of the document or each other. */
export function findProblems({ settings, proformaNumber, fulfilmentDate, items }: InvoiceInput): FieldProblem[] {
  const isProforma = settings.kind === 'proforma';
  const onlyInvoice = 'Must be left out: only an invoice can have it';
  const problems: [boolean, FieldProblem][] = [
    [
      isProforma && settings.paid,
      { path: ['settings', 'paid'], message: 'Must be false: only an invoice can be paid' },
    ],
    [isProforma && isFilled(proformaNumber), { path: ['proformaNumber'], message: onlyInvoice }],
    [isProforma && fulfilmentDate !== undefined, { path: ['fulfilmentDate'], message: onlyInvoice }],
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
