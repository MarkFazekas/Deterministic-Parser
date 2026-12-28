import { makeTemplate } from '@generator/invoice-stripe-model';

import measures from '../measures.css';

/** Invoice / Stripe / 0001, the design of today. */
export const stripe0001 = makeTemplate({
  version: '0001',
  period: 'from March 2025 on, as of December 2026',
  measures,
  hasPaymentHistory: true,
  isAmountAsWideAsTotal: false,
});
