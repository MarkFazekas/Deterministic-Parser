import { describe, expect, it } from 'vitest';

import { szamlazzHu0001 } from '../index';

const required = { template: 'invoice/szamlazz-hu/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return szamlazzHu0001.present(szamlazzHu0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = szamlazzHu0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
      problem: 'settings.kind: Must be "invoice", "proforma", "credit-note" or "advance-invoice"',
    },
    { fields: { settings: { currencySign: 'Ft' } }, problem: 'settings.currencySign: Must be "symbol" or "code"' },
    { fields: { settings: { commentWidth: '1' } }, problem: 'settings.commentWidth: Must be "full" or "half"' },
    { fields: { settings: { design: 'new' } }, problem: 'settings.design: Must be "newest" or "earlier"' },
    {
      fields: { settings: { electronic: 'yes' } },
      problem: 'settings.electronic: Must be true or false, without quotes',
    },
    { fields: { accentColor: 'red' }, problem: 'accentColor: Must be a colour such as "#525f7f"' },
    { fields: { accentColor: 7 }, problem: 'accentColor: Must be text in quotes' },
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
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it.each(['proforma', 'advance-invoice'])('refuses an electronic %s and one that follows another document', (kind) => {
    expect(problems({ settings: { kind, electronic: true }, referenceNumber: 'BW-2027-398' })).toStrictEqual([
      'settings.electronic: Must be false: only an invoice or a credit note is electronic',
      'referenceNumber: Must be left out: only an invoice or a credit note can have it',
    ]);
  });

  it('takes the name and the slogan of the service only in the earlier design', () => {
    const service = { serviceName: 'EXAMPLE BILL', serviceSlogan: 'SWIFT AND SIMPLE' };

    expect(problems(service)).toStrictEqual([
      'serviceName: Must be left out unless the setting design is "earlier"',
      'serviceSlogan: Must be left out unless the setting design is "earlier"',
    ]);
    expect(problems({ ...service, settings: { design: 'earlier' } })).toStrictEqual([]);
  });

  it('refuses a rate or a tax beside a code, and the meaning of a missing code', () => {
    const items = [{ vatCode: 'EXM', vatRate: '20', vat: '5' }, { vatCodeName: 'Exempt from tax' }];

    expect(problems({ items })).toStrictEqual([
      'items.0.vatRate: Must be left out when the item has a vatCode',
      'items.0.vat: Must be left out when the item has a vatCode',
      'items.1.vatCodeName: Must be left out unless the item has a vatCode',
    ]);
  });
});

describe('titles', () => {
  it.each([
    { settings: {}, heading: 'INVOICE' },
    { settings: { electronic: true }, heading: 'ELECTRONIC INVOICE' },
    { settings: {}, referenceNumber: 'P-93', heading: 'INVOICE BASED ON PROFORMA P-93' },
    { settings: { electronic: true }, referenceNumber: 'P-93', heading: 'INVOICE BASED ON PROFORMA P-93' },
    { settings: { kind: 'proforma' }, heading: 'PROFORMA' },
    { settings: { kind: 'advance-invoice' }, heading: 'ADVANCE INVOICE' },
    { settings: { kind: 'credit-note', electronic: true }, heading: 'CREDIT NOTE' },
    { settings: { kind: 'credit-note' }, referenceNumber: 'BW-398', heading: 'BW-398 CREDIT NOTE' },
  ])('$heading', ({ heading, ...fields }) => {
    expect(present(fields)).toMatchObject({ title: heading, values: { heading } });
  });

  it('name the seller and the number', () => {
    expect(present({ sellerName: 'Brightwater', documentNumber: 'BW-417' })).toMatchObject({
      title: 'Brightwater: INVOICE BW-417',
    });
  });
});

describe('amounts', () => {
  it('rounds the net amount and the tax from the exact price, and adds the rounded ones', () => {
    const items = [
      { quantity: '5', unitCost: '4871.6667', vatRate: '20' },
      { quantity: '-1', unitCost: '-1000.5', vatRate: '5' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '5', unitCost: '4 871,6667', net: '24 358', vatRate: '20%', vat: '4 872' },
          { quantity: '-1', unitCost: '-1 000,5', net: '1 001', vatRate: '5%', vat: '50' },
        ],
        net: '25 359',
        vat: '4 922',
        gross: '30 281',
        total: '30 281 Ft',
      },
    });
  });

  it('takes the tax of an item that has its own', () => {
    const items = [{ quantity: '4', unitCost: '3317.4603', vatRate: '5', vat: '664' }];

    expect(present({ items })).toMatchObject({ values: { items: [{ vat: '664', gross: '13 934' }] } });
  });

  it('adds the tax up by rate, from high to low, and then by the meaning of the code', () => {
    const items = [
      { unitCost: '100', vatCode: 'EXM', vatCodeName: 'Exempt from tax' },
      { unitCost: '100', vatRate: '5' },
      { unitCost: '100', vatCode: 'OUT' },
      { unitCost: '100', vatRate: '20' },
      { unitCost: '100', vatRate: '5.0' },
      { unitCost: '100' },
      { unitCost: '100', vatCode: 'EX', vatCodeName: 'Exempt from tax' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { name: 'VAT 20 %:', vat: '20' },
          { name: 'VAT   5 %:', vat: '10' },
          { name: 'VAT   0 %:', vat: '0' },
          { name: 'Exempt from tax:', vat: '0' },
          { name: 'OUT:', vat: '0' },
        ],
      },
    });
  });

  it.each([
    { currency: 'HUF', currencySign: 'code', total: '1 235 HUF' },
    { currency: 'EUR', currencySign: 'symbol', total: '1 234,50 €' },
    { currency: 'EUR', currencySign: 'code', total: '1 234,50 EUR' },
    { currency: 'CHF', currencySign: 'symbol', total: '1 234,50 CHF' },
    { currency: 'JPY', currencySign: 'symbol', total: '1 235 ¥' },
  ])('prints $total', ({ currency, currencySign, total }) => {
    const items = [{ unitCost: '1234.5' }];

    expect(present({ currency, settings: { currencySign }, items })).toMatchObject({ values: { total } });
  });
});

describe('texts', () => {
  it('formats dates and leaves out missing ones', () => {
    expect(present({ issueDate: '2027-03-09' })).toMatchObject({
      values: { issueDate: '2027.03.09.', fulfilmentDate: '', dueDate: '' },
    });
  });

  it('takes the first letter of the seller, as a reader counts letters', () => {
    expect(present({ sellerName: ' brightwater' })).toMatchObject({ values: { initial: 'B' } });
    expect(present({ sellerName: '𝔅 Garden' })).toMatchObject({ values: { initial: '𝔅' } });
    expect(present({})).toMatchObject({ values: { initial: '' } });
  });

  it('marks the numbers with hyphens of the bank account, which stay whole', () => {
    expect(present({ bankAccount: ' EX00 00000000-00000014' })).toMatchObject({
      values: {
        bankAccountParts: [
          { text: 'EX00', isNumber: false },
          { text: ' ', isNumber: false },
          { text: '00000000-00000014', isNumber: true },
        ],
      },
    });
  });

  it('splits the comment into paragraphs and keeps the empty lines between them', () => {
    expect(present({ comment: 'Thank you.\r\n\nPaid.\n' })).toMatchObject({
      values: { comment: ['Thank you.', '', 'Paid.'] },
    });
    expect(present({ comment: ' \n' })).toMatchObject({ values: { comment: [] } });
  });

  it.each([
    { fields: {}, bottom: 'low' },
    { fields: { sellerPhone: '+000000000014' }, bottom: 'low' },
    { fields: { sellerMailingAddress: 'Sample City' }, bottom: 'low' },
    { fields: { sellerMailingAddress: 'Sample City', sellerPhone: '+000000000014' }, bottom: 'tall' },
    { fields: { settings: { design: 'earlier' }, sellerMailingAddress: 'Sample City' }, bottom: 'earlier' },
  ])('gives the bottom of the page the place "$bottom"', ({ fields, bottom }) => {
    expect(present(fields)).toMatchObject({ values: { bottom } });
  });
});
