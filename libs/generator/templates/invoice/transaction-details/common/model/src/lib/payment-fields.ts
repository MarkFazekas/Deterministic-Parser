import { dateSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

import { currencyCodes } from './currency';
import { amountSchema, decimalsRule } from './item-schema';

/** The fields that every version prints in the same way. */
export const paymentFields = {
  currency: z.enum(currencyCodes, { error: 'Must be the code of an active currency, such as "USD"' }).meta({
    description:
      'ISO 4217 code of the currency of every amount, such as "USD". Printed after each amount, with the usual sign ' +
      'before it if there is one, as in "$49,50 USD" and "49,500 KWD". It also decides the number of decimals.',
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
  sellerName: textSchema.default('').meta({
    description:
      'Name of the seller, who received the payment, such as "Brightwater Art School", printed below "Contact ' +
      'information" and in the label of the note. The title does not repeat it by itself. Without it the line is not ' +
      'printed.',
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
};

/** What was paid on top of the items, for the versions that print each part although it is 0. */
export const extraAmountFields = {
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
};
