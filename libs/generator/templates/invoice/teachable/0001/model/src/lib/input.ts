import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'teachable', version: '0001' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". Printed beside the label of the total, as in ' +
      '"Total (USD)". It also decides the sign and the number of decimals of the printed amounts; whole amounts have ' +
      'no decimals, such as "$45".',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the receipt is printed. Each setting that is left out keeps its default.',
  }),
  schoolName: textSchema.default('').meta({
    description:
      'Name of the online school that sold the course, such as "Brightwater Art School". Printed above the title, ' +
      'as the provider and in the last lines. Without it none of these is printed.',
  }),
  ownerName: textSchema.default('').meta({
    description:
      'Company or person that owns the school, such as "Brightwater Widgets LLC". Printed below the name of the school ' +
      'as the provider, and after "©" in the last line. Without it neither is printed.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the school, printed above the title instead of its name, 42.7 pt high and at most 392 pt wide: a PNG or ' +
      'JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not ' +
      'expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
      'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it the name of the school ' +
      'is printed there.',
  }),
  supplierAddress: textSchema.default('').meta({
    description:
      'Address of Teachable, which is printed as the supplier, with a line break (\\n) between the lines. Without it ' +
      'only the name Teachable is printed.',
  }),
  supplierTaxId: textSchema.default('').meta({
    description:
      'Tax number of Teachable, such as "EX000000014", printed after "Tax ID:". Without it the line is not printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the person who bought the course, such as "Casey Example". Without it the line is not printed; without ' +
      'customerEmail too, the label Contact Information is not printed either.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'Email address of the buyer, such as "casey@example.com", printed like a link that opens nothing. Without it the ' +
      'line is not printed.',
  }),
  billingAddress: textSchema.default('').meta({
    description:
      'Who pays, with a line break (\\n) between the lines: usually company, street, and city with postal code and ' +
      'country, such as "Northfield Test Industries Inc.\\n200 Sample Avenue\\nSample City, 00000 EX". Without it and ' +
      'customerTaxId the label Billing Info is not printed either.',
  }),
  customerTaxId: textSchema.default('').meta({
    description:
      'Tax number of the buyer, such as "EX000000200", printed after "Tax ID:" below the billing address. Without it ' +
      'the line is not printed.',
  }),
  deliveryAddress: textSchema.default('').meta({
    description:
      'Delivery address, with a line break (\\n) between the lines. The original usually repeats the billing address. ' +
      'Without it the label Delivery Address is not printed either.',
  }),
  orderNumber: textSchema
    .max(100, { error: 'Must have at most 100 characters' })
    .default('')
    .meta({
      description:
        'Number that identifies the purchase, such as "20417". Also a part of the title of the PDF. Without it its label ' +
        'is not printed either.',
    }),
  purchaseDate: dateSchema.optional().meta({
    description:
      'Day of the purchase, as YYYY-MM-DD. "2027-03-09" is printed as "09 Mar 2027". Without it the label Purchased ' +
      'Date is not printed either; today is never filled in.',
  }),
  issueDate: dateSchema.optional().meta({
    description:
      'Day the receipt was issued, as YYYY-MM-DD. "2027-03-09" is printed as "09 Mar 2027". It is not compared with ' +
      'purchaseDate. Without it the label Issued Date is not printed either; today is never filled in.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer paid. The original prints the card as "Visa- *0000", with its last four digits. Without it and ' +
      'cardholder the label Payment Method is not printed either.',
  }),
  cardholder: textSchema.default('').meta({
    description: 'Name on the card, printed below paymentMethod. Without it the line is not printed.',
  }),
  productName: textSchema.default('').meta({
    description:
      'Name of the course, such as "Watercolour Basics". Printed in the title, as in "Thanks for purchasing Watercolour ' +
      'Basics", and beside the price. Without it there is no title, and the price has no name. A receipt has only one ' +
      'course.',
  }),
  productId: textSchema.default('').meta({
    description:
      'Number of the course, such as "20001", printed after its name, as in "(ID: 20001)". Without it nothing is ' +
      'printed there.',
  }),
  price: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Price of the course before the discount and without tax, such as "49.50". Also checked, but not expressed in ' +
        'this JSON Schema: it has no more decimals than the currency. Without it the price is 0, which is printed.',
    }),
  discountCode: textSchema.default('').meta({
    description:
      'Code of the discount, such as "WELCOME", printed as in "Discount (WELCOME)". Without it only "Discount" is ' +
      'printed. Not printed without a discount.',
  }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Amount, not percentage, taken off the price before tax, such as "10". Written without a minus sign. Also ' +
        'checked, but not expressed in this JSON Schema: it is not larger than the price, and has no more decimals than ' +
        'the currency. Without it, or with "0", its line is not printed.',
    }),
  taxRate: decimalSchema(3)
    .optional()
    .meta({
      description:
        'Tax in percent of the price after the discount, such as "20", printed as in "Tax (20.0%)". The tax is rounded to ' +
        'the decimals of the currency, half away from zero. Without it the line is printed as "Tax" with the amount 0.',
    }),
  reverseCharge: z
    .boolean({ error: 'Must be true or false, without quotes' })
    .default(false)
    .meta({
      description:
        'Whether the buyer pays the tax to the tax office. If true, a note says "This invoice is subject to the reverse ' +
        'charge rule in the country of receipt.", and the supplier moves to the right. Also checked, but not expressed ' +
        'in this JSON Schema: there is no taxRate then.',
    }),
});

/** The input document of this template version. */
export const receiptInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be compared.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Teachable / 0001',
    description:
      'Input document of the receipt that Teachable shows the buyer of an online course, as of July 2025, printed on A4. ' +
      'The school is any company; Teachable is the supplier. Subtotal, tax and total are calculated, so they are not ' +
      'fields. Money and percentages are strings, so that they stay exact. Also checked, but not expressed in this JSON ' +
      'Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair), and the fields logo, price, discount and reverseCharge have rules in their descriptions. Those ' +
      'of the last three are checked only once all other fields are valid. Not reported: of a key that is written twice ' +
      'in one object, only the last value counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type ReceiptInput = z.output<typeof receiptInputSchema>;

/** Finds the problems that need more than one field. */
export function findProblems({ currency, price, discount, taxRate, reverseCharge }: ReceiptInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const problems: FieldProblem[] = Object.entries({ price, discount })
    .filter(([, amount]) => countDecimals(amount) > decimals)
    .map(([field]) => ({
      path: [field],
      message: `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`,
    }));
  if (new Big(discount).gt(price)) {
    problems.push({ path: ['discount'], message: `Must not be larger than the price, which is ${price}` });
  }
  if (reverseCharge && taxRate !== undefined) {
    problems.push({
      path: ['taxRate'],
      message: 'Must be left out with reverse charge, because the buyer pays the tax',
    });
  }
  return problems;
}
