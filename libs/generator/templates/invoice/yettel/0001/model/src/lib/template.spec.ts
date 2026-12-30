import { describe, expect, it } from 'vitest';

import { yettel0001 } from '../index';

const required = { template: 'invoice/yettel/0001', currency: 'HUF' };

/** The one that does not break, which stands between the thousands. */
const space = '\u{A0}';

function present(fields: object): unknown {
  return yettel0001.present(yettel0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = yettel0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

/** Presents a single item. */
function presentItem(item: object, fields: object = {}): unknown {
  return present({ ...fields, sections: [{ items: [item] }] });
}

/** Lists the kind and the text of every row, by phone number. */
function listRows(sections: readonly object[]): unknown {
  const { values } = present({ sections }) as {
    values: { phones: { phoneNumber: string; rows: { kind: string; text?: string }[] }[] };
  };
  return values.phones.map(({ phoneNumber, rows }) => [
    phoneNumber,
    ...rows.map(({ kind, text = '' }) => `${kind} ${text}`.trim()),
  ]);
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
    { fields: { settings: {} }, problem: /settings/ },
    { fields: { software: 'W'.repeat(61) }, problem: /^software: Must have at most 60 characters/ },
    { fields: { qrCode: 'Zoë' }, problem: /^qrCode: Must have only printable characters of ASCII, at most 154$/ },
    { fields: { qrCode: 14 }, problem: /^qrCode: Must be text in quotes$/ },
    { fields: { sections: {} }, problem: /^sections: Must be a list of sections in square brackets$/ },
    { fields: { sections: ['Tales'] }, problem: /^sections.0: Must be a section in curly brackets/ },
    { fields: { sections: [{ items: {} }] }, problem: /^sections.0.items: Must be a list of items/ },
    { fields: { sections: [{ items: ['Tale'] }] }, problem: /^sections.0.items.0: Must be an item in curly brackets/ },
    { fields: { payments: {} }, problem: /^payments: Must be a list of payments in square brackets$/ },
    { fields: { payments: ['14'] }, problem: /^payments.0: Must be a payment in curly brackets/ },
    { fields: { payments: [{ amount: '-14' }] }, problem: /^payments.0.amount: Must be a number such as 1249.50/ },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });

  it.each(['', '-1', '1/0', '14/', '1.5/31', '2,5', 'x'])('refuses the quantity %j', (quantity) => {
    expect(problems({ sections: [{ items: [{ quantity }] }] })).toStrictEqual([
      'sections.0.items.0.quantity: Must be a number such as 2.50, or a part of a month such as 9/30',
    ]);
  });
});

describe('sections', () => {
  it('belong to the last phone number, with a heading where another classification starts', () => {
    expect(
      listRows([
        { phoneNumber: '0063', name: 'Tales', items: [{ classification: '00.1', description: 'Owl' }] },
        {
          name: 'Songs',
          items: [
            { classification: '00.1', description: 'Lullaby' },
            { classification: ' 00.1 ', description: 'Whale' },
            { classification: '00.2', description: 'Tide' },
            { description: 'Walrus' },
          ],
        },
        { phoneNumber: '0064', items: [] },
      ]),
    ).toStrictEqual([
      [
        '0063',
        'group Tales',
        'classification 00.1',
        'item Owl',
        'group Songs',
        'classification 00.1',
        'item Lullaby',
        'item Whale',
        'classification 00.2',
        'item Tide',
        'item Walrus',
      ],
      ['0064', 'nothing'],
    ]);
  });

  it('need no phone number', () => {
    expect(listRows([{ items: [{}] }, { phoneNumber: '0064', items: [{}] }])).toStrictEqual([
      ['', 'item'],
      ['0064', 'item'],
    ]);
  });
});

describe('an item', () => {
  it.each([
    { quantity: '2.50', printed: '2,50', gross: '330,00' },
    { quantity: '03/30', printed: '03/30', gross: '13,20' },
    { quantity: undefined, printed: '1', gross: '132,00' },
  ])('with the quantity $quantity costs $gross', ({ quantity, printed, gross }) => {
    expect(presentItem({ quantity, unitCost: '110', vatRate: '20' })).toMatchObject({
      values: { phones: [{ rows: [{ quantity: printed, gross }] }] },
    });
  });

  it('is cut off from its price with tax, so its net amount can be higher than the price', () => {
    // A thirtieth of 1080 is 36, of which 2.67 is tax before it is cut off.
    expect(presentItem({ quantity: '1/30', unitCost: '1000', vatRate: '8.0' })).toMatchObject({
      values: { phones: [{ rows: [{ net: '33,34', vat: '2,66', gross: '36,00', vatRate: '8' }] }] },
    });
  });

  it('prints its days without the year and all decimals of its price', () => {
    const item = { periodStart: '2027-05-06', periodEnd: '2027-05-19', unitCost: '1234.5678', vatRate: '7.5' };

    expect(presentItem(item)).toMatchObject({
      values: { phones: [{ rows: [{ period: '05.06. - 05.19.', unitCost: '1234,5678', vatRate: '7,5' }] }] },
    });
    expect(presentItem({ periodEnd: '2027-05-19', unitCost: '0.5' })).toMatchObject({
      values: { phones: [{ rows: [{ period: '05.19.', unitCost: '0,50' }] }] },
    });
  });
});

describe('totals', () => {
  const songs = { classification: '00.2', unitCost: '30.55', vatRate: '8' };
  const tales = { classification: '00.1', unitCost: '4100.4', vatRate: '20' };

  it('calculate the tax again by phone number, rate and classification, and round the amount to pay', () => {
    const sections = [
      { phoneNumber: '0063', items: [songs, tales, songs] },
      { phoneNumber: '0064', items: [{ ...tales, classification: '00.3' }, songs] },
    ];

    expect(present({ sections })).toMatchObject({
      values: {
        phones: [
          {
            itemSum: { net: '4161,50', vat: '824,96', gross: '4986,46' },
            total: { net: '4161,50', vat: '824,97', gross: '4986,47' },
          },
          { total: { net: '4130,95', vat: '822,52', gross: '4953,47' } },
        ],
        vatGroups: [
          { rate: '20', classification: '00.1', net: '4100,40', vat: '820,08' },
          { rate: '20', classification: '00.3', net: '4100,40', vat: '820,08' },
          { rate: '8', classification: '00.2', net: '91,65', vat: '7,33' },
        ],
        total: { net: '8292,45', vat: '1647,49', gross: '9939,94' },
        first: {
          total: { net: `8${space}292,45`, vat: `1${space}647,49`, gross: `9${space}939,94` },
          payable: { net: `8${space}292,00`, vat: `1${space}647,00`, gross: `9${space}939,00` },
        },
        payable: '9939,00',
      },
    });
  });

  it('take the payments from the previous balance and add the amount to pay', () => {
    const payments = [{ date: '2027-05-24', amount: '700' }, { amount: '350.5' }];

    expect(presentItem({ unitCost: '40' }, { previousBalance: '1000', payments })).toMatchObject({
      values: {
        previousBalance: '1000,00',
        payments: [
          { date: '2027.05.24.', amount: '-700,00' },
          { date: '', amount: '-350,50' },
        ],
        remainingBalance: '-50,50',
        closingBalance: '-10,50',
      },
    });
  });

  it.each([
    { currency: 'EUR', payable: '1234,56', zero: '0,00', sign: '€' },
    { currency: 'JPY', payable: '1234', zero: '0', sign: 'JPY' },
    { currency: 'KWD', payable: '1234,567', zero: '0,000', sign: 'KWD' },
  ])('have the decimals of $currency', ({ currency, payable, zero, sign }) => {
    expect(presentItem({ unitCost: '1234.5678', quantity: '1' }, { currency })).toMatchObject({
      values: { payable, zero, sign },
    });
  });
});

describe('texts', () => {
  it('name the seller and the number in the title', () => {
    expect(present({ sellerName: 'Walrus Whispers', invoiceNumber: 'WW-63' })).toMatchObject({
      title: 'Walrus Whispers: Invoice WW-63',
    });
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { brandName: 'Customer', qrCode: '', logo: '', certificateLogo: '', hasPrevious: false },
    });
  });

  it('have dates with points and a period of two days', () => {
    expect(present({ issueDate: '2027-03-09', periodStart: '2027-02-01', periodEnd: '2027-02-28' })).toMatchObject({
      values: { issueDate: '2027.03.09.', dueDate: '', period: '2027.02.01. - 2027.02.28.' },
    });
  });

  it.each([{ previousInvoiceNumber: 'WW-7' }, { previousInvoiceDate: '2027-03-09' }, { previousBalance: '14' }])(
    'have a row for the previous balance with %j',
    (fields) => {
      expect(present(fields)).toMatchObject({ values: { hasPrevious: true } });
    },
  );

  it('have a QR code', () => {
    expect(present({ qrCode: 'https://pay.example.com/270014' })).toMatchObject({ values: { qrCode: { size: 45 } } });
  });
});
