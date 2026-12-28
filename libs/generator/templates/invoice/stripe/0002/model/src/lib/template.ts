import { makeTemplate } from '@generator/invoice-stripe-model';

import measures from '../measures.css';

/** Invoice / Stripe / 0002, an older design with wide rows in the totals. */
export const stripe0002 = makeTemplate({
  version: '0002',
  period: 'until January 2025',
  measures,
  isAmountAsWideAsTotal: true,
});
