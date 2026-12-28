import { purchaseConfirmed0001 } from '@generator/invoice-purchase-confirmed-0001-model';

import { labels } from './lib/labels';
import { PurchaseConfirmedPage } from './lib/purchase-confirmed-page/purchase-confirmed-page';

/** What the UI shell needs to offer Invoice / Purchase Confirmed / 0001. */
export const purchaseConfirmedForm = { page: PurchaseConfirmedPage, template: purchaseConfirmed0001, labels };
