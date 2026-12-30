import { describe, expect, it } from 'vitest';

import { dhlDuty0001 } from '../index';

const required = { template: 'invoice/dhl-duty/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return dhlDuty0001.present(dhlDuty0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = dhlDuty0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { invoiceNumber: 'lmp-63' }, problem: /^invoiceNumber: Must have only capital letters A to Z/ },
    { fields: { waybillNumber: '6*3' }, problem: /^waybillNumber: Must have only capital letters A to Z/ },
    { fields: { waybillNumber: '6'.repeat(21) }, problem: /^waybillNumber: Must have at most 20 characters/ },
    { fields: { customsDuty: '-1' }, problem: /^customsDuty: Must be a number such as 1249.50/ },
    { fields: { importVat: 63 }, problem: /^importVat: Must be a decimal number in quotes/ },
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Storage'] }, problem: /^items.0: Must be an item in curly brackets/ },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });
});

describe('amounts', () => {
  it('keep the public charges out of the total of the invoice, but not out of the amount to pay', () => {
    const items = [{ unitCost: '3640', vatRate: '20', vatCode: 'S1', vatCodeName: 'Standard' }];
    const charges = { customsDuty: '1870', importVat: '24315', chargesVatCode: 'P9', chargesVatCodeName: 'Customs' };

    expect(present({ items, ...charges })).toMatchObject({
      values: {
        items: [{ quantity: '1', unitCost: '3,640.00', net: '3,640.00', vatRate: '20.00', vat: '728.00' }],
        total: { net: '3,640.00', vat: '728.00', gross: '4,368.00' },
        vatGroups: [
          { code: 'S1', codeName: 'Standard', rate: '20.00', net: '3,640.00', vat: '728.00' },
          { code: 'P9', codeName: 'Customs', rate: '0.00', net: '26,185.00', vat: '0.00' },
        ],
        customsDuty: '1,870.00',
        importVat: '24,315.00',
        publicCharges: '26,185.00',
        payable: '30,553.00',
      },
    });
  });

  it('join the items with the same code and rate, from the highest rate to the lowest', () => {
    const items = [
      { unitCost: '55', vatCode: 'N4' },
      { unitCost: '10', vatRate: '5', vatCode: 'R2' },
      { unitCost: '10', vatRate: '5.0', vatCode: ' R2 ' },
      { unitCost: '10', vatRate: '20', vatCode: 'S1' },
      { unitCost: '10', vatRate: '5', vatCode: 'R3' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        vatGroups: [
          { code: 'S1', net: '10.00', vat: '2.00' },
          { code: 'R2', net: '20.00', vat: '1.00' },
          { code: 'R3', net: '10.00', vat: '0.50' },
          { code: 'N4', net: '55.00', vat: '0.00' },
          { code: '', net: '0.00', vat: '0.00' },
        ],
      },
    });
  });

  it('are rounded one by one, before they are added', () => {
    const items = [
      { unitCost: '0.125', vatRate: '12.125' },
      { unitCost: '0.125', quantity: '1.0' },
    ];

    expect(present({ items, customsDuty: '0.005', importVat: '0.005' })).toMatchObject({
      values: {
        items: [
          { unitCost: '0.125', vatRate: '12.125', net: '0.13', vat: '0.02', gross: '0.15' },
          { quantity: '1', net: '0.13', gross: '0.13' },
        ],
        total: { net: '0.26', vat: '0.02', gross: '0.28' },
        publicCharges: '0.02',
        payable: '0.30',
      },
    });
  });
});

describe('barcodes', () => {
  it('hold the waybill, the invoice and the amount to pay with three decimals', () => {
    const fields = { waybillNumber: '0063', invoiceNumber: 'LMP-63', items: [{ unitCost: '1234.5' }] };

    expect(present(fields)).toMatchObject({
      values: {
        payable: '1,234.50',
        payableCode: '1234.500',
        // 13 units for each character and for each of the two at the ends, without the last gap.
        barcodes: {
          waybillNumber: { width: 77, points: '61.6', text: '*  0 0 6 3  *' },
          payable: { width: 129, points: '86.043', text: '*  1 , 2 3 4 . 5 0  *' },
          invoiceNumber: { width: 103, points: '66.538', text: '*  L M P - 6 3  *' },
        },
      },
    });
  });

  it('are left out without a number', () => {
    expect(present({ waybillNumber: ' ' })).toMatchObject({
      values: { barcodes: { waybillNumber: '', invoiceNumber: '', payable: { text: '*  0 . 0 0  *' } } },
    });
  });
});

it('puts the carrier and the number into the title, and writes dates with the day first', () => {
  const dates = { issueDate: '2027-03-18', dueDate: '2027-04-07' };

  expect(present({ sellerName: 'Moth', invoiceNumber: 'LMP-63', ...dates })).toMatchObject({
    title: 'Moth: Invoice LMP-63',
    values: { issueDate: '18/03/2027', dueDate: '07/04/2027', supplyDate: '' },
  });
  expect(present({})).toMatchObject({ title: 'Invoice' });
});
