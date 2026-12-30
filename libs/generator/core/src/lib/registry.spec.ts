import { expect, it } from 'vitest';

import { listTemplates } from '../index';

it('lists every template version', () => {
  expect(listTemplates()).toStrictEqual([
    { documentType: 'invoice', name: 'alza', version: '0001' },
    { documentType: 'invoice', name: 'billingo', version: '0001' },
    { documentType: 'invoice', name: 'billingo', version: '0002' },
    { documentType: 'invoice', name: 'billingo', version: '0003' },
    { documentType: 'invoice', name: 'billsoft', version: '0001' },
    { documentType: 'invoice', name: 'billzone', version: '0001' },
    { documentType: 'invoice', name: 'dhl-duty', version: '0001' },
    { documentType: 'invoice', name: 'digistore24', version: '0001' },
    { documentType: 'invoice', name: 'elopage', version: '0001' },
    { documentType: 'invoice', name: 'exotic-india', version: '0001' },
    { documentType: 'invoice', name: 'hotmart', version: '0001' },
    { documentType: 'invoice', name: 'innvoice', version: '0001' },
    { documentType: 'invoice', name: 'libristo', version: '0001' },
    { documentType: 'invoice', name: 'linkedin', version: '0001' },
    { documentType: 'invoice', name: 'nav-online', version: '0001' },
    { documentType: 'invoice', name: 'netfone', version: '0001' },
    { documentType: 'invoice', name: 'postal-services', version: '0001' },
    { documentType: 'invoice', name: 'purchase-confirmed', version: '0001' },
    { documentType: 'invoice', name: 'rounded-table', version: '0001' },
    { documentType: 'invoice', name: 'shift-network', version: '0001' },
    { documentType: 'invoice', name: 'stripe', version: '0001' },
    { documentType: 'invoice', name: 'stripe', version: '0002' },
    { documentType: 'invoice', name: 'stripe', version: '0003' },
    { documentType: 'invoice', name: 'szamlazz-hu', version: '0001' },
    { documentType: 'invoice', name: 'teachable', version: '0001' },
    { documentType: 'invoice', name: 'tensoft', version: '0001' },
    { documentType: 'invoice', name: 'terms-and-notes', version: '0001' },
    { documentType: 'invoice', name: 'thrivecart', version: '0001' },
    { documentType: 'invoice', name: 'transaction-details', version: '0001' },
    { documentType: 'invoice', name: 'transaction-details', version: '0002' },
    { documentType: 'invoice', name: 'transaction-details', version: '0003' },
    { documentType: 'invoice', name: 'wise-classic', version: '0001' },
    { documentType: 'invoice', name: 'wise-web', version: '0001' },
    { documentType: 'invoice', name: 'woocommerce', version: '0001' },
    { documentType: 'invoice', name: 'yettel', version: '0001' },
    { documentType: 'transaction-statement', name: 'card-payment', version: '0001' },
  ]);
});
