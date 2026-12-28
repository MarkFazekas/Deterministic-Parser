import { findDependencyProblems, findDiscountProblems } from './checks';
import { fieldsSchema } from './fields';

/** The input document of this template version. */
export const invoiceInputSchema = fieldsSchema
  .superRefine((input, context) => {
    // Zod gets here even with a wrong number, which cannot be calculated.
    if (context.issues.length > 0) {
      return;
    }
    for (const { path, message } of [...findDependencyProblems(input), ...findDiscountProblems(input)]) {
      context.addIssue({ code: 'custom', path: [...path], message });
    }
  })
  .meta({
    title: 'Invoice / elopage / 0001',
    description:
      'Input document of an invoice in the design of elopage, a platform that sells online courses. Everything that ' +
      'identifies the seller is a field. Amounts with tax, the totals and the tax are calculated, so they are not fields. ' +
      'Money, quantities and percentages are strings, so that they stay exact. Also checked, but not expressed in this ' +
      'JSON Schema: no text contains control characters other than tabs and line breaks, or broken Unicode (half of a ' +
      'surrogate pair), and the fields whose descriptions say so have more rules; those that need another field are ' +
      'checked only once all fields are valid by themselves. Not reported: of a key that is written twice in one object, ' +
      'only the last value counts.',
  });
