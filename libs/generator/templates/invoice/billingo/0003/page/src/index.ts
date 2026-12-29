import { billingo0003 } from '@generator/invoice-billingo-0003-model';

import { BillingoPage } from './lib/billingo-page/billingo-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Billingo / 0003. */
export const billingo0003Form = { page: BillingoPage, template: billingo0003, labels };
