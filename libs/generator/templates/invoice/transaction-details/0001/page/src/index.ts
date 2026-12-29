import { transactionDetails0001 } from '@generator/invoice-transaction-details-0001-model';

import { labels } from './lib/labels';
import { TransactionDetailsPage } from './lib/transaction-details-page/transaction-details-page';

/** What the UI shell needs to offer Invoice / Transaction Details / 0001. */
export const transactionDetailsForm = { page: TransactionDetailsPage, template: transactionDetails0001, labels };
