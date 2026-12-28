import { stripe0002 } from '@generator/invoice-stripe-0002-model';
import { labels } from '@generator/invoice-stripe-page';

import { StripePage } from './lib/stripe-page';

/** What the UI shell needs to offer Invoice / Stripe / 0002. */
export const stripe0002Form = { page: StripePage, template: stripe0002, labels };
