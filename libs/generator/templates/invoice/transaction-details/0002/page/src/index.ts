import { transactionDetails0002 } from '@generator/invoice-transaction-details-0002-model';

import { labels } from './lib/labels';
import { TransactionDetailsPage } from './lib/transaction-details-page/transaction-details-page';

/** What the UI shell needs to offer Invoice / Transaction Details / 0002. */
export const transactionDetails0002Form = { page: TransactionDetailsPage, template: transactionDetails0002, labels };
