import { linkedin0001 } from '@generator/invoice-linkedin-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));
const smallest: SavedInvoice = { template: 'invoice/linkedin/0001', currency: 'JPY' };

it('makes a valid document of a new invoice, without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/linkedin/0001',
    currency: 'USD',
    effectiveDate: '2027-03-09',
    transactionDate: '2027-03-09',
    billingFrequency: 'Monthly',
    items: [],
  });
  expect(linkedin0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ description: 'Premium Plan', unitCost: '12,5', quantity: '4.' }];

  expect(toDocument({ ...start, items, discount: ' 2,5 ', taxRate: '8,25', renewalPrice: '12,50' })).toMatchObject({
    items: [{ description: 'Premium Plan', unitCost: '12.5', quantity: '4' }],
    discount: '2.5',
    taxRate: '8.25',
    renewalPrice: '12.50',
  });
});

it('leaves empty what a saved document leaves out, and has a row to type in', () => {
  expect(fromDocument(smallest)).toStrictEqual({
    ...start,
    currency: 'JPY',
    effectiveDate: '',
    transactionDate: '',
    billingFrequency: '',
  });
});
