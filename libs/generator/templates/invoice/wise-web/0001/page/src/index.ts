import { wiseWeb0001 } from '@generator/invoice-wise-web-0001-model';

import { labels } from './lib/labels';
import { WiseWebPage } from './lib/wise-web-page/wise-web-page';

/** What the UI shell needs to offer Invoice / Wise Web / 0001. */
export const wiseWebForm = { page: WiseWebPage, template: wiseWeb0001, labels };
