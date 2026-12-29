import { roundedTable0001 } from '@generator/invoice-rounded-table-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, createItem, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/rounded-table/0001',
    currency: 'EUR',
    settings: { invoiceKind: 'invoice' },
    issueDate: '2027-03-09',
    items: [{}],
  });
  expect(roundedTable0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document, and some fields only in a credit invoice', () => {
  const items = [{ ...createItem(), quantity: ' 2. ', unitCost: '12,5', tax: '3,5' }];
  const data = { ...start, items, shipping: '8,', taxRate: '8,25', originalInvoiceNumber: 'BW-270398' };
  const invoice = toDocument(data);

  expect(invoice).toMatchObject({ items: [{ quantity: '2', unitCost: '12.5' }], shipping: '8', taxRate: '8.25' });
  expect(roundedTable0001.inputSchema.safeParse(invoice).success).toBe(true);
  expect(toDocument({ ...data, settings: { invoiceKind: 'credit-invoice' } })).toMatchObject({
    items: [{ quantity: '2', unitCost: '12.5', tax: '3.5' }],
    originalInvoiceNumber: 'BW-270398',
  });
});

it('leaves empty what a saved document leaves out, and keeps an empty item, because it is printed', () => {
  const saved = { template: 'invoice/rounded-table/0001', currency: 'JPY' } as const;

  expect(fromDocument(saved)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '', items: [] });
  expect(fromDocument({ ...saved, items: [{}] }).items).toStrictEqual([createItem()]);
});
