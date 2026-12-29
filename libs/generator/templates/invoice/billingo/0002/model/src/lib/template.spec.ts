import { describe, expect, it } from 'vitest';

import { billingo0002 } from '../index';

const required = { template: 'invoice/billingo/0002', currency: 'HUF' };

function present(fields: object): unknown {
  return billingo0002.present(billingo0002.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = billingo0002.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: 'invoice/billingo/0001', currency: 'Ft' })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "HUF"',
    ]);
  });

  it.each([
    {
      fields: { settings: 'serif' },
      problem: 'settings: Must be settings in curly brackets, such as { "kind": "advance-invoice" }',
    },
    {
      fields: { settings: { kind: 'proforma' } },
      problem: 'settings.kind: Must be "invoice" or "advance-invoice"',
    },
    {
      fields: { settings: { design: 'new' } },
      problem: 'settings.design: Must be "newest", "earlier" or "serif"',
    },
    {
      fields: { settings: { rounding: '0' } },
      problem: 'settings.rounding: Must be "whole" or "two-decimals"',
    },
    { fields: { settings: { paid: 'yes' } }, problem: 'settings.paid: Must be true or false, without quotes' },
    {
      fields: { items: [{ vatCode: 'NTX', vatRate: '20' }] },
      problem: 'items.0.vatRate: Must be left out when the item has a vatCode',
    },
    {
      fields: { items: [{ quantity: '1234567', vatCode: 'NTX', vatRate: '20' }] },
      problem: 'items.0.quantity: Must have at most 6 digits before the point and 6 after it',
    },
    {
      fields: { settings: { kind: 'advance-invoice' }, referenceNumber: 'RP-2028-409' },
      problem: 'referenceNumber: Must be left out: an advance invoice cannot have it',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

it.each([
  { settings: {}, heading: 'INVOICE' },
  { settings: { electronic: true }, heading: 'ELECTRONIC INVOICE' },
  { settings: { kind: 'advance-invoice' }, heading: 'ADVANCE INVOICE' },
  { settings: { kind: 'advance-invoice', electronic: true }, heading: 'ELECTRONIC ADVANCE INVOICE' },
])('has the title $heading', ({ settings, heading }) => {
  expect(present({ settings, sellerName: 'Riverside' })).toMatchObject({
    title: `Riverside: ${heading}`,
    values: { heading },
  });
});

it.each([
  { design: 'newest', look: 'sans', isTaxNumberLabelled: true },
  { design: 'earlier', look: 'sans', isTaxNumberLabelled: false },
  { design: 'serif', look: 'serif', isTaxNumberLabelled: false },
])('has the parts of the design "$design"', ({ design, ...values }) => {
  expect(present({ settings: { design } })).toMatchObject({ values });
});

describe('amounts', () => {
  const items = [{ quantity: '1200.5', unit: 'm', unitCost: '3.337', vatRate: '20' }];

  it.each([
    { rounding: 'whole', net: '4 006 Ft', gross: '4 807 Ft' },
    { rounding: 'two-decimals', net: '4 006,07 Ft', gross: '4 807,28 Ft' },
  ])('of an item have the rounding "$rounding", and its quantity has a point', ({ rounding, ...amounts }) => {
    expect(present({ settings: { rounding }, items })).toMatchObject({
      values: { items: [{ quantity: '1200.5 m', unitCost: '3,337 Ft', ...amounts }], total: '4 807 Ft' },
    });
  });

  it.each(['whole', 'two-decimals'])('of another currency keep its decimals with the rounding "%s"', (rounding) => {
    expect(present({ currency: 'EUR', settings: { rounding }, items })).toMatchObject({
      values: { items: [{ net: '4 006,07 €' }], total: '4 807,28 €' },
    });
  });
});

it('starts the comment with the advance invoice', () => {
  expect(present({ referenceNumber: 'RP-2028-409', comment: 'Wave.' })).toMatchObject({
    values: { comment: ['Reference invoice number: RP-2028-409', 'Wave.'] },
  });
});
