import { purchaseConfirmed0001 } from '@generator/invoice-purchase-confirmed-0001-model';
import { expect, it } from 'vitest';

import { createReceipt, fromDocument, toDocument } from './receipt-data';

const start = createReceipt(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new receipt, without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/purchase-confirmed/0001',
    currency: 'USD',
    purchaseDate: '2027-03-09',
  });
  expect(purchaseConfirmed0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const typed = { ...start, price: '12,5', discount: ' 5 ', discountRate: '7,5', taxRate: '20.' };

  expect(toDocument(typed)).toMatchObject({ price: '12.5', discount: '5', discountRate: '7.5', taxRate: '20' });
});

it('leaves empty what a saved document leaves out', () => {
  const saved = { template: 'invoice/purchase-confirmed/0001', currency: 'JPY' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'JPY', purchaseDate: '' });
});
