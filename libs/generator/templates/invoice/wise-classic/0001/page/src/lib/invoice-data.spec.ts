import { wiseClassic0001 } from '@generator/invoice-wise-classic-0001-model';
import { describe, expect, it } from 'vitest';

import { createInvoice, fromDocument, type InvoiceData, type SavedInvoice, toDocument } from './invoice-data';

const start = createInvoice(new Date(2026, 11, 27, 23, 59));

describe('a new invoice', () => {
  it('has the local date and US dollar', () => {
    expect(start).toMatchObject({ issueDate: '2026-12-27', currency: 'USD' });
  });

  it('starts with the settings of the original', () => {
    expect(start.settings).toStrictEqual({ rounding: 'per-line', dateFormat: 'MM/DD/YYYY', banner: false });
  });

  it('makes a valid document without its empty fields', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/wise-classic/0001',
      currency: 'USD',
      settings: { rounding: 'per-line', dateFormat: 'MM/DD/YYYY', banner: false },
      issueDate: '2026-12-27',
      items: [],
    });
    expect(wiseClassic0001.inputSchema.safeParse(document).success).toBe(true);
  });
});

describe('the document of a filled form', () => {
  it('has every field, with numbers in the format of the input document', () => {
    const data: InvoiceData = {
      ...start,
      logo: 'data:image/png;base64,AAAA',
      invoiceNumber: 'INV-1',
      sellerName: 'Brightwater Widgets LLC',
      sellerAddress: '1 Example Street\nSample City',
      sellerPhone: '555-0100',
      sellerEmail: 'billing@brightwater.example.com',
      sellerWebsite: 'www.brightwater.example.com',
      clientName: 'Northfield Test Industries Inc.',
      clientAddress: '200 Sample Avenue',
      clientPhone: '555-0199',
      items: [{ description: 'Widget', unitCost: '12,5', quantity: '4.' }],
      discount: ' 5 ',
      taxRate: '8,25',
      terms: 'Payment is due within 15 days.',
      accountHolder: 'Brightwater Widgets LLC',
      accountNumber: '000000000000',
      abaRoutingNumber: '000000000',
      wireRoutingNumber: '000000000',
      otherBankDetails: 'Example Bank',
    };

    expect(toDocument(data)).toStrictEqual({
      ...data,
      template: 'invoice/wise-classic/0001',
      items: [{ description: 'Widget', unitCost: '12.5', quantity: '4' }],
      discount: '5',
      taxRate: '8.25',
    });
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/wise-classic/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '' });
  });

  it('completes the settings', () => {
    expect(fromDocument({ ...smallest, settings: { rounding: 'at-end' } }).settings).toStrictEqual({
      rounding: 'at-end',
      dateFormat: 'MM/DD/YYYY',
      banner: false,
    });
  });
});
