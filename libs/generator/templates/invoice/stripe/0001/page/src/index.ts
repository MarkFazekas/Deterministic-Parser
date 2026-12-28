import { stripe0001 } from '@generator/invoice-stripe-0001-model';
import { labels } from '@generator/invoice-stripe-page';

import { StripePage } from './lib/stripe-page';

/** What the UI shell needs to offer Invoice / Stripe / 0001. */
export const stripe0001Form = { page: StripePage, template: stripe0001, labels };
