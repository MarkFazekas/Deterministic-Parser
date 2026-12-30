import { netfone0001 } from '@generator/invoice-netfone-0001-model';

import { labels } from './lib/labels';
import { NetfonePage } from './lib/netfone-page/netfone-page';

/** What the UI shell needs to offer Invoice / Netfone / 0001. */
export const netfoneForm = { page: NetfonePage, template: netfone0001, labels };
