import * as z from 'zod';

/** The language of everything that the template prints by itself. The original has a third one, which is left out. */
const languageSchema = z.enum(['en', 'de'], { error: 'Must be "en" or "de"' });

/** 27. December 2026 or 27.12.2026. The date of the invoice is always printed in the first format. */
const dateFormatSchema = z.enum(['D. MMMM YYYY', 'DD.MM.YYYY'], {
  error: 'Must be "D. MMMM YYYY" or "DD.MM.YYYY"',
});

/** The settings of this template version. */
export const settingsSchema = z.strictObject(
  {
    language: languageSchema.default('en').meta({
      description:
        'Language of the labels, the fixed sentences and the names of months: "en" for English or "de" for German. ' +
        'Numbers are printed in the same way in both, such as 1.234,50.',
    }),
    dateFormat: dateFormatSchema.default('D. MMMM YYYY').meta({
      description:
        'How the performance period of an item and the date of the payment are printed: "D. MMMM YYYY" as ' +
        '27. December 2026, like the newest English originals, or "DD.MM.YYYY" as 27.12.2026, like the German ones. The ' +
        'date of the invoice is always printed as 27. December 2026.',
    }),
    footer: z
      .boolean({ error: 'Must be true or false, without quotes' })
      .default(true)
      .meta({
        description:
          'Whether the request to pay and the page number are printed at the bottom of every page, as in the newest ' +
          'originals. "Click here to pay" looks like a link there, but the PDF does not open an address.',
      }),
  },
  { error: 'Must be settings in curly brackets, such as { "language": "de" }' },
);

/** The language of the labels. */
export type Language = z.output<typeof languageSchema>;

/** How the dates of a performance and of the payment are printed. */
export type DateFormat = z.output<typeof dateFormatSchema>;

/** The settings of a new invoice. */
export const defaultSettings = settingsSchema.parse({});
