import { roundedTable0001 } from '@generator/invoice-rounded-table-0001-model';

import { labels } from './lib/labels';
import { RoundedTablePage } from './lib/rounded-table-page/rounded-table-page';

/** What the UI shell needs to offer Invoice / Rounded Table / 0001. */
export const roundedTableForm = { page: RoundedTablePage, template: roundedTable0001, labels };
