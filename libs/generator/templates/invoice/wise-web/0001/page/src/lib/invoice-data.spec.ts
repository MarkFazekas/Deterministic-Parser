import { wiseWeb0001 } from '@generator/invoice-wise-web-0001-model';
import { describe, expect, it } from 'vitest';

import {
  createInvoice,
  createItem,
  fromDocument,
  type InvoiceData,
  type SavedInvoice,
  toDocument,
} from './invoice-data';

const start = createInvoice(new Date(2026, 11, 27, 23, 59));

describe('a new invoice', () => {
  it('has the local date, a due date 15 days later and US dollar', () => {
    expect(start).toMatchObject({ issueDate: '2026-12-27', dueDate: '2027-01-11', currency: 'USD' });
  });

  it('starts with the settings of the original', () => {
    expect(start.settings).toStrictEqual({ rounding: 'match-wise', dateFormat: 'DD/MM/YYYY' });
  });

  it('makes a valid document without its empty fields', () => {
    const document = toDocument(start);

    expect(document).toStrictEqual({
      template: 'invoice/wise-web/0001',
      currency: 'USD',
      settings: { rounding: 'match-wise', dateFormat: 'DD/MM/YYYY' },
      issueDate: '2026-12-27',
      dueDate: '2027-01-11',
      items: [],
    });
    expect(wiseWeb0001.inputSchema.safeParse(document).success).toBe(true);
  });
});

describe('the document of a filled form', () => {
  it('has every field, with numbers in the format of the input document', () => {
    const data: InvoiceData = {
      ...start,
      logo: 'data:image/png;base64,AAAA',
      invoiceNumber: 'INV-1',
      purchaseOrder: 'PO-1',
      companyDetails: 'Brightwater Widgets LLC\n1 Example Street',
      billTo: 'Northfield Test Industries Inc.',
      items: [{ description: 'Widget', unitCost: '12,5', quantity: '4.' }],
      discount: ' 5 ',
      taxRate: '8,25',
      shipping: '.9',
      terms: 'Payment is due within 15 days.',
      bankDetails: 'Example Bank',
    };

    expect(toDocument(data)).toStrictEqual({
      ...data,
      template: 'invoice/wise-web/0001',
      items: [{ description: 'Widget', unitCost: '12.5', quantity: '4' }],
      discount: '5',
      taxRate: '8.25',
      shipping: '0.9',
    });
  });

  it('leaves out unused items and keeps those with any value', () => {
    const items = [createItem(), { ...createItem(), quantity: '2' }, { ...createItem(), quantity: '' }];

    expect(toDocument({ ...start, items }).items).toStrictEqual([{ quantity: '2' }]);
  });
});

describe('the form of a saved document', () => {
  const smallest: SavedInvoice = { template: 'invoice/wise-web/0001', currency: 'JPY' };

  it('leaves empty what the document leaves out, and has a row to type in', () => {
    expect(fromDocument(smallest)).toStrictEqual({ ...start, currency: 'JPY', issueDate: '', dueDate: '' });
  });

  it('completes the settings', () => {
    expect(fromDocument({ ...smallest, settings: { rounding: 'at-end' } }).settings).toStrictEqual({
      rounding: 'at-end',
      dateFormat: 'DD/MM/YYYY',
    });
  });

  it('keeps an item that looks like an unused row, because it is printed', () => {
    const items = [{}, { quantity: '1' }, { description: 'Widget' }];

    expect(toDocument(fromDocument({ ...smallest, items })).items).toStrictEqual([
      { unitCost: '0' },
      { unitCost: '0', quantity: '1' },
      { description: 'Widget' },
    ]);
  });
});
