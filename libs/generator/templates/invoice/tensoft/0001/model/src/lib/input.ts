import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'tensoft', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Rowing boat, new oarlocks". Printed in bold on a line of its own above the numbers. A ' +
        'line break (\\n) starts a new line. Without it that line is empty.',
    }),
    identifier: textSchema.default('').meta({
      description:
        'What the seller calls this item, such as "OAR-014", printed in bold to the right of the description after ' +
        '"Identifier:". Without it nothing is printed there.',
    }),
    quantity: decimalSchema(6).default('1').meta({
      description: 'How many are sold, such as "2", printed with at least two decimals as "2.00". Without it it is 1.',
    }),
    unit: textSchema.default('').meta({
      description:
        'Unit of the quantity, such as "pcs", printed in a column of its own. Without it nothing is printed there.',
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "4350", printed with at least two decimals as "4,350.00". Without it the ' +
          'price is 0.',
      }),
    vatRate: decimalSchema(3).default('0').meta({
      description:
        'Value added tax of the item in percent, such as "20", printed as "20%". Without it the rate is 0, printed as "0%".',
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
        'ISO 4217 code of the currency of every amount, such as "HUF". Its sign, "Ft" or "€", or its code is printed ' +
        'only behind the amount payable. It decides the number of decimals: forints and euros have two, as in ' +
        '"64,500.00 Ft".',
    }),
    documentNumber: textSchema.default('').meta({
      description:
        'Number that identifies the invoice, such as "8614/2027", printed larger than the other details above the ' +
        'items, on every page that has items or totals. Also part of the title of the PDF. Without it the cell has ' +
        'only its label.',
    }),
    sellerName: textSchema.default('').meta({
      description:
        'Name of the seller, such as "Cedar Quay Boatyard Ltd.", printed in bold in the left box. Also part of the ' +
        'title of the PDF. Without it its place stays empty.',
    }),
    sellerAddress: textSchema.default('').meta({
      description:
        'Address of the seller, such as "00014 Sample City\\n14 Example Street", where the line break (\\n) starts a ' +
        'new line. Without it its place stays empty.',
    }),
    sellerTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the seller, such as "00000014-0-00", printed after "Tax number:". Without it the line is not printed.',
    }),
    sellerPhone: textSchema.default('').meta({
      description:
        'Phone number of the seller, such as "+00 555 0114", printed after "Phone number:". Without it the line is ' +
        'not printed.',
    }),
    bankAccount: textSchema.default('').meta({
      description:
        'Bank account of the seller, such as "00000000-00000014-00000000", printed after "Bank account number:". ' +
        'Without it the line is not printed.',
    }),
    iban: textSchema.default('').meta({
      description:
        'Number of the same account for payments from abroad, such as "XX00-00000000-00000014-00000000", printed after "IBAN ' +
        'number:" exactly as written here. Without it the line is not printed.',
    }),
    sellerEmail: textSchema.default('').meta({
      description:
        'Email address of the seller, such as "boats@example.com", printed after "E-mail:". Without it the line is ' +
        'not printed.',
    }),
    sellerWebsite: textSchema.default('').meta({
      description:
        'Web address of the seller, such as "boats.example.com", printed after "Web:". Without it the line is not printed.',
    }),
    customerName: textSchema.default('').meta({
      description:
        'Name of the customer, such as "Northfield Rowing Team", printed in bold in the right box. Without it its ' +
        'place stays empty.',
    }),
    customerNumber: textSchema.default('').meta({
      description:
        'Number of the customer in the program of the seller, such as "3140", printed in brackets behind the name as ' +
        '"(3140)". Without it nothing is printed there.',
    }),
    customerAddress: textSchema.default('').meta({
      description: 'Address of the customer, written like sellerAddress. Without it its place stays empty.',
    }),
    customerTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the customer, such as "00000200-0-00", printed after "Tax number:". Without it the line is not ' +
        'printed, as for a private person.',
    }),
    paymentMethod: textSchema.default('').meta({
      description:
        'How the customer pays, such as "Card", printed below "Payment method". Without it the cell has only its label.',
    }),
    fulfilmentDate: dateSchema.optional().meta({
      description:
        'Day on which the goods or services were supplied, as YYYY-MM-DD, printed as "2027.03.09" below "Supply date". ' +
        'Without it the cell has only its label.',
    }),
    dueDate: dateSchema.optional().meta({
      description:
        'Last day for the payment, as YYYY-MM-DD, printed as "2027.03.09" below "Invoice due". Without it the cell has ' +
        'only its label.',
    }),
    issueDate: dateSchema.optional().meta({
      description:
        'Day of the invoice, as YYYY-MM-DD, printed as "2027.03.09" below "Invoice date". Without it the cell has only ' +
        'its label; today is never filled in.',
    }),
    accountingDate: dateSchema.optional().meta({
      description:
        'Day of the supply by the rules of accounting, which can differ from that for the tax, as YYYY-MM-DD, printed ' +
        'as "2027.03.09" below "Accounting supply date". It is never taken from fulfilmentDate: without it the cell ' +
        'has only its label.',
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What is sold, in this order, each with a line for its description and one for its numbers. Below them stands ' +
          'one line with the sums for each rate of the value added tax, from high to low. Without items only the ' +
          'header of the table and the totals are printed.',
      }),
    note: textSchema.default('').meta({
      description:
        'Text in bold below the amount payable, such as "Collect the boat at the east gate". A line break (\\n) starts ' +
        'a new line. Without it nothing is printed.',
    }),
    softwareNote: textSchema.default('').meta({
      description:
        'Text of the invoicing program, such as "Questions about this page? help@billing.example.com", centred at the bottom ' +
        'of every page below a line. Keep it to three lines. Without it only the line is printed.',
    }),
  })
  .meta({
    title: 'Invoice / Tensoft / 0001',
    description:
      'Input document of the invoice that an invoicing program makes for its users, as of June to December 2025, ' +
      'printed on A4 with English labels. Everything that identifies the seller or the program is a field. The net ' +
      'amount of an item is rounded half away from zero to the decimals of the currency, then its value added tax is ' +
      'calculated from that amount and rounded in the same way, and all totals are sums of rounded amounts. So the tax ' +
      'of a total can differ a little from its rate. Every page with items or totals repeats the dates, the number and ' +
      'the header of the table. Numbers are strings, so that they stay exact. Also checked, but not expressed in this ' +
      'JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair). Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
