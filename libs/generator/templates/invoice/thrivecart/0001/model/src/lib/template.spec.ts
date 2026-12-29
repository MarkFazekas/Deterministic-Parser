import { describe, expect, it } from 'vitest';

import { thrivecart0001 } from '../index';

const required = { template: 'invoice/thrivecart/0001', currency: 'USD' };

function present(fields: object): unknown {
  return thrivecart0001.present(thrivecart0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = thrivecart0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
  return issues.map(({ path, message }) => `${path.join('.')}: ${message}`);
}

describe('input', () => {
  it('needs only the template name and the currency', () => {
    expect(problems({})).toStrictEqual([]);
    expect(problems({ template: undefined, currency: undefined })).toStrictEqual([
      expect.stringMatching(/^template: /),
      'currency: Must be the code of an active currency, such as "USD"',
    ]);
  });

  it.each([
    { fields: { items: {} }, problem: 'items: Must be a list of items in square brackets' },
    {
      fields: { items: ['Widget'] },
      problem: 'items.0: Must be an item in curly brackets, such as { "description": "Widget", "price": "5" }',
    },
    {
      fields: { items: [{}, { price: '5.005' }] },
      problem: 'items.1.price: Must not have more than 2 decimals, like every amount in USD',
    },
    {
      fields: { currency: 'JPY', items: [{ laterPrice: '5.5' }] },
      problem: 'items.0.laterPrice: Must not have more than 0 decimals, like every amount in JPY',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

describe('presentation', () => {
  it('prints items, amounts and the date as the original does', () => {
    const sale = {
      sellerName: 'Brightwater Art School',
      invoiceNumber: '000020417',
      issueDate: '2027-03-09',
      items: [
        { description: 'Pottery', note: 'One-time payment', price: '1040' },
        { description: 'Membership', laterPayment: 'Monthly payments', laterPrice: '18.5' },
      ],
      taxRate: '8.250',
    };

    expect(present(sale)).toMatchObject({
      title: 'Brightwater Art School: Invoice 000020417',
      values: {
        issueDate: 'March 9th 2027',
        items: [
          { description: 'Pottery', note: 'One-time payment', price: '$1,040.00', laterPayment: '', laterPrice: '' },
          {
            description: 'Membership',
            note: '',
            price: '$0.00',
            laterPayment: 'Monthly payments',
            laterPrice: '$18.50',
          },
        ],
        totals: [
          { name: 'Subtotal', value: '$1,040.00' },
          { name: 'Sales tax (8.25%)', value: '$85.80' },
        ],
        total: '$1,125.80',
      },
    });
  });

  it('prints an empty invoice as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { logo: '', issueDate: '', items: [], totals: [], total: '$0.00' },
    });
  });

  it('prints a tax of zero only if it is given', () => {
    expect(present({ taxRate: '0' })).toMatchObject({
      values: { totals: [{ name: 'Subtotal' }, { name: 'Sales tax (0%)', value: '$0.00' }] },
    });
  });

  it.each([
    { currency: 'EUR', price: '12.5', printed: '€12.50' },
    { currency: 'JPY', price: '8400', printed: '¥8,400' },
    { currency: 'KWD', price: '18.25', printed: 'KWD 18.250' },
  ])('prints $price $currency as $printed', ({ currency, price, printed }) => {
    expect(present({ currency, items: [{ price }] })).toMatchObject({ values: { total: printed } });
  });

  it.each([
    ['2027-01-01', 'January 1st 2027'],
    ['2027-02-02', 'February 2nd 2027'],
    ['2027-06-03', 'June 3rd 2027'],
    ['2027-11-11', 'November 11th 2027'],
    ['2027-04-12', 'April 12th 2027'],
    ['2027-07-13', 'July 13th 2027'],
    ['2027-10-20', 'October 20th 2027'],
    ['2027-05-21', 'May 21st 2027'],
    ['2027-09-22', 'September 22nd 2027'],
    ['2027-08-23', 'August 23rd 2027'],
    ['2027-12-31', 'December 31st 2027'],
  ])('prints %s as %s', (issueDate, printed) => {
    expect(present({ issueDate })).toMatchObject({ values: { issueDate: printed } });
  });
});
