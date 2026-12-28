import { cardPayment0001 } from '@generator/transaction-statement-card-payment-0001-model';

import { CardPaymentPage } from './lib/card-payment-page/card-payment-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Transaction Statement / Card Payment / 0001. */
export const cardPaymentForm = { page: CardPaymentPage, template: cardPayment0001, labels };
