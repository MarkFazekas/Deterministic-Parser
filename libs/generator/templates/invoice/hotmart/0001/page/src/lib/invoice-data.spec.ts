import { hotmart0001 } from '@generator/invoice-hotmart-0001-model';
import { describe, expect, it } from 'vitest';

import { createInvoice, fromDocument, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 14, 23, 59));

it('starts with a valid document with the local date and the settings of the original', () => {
  const document = toDocument(start);

  expect(document).toStrictEqual({
    template: 'invoice/hotmart/0001',
    currency: 'EUR',
    settings: { rounding: 'per-line', dateFormat: 'DD/MM/YYYY' },
    issueDate: '2027-03-14',
    items: [],
  });
  expect(hotmart0001.inputSchema.safeParse(document).success).toBe(true);
});

it('writes the numbers in the format of the input document', () => {
  const items = [{ description: 'Course', unitCost: '12,5', quantity: '4.' }];

  expect(toDocument({ ...start, items, taxRate: '8,25', installmentFee: ' 2,5 ' })).toMatchObject({
    items: [{ description: 'Course', unitCost: '12.5', quantity: '4' }],
    taxRate: '8.25',
    installmentFee: '2.5',
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/hotmart/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '' });
  });

  it('completes the settings', () => {
    expect(fromDocument({ ...smallest, settings: { rounding: 'at-end' } }).settings).toStrictEqual({
      rounding: 'at-end',
      dateFormat: 'DD/MM/YYYY',
    });
  });
});
