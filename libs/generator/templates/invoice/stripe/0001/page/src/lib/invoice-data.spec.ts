import { stripe0001 } from '@generator/invoice-stripe-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));
const settings = { rounding: 'per-line', payOnline: true, footerReference: true };

it('makes a valid document of a new invoice, without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/stripe/0001',
    currency: 'USD',
    settings,
    issueDate: '2027-03-09',
    items: [],
  });
  expect(stripe0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document, and only the lists with rows', () => {
  const document = toDocument({
    ...start,
    issueDate: '',
    sellerTaxIds: [{ name: 'EX VAT', value: '' }],
    items: [{ description: 'Widget', unitCost: '12,5', quantity: '4.' }],
    discount: ' 5 ',
    reverseCharge: true,
  });

  expect(document).toStrictEqual({
    template: 'invoice/stripe/0001',
    currency: 'USD',
    settings,
    sellerTaxIds: [{ name: 'EX VAT', value: '' }],
    items: [{ description: 'Widget', unitCost: '12.5', quantity: '4' }],
    discount: '5',
    reverseCharge: true,
  });
});

it('leaves empty what a saved document leaves out, and completes the settings', () => {
  const smallest: SavedInvoice = { template: 'invoice/stripe/0001', currency: 'JPY', settings: { payOnline: false } };

  expect(fromDocument(smallest)).toStrictEqual({
    ...start,
    currency: 'JPY',
    issueDate: '',
    settings: { ...settings, payOnline: false },
  });
});
