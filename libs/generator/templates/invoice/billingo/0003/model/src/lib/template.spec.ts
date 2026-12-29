import { describe, expect, it } from 'vitest';

import { billingo0003 } from '../index';

const required = { template: 'invoice/billingo/0003', currency: 'HUF' };

function present(fields: object): unknown {
  return billingo0003.present(billingo0003.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = billingo0003.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: 'invoice/billingo/0002', currency: 'Ft' })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "HUF"',
    ]);
  });

  it.each([
    {
      fields: { settings: 'proforma' },
      problem: 'settings: Must be settings in curly brackets, such as { "kind": "proforma" }',
    },
    {
      fields: { settings: { kind: 'advance-invoice' } },
      problem: 'settings.kind: Must be "invoice" or "proforma"',
    },
    { fields: { settings: { paid: 'yes' } }, problem: 'settings.paid: Must be true or false, without quotes' },
    { fields: { referenceNumber: 'RP-2029-51' }, problem: ': Unrecognized key: "referenceNumber"' },
    {
      fields: { items: [{ vatCode: 'NTX', vatRate: '20' }] },
      problem: 'items.0.vatRate: Must be left out when the item has a vatCode',
    },
    {
      fields: { items: [{ quantity: '1234567', vatCode: 'NTX', vatRate: '20' }] },
      problem: 'items.0.quantity: Must have at most 6 digits before the point and 6 after it',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

it.each([
  { settings: {}, heading: 'ELECTRONIC INVOICE', issueLabel: 'ISSUE DATE:' },
  { settings: { kind: 'proforma' }, heading: 'PROFORMA', issueLabel: 'PROFORMA DATE:' },
])('has the title $heading and its label of the date', ({ settings, heading, issueLabel }) => {
  expect(present({ settings, sellerName: 'Riverside' })).toMatchObject({
    title: `Riverside: ${heading}`,
    values: { heading, issueLabel },
  });
});

describe('amounts', () => {
  const items = [
    { quantity: '1.5', unit: 'm', unitCost: '80.3', vatRate: '20' },
    { quantity: '1', unitCost: '80.45', vatRate: '20' },
  ];

  it('in forints are added with two decimals and printed without, also a unit price', () => {
    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '1.5 m', unitCost: '80 Ft', net: '120 Ft', gross: '145 Ft' },
          { unitCost: '80 Ft', net: '80 Ft', gross: '97 Ft' },
        ],
        net: '201 Ft',
        vatGroups: [{ name: '20% VAT:', vat: '40 Ft' }],
        total: '241 Ft',
      },
    });
  });

  it('of another currency keep its decimals', () => {
    expect(present({ currency: 'EUR', items })).toMatchObject({
      values: { items: [{ unitCost: '80,30 €', net: '120,45 €' }, {}], total: '241,08 €' },
    });
  });
});
