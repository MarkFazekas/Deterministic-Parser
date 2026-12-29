import { describe, expect, it } from 'vitest';

import { navOnline0001 } from '../index';

const required = { template: 'invoice/nav-online/0001', currency: 'HUF' };

const noBreakSpace = '\u{A0}';

/** Presents a document, with plain spaces in the amounts. */
function present(fields: object): unknown {
  const presentation = navOnline0001.present(navOnline0001.inputSchema.parse({ ...required, ...fields }));
  return JSON.parse(JSON.stringify(presentation).replaceAll(noBreakSpace, ' '));
}

function problems(fields: object): string[] {
  const issues = navOnline0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
      fields: { settings: 'credit-note' },
      problem: 'settings: Must be settings in curly brackets, such as { "kind": "credit-note" }',
    },
    { fields: { settings: { kind: 'proforma' } }, problem: 'settings.kind: Must be "invoice" or "credit-note"' },
    { fields: { settings: { design: 'new' } }, problem: 'settings.design: Must be "newest" or "earlier"' },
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
      fields: { referenceNumber: 'TK-2027-51' },
      problem: 'referenceNumber: Must be left out: only a credit note can have it',
    },
    {
      fields: { settings: { kind: 'credit-note', electronic: true } },
      problem: 'settings.electronic: Must be false: a credit note is not electronic',
    },
    {
      fields: { settings: { design: 'earlier' }, sellerCommunityVatNumber: 'EX00000027' },
      problem: 'sellerCommunityVatNumber: Must be left out unless the setting design is "newest"',
    },
    {
      fields: { periodEnd: '2027-02-21' },
      problem: 'periodStart: Must be filled in, because there is a periodEnd',
    },
    {
      fields: { periodStart: '2027-02-08' },
      problem: 'periodEnd: Must be filled in, because there is a periodStart',
    },
    {
      fields: { periodStart: '2027-02-21', periodEnd: '2027-02-08' },
      problem: 'periodEnd: Must not be earlier than periodStart',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });

  it('takes a period of one day', () => {
    expect(problems({ periodStart: '2027-02-08', periodEnd: '2027-02-08' })).toStrictEqual([]);
  });

  it('refuses a rate beside a code, and the meaning of a missing code', () => {
    const items = [{ vatCode: 'MGN', vatRate: '20' }, { vatCodeName: 'Margin scheme' }];

    expect(problems({ items })).toStrictEqual([
      'items.0.vatRate: Must be left out when the item has a vatCode',
      'items.1.vatCodeName: Must be left out unless the item has a vatCode',
    ]);
  });
});

describe('titles', () => {
  it.each([
    { settings: {}, heading: 'INVOICE' },
    { settings: { electronic: true }, heading: 'e-INVOICE' },
    { settings: { kind: 'credit-note' }, heading: 'CANCELLATION INVOICE' },
  ])('$heading', ({ settings, heading }) => {
    expect(present({ settings })).toMatchObject({ title: heading, values: { heading } });
  });

  it('name the seller and the number', () => {
    expect(present({ sellerName: 'Tandem Kites', documentNumber: 'TK-58' })).toMatchObject({
      title: 'Tandem Kites: INVOICE TK-58',
    });
  });
});

describe('numbers of the seller', () => {
  const tax = { label: 'Local tax number:', value: '27' };
  const registration = { label: 'Registration number:', value: '42' };
  const communityVat = { label: 'Community VAT no.:', value: 'EX27' };
  const bank = { label: 'Bank account no.:', value: '99' };
  const fields = { sellerTaxNumber: '27', sellerRegistrationNumber: '42', bankAccount: '99' };

  it('have a row each, with the community VAT number beside the registration', () => {
    expect(present({ ...fields, sellerCommunityVatNumber: 'EX27' })).toMatchObject({
      values: {
        sellerRows: [
          { cells: [tax], isWide: false },
          { cells: [registration, communityVat], isWide: false },
          { cells: [bank], isWide: false },
        ],
      },
    });
  });

  it('have the registration beside the tax number in the earlier design', () => {
    expect(present({ ...fields, settings: { design: 'earlier' } })).toMatchObject({
      values: {
        sellerRows: [
          { cells: [tax, registration], isWide: false },
          { cells: [bank], isWide: true },
        ],
      },
    });
  });

  it('leave out what is blank, but keep the place of the second column', () => {
    expect(present({ sellerTaxNumber: ' ' })).toMatchObject({ values: { sellerRows: [] } });
    expect(present({ sellerCommunityVatNumber: 'EX27' })).toMatchObject({
      values: { sellerRows: [{ cells: [{ value: '' }, communityVat], isWide: false }] },
    });
    expect(present({ bankAccount: '99', settings: { design: 'earlier' } })).toMatchObject({
      values: { sellerRows: [{ cells: [bank], isWide: false }] },
    });
  });
});

describe('amounts', () => {
  it('rounds the net amount and the tax from the exact price, and adds the rounded ones', () => {
    const items = [
      { quantity: '2.75', unitCost: '1871.6667', vatRate: '20' },
      { quantity: '-1', unitCost: '1000.5', vatRate: '5.5' },
      { quantity: '-1', unitCost: '640', vatCode: 'MGN' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          {
            quantity: '2,75',
            unitCost: '1 871,6667',
            net: '5 147,08',
            vatRate: '20%',
            vat: '1 029,42',
            gross: '6 176,50',
          },
          { quantity: '-1,00', unitCost: '1 000,50', net: '-1 000,50', vatRate: '5,5%', vat: '-55,03' },
          { net: '-640,00', vatRate: 'MGN', vat: '0,00', gross: '-640,00' },
        ],
        net: '3 506,58 HUF',
        vat: '974,39 HUF',
        gross: '4 480,97 HUF',
      },
    });
  });

  it('adds the tax up by rate, from high to low, and then by code and meaning', () => {
    const items = [
      { unitCost: '100', vatCode: 'MGN', vatCodeName: 'Margin scheme' },
      { unitCost: '100', vatRate: '5' },
      { unitCost: '100', vatCode: 'OUT' },
      { unitCost: '100', vatRate: '20' },
      { unitCost: '100', vatRate: '5.0' },
      { unitCost: '100' },
      { unitCost: '100', vatCode: 'MGN', vatCodeName: 'Margin scheme' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { rate: '20%', name: '', vat: '20,00 HUF' },
          { rate: '5%', name: '', vat: '10,00 HUF' },
          { rate: '0%', name: '', vat: '0,00 HUF' },
          { rate: 'MGN', name: 'Margin scheme', vat: '0,00 HUF' },
          { rate: 'OUT', name: '', vat: '0,00 HUF' },
        ],
      },
    });
  });

  it.each([
    { currency: 'EUR', gross: '1 234,50 EUR', unitCost: '1 234,50' },
    { currency: 'JPY', gross: '1 235 JPY', unitCost: '1 234,5' },
    { currency: 'KWD', gross: '1 234,500 KWD', unitCost: '1 234,500' },
  ])('prints $gross', ({ currency, gross, unitCost }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5' }] })).toMatchObject({
      values: { gross, items: [{ unitCost }] },
    });
  });
});

it('breaks no line inside a number', () => {
  const input = navOnline0001.inputSchema.parse({ ...required, items: [{ unitCost: '1234.5' }] });

  expect(navOnline0001.present(input)).toMatchObject({ values: { gross: `1${noBreakSpace}234,50 HUF` } });
});

describe('texts', () => {
  it('formats dates and the period, and leaves out missing ones', () => {
    expect(present({ issueDate: '2027-03-09', periodStart: '2027-02-08', periodEnd: '2027-02-21' })).toMatchObject({
      values: { issueDate: '2027.03.09.', fulfilmentDate: '', dueDate: '', period: '2027.02.08.-2027.02.21.' },
    });
  });

  const code = { vatCode: 'MGN', vatCodeName: 'Margin scheme' };

  it.each([
    { item: {}, details: '' },
    { item: { classification: 'List K: 40-7' }, details: 'List K: 40-7' },
    { item: { classification: 'List K: 40-7', note: 'Sewn' }, details: 'List K: 40-7, Sewn' },
    { item: { ...code }, details: 'Margin scheme, Exemption details: Margin scheme' },
    {
      item: { ...code, classification: 'List K: 40-7' },
      details: 'Margin scheme, List K: 40-7, Exemption details: Margin scheme',
    },
    {
      item: { ...code, classification: 'List K: 40-7', note: 'Sewn ' },
      details: 'Margin scheme, List K: 40-7, Sewn Exemption details: Margin scheme',
    },
  ])('prints "$details" below a row', ({ item, details }) => {
    expect(present({ items: [item] })).toMatchObject({ values: { items: [{ details }] } });
  });
});
