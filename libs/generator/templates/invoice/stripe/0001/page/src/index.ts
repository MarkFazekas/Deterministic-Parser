import { stripe0001 } from '@generator/invoice-stripe-0001-model';

import { labels } from './lib/labels';
import { StripePage } from './lib/stripe-page/stripe-page';

/** What the UI shell needs to offer Invoice / Stripe / 0001. */
export const stripeForm = { page: StripePage, template: stripe0001, labels };
