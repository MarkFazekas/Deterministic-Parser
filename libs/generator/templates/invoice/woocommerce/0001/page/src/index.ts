import { woocommerce0001 } from '@generator/invoice-woocommerce-0001-model';

import { labels } from './lib/labels';
import { WoocommercePage } from './lib/woocommerce-page/woocommerce-page';

/** What the UI shell needs to offer Invoice / WooCommerce / 0001. */
export const woocommerceForm = { page: WoocommercePage, template: woocommerce0001, labels };
