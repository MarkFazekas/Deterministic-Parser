import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, decimalSchema, logoSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { calculateAmounts } from './calculation';
import { currencyCodes } from './currency';
import { entrySchema, itemSchema, taxIdsSchema } from './input-parts';
import { settingsSchema } from './settings';

/** The colour of the original for a seller who has chosen none. */
export const defaultAccentColor = '#525f7f';

/** What one version of the template prints differently, for the descriptions of the fields. */
export interface InputDescription {
  readonly id: TemplateId;
  /** When Stripe used the design, such as `from March 2025 on`. */
  readonly period: string;
}

/** Every field of an input document, before the checks that need more than one of them. */
// eslint-disable-next-line @typescript-eslint/explicit-function-return-type -- Zod infers the type
export function makeFieldsSchema(templateId: TemplateId) {
  return z.strictObject({
    template: z
      .literal(formatTemplateId(templateId))
      .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
    currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
      description:
        'ISO 4217 code of the currency of every amount, such as "USD". It decides the sign and the number of decimals of ' +
        'the printed amounts.',
    }),
    settings: settingsSchema.prefault({}).meta({
      description: 'How the invoice is rounded and printed. Each setting that is left out keeps its default.',
    }),
    accentColor: z
      .string({ error: 'Must be text in quotes' })
      .regex(/^#[\da-f]{6}$/i, { error: 'Must be a colour such as "#525f7f"' })
      .default(defaultAccentColor)
      .meta({
        description:
          `Colour of the bar at the top edge of every page, as "#" and six hexadecimal digits. Without it the bar is ` +
          `grey-blue, "${defaultAccentColor}".`,
      }),
    logo: logoSchema.optional().meta({
      description:
        'Logo of the seller, printed at the top right, at most 126 pt wide and 40.5 pt high: a PNG or JPEG file as a ' +
        'data URL, "data:image/png;base64,..." or "data:image/jpeg;base64,...". Also checked, but not expressed in this ' +
        'JSON Schema: the Base64 has padding and no line breaks, the file is complete and of the type that the URL names, ' +
        'has at most 5 MB, and is 1 to 5000 pixels wide and high. Without it the name of the seller is printed there in ' +
        'large grey letters.',
    }),
    invoiceNumber: textSchema
      .max(100, { error: 'Must have at most 100 characters' })
      .default('')
      .meta({
        description:
          'Number that identifies the invoice, such as "A1B2C3D4-0001". Also the reference of the bank transfer, a part of ' +
          'the line at the bottom of every page, and of the title of the PDF. Without it the label Invoice number is not ' +
          'printed either.',
      }),
    issueDate: dateSchema.optional().meta({
      description:
        'Day the invoice is issued, as YYYY-MM-DD; not printed on a receipt. "2027-03-09" is printed as "March 9, 2027". Without it the label ' +
        'Date of issue is not printed either; today is never filled in.',
    }),
    dueDate: dateSchema.optional().meta({
      description:
        'Last day of payment, as YYYY-MM-DD; not printed on a receipt. "2027-03-09" is printed as "March 9, 2027", also in the heading "$35.00 ' +
        'USD due March 9, 2027". It is not compared with issueDate. Without it the label Date due is not printed ' +
        'either, and the heading ends with "due".',
    }),
    receiptNumber: textSchema
      .max(100, { error: 'Must have at most 100 characters' })
      .default('')
      .meta({
        description:
          'Number that identifies the receipt, such as "0000-0014". Also in the line at the bottom of every page and in ' +
          'the title of the PDF. Only a receipt prints it; see the setting kind. Without it its label is not printed either.',
      }),
    paidDate: dateSchema.optional().meta({
      description:
        'Day of the payment, as YYYY-MM-DD. "2027-03-09" is printed as "March 9, 2027", also in the heading "$35.00 paid ' +
        'on March 9, 2027". Only a receipt prints it. Without it the label Date paid is not printed either, and the ' +
        'heading ends with "paid".',
    }),
    paymentMethod: textSchema.default('').meta({
      description:
        'How the buyer paid, such as "Visa - 0000". Only a receipt prints it: version 0001 in a table with the payment, ' +
        'the older versions below the date. Without it the label is not printed either; version 0001 leaves the cell empty.',
    }),
    customFields: z
      .array(
        entrySchema('Label of the line, such as "Purchase order".', 'What is printed beside it, such as "PO-88231".'),
        { error: 'Must be a list of fields in square brackets' },
      )
      .default([])
      .meta({
        description:
          'More lines below the dates, in this order, each with its own label. Without them none is printed.',
      }),
    sellerName: textSchema.default('').meta({
      description:
        'Name of the seller, who issues the invoice, such as "Brightwater Widgets LLC". Also printed at the top right if ' +
        'there is no logo. Without it neither is printed.',
    }),
    sellerHandle: textSchema.default('').meta({
      description:
        'Name of the seller\'s account, such as "@brightwater", printed after the name on a light oval. Without it, or ' +
        'without sellerName, nothing is printed there.',
    }),
    sellerAddress: textSchema.default('').meta({
      description:
        'Address of the seller, with a line break (\\n) between the lines, such as "14 Example Street\\nSample City\\n' +
        'Example Country". Without it nothing is printed there.',
    }),
    sellerPhone: textSchema.default('').meta({
      description: 'Phone number of the seller, such as "+1 555-0100". Without it the line is not printed.',
    }),
    sellerEmail: textSchema.default('').meta({
      description: 'Email address of the seller, such as "billing@example.com". Without it the line is not printed.',
    }),
    sellerTaxIds: taxIdsSchema.meta({
      description:
        'Tax numbers of the seller, each in a line of its own below the address. Without them none is printed.',
    }),
    clientName: textSchema.default('').meta({
      description:
        'Name of the buyer, who pays the invoice, such as "Northfield Test Industries Inc.". Without it the line is not ' +
        'printed; the label Bill to always is.',
    }),
    clientAddress: textSchema.default('').meta({
      description:
        'Address of the buyer, with a line break (\\n) between the lines. Without it nothing is printed there.',
    }),
    clientPhone: textSchema.default('').meta({
      description: 'Phone number of the buyer. Without it the line is not printed.',
    }),
    clientEmail: textSchema.default('').meta({
      description: 'Email address of the buyer. Without it the line is not printed.',
    }),
    clientTaxIds: taxIdsSchema.meta({
      description:
        'Tax numbers of the buyer, each in a line of its own below the address. Without them none is printed.',
    }),
    shipTo: textSchema.default('').meta({
      description:
        'Who gets the goods: name, address and phone, with a line break (\\n) between the lines. Without it the label ' +
        'Ship to is not printed either.',
    }),
    memo: textSchema.default('').meta({
      description: 'Text above the items, such as "Welcome back.". Line breaks (\\n) are kept.',
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What is invoiced, one table row for each item, in this order. The amount of a row is calculated: unitCost times ' +
          'quantity. Also checked, but not expressed in this JSON Schema: credits are not larger than the other items ' +
          'together. Without items only the header of the table is printed, and the subtotal is 0.',
      }),
    discountName: textSchema.default('').meta({
      description:
        'Name of the discount, usually its code, such as "WELCOME10". Printed before the amount, as in "WELCOME10 ($5.00 ' +
        'off)". Without it the name is "Discount". Not printed without a discount.',
    }),
    discount: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Amount, not percentage, taken off the subtotal before tax, such as "50". Written without a minus sign. Also ' +
          'checked, but not expressed in this JSON Schema: it is not larger than the subtotal rounded to the decimals of ' +
          'the currency, and has no more decimals than the currency. Without it, or with "0", its line is not printed.',
      }),
    taxName: textSchema.default('').meta({
      description:
        'Name of the tax, such as "VAT", as in "VAT (20% on $50.00)". Without it the name is "Tax". Not printed without ' +
        'taxRate.',
    }),
    taxRate: decimalSchema(3)
      .optional()
      .meta({
        description:
          'Tax in percent of the subtotal after the discount, such as "8.25" for 8.25%. With it, also with "0", the total ' +
          'without tax and the tax are printed; without it neither is.',
      }),
    reverseCharge: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(false)
      .meta({
        description:
          'Whether the buyer pays the tax to the tax office. If true, each item has the tax rate 0% with a note, "Tax to ' +
          'be paid on reverse charge basis"; the setting reverseChargeNote can move it. Also checked, but not expressed in this JSON Schema: there is no taxRate ' +
          'then.',
      }),
    footer: textSchema.default('').meta({
      description:
        'Text below the totals, such as terms or the registered address of the seller. Line breaks (\\n) are kept.',
    }),
    closingNote: textSchema.default('').meta({
      description:
        'Small text at the bottom of the page, or after the rest if that is longer, such as "The plan ' +
        'goes on until you end it.". Only a receipt prints it.',
    }),
    accountHolder: textSchema.default('').meta({
      description:
        'Holder of the bank account to pay to. With at least one of the five bank fields, the invoice explains how to pay ' +
        'with a bank transfer, and names the invoice number as its reference. The setting bankInstructions decides the wording.',
    }),
    bankName: textSchema.default('').meta({
      description: 'Name of the bank, such as "Example Bank". Without it the line is not printed.',
    }),
    routingNumber: textSchema.default('').meta({
      description: 'Routing number of a bank in the USA. Without it the line is not printed.',
    }),
    accountNumber: textSchema.default('').meta({
      description: 'Number of the bank account. Without it the line is not printed.',
    }),
    swiftCode: textSchema.default('').meta({
      description: 'SWIFT code (BIC) of the bank, such as "TEST0000". Without it the line is not printed.',
    }),
  });
}

/** The input document of one version of the template. */
export function makeInputSchema({ id, period }: InputDescription): z.ZodType<InvoiceInput> {
  return makeFieldsSchema(id)
    .superRefine((input, context) => {
      // Zod gets here even with a wrong number, which cannot be calculated.
      if (context.issues.length > 0) {
        return;
      }
      for (const { path, message } of [...findIndependentProblems(input), ...findSubtotalProblems(input)]) {
        context.addIssue({ code: 'custom', path: [...path], message });
      }
    })
    .meta({
      title: `Invoice / Stripe / ${id.version}`,
      description:
        `Input document of an invoice, or of a receipt for it, in the design that Stripe gave the invoices of its customers ${period}. The ` +
        'seller is any company. Subtotal, tax and amount due are calculated, so they are not fields. Money, ' +
        'quantities and percentages are strings, so that they stay exact. Also checked, but not expressed in this ' +
        'JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of ' +
        'a surrogate pair), and the fields logo, items, discount and reverseCharge have rules in their descriptions. ' +
        'Those of the last three are checked only once all other fields are valid. Not reported: of a key that is ' +
        'written twice in one object, only the last value counts.',
    });
}

/** A validated input document, with a default for everything that was left out. */
export type InvoiceInput = z.output<ReturnType<typeof makeFieldsSchema>>;

/** Finds the problems for which the subtotal does not matter. */
export function findIndependentProblems({ currency, discount, taxRate, reverseCharge }: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[currency];
  const problems: FieldProblem[] = [];
  if (countDecimals(discount) > decimals) {
    const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${currency}`;
    problems.push({ path: ['discount'], message });
  }
  if (reverseCharge && taxRate !== undefined) {
    problems.push({
      path: ['taxRate'],
      message: 'Must be left out with reverse charge, because the buyer pays the tax',
    });
  }
  return problems;
}

/** Compares the credits and the discount with what they are taken off, as it is printed. */
export function findSubtotalProblems(input: InvoiceInput): FieldProblem[] {
  const decimals = currencyDecimals[input.currency];
  const subtotal = calculateAmounts(input).subtotal.round(decimals, Big.roundHalfUp);
  if (subtotal.lt(0)) {
    const index = input.items.findLastIndex(({ unitCost }) => unitCost.startsWith('-'));
    const message = 'Must not make the credits larger than the other items together';
    return [{ path: ['items', index, 'unitCost'], message }];
  }
  const message = `Must not be larger than the subtotal, which is ${subtotal.toFixed(decimals)}`;
  return subtotal.lt(input.discount) ? [{ path: ['discount'], message }] : [];
}
