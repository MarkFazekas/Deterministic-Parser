import * as z from 'zod';

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    showTotal: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(true)
      .meta({
        description:
          'Whether the line "Total (USD)" is printed above "Amount Paid (USD)". Both have the same amount. The newest ' +
          'original has the line, one a month older does not.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "showTotal": false }' },
);

/** The settings of a new receipt. */
export const defaultSettings = settingsSchema.parse({});
