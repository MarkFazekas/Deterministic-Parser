import { describe, expect, it } from 'vitest';

import { billsoft0001 } from '../index';

const required = { template: 'invoice/billsoft/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return billsoft0001.present(billsoft0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = billsoft0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { settings: 'proforma' }, problem: /^settings: Must be settings in curly brackets/ },
    { fields: { settings: { kind: 'letter' } }, problem: /^settings.kind: Must be "invoice" or "proforma"$/ },
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Widget'] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { items: [{ quantity: '-1' }] }, problem: /^items.0.quantity: Must be a number such as 1249.50/ },
    { fields: { items: [{ discountRate: '100.5' }] }, problem: /^items.0.discountRate: Must be at most 100$/ },
    {
      fields: { items: [{ vatCode: 'NTR', vatRate: '5' }] },
      problem: /^items.0.vatRate: Must be left out when the item has a vatCode$/,
    },
    {
      fields: { items: [{ vatCodeName: 'No tax' }] },
      problem: /^items.0.vatCodeName: Must be left out unless the item has a vatCode$/,
    },
    {
      fields: { settings: { kind: 'proforma' }, proformaNumber: 'P-63' },
      problem: /^proformaNumber: Must be left out: only an invoice can have it$/,
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });

  it('accepts a discount of the whole price', () => {
    expect(problems({ items: [{ discountRate: '100.0' }] })).toStrictEqual([]);
  });
});

describe('amounts', () => {
  it('are rounded in each row, and the summary has the rates before the codes', () => {
    const items = [
      { quantity: '3', unit: 'pcs', unitCost: '1475.5', vatCode: 'NTR', vatCodeName: 'No tax on repairs' },
      { quantity: '1.5', unitCost: '735', discountRate: '10', vatRate: '5' },
      { unitCost: '8640', vatRate: '20' },
      { unitCost: '965', vatRate: '20.0' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          {
            quantity: '3.00 pcs',
            discountRate: '0 %',
            unitCost: '1 475.50',
            net: '4 427',
            vatRate: 'NTR',
            vat: '0',
            gross: '4 427 Ft',
          },
          { quantity: '1.50', discountRate: '10 %', net: '992', vatRate: '5 %', vat: '50', gross: '1 042 Ft' },
          { quantity: '1.00', net: '8 640', vat: '1 728', gross: '10 368 Ft' },
          { net: '965', vat: '193', gross: '1 158 Ft' },
        ],
        vatGroups: [
          { name: '20 %', net: '9 605', vat: '1 921', gross: '11 526 Ft' },
          { name: '5 %', net: '992', vat: '50', gross: '1 042 Ft' },
          { name: 'NTR (No tax on repairs)', net: '4 427', vat: '0', gross: '4 427 Ft' },
        ],
        total: { net: '15 024', vat: '1 971', gross: '16 995 Ft' },
        totalInWords: 'Sixteen thousand nine hundred ninety-five 00/100',
      },
    });
  });

  it('share a row of the summary only with the same rate, or the same code and meaning', () => {
    const items = [{ vatCode: 'NTR' }, { vatCode: 'NTR', vatCodeName: 'No tax' }, {}, { vatCode: ' NTR ' }];

    expect(present({ items })).toMatchObject({
      values: { vatGroups: [{ name: '0 %' }, { name: 'NTR' }, { name: 'NTR (No tax)' }] },
    });
  });

  it.each([
    { currency: 'EUR', gross: '1 234.57 €' },
    { currency: 'JPY', gross: '1 235 JPY' },
    { currency: 'KWD', gross: '1 234.568 KWD' },
  ])('print $gross', ({ currency, gross }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5678' }] })).toMatchObject({
      values: { items: [{ unitCost: '1 234.5678', gross }], total: { gross } },
    });
  });
});

describe('texts', () => {
  it('print an invoice twice and a proforma once', () => {
    expect(present({ sellerName: 'Tidewater', documentNumber: 'TCW-63' })).toMatchObject({
      title: 'Tidewater: Invoice TCW-63',
      values: {
        heading: 'Invoice',
        copies: [
          { page: 'original', note: '' },
          { page: 'duplicate', note: 'Certified copy, identical to the original in every way' },
        ],
      },
    });
    expect(present({ settings: { kind: 'proforma' } })).toMatchObject({
      title: 'Proforma',
      values: { heading: 'Proforma', copies: [{ page: 'single', note: '' }] },
    });
  });

  it('put the classification behind the description', () => {
    const items = [
      { description: 'Dial', classification: '00.14' },
      { classification: '00.14' },
      { description: 'Dial' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { description: 'Dial (Goods / service: 00.14)' },
          { description: '(Goods / service: 00.14)' },
          { description: 'Dial' },
        ],
      },
    });
  });
});
