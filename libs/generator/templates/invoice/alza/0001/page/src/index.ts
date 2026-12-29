import { alza0001 } from '@generator/invoice-alza-0001-model';

import { AlzaPage } from './lib/alza-page/alza-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Alza / 0001. */
export const alzaForm = { page: AlzaPage, template: alza0001, labels };
