import { woocommerce0001 } from '@generator/invoice-woocommerce-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/woocommerce/0001',
    currency: 'USD',
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(woocommerce0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', price: '12,5' }];

  expect(toDocument({ ...start, items })).toMatchObject({ items: [{ quantity: '2', price: '12.5' }] });
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/woocommerce/0001', currency: 'JPY' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
