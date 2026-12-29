import { describe, expect, it } from 'vitest';

import { innvoice0001 } from '../index';

const required = { template: 'invoice/innvoice/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return innvoice0001.present(innvoice0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = innvoice0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { settings: { paid: 'yes' } }, problem: /^settings.paid: Must be true or false, without quotes$/ },
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Widget'] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { items: [{ quantity: '-1' }] }, problem: /^items.0.quantity: Must be a number such as 1249.50/ },
    {
      fields: { items: [{ vatCode: 'KTX', vatRate: '5' }] },
      problem: /^items.0.vatRate: Must be left out when the item has a vatCode$/,
    },
    {
      fields: { items: [{ vatCodeName: 'No tax' }] },
      problem: /^items.0.vatCodeName: Must be left out unless the item has a vatCode$/,
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });

  it('refuses in a proforma what only an invoice has', () => {
    const fields = { proformaNumber: '630014', fulfilmentDate: '2027-02-16' };

    expect(problems({ ...fields, settings: { kind: 'invoice', paid: true } })).toStrictEqual([]);
    expect(problems({ ...fields, settings: { kind: 'proforma', paid: true } })).toStrictEqual([
      'settings.paid: Must be false: only an invoice can be paid',
      'proformaNumber: Must be left out: only an invoice can have it',
      'fulfilmentDate: Must be left out: only an invoice can have it',
    ]);
  });
});

describe('amounts', () => {
  it('are rounded in each row, and the summary has the rates before the codes', () => {
    const items = [
      { quantity: '3', unit: 'pcs', unitCost: '1475.5', vatCode: 'KTX', vatCodeName: 'No tax on school kites' },
      { quantity: '1.5', unitCost: '735', vatRate: '5.5' },
      { unitCost: '8640', vatRate: '20' },
      { unitCost: '965', vatRate: '20.0' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '3', unitCost: '1 475,50', net: '4 427', vatRate: '0% - KTX', vat: '0', gross: '4 427' },
          { quantity: '1,5', unitCost: '735,00', net: '1 103', vatRate: '5,5 %', vat: '61', gross: '1 164' },
          { quantity: '1', net: '8 640', vatRate: '20 %', vat: '1 728', gross: '10 368' },
          { net: '965', vat: '193', gross: '1 158' },
        ],
        vatGroups: [
          { vatRate: '20 %', net: '9 605 Ft', vat: '1 921 Ft', gross: '11 526 Ft' },
          { vatRate: '5,5 %', net: '1 103 Ft', vat: '61 Ft', gross: '1 164 Ft' },
          { vatRate: '0% - KTX', net: '4 427 Ft', vat: '0 Ft', gross: '4 427 Ft' },
        ],
        total: { net: '15 135 Ft', vat: '1 982 Ft', gross: '17 117 Ft' },
        totalInWords: 'seventeen thousand one hundred seventeen',
      },
    });
  });

  it('share a row of the summary only with the same rate, or the same code and meaning', () => {
    const items = [{ vatCode: 'KTX' }, { vatCode: 'KTX', vatCodeName: 'No tax' }, {}, { vatCode: ' KTX ' }];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [{ vatRate: '0 %' }, { vatRate: '0% - KTX', codeName: '' }, { codeName: 'No tax' }],
        notes: ['0% - KTX: No tax'],
      },
    });
  });

  it.each([
    { currency: 'EUR', gross: '1 234,57', sign: '€', words: '57/100' },
    { currency: 'JPY', gross: '1 235', sign: 'JPY', words: '' },
    { currency: 'KWD', gross: '1 234,568', sign: 'KWD', words: '568/1000' },
  ])('print $gross $sign', ({ currency, gross, sign, words }) => {
    const number = currency === 'JPY' ? 'thirty-five' : 'thirty-four';

    expect(present({ currency, items: [{ unitCost: '1234.5678' }] })).toMatchObject({
      values: {
        items: [{ unitCost: '1 234,5678', gross }],
        total: { gross: `${gross} ${sign}` },
        totalInWords: `one thousand two hundred ${number} ${words}`.trim(),
      },
    });
  });
});

describe('notes', () => {
  const items = [{ vatCode: 'KTX', vatCodeName: 'No tax' }];

  it('have an empty line between the parts of an invoice', () => {
    const settings = { kind: 'invoice', paid: true };

    expect(present({ settings, items, proformaNumber: '630014', note: 'Dry it.\r\nFold it.' })).toMatchObject({
      values: {
        notes: ['0% - KTX: No tax', 'Issued on the basis of proforma 630014.', '', 'Dry it.', 'Fold it.', '', 'PAID!'],
      },
    });
    expect(present({ settings, note: ' \n' })).toMatchObject({ values: { notes: ['PAID!'] } });
    expect(present({ note: '\nDry it.\n' })).toMatchObject({ values: { notes: ['', 'Dry it.', ''] } });
  });

  it('repeat the number of a proforma, without empty lines', () => {
    const settings = { kind: 'proforma' };

    expect(present({ settings, items, documentNumber: '630014', note: 'Dry it.' })).toMatchObject({
      values: { notes: ['0% - KTX: No tax', 'Proforma: 630014', 'Dry it.'] },
    });
    expect(present({ settings })).toMatchObject({ values: { notes: [] } });
  });
});

it('names the kind and the seller in the title', () => {
  expect(present({ sellerName: 'High Wind', documentNumber: '2027/63' })).toMatchObject({
    title: 'High Wind: Invoice 2027/63',
    values: { heading: ['ELECTRONIC', 'INVOICE'] },
  });
  expect(present({ settings: { kind: 'proforma' } })).toMatchObject({
    title: 'Proforma',
    values: { heading: ['PROFORMA', 'INVOICE'] },
  });
});
