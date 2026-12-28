import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { currencyCodes } from './currency';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'purchase-confirmed', version: '0001' };

const imageRules =
  'a PNG or JPEG file as a data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but ' +
  'not expressed in this JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type ' +
  'that the URL names, has at most 5 MB, and is 1 to 5000 pixels wide and high.';

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". It decides the sign and the number of decimals of ' +
      'the printed amounts, such as "$64.00"; a currency without a sign here has its code there, such as "CHF 64.00". ' +
      'After the amount beside the title and that of a coupon the code is printed too, as in "$64.00 USD".',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the school or shop, such as "Brightwater Art School", printed in bold beside the logo. The company ' +
      'behind it belongs in sellerAddress. Without it the line is not printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'Email address of the seller, such as "hello@brightwater.example.com", printed below the name. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  logo: logoSchema.optional().meta({
    description:
      'Logo of the seller, printed at the top left in a square 36 points wide, which it fills as far as its ' +
      `proportions allow: ${imageRules} Without it the square stays empty.`,
  }),
  sellerAddress: textSchema.default('').meta({
    description:
      'Company and address of the seller, with a line break (\\n) between the lines, such as "Brightwater Widgets ' +
      'LLC\\n14 Example Street\\nSampleland", printed at the top right. Without it nothing is printed.',
  }),
  sellerTaxNumber: textSchema.default('').meta({
    description:
      'Tax number of the seller, such as "EX000000014", printed after "Tax #:" below the address. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  customerName: textSchema.default('').meta({
    description:
      'Name of the buyer, such as "Casey Example", printed first below "Purchased By". Without it the line is not ' +
      'printed; without customerEmail and customerAddress too, the label is not printed either.',
  }),
  customerEmail: textSchema.default('').meta({
    description:
      'Email address of the buyer, such as "casey@example.com", printed below the name. Its form is not checked. ' +
      'Without it the line is not printed.',
  }),
  customerAddress: textSchema.default('').meta({
    description:
      'Address of the buyer, with a line break (\\n) between the lines, such as "200 Sample Avenue\\nNorthfield Test ' +
      'Industries Inc.\\nSample City, EX, 00000". The original prints the company and its tax number here too. Without ' +
      'it nothing is printed.',
  }),
  purchaseDate: dateSchema.optional().meta({
    description:
      'Day of the purchase, as YYYY-MM-DD. "2027-03-09" is printed as "Mar 9, 2027". Without it the label Date is not ' +
      'printed either; today is never filled in.',
  }),
  invoiceNumber: textSchema.default('').meta({
    description:
      'Number that identifies the receipt, such as "INV-20417", printed below "Invoice #". Also part of the title of ' +
      'the PDF. Without it the label is not printed either.',
  }),
  transactionNumber: textSchema.default('').meta({
    description:
      'Number of the payment at the payment provider, such as "TX-88-20417", printed below "Transaction no.". Without ' +
      'it the label is not printed either.',
  }),
  paymentMethod: textSchema.default('').meta({
    description:
      'How the buyer paid, such as "PayPal", printed below "Payment method". Without it the label is not printed either.',
  }),
  productName: textSchema.default('').meta({
    description:
      'What was sold, such as "Watercolour Basics", printed beside its price. A receipt has only one ' +
      'product. Without it the price has no name.',
  }),
  productImage: logoSchema.optional().meta({
    description:
      'Picture of the product, printed before its name, 45 points wide and 30 points high, and cut to these ' +
      `proportions: ${imageRules} Without it the space stays empty.`,
  }),
  price: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Price of the product before the discount and without tax, such as "49.50", printed beside its name and as the ' +
        'subtotal. Also checked, but not expressed in this JSON Schema: it has no more decimals than the currency. ' +
        'Without it the price is 0, which is printed.',
    }),
  couponCode: textSchema.default('').meta({
    description:
      'Code of the coupon that gave the discount, such as "WELCOME", printed as in "Coupon: WELCOME", with ' +
      '"(20% off once)" below it. Without it only "Coupon" is printed. Not printed without a discount.',
  }),
  couponDuration: textSchema.default('').meta({
    description:
      'How long the coupon counts, printed after "off": the original has "once" and "forever". Without it nothing is ' +
      'printed there. Not printed without a discount.',
  }),
  discount: decimalSchema(12)
    .default('0')
    .meta({
      description:
        'Discount as an amount, such as "10", taken off the price before tax and printed as in "($10.00 USD off once)". ' +
        'Written without a minus sign. Also checked, but not expressed in this JSON Schema: it is not larger than the ' +
        'price, and has no more decimals than the currency. Without it, or with "0", only discountRate counts.',
    }),
  discountRate: decimalSchema(3)
    .default('0')
    .meta({
      description:
        'Discount in percent of the price, such as "20", printed as in "(20% off once)". The amount is rounded to the ' +
        'decimals of the currency, half away from zero. Also checked, but not expressed in this JSON Schema: it is not ' +
        'more than 100, and left out when discount is given. Without both, or with "0", there is no line for a coupon.',
    }),
  taxRate: decimalSchema(3)
    .optional()
    .meta({
      description:
        'Tax in percent of the price after the discount, such as "8.25", printed as in "Sales tax (8.25%)", with at ' +
        'least one decimal. The tax is rounded to the decimals of the currency, half away from zero. Without it the ' +
        'line is not printed; "0" prints it with the amount 0.',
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
    title: 'Invoice / Purchase Confirmed / 0001',
    description:
      'Input document of the receipt "Your purchase is confirmed" that a buyer of an online course gets by email, as of ' +
      'the end of 2025, printed on A4. Everything that identifies the seller is a field. Subtotal, tax and total are ' +
      'calculated, so they are not fields. Money and percentages are strings, so that they stay exact. Also checked, ' +
      'but not expressed in this JSON Schema: no text contains control characters other than tabs and line breaks, or ' +
      'broken Unicode (half of a surrogate pair), and the fields logo, productImage, price, discount and discountRate ' +
      'have rules in their descriptions. Those of the last three are checked only once all other fields are valid. Not ' +
      'reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type ReceiptInput = z.output<typeof receiptInputSchema>;

/** Finds the problems that need more than one field. */
export function findProblems({ currency, price, discount, discountRate }: ReceiptInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const tooManyDecimals = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
  const checks = [
    { isWrong: countDecimals(price) > decimals, field: 'price', message: tooManyDecimals },
    { isWrong: countDecimals(discount) > decimals, field: 'discount', message: tooManyDecimals },
    {
      isWrong: new Big(discount).gt(price),
      field: 'discount',
      message: `Must not be larger than the price, which is ${price}`,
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
