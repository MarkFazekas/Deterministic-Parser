import { billingo0002 } from '@generator/invoice-billingo-0002-model';

import { BillingoPage } from './lib/billingo-page/billingo-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Billingo / 0002. */
export const billingo0002Form = { page: BillingoPage, template: billingo0002, labels };
