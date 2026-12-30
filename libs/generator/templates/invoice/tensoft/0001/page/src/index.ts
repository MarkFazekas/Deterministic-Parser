import { tensoft0001 } from '@generator/invoice-tensoft-0001-model';

import { labels } from './lib/labels';
import { TensoftPage } from './lib/tensoft-page/tensoft-page';

/** What the UI shell needs to offer Invoice / Tensoft / 0001. */
export const tensoftForm = { page: TensoftPage, template: tensoft0001, labels };
