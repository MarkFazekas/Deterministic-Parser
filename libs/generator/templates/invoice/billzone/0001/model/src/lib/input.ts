import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'billzone', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Bicycle storage". Long names break into several lines. Without it the cell is empty.',
    }),
    quantity: decimalSchema(6).default('1').meta({
      description: 'How many are sold, such as "2" or "1.5". Without it the quantity is 1.',
    }),
    unit: textSchema.default('').meta({
      description: 'Unit of the quantity, such as "Month", in a column of its own. Without it the cell is empty.',
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "1250.4", printed as "1,250.40". It has at least the decimals of the currency. ' +
          'The net amount of the row is this price times the quantity, rounded to the decimals of the currency. Without ' +
          'it the price is 0.',
      }),
    vatRate: decimalSchema(3).default('0').meta({
      description: 'Value added tax of the item in percent, such as "20", printed as "20%". Without it the rate is 0.',
    }),
    vatCode: textSchema.default('').meta({
      description:
        'Short code for the kind of the tax, such as "K1", printed in brackets behind the rate, as in "20% (K1)". Keep ' +
        'it to three letters. Items with the same rate and code share a row of the summary. Without it only the rate ' +
        'is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** The input document of this template version. */
export const invoiceInputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
      description:
        'ISO 4217 code of the currency of every amount, such as "HUF", printed in the table headers and behind the ' +
        'total. It decides the number of decimals. Forints have two in the items, as in "1,250.40", and none in the ' +
        'summary and the total, as in "1,250".',
    }),
    logo: logoSchema.optional().meta({
      description:
        'Logo of the seller, printed below the title at the left, as large as it fits into 135 x 54 points: a PNG or ' +
        'JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not ' +
        'expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the ' +
        'type that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it the space stays ' +
        'empty.',
    }),
    sellerName: textSchema.default('').meta({
      description:
        'Name of the seller, such as "Saddle & Spoke Ltd.", printed in bold at the top right below "Issuer" and again ' +
        'at the bottom of every page. Also part of the title of the PDF. Without it the lines are not printed.',
    }),
    sellerAddress: textSchema.default('').meta({
      description:
        'Address of the seller, with a line break (\\n) between the lines, such as "00063 Sample City,\\n63 Example ' +
        'Street". The bottom of every page has it in one line, so the original ends the first line with a comma. ' +
        'Without it nothing is printed.',
    }),
    sellerWebsite: textSchema.default('').meta({
      description:
        'Website of the seller, such as "spoke.example.com", printed below the address, and with a semicolon at the ' +
        'bottom of every page. Without it nothing is printed.',
    }),
    sellerTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the seller, such as "00000063-0-00", printed without a label. Without it the line is not printed.',
    }),
    sellerEuVatNumber: textSchema.default('').meta({
      description:
        'EU VAT number of the seller, such as "EX00000063", printed without a label. Without it the line is not printed.',
    }),
    paymentMethod: textSchema.default('').meta({
      description:
        'How the customer pays, such as "CARD", printed below "Payment Information". With a bankName the line is ' +
        '"CARD - Example Bank". Without both the line is not printed.',
    }),
    bankName: textSchema.default('').meta({
      description:
        'Bank of the seller, such as "Example Bank", printed behind paymentMethod and at the bottom of every page. ' +
        'Without it nothing is printed.',
    }),
    bankAccount: textSchema.default('').meta({
      description:
        'Number of the bank account, such as "00000000-00000063", printed below paymentMethod and at the bottom of ' +
        'every page. Without it nothing is printed.',
    }),
    iban: textSchema.default('').meta({
      description:
        'IBAN of the bank account, such as "EX00 0000 0063", printed below bankAccount, and after ' +
        '"IBAN:" at the bottom of every page. Without it nothing is printed.',
    }),
    swiftCode: textSchema.default('').meta({
      description:
        'SWIFT code of the bank, such as "EXAMPLE0", printed below iban, and after "SWIFT:" at the bottom of every ' +
        'page. Without it nothing is printed.',
    }),
    customerName: textSchema.default('').meta({
      description:
        'Name of the customer, such as "Northfield Test Industries Inc.", printed in bold below "Customer". Without it ' +
        'the line is not printed.',
    }),
    customerAddress: textSchema.default('').meta({
      description:
        'Address of the customer, with a line break (\\n) between the lines, such as "00200 Test Springs\\n200 Sample ' +
        'Avenue". Without it nothing is printed.',
    }),
    customerTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the customer, such as "00000200-0-00", printed after "VAT registration No. / Group ' +
        'identification No.". Without it the line is not printed.',
    }),
    customerEuVatNumber: textSchema.default('').meta({
      description:
        'EU VAT number of the customer, such as "EX00000200", printed after "EU VAT number". Without it the line is ' +
        'not printed.',
    }),
    partnerCode: textSchema.default('').meta({
      description:
        'Number that the seller gave the customer, such as "P-0417", printed after "Partner code". Without it the line ' +
        'is not printed.',
    }),
    invoiceNumber: textSchema.default('').meta({
      description:
        'Number that identifies the invoice, such as "SP-2027-063", printed after "Invoice No.". Also part of the ' +
        'title of the PDF. Without it the line is not printed.',
    }),
    issueDate: dateSchema.optional().meta({
      description:
        'Day of the invoice, as YYYY-MM-DD. "2027-03-09" is printed as "2027. Mar 09." after "Invoice date". Without it ' +
        'the line is not printed; today is never filled in.',
    }),
    fulfilmentDate: dateSchema.optional().meta({
      description:
        'Day on which the goods or services were supplied, as YYYY-MM-DD, printed after "Delivery date" like issueDate. ' +
        'Without it the line is not printed.',
    }),
    dueDate: dateSchema.optional().meta({
      description:
        'Last day for the payment, as YYYY-MM-DD, printed after "Payment due" like issueDate. Without it the line is ' +
        'not printed.',
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What is sold, one table row for each item, in this order. Without items only the headers of the tables and ' +
          'the totals are printed.',
      }),
    comment: textSchema.default('').meta({
      description:
        'Text below the items, inside their frame, such as "Please bring your own lock.". A line break (\\n) starts a ' +
        'new line, and an empty line stays empty. Without it nothing is printed.',
    }),
    serviceName: textSchema.default('').meta({
      description:
        'Name or website of the invoicing service that made the invoice, such as "billing.example.com", printed in grey ' +
        'after "Service provider" at the bottom of every page. Without it the line is not printed.',
    }),
    serviceVersion: textSchema.default('').meta({
      description:
        'Version of the software of the invoicing service, such as "7.0.3", printed small at the bottom left of every ' +
        'page. Without it nothing is printed.',
    }),
  })
  .meta({
    title: 'Invoice / Billzone / 0001',
    description:
      'Input document of the electronic invoice that an invoicing service makes for its users, as of 2026, printed on ' +
      'A4. The original has every label in two languages, English and small letters of another one; here a second ' +
      'English wording stands in the place of the small one. Everything that identifies the seller or the service is a ' +
      'field. The net amount and the value added tax of a row are rounded half away from zero to the decimals of the ' +
      'currency; the summary adds them up for each rate, and the total is the sum of the summary. The bottom of the ' +
      'page repeats the name, address, website and bank of the seller on every page; keep them short, because more than ' +
      'six lines there cover the items. Numbers are strings, so that they stay exact. Also checked, but not expressed ' +
      'in this JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode ' +
      '(half of a surrogate pair). Not reported: of a key that is written twice in one object, only the last value ' +
      'counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
