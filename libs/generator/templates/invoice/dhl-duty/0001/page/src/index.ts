import { dhlDuty0001 } from '@generator/invoice-dhl-duty-0001-model';

import { DhlDutyPage } from './lib/dhl-duty-page/dhl-duty-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Dhl Duty / 0001. */
export const dhlDutyForm = { page: DhlDutyPage, template: dhlDuty0001, labels };
