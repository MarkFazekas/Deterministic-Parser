import { libristo0001 } from '@generator/invoice-libristo-0001-model';

import { labels } from './lib/labels';
import { LibristoPage } from './lib/libristo-page/libristo-page';

/** What the UI shell needs to offer Invoice / Libristo / 0001. */
export const libristoForm = { page: LibristoPage, template: libristo0001, labels };
