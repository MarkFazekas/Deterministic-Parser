import * as z from 'zod';

const designSchema = z.enum(['newest', 'earlier'], { error: 'Must be "newest" or "earlier"' });

/** The settings of this template version; one that is left out starts as in most originals. */
export const settingsSchema = z.strictObject(
  {
    design: designSchema.default('newest').meta({
      description:
        'State of the design. "newest" prints "Shipping address" in bold with a dotted line below. "earlier" is how ' +
        'the page looked until 2023: the same, but with that heading in regular letters close to the address. The ' +
        'heading of the trackingNote is always bold.',
    }),
  },
  { error: 'Must be settings in curly brackets, such as { "design": "earlier" }' },
);

/** The state of the design. */
export type Design = z.output<typeof designSchema>;

/** The settings of a new document. */
export const defaultSettings = settingsSchema.parse({});
