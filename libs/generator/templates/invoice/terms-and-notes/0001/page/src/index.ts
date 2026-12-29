import { termsAndNotes0001 } from '@generator/invoice-terms-and-notes-0001-model';

import { labels } from './lib/labels';
import { TermsAndNotesPage } from './lib/terms-and-notes-page/terms-and-notes-page';

/** What the UI shell needs to offer Invoice / Terms and Notes / 0001. */
export const termsAndNotesForm = { page: TermsAndNotesPage, template: termsAndNotes0001, labels };
