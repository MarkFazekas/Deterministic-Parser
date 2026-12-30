import { dateSchema, decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

const lines = 'A line break (\\n) starts a new line.';
const orEmptyCell = 'Without it the cell stays empty.';

/** What is charged. */
export const itemSchema = z.strictObject(
  {
    articleNumber: textSchema.default('').meta({
      description: `Number of the article in the list of the seller, such as "700014". ${orEmptyCell}`,
    }),
    description: textSchema.default('').meta({
      description: `What is charged, such as "Lantern, oiled and polished". ${lines} ${orEmptyCell}`,
    }),
    unit: textSchema.default('').meta({
      description: `Unit of the quantity, such as "PC", also printed in the line of a price for several units. ${orEmptyCell}`,
    }),
    quantity: decimalSchema(5).default('1').meta({
      description:
        'How many units are charged, such as "14" or "2.5". Printed with all its digits. Without it it is 1.',
    }),
    unitPrice: decimalSchema(7)
      .default('0')
      .meta({
        description:
          'Net price, such as "4200". It is for one unit, or for as many as pricePer says. Printed with the decimals of ' +
          'the currency, none in HUF, or more if it has more. Without it it is 0.',
      }),
    pricePer: z
      .string({ error: 'Must be a whole number in quotes, such as "1000"' })
      .regex(/^[1-9]\d{0,5}$/, { error: 'Must be a whole number from 1 to 999999, such as 1000' })
      .default('1')
      .meta({
        description:
          'How many units the price is for, such as "1000" for a price that would have a fraction for one unit. Then a ' +
          'third line of the item says so, such as "HUF/1.000 PC". Without it it is 1, and the item has no such line.',
      }),
    vatRate: decimalSchema(3).default('0').meta({
      description: 'Value added tax of the item in percent, such as "20", printed as "20%". Without it it is 0.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitPrice": "5" }' },
);

const daySchema = z.strictObject(
  {
    date: dateSchema.optional().meta({
      description: `The day, as YYYY-MM-DD, printed as "2027.03.09". ${orEmptyCell}`,
    }),
    amount: decimalSchema(12).default('0').meta({
      description: 'Net value of the day, such as "4200". Without it it is 0.',
    }),
  },
  { error: 'Must be a day in curly brackets, such as { "date": "2027-03-09", "amount": "4200" }' },
);

/** What one post office adds to the invoice. */
export const officeSchema = z.strictObject(
  {
    name: textSchema.default('').meta({
      description: `Name of the post office, such as "Sample City 14". ${orEmptyCell}`,
    }),
    periodStart: dateSchema.optional().meta({
      description: `First day of the invoiced period, as YYYY-MM-DD, printed as "2027.03.09". ${orEmptyCell}`,
    }),
    periodEnd: dateSchema.optional().meta({
      description: `Last day of the invoiced period, written and printed like periodStart. ${orEmptyCell}`,
    }),
    days: z
      .array(daySchema, { error: 'Must be a list of days in square brackets' })
      .default([])
      .meta({
        description:
          'The days with something to charge. Each is a row of the second table, and their sum is the net value of the ' +
          'post office in the first one. Without days it is 0, and the second table has no row for the post office.',
      }),
    grossAmount: decimalSchema(12)
      .default('0')
      .meta({
        description:
          'Value with VAT, such as "5040". It is not calculated, because an item does not say which post ' +
          'office it belongs to. In the originals it is equal to reducedGrossAmount or higher by 1, because of rounding. ' +
          'Without it it is 0.',
      }),
    reducedGrossAmount: decimalSchema(12)
      .optional()
      .meta({
        description:
          'The same value after the rounding of the VAT, such as "5039", printed below "Less disc. gross". Use it only for ' +
          'that difference of 1, not for a discount: the net value beside it, below "Less disc. net", always repeats the ' +
          'net value. In the originals these values add up to the total of the invoice. ' +
          'Without it it is grossAmount.',
      }),
  },
  { error: 'Must be a post office in curly brackets, such as { "name": "Sample City 14", "grossAmount": "5040" }' },
);
