import { currencyDecimals, type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { countDecimals, dateSchema, textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { sumBeforeDiscount } from './calculation';
import { currencyCodes } from './currency';
import { activitySchema, amountSchema, decimalsRule, itemSchema } from './row-schemas';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'transaction-details', version: '0001' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". Printed after each amount, with the usual sign ' +
      'before it if there is one, as in "$49,50 USD" and "49,500 KWD". It also decides the number of decimals.',
  }),
  settings: settingsSchema.prefault({}).meta({
    description: 'How the document is printed. Each setting that is left out keeps its default.',
  }),
  providerName: textSchema.default('').meta({
    description:
      'Name of the payment provider whose page this is, such as "Example Pay". Printed before "Transaction Fee". ' +
      'Without it only "Transaction Fee" is printed.',
  }),
  title: textSchema.default('').meta({
    description:
      'Title of the page, such as "Payment sent to Brightwater Art School", "Recurring Sent" or "Invoice from ' +
      'Brightwater Art School". Without it the line is not printed.',
  }),
  transactionDate: dateSchema.optional().meta({
    description:
      'Day of the payment, as YYYY-MM-DD. "2027-03-09" is printed as "09 March 2027". Without this, transactionTime ' +
      'and timeZone the label Date is not printed either; today is never filled in.',
  }),
  transactionTime: z
    .string({ error: 'Must be text in quotes' })
    .regex(/^(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d$/, {
      error: 'Must be a time of day with 24 hours in the form "14:05:09"',
    })
    .optional()
    .meta({
      description:
        'Time of the payment with 24 hours, as HH:MM:SS. "14:05:09" is printed after the date as "at 2:05:09 PM". ' +
        'Without it no time is printed.',
    }),
  timeZone: textSchema.default('').meta({
    description:
      'Short name of the time zone, such as "PST", printed after the time. The time is not converted. Without it ' +
      'nothing is printed there.',
  }),
  transactionType: textSchema.default('').meta({
    description:
      'Kind of the payment, such as "Checkout", "Recurring" or "Goods and Services". Without it its label is not ' +
      'printed either, and the next fields move up.',
  }),
  transactionId: textSchema.default('').meta({
    description:
      'Number that the provider gave the payment, such as "00EXAMPLE00000001". As in the original, its label is ' +
      '"Transaction ID" if there is an invoiceId, and "Invoice ID" if there is none. Also a part of the title of the ' +
      'PDF. Without it its label is not printed either.',
  }),
  transactionStatus: textSchema.default('').meta({
    description: 'State of the payment, such as "Completed". Without it its label is not printed either.',
  }),
  invoiceId: textSchema.default('').meta({
    description:
      'Number that the seller gave the purchase, such as "WEB-20417", printed below "Invoice ID". Without it ' +
      'transactionId is printed below that label.',
  }),
  billingAgreementId: textSchema.default('').meta({
    description:
      'Number of the agreement by which the seller may take money repeatedly, such as "B-00EXAMPLE0000001". Without it ' +
      'its label is not printed either.',
  }),
  reason: textSchema.default('').meta({
    description: 'Why the payment was made, such as "Billing Agreement". Without it its label is not printed either.',
  }),
  note: textSchema.default('').meta({
    description:
      'What the buyer wrote to the seller, printed below "Note to" with the sellerName. Line breaks (\\n) are kept. ' +
      'Without it its label is not printed either.',
  }),
  billingAddress: textSchema.default('').meta({
    description:
      'Who paid, with a line break (\\n) between the lines: usually name with tax number, city, street, postal code and ' +
      'country, such as "Northfield Test Industries Inc.\\nTest Springs\\n200 Sample Avenue\\n00000\\nEXAMPLELAND". ' +
      'Without it and addressStatus the label Billing address is not printed either.',
  }),
  addressStatus: textSchema.default('').meta({
    description:
      'Whether the provider has checked the address, such as "Confirmed", printed as its last line. Without it the ' +
      'line is not printed.',
  }),
  trackingNote: textSchema.default('').meta({
    description:
      'What the provider says about the tracking of parcels, such as "Add a tracking number for each parcel.", printed ' +
      'below "Tracking Information". Without it that heading is not printed either.',
  }),
  activities: z
    .array(activitySchema, { error: 'Must be a list of steps in square brackets' })
    .default([])
    .meta({
      description:
        'Steps of the payment, such as its authorization, one table row for each, in this order. They do not change the ' +
        'other amounts. Without them the whole part Transaction Activity is not printed.',
    }),
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What was bought, one table row for each item, in this order. The subtotals are calculated: unitCost times ' +
        'quantity, rounded to the currency. Without items the part Order details is not printed, and amount says what ' +
        'was paid.',
    }),
  amount: amountSchema.meta({
    description:
      'What was paid, such as "120.50", for a payment without items. Written without a minus sign. Also checked, but ' +
      'not expressed in this JSON Schema: it is 0 or left out if there are items, and has no more decimals than the ' +
      'currency. Without it and without items the amount is 0, which is printed.',
  }),
  paidFor: textSchema.default('').meta({
    description:
      'What a payment without items was for, such as "Art lessons", printed instead of the label Gross Amount among ' +
      'the amounts. Also checked, but not expressed in this JSON Schema: it is left out if there are items. Without it ' +
      'the label is Gross Amount.',
  }),
  salesTax: amountSchema.meta({
    description:
      `Tax that was paid on top of the items, such as "9.60". Written without a minus sign. ${decimalsRule} Without it ` +
      'the row prints 0, or nothing with the setting showZeroRows.',
  }),
  shipping: amountSchema.meta({
    description:
      `What was paid for shipping, such as "14.80". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0, or nothing with the setting showZeroRows.',
  }),
  handling: amountSchema.meta({
    description:
      `What was paid for handling, such as "2". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0, or nothing with the setting showZeroRows.',
  }),
  insurance: amountSchema.meta({
    description:
      `What was paid for insurance, such as "3". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0, or nothing with the setting showZeroRows.',
  }),
  discount: amountSchema.meta({
    description:
      'Amount, not percentage, taken off everything above, such as "12.80". Written and printed without a minus sign. ' +
      'Also checked, but not expressed in this JSON Schema: it is not larger than what it is taken from, and has no more ' +
      'decimals than the currency. Without it, or with "0", its row is not printed.',
  }),
  fee: amountSchema.meta({
    description:
      'What the provider took from the buyer for the payment, such as "1.20". Written without a minus sign and printed ' +
      `with one. It is added to the net amount. ${decimalsRule} Without it the fee is 0, which is printed.`,
  }),
  agreementNote: textSchema.default('').meta({
    description:
      'Text of the link to the terms of a repeated payment, such as "View Terms", printed below the amounts, but not as ' +
      'a link. Without it nothing is printed there.',
  }),
  cardResponses: textSchema.default('').meta({
    description:
      'What the bank of the card answered, with a line break (\\n) between the lines, such as "Card check: passed". ' +
      'Printed below "Card and the Processor Response Details". Without it that label is not printed either.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who received the payment, such as "Brightwater Art School", printed below "Contact ' +
      'information" and in the label of the note. The title does not repeat it by itself. Without it the line is not ' +
      'printed.',
  }),
  sellerWebsite: textSchema.default('').meta({
    description:
      'Web address of the seller, such as "https://brightwater.example.com", printed as plain text. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  sellerEmail: textSchema.default('').meta({
    description:
      'E-mail address of the seller, such as "hello@brightwater.example.com". Its form is not checked. Without it the ' +
      'line is not printed.',
  }),
  sellerPhone: textSchema.default('').meta({
    description:
      'Phone number of the seller, such as "+1 555 0100". Its form is not checked. Without it the line is not printed.',
  }),
  receiverStatus: textSchema.default('').meta({
    description:
      'What the provider knows about the seller, such as "Verified", "Non-US - Verified" or "Non-US - Unverified", ' +
      'printed in bold after "The receiver of this payment is". Without it the line is not printed.',
  }),
  helpNote: textSchema.default('').meta({
    description:
      'Where the provider offers help, such as "Ask Example Pay about this payment on its help page.", printed in a ' +
      'frame after "Need help?". Without it the frame is not printed.',
  }),
  memo: textSchema.default('').meta({
    description:
      'What the seller wrote about the payment, such as a list of the items, printed at the end below "Memo". Line ' +
      'breaks (\\n) are kept. Without it that heading is not printed either.',
  }),
});

/** The input document of this template version. */
export const transactionInputSchema = fieldsSchema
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
    title: 'Invoice / Transaction Details / 0001',
    description:
      'Input document of the page on which a payment provider shows the buyer the details of a payment, printed from ' +
      'the browser on A4. The provider and the seller are any companies. It covers payments that were sent, not ' +
      'refunds or money that was received. All amounts are written without a sign; the sums are calculated, so they ' +
      'are not fields. Money and quantities are strings, so that they stay exact. Amounts are printed with a comma ' +
      'before the decimals. Also checked, but not expressed in this JSON Schema: no text contains control characters ' +
      'other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and the amounts and paidFor have ' +
      'rules in their descriptions. Those are checked only once all other fields are valid. Not reported: of a key that ' +
      'is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type TransactionInput = z.output<typeof transactionInputSchema>;

/** The fields with an amount that must fit the currency. */
const amountFields = ['amount', 'salesTax', 'shipping', 'handling', 'insurance', 'discount', 'fee'] as const;

/** Finds the problems that need more than one field. */
export function findProblems(input: TransactionInput): FieldProblem[] {
  const { items, amount, paidFor, discount } = input;
  const problems = findDecimalProblems(input);
  if (items.length > 0 && !new Big(amount).eq(0)) {
    problems.push({ path: ['amount'], message: 'Must be left out if there are items, which give the amount' });
  }
  if (items.length > 0 && paidFor.trim() !== '') {
    problems.push({ path: ['paidFor'], message: 'Must be left out if there are items, which say what was bought' });
  }
  const sum = sumBeforeDiscount(input);
  if (sum.lt(discount)) {
    problems.push({
      path: ['discount'],
      message: `Must not be larger than what it is taken from, which is ${sum.toFixed()}`,
    });
  }
  return problems;
}

function findDecimalProblems(input: TransactionInput): FieldProblem[] {
  const decimals = currencyDecimals[input.currency];
  const message = `Must not have more than ${String(decimals)} decimals, like every amount in ${input.currency}`;
  const amounts = [
    ...input.activities.flatMap(({ grossAmount, feeAmount }, index) => [
      { path: ['activities', index, 'grossAmount'], amount: grossAmount },
      { path: ['activities', index, 'feeAmount'], amount: feeAmount },
    ]),
    ...amountFields.map((field) => ({ path: [field], amount: input[field] })),
  ];
  return amounts.filter(({ amount }) => countDecimals(amount) > decimals).map(({ path }) => ({ path, message }));
}
