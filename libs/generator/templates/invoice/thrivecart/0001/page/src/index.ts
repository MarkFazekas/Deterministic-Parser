import { thrivecart0001 } from '@generator/invoice-thrivecart-0001-model';

import { labels } from './lib/labels';
import { ThrivecartPage } from './lib/thrivecart-page/thrivecart-page';

/** What the UI shell needs to offer Invoice / ThriveCart / 0001. */
export const thrivecartForm = { page: ThrivecartPage, template: thrivecart0001, labels };
