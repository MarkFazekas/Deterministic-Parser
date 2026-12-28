import { shiftNetwork0001 } from '@generator/invoice-shift-network-0001-model';

import { labels } from './lib/labels';
import { ShiftNetworkPage } from './lib/shift-network-page/shift-network-page';

/** What the UI shell needs to offer Invoice / Shift Network / 0001. */
export const shiftNetworkForm = { page: ShiftNetworkPage, template: shiftNetwork0001, labels };
