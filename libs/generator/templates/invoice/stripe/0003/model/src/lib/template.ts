import { makeTemplate } from '@generator/invoice-stripe-model';

import measures from '../measures.css';

/** Invoice / Stripe / 0003, an older design with columns of equal width. */
export const stripe0003 = makeTemplate({
  version: '0003',
  period: 'in 2023',
  measures,
  hasPaymentHistory: false,
  isAmountAsWideAsTotal: false,
});
