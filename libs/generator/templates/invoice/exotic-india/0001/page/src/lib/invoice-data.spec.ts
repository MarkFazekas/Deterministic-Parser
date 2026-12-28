import { exoticIndia0001 } from '@generator/invoice-exotic-india-0001-model';
import { expect, it } from 'vitest';

import { createInvoice, fromDocument, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

it('makes a valid document of a new invoice, with the local date and without its empty fields', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/exotic-india/0001',
    currency: 'USD',
    issueDate: '2027-03-09',
    items: [],
  });
  expect(exoticIndia0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes numbers in the format of the input document', () => {
  const items = [{ description: 'Teapot', unitCost: '12,5', quantity: '4.' }];

  expect(toDocument({ ...start, items, discount: ' 5 ' })).toMatchObject({
    items: [{ description: 'Teapot', unitCost: '12.5', quantity: '4' }],
    discount: '5',
  });
});

it('leaves empty what a saved document leaves out, and has a row to type in', () => {
  expect(fromDocument({ template: 'invoice/exotic-india/0001', currency: 'JPY' })).toStrictEqual({
    ...start,
    currency: 'JPY',
    issueDate: '',
  });
});
