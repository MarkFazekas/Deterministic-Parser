import { stripe0003 } from '@generator/invoice-stripe-0003-model';
import { labels } from '@generator/invoice-stripe-page';

import { StripePage } from './lib/stripe-page';

/** What the UI shell needs to offer Invoice / Stripe / 0003. */
export const stripe0003Form = { page: StripePage, template: stripe0003, labels };
