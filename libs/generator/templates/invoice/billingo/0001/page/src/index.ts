import { billingo0001 } from '@generator/invoice-billingo-0001-model';

import { BillingoPage } from './lib/billingo-page/billingo-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Billingo / 0001. */
export const billingoForm = { page: BillingoPage, template: billingo0001, labels };
