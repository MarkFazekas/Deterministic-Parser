import { teachable0001 } from '@generator/invoice-teachable-0001-model';

import { labels } from './lib/labels';
import { TeachablePage } from './lib/teachable-page/teachable-page';

/** What the UI shell needs to offer Invoice / Teachable / 0001. */
export const teachableForm = { page: TeachablePage, template: teachable0001, labels };
