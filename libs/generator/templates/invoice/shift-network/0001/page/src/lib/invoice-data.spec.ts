import { shiftNetwork0001 } from '@generator/invoice-shift-network-0001-model';
import { describe, expect, it } from 'vitest';

import { createInvoice, fromDocument, type InvoiceData, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 9, 23, 59));

describe('a new invoice', () => {
  it('makes a valid document with the local date and the settings of the original', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/shift-network/0001',
      currency: 'USD',
      settings: { rounding: 'per-line' },
      issueDate: '2027-03-09',
      items: [],
    });
    expect(shiftNetwork0001.inputSchema.safeParse(document).success).toBe(true);
  });
});

describe('the document of a filled form', () => {
  it('has the numbers in its own format, and every payment without its empty fields', () => {
    const data: InvoiceData = {
      ...start,
      items: [{ productNumber: 'PAINT01', description: 'Course', unitCost: '12,5', quantity: '4.' }],
      payments: [
        { date: '2027-03-09', method: 'Cash', amount: ' 7,5 ' },
        { date: '', method: '', amount: '' },
      ],
    };

    expect(toDocument(data)).toMatchObject({
      items: [{ productNumber: 'PAINT01', description: 'Course', unitCost: '12.5', quantity: '4' }],
      payments: [{ date: '2027-03-09', method: 'Cash', amount: '7.5' }, {}],
    });
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/shift-network/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '' });
  });

  it('completes the settings and the payments', () => {
    const invoice = fromDocument({ ...smallest, settings: { rounding: 'at-end' }, payments: [{ amount: '5' }] });

    expect(invoice.settings).toStrictEqual({ rounding: 'at-end' });
    expect(invoice.payments).toStrictEqual([{ date: '', method: '', amount: '5' }]);
  });
});
