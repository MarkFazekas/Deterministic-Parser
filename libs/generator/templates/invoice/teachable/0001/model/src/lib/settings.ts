import * as z from 'zod';

/** What the number of the purchase is called. */
const numberLabelSchema = z.enum(['Order Number', 'Invoice Number'], {
  error: 'Must be "Order Number" or "Invoice Number"',
});

/** The settings of this template version; one that is left out starts as in the newest original. */
export const settingsSchema = z.strictObject(
  {
    numberLabel: numberLabelSchema.default('Order Number').meta({
      description:
        'Label printed before orderNumber. Teachable wrote "Invoice Number" from 2024 to the spring of 2025 and "Order ' +
        'Number" before and after.',
    }),
    schoolNameOnTop: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(true)
      .meta({
        description:
          'Whether the name of the school is printed above the title. If false, the title comes first. A logo is ' +
          'printed in either case.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "schoolNameOnTop": false }' },
);

/** What the number of the purchase is called. */
export type NumberLabel = z.output<typeof numberLabelSchema>;

/** The labels to choose from. */
export const numberLabels: readonly NumberLabel[] = numberLabelSchema.options;

/** The settings of a new receipt. */
export const defaultSettings = settingsSchema.parse({});
