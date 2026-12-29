import * as z from 'zod';

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    resoldServices: z
      .boolean({ error: 'Must be true or false' })
      .default(true)
      .meta({
        description:
          'Whether the invoice has services that the seller buys from others and passes on. true, the default, prints ' +
          '"*Contains intermediated services" below the amount to pay, as every original does; false leaves it out.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "resoldServices": false }' },
);

/** The settings of a document. */
export type Settings = z.output<typeof settingsSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
