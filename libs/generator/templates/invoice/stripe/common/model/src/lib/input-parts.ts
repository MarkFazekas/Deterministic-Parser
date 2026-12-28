import { decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

/** A price, which is negative for a credit. */
const priceSchema = z
  .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
  .regex(/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/, {
    error: 'Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
    abort: true,
  })
  .regex(/^-?\d{1,12}(?:\.\d{1,6})?$/, { error: 'Must have at most 12 digits before the point and 6 after it' });

/** One line of the table. */
export const itemSchema = z.strictObject(
  {
    description: textSchema.default('').meta({
      description:
        'What is sold, such as "Team plan\\nMar 9–Apr 9, 2027". The original prints the period of a subscription ' +
        'in a line of its own, so write it after a line break (\\n). Without a description the cell stays empty.',
    }),
    unitCost: priceSchema.default('0').meta({
      description:
        'Price of one unit in the currency of the invoice, such as "12.50", or "-12.50" for a credit. It may have more ' +
        'decimals than the currency. Like the original, a credit prints only its amount and no unit price. Without it ' +
        'the price is 0, which is printed.',
    }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1" or "7.5". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);

/** Text beside its name. The name keeps to its column, whose width follows the longest one. */
export function entrySchema(
  nameHelp: string,
  valueHelp: string,
): z.ZodObject<{ name: z.ZodString; value: z.ZodString }> {
  return z.strictObject(
    {
      name: textSchema.meta({ description: nameHelp }),
      value: textSchema.meta({ description: valueHelp }),
    },
    { error: 'Must be a name and a value in curly brackets, such as { "name": "VAT", "value": "XX00000000" }' },
  );
}

/** The tax numbers of one party. */
export const taxIdsSchema = z
  .array(entrySchema('Kind of the number, such as "VAT".', 'The number, such as "XX00000000".'), {
    error: 'Must be a list of tax numbers in square brackets',
  })
  .default([]);
