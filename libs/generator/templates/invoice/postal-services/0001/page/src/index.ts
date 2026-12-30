import { postalServices0001 } from '@generator/invoice-postal-services-0001-model';

import { labels } from './lib/labels';
import { PostalServicesPage } from './lib/postal-services-page/postal-services-page';

/** What the UI shell needs to offer Invoice / Postal Services / 0001. */
export const postalServicesForm = { page: PostalServicesPage, template: postalServices0001, labels };
