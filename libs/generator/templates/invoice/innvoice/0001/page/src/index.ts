import { innvoice0001 } from '@generator/invoice-innvoice-0001-model';

import { InnvoicePage } from './lib/innvoice-page/innvoice-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Innvoice / 0001. */
export const innvoiceForm = { page: InnvoicePage, template: innvoice0001, labels };
