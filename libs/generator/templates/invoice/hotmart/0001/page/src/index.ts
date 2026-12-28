import { hotmart0001 } from '@generator/invoice-hotmart-0001-model';

import { HotmartPage } from './lib/hotmart-page/hotmart-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Hotmart / 0001. */
export const hotmartForm = { page: HotmartPage, template: hotmart0001, labels };
