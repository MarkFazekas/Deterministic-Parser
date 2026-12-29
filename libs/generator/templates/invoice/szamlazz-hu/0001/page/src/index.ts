import { szamlazzHu0001 } from '@generator/invoice-szamlazz-hu-0001-model';

import { labels } from './lib/labels';
import { SzamlazzHuPage } from './lib/szamlazz-hu-page/szamlazz-hu-page';

/** What the UI shell needs to offer Invoice / Szamlazz Hu / 0001. */
export const szamlazzHuForm = { page: SzamlazzHuPage, template: szamlazzHu0001, labels };
