import { describe, expect, it } from 'vitest';

import { billingo0001 } from '../index';

const required = { template: 'invoice/billingo/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return billingo0001.present(billingo0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = billingo0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "HUF"',
    ]);
  });

  it.each([
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "unitCost": "5" }',
    },
    {
      fields: { settings: 'proforma' },
      problem: 'settings: Must be settings in curly brackets, such as { "kind": "proforma" }',
    },
    {
      fields: { settings: { kind: 'credit' } },
      problem: 'settings.kind: Must be "invoice", "proforma" or "corrective-invoice"',
    },
    { fields: { settings: { design: 'new' } }, problem: 'settings.design: Must be "newest" or "earlier"' },
    { fields: { settings: { paid: 'yes' } }, problem: 'settings.paid: Must be true or false, without quotes' },
    {
      fields: { settings: { electronic: 'yes' } },
      problem: 'settings.electronic: Must be true or false, without quotes',
    },
    {
      fields: { items: [{ quantity: 2 }] },
      problem: 'items.0.quantity: Must be a decimal number in quotes, such as "1249.50"',
    },
    {
      fields: { items: [{ unitCost: '1,5' }] },
      problem:
        'items.0.unitCost: Must be a number such as 1249.50, or -1249.50 for a credit, without thousands separator',
    },
    {
      fields: { items: [{ quantity: '1234567' }] },
      problem: 'items.0.quantity: Must have at most 6 digits before the point and 6 after it',
    },
    {
      fields: { items: [{ vatCode: 'NTX', vatRate: '20' }] },
      problem: 'items.0.vatRate: Must be left out when the item has a vatCode',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('refuses an electronic proforma and one that follows another document', () => {
    expect(problems({ settings: { kind: 'proforma', electronic: true }, referenceNumber: 'RP-P-57' })).toStrictEqual([
      'settings.electronic: Must be false: a proforma cannot be electronic',
      'referenceNumber: Must be left out: a proforma cannot have it',
    ]);
  });
});

describe('titles', () => {
  it.each([
    { settings: {}, heading: 'Invoice', isLargeHeading: true },
    { settings: { electronic: true }, heading: 'Electronic invoice', isLargeHeading: false },
    { settings: { kind: 'proforma' }, heading: 'Proforma', isLargeHeading: false },
    { settings: { kind: 'corrective-invoice' }, heading: 'Corrective invoice', isLargeHeading: false },
    {
      settings: { kind: 'corrective-invoice', electronic: true },
      heading: 'Electronic corrective invoice',
      isLargeHeading: false,
    },
  ])('$heading', ({ heading, isLargeHeading, settings }) => {
    expect(present({ settings })).toMatchObject({ title: heading, values: { heading, isLargeHeading } });
  });

  it('name the seller and the number', () => {
    expect(present({ sellerName: 'Riverside', documentNumber: 'RP-316' })).toMatchObject({
      title: 'Riverside: Invoice RP-316',
    });
  });
});

describe('amounts', () => {
  it('rounds the rows of forints to two decimals and the totals to none', () => {
    const items = [
      { quantity: '4', unitCost: '613.7795', vatRate: '20' },
      { quantity: '-1', unitCost: '2716.5', vatRate: '5' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '4', unitCost: '613,7795 Ft', net: '2 455,12 Ft', vatRate: '20%', gross: '2 946,14 Ft' },
          { quantity: '-1', unitCost: '2 716,5 Ft', net: '-2 716,5 Ft', vatRate: '5%', gross: '-2 852,33 Ft' },
        ],
        net: '-261 Ft',
        vatGroups: [
          { name: '20% VAT:', vat: '491 Ft' },
          { name: '5% VAT:', vat: '-136 Ft' },
        ],
        total: '94 Ft',
      },
    });
  });

  it('prints no minus before a total that is rounded to zero', () => {
    expect(present({ items: [{ unitCost: '-0.3' }] })).toMatchObject({ values: { net: '0 Ft', total: '0 Ft' } });
  });

  it('adds the tax up by rate, from high to low, and then by code', () => {
    const items = [
      { unitCost: '100', vatCode: 'NTX' },
      { unitCost: '100', vatRate: '5' },
      { unitCost: '100', vatRate: '20' },
      { unitCost: '100', vatRate: '5.0' },
      { unitCost: '100' },
      { unitCost: '100', vatCode: ' NTX' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { name: '20% VAT:', vat: '20 Ft' },
          { name: '5% VAT:', vat: '10 Ft' },
          { name: '0% VAT:', vat: '0 Ft' },
          { name: 'NTX VAT:', vat: '0 Ft' },
        ],
      },
    });
  });

  it.each([
    { currency: 'EUR', unitCost: '1 234,50 €', total: '1 234,50 €' },
    { currency: 'CHF', unitCost: '1 234,50 CHF', total: '1 234,50 CHF' },
    { currency: 'JPY', unitCost: '1 234,5 ¥', total: '1 235 ¥' },
    { currency: 'KWD', unitCost: '1 234,500 KWD', total: '1 234,500 KWD' },
  ])('prints $total', ({ currency, unitCost, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5' }] })).toMatchObject({
      values: { items: [{ unitCost }], total },
    });
  });
});

describe('texts', () => {
  it('formats dates and leaves out missing ones', () => {
    expect(present({ issueDate: '2028-02-09' })).toMatchObject({
      values: { issueDate: '2028. 02. 09.', fulfilmentDate: '', dueDate: '' },
    });
  });

  it.each([
    { settings: {}, line: 'Based on proforma RP-57' },
    { settings: { kind: 'corrective-invoice' }, line: 'Reference invoice number: RP-57' },
  ])('starts the comment with "$line"', ({ settings, line }) => {
    expect(present({ settings, referenceNumber: 'RP-57', comment: 'Paddles float.\r\n\nWave.\n' })).toMatchObject({
      values: { comment: [line, 'Paddles float.', '', 'Wave.'] },
    });
  });

  it('has no comment with blank fields', () => {
    expect(present({ referenceNumber: ' ', comment: ' \n' })).toMatchObject({ values: { comment: [] } });
  });
});
