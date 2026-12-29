import { billzone0001 } from '@generator/invoice-billzone-0001-model';

import { BillzonePage } from './lib/billzone-page/billzone-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Billzone / 0001. */
export const billzoneForm = { page: BillzonePage, template: billzone0001, labels };
