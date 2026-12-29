import { transactionDetails0003 } from '@generator/invoice-transaction-details-0003-model';

import { labels } from './lib/labels';
import { TransactionDetailsPage } from './lib/transaction-details-page/transaction-details-page';

/** What the UI shell needs to offer Invoice / Transaction Details / 0003. */
export const transactionDetails0003Form = { page: TransactionDetailsPage, template: transactionDetails0003, labels };
