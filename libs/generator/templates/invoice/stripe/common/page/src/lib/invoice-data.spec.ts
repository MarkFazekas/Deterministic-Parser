import { expect, it } from 'vitest';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));
const settings = {
  kind: 'invoice',
  rounding: 'per-line',
  payOnline: true,
  footerReference: true,
  pricesExcludeTax: false,
  reverseChargeNote: 'items',
  bankInstructions: 'bank-transfer',
};
const templateId = { documentType: 'invoice', name: 'stripe', version: '0001' };

it('makes a document of a new invoice, without its empty fields', () => {
  const document = toDocument(templateId, start);

  expect(document).toStrictEqual({
    template: 'invoice/stripe/0001',
    currency: 'USD',
    settings,
    issueDate: '2027-03-09',
    items: [],
  });
});

it('writes numbers in the format of the input document, and only the lists with rows', () => {
  const document = toDocument(templateId, {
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
