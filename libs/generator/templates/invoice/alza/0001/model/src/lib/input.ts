import { fieldsSchema } from './fields';
import { findProblems } from './problems';

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong field.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of findProblems(input)) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / Alza / 0001',
    description:
      'Input document of the invoice or credit note that a large web shop sends for its goods, as of 2026, printed on A4 ' +
      'with English labels. Everything that identifies the shop is a field. Prices include value added tax: the net ' +
      'amount of a row is rounded half away from zero to the decimals of the currency, and the tax is the rest. Numbers ' +
      'are strings, so that they stay exact. Also checked, but not expressed in this JSON Schema: no text contains ' +
      'control characters other than tabs and line breaks, or broken Unicode (half of a surrogate pair), and the fields ' +
      'whose descriptions say so have rules that need more than one field. Those are checked only once all fields are ' +
      'valid by themselves. Not reported: of a key that is written twice in one object, only the last value counts.',
  });
