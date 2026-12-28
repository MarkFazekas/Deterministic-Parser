import { elopage0001 } from '@generator/invoice-elopage-0001-model';

import { ElopagePage } from './lib/elopage-page/elopage-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / elopage / 0001. */
export const elopageForm = { page: ElopagePage, template: elopage0001, labels };
