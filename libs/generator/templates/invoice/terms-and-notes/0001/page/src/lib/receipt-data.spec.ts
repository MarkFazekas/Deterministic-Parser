import { termsAndNotes0001 } from '@generator/invoice-terms-and-notes-0001-model';
import { expect, it } from 'vitest';

import { createReceipt, fromDocument, type SavedReceipt, toDocument } from './receipt-data';

const start = createReceipt(new Date(2027, 2, 9, 23, 59));
const smallest: SavedReceipt = { template: 'invoice/terms-and-notes/0001', currency: 'JPY' };

it('makes a valid document of a new receipt, without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/terms-and-notes/0001',
    currency: 'USD',
    settings: { showTotal: true },
    paidDate: '2027-03-09',
    items: [],
  });
  expect(termsAndNotes0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ description: 'Pottery', unitCost: '12,5', quantity: '4.' }];

  expect(toDocument({ ...start, items, discount: ' 2,5 ' })).toMatchObject({
    items: [{ description: 'Pottery', unitCost: '12.5', quantity: '4' }],
    discount: '2.5',
  });
});

it('leaves empty what a saved document leaves out, and has a row to type in', () => {
  expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', paidDate: '' });
});

it('keeps the setting of a saved document', () => {
  expect(fromDocument({ ...smallest, settings: { showTotal: false } }).settings).toStrictEqual({ showTotal: false });
});
