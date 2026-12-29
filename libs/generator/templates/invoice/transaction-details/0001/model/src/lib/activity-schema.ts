import { amountSchema, decimalsRule } from '@generator/invoice-transaction-details-model';
import { dateSchema, textSchema } from '@generator/shared/model';
import * as z from 'zod';

/** A step of the payment. */
export const activitySchema = z.strictObject(
  {
    date: dateSchema.optional().meta({
      description:
        'Day of the step, as YYYY-MM-DD, such as "2027-03-09", printed as "09 Mar 2027". Without it the cell stays empty.',
    }),
    type: textSchema.default('').meta({
      description: 'What happened, such as "Authorization to Brightwater Art School". Without it the cell stays empty.',
    }),
    details: textSchema.default('').meta({
      description: 'More about the step. The original leaves it empty. Without it the cell stays empty.',
    }),
    grossAmount: amountSchema.meta({
      description:
        `Amount of the step, such as "120.50", printed as money that was paid, with a minus. ${decimalsRule} Without ` +
        'it the amount is 0, which is printed.',
    }),
    feeAmount: amountSchema.meta({
      description:
        'Fee of the step, such as "1.20", printed with a minus unless it is 0. The net amount is the gross amount ' +
        `plus the fee. ${decimalsRule} Without it the fee is 0, which is printed.`,
    }),
  },
  { error: 'Must be a step in curly brackets, such as { "type": "Authorization", "grossAmount": "5" }' },
);
