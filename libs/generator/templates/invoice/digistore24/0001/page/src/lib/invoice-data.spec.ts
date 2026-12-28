import { digistore240001 } from '@generator/invoice-digistore24-0001-model';
import { describe, expect, it } from 'vitest';

import { createInvoice, fromDocument, type InvoiceData, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2027, 2, 14, 23, 59));

describe('a new invoice', () => {
  it('makes a valid document with the local date and the settings of the original', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/digistore24/0001',
      currency: 'USD',
      settings: { invoiceKind: 'invoice', rounding: 'per-line', dateFormat: 'MM/DD/YYYY' },
      issueDate: '2027-03-14',
      items: [],
    });
    expect(digistore240001.inputSchema.safeParse(document).success).toBe(true);
  });
});

describe('the document of a filled form', () => {
  const data: InvoiceData = {
    ...start,
    settings: { ...start.settings, invoiceKind: 'credit-note' },
    originalInvoiceNumber: 'INV-1',
    items: [{ productNumber: '100234', description: 'Course', unitCost: '12,5', quantity: '4.' }],
    discount: ' 5 ',
    discountRate: '2,5',
    taxRate: '8,25',
  };

  it('has the numbers in the format of the input document', () => {
    expect(toDocument(data)).toStrictEqual({
      template: 'invoice/digistore24/0001',
      currency: 'USD',
      settings: data.settings,
      issueDate: '2027-03-14',
      originalInvoiceNumber: 'INV-1',
      items: [{ productNumber: '100234', description: 'Course', unitCost: '12.5', quantity: '4' }],
      discount: '5',
      discountRate: '2.5',
      taxRate: '8.25',
    });
  });

  it('has the number of the original invoice only in a credit note', () => {
    expect(toDocument({ ...data, settings: start.settings })).not.toHaveProperty('originalInvoiceNumber');
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/digistore24/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '' });
  });

  it('completes the settings', () => {
    expect(fromDocument({ ...smallest, settings: { rounding: 'at-end' } }).settings).toStrictEqual({
      invoiceKind: 'invoice',
      rounding: 'at-end',
      dateFormat: 'MM/DD/YYYY',
    });
  });
});
