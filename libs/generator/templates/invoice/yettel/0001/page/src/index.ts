import { yettel0001 } from '@generator/invoice-yettel-0001-model';

import { labels } from './lib/labels';
import { YettelPage } from './lib/yettel-page/yettel-page';

/** What the UI shell needs to offer Invoice / Yettel / 0001. */
export const yettelForm = { page: YettelPage, template: yettel0001, labels };
