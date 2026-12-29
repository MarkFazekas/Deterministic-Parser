import { dateSchema, decimalSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

/** A price that is negative where something is taken back. */
const signedPriceSchema = z
  .string({ error: 'Must be a decimal number in quotes, such as "1249.50"' })
  .regex(/^-?(?:0|[1-9]\d*)(?:\.\d+)?$/, {
    error: 'Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
    abort: true,
  })
  .regex(/^-?\d{1,9}(?:\.\d{1,6})?$/, { error: 'Must have at most 9 digits before the point and 6 after it' });

/** One thing that is sold. */
export const itemSchema = z.strictObject(
  {
    code: textSchema.default('').meta({
      description:
        'Code of the product, such as "BT204". A long one goes on in the next line of its narrow column. Without it ' +
        'the cell is empty.',
    }),
    description: textSchema.default('').meta({
      description: 'What is sold, such as "Birdhouse, larch". Without it the cell is empty.',
    }),
    quantity: decimalSchema(6)
      .refine((quantity) => !/^[0.]+$/.test(quantity), { error: 'Must be more than 0' })
      .default('1')
      .meta({
        description:
          'How many are sold, such as "2". It has no minus, also not in a credit note, where the price is negative. ' +
          `Without it the quantity is 1. Also checked, but not expressed in this JSON Schema: it is more than 0.`,
      }),
    unitPrice: signedPriceSchema.default('0').meta({
      description:
        'Price of one unit including VAT, such as "8640", or "-450" for a discount or in a credit note. The row prints ' +
        'this price times the quantity in the column "Price", and before it the net price of one unit, the net amount ' +
        'and the VAT, which are calculated from it. Without it the price is 0. Also checked, but not expressed in this JSON ' +
        'Schema: the prices of a credit note do not add up to more than 0.',
    }),
    vatRate: decimalSchema(3)
      .default('0')
      .meta({
        description:
          'Value added tax that the price includes, in percent, such as "20", printed without the percent sign. Without ' +
          'it the rate is 0.',
      }),
    warranty: textSchema.default('').meta({
      description: 'Months of warranty, such as "18", printed in the column "Warr. (m)". Without it the cell is empty.',
    }),
  },
  { error: 'Must be an item in curly brackets, such as { "description": "Widget", "unitPrice": "5" }' },
);

/** The code with which the data on one product can be erased. */
export const erasureCodeSchema = z.strictObject(
  {
    product: textSchema.default('').meta({
      description:
        'Code of the product, such as "BT204", printed in bold as "For BT204:". Without it only the code is printed.',
    }),
    code: textSchema.default('').meta({
      description: 'Code with which the customer can have the data on the product erased, such as "SAMPLE-ERASE-014".',
    }),
  },
  { error: 'Must be a code in curly brackets, such as { "product": "BT204", "code": "SAMPLE-014" }' },
);

/** One service that can still be bought. */
export const offerSchema = z.strictObject(
  {
    product: textSchema.default('').meta({
      description:
        'Product that the service is for, such as "Birdhouse, larch:", printed in a line of its own above the service. ' +
        'Leave it out for the next services of the same product.',
    }),
    service: textSchema.default('').meta({
      description: 'Service that can still be bought, such as "yearly cleaning", printed after a dash.',
    }),
    price: decimalSchema(9)
      .optional()
      .meta({
        description:
          'Price of the service, such as "12480", printed without a space between the thousands and without the ' +
          'currency, as in "12480,00". Without it no price is printed.',
      }),
    availableUntil: dateSchema.optional().meta({
      description:
        'Last day on which the service can be bought, as YYYY-MM-DD. "2027-03-09" is printed as "2027.03.09". Without ' +
        'it no date is printed.',
    }),
  },
  { error: 'Must be an offer in curly brackets, such as { "service": "yearly cleaning", "price": "5" }' },
);
