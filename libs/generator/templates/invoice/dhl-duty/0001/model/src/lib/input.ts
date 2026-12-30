import { formatTemplateId, type TemplateId } from '@generator/shared';
import { code39Text, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'dhl-duty', version: '0001' };

const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What the carrier charges for, such as "Storage over the weekend". A line break (\\n) starts a new line. ' +
        'Without it the cell is empty.',
    }),
    quantity: decimalSchema(6).default('1').meta({
      description: 'How many units, such as "2" or "1.5", printed below "Unit". Without it it is 1.',
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, such as "3640", printed with at least the decimals of the currency as "3,640.00". ' +
          'Without it the price is 0.',
      }),
    vatRate: decimalSchema(3)
      .default('0')
      .meta({
        description:
          'Value added tax of the item in percent, such as "20", printed with at least two decimals as "20.00". Without ' +
          'it the rate is 0.',
      }),
    vatCode: textSchema.default('').meta({
      description:
        'Short code of the kind of value added tax, such as "S1", printed only in the VAT breakdown, which has one row ' +
        'for all items with the same code, name of the code and rate. Without it the cell is empty.',
    }),
    vatCodeName: textSchema.default('').meta({
      description:
        'What vatCode means, such as "Standard rate", printed beside it in the VAT breakdown. Without it the cell is ' +
        'empty.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Storage", "unitCost": "5" }' },
);

/** A text that is also printed as a barcode. */
const barcodeSchema = textSchema
  .regex(code39Text, {
    error: 'Must have only capital letters A to Z, digits, spaces and - . $ / + %, because it is printed as a barcode',
  })
  .max(20, { error: 'Must have at most 20 characters, because it is printed as a barcode' });
const barcodeRule = 'Only capital letters A to Z, digits, spaces and - . $ / + % are allowed, at most 20 of them.';

/** The input document of this template version. */
export const invoiceInputSchema = z
  .strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "HUF"' }).meta({
      description:
        'ISO 4217 code of the currency of every amount, such as "HUF". It is printed only once, before the amount to ' +
        'pay. It decides the number of decimals: forints and euros have two, as in "4,350.00".',
    }),
    logo: logoSchema.optional().meta({
      description:
        'Logo of the carrier, printed at the top right, as large as it fits into 147 x 40 points: a PNG or JPEG file as ' +
        'a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not expressed in ' +
        'this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type that the URL ' +
        'names, has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it the space stays empty.',
    }),
    invoiceNumber: barcodeSchema.default('').meta({
      description:
        'Number that identifies the invoice, such as "LMP-27-0063", printed at the top right, above the items and at ' +
        `the bottom as a barcode of the type Code 39. ${barcodeRule} Also part of the title of the PDF. Without it only ` +
        'its label is printed.',
    }),
    waybillNumber: barcodeSchema.default('').meta({
      description:
        'Number of the shipment, such as "000063021", printed at the top as a barcode of the type Code 39, below the ' +
        `invoice number, and in the public charges beside an amount that is always 0. ${barcodeRule} Without it only ` +
        'its label is printed.',
    }),
    partnerCode: textSchema.default('').meta({
      description:
        'Code of the consignee at the carrier, such as "WALK-IN", printed at the top right. Without it only its label ' +
        'is printed.',
    }),
    issueDate: dateSchema.optional().meta({
      description:
        'Day of the invoice, as YYYY-MM-DD, printed as "18/03/2027" after "Date". Without it only the label is printed; ' +
        'today is never filled in.',
    }),
    dueDate: dateSchema.optional().meta({
      description:
        'Last day for the payment, as YYYY-MM-DD, printed like issueDate after "Due date". Without it only the label is ' +
        'printed.',
    }),
    supplyDate: dateSchema.optional().meta({
      description:
        'Day on which the service was supplied, as YYYY-MM-DD, printed like issueDate in the shipment details after ' +
        '"Date of supply". Without it only the label is printed.',
    }),
    sellerName: textSchema.default('').meta({
      description:
        'Name of the carrier that sends the invoice, such as "Lantern Moth Parcels Ltd.", printed in bold at the top ' +
        'left. Also part of the title of the PDF. Without it the line is not printed.',
    }),
    sellerTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the carrier, such as "00000063-0-00", printed below its name without a label. Without it the ' +
        'line is not printed.',
    }),
    sellerAddress: textSchema.default('').meta({
      description:
        'Address of the carrier, such as "14 Example Street\\n00014 Sample City". A line break (\\n) starts a new line. ' +
        'Without it nothing is printed.',
    }),
    sellerWebsite: textSchema.default('').meta({
      description:
        'Web address of the carrier, such as "www.example.com", printed below its address. Without it the line is not ' +
        'printed.',
    }),
    consigneeName: textSchema.default('').meta({
      description:
        'Name of the consignee, who receives the shipment and pays the invoice, such as "Northfield Ltd.", printed both ' +
        'at the top and in the shipment details. Without it nothing is printed.',
    }),
    consigneeAddress: textSchema.default('').meta({
      description:
        'Address of the consignee, printed below both names, such as "240 Sample Avenue\\n\\n00200 Test Springs". A ' +
        'line break (\\n) starts a new line; the originals have an empty one before the town. Without it nothing is ' +
        'printed.',
    }),
    consigneeTaxNumber: textSchema.default('').meta({
      description:
        'Tax number of the consignee, such as "XX00000200", printed at the top after "Tax number:". Without it the line ' +
        'is not printed.',
    }),
    senderIataCode: textSchema.default('').meta({
      description:
        'IATA code of the airport from which the shipment comes, such as "XAA". Without it only the label is printed.',
    }),
    consigneeIataCode: textSchema.default('').meta({
      description:
        'IATA code of the airport at which the shipment arrives, such as "XBB". Without it only the label is printed.',
    }),
    customsNumber: textSchema.default('').meta({
      description:
        'Number that the customs office gives the declaration, such as "27XX0000000063", printed in the shipment ' +
        'details after "Identification number" and in the two rows of the public charges. Without it only the labels ' +
        'are printed.',
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What the carrier charges for its own services, one row for each item, in this order. They make the total of ' +
          'the invoice. Duty and import VAT do not belong here, but into customsDuty and importVat. Without items only ' +
          'the header of the table and the totals are printed.',
      }),
    customsDuty: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Duty that the carrier paid to the customs office for the consignee, such as "1870". It is a public charge: ' +
          'printed in the public charges notice and part of the amount to pay, but not of the total of the invoice. ' +
          'Without it it is 0.',
      }),
    importVat: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Value added tax on the import that the carrier paid to the customs office for the consignee, such as "24300". ' +
          'A public charge like customsDuty; the VAT on the services of the carrier is calculated from the items instead. ' +
          'Without it it is 0.',
      }),
    chargesVatCode: textSchema.default('').meta({
      description:
        'Code of the last row of the VAT breakdown, such as "P9". That row always has the sum of the public charges as ' +
        'its tax base and 0 as its VAT. Without it the cell is empty.',
    }),
    chargesVatCodeName: textSchema.default('').meta({
      description:
        'What chargesVatCode means, such as "Paid to customs for you", printed beside it. Without it the cell is empty.',
    }),
    remarks: textSchema.default('').meta({
      description:
        'Free text below "Remarks", such as "Bring this page to the counter." A line break (\\n) starts a new line; the ' +
        'originals have an empty one between two sentences. Without it only the heading is printed.',
    }),
    paymentTerms: textSchema.default('').meta({
      description:
        'How the consignee pays, such as "Bank card", printed in bold below "Payment terms:". Without it only the label ' +
        'is printed.',
    }),
    issueNote: textSchema.default('').meta({
      description:
        'What the carrier says about how the invoice was made, such as "Printed at the Sample City counter.", printed ' +
        'at the bottom left beside the amount to pay. Without it nothing is printed there.',
    }),
  })
  .meta({
    title: 'Invoice / Dhl Duty / 0001',
    description:
      'Input document of the duty invoice that an express carrier sends for a shipment from abroad, as of 2025 and 2026, ' +
      'printed on A4 with English labels. Everything that identifies the carrier is a field. The invoice itself has only ' +
      'the services of the carrier (items). What the carrier paid to the customs office, customsDuty and importVat, ' +
      'follows in a notice of its own, and the amount to pay is the sum of both. That amount is also printed as a ' +
      'barcode of the type Code 39, with a point, three decimals and nothing between the thousands. The net amount and ' +
      'the value added tax of an item are each rounded half away from zero to the decimals of the currency, and so are ' +
      'the public charges; all totals are sums of these rounded amounts. Numbers are strings, so that they stay exact. ' +
      'Also checked, but not expressed in this JSON Schema: no text contains control characters other than tabs and ' +
      'line breaks, or broken Unicode (half of a surrogate pair), and the logo has rules of its own. Not reported: of a ' +
      'key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;
