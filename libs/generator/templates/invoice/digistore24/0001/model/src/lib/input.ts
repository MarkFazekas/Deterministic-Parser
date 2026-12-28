import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'digistore24', version: '0001' };

/** A text of the footer, which has room for a few lines at the bottom of each page. */
function footerSchema(maxLength: number): typeof textSchema {
  return textSchema.max(maxLength, { error: `Must have at most ${String(maxLength)} characters` });
}

const itemSchema = z.strictObject(
  {
    productNumber: textSchema.default('').meta({
      description: 'Number of the product, such as "100234", printed before its name. Without it the cell stays empty.',
    }),
    description: textSchema
      .default('')
      .meta({ description: 'Name of the product, such as "Watercolour course". Without it the cell stays empty.' }),
    unitCost: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Price of one unit without tax, in the currency of the invoice, such as "12.50". It may have more decimals ' +
          'than the currency; all are printed. Written without a sign, also in a credit note. Without it the price is ' +
          '0, which is printed.',
      }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of a supported currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". It is printed before each amount, as in ' +
      'USD 24.90, and decides the number of decimals.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description:
      'What the document is for, and how it is rounded and printed. Each setting that is left out keeps its default.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a space 350 points wide and 34 points high, which it fills as ' +
      'far as its proportions allow: a PNG or JPEG file as a data URL, "data:image/png;base64,..." or ' +
      '"data:image/jpeg;base64,...". Also checked, but not expressed in this JSON Schema: the Base64 has padding and no ' +
      'line breaks, the file is complete and of the type that the URL names, has at most 5 MB, and is 1 to 5000 pixels ' +
      'wide and high. Without it no image is printed.',
  }),
  sellerName: footerSchema(80)
    .default('')
    .meta({
      description:
        'Name of the seller, who issues the invoice, such as "Brightwater Widgets LLC". Printed at the top right, in ' +
        'the small line above the client and at the bottom of each page. Without it nothing is printed there.',
    }),
  sellerAddress: footerSchema(180)
    .default('')
    .meta({
      description:
        'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City". ' +
        'Printed wherever the name of the seller is; in the small lines, "•" or "|" stands for the line breaks. ' +
        'Without it nothing is printed there.',
    }),
  sellerEmail: footerSchema(80)
    .default('')
    .meta({
      description:
        'E-mail address of the seller, such as "help@brightwater.example.com", printed after the address at the bottom ' +
        'of each page. Its form is not checked. Without it nothing is printed there.',
    }),
  sellerTaxIds: footerSchema(180)
    .default('')
    .meta({
      description:
        'Tax numbers of the seller with their labels, such as "VAT ID Exampleland: EX0000000XX", with a line break (\\n) ' +
        'between them. Printed on one line at the bottom of each page, with "|" for the line breaks. Without it the ' +
        'line is not printed.',
    }),
  sellerWebsite: footerSchema(80)
    .default('')
    .meta({
      description:
        'Website of the seller, such as "www.brightwater.example.com", printed at the bottom of each page, but not as ' +
        'a link. Its form is not checked. Without it nothing is printed there.',
    }),
  clientName: textSchema.default('').meta({
    description:
      'Name of the buyer, who pays the invoice, such as "Northfield Test Industries Inc.". Printed without a label. ' +
      'Without it the line is not printed.',
  }),
  clientAddress: textSchema.default('').meta({
    description:
      'Contact person and address of the buyer, with a line break (\\n) between the lines, such as "Alex Sample\\n200 ' +
      'Sample Avenue\\nTest Springs". Without it nothing is printed.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the invoice or the credit note, such as "INV-2026-0417", printed after "Invoice no:" or ' +
      '"Credit note no.:". Also part of the title of the PDF. Without it only the label is printed.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the document is issued, as YYYY-MM-DD, such as "2026-12-27", printed on the right without a label. The ' +
      'setting dateFormat decides how. Without it nothing is printed; today is never filled in.',
  }),
  orderNumber: textSchema.default('').meta({
    description: 'Number of the order, such as "ORDER-88", printed after "Order no:". Without it no line is printed.',
  }),
  customerNumber: textSchema.default('').meta({
    description: 'Number of the buyer, such as "C-1001", printed after "Customer no:". Without it no line is printed.',
  }),
  originalInvoiceNumber: textSchema.default('').meta({
    description:
      'Number of the invoice that a credit note cancels, such as "INV-2026-0398", printed after "Original invoice ' +
      'no:". Without it no line is printed. Also checked, but not expressed in this JSON Schema: it is only there with ' +
      'the setting invoiceKind "credit-note".',
  }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What is sold, one table row for each item, in this order. The amount of a row is calculated: unitCost times ' +
        'quantity. Without items only the header of the table is printed, and the total is 0.',
    }),
  discountCode: textSchema.default('').meta({
    description:
      'Code that gave the discount, such as "SPRING", printed as Discount code "SPRING" below the items. Without it, ' +
      'only "Discount" is printed there, and nothing if there is no discount either.',
  }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Discount as an amount, such as "50", taken off the sum of the items before tax. Written without a minus sign, ' +
        'but printed with one. Also checked, but not expressed in this JSON Schema: it is not larger than the sum of ' +
        'the items rounded to the decimals of the currency, and has no more decimals than the currency. Without it ' +
        'there is no such discount.',
    }),
  discountRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'Discount in percent of the sum of the items, such as "12.5", printed as -12.5% with the calculated amount. ' +
        'Also checked, but not expressed in this JSON Schema: it is at most 100, and is not there together with a ' +
        'discount. Without it there is no such discount.',
    }),
  taxCountry: textSchema.default('').meta({
    description:
      'Country whose value added tax applies, such as "Sampleland", printed as VAT Sampleland (0%). Without it only VAT (0%) ' +
      'is printed.',
  }),
  taxRate: decimalSchema(3).default('0').meta({
    description: 'Tax in percent of the net sum, such as "23" for 23%. Without it "0%" is printed.',
  }),
  serviceDate: dateSchema.optional().meta({
    description:
      'Day the service was performed, as YYYY-MM-DD, printed after "Date of service performance:". It is not compared ' +
      'with issueDate. Without it no line is printed.',
  }),
  taxNote: textSchema.default('').meta({
    description:
      'Legal text on the tax, such as "The buyer pays the tax.", printed directly below the date of the service. Line ' +
      'breaks (\\n) are kept. Without it nothing is printed.',
  }),
  paymentConditions: textSchema.default('').meta({
    description:
      'What the buyer agreed to pay, such as "A single payment of $120", printed after "You have agreed to the following payment ' +
      'conditions:". It is not compared with the total. Without it no line is printed.',
  }),
  paymentNote: textSchema.default('').meta({
    description:
      'How the money moves, such as "The amount is collected from your account.". Line breaks (\\n) are ' +
      'kept. Without it nothing is printed.',
  }),
  notes: textSchema.default('').meta({
    description:
      'Last text of the document, such as "Reverse charge applies." or a description of the product. Line breaks (\\n) ' +
      'are kept. Without it nothing is printed.',
  }),
});

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be calculated.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of [...findFieldProblems(input), ...findDiscountProblems(input)]) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Digistore24 / 0001',
    description:
      'Input document of an invoice or a credit note in the design of Digistore24, which sells products in its own ' +
      'name for others. Everything that identifies the seller is a field. Net sum, tax and total are calculated, so ' +
      'they are not fields. Money, quantities and percentages are strings, so that they stay exact. Also checked, but ' +
      'not expressed in this JSON Schema: no text contains control characters other than tabs and line breaks, or ' +
      'broken Unicode (half of a surrogate pair), and the fields logo, originalInvoiceNumber, discount and discountRate ' +
      'have rules in their descriptions. Those of the last three are checked only once all other fields are valid. Not ' +
      'reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for each setting, text, number and list that was left out. */
export type InvoiceInput = z.output<typeof invoiceInputSchema>;

/** Finds the values that do not fit the currency, the kind of the invoice or each other. */
export function findFieldProblems(input: InvoiceInput): FieldProblem[] {
  const { currency, settings, discount, discountRate, originalInvoiceNumber } = input;
  const decimals = currencyDecimals[currency];
  const checks = [
    {
      isWrong: settings.invoiceKind !== 'credit-note' && originalInvoiceNumber.trim() !== '',
      field: 'originalInvoiceNumber',
      message: 'Must be left out unless the setting invoiceKind is "credit-note"',
    },
    {
      isWrong: countDecimals(discount) > decimals,
      field: 'discount',
      message: `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    },
    { isWrong: new Big(discountRate).gt(100), field: 'discountRate', message: 'Must not be more than 100' },
    {
      isWrong: !new Big(discountRate).eq(0) && !new Big(discount).eq(0),
      field: 'discountRate',
      message: 'Must be left out when the discount is given as an amount',
    },
  ];
  return checks.filter(({ isWrong }) => isWrong).map(({ field, message }) => ({ path: [field], message }));
}

/** Compares the discount with the sum of the items as it would be printed. */
export function findDiscountProblems(input: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[input.currency];
  const subtotal = calculateAmounts(input).subtotal.round(decimals, Big.roundHalfUp);
  const message = `Must not be larger than the sum of the items, which is ${subtotal.toFixed(decimals)}`;
  return subtotal.lt(input.discount) ? [{ path: ['discount'], message }] : [];
}
