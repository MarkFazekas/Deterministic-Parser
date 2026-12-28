import { digistore240001 } from '@generator/invoice-digistore24-0001-model';

import { Digistore24Page } from './lib/digistore24-page/digistore24-page';
import { labels } from './lib/labels';

/** What the UI shell needs to offer Invoice / Digistore24 / 0001. */
export const digistore24Form = { page: Digistore24Page, template: digistore240001, labels };
