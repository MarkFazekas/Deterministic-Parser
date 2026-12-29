import { describe, expect, it } from 'vitest';

import { billzone0001 } from '../index';

const required = { template: 'invoice/billzone/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return billzone0001.present(billzone0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = billzone0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
      fields: { items: [{ quantity: '-1' }] },
      problem: 'items.0.quantity: Must be a number such as 1249.50, without sign or thousands separator',
    },
    {
      fields: { items: [{ quantity: '1234567' }] },
      problem: 'items.0.quantity: Must have at most 6 digits before the point and 6 after it',
    },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

describe('amounts', () => {
  it('have two decimals in the items and none in the summary of forints, where each rate is rounded', () => {
    const items = [
      { quantity: '3', unitCost: '8640.55', vatRate: '20', vatCode: 'K1' },
      { quantity: '2', unitCost: '1475.25', vatRate: '5', vatCode: 'K2' },
      { unitCost: '965.45', vatRate: '20.0', vatCode: ' K1 ' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          {
            quantity: '3',
            unitCost: '8,640.55',
            net: '25,921.65',
            vatRate: '20% (K1)',
            vat: '5,184.33',
            gross: '31,105.98',
          },
          {
            quantity: '2',
            unitCost: '1,475.25',
            net: '2,950.50',
            vatRate: '5% (K2)',
            vat: '147.53',
            gross: '3,098.03',
          },
          { quantity: '1', net: '965.45', vatRate: '20% (K1)', vat: '193.09', gross: '1,158.54' },
        ],
        vatGroups: [
          { vatRate: '20% (K1)', net: '26,887', vat: '5,377', gross: '32,264' },
          { vatRate: '5% (K2)', net: '2,951', vat: '148', gross: '3,099' },
        ],
        sum: { net: '29,838', vat: '5,525', gross: '35,363' },
        total: '35,363 HUF',
      },
    });
  });

  it('share a row of the summary only with the same rate and code, from the highest rate to the lowest', () => {
    const items = [{ vatCode: 'K3' }, { vatRate: '5' }, { vatRate: '20' }, { vatRate: '5', vatCode: 'K2' }, {}];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { vatRate: '20%' },
          { vatRate: '5%' },
          { vatRate: '5% (K2)' },
          { vatRate: '0% (K3)' },
          { vatRate: '0%' },
        ],
      },
    });
  });

  it.each([
    { currency: 'EUR', unitCost: '1,234.5678', net: '1,234.57', total: '1,234.57 EUR' },
    { currency: 'JPY', unitCost: '1,234.5678', net: '1,235', total: '1,235 JPY' },
    { currency: 'KWD', unitCost: '1,234.5678', net: '1,234.568', total: '1,234.568 KWD' },
  ])('print $total', ({ currency, unitCost, net, total }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5678' }] })).toMatchObject({
      values: { items: [{ unitCost, net }], total },
    });
  });
});

describe('texts', () => {
  it('write dates with the short month and leave out missing ones', () => {
    expect(present({ issueDate: '2027-03-09' })).toMatchObject({
      values: { issueDate: '2027. Mar 09.', fulfilmentDate: '', dueDate: '' },
    });
  });

  it('repeat the seller and the bank at the bottom', () => {
    const fields = {
      invoiceNumber: 'SP-63',
      sellerName: 'Saddle & Spoke Ltd.',
      sellerAddress: '00063 Sample City,\r\n63 Example Street',
      sellerWebsite: 'spoke.example.com',
      paymentMethod: 'CARD',
      bankName: 'Example Bank',
      bankAccount: '63',
      iban: 'EX63',
      swiftCode: 'EXAMPLE0',
    };

    expect(present(fields)).toMatchObject({
      title: 'Saddle & Spoke Ltd.: Invoice SP-63',
      values: {
        payment: 'CARD - Example Bank',
        footerLines: [
          'Saddle & Spoke Ltd.',
          '00063 Sample City, 63 Example Street',
          'spoke.example.com;',
          'Example Bank; 63; IBAN: EX63; SWIFT: EXAMPLE0;',
        ],
      },
    });
  });

  it('leave out what is blank, also from the bottom', () => {
    expect(present({ sellerWebsite: ' ', iban: 'EX63', paymentMethod: 'CASH', comment: '\n ' })).toMatchObject({
      title: 'Invoice',
      values: { payment: 'CASH', footerLines: ['IBAN: EX63;'], comment: [] },
    });
  });

  it('keep the empty lines of a comment, but not those at its end', () => {
    expect(present({ comment: 'One\n\nTwo\n' })).toMatchObject({ values: { comment: ['One', '', 'Two'] } });
  });
});
