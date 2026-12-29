import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { barcodeText } from './barcode';
import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'netfone', version: '0001' };

const imageRule =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';
const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';
const orNoLine = 'Without it the line is not printed.';
const orEmptyCell = 'Without it the cell has only its label.';

/** A decimal number that can be negative. */
const signedDecimalSchema = z
  .string({ error: 'Must be a decimal number in quotes, such as "-1249.50"' })
  .regex(/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/, {
    error: 'Must be a number such as 1249.50 or -1249.50, without thousands separator',
    abort: true,
  })
  .regex(/^-?\d{1,9}(?:\.\d{1,6})?$/, { error: 'Must have at most 9 digits before the point and 6 after it' });

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is charged, such as "Rental of a desk phone, May". A line break (\\n) starts a new line. Without it only ' +
        'the numbers are printed.',
    }),
    vatRate: decimalSchema(3).default('0').meta({
      description:
        'Value added tax of the item in percent, such as "20", printed without the sign. Without it it is 0.',
    }),
    quantity: signedDecimalSchema.optional().meta({
      description:
        'How many are charged, such as "2", or "-1" to take one back. Without it it is the duration in minutes, ' +
        'rounded to hundredths, and without a duration it is 1.',
    }),
    unit: textSchema.default('').meta({
      description:
        'Unit of the quantity or of the duration, such as "pcs" or "min", printed behind it. Without it only the ' +
        'number is printed.',
    }),
    duration: textSchema
      .regex(/^\s*(?:\d{1,6}:[0-5]\d\s*)?$/, { error: 'Must be minutes and seconds, such as "4:30"' })
      .default('')
      .meta({
        description:
          'Minutes and seconds of the calls that are charged, such as "4:30", printed instead of the quantity. The ' +
          'amount still comes from the quantity, if there is one: give it when each call was rounded by itself, so ' +
          'that the sum differs a little from the duration. Without it the quantity is printed.',
      }),
    unitCost: signedDecimalSchema.default('0').meta({
      description:
        'Net price of one unit, such as "48.5", or with a minus for a discount, such as "-48.5". Printed with all its ' +
        'decimals. Without it the price is 0.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

const sectionSchema = z.strictObject(
  {
    contractNumber: textSchema.default('').meta({
      description:
        'Number of a contract that starts with this section, such as "C-2027-14", printed in bold after "Contract". Its ' +
        'subtotal follows after the last section before the next contract. Leave it out in the other sections of the ' +
        'same contract.',
    }),
    contractName: textSchema.default('').meta({
      description:
        'Name of the contract, such as "Office Basic", printed behind its number but not in the subtotal. Without it ' +
        `only the number is printed. ${alsoChecked}it needs a contractNumber.`,
    }),
    phoneNumber: textSchema.default('').meta({
      description:
        'Phone number, or another connection, that starts with this section, such as "000000014", printed in bold after ' +
        '"Phone number:". Its subtotal follows after the last section before the next phone number or contract. Leave ' +
        'it out in the other sections of the same phone number.',
    }),
    name: textSchema.default('').meta({
      description:
        'Name of the group of items, such as "Equipment", printed in bold above them. It has no subtotal. Without it the ' +
        'items follow directly and stand further to the left.',
    }),
    items: z.array(itemSchema, { error: 'Must be a list of items in square brackets' }).default([]).meta({
      description: 'What is charged in this section, in this order. Without items only its headings are printed.',
    }),
  },
  { error: 'Must be a section in curly brackets, such as { "name": "Equipment", "items": [] }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "HUF". Its sign, "Ft" or "€", or its code is printed in ' +
      'the header of the table, in the tax summary and behind the total in words. The amounts of an item are rounded ' +
      'to its decimals. In HUF the total is rounded to whole forints, and the row "Rounding difference" prints what ' +
      'that changes, if anything.',
  }),
  settings: settingsSchema.default(defaultSettings).meta({
    description: 'What is printed besides the fields. A setting that is left out keeps its default.',
  }),
  customerNumber: textSchema
    .max(30, { error: 'Must have at most 30 characters, because it stands above the frame of every page' })
    .default('')
    .meta({
      description:
        'Number of the customer at the seller, such as "700014", printed at the top left of every page and in the first ' +
        'cell above the table. Without it only the cell keeps its label.',
    }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "2027/K-417", printed in the last cell above the table. Also part of ' +
      `the title of the PDF. ${orEmptyCell}`,
  }),
  supplyDate: dateSchema.optional().meta({
    description:
      'Day that decides the tax period, as YYYY-MM-DD, printed as "2027.03.09" below "Date of supply". ' +
      'Without it the cell has only its label.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the invoice, as YYYY-MM-DD, printed as "2027.03.09" below "Invoice date". Without it the cell has only ' +
      'its label; today is never filled in.',
  }),
  dueDate: dateSchema.optional().meta({
    description: `Last day for the payment, as YYYY-MM-DD, printed as "2027.03.09" below "Payment due". ${orEmptyCell}`,
  }),
  paymentMethod: textSchema.default('').meta({
    description: `How the customer pays, such as "Standing order", printed below "Payment method". ${orEmptyCell}`,
  }),
  barcode: z
    .string({ error: 'Must be text in quotes' })
    .regex(barcodeText, { error: 'Must have only digits, at most 26' })
    .default('')
    .meta({
      description:
        'Digits printed as a barcode of the type Code 128 below the customer, such as "170001420270309": in the ' +
        'originals a 1, the customer number, and the invoice date without separators. The digits themselves are not ' +
        'printed. Without it its space stays empty.',
    }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 180.2 points wide and 56.7 high, which it fills as far as ' +
      `its proportions allow: ${imageRule} Without it the space stays empty.`,
  }),
  sellerName: textSchema.default('').meta({
    description: `Name of the seller, such as "Brightwater Networks Ltd.", also part of the title of the PDF. ${orNoLine}`,
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, such as "00014 Sample City, 14 Example Street". A line break (\\n) starts a new line. ' +
      'Without it nothing is printed.',
  }),
  sellerBank: textSchema.default('').meta({
    description: `Bank of the seller, such as "Example Bank", printed after "Bank:". ${orNoLine}`,
  }),
  sellerAccount: textSchema.default('').meta({
    description: `Number of the seller's bank account, such as "00000000-00000014", printed in a line without a label. ${orNoLine}`,
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description: `Tax number of the seller, such as "00000014-0-00", printed after "Tax number:". ${orNoLine}`,
  }),
  sellerPhone: textSchema.default('').meta({
    description:
      'Phone number for questions, such as "+000000000014", printed after "Phone:". Without it, the email address and ' +
      'the website, the heading "Contact:" is left out too.',
  }),
  sellerEmail: textSchema.default('').meta({
    description: `Email address for questions, such as "help@example.com", printed after "E-mail:". ${orNoLine}`,
  }),
  sellerWebsite: textSchema.default('').meta({
    description: `Website of the seller, such as "www.example.com", printed after "Web:". ${orNoLine}`,
  }),
  customerName: textSchema.default('').meta({
    description: `Name of the customer, such as "Northfield Test Industries Ltd.", printed after "Buyer:". ${orNoLine}`,
  }),
  customerAddress: textSchema.default('').meta({
    description: 'Address of the customer, written like sellerAddress. Without it nothing is printed.',
  }),
  customerTaxNumber: textSchema.default('').meta({
    description: `Tax number of the customer, such as "00000200-0-00", printed after "Tax number:". ${orNoLine}`,
  }),
  mailingAddress: textSchema.default('').meta({
    description:
      'Name and address for the window of an envelope, printed below the barcode. A line break (\\n) starts a new line. ' +
      'It is not taken from the fields of the customer. Without it nothing is printed there.',
  }),
  sections: z
    .array(sectionSchema, { error: 'Must be a list of sections in square brackets' })
    .default([])
    .meta({
      description:
        'What is charged, in groups. A section can start a contract, a phone number within it, or both, and those last ' +
        'until the next one starts. The subtotals are calculated. Without sections only the header of the table and ' +
        'the totals are printed.',
    }),
  notice: textSchema.default('').meta({
    description:
      'News for the customers, such as "Our office is closed on 6 May.", printed in bold and centred below the amount to ' +
      'pay. Without it nothing is printed there.',
  }),
  legalNotes: textSchema.default('').meta({
    description:
      'What the seller has to say about the invoice, such as the law that it follows or the program that made it, ' +
      'printed very small at the end. A line break (\\n) starts a new line. Without it nothing is printed there.',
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
    title: 'Invoice / Netfone / 0001',
    description:
      'Input document of the monthly invoice of a telephone company, as of 2023 and 2024, printed on A4 with English ' +
      'labels. Everything that identifies the company is a field. The items stand in sections, which belong to ' +
      'contracts and phone numbers with subtotals. The net amount of an item is its price times its quantity; this and ' +
      'its value added tax are rounded half away from zero, and the subtotals are sums of rounded amounts. Below them, ' +
      'each printed total is rounded by itself, so in forints the net amount and the tax can differ by 1 from the ' +
      'gross amount. When the total is negative, the amount to pay is 0. The total is also printed in English words. ' +
      'Numbers are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no text ' +
      'contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and ' +
      'the fields whose descriptions say so have rules of their own. Those are checked only once all fields are valid ' +
      'by themselves. Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit each other. */
export function findProblems({ sections }: InvoiceInput): FieldProblem[] {
  return sections
    .map(({ contractNumber, contractName }, index) => ({
      isWrong: contractNumber.trim() === '' && contractName.trim() !== '',
      problem: {
        path: ['sections', index, 'contractName'],
        message: 'Must be left out unless the section has a contractNumber',
      },
    }))
    .filter(({ isWrong }) => isWrong)
    .map(({ problem }) => problem);
}
