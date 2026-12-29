import { describe, expect, it } from 'vitest';

import { woocommerce0001 } from '../index';

const required = { template: 'invoice/woocommerce/0001', currency: 'USD' };

function present(fields: object): unknown {
  return woocommerce0001.present(woocommerce0001.inputSchema.parse({ ...required, ...fields }));
}

function problems(fields: object): string[] {
  const issues = woocommerce0001.inputSchema.safeParse({ ...required, ...fields }).error?.issues ?? [];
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
      fields: { currency: 'HUF', items: [{ price: '5.5' }] },
      problem: 'items.0.price: Must not have more than 0 decimals, like every amount in HUF',
    },
    {
      fields: { currency: 'HUF', items: [{ price: '5.5' }, { price: '1234567890123' }] },
      problem: 'items.1.price: Must have at most 12 digits before the point and 6 after it',
    },
  ])('says what is wrong with $fields', ({ fields, problem }) => {
    expect(problems(fields)).toStrictEqual([problem]);
  });
});

describe('presentation', () => {
  it('prints items, amounts and dates as the original does, and does not multiply by the quantity', () => {
    const sale = {
      sellerName: 'Brightwater Ceramics',
      invoiceNumber: 'BW202700417',
      issueDate: '2027-03-09',
      orderDate: '2027-03-08',
      items: [
        { description: 'Clay teapot', quantity: '2', price: '1040' },
        { description: 'Linen apron', price: '18.5' },
      ],
    };

    expect(present(sale)).toMatchObject({
      title: 'Brightwater Ceramics: Invoice BW202700417',
      values: {
        issueDate: 'March 9, 2027',
        orderDate: 'March 8, 2027',
        items: [
          { description: 'Clay teapot', quantity: '2', price: '1040.00 $' },
          { description: 'Linen apron', quantity: '1', price: '18.50 $' },
        ],
        total: '1058.50 $',
      },
    });
  });

  it('prints an empty invoice as zero', () => {
    expect(present({})).toMatchObject({
      title: 'Invoice',
      values: { logo: '', issueDate: '', orderDate: '', items: [], total: '0.00 $' },
    });
  });

  it.each([
    { currency: 'HUF', price: '12500', printed: '12500 Ft' },
    { currency: 'EUR', price: '12.5', printed: '12.50 €' },
    { currency: 'JPY', price: '8400', printed: '8400 ¥' },
    { currency: 'KWD', price: '18.25', printed: '18.250 KWD' },
  ])('prints $price $currency as $printed', ({ currency, price, printed }) => {
    expect(present({ currency, items: [{ price }] })).toMatchObject({ values: { total: printed } });
  });

  it.each([
    ['2027-01-01', 'January 1, 2027'],
    ['2027-02-10', 'February 10, 2027'],
    ['2027-04-12', 'April 12, 2027'],
    ['2027-05-21', 'May 21, 2027'],
    ['2027-06-03', 'June 3, 2027'],
    ['2027-07-13', 'July 13, 2027'],
    ['2027-08-23', 'August 23, 2027'],
    ['2027-09-22', 'September 22, 2027'],
    ['2027-10-20', 'October 20, 2027'],
    ['2027-11-11', 'November 11, 2027'],
    ['2027-12-31', 'December 31, 2027'],
  ])('prints %s as %s', (issueDate, printed) => {
    expect(present({ issueDate })).toMatchObject({ values: { issueDate: printed } });
  });
});
