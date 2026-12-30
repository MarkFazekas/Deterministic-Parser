import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { barcodeText } from './barcode';
import { currencyCodes } from './currency';
import { defaultSettings, settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'libristo', version: '0001' };

const alsoChecked = 'Also checked, but not expressed in this JSON Schema: ';
const onlyInvoiceRule = `${alsoChecked}only an invoice can have it.`;
const orNoLine = 'Without it the line is not printed.';
const orOnlyLabel = 'Without it only the label is printed.';

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Clay teapot, blue glaze", printed in bold behind a small box. A line break (\\n) starts ' +
        'a new line. Without it only the box is printed.',
    }),
    code: z
      .string({ error: 'Must be text in quotes' })
      .regex(/^[\dA-Z-]{0,20}$/, { error: 'Must have only capital letters A to Z, digits and -, at most 20' })
      .default('')
      .meta({
        description:
          'Code by which the shop finds the item, such as "POT-0063-114", printed right behind the description, its ' +
          'last three characters larger and in bold. Only capital letters A to Z, digits and - are allowed, at most 20 ' +
          'of them. Without it nothing is printed there.',
      }),
    quantity: decimalSchema(6)
      .default('1')
      .meta({
        description:
          'How many pieces, such as "2". It is only printed and never multiplies the price; the sum of all quantities is ' +
          'printed above the table. Without it it is 1.',
      }),
    price: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Price of the whole row for all its pieces, such as "8640.50", printed as "8 640,50 Ft" in both columns of ' +
          'amounts, because the original has the same heading and amount in both. Without it the price is 0.',
      }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Teapot", "price": "5" }' },
);

const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount except the VAT summary, such as "HUF". Its sign, "Ft", "Kč" or ' +
      '"€", or its code is printed behind each amount. It decides the number of decimals: forints have two, as in ' +
      '"8 640,50 Ft". Only in forints is the total rounded to a multiple of 5, with a row for the difference.',
  }),
  settings: settingsSchema.default(defaultSettings).meta({ description: 'What the document is.' }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the shop, printed at the top left, as large as it fits into 112.5 x 37.5 points: a PNG or JPEG file as a ' +
      `data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". ${alsoChecked}the Base64 has padding and ` +
      'no line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 ' +
      'pixels wide and high. Without it the space stays empty.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "270063114", printed large at the top right after "#". Also part of ' +
      `the title of the PDF. Without it nothing is printed there. ${onlyInvoiceRule}`,
  }),
  orderNumber: z
    .string({ error: 'Must be text in quotes' })
    .regex(barcodeText, { error: 'Must have only capital letters A to Z, digits and -, at most 14' })
    .default('')
    .meta({
      description:
        'Number of the order, such as "3140063", printed above the items and beside it as a barcode of the type Code ' +
        '128. An invoice prints it also after "Order number:"; an order has it as its title after "#". An invoice sets ' +
        'the last three characters apart above the items, as in "3140 063". Only capital letters A to Z, digits and - ' +
        'are allowed, at most 14 of them. Without it neither it nor the barcode is printed.',
    }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day of the document, as YYYY-MM-DD, printed as "2027.03.09" after "Date of issue:". Without it only the label is ' +
      'printed; today is never filled in.',
  }),
  supplyDate: dateSchema.optional().meta({
    description:
      'Day on which the goods were supplied, as YYYY-MM-DD, printed like issueDate after "Date of supply:", and once ' +
      `more as the day of the exchange rate. ${orOnlyLabel} ${onlyInvoiceRule}`,
  }),
  sellerName: textSchema.default('').meta({
    description: `Name of the shop, such as "Kettle & Fern Ltd.", also part of the title of the PDF. ${orNoLine}`,
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the shop with the country, such as "14 Example Street\\n00014 Sample City\\nXX". A line break (\\n) ' +
      'starts a new line. Without it nothing is printed.',
  }),
  sellerCompanyNumber: textSchema.default('').meta({
    description: `Number of the shop in the register of companies, such as "00000014". ${orOnlyLabel}`,
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description: `Tax number of the shop, such as "XX00000014". ${orOnlyLabel}`,
  }),
  sellerRegistration: textSchema.default('').meta({
    description:
      'Small note about the shop, such as its place in a register or "Member 14 of the Guild", printed in italics ' +
      `below its tax number. ${orNoLine}`,
  }),
  buyerName: textSchema.default('').meta({
    description: `Name of the buyer, such as "Northfield Test Museum", printed below "Buyer:". ${orNoLine}`,
  }),
  buyerAddress: textSchema.default('').meta({
    description: 'Address of the buyer, written like sellerAddress. Without it nothing is printed.',
  }),
  buyerCompanyNumber: textSchema.default('').meta({
    description:
      'Number of the buyer in the register of companies, such as "00-00-000200". Without it only the label is printed, ' +
      'as in the original.',
  }),
  buyerTaxNumber: textSchema.default('').meta({
    description: `Tax number of the buyer, such as "XX00000200". ${orOnlyLabel}`,
  }),
  recipientName: textSchema.default('').meta({
    description:
      'Name of the one who gets the parcel, such as "Casey Example", printed below "Deliver to:" and once more above ' +
      'the items. It is not taken from the buyer. Without it nothing is printed at either place.',
  }),
  recipientAddress: textSchema.default('').meta({
    description: 'Address for the parcel, written like sellerAddress. Without it nothing is printed.',
  }),
  shareNote: textSchema.default('').meta({
    description:
      'Short text about the social networks of the shop, such as "Water first, leaves second.", printed in bold at the ' +
      'right below three round pictures. Without it and shareTag the pictures are not printed either.',
  }),
  shareTag: textSchema.default('').meta({
    description: `Tag for these networks, such as "#fern-friday", printed below shareNote. ${orNoLine}`,
  }),
  packingCode: textSchema.default('').meta({
    description:
      'Code of the shop for how or where the parcel is packed, such as "Shelf C", printed in bold above the items ' +
      'behind the number of pieces. Without it nothing is printed there.',
  }),
  carrierCode: textSchema.default('').meta({
    description:
      'Code of the shop for the carrier, such as "BIKE-7", printed above the items before the order number. Without it ' +
      'nothing is printed there.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one row for each item, in this order. Shipping, a discount and the rounding are not items; they ' +
        'follow in rows of their own. Without items the table has only its header and those rows.',
    }),
  shipping: decimalSchema(9)
    .optional()
    .meta({
      description:
        'Price of the delivery, such as "1450", printed after the items in the row "Shipping". Without it there is no ' +
        'such row.',
    }),
  shippingMethod: textSchema.default('').meta({
    description:
      'Who delivers the parcel, such as "Bicycle courier", printed after "Shipping -". Without it only "Shipping" is ' +
      `printed. ${alsoChecked}it needs a shipping price, which can be 0.`,
  }),
  discount: decimalSchema(9)
    .optional()
    .meta({
      description:
        'What is taken off the price of the whole document, without a sign, such as "630", printed with a minus in the ' +
        'row "Discount". Without it there is no such row.',
    }),
  vatCurrency: z
    .enum(currencyCodes, { error: 'Must be the code of an active currency, such as "CZK"' })
    .optional()
    .meta({
      description:
        'ISO 4217 code of the currency in which the shop pays its tax, such as "CZK". The VAT summary is printed in it. ' +
        `Without it the summary has the currency of the document. ${alsoChecked}it needs an exchangeRate, and only an ` +
        'invoice can have it.',
    }),
  exchangeRate: decimalSchema(6)
    .refine((rate) => !/^[0.]+$/.test(rate), { error: 'Must be more than 0' })
    .optional()
    .meta({
      description:
        'How much of vatCurrency one unit of the currency is worth, such as "0.0712", printed below the amount to pay with ' +
        `six decimals and a point, as in "0.071200 Kč / 1 Ft". ${alsoChecked}it is more than 0, it needs a vatCurrency, ` +
        'and only an invoice can have it.',
    }),
  vatNote: textSchema.default('').meta({
    description:
      'Why no VAT is charged, such as "Farm gate scheme 7.", printed in italics ' +
      `below the VAT summary. ${orNoLine} ${onlyInvoiceRule}`,
  }),
  email: textSchema.default('').meta({
    description:
      'Email address of the shop, such as "kettle@example.com", printed at the bottom right of every page. Keep it, ' +
      'phone and website to three lines together. Without it nothing is printed there.',
  }),
  phone: textSchema.default('').meta({
    description:
      'Phone number of the shop, such as "+00 555 0114", printed beside the email address. Without it nothing is ' +
      'printed there.',
  }),
  website: textSchema.default('').meta({
    description:
      'Web address of the shop, such as "www.example.com", printed as the last text at the bottom right. Without it ' +
      'nothing is printed there.',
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
    title: 'Invoice / Libristo / 0001',
    description:
      'Input document of the invoice or the order confirmation that a web shop sends for goods to a business in another ' +
      'country, as of 2025 and 2026, printed on A4 with English labels. Everything that identifies the shop is a field. ' +
      'The shop charges no VAT: every row has the rate 0 %, all totals are without VAT, and an invoice says that its ' +
      'whole total was paid in advance. Each price is rounded half away from zero to the decimals of the currency, and ' +
      'the total is their sum with the shipping, less the discount; in forints it is then rounded to the nearest ' +
      'multiple of 5, and the row "Rounding" has the difference. For the VAT summary, each row is converted with ' +
      'exchangeRate and rounded, and the results are added up, so the summary can differ a little from the converted ' +
      'total. Numbers are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no ' +
      'text contains control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), ' +
      'and the fields whose descriptions say so have rules of their own. Those between several fields are checked only ' +
      'once all fields are valid by themselves. Not reported: of a key that is written twice in one object, only the ' +
      'last value counts.',
  });

/** A validated input document, with a default for each setting, text and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/**
 * Finds the values that do not fit the kind of the document or each other. Each problem is at a value that is there, so
 * that the form can calculate without it.
 */
export function findProblems(input: InvoiceInput): FieldProblem[] {
  const { settings, invoiceNumber, supplyDate, vatCurrency, exchangeRate, vatNote } = input;
  const problems: [boolean, FieldProblem][] =
    settings.kind === 'order'
      ? Object.entries({ invoiceNumber, supplyDate, vatCurrency, exchangeRate, vatNote }).map(([field, value]) => [
          isFilled(value),
          { path: [field], message: 'Must be left out: only an invoice can have it' },
        ])
      : [
          [
            vatCurrency !== undefined && exchangeRate === undefined,
            { path: ['vatCurrency'], message: 'Must be left out unless there is an exchangeRate' },
          ],
          [
            vatCurrency === undefined && exchangeRate !== undefined,
            { path: ['exchangeRate'], message: 'Must be left out unless there is a vatCurrency' },
          ],
        ];
  problems.push([
    input.shipping === undefined && isFilled(input.shippingMethod),
    { path: ['shippingMethod'], message: 'Must be left out unless there is a shipping price, which can be 0' },
  ]);
  return problems.filter(([isWrong]) => isWrong).map(([, problem]) => problem);
}

function isFilled(text = ''): boolean {
  return text.trim() !== '';
}
