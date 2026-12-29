import * as z from 'zod';

const addressHeadingSchema = z.enum(['bold', 'plain'], { error: 'Must be "bold" or "plain"' });

/** The settings of this template version; one that is left out starts as in most originals. */
export const settingsSchema = z.strictObject(
  {
    addressHeading: addressHeadingSchema.default('bold').meta({
      description:
        'How "Shipping address" is printed. "bold" prints it in bold with a dotted line below, as in the newer ' +
        'originals. "plain" prints it in regular letters close to the address, as in the oldest one, which has no ' +
        'trackingNote. The heading of the trackingNote is always bold.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "addressHeading": "plain" }' },
);

/** How the heading of the address is printed. */
export type AddressHeading = z.output<typeof addressHeadingSchema>;

/** The ways to choose from. */
export const addressHeadings: readonly AddressHeading[] = addressHeadingSchema.options;

/** The settings of a new document. */
export const defaultSettings = settingsSchema.parse({});
