import {
  extraAmountFields,
  findPaymentProblems,
  itemSchema,
  paymentFields,
} from '@generator/invoice-transaction-details-model';
import { formatTemplateId, type TemplateId } from '@generator/shared';
import { textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { settingsSchema } from './settings';

/** The name of this template version. */
export const templateId: TemplateId = { documentType: 'invoice', name: 'transaction-details', version: '0003' };

/** An item, whose cell stays empty without a number here. */
const itemWithoutHyphenSchema = itemSchema.extend({
  productNumber: textSchema.default('').meta({
    description:
      'Number of the item in the shop, such as "20417", printed after "Item #". Without it the cell stays empty.',
  }),
});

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
  transactionDate: paymentFields.transactionDate.meta({
    description:
      'Day of the payment, as YYYY-MM-DD. "2027-03-09" is printed as "09 March 2027" at the top. Without it no day is ' +
      'printed; today is never filled in.',
  }),
  transactionTime: paymentFields.transactionTime,
  timeZone: paymentFields.timeZone,
  transactionId: textSchema.default('').meta({
    description:
      'Number that the provider gave the payment, such as "00EXAMPLE00000001", printed at the top after "Transaction ' +
      'ID:". Also a part of the title of the PDF. Without it that label is not printed either.',
  }),
  transactionStatus: textSchema.default('').meta({
    description:
      'State of the payment, such as "Completed", printed after "Payment Status:". Without it the line is not printed.',
  }),
  transactionType: textSchema.default('').meta({
    description:
      'Kind of the payment, such as "Checkout", printed after "Payment Type:". Without it the line is not printed.',
  }),
  shippingAddress: textSchema.default('').meta({
    description:
      'Who paid and gets the goods, with a line break (\\n) between the lines: usually name, city, street, postal code ' +
      'and country, such as "Northfield Test Industries Inc.\\nTest Springs\\n200 Sample Avenue\\n00000\\nEXAMPLELAND". ' +
      'Without it and addressStatus the label Shipping address is not printed either.',
  }),
  addressStatus: paymentFields.addressStatus,
  trackingNote: paymentFields.trackingNote,
  items: z
    .array(itemWithoutHyphenSchema, { error: 'Must be a list of items in square brackets' })
    .default([])
    .meta({
      description:
        'What was bought, one table row for each item, in this order. The subtotals are calculated: unitCost times ' +
        'quantity, rounded to the currency. Without items the part Order details is not printed, and the purchase ' +
        'total is 0.',
    }),
  ...extraAmountFields,
  discount: paymentFields.discount,
  discountName: textSchema.default('').meta({
    description:
      'Name of the discount, such as "Spring sale", printed in brackets beside its amount. Without it, or without a ' +
      'discount, nothing is printed there.',
  }),
  fee: paymentFields.fee,
  invoiceId: textSchema.default('').meta({
    description:
      'Number that the seller gave the purchase, such as "WEB-20417", printed beside "Invoice ID". Without it the line ' +
      'is not printed.',
  }),
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who received the payment, such as "Brightwater Art School", printed beside "Contact ' +
      'information". The title does not repeat it by itself. Without it the line is not printed.',
  }),
  receiverStatus: paymentFields.receiverStatus,
  sellerWebsite: textSchema.default('').meta({
    description:
      'Web address of the seller, such as "https://brightwater.example.com". Printed as text, not as a link. Its form ' +
      'is not checked. Without it the line is not printed.',
  }),
  sellerEmail: paymentFields.sellerEmail,
  paidTo: textSchema.default('').meta({
    description:
      'E-mail address of the account that received the payment, such as "pay@brightwater.example.com", printed beside ' +
      '"Payment Sent to". The sellerEmail is not repeated there by itself. Its form is not checked. Without it the ' +
      'line is not printed.',
  }),
  helpNote: textSchema.default('').meta({
    description:
      'Where the provider offers help, such as "Visit the Example Pay Help Desk about this payment.", printed below ' +
      '"Need help?". Without it that heading is not printed either.',
  }),
  helpLink: textSchema.default('').meta({
    description:
      'The words of the helpNote that are printed in black, darker than the others, such as "Example Pay Help Desk". ' +
      'Where they occur twice, only the first place counts. Also checked, but not expressed in this JSON Schema: the ' +
      'helpNote contains them. Without it all words have the same colour.',
  }),
  memo: textSchema.default('').meta({
    description:
      'What the seller wrote about the payment, such as a list of the items, printed at the end beside "Memo". Line ' +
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
    for (const { path, message } of findPaymentProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Transaction Details / 0003',
    description:
      'Input document of the page on which a payment provider shows the buyer the details of a payment, in its oldest ' +
      'design with grey bands, printed from the browser on A4. The provider and the seller are any companies. It covers ' +
      'payments for items that were sent, not refunds or money that was received. All amounts are written without a ' +
      'sign; the sums are calculated, so they are not fields. Money and quantities are strings, so that they stay ' +
      'exact. Amounts are printed with a comma before the decimals. Also checked, but not expressed in this JSON ' +
      'Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair), and the amounts and helpLink have rules in their descriptions. Those are checked only once all ' +
      'other fields are valid. Not reported: of a key that is written twice in one object, only the last value counts.',
  });

/** A validated input document, with a default for everything that was left out. */
export type TransactionInput = z.output<typeof transactionInputSchema>;
