import { billingo0002 } from '@generator/invoice-billingo-0002-model';
import { createItem } from '@generator/invoice-billingo-page';
import { expect, it } from 'vitest';

import { createInvoice, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2028, 1, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/billingo/0002',
    currency: 'HUF',
    settings: { kind: 'invoice', electronic: false, paid: false, rounding: 'whole', design: 'newest' },
    issueDate: '2028-02-09',
    items: [{}],
  });
  expect(billingo0002.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' -2. ', unitCost: '428,5', vatRate: '20,' }];
  const document = toDocument({ ...start, items });

  expect(document.items).toStrictEqual([{ quantity: '-2', unitCost: '428.5', vatRate: '20' }]);
  expect(billingo0002.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/billingo/0002', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
