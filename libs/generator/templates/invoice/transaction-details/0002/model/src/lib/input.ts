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
import * as z from 'zod';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'transaction-details', version: '0002' };

/** Every field of the input document, before the checks that need more than one of them. */
export const fieldsSchema = z.strictObject({
  template: z
    .literal(formatTemplateId(templateId))
    .meta({ description: 'Document type, name and version of the template that this document fills. Not printed.' }),
  ...paymentFields,
  items: z
    .array(itemSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What was bought, one table row for each item, in this order. The subtotals are calculated: unitCost times ' +
        'quantity, rounded to the currency. Without items the part Order details is not printed, and the purchase ' +
        'total is 0.',
    }),
  salesTax: amountSchema.meta({
    description:
      `Tax that was paid on top of the items, such as "9.60". Written without a minus sign. ${decimalsRule} Without it ` +
      'the row prints 0.',
  }),
  shipping: amountSchema.meta({
    description:
      `What was paid for shipping, such as "14.80". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0.',
  }),
  handling: amountSchema.meta({
    description:
      `What was paid for handling, such as "2". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0.',
  }),
  insurance: amountSchema.meta({
    description:
      `What was paid for insurance, such as "3". Written without a minus sign. ${decimalsRule} Without it the row ` +
      'prints 0.',
  }),
  sellerWebsite: textSchema.default('').meta({
    description:
      'Web address of the seller, such as "https://brightwater.example.com". It and the sellerName are printed ' +
      'underlined, like links, but cannot be clicked. Its form is not checked. Without it the line is not printed, and ' +
      'the sellerName is plain.',
  }),
  helpNote: textSchema.default('').meta({
    description:
      'Where the provider offers help, such as "Visit the Example Pay Help Desk about this payment.", printed at the ' +
      'end after "Need help?". Without it that line is not printed.',
  }),
  helpLink: textSchema.default('').meta({
    description:
      'The words of the helpNote that are printed underlined, like a link, such as "Example Pay Help Desk". Where they ' +
      'occur twice, only the first place counts. Also checked, but not expressed in this JSON Schema: the helpNote ' +
      'contains them. Without it nothing is underlined there.',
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
    title: 'Invoice / Transaction Details / 0002',
    description:
      'Input document of the page on which a payment provider shows the buyer the details of a payment, in its older ' +
      'design with frames around the tables, printed from the browser on A4. The provider and the seller are any ' +
      'companies. It covers payments for items that were sent, not refunds or money that was received. All amounts are ' +
      'written without a sign; the sums are calculated, so they are not fields. Money and quantities are strings, so ' +
      'that they stay exact. Amounts are printed with a comma before the decimals. Also checked, but not expressed in ' +
      'this JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half ' +
      'of a surrogate pair), and the amounts and helpLink have rules in their descriptions. Those are checked only once ' +
      'all other fields are valid. Not reported: of a key that is written twice in one object, only the last value ' +
      'counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type TransactionInput = z.output<typeof transactionInputSchema>;

/** The fields with an amount that must fit the currency. */
const amountFields = ['salesTax', 'shipping', 'handling', 'insurance', 'discount', 'fee'] as const;

/** Finds the problems that need more than one field. */
export function findProblems(input: TransactionInput): FieldProblem[] {
  const amounts = amountFields.map((field) => ({ path: [field], amount: input[field] }));
  return [
    ...findDecimalProblems(input.currency, amounts),
    ...findDiscountProblems(input),
    ...(input.helpNote.includes(input.helpLink)
      ? []
      : [{ path: ['helpLink'], message: 'Must be words of the text about help' }]),
  ];
}
