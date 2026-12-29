import {
  amountSchema,
  decimalsRule,
  findDecimalProblems,
  findDiscountProblems,
  itemSchema,
  paymentFields,
} from '@generator/invoice-transaction-details-model';
import { type FieldProblem, formatTemplateId, type TemplateId } from '@generator/shared';
import { textSchema } from '@generator/shared/model';
import Big from 'big.js';
import * as z from 'zod';

import { activitySchema } from './activity-schema';
import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'transaction-details', version: '0001' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  currency: paymentFields.currency,
  settings: settingsSchema.prefault({}).meta({
    description: 'How the document is printed. Each setting that is left out keeps its default.',
  }),
  providerName: paymentFields.providerName,
  title: paymentFields.title,
  transactionDate: paymentFields.transactionDate,
  transactionTime: paymentFields.transactionTime,
  timeZone: paymentFields.timeZone,
  transactionType: paymentFields.transactionType,
  transactionId: paymentFields.transactionId,
  transactionStatus: paymentFields.transactionStatus,
  invoiceId: paymentFields.invoiceId,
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
  billingAddress: paymentFields.billingAddress,
  addressStatus: paymentFields.addressStatus,
  trackingNote: paymentFields.trackingNote,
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
  discount: paymentFields.discount,
  fee: paymentFields.fee,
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
  sellerName: paymentFields.sellerName,
  sellerWebsite: textSchema.default('').meta({
    description:
      'Web address of the seller, such as "https://brightwater.example.com", printed as plain text. Its form is not ' +
      'checked. Without it the line is not printed.',
  }),
  sellerEmail: paymentFields.sellerEmail,
  sellerPhone: paymentFields.sellerPhone,
  receiverStatus: paymentFields.receiverStatus,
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
  const { currency, activities, items, amount, paidFor } = input;
  const problems = findDecimalProblems(currency, [
    ...activities.flatMap(({ grossAmount, feeAmount }, index) => [
      { path: ['activities', index, 'grossAmount'], amount: grossAmount },
      { path: ['activities', index, 'feeAmount'], amount: feeAmount },
    ]),
    ...amountFields.map((field) => ({ path: [field], amount: input[field] })),
  ]);
  if (items.length > 0 && !new Big(amount).eq(0)) {
    problems.push({ path: ['amount'], message: 'Must be left out if there are items, which give the amount' });
  }
  if (items.length > 0 && paidFor.trim() !== '') {
    problems.push({ path: ['paidFor'], message: 'Must be left out if there are items, which say what was bought' });
  }
  return [...problems, ...findDiscountProblems(input)];
}
