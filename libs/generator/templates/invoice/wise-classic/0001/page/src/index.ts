import { wiseClassic0001 } from '@generator/invoice-wise-classic-0001-model';

import { labels } from './lib/labels';
import { WiseClassicPage } from './lib/wise-classic-page/wise-classic-page';

/** What the UI shell needs to offer Invoice / Wise Classic / 0001. */
export const wiseClassicForm = { page: WiseClassicPage, template: wiseClassic0001, labels };
