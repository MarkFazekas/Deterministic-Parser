import { transactionDetails0003 } from '@generator/invoice-transaction-details-0003-model';
import { expect, it } from 'vitest';

import { createTransaction, fromDocument, toDocument } from './transaction-data';

const start = createTransaction(new Date(2027, 2, 9, 23, 59));

it('starts with a valid document that has the local date', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/transaction-details/0003',
    currency: 'USD',
    settings: { addressHeading: 'bold' },
    transactionDate: '2027-03-09',
    items: [],
  });
  expect(transactionDetails0003.inputSchema.safeParse(document).success).toBe(true);
});

it('writes the numbers in the format of the document', () => {
  const items = [{ productNumber: '20417', description: 'Course', unitCost: '12,5', quantity: '4.' }];

  expect(toDocument({ ...start, items, salesTax: '9,6', shipping: ' 5 ', fee: ' 1.20 ' })).toMatchObject({
    items: [{ productNumber: '20417', description: 'Course', unitCost: '12.5', quantity: '4' }],
    salesTax: '9.6',
    shipping: '5',
    fee: '1.20',
  });
});

it('leaves empty what a saved document leaves out, and has a row to type in', () => {
  expect(fromDocument({ template: 'invoice/transaction-details/0003', currency: 'JPY' })).toStrictEqual({
    ...start,
    currency: 'JPY',
    transactionDate: '',
  });
});
