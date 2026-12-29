import { billsoft0001 } from '@generator/invoice-billsoft-0001-model';

import { BillsoftPage } from './lib/billsoft-page/billsoft-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Billsoft / 0001. */
export const billsoftForm = { page: BillsoftPage, template: billsoft0001, labels };
