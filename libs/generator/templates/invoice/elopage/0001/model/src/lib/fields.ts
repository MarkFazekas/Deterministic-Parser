import { formatTemplateId, type TemplateId } from '@generator/shared';
import { dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'elopage', version: '0001' };

const imageRules =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not ' +
  'expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type that ' +
  'the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';

const itemSchema = z.strictObject(
  {
    description: textSchema
      .default('')
      .meta({ description: 'What is sold, such as "Online course". Without it the cell stays empty.' }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit before tax, in the currency of the invoice, such as "12.50". It may have more decimals than ' +
          'the currency; all are printed. A cancellation prints it as a negative number. Without it the price is 0.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
    productType: textSchema.default('').meta({
      description:
        'Kind of the product, such as "Online course", printed in a grey row below the item. Without it and ' +
        'performanceDate this row is not printed.',
    }),
    performanceDate: dateSchema.optional().meta({
      description:
        'Day of the performance, as YYYY-MM-DD, printed as the performance period in the grey row below the item. The ' +
        'setting dateFormat decides how. Without it no period is printed.',
    }),
    discount: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Amount, not percentage, taken off this item before tax, such as "5". Written without a minus sign, but printed ' +
          'with one in a row of its own, and without one in a cancellation. Also checked, but not expressed in this JSON ' +
          'Schema: it is not larger than unitCost times quantity rounded to the decimals of the currency, and has no more ' +
          'decimals than the currency. Without it, or with "0", the row is not printed.',
      }),
    discountCode: textSchema.default('').meta({
      description:
        'Code of the discount, such as "SPRING10", printed in brackets after the word for a discount. Only allowed with ' +
        'a discount. Without it the brackets are not printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Online course", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "EUR"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "EUR". It decides the number of decimals of the printed ' +
      'amounts and the sign after them, as in 24,90 €. Without a common sign the code is printed: 24,90 CHF.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the invoice is printed. Each setting that is left out keeps its default.',
  }),
  kind: z
    .enum(['invoice', 'cancellation'], { error: 'Must be "invoice" or "cancellation"' })
    .default('invoice')
    .meta({
      description:
        '"invoice", or "cancellation" for a document that takes back an earlier invoice. A cancellation has another ' +
        'title, and prints every amount with the opposite sign. Its amounts are written as in the earlier invoice.',
    }),
  logo: logoSchema.optional().meta({
    description:
      `Logo of the seller, printed at the top left, 90 points wide and at most as high: ${imageRules} Without it no ` +
      'image is printed.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who issues the invoice, such as "Brightwater Courses Ltd". Printed in bold at the top right.',
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City, 12345". ' +
      'Without it nothing is printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the seller, such as "billing@brightwater.example.com". Its form is not checked. Without it ' +
      'nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'National tax number of the seller, such as "0000000000", printed after a label. Without it nothing is printed.',
  }),
  sellerVatIds: textSchema.default('').meta({
    description:
      'VAT IDs of the seller, with a line break (\\n) between them, such as "XX000000000\\nYY000000000". Each is printed ' +
      'on its own line after a label. Without it nothing is printed.',
  }),
  resellerOf: textSchema.default('').meta({
    description:
      'Name of the shop whose products the seller resells, such as "brightwater-shop". Printed at the top left with a ' +
      'green check mark, below the sentence "Payment provider and licensed reseller of". Without it and resellerLogo ' +
      'this part is not printed.',
  }),
  resellerLogo: logoSchema.optional().meta({
    description:
      `Picture of the shop whose products the seller resells, printed beside its name in a circle of 18 points: ` +
      `${imageRules} Without it no picture is printed.`,
  }),
  customerName: textSchema.default('').meta({
    description:
      'Company, or person, who buys, such as "Northfield Test Industries Inc.". Printed in bold. Without it nothing is ' +
      'printed.',
  }),
  customerContact: textSchema.default('').meta({
    description:
      'Person who ordered for the company, such as "Alex Sample". Printed in bold. Without it nothing is printed.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the customer, such as "alex@northfield.example.com". Printed with the address, below the ' +
      'invoice number and in the payment details. Its form is not checked. Without it none of the three is printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the customer, with a line break (\\n) between the lines, such as "200 Sample Avenue\\nTest Springs, ' +
      '54321". Without it nothing is printed.',
  }),
  customerVatId: textSchema.default('').meta({
    description:
      'VAT ID of the customer, such as "ZZ00000000", printed after a label and not checked. Without it nothing ' +
      'is printed.',
  }),
  customerId: textSchema.default('').meta({
    description:
      'Number of the customer at the seller, such as "1000001". Printed below the invoice number and in the payment ' +
      'details. Without it neither is printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice, such as "100-20000-2-0000417". Also part of the title of the PDF and of the ' +
      'payment details. Without it only its label is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the invoice is issued, as YYYY-MM-DD, such as "2026-12-27", printed as 27. December 2026. Without it only its ' +
      'label is printed; today is never filled in.',
  }),
  cancelledInvoiceNumber: textSchema.default('').meta({
    description:
      'Number of the invoice that a cancellation takes back. Only allowed if kind is "cancellation". Without it the line ' +
      'that names the invoice is not printed.',
  }),
  cancelledInvoiceDate: dateSchema.optional().meta({
    description:
      'Day of the invoice that a cancellation takes back, as YYYY-MM-DD. Only allowed with cancelledInvoiceNumber. ' +
      'Without it the line ends after the number.',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is invoiced, in this order. Each item has its number, a row with its amounts, and rows for its period and ' +
        'its discount. Without items only the header of the table is printed, and the total is 0.',
    }),
  taxRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'VAT in percent, such as "19" for 19%, the same for all items. Printed with two decimals, or more if it has more. ' +
        'Must be 0 with reverseChargeCountry. Without it 0,00 % is printed.',
    }),
  reverseChargeCountry: textSchema.default('').meta({
    description:
      'Country whose VAT the customer has to pay instead of the seller, such as "Exampleland". With it an asterisk stands ' +
      'after every tax rate, and two notes about the reverse charge mechanism are printed. Without it neither is.',
  }),
  reverseChargeRate: decimalSchema(3)
    .optional()
    .meta({
      description:
        'VAT of reverseChargeCountry in percent, such as "20". Printed in the second note, as 20.0%, with the VAT that was ' +
        'not charged. Required with reverseChargeCountry, and only allowed with it.',
    }),
  reverseChargeAmount: decimalSchema(12)
    .optional()
    .meta({
      description:
        'VAT that was not charged, such as "47.49", printed in the second note, if it differs from what is calculated ' +
        'from the total and reverseChargeRate, for example because the seller calculates from prices with VAT. Only allowed ' +
        'with reverseChargeCountry, and with no more decimals than the currency. Without it the calculated amount is printed.',
    }),
  reverseChargeNote: textSchema.default('').meta({
    description:
      "The seller's own text of the first note, printed after an asterisk. Only allowed with reverseChargeCountry. " +
      'Without it the note has a sentence in the language of the labels.',
  }),
  paymentDate: dateSchema.optional().meta({
    description:
      'Day the payment was received, as YYYY-MM-DD. The setting dateFormat decides how it is printed. With it the ' +
      'payment status "Paid" is printed. The page with the payment details is printed if this or any other field whose ' +
      'name starts with "payment", or cardLastDigits, is filled in.',
  }),
  paymentTransactionId: textSchema.default('').meta({
    description: 'Number of the payment, such as "1000000001". Without it its line is not printed.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the customer paid, such as "PayPal". Printed in bold, unless cardLastDigits is there. Without both the line is ' +
      'not printed.',
  }),
  cardLastDigits: z
    .string({ error: 'Must be text in quotes' })
    .regex(/^\d{4}$/, { error: 'Must be the last four digits of the card, such as "0002"' })
    .optional()
    .meta({
      description:
        'Last four digits of the card, printed after paymentMethod as (**** **** **** 0002). Without it nothing is printed.',
    }),
  paymentRecipient: textSchema.default('').meta({
    description:
      'Holder of the bank account that a bank transfer went to, such as "Brightwater Courses Ltd". Without it its line ' +
      'is not printed.',
  }),
  paymentIban: textSchema.default('').meta({
    description:
      'IBAN of this bank account, such as "XX00 0000 0000 0000". Its form is not checked. Without it its line is not ' +
      'printed.',
  }),
  paymentBic: textSchema.default('').meta({
    description:
      'BIC of the bank of this account, such as "XXXXXXXX". Its form is not checked. Without it its line is not printed.',
  }),
  paymentUpdatedDate: dateSchema.optional().meta({
    description:
      'Day of the last change of the payment, as YYYY-MM-DD, printed at the top right of the payment details, such as ' +
      'December 27, 2026. Without it and paymentUpdatedTime its label is not printed either.',
  }),
  paymentUpdatedTime: z
    .string({ error: 'Must be text in quotes' })
    .regex(/^(?:[01]\d|2[0-3]):[0-5]\d$/, { error: 'Must be a time from 00:00 to 23:59, such as "09:05"' })
    .optional()
    .meta({
      description:
        'Time of the last change of the payment, such as "09:05", printed after paymentUpdatedDate. Without it only the ' +
        'day is printed.',
    }),
});

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof fieldsSchema>;
