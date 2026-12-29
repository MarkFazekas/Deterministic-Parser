import { describe, expect, it } from 'vitest';

import { netfone0001 } from '../index';

const required = { template: 'invoice/netfone/0001', currency: 'HUF' };

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

function present(fields: object): unknown {
  return netfone0001.present(netfone0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = netfone0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

/** Presents a single item. */
function presentItem(item: object, fields: object = {}): unknown {
  return present({ ...fields, sections: [{ items: [item] }] });
}

/** Lists the kind, the text and the gross amount of every row. */
function listRows(sections: readonly object[]): unknown {
  const { values } = present({ sections }) as {
    values: { sections: { kind: string; text: string; gross?: string }[][] };
  };
  return values.sections.map((rows) => rows.map(({ kind, text, gross = '' }) => `${kind} ${text} ${gross}`.trim()));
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
    { fields: { settings: 'none' }, problem: /^settings: Must be settings in curly brackets/ },
    { fields: { settings: { resoldServices: 'no' } }, problem: /^settings.resoldServices: Must be true or false$/ },
    { fields: { customerNumber: '7'.repeat(31) }, problem: /^customerNumber: Must have at most 30 characters/ },
    { fields: { barcode: '14A' }, problem: /^barcode: Must have only digits, at most 26$/ },
    { fields: { barcode: '1'.repeat(27) }, problem: /^barcode: Must have only digits, at most 26$/ },
    { fields: { barcode: 14 }, problem: /^barcode: Must be text in quotes$/ },
    { fields: { sections: {} }, problem: /^sections: Must be a list of sections in square brackets$/ },
    { fields: { sections: ['Books'] }, problem: /^sections.0: Must be a section in curly brackets/ },
    { fields: { sections: [{ items: {} }] }, problem: /^sections.0.items: Must be a list of items/ },
    { fields: { sections: [{ items: ['Book'] }] }, problem: /^sections.0.items.0: Must be an item in curly brackets/ },
    {
      fields: { sections: [{ items: [{ duration: '4:60' }] }] },
      problem: /^sections.0.items.0.duration: Must be minutes and seconds, such as "4:30"$/,
    },
    {
      fields: { sections: [{ items: [{ unitCost: '--5' }] }] },
      problem: /^sections.0.items.0.unitCost: Must be a number such as 1249.50 or -1249.50/,
    },
    {
      fields: { sections: [{ items: [{ quantity: '-1234567890' }] }] },
      problem: /^sections.0.items.0.quantity: Must have at most 9 digits/,
    },
    {
      fields: { sections: [{ items: [{ unitCost: 5 }] }] },
      problem: /^sections.0.items.0.unitCost: Must be a decimal number in quotes/,
    },
    {
      fields: { sections: [{ contractName: 'Night guide' }] },
      problem: /^sections.0.contractName: Must be left out unless the section has a contractNumber$/,
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });
});

describe('sections', () => {
  const item = { unitCost: '100', vatRate: '20' };

  it('have the subtotals where a phone number and a contract end', () => {
    expect(
      listRows([
        { contractNumber: 'LF-7', contractName: 'Night guide', items: [item] },
        { phoneNumber: '0063', name: 'Books', items: [item] },
        { name: 'Equipment', items: [item, item] },
        { phoneNumber: '0064', items: [item] },
        { contractNumber: 'LF-8', phoneNumber: '0065', items: [item] },
        { contractNumber: 'LF-9' },
      ]),
    ).toStrictEqual([
      ['contract Contract LF-7 Night guide', 'item  120'],
      ['phone Phone number: 0063', 'group Books', 'item  120'],
      ['group Equipment', 'item  120', 'item  120', 'phone-total 0063 total 360'],
      ['phone Phone number: 0064', 'item  120', 'phone-total 0064 total 120', 'contract-total Contract LF-7 total 600'],
      [
        'contract Contract LF-8',
        'phone Phone number: 0065',
        'item  120',
        'phone-total 0065 total 120',
        'contract-total Contract LF-8 total 120',
      ],
      ['contract Contract LF-9', 'contract-total Contract LF-9 total 0'],
    ]);
  });

  it('need neither a contract nor a phone number', () => {
    expect(listRows([{ name: 'Books', items: [item] }, { items: [item] }])).toStrictEqual([
      ['group Books', 'item  120'],
      ['item  120'],
    ]);
  });

  it('put an item further to the right below the name of a group', () => {
    expect(present({ sections: [{ name: 'Books', items: [item] }, { items: [item] }] })).toMatchObject({
      values: { sections: [[{}, { isGrouped: true }], [{ isGrouped: false }]] },
    });
  });
});

describe('quantity', () => {
  it.each([
    { item: { quantity: '2.50', unit: 'pcs' }, quantity: '2,5 pcs', net: '250' },
    { item: { quantity: '-1' }, quantity: '-1', net: '-100' },
    { item: { unit: 'pc' }, quantity: '1 pc', net: '100' },
    { item: { duration: ' 4:30 ', unit: 'min' }, quantity: '4:30 min', net: '450' },
    { item: { duration: '0:20' }, quantity: '0:20', net: '33' },
    { item: { duration: '0:20', quantity: '0.35' }, quantity: '0:20', net: '35' },
  ])('$item prints $quantity and costs $net', ({ item, quantity, net }) => {
    expect(presentItem({ ...item, unitCost: '100' })).toMatchObject({ values: { sections: [[{ quantity, net }]] } });
  });
});

describe('totals', () => {
  it('are rounded one by one, and a row makes the gross amount whole', () => {
    const items = [
      { unitCost: '1435.6', quantity: '3', vatRate: '20' },
      { unitCost: '-12.35', vatRate: '8.0' },
    ];

    expect(present({ sections: [{ items }] })).toMatchObject({
      values: {
        sections: [
          [
            {
              unitCost: `1${space}435,6`,
              net: `4${space}306,8`,
              vat: '861,36',
              gross: `5${space}168,16`,
              vatRate: '20',
            },
            { unitCost: '-12,35', net: '-12,35', vat: '-0,99', gross: '-13,34', vatRate: '8' },
          ],
        ],
        rounding: '0,18',
        total: { net: `4${space}295`, vat: '860', gross: `5${space}155` },
        vatGroups: [
          { rate: '0', net: '0', vat: '0' },
          { rate: '8', net: '-12', vat: '-1' },
          { rate: '20', net: `4${space}307`, vat: '861' },
        ],
        totalInWords: 'five thousand one hundred fifty-five',
        payable: `5${space}155`,
      },
    });
  });

  it('have no row for the rounding when the gross amount is whole, although the others are not', () => {
    expect(presentItem({ unitCost: '412.5', vatRate: '20' })).toMatchObject({
      values: { rounding: '', total: { net: '413', vat: '83', gross: '495' }, vatGroups: [{ rate: '20' }] },
    });
  });

  it('leave nothing to pay when they are negative', () => {
    expect(presentItem({ unitCost: '-735' })).toMatchObject({
      values: { total: { gross: '-735' }, totalInWords: 'minus seven hundred thirty-five', payable: '0' },
    });
  });

  it.each([
    { currency: 'EUR', gross: `1${space}234,57`, totalInWords: /and 57\/100$/, sign: '€' },
    { currency: 'JPY', gross: `1${space}235`, totalInWords: /thirty-five$/, sign: 'JPY' },
    { currency: 'KWD', gross: `1${space}234,568`, totalInWords: /and 568\/1000$/, sign: 'KWD' },
  ])('have the decimals of $currency', ({ currency, gross, totalInWords, sign }) => {
    expect(presentItem({ unitCost: '1234.5678' }, { currency })).toMatchObject({
      values: { rounding: '', total: { gross }, totalInWords: expect.stringMatching(totalInWords) as string, sign },
    });
  });
});

describe('texts', () => {
  it('name the seller and the number in the title', () => {
    expect(present({ sellerName: 'Lamplight', invoiceNumber: 'LFI-63' })).toMatchObject({
      title: 'Lamplight: Invoice LFI-63',
    });
    expect(present({})).toMatchObject({ title: 'Invoice', values: { hasContact: false, barcode: '', logo: '' } });
  });

  it('have dates with points', () => {
    expect(present({ issueDate: '2027-03-09' })).toMatchObject({ values: { issueDate: '2027.03.09', dueDate: '' } });
  });

  it.each(['sellerPhone', 'sellerEmail', 'sellerWebsite'])('have the heading of the contact with a %s', (field) => {
    expect(present({ [field]: 'desk' })).toMatchObject({ values: { hasContact: true } });
  });

  it('draw a barcode whose bars have the same width in every invoice', () => {
    expect(present({ barcode: '0014' })).toMatchObject({ values: { barcode: { width: 73, points: '82.7601' } } });
  });
});
