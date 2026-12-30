import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { qrText } from './qr-code';
import { paymentSchema, sectionSchema } from './rows';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'yettel', version: '0001' };

const imageRule =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';
const orNoLine = 'Without it the line is not printed.';
const orNoValue = 'Without it only the label is printed.';
const orEmptyCell = 'Without it the cell stays empty.';
const lines = 'A line break (\\n) starts a new line.';

/** The input document of this template version. */
export const invoiceInputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
      description:
        'ISO 4217 code of the currency of every amount, such as "HUF". Its sign, "Ft" or "€", or its code is printed in ' +
        'the headers of the tables and behind the amount to pay. Amounts have its decimals, also in HUF, where the ' +
        'amount to pay is rounded to whole forints.',
    }),
    invoiceNumber: textSchema.default('').meta({
      description:
        'Number that identifies the invoice, such as "270014", printed on every page. Also part of the title of the ' +
        `PDF. ${orNoValue}`,
    }),
    periodStart: dateSchema.optional().meta({
      description:
        'First day of the billing period, as YYYY-MM-DD, printed as "2027.03.09." on every page. Without it only the ' +
        'last day is printed.',
    }),
    periodEnd: dateSchema.optional().meta({
      description:
        'Last day of the billing period, written and printed like periodStart, behind it. Without it only the first ' +
        'day is printed.',
    }),
    issueDate: dateSchema.optional().meta({
      description:
        'Day of the invoice, as YYYY-MM-DD, printed as "2027.03.09." on every page, and below the payments as the day ' +
        `until which they are listed. ${orNoValue} Below the payments the whole sentence is left out then. Today is ` +
        'never filled in.',
    }),
    dueDate: dateSchema.optional().meta({
      description: `Last day for the payment, as YYYY-MM-DD, printed in bold as "2027.03.09.". ${orNoValue}`,
    }),
    supplyDate: dateSchema.optional().meta({
      description:
        'Day that decides the tax period, as YYYY-MM-DD, printed as "2027.03.09." after "Fulfillment date". In the ' +
        `originals it is the last day for the payment. ${orNoValue}`,
    }),
    paymentMethod: textSchema.default('').meta({
      description: `How the customer pays, such as "Standing order". ${orNoValue}`,
    }),
    customerNumber: textSchema.default('').meta({
      description: `Number of the customer at the seller, such as "700014". ${orNoValue}`,
    }),
    billingId: textSchema.default('').meta({
      description: `Number under which the seller bills the customer, such as "9000014". ${orNoValue}`,
    }),
    brandName: textSchema.default('').meta({
      description:
        'Short name of the seller in the label of the customer number, such as "Lamplight" for "Lamplight number / ' +
        'Lamplight ID". Without it the label is "Customer number / Customer ID".',
    }),
    qrCode: z
      .string({ error: 'Must be text in quotes' })
      .regex(qrText, { error: 'Must have only printable characters of ASCII, at most 154' })
      .default('')
      .meta({
        description:
          'Text of the QR code beside the totals, such as "https://pay.example.com/270014". In the originals it is a ' +
          'web address with the invoice number, the amount to pay and the due date, and it is left out when there is ' +
          'nothing to pay. It is also the description of the code for a screen reader. It is not compared with those fields. Without it neither the QR code nor the text below it ' +
          'is printed.',
      }),
    logo: logoSchema.optional().meta({
      description:
        'Logo of the seller, printed at the top left of every page in a space 152 points wide and 67.2 high, which it ' +
        `fills as far as its proportions allow: ${imageRule} Without it the space stays empty.`,
    }),
    sellerName: textSchema.default('').meta({
      description: `Name of the seller, such as "Lamplight Mobile Ltd.", printed on every page. Also part of the title of the PDF. ${
        orNoLine
      }`,
    }),
    sellerAddress: textSchema.default('').meta({
      description: `Address of the seller, such as "00014 Sample City, 14 Example Street". ${lines} ${orNoLine}`,
    }),
    sellerTaxNumber: textSchema.default('').meta({
      description: `Tax number of the seller, such as "00000014-0-00", printed after "Tax administration number:". ${orNoLine}`,
    }),
    sellerAccount: textSchema.default('').meta({
      description: `Bank account of the seller, such as "00000000-00000014", printed after "Bank account:". ${orNoLine}`,
    }),
    sellerWebsite: textSchema.default('').meta({
      description: `Website of the seller, such as "www.example.com", printed before the phone number. ${orNoLine}`,
    }),
    sellerPhone: textSchema.default('').meta({
      description:
        'Phone number for questions, such as "0014", printed after "Customer service:" in the line of the ' +
        `website. ${orNoLine}`,
    }),
    customerName: textSchema.default('').meta({
      description: `Name of the customer, such as "Northfield Test Industries Ltd.", printed on every page. ${orNoLine}`,
    }),
    customerAddress: textSchema.default('').meta({
      description:
        `Address of the customer, such as "00200 Test Springs\\n240 Sample Avenue", printed on every page. ${lines} ` +
        `If the texts at the top of the appendix need more than a quarter of the page, they stand only on its first one. ${
          orNoLine
        }`,
    }),
    customerTaxNumber: textSchema.default('').meta({
      description: `Tax number of the customer, such as "00000200-0-00", printed after "Your tax number:". ${orNoLine}`,
    }),
    payerName: textSchema.default('').meta({
      description: `Name of who pays the invoice, printed in the window of the envelope. It is not taken from the customer. ${
        orNoLine
      }`,
    }),
    payerAddress: textSchema.default('').meta({
      description: `Address of who pays the invoice, printed below the name. ${lines} ${orNoLine}`,
    }),
    directDebitId: textSchema.default('').meta({
      description:
        'Number that the customer gives a bank for direct debits, such as "09000014", printed after "Your ID for direct ' +
        'debit:". Without it the sentence is not printed.',
    }),
    notes: textSchema.default('').meta({
      description:
        'What the seller has to say about the payment and the invoice, printed small below the totals, in the line of ' +
        `the direct debit. ${lines} Without it nothing is printed there.`,
    }),
    signatureNote: textSchema.default('').meta({
      description:
        'Sentence about the electronic signature, printed small at the end of the first page. Without it nothing is ' +
        'printed there.',
    }),
    software: textSchema
      .max(60, { error: 'Must have at most 60 characters, because it stands in one line on every page' })
      .default('')
      .meta({
        description:
          'Name of the program that made the invoice, such as "Example Ledger", printed small at the bottom left of ' +
          'every page, but only on the first page and the first one of the appendix when the texts at the top of the ' +
          'appendix need more than a quarter of the page. Without it nothing is printed there.',
      }),
    certificateLogo: logoSchema.optional().meta({
      description:
        'Mark of who certified the program, printed at the end of the first page in a square of 28.8 points: ' +
        `${imageRule} Without it the space stays empty.`,
    }),
    certificateText: textSchema.default('').meta({
      description:
        `Text beside that mark, such as "Tested\\nbilling\\nprogram", printed very small and in bold. ${lines} Without ` +
        'it nothing is printed there.',
    }),
    appendixNote: textSchema.default('').meta({
      description:
        'What the seller has to say about the appendix, printed small at its start. Without it nothing is printed there.',
    }),
    sections: z
      .array(sectionSchema, { error: 'Must be a list of sections in square brackets' })
      .default([])
      .meta({
        description:
          'What is charged, in groups. A section can start a phone number, which lasts until the next one starts. Without ' +
          'sections, "There are no fees to invoice." takes the place of the tables, and both summaries are left out.',
      }),
    serviceNote: textSchema.default('').meta({
      description:
        'What the seller has to say about its services, printed small below the summary of the phone numbers. Without it ' +
        'nothing is printed there.',
    }),
    previousInvoiceNumber: textSchema.default('').meta({
      description:
        'Number of the invoice before this one, such as "270007", printed after "Balance at the last invoice". Without ' +
        'it the row of the previous balance has no text, as on the first invoice of a customer, and without ' +
        'previousInvoiceDate and previousBalance too it is left out.',
    }),
    previousInvoiceDate: dateSchema.optional().meta({
      description: `Day of the invoice before this one, as YYYY-MM-DD, printed as "2027.03.09.". ${orEmptyCell}`,
    }),
    previousBalance: decimalSchema(9).default('0').meta({
      description: 'What was open after the invoice before this one, such as "48.50". Without it it is 0.',
    }),
    payments: z
      .array(paymentSchema, { error: 'Must be a list of payments in square brackets' })
      .default([])
      .meta({
        description:
          'What the customer has paid since then, printed with a minus and taken from the previous balance. Without ' +
          'payments only the heading of the list is printed.',
      }),
  })
  .meta({
    title: 'Invoice / Yettel / 0001',
    description:
      'Input document of the monthly invoice of a mobile telephone company, as of 2022 and 2023, printed on pages of ' +
      '595.2 x 840 points with English labels, many of them double. Everything that identifies the company is a field. ' +
      'The first page has the totals and the amount to pay; the appendix after it has the items by phone number, a ' +
      'summary, the balance of the customer and a VAT summary. An item starts from its price with tax: the gross amount ' +
      'and the tax in it are cut off after the decimals of the currency, and the net amount is the rest. In the sums the ' +
      'tax is calculated again from the net amounts, for each phone number, VAT rate and classification, and rounded ' +
      'half away from zero, so it can differ a little from the sum of the items. To get the amount to pay, the net ' +
      'amount and the tax are each rounded, in HUF to whole forints, and then added. Numbers are strings, so that they ' +
      'stay exact. When the texts at the top of the appendix need more than a quarter of the page, that head is not ' +
      'repeated on its later pages. Also checked, but not expressed in this JSON Schema: no text contains control characters other than ' +
      'tabs and line breaks, or broken Unicode (half of a surrogate pair). Not reported: of a key that is written twice ' +
      'in one object, only the last value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
