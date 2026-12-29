import { decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

/** A rule of most amounts that JSON Schema cannot express, for the descriptions. */
export const decimalsRule =
  'Also checked, but not expressed in this JSON Schema: it has no more decimals than the currency.';

/** An amount of the payment, which is 0 when it is left out. */
export const amountSchema = decimalSchema(12).default('0');

/** Something that was bought. */
export const itemSchema = z.strictObject(
  {
    productNumber: textSchema.default('').meta({
      description:
        'Number of the item in the shop, such as "20417", printed after "Item #". Without it a hyphen is printed.',
    }),
    description: textSchema.default('').meta({
      description:
        'Name of what was bought, such as "Watercolour Basics". Line breaks (\\n) are kept. Without it the cell stays ' +
        'empty.',
    }),
    unitCost: amountSchema.meta({
      description:
        'Price of one unit in the currency of the document, such as "49.50". It may have more decimals than the ' +
        'currency; it is printed rounded, but multiplied exactly. Without it the price is 0, which is printed.',
    }),
    quantity: decimalSchema(9).default('0').meta({
      description: 'Number of units, such as "1". Without it the quantity is 0, which is printed.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }' },
);
