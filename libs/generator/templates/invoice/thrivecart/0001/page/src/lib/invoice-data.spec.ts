import { thrivecart0001 } from '@generator/invoice-thrivecart-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/thrivecart/0001',
    currency: 'USD',
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(thrivecart0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), price: '12,5', laterPrice: ' 5. ' }];

  expect(toDocument({ ...start, items, taxRate: '8,25' })).toMatchObject({
    items: [{ price: '12.5', laterPrice: '5' }],
    taxRate: '8.25',
  });
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/thrivecart/0001', currency: 'JPY' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
