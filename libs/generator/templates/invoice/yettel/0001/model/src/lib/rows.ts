import { dateSchema, decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

const lines = 'A line break (\\n) starts a new line.';
const orEmptyCell = 'Without it the cell stays empty.';

const itemSchema = z.strictObject(
  {
    classification: textSchema.default('').meta({
      description:
        'Code of the kind of service in the statistical classification of products, such as "00.14.20", printed after ' +
        '"CPA" in bold above the first of several items with the same code, and in the VAT summary, which has a row for ' +
        'each VAT rate and code. Without it nothing is printed there.',
    }),
    description: textSchema.default('').meta({
      description: `What is charged, such as "Museum guide by phone". ${lines} ${orEmptyCell}`,
    }),
    periodStart: dateSchema.optional().meta({
      description:
        'First day that is charged, as YYYY-MM-DD, printed without the year, such as "03.09.". Without it only the ' +
        'last day is printed.',
    }),
    periodEnd: dateSchema.optional().meta({
      description:
        'Last day that is charged, written and printed like periodStart, behind it. Without it only the first day is ' +
        'printed.',
    }),
    calls: textSchema.default('').meta({
      description: `Number of calls or connections, such as "14", printed as it is written. Nothing is calculated with it. ${
        orEmptyCell
      }`,
    }),
    quantity: z
      .string({ error: 'Must be a number in quotes, such as "2.50" or "14/31"' })
      .regex(/^(?:\d{1,6}(?:\.\d{1,6})?|\d{1,3}\/0{0,2}[1-9]\d{0,2})$/, {
        error: 'Must be a number such as 2.50, or a part of a month such as 14/31',
      })
      .default('1')
      .meta({
        description:
          'How much is charged, such as "2.50", or the part of a month as days and days of the month, such as "14/31". ' +
          'Printed with all its digits and a decimal comma. Without it it is 1.',
      }),
    unit: textSchema.default('').meta({
      description: `Unit of the quantity, such as "month", "day" or "pcs". ${orEmptyCell}`,
    }),
    unitCost: decimalSchema(9)
      .default('0')
      .meta({
        description:
          'Net price of one unit, or of a whole month when the quantity is a part of one, such as "48.50". Without it ' +
          'the price is 0.',
      }),
    vatRate: decimalSchema(3).default('0').meta({
      description:
        'Value added tax of the item in percent, such as "20", printed without the sign. Without it it is 0.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** A group of items, which can start a phone number. */
export const sectionSchema = z.strictObject(
  {
    phoneNumber: textSchema.default('').meta({
      description:
        'Mobile phone number that starts with this section, such as "00-000-0014". It gets a table of its own with its ' +
        'sums, and a row in the summary. Leave it out in the other sections of the same phone number. Without it in ' +
        'the first section, the sums are printed without a number.',
    }),
    name: textSchema.default('').meta({
      description:
        'Name of the group of items, such as "Monthly fees", printed in bold above them. Without it the items follow ' +
        'directly.',
    }),
    items: z
      .array(itemSchema, { error: 'Must be a list of items in square brackets' })
      .default([])
      .meta({
        description:
          'What is charged in this section, in this order. Without items, "There are no fees to invoice." is printed ' +
          'below its name.',
      }),
  },
  { error: 'Must be a section in curly brackets, such as { "name": "Monthly fees", "items": [] }' },
);

/** A payment since the previous invoice. */
export const paymentSchema = z.strictObject(
  {
    date: dateSchema.optional().meta({
      description: `Day of the payment, as YYYY-MM-DD, printed as "2027.03.09.". ${orEmptyCell}`,
    }),
    amount: decimalSchema(9).default('0').meta({
      description:
        'What the customer paid, such as "48.50", without a minus. It is printed with one. Without it it is 0.',
    }),
  },
  { error: 'Must be a payment in curly brackets, such as { "date": "2027-03-09", "amount": "48.50" }' },
);
