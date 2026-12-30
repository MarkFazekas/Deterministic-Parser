import { describe, expect, it } from 'vitest';

import { tensoft0001 } from '../index';

const required = { template: 'invoice/tensoft/0001', currency: 'HUF' };

function present(fields: object): unknown {
  return tensoft0001.present(tensoft0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = tensoft0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
    { fields: { items: {} }, problem: /^items: Must be a list of items in square brackets$/ },
    { fields: { items: ['Widget'] }, problem: /^items.0: Must be an item in curly brackets/ },
    { fields: { items: [{ quantity: '-1' }] }, problem: /^items.0.quantity: Must be a number such as 1249.50/ },
    { fields: { accountingDate: '2027-02-30' }, problem: /^accountingDate: Must be an existing date/ },
  ])('refuses $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([expect.stringMatching(problem)]);
  });
});

describe('amounts', () => {
  it('are rounded in each row and added up by rate, from high to low', () => {
    const items = [
      { quantity: '3', unit: 'pcs', unitCost: '0.335', vatRate: '5' },
      { quantity: '1.5', unitCost: '735', vatRate: '20' },
      { unitCost: '8640.125', vatRate: '20.0' },
      { unitCost: '965' },
    ];

    expect(present({ items })).toMatchObject({
      values: {
        items: [
          { quantity: '3.00', unit: 'pcs', unitCost: '0.335', net: '1.01', vatRate: '5%', vat: '0.05', gross: '1.06' },
          { quantity: '1.50', unitCost: '735.00', net: '1,102.50', vatRate: '20%', vat: '220.50', gross: '1,323.00' },
          { quantity: '1.00', unitCost: '8,640.125', net: '8,640.13', vat: '1,728.03', gross: '10,368.16' },
          { net: '965.00', vatRate: '0%', vat: '0.00', gross: '965.00' },
        ],
        vatGroups: [
          { vatRate: '20%', net: '9,742.63', vat: '1,948.53', gross: '11,691.16' },
          { vatRate: '5%', net: '1.01', vat: '0.05', gross: '1.06' },
          { vatRate: '0%', net: '965.00', vat: '0.00', gross: '965.00' },
        ],
        total: { net: '10,708.64', vat: '1,948.58', gross: '12,657.22' },
        payable: '12,657.22 Ft',
      },
    });
  });

  it.each([
    { currency: 'EUR', payable: '1,234.57 €' },
    { currency: 'JPY', payable: '1,235 JPY' },
    { currency: 'KWD', payable: '1,234.568 KWD' },
  ])('print $payable', ({ currency, payable }) => {
    expect(present({ currency, items: [{ unitCost: '1234.5678' }] })).toMatchObject({ values: { payable } });
  });
});

describe('texts', () => {
  it('have the number of the invoice in the title, with the seller', () => {
    expect(present({ sellerName: 'Cedar Quay', documentNumber: '63/2027' })).toMatchObject({
      title: 'Cedar Quay: Invoice 63/2027',
    });
    expect(present({})).toMatchObject({ title: 'Invoice' });
  });

  it.each([
    { customerName: 'Casey Example', customerNumber: '630', customer: 'Casey Example  (630)' },
    { customerName: 'Casey Example', customerNumber: ' ', customer: 'Casey Example' },
    { customerName: '', customerNumber: '630', customer: '(630)' },
  ])('print the customer as "$customer"', ({ customer, ...fields }) => {
    expect(present(fields)).toMatchObject({ values: { customer } });
  });

  it('print dates with points, and a missing one as nothing', () => {
    expect(present({ dueDate: '2027-04-07' })).toMatchObject({ values: { dueDate: '2027.04.07', accountingDate: '' } });
  });
});
