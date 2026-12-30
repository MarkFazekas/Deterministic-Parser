import { libristo0001 } from '@generator/invoice-libristo-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/libristo/0001',
    currency: 'HUF',
    settings: { kind: 'invoice' },
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(libristo0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers and the currency of the VAT summary in the format of the input document', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', price: '735,5' }];
  const document = toDocument({
    ...start,
    items,
    shipping: '95,',
    discount: '63',
    vatCurrency: ' czk ',
    exchangeRate: '0,07',
  });

  expect(document).toMatchObject({
    items: [{ quantity: '2', price: '735.5' }],
    shipping: '95',
    discount: '63',
    vatCurrency: 'CZK',
    exchangeRate: '0.07',
  });
  expect(libristo0001.inputSchema.safeParse(document).success).toBe(true);
});

it('leaves out of an order what only an invoice can have', () => {
  const invoice = {
    ...start,
    invoiceNumber: '63',
    supplyDate: '2027-03-17',
    vatCurrency: 'CZK',
    exchangeRate: '0.07',
    vatNote: 'Article 63.',
  };
  const order = toDocument({ ...invoice, settings: { kind: 'order' } });

  expect(Object.keys(order)).toStrictEqual(['template', 'currency', 'settings', 'issueDate', 'items']);
  expect(libristo0001.inputSchema.safeParse(order).success).toBe(true);
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/libristo/0001', currency: 'EUR' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'EUR', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
