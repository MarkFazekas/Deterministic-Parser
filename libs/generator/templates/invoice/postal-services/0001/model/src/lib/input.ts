import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { itemSchema, officeSchema } from './rows';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'postal-services', version: '0001' };

const orNoLine = 'Without it the line is not printed.';
const orNoLabel = 'Without it its label is not printed either.';
const lines = 'A line break (\\n) starts a new line.';
const printedDay = 'as YYYY-MM-DD, printed as "2027.03.09"';

/** The input document of this template version. */
export const invoiceInputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
      description:
        'ISO 4217 code of the currency of every amount, such as "HUF", printed after "Currency:". Amounts have its ' +
        'decimals after a comma, but forints have none, and a point stands between the thousands.',
    }),
    invoiceNumber: textSchema
      .max(60, { error: 'Must have at most 60 characters, because it stands in one line on every page' })
      .default('')
      .meta({
        description:
          `Number that identifies the invoice, such as "270014", printed at the top of every page. ${orNoLabel} Also ` +
          'part of the title of the PDF.',
      }),
    sellerName: textSchema.default('').meta({
      description:
        'Name of the seller, such as "Lamplight Ltd.", printed at the top and, if there are post offices or notes, below them on the page after the totals. Also ' +
        `part of the title of the PDF. ${orNoLine}`,
    }),
    sellerAddress: textSchema.default('').meta({
      description: `Address of the seller, such as "SAMPLE CITY\\n14 Example Street\\n00014". ${lines} ${orNoLine}`,
    }),
    sellerAccount: textSchema.default('').meta({
      description: `Bank account number of the seller, such as "00000000-00000014". ${orNoLabel}`,
    }),
    sellerSwift: textSchema.default('').meta({
      description: `SWIFT code of its bank, such as "EXAMPLE0", printed after "SWIFT:". ${orNoLabel}`,
    }),
    sellerIban: textSchema.default('').meta({
      description: `The bank account as an IBAN, such as "XX00 0000 0014", printed after "IBAN:". ${orNoLabel}`,
    }),
    sellerTaxNumber: textSchema.default('').meta({
      description: `Tax number of the seller, such as "00000014-0-00". ${orNoLabel}`,
    }),
    sellerGroupTaxNumber: textSchema.default('').meta({
      description: `Tax number of the group of companies that the seller pays VAT with, such as "00000015-0-00". ${orNoLabel}`,
    }),
    sellerEuTaxNumber: textSchema.default('').meta({
      description: `Tax number of the seller for trade inside the European Union, such as "XX00000015". ${orNoLabel}`,
    }),
    issueDate: dateSchema.optional().meta({
      description: `Day of the invoice, ${printedDay}. ${orNoLabel} Today is never filled in.`,
    }),
    supplyDate: dateSchema.optional().meta({
      description: `Day that decides the tax period, ${printedDay}. In the originals it is the due date. ${orNoLabel}`,
    }),
    dueDate: dateSchema.optional().meta({
      description: `Last day for the payment, ${printedDay} in bold. ${orNoLabel}`,
    }),
    paymentMethod: textSchema.default('').meta({
      description: `How the buyer pays, such as "Card". ${orNoLabel}`,
    }),
    orderNumber: textSchema.default('').meta({
      description: `Number of the order at the seller, such as "90014". ${orNoLabel}`,
    }),
    agreementNumber: textSchema.default('').meta({
      description: `Number of the agreement between the two, such as "A-314", also printed in the row of every post office. ${orNoLabel}`,
    }),
    identifier: textSchema.default('').meta({
      description: `Short code of the seller for the kind of invoice, such as "ABC", printed after "Identifier:". ${orNoLabel}`,
    }),
    contractNumber: textSchema.default('').meta({
      description: `Number of the contract of the buyer, such as "C-27". ${orNoLabel}`,
    }),
    mailingAddress: textSchema.default('').meta({
      description:
        'Name and address to which the invoice is sent, such as "Northfield Test Industries Ltd.\\nTEST SPRINGS\\n240 ' +
        `Sample Avenue\\n00200". ${lines} Without it the name and address of the buyer are printed there.`,
    }),
    siteAddress: textSchema.default('').meta({
      description:
        `Name and address of the site of the buyer that the invoice is for, written like mailingAddress. ${lines} ` +
        'Without it the name and address of the buyer are printed there.',
    }),
    buyerName: textSchema.default('').meta({
      description: `Name of the buyer, such as "Northfield Test Industries Ltd.". ${orNoLine}`,
    }),
    buyerAddress: textSchema.default('').meta({
      description: `Registered address of the buyer, such as "TEST SPRINGS\\n240 Sample Avenue\\n00200". ${lines} ${orNoLine}`,
    }),
    buyerCode: textSchema.default('').meta({
      description: `Number of the buyer at the seller, such as "3014". ${orNoLabel}`,
    }),
    buyerTaxNumber: textSchema.default('').meta({
      description: `Tax number of the buyer, such as "00000200-0-00". ${orNoLabel}`,
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What is charged, in this order. An item has a line for its article, one for its amounts, and a third one if ' +
          'its price is for several units. Without items only the headers of the tables and a total of 0 are printed.',
      }),
    offices: z
      .array(officeSchema, { error: 'Must be a list of post offices in square brackets' })
      .default([])
      .meta({
        description:
          'The post offices that the invoice adds up. They start a new page after the totals with two tables, the second one in the ' +
          'opposite order, as in the originals. Nothing compares them with the items. Without post offices both ' +
          'tables are left out.',
      }),
    paymentNote: textSchema.default('').meta({
      description: `Sentence about the payment, such as "The moon shines for free.", printed below the tables of the post offices. ${orNoLine}`,
    }),
    referenceNote: textSchema.default('').meta({
      description:
        'Sentence about the reference for a transfer, such as "Keep 270014 at hand when you call us.". If it contains the number of ' +
        `the invoice, that is printed larger and in bold. ${orNoLine}`,
    }),
    footer: textSchema
      .max(240, { error: 'Must have at most 240 characters, because it stands at the bottom of every page' })
      .regex(/^[^\n]*(?:\n[^\n]*){0,2}$/, {
        error: 'Must have at most 3 lines, because it stands at the bottom of every page',
      })
      .default('')
      .meta({
        description:
          'Where to complain and similar notes, such as "Open on weekdays from 9 to 5", printed small at ' +
          `the bottom of every page. ${lines} It has at most 240 characters in at most 3 lines. Without it nothing is ` +
          'printed there.',
      }),
  })
  .meta({
    title: 'Invoice / Postal Services / 0001',
    description:
      'Input document of the invoice that a postal company sends to business customers with its accounting system, as of ' +
      '2026, printed on pages of 595 x 864 points with English labels. Everything that identifies the company is a ' +
      'field. The first page has the parties, the items and the totals. With post offices, a payment note or a reference ' +
      'note, another page follows. The net amount of an item is rounded half away from zero to the decimals of the ' +
      'currency, in HUF to whole forints. The VAT of each rate is calculated from the sum of its net amounts and rounded in the same way. If the ' +
      'rounded VAT of its items adds up to something else, the item with the highest net amount takes the difference. ' +
      'The columns for discounts and surcharges always print 0, and those for the tariff number and for what the buyer ' +
      'calls a post office stay empty, because no original has a value there. Numbers are strings, so that they stay ' +
      'exact. Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs ' +
      'and line breaks, or broken Unicode (half of a surrogate pair). Not reported: of a key that is written twice in ' +
      'one object, only the last value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
