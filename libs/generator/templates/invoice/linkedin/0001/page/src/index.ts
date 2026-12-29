import { linkedin0001 } from '@generator/invoice-linkedin-0001-model';

import { labels } from './lib/labels';
import { LinkedinPage } from './lib/linkedin-page/linkedin-page';

/** What the UI shell needs to offer Invoice / LinkedIn / 0001. */
export const linkedinForm = { page: LinkedinPage, template: linkedin0001, labels };
